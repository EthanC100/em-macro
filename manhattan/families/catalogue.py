"""Family catalogue: the versioned mapping mechanism -> family -> hypothesis -> variant -> executable (chat 02).

A catalogue file (``manhattan/families/batch_NN.yaml``) is the human-authored source. This module turns it into
Manhattan specs with content-addressed identities (``manhattan.spec``):

    family       AF-   one mechanism, one predicted sign, one named counterparty      (catalogue key ``B1-F01``)
    hypothesis   AH-   the family in one domain and universe, with its declared grid   (contains the family hash)
    variant      AV-   one grid point, ``channel: adaptive``                           (contains the hypothesis hash)
    binding      XB-   a variant bound to a universe, a cost model and a sizing rule   (code-free; S13 section 3)
    executable   AX-   a binding at one code version                                   (manhattan.spec.executable)

**Stable identities.** Every ID is a hash of content. Prose that is identity (mechanism, counterparty, sign, kill
condition, tail exposure) is in the family spec, so editing it is a new family; layout, comments and the order of
families in the file are not. The **mapping** (catalogue key -> IDs, with counts) is written to
``batch_NN.mapping.json`` together with the mapping version and the catalogue's SHA-256; a test fails if the
committed mapping is not what the catalogue produces, so an ID can never change silently.

**Channel.** Everything here was written by a Claude session that is not the isolated blind generator
(ARCHITECTURE section 5.1). Every family and variant is ``channel: adaptive``: **zero evidential weight on reserve
history** (PROTOCOL_v3.1 section 5.3; ``manhattan.ledger.evidential_weight``). Forward observations after a
family's own freeze carry weight. ``build`` refuses any other channel.

**Executables are compute, not evidence.** The family portfolio (PROTOCOL section 1) uses one *primary* executable
per variant. The other bindings (cost stress, sizing, a liquid core universe) are robustness computations of the
same variant: they add executables, never a test, a variant or a family.

Nothing here reads data, registers, freezes or runs anything.
"""
from __future__ import annotations

import copy
import hashlib
import json
import math
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from manhattan import spec as S
from manhattan.availability import AvailabilityError, validate_source
from manhattan.ops import compiler as OC

from . import columns as DC
from . import kinds as K

MAPPING_VERSION = "m02-map/1"
HERE = Path(__file__).resolve().parent
CHANNEL = "adaptive"
DOMAINS = ("fx_daily", "dm_rates_daily", "em_rates_daily", "commodities_daily", "gold_daily")
TRACKS = (None, "commodities", "rates")
COST_MODELS = tuple(k for k in OC.COST_MODELS if k != "C0")      # zero cost is never a campaign binding
SIZINGS = tuple(OC.SIZING)

# PR #115 (draft, unmerged) kinds, transcribed from docs/manhattan/ops/SIGNAL_KINDS.md on that branch. Validated here
# by parameter name and range only; they compile once PR #115 merges.
PR115 = {
    "scheduled_window": {"entry_sessions": ("int", 0, 60), "exit_offset": ("int", 0, 60),
                         "reversal_sessions": ("int", 0, 60)},
    "event_window": {"entry_delay_sessions": ("int", 0, 60), "hold_sessions": ("int", 1, 250)},
}
PR115_FIXED = {"scheduled_window": ("anchor",), "event_window": ("event_source", "anchor_rule")}
ALL_KINDS = K.KINDS + tuple(PR115)


class CatalogueError(ValueError):
    pass


def _h(obj) -> str:
    return hashlib.sha256(S.canonical_bytes(obj)).hexdigest()


# ---------------------------------------------------------------- loading and checking

def load(path: Path) -> dict:
    """Read a catalogue. ``inherit: batch_01.yaml`` takes that file's universes and data (a key defined in both
    with different content is refused) and its families' hashes, so ``parent`` can name an earlier family."""
    raw = Path(path).read_bytes()
    doc = yaml.safe_load(raw)
    if not isinstance(doc, dict):
        raise CatalogueError("a catalogue is a mapping")
    doc["_sha256"] = hashlib.sha256(raw).hexdigest()
    doc["_parents"] = {}
    doc["_own_data"] = sorted(doc.get("data") or {})
    doc["_base_families"] = []
    if doc.get("inherit"):
        base = load(Path(path).parent / doc["inherit"])
        for part in ("universes", "data"):
            own = doc.get(part) or {}
            for k, v in base.get(part, {}).items():
                if k in own and own[k] != v:
                    raise CatalogueError(f"{part} {k} is redefined differently from {doc['inherit']}")
            doc[part] = {**base.get(part, {}), **own}
        doc["_inherited_sha256"] = base["_sha256"]
        doc["_base_families"] = base["_base_families"] + [{**f, "_batch": base["batch"]} for f in base["families"]]
        doc["_base_density"] = None
        doc["_parents"] = {**base["_parents"],
                           **{f["key"]: S.spec_hash(family_spec(f, base["batch"], base["_parents"]))
                              for f in base["families"]}}
    return doc


# 02-D1 is open: a batch may declare ``grid_ladder`` (every value an axis may take, in order) instead of ``grid``.
# ``with_density`` picks an evenly spaced subset of every ladder so that each grid has about ``DENSITIES[d]`` points
# (never more), deterministically. Either answer to 02-D1 fills the grids without rewriting a family.
DENSITIES = {"coarse": 26, "dense": 100}


def _pick(values: list, k: int) -> list:
    n = len(values)
    if k >= n:
        return list(values)
    if k == 1:
        return [values[(n - 1) // 2]]
    idx = sorted({round(i * (n - 1) / (k - 1)) for i in range(k)})
    return [values[i] for i in idx]


def resolve_grid(ladder: dict, target: int) -> dict:
    """Counts per axis grown one at a time (the axis least filled in proportion first, ties by name) while the
    product stays at or under ``target``; each axis then takes evenly spaced values including both ends."""
    names = sorted(ladder)
    k = {a: 1 for a in names}
    while True:
        best = None
        for a in names:
            if k[a] >= len(ladder[a]):
                continue
            prod = math.prod(k[b] + (b == a) for b in names)
            if prod > target:
                continue
            key = (k[a] / len(ladder[a]), a)
            if best is None or key < best[0]:
                best = (key, a)
        if best is None:
            break
        k[best[1]] += 1
    return {a: _pick(list(ladder[a]), k[a]) for a in names}


def with_density(doc: dict, density: str | None) -> dict:
    """A copy of ``doc`` whose ladder hypotheses have a ``grid`` at ``density`` (``coarse`` or ``dense``)."""
    out = copy.deepcopy(doc)
    if density is None:
        return out
    if density not in DENSITIES:
        raise CatalogueError(f"density must be one of {sorted(DENSITIES)}")
    for f in out.get("families") or []:
        for h in f.get("hypotheses") or []:
            if "grid_ladder" in h:
                h["grid"] = resolve_grid(h["grid_ladder"], DENSITIES[density])
    out["_density"] = density
    return out


def with_target(doc: dict, target: int) -> dict:
    """``with_density`` for any target number of points per hypothesis (the census's path table uses 200, the cap)."""
    out = copy.deepcopy(doc)
    for f in out.get("families") or []:
        for h in f.get("hypotheses") or []:
            if "grid_ladder" in h:
                h["grid"] = resolve_grid(h["grid_ladder"], target)
    out["_density"] = f"target_{target}"
    return out


def uses_ladders(doc: dict) -> bool:
    return any("grid_ladder" in h for f in doc.get("families") or [] for h in f.get("hypotheses") or [])


def _check_pr115(kind: str, params: dict) -> list[str]:
    errs = []
    for k, (t, lo, hi) in PR115[kind].items():
        if k not in params:
            errs.append(f"{kind}: missing {k}")
        elif isinstance(params[k], bool) or not isinstance(params[k], int) or not lo <= params[k] <= hi:
            errs.append(f"{kind}.{k}: a whole number from {lo} to {hi} is required")
    extra = set(params) - set(PR115[kind]) - set(PR115_FIXED[kind])
    if extra:
        errs.append(f"{kind}: unknown parameters {sorted(extra)}")
    return errs


def _anchor_known(anchor: str, record_sources: set) -> bool:
    if anchor in K.ANCHORS:
        return True
    return anchor.startswith("record:") and anchor[len("record:"):] in record_sources


def check(doc: dict) -> list[str]:
    """Every problem in a catalogue (empty when it builds)."""
    errs = []
    if doc.get("channel") != CHANNEL:
        errs.append(f"channel must be {CHANNEL!r}: these families were not written in the isolated blind channel")
    data, unis = doc.get("data") or {}, doc.get("universes") or {}
    for did, src in data.items():
        try:
            validate_source({"name": did, **{k: v for k, v in src.items() if k in
                                             ("frequency", "period_label", "availability", "publication_lag_days")}})
        except AvailabilityError as e:
            errs.append(f"data {did}: {e}")
        if src.get("licence") not in ("public", "licensed", "unknown"):
            errs.append(f"data {did}: licence must be public, licensed or unknown")
    record_sources = {d for d, s in data.items() if s.get("record_source")}
    for uid, u in unis.items():
        if u.get("domain") not in DOMAINS:
            errs.append(f"universe {uid}: domain must be one of {DOMAINS}")
        if u.get("track", None) not in TRACKS:
            errs.append(f"universe {uid}: track must be one of {TRACKS}")
        if not u.get("instruments"):
            errs.append(f"universe {uid}: instruments required")
    seen = set()
    for f in doc.get("families") or []:
        key = f.get("key")
        if key in seen:
            errs.append(f"{key}: duplicate key")
        seen.add(key)
        fam = {k: f.get(k) for k in S.FAMILY_REQUIRED}
        errs += [f"{key}: {e}" for e in S.validate_family({"level": "family", **fam})]
        for fld in ("title", "why_persist", "data_note"):
            if not f.get(fld):
                errs.append(f"{key}: {fld} required")
        if f.get("parent") and f["parent"] not in doc.get("_parents", {}):
            errs.append(f"{key}: parent {f['parent']} is not a family of an inherited batch")
        for i, h in enumerate(f.get("hypotheses") or []):
            errs += [f"{key}.h{i}: {e}" for e in _check_hypothesis(h, data, unis, record_sources)]
        if not f.get("hypotheses"):
            errs.append(f"{key}: at least one hypothesis")
    return errs


def _check_hypothesis(h: dict, data: dict, unis: dict, record_sources: set) -> list[str]:
    errs = []
    u = unis.get(h.get("universe"))
    if u is None:
        return [f"universe {h.get('universe')!r} is not declared"]
    for alt in h.get("alt_universes") or []:
        if alt not in unis:
            errs.append(f"alt universe {alt!r} is not declared")
        elif set(unis[alt]["instruments"]) - set(u["instruments"]):
            errs.append(f"alt universe {alt} must be a subset of {h['universe']}")
    if u["domain"] != h.get("domain"):
        errs.append(f"universe {h['universe']} is in {u['domain']}, the hypothesis in {h.get('domain')}")
    for d in h.get("data") or []:
        if d not in data:
            errs.append(f"data {d!r} is not declared")
    if not h.get("data"):
        errs.append("data required")
    if h.get("cost_model") not in COST_MODELS:
        errs.append(f"cost_model must be one of {COST_MODELS}")
    sig = h.get("signal") or {}
    kind = sig.get("kind")
    if kind not in ALL_KINDS:
        return errs + [f"signal kind must be one of {ALL_KINDS}"]
    declared = set(h.get("data") or [])

    def src_ok(name, what):
        if not isinstance(name, str) or name.split(":")[0] not in declared:
            errs.append(f"{what} {name!r} must name a declared data source of the hypothesis (data or data:column)")

    ins = set(u["instruments"])
    if kind in ("series_ts", "series_xs"):
        ser = sig.get("series") or {}
        if set(ser) != ins:
            errs.append(f"{kind}.series must map every instrument of {h['universe']} and only those")
        for v in ser.values():
            src_ok(v, "series")
    if kind in ("spread_ts", "signed_window"):
        src_ok(sig.get("driver"), "driver")
    if kind == "spread_ts":
        legs = sig.get("legs") or {}
        if not legs or set(legs) - ins or any(not isinstance(r, (int, float)) or r == 0 for r in legs.values()):
            errs.append("spread_ts.legs must map instruments of the universe to non-zero ratios")
    if kind in PR115 and not sig.get("instruments"):
        errs.append(f"{kind}.instruments required (an instrument name, 'all', or for event_window a mapping)")
    if kind == "scheduled_window":
        if not _anchor_known(sig.get("anchor", ""), record_sources):
            errs.append(f"scheduled_window.anchor {sig.get('anchor')!r} is neither a rule anchor nor record:<source>")
    if kind == "signed_window" and sig.get("anchor") is not None and "anchor" not in (h.get("grid") or {}):
        if sig["anchor"] not in K.ANCHORS:
            errs.append(f"signed_window.anchor {sig['anchor']!r} is not a rule anchor")
    if kind == "event_window" and sig.get("event_source") not in record_sources:
        errs.append("event_window.event_source must be a declared record source")
    if "grid" not in h and "grid_ladder" in h:
        return errs + ["grid_ladder needs a density (02-D1): build with with_density(doc, 'coarse' or 'dense')"]
    grid = h.get("grid")
    try:
        points = S.enumerate_grid(grid)
    except S.SpecError as e:
        return errs + [str(e)]
    wiring = {"series", "legs", "driver", "instruments", "description", "quote_convention"}
    fixed = {k: v for k, v in sig.items() if k not in wiring | {"kind"}}
    for p in points:
        params = {**fixed, **p}
        if set(fixed) & set(p):
            errs.append(f"parameters both fixed and varied: {sorted(set(fixed) & set(p))}")
            break
        pe = _check_pr115(kind, params) if kind in PR115 else K.check_params(kind, params)
        if pe:
            errs += pe
            break
    if not isinstance(h.get("horizon_sessions"), int) or h["horizon_sessions"] < 1:
        errs.append("horizon_sessions (the longest prediction horizon of the grid, in sessions) required")
    return errs


# ---------------------------------------------------------------- building specs

@dataclass
class Built:
    key: str
    family: dict
    hypotheses: list = field(default_factory=list)          # (hypothesis spec, [variant specs], [binding tuples])


def family_spec(f: dict, batch: int, parents: dict | None = None) -> dict:
    extra = {"parent_family": parents[f["parent"]]} if f.get("parent") else {}
    return S.family(**extra,
        mechanism=f["mechanism"].strip(), mechanism_class=f["mechanism_class"], sign=f["sign"],
        counterparty=f["counterparty"].strip(), kill_condition=f["kill_condition"].strip(),
        tail_exposure=f["tail_exposure"].strip(), title=f["title"].strip(), why_persist=f["why_persist"].strip(),
        channel=CHANNEL, author="chat 02 (Claude), non-isolated session", catalogue_batch=batch)


def _contract(did: str, src: dict) -> dict:
    out = {"name": did}
    for k in ("frequency", "period_label", "availability", "publication_lag_days"):
        if k in src:
            out[k] = src[k]
    return out


def hypothesis_spec(fam: dict, h: dict, doc: dict, **extra) -> dict:
    u = doc["universes"][h["universe"]]
    return S.hypothesis(
        fam, domain=h["domain"], track=u.get("track"),
        data_sources=[_contract(d, doc["data"][d]) for d in sorted(h["data"])],
        signal=h["signal"], frequency="D", horizon_sessions=h["horizon_sessions"],
        universe_instruments=sorted(u["instruments"]),
        primary_binding={"universe_id": h["universe"], "cost_model_id": h["cost_model"], "sizing_id": "VT10"},
        bindings={"universe_id": sorted([h["universe"], *(h.get("alt_universes") or [])]),
                  "cost_model_id": list(COST_MODELS), "sizing_id": list(SIZINGS)},
        grid=h["grid"],
        **({"derived_columns": cols} if fam.get("catalogue_batch") != 1
           and (cols := DC.contract_block(h, u["instruments"])) else {}), **extra)
# Batch 1's identities are fixed (02-D5): its derived columns' formulas are in columns.py (BATCH1_FORMULAS lists
# them with their hashes) but do not enter its AH ids. Every later batch records them in derived_columns.


def variant_specs(hyp: dict) -> list[dict]:
    return [S.variant(hyp, p, channel=CHANNEL, source=MAPPING_VERSION) for p in S.enumerate_grid(hyp["grid"])]


# The campaign's compute-only binding policy (02-D1 dense, 02-D2: bindings close the gap to about 1,000,000). It
# extends each hypothesis's declared bindings (its universes, C2/C5/C10 bp, EW/VT10) with a cost stress, two more
# volatility targets and two longer execution lags. Only the primary binding (declared universe and cost slot, VT10,
# lag 1) enters a family portfolio. Bindings at lag 1 keep the identity they had before this policy existed.
# Cost and sizing labels (consistency audit R2-R3): the primary binding's cost slot is evaluated with chat 03's E11
# cost model at multiplier 1; the flat C-levels (C2/C5/C10/C20 bp) of the other bindings are robustness bindings.
# VT10 is E7, the primary sizing (02-D10); EW is "equal"; VT5 and VT20 (and HTE's unit_risk) are robustness.
BINDING_POLICY = {"version": "m02-bind/1", "extra_cost_model_id": ("C20BP",), "extra_sizing_id": ("VT5", "VT20"),
                  "execution_lag": (1, 2, 3)}


def binding(variant: dict, universe_id: str, cost_model_id: str, sizing_id: str, execution_lag: int = 1, *,
            variant_hash: str | None = None) -> dict:
    """``variant_hash``: the variant's spec hash when the caller already has it (bindings_of hashes each variant
    once, not once per binding); it must be ``S.spec_hash(variant)``."""
    b = {"level": "binding", "variant": variant_hash or S.spec_hash(variant), "universe_id": universe_id,
         "cost_model_id": cost_model_id, "sizing_id": sizing_id}
    if execution_lag != 1:
        b["execution_lag"] = execution_lag
    return b


_PLAIN = frozenset({str, int})


def binding_id(b: dict) -> str:
    """``XB-`` + the binding's spec hash. A binding whose keys and values are ASCII strings or integers is already
    in canonical form (``S._canon`` would only NFC-normalise strings, a no-op on ASCII, and keep integers), so its
    canonical bytes are the sorted compact JSON directly; anything else goes through ``S.canonical_bytes``. The
    result is the same hash either way (tests/test_manhattan_families.py checks it)."""
    if set(map(type, b.values())) <= _PLAIN and set(map(type, b)) <= _PLAIN:
        raw = json.dumps(b, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        if raw.isascii():
            return "XB-" + hashlib.sha256(raw.encode("ascii")).hexdigest()[:S.ID_HEX]
    return "XB-" + _h(b)[:S.ID_HEX]


def bindings_of(hyp: dict, variant: dict, policy: dict | None = BINDING_POLICY) -> list[dict]:
    """Every binding of a variant: the hypothesis's declared ones, extended by the campaign policy (None: declared
    only)."""
    b = hyp["bindings"]
    costs, sizes, lags = list(b["cost_model_id"]), list(b["sizing_id"]), [1]
    if policy:
        costs += [c for c in policy["extra_cost_model_id"] if c not in costs]
        sizes += [z for z in policy["extra_sizing_id"] if z not in sizes]
        lags = list(policy["execution_lag"])
    vh = S.spec_hash(variant)
    return [binding(variant, u, c, z, g, variant_hash=vh)
            for u in b["universe_id"] for c in costs for z in sizes for g in lags]


def is_primary(hyp: dict, b: dict) -> bool:
    p = hyp["primary_binding"]
    return (b["universe_id"], b["cost_model_id"], b["sizing_id"], b.get("execution_lag", 1)) == \
        (p["universe_id"], p["cost_model_id"], p["sizing_id"], 1)


SR1_RULE = ("SR/1 (02-D19, adopted 2026-12-22; chat 04's review W1-W6 applied; 02-D26 and 02-D27 applied): a "
            "hypothesis-universe blocked only because some instruments can never be served runs on the instruments that can, as a declared "
            "restricted hypothesis, when (a) its signal is separable by instrument (scheduled_window, event_window, "
            "series_ts, series_xs; never a spread), (b) at least two instruments (three for series_xs) and at least "
            "half of the universe remain, and (c) every dropped instrument's root is in NOT_IN_SUBSCRIPTION, "
            "delisted contracts excluded, or (02-D26) the declared series it reads is typed not_published by chat 03 "
            "(its source never publishes it), or (02-D27) typed no_pit_source by chat 03 (published, but with no "
            "point-in-time history, the proxy rejected by the master); the servable set is the panel after the requested re-export. A kept set "
            "equal to a universe the hypothesis already declares adds nothing. The restricted universe is "
            "<universe>~SR1[-<dropped>], registered right after its parent hypothesis. If a dropped instrument "
            "becomes served, the restricted hypothesis is retired (excluded from the census) before the next freeze "
            "and is never run beside the full universe.")


def sr1_name(u: str, dropped) -> str:
    """The content name of a restricted universe (chat 04's W2): ``U_DMXUS3~SR1[-JB]``."""
    return f"{u}~SR1[-{'-'.join(sorted(dropped))}]"


def sr1_universes(h: dict, doc: dict) -> list[tuple]:
    """(universe, kept instruments) for each of a hypothesis's universes that SR/1 restricts. Reads the catalogue
    and the instrument maps only: no data, no return, no outcome. A kept set equal to a universe the hypothesis
    already declares, or that any hypothesis of its family declares, is skipped (chat 04's W1: the same signal on
    the same instruments would be one strategy counted twice)."""
    from . import hte_bundles as HB
    own = [h["universe"], *(h.get("alt_universes") or [])]
    fam = next((live_hypotheses(f) for f in doc["families"] if any(x is h for x in f["hypotheses"])), [h])
    declared = {frozenset(doc["universes"][u]["instruments"])
                for x in fam for u in [x["universe"], *(x.get("alt_universes") or [])]}
    out = []
    for u in own:
        sub = HB._sr1_subset(h, HB.POST_REEXPORT_LAYOUT, HB.DRAFT_NORGATE_ROOTS, doc["universes"][u]["instruments"])
        if sub is not None and frozenset(sub) not in declared:
            declared.add(frozenset(sub))
            out.append((u, tuple(sub)))
    return out


def sr1_spec(fam: dict, h: dict, doc: dict, u: str, kept: tuple, parent: dict) -> dict:
    """The restricted hypothesis of SR/1 on universe ``u``: the parent's signal, grid and data on the kept
    instruments, universe ``<u>~SR1[-<dropped>]``, with the rule, the parent and the kept and dropped lists in its
    identity."""
    dropped = sorted(set(doc["universes"][u]["instruments"]) - set(kept))
    u2 = sr1_name(u, dropped)
    doc2 = {**doc, "universes": {**doc["universes"], u2: {**doc["universes"][u], "instruments": list(kept)}}}
    h2 = {**h, "universe": u2, "alt_universes": []}
    return hypothesis_spec(fam, h2, doc2, restricted={
        "rule": "SR/1", "rule_sha256": hashlib.sha256(SR1_RULE.encode()).hexdigest(),
        "parent": S.spec_id(parent), "parent_universe": u, "universe": u2, "kept": sorted(kept),
        "dropped": dropped})


# Hypotheses retired before any freeze (registered identities are never edited; a retired hypothesis is left out of
# the census, the converter and every check, and the record says why). Key: (family key, primary universe).
RETIRED = {
    ("B1-F25", "U_GOLD1"): "NA/1 near-alias of B2-F120 on U_GOLD1 (both GC on the equity-index change, Jaccard 1.0); "
                           "retired before any freeze, B2-F120 kept (master, 02-D21, 2026-12-22)",
}


# Families in the census that HTE cannot screen: their history exceeds the screen's warm-up, so only a long-history
# engine can run them (02-D24). They are counted in the census, never in the HTE-servable count, and the converter
# never emits a bundle for them (the screen's input holds no executable of theirs).
LONG_HISTORY = {
    "B7-F270": "return seasonality: a same-month mean over 5 to 20 years exceeds HTE's 260-row warm-up "
               "(manhattan.hte.templates.MAX_LOOKBACK); long-history engine only (02-D24, master 2026-12-22)",
}


def is_retired(f: dict, h: dict) -> bool:
    return (f["key"], h["universe"]) in RETIRED


def live_hypotheses(f: dict) -> list[dict]:
    """A family's hypotheses less the retired ones (RETIRED)."""
    return [h for h in f["hypotheses"] if not is_retired(f, h)]


def build(doc: dict) -> list[Built]:
    errs = check(doc)
    if errs:
        raise CatalogueError("; ".join(errs[:20]) + (f" (+{len(errs) - 20} more)" if len(errs) > 20 else ""))
    out = []
    for f in doc["families"]:
        fam = family_spec(f, f.get("_batch", doc["batch"]), doc.get("_parents"))
        b = Built(f["key"], fam)
        for h in live_hypotheses(f):
            hyp = hypothesis_spec(fam, h, doc)
            b.hypotheses.append((hyp, variant_specs(hyp)))
            for u, kept in sr1_universes(h, doc):            # SR/1: right after the parent (registration order)
                r = sr1_spec(fam, h, doc, u, kept, hyp)
                b.hypotheses.append((r, variant_specs(r)))
        out.append(b)
    return out


# ---------------------------------------------------------------- economic keys (S13 M1, prose excluded)

def economic_key(hyp: dict, sign: str, flip: bool = False) -> str:
    """Digest of what a hypothesis would trade: signal, grid, instruments, data, sign. No prose, no family hash."""
    s = sign if not flip else {"+": "-", "-": "+"}[sign]
    return _h({"signal": hyp["signal"], "grid": hyp["grid"], "instruments": hyp["universe_instruments"],
               "data": sorted(d["name"] for d in hyp["data_sources"]), "sign": s})
