"""Chat 04's review of chat 02's batch 7 and the NA/1 / CF/1 checks (claude/m02-families @ fb4a3ec). Findings in
docs/manhattan/BATCH_07_REVIEW.md.

Strict xfails at fb4a3ec: when one is fixed, its test passes and the strict mark fails the run, so the fix must remove
the mark. They skip where chat 02's modules are absent (this branch). No data is read."""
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


@pytest.mark.xfail(strict=True, reason="N1: NA/1's Jaccard >= 0.5 misses a hypothesis nested in a larger universe "
                                       "with the same driver (4 of 9 instruments: Jaccard 0.44)")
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


@pytest.mark.xfail(strict=True, reason="N2: CF/1 checks own-return trend only on norgate_cumret refs whose label is "
                                       "the root; an FX hypothesis on its own H.10 spot change over 1-6 months passes")
def test_n2_fx_own_spot_momentum_is_a_trend_replica():
    """CF/1 says a core-factor characteristic is excluded 'in any time-series or cross-sectional form'. FX trend is T01
    on spot: a series_ts on each currency's own H.10 log change with look-backs of 21 to 126 sessions is that."""
    h = {"signal": {"kind": "series_ts", "transform": "change",
                    "series": {c: f"h10_logfx:{c}" for c in ("EUR", "JPY", "GBP", "AUD")}},
         "grid": {"lookback": [21, 63, 126]}}
    assert D.cf1_class(h, "fx_daily") == "trend"


@pytest.mark.xfail(strict=True, reason="N3: _characteristic computes skewness for any name it does not know, so a "
                                       "new or misspelt characteristic becomes a silent phantom")
def test_n3_an_unknown_characteristic_is_refused_not_computed_as_skew():
    cum = np.cumsum(np.random.default_rng(0).normal(0, 0.01, (400, 3)), axis=0)
    with pytest.raises((ValueError, KeyError)):
        HB._characteristic(cum, "seas", 252)
