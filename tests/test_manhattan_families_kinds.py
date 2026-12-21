"""Signal kinds of chat 02 (manhattan/families/kinds.py). Synthetic fixtures only: every series here is written by
hand or drawn from a seeded generator; no market data is read and no return statistic is computed."""
from __future__ import annotations

from datetime import date, timedelta

import numpy as np
import pytest

from manhattan import roles
from manhattan.engine import backtest, pit
from manhattan.engine.backtest import Instrument, Strategy, View
from manhattan.families import kinds as K
from manhattan.ops.timing import calendar

FENCE = roles.Fence(exploration_end=date(2019, 12, 31), reserve={}, enabled=False)
CAL = calendar("synthetic")
D0 = date(2012, 1, 3)


def sessions(n, start=D0):
    out, d = [], start
    while len(out) < n:
        if CAL.is_session(d):
            out.append(d)
        d += timedelta(days=1)
    return np.array(out, dtype="datetime64[D]")


def open_window(store):
    names = store.names()
    lo = min(store.span(n)[0] for n in names)
    hi = max(store.span(n)[1] for n in names)
    return pit.Reader(store, caller="session", domain="test_daily", fence=FENCE).window(lo, hi)


def view_at(w, cal_days, i, names):
    return View(w, cal_days, i, tuple(names))


def P(**kw):
    base = {"transform": "level", "lookback": 1, "threshold": 0.0, "max_age_days": 10}
    base.update(kw)
    return base


# ---------------------------------------------------------------- schema

def test_grid_ladders_resolve_deterministically_to_either_density():
    from manhattan.families.catalogue import resolve_grid
    ladder = {"lookback": [1, 2, 3, 5, 8, 13, 21, 34], "threshold": [0, 1, 2, 3, 4, 5], "max_age_days": [3, 5, 8, 13]}
    for target in (26, 100):
        g = resolve_grid(ladder, target)
        n = len(g["lookback"]) * len(g["threshold"]) * len(g["max_age_days"])
        assert n <= target and n >= target * 0.6
        assert all(v[0] == ladder[a][0] and v[-1] == ladder[a][-1] for a, v in g.items() if len(v) > 1)
        assert resolve_grid(dict(reversed(list(ladder.items()))), target) == g
    assert resolve_grid({"a": [1, 2]}, 100) == {"a": [1, 2]}


def test_every_parameter_must_be_stated_and_in_range():
    assert K.check_params("series_ts", P()) == []
    assert any("missing" in e for e in K.check_params("series_ts", {"transform": "level"}))
    assert any("unknown" in e for e in K.check_params("series_ts", {**P(), "extra": 1}))
    assert any("zscore" in e for e in K.check_params("series_ts", P(transform="zscore", lookback=2)))
    assert any("lookback" in e for e in K.check_params("series_ts", P(lookback=0)))
    assert any("transform" in e for e in K.check_params("series_ts", P(transform="slope")))
    assert any("n_long" in e for e in K.check_params("series_xs", {"transform": "level", "lookback": 1,
                                                                    "n_long": 9, "max_age_days": 5}))
    with pytest.raises(K.KindError):
        K.make("series_ts", {"transform": "level"}, ("A",), series={"A": "a"})


def test_transforms_by_hand():
    v = np.array([1.0, 2.0, 4.0, 7.0])
    assert K.transform(v, "level", 2) == 5.5
    assert K.transform(v, "change", 3) == 6.0
    assert np.isnan(K.transform(v, "change", 4))
    w = v[-3:]
    assert K.transform(v, "zscore", 3) == pytest.approx((7 - w.mean()) / w.std(ddof=1))
    assert np.isnan(K.transform(np.ones(5), "zscore", 3))       # no spread: no signal


# ---------------------------------------------------------------- series_ts

def _store(values: dict, n=40, lag=0):
    s = pit.PitStore(synthetic=True)
    d = sessions(n)
    for name, vals in values.items():
        s.add(name, d[:len(vals)], vals, lag_days=lag)
    s.add("px_A", d, np.linspace(100, 101, n), lag_days=0)
    s.add("px_B", d, np.linspace(100, 99, n), lag_days=0)
    return s, d


def test_series_ts_sign_threshold_and_unsigned_weights():
    s, d = _store({"a": [0.5] * 40, "b": [-2.0] * 40})
    w = open_window(s)
    f = K.make("series_ts", P(threshold=1.0), ("A", "B"), series={"A": "a", "B": "b"})
    out = f(view_at(w, d, 10, "AB"))
    assert out == {"A": 0.0, "B": -0.5}                          # |0.5| <= 1 is flat; -2 is short, weight 1/N


def test_series_ts_never_sees_a_value_published_after_the_decision():
    vals = list(np.random.default_rng(3).normal(size=40))
    s1, d = _store({"a": vals, "b": vals}, lag=3)
    tampered = vals[:20] + [-v for v in vals[20:]]
    s2, _ = _store({"a": tampered, "b": tampered}, lag=3)
    f = K.make("series_ts", P(transform="zscore", lookback=5), ("A", "B"), series={"A": "a", "B": "b"})
    w1, w2 = open_window(s1), open_window(s2)
    for i in range(40):
        # values of periods 20.. are available from period + 3 days: any decision before that cannot differ
        if d[i] < d[20] + np.timedelta64(3, "D"):
            assert f(view_at(w1, d, i, "AB")) == f(view_at(w2, d, i, "AB"))


def test_stale_series_fails_closed():
    s, d = _store({"a": [3.0] * 5, "b": [3.0] * 40})
    w = open_window(s)
    f = K.make("series_ts", P(max_age_days=7), ("A", "B"), series={"A": "a", "B": "b"})
    out = f(view_at(w, d, 30, "AB"))
    assert out["A"] == 0.0 and out["B"] == 0.5


# ---------------------------------------------------------------- series_xs

def test_series_xs_long_top_short_bottom_and_complete_cross_section_only():
    s = pit.PitStore(synthetic=True)
    d = sessions(10)
    for k, v in zip("ABCD", (1.0, 4.0, 2.0, 3.0)):
        s.add(f"s{k}", d, [v] * 10, lag_days=0)
        s.add(f"px_{k}", d, np.full(10, 100.0), lag_days=0)
    w = open_window(s)
    cfg = {"transform": "level", "lookback": 1, "n_long": 1, "max_age_days": 5}
    f = K.make("series_xs", cfg, tuple("ABCD"), series={k: f"s{k}" for k in "ABCD"})
    assert f(view_at(w, d, 5, "ABCD")) == {"A": -0.5, "B": 0.5, "C": 0.0, "D": 0.0}
    s.add("sE", d[:1], [9.0], lag_days=0)                       # one stale member empties the whole book
    s.add("px_E", d, np.full(10, 100.0), lag_days=0)
    w = open_window(s)
    g = K.make("series_xs", cfg, tuple("ABCDE"), series={k: f"s{k}" for k in "ABCDE"})
    assert all(v == 0.0 for v in g(view_at(w, d, 9, "ABCDE")).values())
    with pytest.raises(K.KindError):
        K.make("series_xs", {**cfg, "n_long": 3}, tuple("ABCD"), series={k: f"s{k}" for k in "ABCD"})


# ---------------------------------------------------------------- spread_ts

def test_spread_ts_fixed_ratio_package_gated_by_the_driver():
    s, d = _store({"drv": list(np.linspace(-1, 1, 40))})
    w = open_window(s)
    f = K.make("spread_ts", P(threshold=0.2), ("A", "B"), legs={"A": 1.0, "B": -3.0}, driver="drv")
    assert f(view_at(w, d, 2, "AB")) == {"A": -0.25, "B": 0.75}  # driver -0.9: the package is sold
    assert f(view_at(w, d, 20, "AB")) == {"A": 0.0, "B": 0.0}    # |driver| below the threshold: flat
    assert f(view_at(w, d, 39, "AB")) == {"A": 0.25, "B": -0.75}
    with pytest.raises(K.KindError):
        K.make("spread_ts", P(), ("A",), legs={"Z": 1.0}, driver="drv")
    with pytest.raises(K.KindError):
        K.make("spread_ts", P(), ("A",), legs={"A": 0}, driver="drv")


# ---------------------------------------------------------------- anchors and signed_window

def test_rule_anchors_by_hand():
    q = K.anchors("quarter_end_last_session", CAL, date(2015, 1, 1), date(2015, 12, 31))
    assert q == [date(2015, 3, 31), date(2015, 6, 30), date(2015, 9, 30), date(2015, 12, 31)]
    # 2016-04-15 is a Friday; the 3rd Friday of 2016-04 is the 15th
    assert K.anchors("third_friday_month", CAL, date(2016, 4, 1), date(2016, 4, 30)) == [date(2016, 4, 15)]
    # 5th session of January 2015: Jan 1 is a holiday, so 2, 5, 6, 7, 8
    assert K.anchors("month_session_05", CAL, date(2015, 1, 1), date(2015, 1, 31)) == [date(2015, 1, 8)]
    # month end on a Saturday moves back to Friday
    assert K.anchors("month_end_last_session", CAL, date(2015, 10, 1), date(2015, 10, 31)) == [date(2015, 10, 30)]
    assert K.anchors("month_mid_15", CAL, date(2015, 11, 1), date(2015, 11, 30)) == [date(2015, 11, 16)]
    # gotobi in May 2015: 5th (Tue), 8th (the 10th is a Sunday), 15th, 20th, 25th is Memorial Day so the 22nd, 29th
    assert K.anchors("gotobi", CAL, date(2015, 5, 1), date(2015, 5, 31)) == [
        date(2015, 5, 5), date(2015, 5, 8), date(2015, 5, 15), date(2015, 5, 20), date(2015, 5, 22), date(2015, 5, 29)]
    assert K.anchors("us_tax_15", CAL, date(2015, 1, 1), date(2015, 12, 31)) == [
        date(2015, 1, 15), date(2015, 4, 15), date(2015, 6, 15), date(2015, 9, 15), date(2015, 12, 15)]
    # November 2015 on the Fed calendar: Veterans Day (Wed 11th) and Thanksgiving (Thu 26th)
    assert K.anchors("holiday_eve", CAL, date(2015, 11, 1), date(2015, 11, 30)) == [date(2015, 11, 10), date(2015, 11, 25)]
    assert K.anchors("june_end_last_session", CAL, date(2015, 1, 1), date(2015, 12, 31)) == [date(2015, 6, 30)]
    # May 2015: weeks end Fri 1, 8, 15, 22 (Memorial Day is Mon 25) and 29; Golden Week from Fri 1 May
    assert K.anchors("week_last_session", CAL, date(2015, 5, 1), date(2015, 5, 31)) == [
        date(2015, 5, 1), date(2015, 5, 8), date(2015, 5, 15), date(2015, 5, 22), date(2015, 5, 29)]
    assert K.anchors("memorial_day_eve", CAL, date(2015, 5, 1), date(2015, 5, 31)) == [date(2015, 5, 22)]
    assert K.anchors("golden_week_start", CAL, date(2015, 1, 1), date(2015, 12, 31)) == [date(2015, 5, 1), date(2015, 10, 1)]
    assert K.anchors("jp_bonus_10", CAL, date(2015, 1, 1), date(2015, 12, 31)) == [date(2015, 6, 10), date(2015, 12, 10)]
    assert K.anchors("bond_roll_month_end", CAL, date(2015, 1, 1), date(2015, 12, 31)) == [
        date(2015, 2, 27), date(2015, 5, 29), date(2015, 8, 31), date(2015, 11, 30)]
    # January 2015: the 1st is a holiday, so the first session is Friday 2nd; the 10th session is the 15th
    # (the 19th is Martin Luther King Day, after it)
    assert K.anchors("month_first_session", CAL, date(2015, 1, 1), date(2015, 1, 31)) == [date(2015, 1, 2)]
    assert K.anchors("month_session_10", CAL, date(2015, 1, 1), date(2015, 1, 31)) == [date(2015, 1, 15)]
    with pytest.raises(K.KindError):
        K.anchors("easter", CAL, D0, D0)


def test_signed_window_holds_the_declared_sessions_with_the_direction_fixed_at_its_first_decision():
    d = sessions(70, date(2015, 1, 2))
    s = pit.PitStore(synthetic=True)
    drv = np.where(np.arange(70) < 15, 1.0, -1.0)               # flips sign in mid-January
    s.add("drv", d, drv, lag_days=0)
    s.add("px_A", d, np.full(70, 100.0), lag_days=0)
    w = open_window(s)
    p = {**P(max_age_days=5), "anchor": "month_end_last_session", "entry_sessions": 2, "exit_offset": 1}
    f = K.make("signed_window", p, ("A",), driver="drv", calendar=CAL)
    held = {}
    for i in range(len(d)):
        t = d[i].astype(object)
        held[CAL.next_session(t)] = f(view_at(w, d, i, "A"))["A"]
    # January 2015 ends on Friday the 30th: E = Jan 28, X = Feb 2; decided at the close of Jan 27, driver -1
    jan = {k: v for k, v in held.items() if date(2015, 1, 26) <= k <= date(2015, 2, 4)}
    assert jan == {date(2015, 1, 26): 0.0, date(2015, 1, 27): 0.0, date(2015, 1, 28): -1.0,
                   date(2015, 1, 29): -1.0, date(2015, 1, 30): -1.0, date(2015, 2, 2): -1.0,
                   date(2015, 2, 3): 0.0, date(2015, 2, 4): 0.0}
    assert K.horizon_sessions("signed_window", p) == 4


def test_signed_window_direction_ignores_driver_values_after_the_first_decision():
    d = sessions(70, date(2015, 1, 2))
    p = {**P(max_age_days=5), "anchor": "month_end_last_session", "entry_sessions": 3, "exit_offset": 0}
    outs = []
    for late in (1.0, -1.0):                                     # the driver after Jan 26 is +1 or -1
        s = pit.PitStore(synthetic=True)
        vals = np.where(d < np.datetime64("2015-01-27"), 1.0, late)
        s.add("drv", d, vals, lag_days=0)
        s.add("px_A", d, np.full(70, 100.0), lag_days=0)
        w = open_window(s)
        f = K.make("signed_window", p, ("A",), driver="drv", calendar=CAL)
        outs.append([f(view_at(w, d, i, "A"))["A"] for i in range(len(d)) if date(2015, 1, 26) <= d[i].astype(object) <= date(2015, 1, 30)])
    assert outs[0] == outs[1] and 1.0 / 1 in outs[0]


# ---------------------------------------------------------------- engine compatibility

def test_a_kind_runs_in_the_engine_unchanged_and_deterministically():
    rng = np.random.default_rng(11)
    d = sessions(120)
    s = pit.PitStore(synthetic=True)
    for k in "AB":
        s.add(f"px_{k}", d, 100 * np.exp(np.cumsum(rng.normal(0, 0.01, 120))), lag_days=0)
        s.add(f"s{k}", d, rng.normal(size=120), lag_days=1)
    w = open_window(s)
    sig = K.make("series_ts", P(transform="zscore", lookback=10, max_age_days=10), ("A", "B"),
                 series={"A": "sA", "B": "sB"})
    strat = Strategy(instruments=(Instrument("A", "px_A", cost=0.0002), Instrument("B", "px_B", cost=0.0002)),
                     signal=lambda v: {k: -x for k, x in sig(v).items()}, rebalance="D", lag=1)
    r1, r2 = backtest.run(w, strat), backtest.run(open_window(s), strat)
    assert r1.result_hash() == r2.result_hash()
    assert np.abs(r1.exposure).sum() > 0
