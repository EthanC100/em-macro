"""Chat 04's review of chat 02's batch 7 and the NA/1 / CF/1 checks (claude/m02-families @ fb4a3ec). Findings in
docs/manhattan/BATCH_07_REVIEW.md.

Brought into chat 02's branch with N1-N3 fixed and their strict xfails removed (master accepted all three), plus
chat 04's D1 from its census dry run (claude/m04-hb-model @ 7c6632b, tests/test_manhattan_dryrun_census_review.py).
No data is read."""
from __future__ import annotations

import copy

import numpy as np
import pytest

D = pytest.importorskip("manhattan.families.distinct")
from manhattan.families import catalogue as C  # noqa: E402
from manhattan.families import census as N  # noqa: E402
from manhattan.families import hte_bundles as HB  # noqa: E402


def _doc():
    return copy.deepcopy(C.with_density(N.merged(C.load(HB.LATEST)), "dense"))


def test_n1_a_nested_universe_with_the_same_driver_is_a_near_alias():
    """A copy of B3-F185's abnormal-volume hypothesis on a nine-bond universe that contains all of U_UST4. For a
    per-market signal the larger hypothesis holds the smaller one's positions, so it is a near-alias; the overlap
    coefficient (|A and B| / min) is 1.0, the Jaccard 0.44."""
    doc = _doc()
    base = next(f for f in doc["families"] if f["key"] == "B3-F185")
    h = next(h for h in base["hypotheses"] if h["universe"] == "U_UST4")
    nine = ["TU", "FV", "TY", "US", "RX", "G", "OAT", "BTP", "CN"]
    doc["universes"]["U_REVIEW9"] = {**doc["universes"]["U_UST4"], "instruments": nine}
    series = {k: f"norgate_cumret:abvol_ret:{k}" for k in nine}
    fam = {**copy.deepcopy(base), "key": "B7-F299", "title": "Review copy: abnormal volume on nine bonds"}
    fam.pop("parent", None)
    fam["hypotheses"] = [{**copy.deepcopy(h), "universe": "U_REVIEW9", "alt_universes": [],
                          "signal": {**h["signal"], "series": series}}]
    doc["families"].append(fam)
    pairs = D.na1_pairs(doc)
    assert any({p["a"].split()[0], p["b"].split()[0]} == {"B3-F185", "B7-F299"} for p in pairs), pairs


def test_n2_fx_own_spot_momentum_is_a_trend_replica():
    """CF/1 says a core-factor characteristic is excluded 'in any time-series or cross-sectional form'. FX trend is T01
    on spot: a series_ts on each currency's own H.10 log change with look-backs of 21 to 126 sessions is that."""
    h = {"signal": {"kind": "series_ts", "transform": "change",
                    "series": {c: f"h10_logfx:{c}" for c in ("EUR", "JPY", "GBP", "AUD")}},
         "grid": {"lookback": [21, 63, 126]}}
    assert D.cf1_class(h, "fx_daily") == "trend"


def test_n3_an_unknown_characteristic_is_refused_not_computed_as_skew():
    cum = np.cumsum(np.random.default_rng(0).normal(0, 0.01, (400, 3)), axis=0)
    with pytest.raises((ValueError, KeyError)):
        HB._characteristic(cum, "seas", 252)


def test_d1_b7_f270_is_excluded_by_its_decision_not_by_accident():
    """Chat 04's D1: B7-F270 is out of the HTE input by 02-D24's rule (catalogue.LONG_HISTORY), whatever is served."""
    _, man = HB.convert(layout=HB.POST_REEXPORT_LAYOUT, root_map=HB.DRAFT_NORGATE_ROOTS, keys={"B7-F270"})
    rows = [r for r in man["rows"] if r["key"] == "B7-F270"]
    assert rows and all(not r["converted"] and "02-D24" in r["reason"] for r in rows), [r["reason"] for r in rows]


def test_d1_the_census_reports_registered_and_screened_totals_with_a_hash():
    """Chat 04's D1: the census gives the screened total (registered less 02-D24's long-history families) and the
    SHA-256 of the screened executables, which the stage runner checks."""
    import hashlib
    doc = _doc()
    c = N.census(doc)
    sc = c["screened"]
    assert sc["not_screened"] == ["B7-F270"]
    xb = set()
    for b in C.build(doc):
        if b.key in C.LONG_HISTORY:
            continue
        for hyp, vs in b.hypotheses:
            xb.update(C.binding_id(x) for v in vs for x in C.bindings_of(hyp, v))
    assert sc["executables"] == len(xb) == c["totals"]["executables"] - 6912
    assert sc["executables_sha256"] == hashlib.sha256("\n".join(sorted(xb)).encode()).hexdigest()
    assert sc["families"] == c["totals"]["families"] - 1


def test_n1_pairs_with_a_permanently_unservable_member_are_exempt_by_rule(monkeypatch):
    """Master's decision on N1's two pairs: a pair with a permanently unservable member (outside the subscription,
    unmapped, or licensed) is exempt by rule, and the exemption lifts by itself if that member becomes servable."""
    doc = _doc()
    pairs = D.na1_pairs(doc)
    assert D.NA1_REPORTED == frozenset()
    assert {(p["a"], p["b"]) for p in pairs if p.get("exempt")} == {("B1-F46 U_BASEMET2", "B7-F261 U_CNDEM4"),
                                                                    ("B2-F99 U_METAL_CN2", "B7-F262 U_CNDEM4")}
    assert not [p for p in pairs if not p.get("exempt")]
    monkeypatch.setattr(HB, "NOT_IN_SUBSCRIPTION", frozenset({"JB", "AH", "LBS"}))      # ALI subscribed
    assert not any(p.get("exempt") for p in D.na1_pairs(doc) if "B7-F261" in p["b"])
