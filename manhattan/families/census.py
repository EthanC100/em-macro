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

TARGET = 1_000_000
REPO = C.HERE.parent.parent


def census(doc: dict) -> dict:
    built = C.build(doc)
    rows, xb_seen, xb_dup = [], set(), 0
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
            ids = []
            for v in variants:
                for bd in C.bindings_of(hyp, v):
                    x = C.binding_id(bd)
                    if x in xb_seen:
                        xb_dup += 1
                    xb_seen.add(x)
                    ids.append(x)
                    np_ += C.is_primary(hyp, bd)
            nv += len(variants)
            nx += len(ids)
            by_domain[hyp["domain"]] += len(ids)
            per_kind[hyp["signal"]["kind"]] += 1
            hyps.append({"id": S.spec_id(hyp), "domain": hyp["domain"], "track": hyp["track"],
                         "universe": hyp["primary_binding"]["universe_id"], "kind": hyp["signal"]["kind"],
                         "variants": len(variants), "bindings_per_variant": len(ids) // max(len(variants), 1),
                         "executables": len(ids),
                         "executables_sha256": hashlib.sha256("\n".join(sorted(ids)).encode()).hexdigest()})
        keys[fid] = fam_keys
        owner_of[fid] = b.key
        mapping[b.key] = {"family": fid, "family_sha256": S.spec_hash(b.family), "sign": b.family["sign"],
                          "hypotheses": hyps}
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
    return {"mapping_version": C.MAPPING_VERSION, "catalogue_sha256": doc["_sha256"], "batch": doc["batch"],
            "channel": doc["channel"], "rows": rows, "totals": tot, "by_domain": dict(sorted(by_domain.items())),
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
                f"`{ids[f['key']]}` · sign **{f['sign']}** · {f['mechanism_class']}", "",
                f"**Mechanism.** {f['mechanism'].strip()}", "",
                f"**Counterparty.** {f['counterparty'].strip()}", "",
                f"**Why it should persist.** {f['why_persist'].strip()}", "",
                f"**Kill condition.** {f['kill_condition'].strip()}", "",
                f"**Tail exposure.** {f['tail_exposure'].strip()}", "",
                f"**Data.** {f['data_note'].strip()}", ""]
        if f.get("near_existing"):
            out += [f"**Near existing work.** {f['near_existing'].strip()}", ""]
        rows = []
        for h in f["hypotheses"]:
            sig = h["signal"]
            grid = "; ".join(f"{k} {v}" for k, v in sorted(h["grid"].items()))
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
          "yes" if s.get("engine_reads_today") else "no") for d, s in sorted(data.items())]), ""]
    return "\n".join(out)


def outputs(path: Path) -> dict[Path, str]:
    doc = C.load(path)
    c = census(doc)
    n = doc["batch"]
    mp = {k: c[k] for k in ("mapping_version", "catalogue_sha256", "batch", "channel", "totals", "mapping")}
    docs = REPO / "docs" / "manhattan" / "families"
    return {C.HERE / f"batch_{n:02d}.mapping.json": json.dumps(mp, indent=1, sort_keys=True) + "\n",
            docs / f"BATCH_{n:02d}_CENSUS.md": census_markdown(c),
            docs / f"BATCH_{n:02d}.md": cards_markdown(doc, c)}


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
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
