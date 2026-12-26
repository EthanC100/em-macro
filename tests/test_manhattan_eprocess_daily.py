"""manhattan/stats/eprocess_daily.py: the daily e-process of Protocol v4.0 C8 (decision 01-D14)."""
from __future__ import annotations

import numpy as np

from manhattan.stats import eprocess
from manhattan.stats import eprocess_daily as ED


def fixture(seed=0, k=3, days=1500, mu=0.0, ar=0.0):
    rng = np.random.default_rng(seed)
    e = rng.standard_normal((k, days))
    x = np.empty_like(e)
    x[:, 0] = e[:, 0]
    for t in range(1, days):
        x[:, t] = ar * x[:, t - 1] + e[:, t]
    vol = np.exp(0.3 * np.sin(np.arange(days) / 90.0))
    return mu + vol * x


def test_with_weekly_periods_and_six_fractions_it_reproduces_eprocess_exactly():
    P = fixture(1, mu=0.02)
    first, n = 260, (1500 - 260) // 5
    a = eprocess.weekly_inputs(P, first, n, 0.5)
    b = ED.inputs(P, first, n, 0.5, period=5)
    for key in ("Z", "Y", "bet", "vr", "s"):
        assert np.array_equal(a[key], b[key]), key
    wa = eprocess.wealth_paths(eprocess.cumulative_log(eprocess.log_increments(a["Y"], a["bet"])))
    wb = ED.wealth_paths(ED.cumulative_log(ED.log_increments(b["Y"], b["bet"], eprocess.lambdas())))
    assert np.array_equal(wa, wb)
    assert np.array_equal(eprocess.family_guard(wa, a["Z"]), ED.family_guard(wb, b["Z"], m=eprocess.GUARD_M))
    assert np.array_equal(eprocess.weekly_variance_ratio(P / eprocess.daily_scale(P, 0.5), first, n),
                          ED.variance_ratio_before(P / eprocess.daily_scale(P, 0.5), first, n, period=5))


def test_c8_constants():
    assert np.allclose(ED.LAMBDAS, [0.15, 0.075, 0.0375]) and ED.PERIOD == 1 and ED.GUARD_M == 252
    assert ED.C == 6.0 and ED.VR_LIMIT == 1.25 and ED.VR_WINDOW == 252
    assert ED.LAMBDAS.max() < 1.0 / ED.C                         # 1 + λY > 0 for every Y ≥ −c: wealth stays positive


def test_daily_bets_use_only_earlier_days():
    P = fixture(2, days=900)
    first, n = 300, 600
    a = ED.inputs(P, first, n, 0.5)
    Q = P.copy()
    Q[:, first + 400 :] += 50.0                                  # change the future only
    b = ED.inputs(Q, first, n, 0.5)
    for key in ("bet", "vr", "s"):
        assert np.array_equal(a[key][:, :401], b[key][:, :401]), key   # decisions for day 400 and before unchanged
    assert np.array_equal(a["Z"][:, :400], b["Z"][:, :400])


def test_wealth_is_positive_and_to_weeks_reads_week_ends():
    P = fixture(3, days=1300)
    wi = ED.inputs(P, 252, 1000, 0.5)
    w = ED.wealth_paths(ED.cumulative_log(ED.log_increments(wi["Y"], wi["bet"])))
    assert w.shape == (3, 1001) and np.all(w > 0) and np.allclose(w[:, 0], 1.0)
    path = np.arange(1, 13)[None, :]
    assert ED.to_weeks(path).tolist() == [[5, 10]]               # after days 5 and 10; the partial week is not read
    g = ED.family_guard(w, wi["Z"])
    assert g.shape == (1000,) and not g[: ED.GUARD_M - 1].any()  # the guard cannot hold before 252 days


def test_no_edge_wealth_does_not_drift_up_and_an_edge_grows_faster_daily_than_weekly():
    null = [ED.wealth_paths(ED.cumulative_log(ED.log_increments(*(lambda w: (w["Y"], w["bet"]))(
        ED.inputs(fixture(s, k=1, days=2800), 260, 2520, 0.5)))))[0, -1] for s in range(40)]
    assert np.median(null) < 1.0
    P = fixture(99, k=1, days=2800, mu=2.0 / np.sqrt(252))      # Sharpe 2 a year
    d = ED.inputs(P, 260, 2520, 0.5)
    wd = ED.wealth_paths(ED.cumulative_log(ED.log_increments(d["Y"], d["bet"])))[0, -1]
    w = eprocess.weekly_inputs(P, 260, 504, 0.5)
    ww = eprocess.wealth_paths(eprocess.cumulative_log(eprocess.log_increments(w["Y"], w["bet"])))[0, -1]
    assert wd > ww
