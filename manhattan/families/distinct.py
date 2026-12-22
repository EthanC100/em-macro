"""Structural distinctness checks for the census (no data, no returns).

NA/1 (02-D21, adopted census-wide 2026-12-22). Hypothesis P is a near-alias of hypothesis H when either:
  - they have the same signal kind and the same driver, and their instrument sets overlap with Jaccard >= 0.5 or
    with an overlap coefficient |A and B| / min(|A|, |B|) >= 0.5 (a universe nested in a larger one: chat 04's N1);
  - P is H's mirror (same kind, driver and instrument overlap, opposite sign).
The driver is the signal's series, characteristic, calendar anchor, event source or spread driver, taken with its
transform class: level and z-score form one class, change the other. Pairs are compared per hypothesis-universe.
A restricted SR/1 hypothesis and its own parent are a declared relation (SR1_RULE), not a near-alias.
Flags on hypotheses already registered are reported to the master and are never dropped automatically.

CF/1 (02-D20, 2026-12-22). A hypothesis is excluded when its signal is a core-factor characteristic on that
factor's domain, in any time-series or cross-sectional form. The core factors are chat 01's CORE_FACTORS_DRAFT
(claude/m01-sim-recovery): per domain carry, trend, value and buy-and-hold, plus ES buy-and-hold. Forward hedging
regresses every family on them, so a replica hedges to about zero.
"""
from __future__ import annotations

import itertools
import re
from collections import defaultdict

from manhattan import spec as S

from . import catalogue as C

NA1_JACCARD = 0.5
NA1_OVERLAP = 0.5                   # chat 04's N1 (accepted): a nested universe is a near-alias too
TRANSFORM_CLASS = {"level": "level", "zscore": "level", "change": "change"}

# CF/1: core-factor characteristic classes, by catalogue domain (CORE_FACTORS_DRAFT table 1). EM rates are hedged on
# FX and DM-rates carry and buy-and-hold.
CF1_DOMAINS = {
    "commodities_daily": ("carry", "trend", "value", "buy_and_hold"),
    "gold_daily": ("carry", "trend", "value", "buy_and_hold"),
    "dm_rates_daily": ("carry", "trend", "value", "buy_and_hold"),
    "fx_daily": ("carry", "trend", "value", "buy_and_hold"),
    "em_rates_daily": ("carry", "buy_and_hold"),
}
# Characteristic names (the middle part of a norgate_cumret:<char>:<root> reference, or a fam_xs/fam_own
# characteristic) that ARE a core-factor characteristic.
CF1_CHARACTERISTICS = {
    "carry": "carry",            # front against next, annualised (futures); short-rate differential (FX)
    "slope12": "carry",
    "mom": "trend",              # own past return over 1-12 months, in any weighting
    "tsmom": "trend",
    "lhr": "value",              # minus the 5-year return (AMP 2013)
    "ppp5y": "value",
    "yield5y": "value",
    "long": "buy_and_hold",
}
# Declared series that are a carry characteristic when read as a level (a short-rate differential, a policy-rate
# level): read as a change they are a policy cycle, not carry.
CF1_CARRY_LEVEL_SERIES = frozenset({"cb_policy_rate", "rate_diff_2y", "short_rate_diff"})
# The panels' own-price sources (futures cumulative returns, FX spot): an own-price ref on any of them is "own".
PRICE_SOURCES = frozenset({"norgate_cumret", "h10_logfx", "em_fx_spot"})
TREND_MIN_LOOKBACK = 21          # an own-return signal over 1 to 12 months is trend; shorter is reversal/noise


def _refs(sig: dict) -> list[tuple[str, str]]:
    return list((sig.get("series") or {}).items())


def driver_key(h: dict) -> tuple:
    """The driver of a hypothesis spec or catalogue hypothesis (NA/1)."""
    sig = h["signal"]
    k = sig["kind"]
    tc = TRANSFORM_CLASS.get(sig.get("transform"), sig.get("transform"))
    if k == "scheduled_window":
        return (k, sig.get("anchor"), sig.get("calendar"))
    if k == "signed_window":
        return (k, sig.get("anchor"), sig.get("driver"), tc)
    if k == "event_window":
        return (k, sig.get("event_source"), sig.get("anchor_rule"))
    if k == "spread_ts":
        return (k, sig.get("driver"), tc)
    refs = _refs(sig)
    vals = {r for _, r in refs}
    if len(vals) == 1:
        norm = vals
    else:
        norm = set()
        for lab, r in refs:
            parts = r.split(":")
            norm.add(":".join(parts[:-1] + ["<own>"]) if len(parts) > 1 else r)
    return (k, tuple(sorted(norm)), tc)


def _instruments(doc: dict, u: str, hyp: dict) -> frozenset:
    if u in doc["universes"]:
        return frozenset(doc["universes"][u]["instruments"])
    return frozenset((hyp.get("restricted") or {}).get("kept") or ())


def na1_pairs(doc: dict) -> list[dict]:
    """Every near-alias pair (NA/1) among the census's hypothesis-universes, sorted."""
    items = []
    for b in C.build(doc):
        for hyp, _ in b.hypotheses:
            hid = S.spec_id(hyp)
            parent = (hyp.get("restricted") or {}).get("parent")
            for u in hyp["bindings"]["universe_id"]:
                items.append((b.key, hid, parent, u, _instruments(doc, u, hyp), driver_key(hyp),
                              b.family["sign"], hyp))
    by_driver = defaultdict(list)
    for it in items:
        by_driver[it[5]].append(it)
    out = []
    for drv, group in by_driver.items():
        for a, c in itertools.combinations(group, 2):
            if a[1] == c[1] or a[2] == c[1] or c[2] == a[1] or (a[2] and a[2] == c[2]):
                continue                       # one hypothesis's universes; SR/1 children and their parent
            inter, union = len(a[4] & c[4]), len(a[4] | c[4])
            small = min(len(a[4]), len(c[4]))
            if union and (inter / union >= NA1_JACCARD or (small and inter / small >= NA1_OVERLAP)):
                exempt = permanently_unservable(doc, a[7], a[3]) or permanently_unservable(doc, c[7], c[3])
                out.append({"a": f"{a[0]} {a[3]}", "b": f"{c[0]} {c[3]}", "kind": drv[0],
                            "jaccard": round(inter / union, 3), "overlap": round(inter / small, 3),
                            "relation": "mirror" if a[6] != c[6] else "same sign",
                            **({"exempt": "a member is permanently unservable"} if exempt else {})})
    return sorted(out, key=lambda r: (r["a"], r["b"]))


def effective_horizon(window: int, h: dict, tc: str) -> int:
    """The longest return span a ret<window> signal ranks on (chat 04's B8-1): the level transform averages the
    window-row return over ``lookback`` rows, so it spans window + lookback - 1 rows; the change transform differences
    it over ``lookback`` rows, so window + lookback."""
    g = h.get("grid") or h.get("grid_ladder") or {}
    L = max(g.get("lookback") or [1])
    return window + L - 1 if tc == "level" else window + L


def _is_own(label: str, ref: str) -> bool:
    """A ref to the instrument's own price on any panel (chat 04's N2): ``<source>:<x>`` with ``x`` the label, its
    draft Norgate root or its FX spot pair (``FX_EURUSD`` for EUR)."""
    parts = ref.split(":")
    if len(parts) != 2 or parts[0] not in PRICE_SOURCES:
        return False
    from . import hte_bundles as HB
    return parts[1] in {label, HB.DRAFT_NORGATE_ROOTS.get(label)}


def ts_xs_pairs(doc: dict) -> list[dict]:
    """N5 (chat 04, report only): a series_ts and a series_xs hypothesis on the same driver and overlapping
    instruments (Jaccard or overlap coefficient >= 0.5). The time-series and the cross-sectional use of one driver
    are different hypotheses (NA/1 compares like kinds), so these pairs are listed, never blocked."""
    items = []
    for b in C.build(doc):
        for hyp, _ in b.hypotheses:
            k = hyp["signal"]["kind"]
            if k not in ("series_ts", "series_xs"):
                continue
            drv = driver_key(hyp)[1:]
            for u in hyp["bindings"]["universe_id"]:
                items.append((b.key, k, u, _instruments(doc, u, hyp), drv))
    out = []
    for a, c in itertools.combinations(items, 2):
        if a[1] == c[1] or a[4] != c[4]:
            continue
        inter, union, small = len(a[3] & c[3]), len(a[3] | c[3]), min(len(a[3]), len(c[3]))
        if union and (inter / union >= NA1_JACCARD or (small and inter / small >= NA1_OVERLAP)):
            ts, xs = (a, c) if a[1] == "series_ts" else (c, a)
            out.append({"series_ts": f"{ts[0]} {ts[2]}", "series_xs": f"{xs[0]} {xs[2]}",
                        "driver": " ".join(map(str, ts[4]))})
    return sorted(out, key=lambda r: (r["series_ts"], r["series_xs"]))


def cf1_class(h: dict, domain: str) -> str | None:
    """The core-factor class a hypothesis's signal replicates on its domain, or None (CF/1)."""
    allowed = CF1_DOMAINS.get(domain, ())
    sig = h["signal"]
    cls = None
    chars = sig.get("characteristic")
    for c in ([chars] if isinstance(chars, str) else list(chars or [])):
        cls = cls or CF1_CHARACTERISTICS.get(c)
    tc = TRANSFORM_CLASS.get(sig.get("transform"), sig.get("transform"))
    refs = _refs(sig)
    if sig["kind"] in ("series_ts", "series_xs") and refs:
        mids = {r.split(":")[1] for _, r in refs if r.count(":") == 2}          # any panel's characteristic
        for m in mids:
            cls = cls or CF1_CHARACTERISTICS.get(m)
            ret = re.fullmatch(r"ret(\d+)", m)                # an own N-row return: trend from 21 rows up
            if ret and effective_horizon(int(ret.group(1)), h, tc) >= TREND_MIN_LOOKBACK:
                cls = cls or "trend"
        srcs = {r.split(":")[0] for _, r in refs}
        if srcs <= CF1_CARRY_LEVEL_SERIES and tc == "level":
            cls = cls or "carry"
        own = all(_is_own(lab, r) for lab, r in refs)
        look = (h.get("grid") or {}).get("lookback") or []
        if own and tc == "change" and any(x >= TREND_MIN_LOOKBACK for x in look):
            cls = cls or "trend"
    if sig.get("kind") == "constant" or sig.get("direction") == "always_long":
        cls = cls or "buy_and_hold"
    return cls if cls in allowed else None


def cf1_flags(doc: dict) -> list[dict]:
    """Every hypothesis CF/1 excludes."""
    out = []
    for f in doc["families"]:
        for i, h in enumerate(f["hypotheses"]):
            if C.is_retired(f, h):
                continue
            c = cf1_class(h, h["domain"])
            if c:
                out.append({"key": f["key"], "hypothesis": i, "domain": h["domain"], "class": c})
    return out


# NA/1 pairs among hypotheses already registered: reported to the master (02-D21), never dropped automatically. The
# manual list is empty: pairs with a permanently unservable member are exempt by rule (na1_exempt), and any other pair
# fails the census test.
NA1_REPORTED: frozenset = frozenset()


def permanently_unservable(doc: dict, hyp: dict, universe: str) -> bool:
    """A hypothesis-universe that can never run, structurally: an instrument whose root is outside the Norgate
    subscription (or unmapped, such as the delisted LBS), a declared series chat 03 serves only under licence, or one
    its source never publishes (NOT_PUBLISHED: CFTC's TFF for SEK and NOK).
    Computed from the current sets, so the exemption lifts by itself if the member becomes servable."""
    from . import hte_bundles as HB
    for ins in _instruments(doc, universe, hyp):
        if ins in HB.UNMAPPED or HB.DRAFT_NORGATE_ROOTS.get(ins) in HB.NOT_IN_SUBSCRIPTION:
            return True
    for lab, ref in _refs(hyp["signal"]):
        x = HB.SERVED.get(HB.served_key(ref, lab)) or {}
        if x.get("kind") == "unserved" and (x.get("reason") == "licensed" or HB.served_key(ref, lab) in HB.NOT_PUBLISHED):
            return True
    return False


def report(doc: dict) -> str:
    pairs, flags = na1_pairs(doc), cf1_flags(doc)
    out = ["# Distinctness checks (NA/1, CF/1)", "",
           "Generated by `python -m manhattan.families.distinct`; do not edit by hand. Rules in "
           "`manhattan/families/distinct.py`. Structural only: no data and no returns are read.", "",
           f"**NA/1 near-alias pairs: {len(pairs)}.** Pairs among registered hypotheses are reported to the master "
           "and never dropped automatically (02-D21).", "",
           "| hypothesis-universe | hypothesis-universe | kind | Jaccard | relation | status |", "|---|---|---|---|---|---|"]
    for p in pairs:
        st = ("exempt: " + p["exempt"]) if p.get("exempt") else \
            ("reported (registered)" if (p["a"], p["b"]) in NA1_REPORTED else "NEW")
        out.append(f"| {p['a']} | {p['b']} | {p['kind']} | {p['jaccard']} | {p['relation']} | {st} |")
    tx = ts_xs_pairs(doc)
    out += ["", f"**N5 (report only): a series_ts and a series_xs on the same driver: {len(tx)} pairs.** Different "
            "hypotheses (one times a market, the other ranks markets), listed for the reviewer, not blocked.", "",
            "| series_ts | series_xs | driver |", "|---|---|---|"]
    out += [f"| {p['series_ts']} | {p['series_xs']} | {p['driver']} |" for p in tx]
    out += ["", "**Retired before any freeze** (`catalogue.RETIRED`; left out of the census, the converter and these "
            "checks):", ""]
    out += [f"- {k} {u}: {why}" for (k, u), why in sorted(C.RETIRED.items())] or ["- none"]
    out += ["", f"**CF/1 core-factor replicas: {len(flags)}.**", ""]
    out += [f"- {x['key']} h{x['hypothesis']} ({x['domain']}): {x['class']}" for x in flags] or ["- none"]
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    import sys
    from . import census as N
    from . import hte_bundles as HB
    text = report(C.with_density(N.merged(C.load(HB.LATEST)), "dense"))
    if "--write" in sys.argv:
        (N.REPO / "docs" / "manhattan" / "families" / "DISTINCTNESS.md").write_text(text, encoding="utf-8")
    print(text)
