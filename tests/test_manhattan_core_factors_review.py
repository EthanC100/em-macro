"""Chat 04's review of chat 01's core-factor code (claude/m01-sim-recovery @ c7046542, code 6846a18d; reverted off the
branch tip). Findings in docs/manhattan/CORE_FACTORS_CODE_REVIEW.md.

Strict xfails at c7046542: when one is fixed, its test passes and the strict mark fails the run, so the fix must
remove the mark. They skip where ``manhattan.factors.core`` is absent (this branch). Synthetic data only."""
from __future__ import annotations

import numpy as np
import pytest

core = pytest.importorskip("manhattan.factors.core")
TF = pytest.importorskip("test_manhattan_core_factors")          # chat 01's synthetic panel builders
from manhattan.engine import pit  # noqa: E402

CUT = np.datetime64("2014-06-30")


def _copy(store, keep=lambda n, p: np.ones(p.size, bool), scale=None):
    """A copy of a synthetic PitStore keeping ``keep(name, periods)`` and multiplying named series by ``scale``."""
    out = pit.PitStore(synthetic=True)
    for n in store.names():
        p, v, a = store._period[n], store._value[n], store._available[n]
        m = keep(n, p)
        f = (scale or {}).get(n, 1.0)
        out.add(n, p[m], v[m] * f, available=a[m])
    return out


@pytest.mark.xfail(strict=True, reason="C1: a live factor that cannot be computed at a month end goes flat and "
                                       "reports exact zeros as closed returns (draft §4: hold, then stop)")
def test_c1_a_factor_that_cannot_be_computed_never_reports_zeros():
    """Four of six markets stop publishing carry after June 2014, so fewer than 3 fresh signals remain. Draft §4: the
    factor holds its previous positions at the first failure and stops at the second; it is never filled with zero.
    The code returns no weights, the factor goes flat, and every later day closes at exactly 0.0."""
    store, markets = TF.build(gap=False)
    stale = _copy(store, lambda n, p: ~(n.startswith("carry.") & (n not in ("carry.A1", "carry.A2")) & (p > CUT)))
    s = core.factor_returns(TF.window(stale), core.FactorSpec("commodities.carry", "carry", tuple(markets.values())),
                            TF.START, TF.END)
    later = (s.days > np.datetime64("2014-12-01")) & (s.status == "closed")
    assert not (s.value[later] == 0.0).any(), f"{int((s.value[later] == 0.0).sum())} closed days at exactly 0"


@pytest.mark.xfail(strict=True, reason="C2: a market that stops trading stays in the factor; its sessions keep the "
                                       "factor open for ever (draft §4: it leaves at the next rebalance)")
def test_c2_a_market_that_stops_trading_leaves_at_the_next_rebalance():
    store, markets = TF.build(gap=False)
    dead = _copy(store, lambda n, p: ~((n in ("ret.A4", "px.A4")) & (p > CUT)))
    s = core.factor_returns(TF.window(dead), core.FactorSpec("commodities.bh", "bh_risk", tuple(markets.values())),
                            TF.START, TF.END)
    later = s.days > np.datetime64("2014-09-01")
    assert (s.status[later] == "closed").mean() > 0.9, {k: int((s.status[later] == k).sum()) for k in ("closed", "open")}


@pytest.mark.xfail(strict=True, reason="C3: DM-rates value ranks a yield change (ZN) against log price ratios; the "
                                       "factor's weights depend on the yield's units")
def test_c3_dm_value_does_not_depend_on_the_yield_units():
    """The draft values ZN by the 5-year change in the 10-year yield and the other bond futures by price ratio, in one
    cross-sectional ranking. The two are in different units (and the yield's own unit, per cent or decimal, is not
    pinned by the capture spec), so ZN's place in the ranking is a units artefact."""
    store, markets = TF.build(gap=False)
    days = markets["A1"].sessions
    y = 0.02 + 0.01 * np.sin(np.arange(days.size) / 400.0)
    store.add("y10.A1", days, y, lag_days=1)
    ms = dict(markets)
    ms["A1"] = core.Market("A1", days, cost=2e-4, value="yield")
    spec = core.FactorSpec("dm_rates.value", "value", tuple(ms[k] for k in sorted(ms)))
    t = np.datetime64("2016-06-30")
    w_dec = core.raw_weights(TF.window(store), spec, t)
    w_pct = core.raw_weights(TF.window(_copy(store, scale={"y10.A1": 100.0})), spec, t)
    assert w_dec == pytest.approx(w_pct), (w_dec, w_pct)
