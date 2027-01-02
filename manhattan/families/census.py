"""Census of a family catalogue and the projection to one million executables (chat 02).

Counting levels, never equated (S13 section 2; HTE ARCHITECTURE section 2):

    families              mechanisms with a predicted sign (AF-)
    scientific classes    families merged when any of their hypotheses trade the same economics (S13 M1), or are
                          exact mirror images (same economics, opposite sign; S13 section 4.5: one two-sided class)
    hypotheses            a family in one domain and universe (AH-)
    variants              grid points (AV-); the SPA test's ``m`` per hypothesis (PROTOCOL section 5.3)
    primary executables   one per variant: what the family portfolio uses
    executables           every binding of every variant (XB-, code-free; AX- at a code version). **Compute only**

Duplicates are reported, never silently dropped: identity duplicates (one XB- twice, which the hashing makes
impossible unless a catalogue repeats itself), economic duplicates across families, and mirror pairs. Behavioural
aliases (two grid points whose positions are identical on data) cannot be found without data; HTE measures them at
run time and reports them per family. They are not estimated here.

Usage::

    python -m manhattan.families.census manhattan/families/batch_01.yaml            # print the census
    python -m manhattan.families.census manhattan/families/batch_01.yaml --write    # also write mapping and docs
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

import yaml

from manhattan import spec as S
from manhattan.methodology.identity import merge_classes

from . import catalogue as C
from . import columns as DC

TARGET = 1_000_000
REPO = C.HERE.parent.parent


# An opt-in memo of census() for test sessions (tests/conftest.py turns it on; it is off everywhere else). The key
# is the content of every input the census reads: the document, the binding policy, and the module state that
# enters it (SR/1's structural sets, retirements, long-history families, the SR/1 rule, the columns formulas, event
# rules and caveats), so a test that monkeypatches any of them gets a fresh census. A hit returns a deep copy.
CACHE: dict | None = None


def _cache_key(doc: dict, policy) -> str:
    from . import hte_bundles as HB
    state = {"doc": doc, "policy": policy, "not_published": sorted(HB.NOT_PUBLISHED),
             "sr1_roots": sorted(HB.SR1_PERMANENT_ROOTS), "unmapped": sorted(HB.UNMAPPED),
             "layout": HB.POST_REEXPORT_LAYOUT, "root_map": HB.DRAFT_NORGATE_ROOTS,
             "retired": sorted(map(list, C.RETIRED)), "long_history": sorted(C.LONG_HISTORY),
             "sr1_rule": C.SR1_RULE, "columns": DC.COLUMNS, "event_rules": DC.EVENT_RULES,
             "caveats": DC.DECLARED_CAVEATS, "batch1_formulas": DC.BATCH1_FORMULAS}
    raw = json.dumps(state, sort_keys=True, default=repr, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def census(doc: dict, policy: dict | None = C.BINDING_POLICY) -> dict:
    if CACHE is None:
        return _census(doc, policy)
    import copy
    key = _cache_key(doc, policy)
    if key not in CACHE:
        CACHE[key] = _census(doc, policy)
    return copy.deepcopy(CACHE[key])


def _hypothesis_bindings(hyp: dict, variants: list, policy) -> tuple[list, int]:
    """(XB ids in order, primary-binding count) of one hypothesis's variants. A hypothesis's variants follow from
    its spec, so under the test-session memo (CACHE on) this is memoised on the hypothesis's spec hash and the
    policy: a batch's census then recomputes only the hypotheses earlier batches did not hold."""
    key = None
    if CACHE is not None:
        key = ("hyp", S.spec_hash(hyp), json.dumps(policy, sort_keys=True, default=repr))
        if key in CACHE:
            ids, prim = CACHE[key]
            return list(ids), prim
    ids, prim = [], 0
    for v in variants:
        for bd in C.bindings_of(hyp, v, policy):
            ids.append(C.binding_id(bd))
            prim += C.is_primary(hyp, bd)
    if key is not None:
        CACHE[key] = (tuple(ids), prim)
    return ids, prim


def _census(doc: dict, policy: dict | None = C.BINDING_POLICY) -> dict:
    built = C.build(doc)
    rows, xb_seen, xb_dup = [], set(), 0
    scr, scr_ids, scr_fams, scr_map = {"hypotheses": 0, "variants": 0}, set(), set(), {}
    keys, owner_of = {}, {}
    exact, mirror = defaultdict(set), []
    by_domain = Counter()
    per_kind = Counter()
    mapping = {}
    for b in built:
        fid = S.spec_id(b.family)
        fam_keys, hyps = set(), []
        nv = nx = np_ = 0
        for hyp, variants in b.hypotheses:
            ek = C.economic_key(hyp, b.family["sign"])
            fam_keys.add(ek)
            exact[ek].add(fid)
            ids, prim = _hypothesis_bindings(hyp, variants, policy)
            for x in ids:
                if x in xb_seen:
                    xb_dup += 1
                xb_seen.add(x)
            np_ += prim
            nv += len(variants)
            nx += len(ids)
            if b.key not in C.LONG_HISTORY:                 # D1: what the HTE screen takes (02-D24 excluded)
                scr["hypotheses"] += 1
                scr["variants"] += len(variants)
                scr_ids.update(ids)
                scr_map[S.spec_id(hyp)] = hashlib.sha256("\n".join(sorted(ids)).encode()).hexdigest()
            by_domain[hyp["domain"]] += len(ids)
            per_kind[hyp["signal"]["kind"]] += 1
            hyps.append({"id": S.spec_id(hyp), "domain": hyp["domain"], "track": hyp["track"],
                         "universe": hyp["primary_binding"]["universe_id"], "kind": hyp["signal"]["kind"],
                         "variants": len(variants), "bindings_per_variant": len(ids) // max(len(variants), 1),
                         "executables": len(ids),
                         "executables_sha256": hashlib.sha256("\n".join(sorted(ids)).encode()).hexdigest(),
                         # columns.py formulas the hypothesis reads, pinned by hash (batch 1 included: its AH ids
                         # stay fixed by 02-D5, so this is where a later formula edit shows)
                         **({"formulas": f} if (f := {n: DC.entry_sha256(n) for n in DC.used_by(
                             hyp, hyp["universe_instruments"])}) else {}),
                         **({"event_rule": DC.event_rule_sha256(b.key)} if b.key in DC.EVENT_RULES
                            and hyp["signal"]["kind"] == "event_window" else {}),
                         # caveats the master ruled non-blocking (columns.DECLARED_CAVEATS)
                         **({"caveats": c} if (c := {d["name"]: DC.DECLARED_CAVEATS[d["name"]]
                                                     for d in hyp.get("data_sources") or []
                                                     if d["name"] in DC.DECLARED_CAVEATS}) else {})})
        keys[fid] = fam_keys
        owner_of[fid] = b.key
        if b.key not in C.LONG_HISTORY:
            scr_fams.add(b.key)
        mapping[b.key] = {"family": fid, "family_sha256": S.spec_hash(b.family), "sign": b.family["sign"],
                          "hypotheses": hyps,
                          **({"engine": "long-history", "engine_reason": C.LONG_HISTORY[b.key]}
                             if b.key in C.LONG_HISTORY else {}),
                          **({"retired": [{"universe": u, "reason": why} for (k, u), why in sorted(C.RETIRED.items())
                                          if k == b.key]} if any(k == b.key for k, _ in C.RETIRED) else {})}
        rows.append({"key": b.key, "title": b.family["title"], "family": fid, "sign": b.family["sign"],
                     "domain": b.hypotheses[0][0]["domain"],
                     "mechanism_class": b.family["mechanism_class"], "hypotheses": len(b.hypotheses),
                     "variants": nv, "primary_executables": np_, "executables": nx})
    # mirror pairs: a hypothesis whose flipped key is another family's key; one two-sided class (S13 section 4.5)
    flip_keys = defaultdict(set)
    for b in built:
        fid = S.spec_id(b.family)
        for hyp, _ in b.hypotheses:
            own = C.economic_key(hyp, b.family["sign"])
            flip_keys[C.economic_key(hyp, b.family["sign"], flip=True)].add((fid, own))
    mkeys = {f: set(ks) for f, ks in keys.items()}
    for k, owners in flip_keys.items():
        for g in exact.get(k, ()):
            for f, own in owners:
                if f != g:
                    mirror.append(tuple(sorted((owner_of[f], owner_of[g]))))
                    pair = "mirror:" + min(k, own)
                    mkeys[f].add(pair)
                    mkeys[g].add(pair)
    classes = merge_classes(list(keys), mkeys)
    econ_dup = sorted(tuple(sorted(owner_of[f] for f in fs)) for fs in exact.values() if len(fs) > 1)
    tot = {k: sum(r[k] for r in rows) for k in ("hypotheses", "variants", "primary_executables", "executables")}
    tot.update(families=len(rows), scientific_classes=len(set(classes.values())),
               executables_unique=len(xb_seen), identity_duplicates=xb_dup)
    screened = {"families": len(scr_fams), **scr, "executables": len(scr_ids),
                "executables_sha256": hashlib.sha256("\n".join(sorted(scr_ids)).encode()).hexdigest(),
                "not_screened": sorted(set(C.LONG_HISTORY) & set(owner_of.values())),
                # chat 01's screen/census_check: {census hypothesis id (spec_id): sha256 of its sorted XB ids}
                "hypotheses_sha256": dict(sorted(scr_map.items()))}
    return {"mapping_version": C.MAPPING_VERSION, "catalogue_sha256": doc["_sha256"], "batch": doc["batch"],
            "channel": doc["channel"], "rows": rows, "totals": tot, "screened": screened,
            "by_domain": dict(sorted(by_domain.items())),
            "kinds": dict(sorted(per_kind.items())), "economic_duplicates": econ_dup,
            "mirror_pairs": sorted(set(mirror)), "mapping": mapping}


def projection(tot: dict, target: int = TARGET) -> dict:
    """Families needed to reach ``target`` unique executables at batch-1 densities. A plan, not a count."""
    hpf = tot["hypotheses"] / tot["families"]
    vph = tot["variants"] / tot["hypotheses"]
    bpv = tot["executables"] / tot["variants"]
    epf = tot["executables"] / tot["families"]
    return {"hypotheses_per_family": round(hpf, 2), "variants_per_hypothesis": round(vph, 1),
            "bindings_per_variant": round(bpv, 2), "executables_per_family": round(epf),
            "families_needed": math.ceil(target / epf), "batches_of_50": math.ceil(target / epf / 50),
            "variants_at_target": round(target / bpv), "primary_executables_at_target": round(target / bpv),
            "hypotheses_at_target": round(target / bpv / vph)}


PLAN = C.HERE / "campaign_plan.yaml"


def plan(c: dict | None = None, path: Path = PLAN) -> dict:
    """The campaign plan's rows with their executables, and (given a census) what batch 1 already contributes."""
    doc = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    got = defaultdict(lambda: Counter())
    for r in (c or {}).get("rows", []):
        g = got[r["domain"]]
        g["families"] += 1
        for k in ("hypotheses", "variants", "executables"):
            g[k] += r[k]
    rows = []
    for r in doc["rows"]:
        n = r["families"] * r["hypotheses_per_family"] * r["variants_per_hypothesis"]
        rows.append({**r, "hypotheses": round(r["families"] * r["hypotheses_per_family"]), "variants": round(n),
                     "executables": round(n * r["bindings_per_variant"]),
                     "batch1_families": got[r["domain"]]["families"],
                     "batch1_executables": got[r["domain"]]["executables"]})
    tot = {k: sum(r[k] for r in rows) for k in ("families", "hypotheses", "variants", "executables",
                                                  "batch1_families", "batch1_executables")}
    return {"version": doc["version"], "target": doc["target_executables"], "rows": rows, "totals": tot}


def _md_table(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def census_markdown(c: dict) -> str:
    t, p, pl = c["totals"], projection(c["totals"]), plan(c)
    lines = [
        f"# Batch {c['batch']:02d} census (generated)",
        "",
        f"Generated by `python -m manhattan.families.census manhattan/families/batch_{c['batch']:02d}.yaml --write`. "
        "Do not edit by hand: `tests/test_manhattan_families.py` fails if this file is not what the catalogue gives.",
        "",
        f"Mapping version `{c['mapping_version']}`; catalogue SHA-256 `{c['catalogue_sha256']}`; channel "
        f"**{c['channel']}** (zero evidential weight on reserve history). No data was read to produce any number "
        "below: they are counts of declared specs.",
        "",
        "## Totals",
        "",
        _md_table(["level", "count", "what it is"], [
            ("families", t["families"], "mechanisms with a predicted sign (AF-)"),
            ("scientific classes", t["scientific_classes"], "after merging economic duplicates and mirror pairs"),
            ("hypotheses", t["hypotheses"], "family x domain x universe (AH-)"),
            ("variants", t["variants"], "grid points (AV-), all adaptive"),
            ("primary executables", t["primary_executables"], "one per variant; the family portfolio's inputs"),
            ("executables", t["executables"], "variant x universe x cost model x sizing (XB-); compute only"),
            ("unique executables", t["executables_unique"], "distinct XB- identities"),
            ("identity duplicates", t["identity_duplicates"], "XB- registered twice"),
        ]),
        "",
        f"Economic duplicates across families: {len(c['economic_duplicates']) or 'none'}. "
        f"Mirror pairs (same economics, opposite sign): {len(c['mirror_pairs']) or 'none'}. "
        "Behavioural aliases need data and are measured by HTE at run time; they are not estimated here.",
        "",
        "## By domain (executables)",
        "",
        _md_table(["domain", "executables"], list(c["by_domain"].items())),
        "",
        "## By signal kind (hypotheses)",
        "",
        _md_table(["kind", "hypotheses"], list(c["kinds"].items())),
        "",
        "## Per family",
        "",
        _md_table(["key", "family", "sign", "class", "hyp.", "variants", "primary", "executables", "title"],
                  [(r["key"], f"`{r['family']}`", r["sign"], r["mechanism_class"], r["hypotheses"], r["variants"],
                    r["primary_executables"], r["executables"], r["title"]) for r in c["rows"]]),
        "",
        "## Campaign plan: where the million comes from (a plan, not a count)",
        "",
        f"`manhattan/families/campaign_plan.yaml` ({pl['version']}). Executables = families x hypotheses per family "
        "x variants per hypothesis x bindings per variant. Only one binding per variant (the primary) enters a "
        "family portfolio; the rest are robustness compute.",
        "",
        _md_table(["domain", "families", "hyp./family", "variants/hyp.", "bindings/variant", "hypotheses",
                   "variants (= primary executables)", "executables", "batch 1 families", "batch 1 executables"],
                  [(r["domain"], r["families"], r["hypotheses_per_family"], r["variants_per_hypothesis"],
                    r["bindings_per_variant"], r["hypotheses"], r["variants"], r["executables"],
                    r["batch1_families"], r["batch1_executables"]) for r in pl["rows"]]
                  + [("**total**", pl["totals"]["families"], "", "", "", pl["totals"]["hypotheses"],
                      pl["totals"]["variants"], f"**{pl['totals']['executables']}**", pl["totals"]["batch1_families"],
                      pl["totals"]["batch1_executables"])]),
        "",
        "## By mechanism class (families)",
        "",
        _md_table(["mechanism class", "families"], sorted(Counter(r["mechanism_class"] for r in c["rows"]).items())),
        "",
        "## Projection at batch-1 densities (for comparison with the plan)",
        "",
        _md_table(["quantity", "value"], list(p.items())),
        "",
    ]
    return "\n".join(lines)


def cards_markdown(doc: dict, c: dict) -> str:
    ids = {k: v["family"] for k, v in c["mapping"].items()}
    data = doc["data"]
    out = [f"# Batch {doc['batch']:02d}: family cards (generated)", "",
           "Generated from `manhattan/families/batch_%02d.yaml` by `python -m manhattan.families.census ... --write`. "
           "Edit the YAML, never this file." % doc["batch"], "",
           "**Channel: adaptive.** Written by a Claude session outside the isolated blind environment, without "
           "access to any outcome. Every family here carries **zero evidential weight on reserve history** "
           "(PROTOCOL_v3.1 section 5.3); its forward record after its own freeze carries weight. Nothing is frozen.",
           ""]
    for f in doc["families"]:
        out += [f"## {f['key']} {f['title']}", "",
                f"`{ids[f['key']]}` · sign **{f['sign']}** · {f['mechanism_class']}"
                + (f" · parent {f['parent']}" if f.get("parent") else ""), "",
                f"**Mechanism.** {f['mechanism'].strip()}", "",
                f"**Counterparty.** {f['counterparty'].strip()}", "",
                f"**Why it should persist.** {f['why_persist'].strip()}", "",
                f"**Kill condition.** {f['kill_condition'].strip()}", "",
                f"**Tail exposure.** {f['tail_exposure'].strip()}", "",
                f"**Data.** {f['data_note'].strip()}", ""]
        if f.get("near_existing"):
            out += [f"**Near existing work.** {f['near_existing'].strip()}", ""]
        rows = []
        for h in C.live_hypotheses(f):
            sig = h["signal"]
            g = h.get("grid_ladder", h.get("grid"))
            grid = ("ladder: " if "grid_ladder" in h else "") + "; ".join(f"{k} {v}" for k, v in sorted(g.items()))
            fixed = ", ".join(f"{k}={v}" for k, v in sorted(sig.items()) if k not in ("kind", "series", "legs"))
            if "legs" in sig:
                fixed += (", " if fixed else "") + "legs " + ", ".join(f"{k}:{v}" for k, v in sig["legs"].items())
            srcs = ", ".join(sorted(h["data"]))
            rows.append((h["domain"], h["universe"] + ("+" + "+".join(h["alt_universes"]) if h.get("alt_universes") else ""),
                         sig["kind"], fixed or "-", grid, srcs))
        out += [_md_table(["domain", "universe", "kind", "fixed", "grid", "data"], rows), ""]
    out += ["## Data sources", "", _md_table(
        ["id", "what", "frequency", "availability", "licence", "engine reads it today"],
        [(d, s["description"], s["frequency"], s["availability"]["kind"], s["licence"],
          "yes" if s.get("engine_reads_today") else "no") for d, s in sorted(data.items())
         if d in doc.get("_own_data", data)]), ""]
    return "\n".join(out)


def merged(doc: dict) -> dict:
    """``doc`` with the families of every inherited batch in front (each keeps its own batch number)."""
    out = dict(doc)
    out["families"] = list(doc.get("_base_families", [])) + list(doc["families"])
    return out


def _mapping(c: dict, density: str | None) -> str:
    mp = {k: c[k] for k in ("mapping_version", "catalogue_sha256", "batch", "channel", "totals", "mapping")}
    if density:
        mp["grid_density"] = density
    return json.dumps(mp, indent=1, sort_keys=True) + "\n"


def ladder_census_markdown(doc: dict, by: dict, allc: dict) -> str:
    n = doc["batch"]
    first = next(iter(by.values()))
    lines = [f"# Batch {n:02d} census (generated)", "",
             f"Generated by `python -m manhattan.families.census manhattan/families/batch_{n:02d}.yaml --write`. "
             "Do not edit by hand: `tests/test_manhattan_families.py` fails if this file is not what the catalogue "
             "gives.", "",
             f"Mapping version `{first['mapping_version']}`; catalogue SHA-256 `{first['catalogue_sha256']}`; "
             f"inherits `{doc['inherit']}`; channel **{first['channel']}** (zero evidential weight on reserve "
             "history). No data was read to produce any number below.", "",
             "**Grid density is open (02-D1).** Every hypothesis declares a grid ladder; the counts are given at "
             "both candidate densities (`coarse`: about 26 points per hypothesis, `dense`: about 100, cap 200). "
             "Family IDs are the same at both; hypothesis, variant and executable IDs depend on the density until "
             "02-D1 is decided.", "",
             "## Totals", ""]
    keys = ["families", "scientific_classes", "hypotheses", "variants", "primary_executables", "executables",
            "executables_unique", "identity_duplicates"]
    lines += [_md_table(["level"] + list(by), [(k,) + tuple(by[d]["totals"][k] for d in by) for k in keys]), ""]
    upto = " to ".join(dict.fromkeys(["1", str(n)]))
    lines += [f"## Batches {upto} together: duplicates and mirrors across batches", ""]
    for d, c in allc.items():
        lines.append(f"- **{d}**: {c['totals']['families']} families, {c['totals']['scientific_classes']} scientific "
                     f"classes, {c['totals']['executables']} executables. Economic duplicates: "
                     f"{c['economic_duplicates'] or 'none'}. Mirror pairs: {c['mirror_pairs'] or 'none'}.")
        sc = c["screened"]
        if sc["not_screened"]:
            lines.append(f"  - **screened by HTE** (02-D24 excludes {', '.join(sc['not_screened'])}, long-history "
                         f"engine): {sc['families']} families, {sc['hypotheses']} hypotheses, {sc['variants']} "
                         f"variants, {sc['executables']} executables; executables_sha256 `{sc['executables_sha256']}`.")
    lines += ["", "Near relations that are not exact (shared drivers, anchors or calendars on different "
              "instruments, parent families) are named on each card and are not merged (02-D6).", "",
              "## By domain (executables)", "",
              _md_table(["domain"] + list(by), [(dom,) + tuple(by[d]["by_domain"].get(dom, 0) for d in by)
                                                for dom in sorted(first["by_domain"])]), "",
              "## By signal kind (hypotheses)", "", _md_table(["kind", "hypotheses"], list(first["kinds"].items())),
              "", "## By mechanism class (families)", "",
              _md_table(["mechanism class", "families"],
                        sorted(Counter(r["mechanism_class"] for r in first["rows"]).items())), "",
              "## Per family", ""]
    rows = []
    for i, r in enumerate(first["rows"]):
        rows.append((r["key"], f"`{r['family']}`", r["sign"], r["mechanism_class"], r["hypotheses"])
                    + tuple(f"{by[d]['rows'][i]['variants']} / {by[d]['rows'][i]['executables']}" for d in by)
                    + (r["title"],))
    lines += [_md_table(["key", "family", "sign", "class", "hyp."] + [f"{d}: variants / executables" for d in by]
                        + ["title"], rows), ""]
    lines += [f"## Campaign plan with batches {upto} authored (a plan, not a count)", ""]
    for d, c in allc.items():
        pl = plan(c)
        lines += [f"**{d}** (`{pl['version']}`): authored {pl['totals']['batch1_families']} families and "
                  f"{pl['totals']['batch1_executables']} executables of a planned {pl['totals']['families']} "
                  f"and {pl['totals']['executables']}.", "",
                  _md_table(["domain", "planned families", "planned executables", "authored families",
                             "authored executables"],
                            [(r["domain"], r["families"], r["executables"], r["batch1_families"],
                              r["batch1_executables"]) for r in pl["rows"]]), ""]
    return "\n".join(lines)


def outputs(path: Path) -> dict[Path, str]:
    doc = C.load(path)
    n = doc["batch"]
    docs = REPO / "docs" / "manhattan" / "families"
    if not C.uses_ladders(doc):
        c = census(doc)
        return {C.HERE / f"batch_{n:02d}.mapping.json": _mapping(c, None),
                docs / f"BATCH_{n:02d}_CENSUS.md": census_markdown(c),
                docs / f"BATCH_{n:02d}.md": cards_markdown(doc, c)}
    by = {d: census(C.with_density(doc, d)) for d in C.DENSITIES}
    allc = {d: census(C.with_density(merged(doc), d)) for d in C.DENSITIES}
    out = {C.HERE / f"batch_{n:02d}.{d}.mapping.json": _mapping(c, d) for d, c in by.items()}
    out[docs / f"BATCH_{n:02d}_CENSUS.md"] = ladder_census_markdown(doc, by, allc)
    out[docs / f"BATCH_{n:02d}.md"] = cards_markdown(doc, next(iter(by.values())))
    return out


# --------------------------------------------------------------- the path to the million (README section 1)

# The self-review's ten weakest families (README); a test checks this list against the README table.
WEAK = ("B1-F22", "B1-F50", "B2-F51", "B2-F67", "B3-F123", "B3-F125", "B3-F128", "B3-F164", "B3-F199", "B4-F209")
LATEST = C.HERE / "batch_08.yaml"
TARGETS = (("coarse", 26), ("dense", 100), ("cap 200", 200))
# measured or quoted per-1M costs (docs/manhattan/hte/BENCHMARKS.md, LIMITATIONS.md section 3)
COST_PER_MILLION = (
    ("HTE funnel, synthetic data (measured)", "0.49 vCPU-hours, about US$0.02"),
    ("existing per-strategy engine (estimate)", "about 204 CPU-hours, about US$9"),
    ("contract-level execution, 100 to 1,000 times HTE (estimate)", "49 to 490 vCPU-hours, about US$2 to US$22"),
)


def _bar(m: int) -> float:
    """sqrt(2 ln m): how the bar a single variant must clear grows with the family's number of variants (S13 E1)."""
    return math.sqrt(2 * math.log(m)) if m > 1 else 0.0


def path_numbers(path: Path = LATEST) -> dict:
    N_merged = merged(C.load(path))
    rows = {}
    for name, target in TARGETS:
        for drop in (False, True):
            d = C.with_target(N_merged, target)
            if drop:
                d["families"] = [f for f in d["families"] if f["key"] not in WEAK]
            c = census(d, None)
            m = sorted(r["variants"] for r in c["rows"])
            t = c["totals"]
            t["campaign_executables"] = census(d)["totals"]["executables"]
            rows[(name, drop)] = {"campaign_executables": t["campaign_executables"],
                "families": t["families"], "hypotheses": t["hypotheses"], "variants": t["variants"],
                "executables": t["executables"], "bindings_per_variant": t["executables"] / t["variants"],
                "m_median": m[len(m) // 2], "m_max": m[-1], "variants_per_hypothesis": t["variants"] / t["hypotheses"],
                "executables_per_family": t["executables"] / t["families"]}
    return rows


def path_markdown(path: Path = LATEST, target: int = TARGET) -> str:
    rows = path_numbers(path)
    fmt = lambda x: f"{x:,.0f}"
    out = ["<!-- path:begin (generated by `python -m manhattan.families.census --path`; do not edit by hand) -->", "",
           f"**Batches 1 to {C.load(path)['batch']} as they stand.** Batch 1's grids are fixed (it predates the ladders), "
           "so only later batches change with the density. `m` is the number of variants in a family: the SPA test's `m` "
           "(PROTOCOL section 5.3). The bar a single variant must clear grows like sqrt(2 ln m) (S13 E1).", "",
           "Two executable counts are shown: with each hypothesis's **declared** bindings (its universes, three cost "
           "models, two sizings) and with the **campaign** binding policy `m02-bind/1` decided under 02-D1 and 02-D2 "
           "(adds a 20 bp cost stress, VT5 and VT20 sizing and execution lags of 2 and 3 sessions).", "",
           "| density | families | hypotheses | variants | executables, declared | executables, campaign | declared bindings per variant | variants per hypothesis | median m (max) | sqrt(2 ln m) at the median |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    for (name, drop), r in rows.items():
        out.append(f"| {name}{' without the 10 weakest' if drop else ''} | {r['families']} | {r['hypotheses']} | "
                   f"{fmt(r['variants'])} | {fmt(r['executables'])} | {fmt(r['campaign_executables'])} | "
                   f"{r['bindings_per_variant']:.2f} | "
                   f"{r['variants_per_hypothesis']:.1f} | {r['m_median']} ({r['m_max']}) | {_bar(r['m_median']):.2f} |")
    base = rows[("dense", True)]
    cap = rows[("cap 200", True)]
    fam_needed = math.ceil(target / base["executables_per_family"])
    vph_needed = target / (base["hypotheses"] * base["bindings_per_variant"])
    m_needed = round(target / (base["families"] * base["bindings_per_variant"]))
    bind_needed = target / base["variants"]
    bind_needed_cap = target / cap["variants"]
    dec = rows[("dense", False)]
    out += ["", f"**As decided (02-D1 dense, 02-D2 bindings, 02-D15 no pre-cutting):** {dec['families']} families, "
            f"{fmt(dec['variants'])} variants (= primary executables), **{fmt(dec['campaign_executables'])} "
            f"executables** under `m02-bind/1`, about {dec['campaign_executables'] / dec['variants']:.0f} bindings "
            f"per variant. Primary executables are {100 * dec['variants'] / dec['campaign_executables']:.1f}% of the "
            "total; the rest are compute-only robustness runs. New batches add to this.", ""]
    out += [f"**Levers from the dense set without the 10 weakest, declared bindings** ({base['families']} families, "
            f"{fmt(base['variants'])} variants, {fmt(base['executables'])} executables). Each lever is applied alone.", "",
            "| lever | what reaching about 1,000,000 takes | variants per family (m) | evidential cost | compute per 1M |",
            "|---|---|---|---|---|",
            f"| (a) more families | {fam_needed:,} families at {fmt(base['executables_per_family'])} executables each, "
            f"so {fam_needed - base['families']:,} more | unchanged (median {base['m_median']}) | none per family; each "
            "new family is a new screening unit, and weak ones dilute the batch (S13 E4) | see below |",
            f"| (b) denser grids | {vph_needed:.0f} variants per hypothesis, above the cap of 200 "
            f"(`manhattan.spec.MAX_GRID`); at the cap the ladders give {fmt(cap['executables'])} | on average about {m_needed:,} per family "
            f"(sqrt(2 ln m) {_bar(m_needed):.2f} against {_bar(base['m_median']):.2f} now) | the within-family bar rises: "
            "S13 E1b puts the single-variant Sharpe ratio needed at 0.94 alone, 1.53 at m = 200 and 1.92 at "
            "m = 51,214. It needs a protocol-level change of the cap | see below |",
            f"| (c) more bindings | {bind_needed:.0f} bindings per variant at dense ({bind_needed_cap:.0f} at the cap), "
            f"against {base['bindings_per_variant']:.1f} now | unchanged | none under 02-D2 (only the primary binding "
            "enters a portfolio); needs cost and sizing registry entries, and any axis outside universe, cost and "
            "sizing (such as execution lag) needs a change to the executable schema | see below |",
            "", "Compute per one million executables, whichever lever produces them:", "",
            "| engine | cost per 1M |", "|---|---|"]
    out += [f"| {a} | {b} |" for a, b in COST_PER_MILLION]
    out += ["", "<!-- path:end -->"]
    return "\n".join(out)


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--path" in argv:
        print(path_markdown())
        return 0
    path = Path(argv[0]) if argv else C.HERE / "batch_01.yaml"
    outs = outputs(path)
    if "--write" in argv:
        for p, text in outs.items():
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf-8")
            print(f"wrote {p.relative_to(REPO)}")
    else:
        print(next(v for k, v in outs.items() if k.name.endswith("_CENSUS.md")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
