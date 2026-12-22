"""Core-factor return series (manhattan/factors/core.py) on synthetic panels: the definitions of CORE_FACTORS_DRAFT.md,
no look-ahead (a point-in-time probe: every value published after a cut-off is changed, and nothing known by the
cut-off may move), the K = 3 to K = 4 transition when value starts, and the calendar rules (K4, K6). Synthetic data
only; nothing is read from disk."""
from __future__ import annotations

import json
from datetime import date

import numpy as np
import pytest

from manhattan import roles
from manhattan.engine import pit
from manhattan.factors import core
from manhattan.factors.reproduce import TSMOM_K, ewma_vol

START = np.datetime64("2010-01-04")
END = np.datetime64("2016-12-30")
IDS = ("A1", "A2", "A3", "A4", "A5", "A6")
HOLIDAY = np.datetime64("2013-07-04")        # A2's exchange is closed: not a session of A2
GAP = np.datetime64("2013-09-17")            # A3 has a session but its mark is missing


def weekdays(a=START, b=END):
    d = np.arange(a, b + np.timedelta64(1, "D"), dtype="datetime64[D]")
    return d[np.is_busday(d)]


def build(*, tamper_after=None, gap=True, gap_cover="sum", seed=3):
    """A synthetic store and the markets: six commodity-like markets, returns published the next day, monthly carry
    published 15 days after the month, prices for value. ``tamper_after``: every value available after that day is
    replaced by a different number (the probe)."""
    rng = np.random.default_rng(seed)
    days = weekdays()
    store = pit.PitStore(synthetic=True)
    markets = {}
    trng = np.random.default_rng(99)

    def add(name, p, v, lag):
        p = np.asarray(p, dtype="datetime64[D]")
        v = np.asarray(v, dtype=float)
        a = p + np.timedelta64(lag, "D")
        if tamper_after is not None:
            late = a > tamper_after
            v = np.where(late, v * (1.0 + trng.uniform(0.05, 0.5, v.size)) + trng.uniform(0.001, 0.01, v.size), v)
        store.add(name, p, v, available=a)

    for j, k in enumerate(IDS):
        s = days[days != HOLIDAY] if k == "A2" else days
        r = rng.normal(0.0002 * (j - 2), 0.01 * (1 + 0.2 * j), s.size)
        px = 50.0 * np.exp(np.cumsum(r))
        p, rr = s.copy(), r.copy()
        if gap and k == "A3":
            g = int(np.flatnonzero(s == GAP)[0])
            rr[g + 1] = rr[g] + rr[g + 1] if gap_cover == "sum" else rr[g + 1]
            p, rr = np.delete(p, g), np.delete(rr, g)
        add(f"ret.{k}", p, rr, 1)
        add(f"px.{k}", s, px, 1)
        me = core.month_ends(s)
        add(f"carry.{k}", me, 0.02 * (j - 2.5) + rng.normal(0, 0.005, me.size), 15)
        markets[k] = core.Market(k, s, cost=2e-4, value="price")
    return store, markets


def window(store):
    return pit.diagnostic_window(store, START, END, role=roles.EXPLORATION, domain="core_factor_test")


@pytest.fixture(scope="module")
def panel():
    store, markets = build()
    w = window(store)
    specs = core.domain_specs("commodities", markets)
    series = {s.name: core.factor_returns(w, s, START, END) for s in specs}
    return store, markets, w, specs, series


# ------------------------------------------------------------------ definitions

def test_carry_is_long_the_top_third_and_short_the_bottom_third_at_inverse_volatility(panel):
    _, markets, w, specs, _ = panel
    t = np.datetime64("2012-06-29")
    carry = next(s for s in specs if s.kind == "carry")
    raw = core.raw_weights(w, carry, t)
    sig = {k: core.carry_signal(w, m, t) for k, m in markets.items()}
    vol = {k: core.market_vol(w, m, t) for k, m in markets.items()}
    order = sorted(sig, key=lambda k: (sig[k], k))
    assert set(raw) == set(order[:2]) | set(order[-2:])
    for k in order[:2]:
        assert raw[k] == pytest.approx(-(1 / vol[k]) / 2)
    for k in order[-2:]:
        assert raw[k] == pytest.approx((1 / vol[k]) / 2)
    # the signal is the last carry value known at t: May's value is published on 15 June, June's only in July
    p, v = w.as_of("carry.A1", t)
    assert p[-1] == np.datetime64("2012-05-31") and sig["A1"] == v[-1]


def test_value_by_price_is_amp_2013_and_needs_66_months(panel):
    _, markets, w, _, _ = panel
    m = markets["A4"]
    t = np.datetime64("2016-06-30")
    p, x = w.as_of("px.A4", t)
    lo, hi = core.add_months(t, -66), core.add_months(t, -54)
    want = np.log(x[(p >= lo) & (p <= hi)].mean() / x[-1])
    assert core.value_signal(w, m, t) == pytest.approx(want)
    assert np.isnan(core.value_signal(w, m, core.add_months(START, 65)))     # under 66 months of history


def test_value_by_ppp_subtracts_relative_inflation_and_by_yield_is_the_five_year_change():
    days = weekdays()
    store = pit.PitStore(synthetic=True)
    spot = np.linspace(1.4, 1.1, days.size)                 # USD per foreign unit: the foreign currency got cheaper
    store.add("px.F", days, spot, lag_days=1)
    months = core.month_ends(np.arange(START, END + np.timedelta64(1, "D"), dtype="datetime64[D]"))
    store.add("cpi.XX", months, 100 * 1.004 ** np.arange(months.size), lag_days=20)
    store.add("cpi.US", months, 100 * 1.002 ** np.arange(months.size), lag_days=15)
    y = np.linspace(0.02, 0.035, days.size)
    store.add("y10.B", days, y, lag_days=1)
    w = window(store)
    t = np.datetime64("2016-06-30")
    p, x = w.as_of("px.F", t)
    s_old = x[(p >= core.add_months(t, -66)) & (p <= core.add_months(t, -54))].mean()
    cf, vf = w.as_of("cpi.XX", t)
    cu, vu = w.as_of("cpi.US", t)
    assert cf[-1] == np.datetime64("2016-05-31")             # June's CPI is published only in July
    infl = np.log(vf[-1] / vf[-61]) - np.log(vu[-1] / vu[-61])
    ppp = core.Market("F", days, value="ppp", cpi="cpi.XX")
    assert core.value_signal(w, ppp, t) == pytest.approx(np.log(s_old / x[-1]) - infl)
    py, yy = w.as_of("y10.B", t)
    then = yy[py <= core.add_months(t, -60)][-1]
    assert core.value_signal(w, core.Market("B", days, value="yield"), t) == pytest.approx(yy[-1] - then)


def test_trend_is_t01_on_complete_months(panel):
    _, markets, w, specs, _ = panel
    t = np.datetime64("2011-11-30")
    trend = next(s for s in specs if s.kind == "trend")
    raw = core.raw_weights(w, trend, t)
    # by hand: monthly compounded returns of the complete months known at t (November's last mark is not yet known)
    p, r = w.as_of("ret.A5", t)
    months = p.astype("datetime64[M]")
    mr = np.array([np.prod(1 + r[months == mo]) - 1 for mo in np.unique(months) if mo < np.datetime64("2011-11")])
    assert np.allclose(core.monthly_returns(w, markets["A5"], t), mr)
    sigma = ewma_vol(mr)
    tr = np.mean([np.clip(mr[-k:].sum() / (sigma * np.sqrt(k / 12)), -2, 2) / 2 for k in TSMOM_K])
    assert raw["A5"] == pytest.approx(tr * 0.10 / sigma / len(raw))
    assert core.raw_weights(w, trend, np.datetime64("2010-11-30")) == {}       # under 12 complete months


def test_buy_and_hold_kinds():
    store, markets = build(gap=False)
    w = window(store)
    t = np.datetime64("2012-06-29")
    risk = core.raw_weights(w, core.FactorSpec("x.bh", "bh_risk", tuple(markets.values())), t)
    vol = {k: core.market_vol(w, m, t) for k, m in markets.items()}
    assert all(risk[k] == pytest.approx(1 / vol[k] / 6) for k in markets)
    equal = core.raw_weights(w, core.FactorSpec("fx.bh", "bh_equal", tuple(markets.values())), t)
    assert equal == {k: pytest.approx(1 / 6) for k in markets}


def test_each_live_factor_is_scaled_to_ten_percent_on_its_own_past(panel):
    *_, series = panel
    for s in series.values():
        live = [d for d in s.decisions if d["scale"] is not None]
        assert live and all(0 < d["scale"] <= core.SCALE_CAP for d in live)
        v = s.value[s.status == "closed"]
        assert 0.04 < v.std() * np.sqrt(252) < 0.25, s.name        # about 10%, on a synthetic panel


# ------------------------------------------------------------------ the point-in-time probe

@pytest.mark.parametrize("cutoff", ["2012-03-15", "2015-11-20"])
def test_nothing_known_by_a_cutoff_depends_on_anything_published_after_it(panel, cutoff):
    cut = np.datetime64(cutoff)
    *_, specs, series = panel
    store2, _ = build(tamper_after=cut)
    w2 = window(store2)
    checked = 0
    for s in specs:
        a, b = series[s.name], core.factor_returns(w2, s, START, END)
        known = (a.status == "closed") & (a.available <= cut)
        assert (b.status[known] == "closed").all()
        assert np.array_equal(a.value[known], b.value[known]), s.name                 # bit for bit
        assert [d for d in a.decisions if np.datetime64(d["t"]) <= cut] == \
               [d for d in b.decisions if np.datetime64(d["t"]) <= cut]
        later = (a.status == "closed") & (a.available > cut)
        assert not np.array_equal(a.value[later], b.value[later])                     # the tampering reached them
        checked += int(known.sum())
    assert checked > 500


def test_the_probe_catches_a_signal_that_peeks(panel, monkeypatch):
    *_, specs, series = panel
    cut = np.datetime64("2013-03-05")          # the 28 February decision would see up to 10 March
    store2, _ = build(tamper_after=cut)
    real = core.market_vol
    monkeypatch.setattr(core, "market_vol", lambda w, m, t: real(w, m, np.datetime64(t, "D") + np.timedelta64(10, "D")))   # sees 10 days ahead
    s = next(x for x in specs if x.kind == "bh_risk")
    a = core.factor_returns(window(build()[0]), s, START, END)
    b = core.factor_returns(window(store2), s, START, END)
    known = (a.status == "closed") & (a.available <= cut)
    assert not np.array_equal(a.value[known], b.value[known])


# ------------------------------------------------------------------ K = 3, then 4 when value starts

def test_value_starts_after_66_months_and_k_goes_from_3_to_4(panel):
    *_, series = panel
    names = core.hedge_names("commodities")
    v = series["commodities.value"]
    assert v.live_from is not None and v.live_from > core.add_months(START, 66)
    others = [series[n].live_from for n in names if n != "commodities.value"]
    assert all(x is not None and x < core.add_months(START, 24) for x in others)
    before = v.days < v.live_from
    assert (v.status[before] == "not_live").all() and np.isnan(v.value[before]).all()      # never a zero column
    assert len(core.live_factors(series, names, v.live_from - np.timedelta64(1, "D"))) == 3
    assert len(core.live_factors(series, names, v.live_from)) == 4


# ------------------------------------------------------------------ calendars (K4, K6)

def test_a_closed_exchange_is_not_held_and_does_not_open_the_day(panel):
    *_, series = panel
    s = series["commodities.bh"]
    i = int(np.flatnonzero(s.days == HOLIDAY)[0])
    assert s.status[i] == "closed" and s.span[i] == 1                 # A2 closed: the factor's day is still closed


def test_a_missing_mark_leaves_the_day_open_and_the_gap_enters_on_the_closing_day():
    with_gap, markets = build(gap=True, gap_cover="sum")
    store_full, _ = build(gap=False)
    spec = core.FactorSpec("commodities.bh", "bh_risk", tuple(markets.values()))
    a = core.factor_returns(window(with_gap), spec, START, END)
    b = core.factor_returns(window(store_full), core.FactorSpec("commodities.bh", "bh_risk",
                                                                tuple(build(gap=False)[1].values())), START, END)
    g = int(np.flatnonzero(a.days == GAP)[0])
    assert a.status[g] == "open" and np.isnan(a.value[g]) and np.isnat(a.available[g])
    assert a.status[g + 1] == "closed" and a.span[g + 1] == 2
    assert a.value[g + 1] == pytest.approx(b.value[g] + b.value[g + 1], abs=1e-15)   # nothing moved, nothing filled
    C, closed = core.hedge_matrix({"commodities.bh": a}, ("commodities.bh",), a.days[g - 1:g + 2])
    assert closed[:, 0].tolist() == [True, False, True]


def test_the_hedge_matrix_aligns_factors_on_their_own_calendars(panel):
    *_, series = panel
    other = weekdays()[weekdays() != np.datetime64("2014-03-03")]
    fx = core.FactorSeries("fx.bh", other, np.full(other.size, 0.001), other + np.timedelta64(1, "D"),
                           np.full(other.size, "closed", dtype=object), np.ones(other.size, int), other[0])
    days = np.array(["2014-02-28", "2014-03-03", "2014-03-04"], dtype="datetime64[D]")
    C, closed = core.hedge_matrix({**series, "fx.bh": fx}, ("commodities.bh", "fx.bh"), days)
    assert closed[:, 0].all() and closed[:, 1].tolist() == [True, False, True]   # no session: no value, not filled


# ------------------------------------------------------------------ domains and the capture spec

def test_domains_em_rates_and_equity():
    store, markets = build(gap=False)
    specs = core.domain_specs("fx", markets, equity=core.Market("ES", markets["A1"].sessions))
    assert [s.name for s in specs] == ["fx.carry", "fx.trend", "fx.value", "fx.bh", "equity.bh"]
    assert specs[3].kind == "bh_equal"
    assert core.hedge_names("em_rates") == ("fx.carry", "fx.bh", "dm_rates.carry", "dm_rates.bh")
    assert core.hedge_names("em_rates", equity=True)[-1] == "equity.bh"
    with pytest.raises(ValueError):
        core.domain_specs("em_rates", markets)
    assert len(core.COMMODITIES) == 24 and len(core.DM_RATES) == 13 and len(core.FX) == 16


def test_the_capture_spec(capsys):
    spec = core.capture_spec()
    assert spec["capture_from"] == "2020-01-01"
    assert spec["hedge_window"]["sessions"] == 756 and spec["hedge_window"]["minimum"] == 252
    assert "last session strictly before the freeze" in spec["hedge_window"]["ends"]
    assert {"ret.{m}", "px.{m}", "carry.{m}", "y10.{m}", "cpi.{code}"} <= set(spec["series"])
    assert core.main(["spec"]) == 0
    assert json.loads(capsys.readouterr().out)["hedge_window"]["sessions"] == 756


def test_add_months_clamps_to_the_month_end():
    assert core.add_months(np.datetime64("2016-08-31"), -6) == np.datetime64("2016-02-29")
    assert core.add_months(np.datetime64("2016-01-15"), -66) == np.datetime64("2010-07-15")
    assert core.add_months(date(2015, 12, 31), 2) == np.datetime64("2016-02-29")
