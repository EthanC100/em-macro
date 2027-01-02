"""Runner-side derived columns (manhattan/hte/derived.py, 02-D13 draft): reference values, causality, contracts."""
from __future__ import annotations

import math

import numpy as np
import pytest

from manhattan.hte import derived as DV


def test_values_match_plain_loops():
    rng = np.random.default_rng(1)
    r = rng.normal(0, 0.01, (300, 2))
    rv = DV.realised_vol(r, 20)
    t = 150
    assert rv[t, 0] == pytest.approx(np.std(r[t - 19: t + 1, 0], ddof=1) * math.sqrt(252))
    assert np.isnan(rv[18]).all() and np.isfinite(rv[19]).all()
    v = rng.uniform(100, 200, (300, 2))
    v[200, 1] = 5000
    av = DV.abnormal_volume_return(r, v, 20, 2.0)
    assert av[200, 1] == r[200, 1] and av[200, 0] == 0.0
    oi = rng.uniform(1e4, 2e4, (300, 2))
    assert DV.oi_growth(oi, 5)[10, 1] == pytest.approx(math.log(oi[10, 1] / oi[5, 1]))
    lv = np.array([[100.0], [103.0], [103.5], [np.nan], [99.0]])
    assert DV.limit_move(lv, [3.0])[:, 0].tolist()[1:3] == [1.0, 0.0] and np.isnan(DV.limit_move(lv, [3.0])[3, 0])
    gc, si = np.array([1300.0, 1310.0]), np.array([16.0, np.nan])
    x, c = DV.named("gold_silver", {"GC": gc, "SI": si})
    assert x[0] == pytest.approx(math.log(1300 / 16)) and np.isnan(x[1])
    assert c["code_sha256"] == DV.code_sha256() and c["inputs"] == ["GC", "SI"] and "runner-side" in c["licence"]
    cr, cc = DV.named("crack_321", {"RB": np.array([1.8]), "HO": np.array([2.0]), "CL": np.array([60.0])})
    assert cr[0] == pytest.approx(28 * 1.8 + 14 * 2.0 - 60.0) and cc["params"]["kind"] == "linear"


def test_every_derivation_is_causal():
    rng = np.random.default_rng(2)
    r = rng.normal(0, 0.01, (200, 3))
    v = rng.uniform(1, 2, (200, 3))
    lv = 50 + np.cumsum(r, axis=0)
    t = 120
    r2, v2, lv2 = r.copy(), v.copy(), lv.copy()
    r2[t + 1:] *= -5
    v2[t + 1:] *= 9
    lv2[t + 1:] += 7
    for f, a, b in ((lambda x: DV.realised_vol(x, 20), r, r2), (lambda x: DV.oi_growth(x, 10), v, v2),
                    (lambda x: DV.limit_move(x, [0.02, 0.02, 0.02]), lv, lv2), (lambda x: DV.log_ratio(x, lv), lv, lv2)):
        assert np.array_equal(f(a)[: t + 1], f(b)[: t + 1], equal_nan=True)
    assert np.array_equal(DV.abnormal_volume_return(r, v)[: t + 1], DV.abnormal_volume_return(r2, v2)[: t + 1],
                          equal_nan=True)


def test_vendor_panel_columns_feed_the_derivations(tmp_path):
    from datetime import date
    from manhattan.hte import vendor_panel as VP
    from manhattan.marketdata import fixture_panels as FP
    fs = FP.fixture_store(tmp_path / "s", ("XA", "XB"), first_year=2016, last_year=2020)
    p = VP.build(fs.vintages, VP.VendorPanelSpec(fs.source_id, (VP.DomainSpec("commodity", ("SYN_XA", "SYN_XB")),),
                                                 date(2017, 1, 2), date(2019, 12, 31), fixture_seed=0),
                 contracts=fs.contracts, fence=FP.FENCE)
    oi = DV.panel_column(p, "commodity", 0, "open_interest")
    vol = DV.panel_column(p, "commodity", 0, "volume")
    assert np.isfinite(oi).mean() > 0.9 and np.isfinite(vol).mean() > 0.9
    g = DV.oi_growth(oi[:, None], 20)
    assert np.isfinite(g[100:]).mean() > 0.8


def test_batch4_derivations_match_references_and_are_causal():
    rng = np.random.default_rng(4)
    n = 400
    r = rng.standard_t(4, (n, 2)) * 0.01
    v = rng.uniform(100, 300, (n, 2))
    oi = rng.uniform(1e4, 2e4, (n, 2))
    sk = DV.rolling_skew(r, 126)
    w = r[200 - 125: 201, 0]
    d = w - w.mean()
    assert sk[200, 0] == pytest.approx((d ** 3).mean() / (d * d).mean() ** 1.5)
    am = DV.amihud(r, v * 50 * 1000, 21)
    assert am[100, 1] == pytest.approx(np.mean(np.abs(r[80:101, 1]) / (v[80:101, 1] * 5e4)) * 1e6)
    lv = DV.low_volume_return(r, np.where(np.arange(n)[:, None] == 300, 1.0, v), 20, 0.5)
    assert lv[300, 0] == r[300, 0] and lv[301, 0] == 0.0
    cum = DV.cum_log_return(r)
    assert DV.w52(cum)[300].max() <= 0
    flat = DV.cgo(np.zeros((300, 1)), np.full((300, 1), 0.05), 100)
    assert np.allclose(flat[100:], 0.0)
    x = rng.normal(0, 1, n)
    y = (2.0 * x)[:, None] + rng.normal(0, 0.01, (n, 1))
    assert DV.rolling_beta(y, x, 100)[300, 0] == pytest.approx(2.0, abs=0.01)
    assert DV.downside_beta(y, x, 200)[300, 0] == pytest.approx(2.0, abs=0.02)
    assert DV.rolling_corr(x, y[:, 0], 63)[300] > 0.99
    dates = np.arange(np.datetime64("2019-01-28"), np.datetime64("2019-01-28") + n).astype("datetime64[D]")
    ptd = DV.period_to_date(r[:, :1], dates, "M")
    assert ptd[4, 0] == pytest.approx(np.log1p(r[4, 0]))                    # 1 February: a new month
    t = 250                                                                  # causality of every new function
    r2, v2 = r.copy(), v.copy()
    r2[t + 1:] *= -3
    v2[t + 1:] *= 7
    for f in (lambda a, b: DV.rolling_skew(a, 126), lambda a, b: DV.amihud(a, b, 21),
              lambda a, b: DV.low_volume_return(a, b), lambda a, b: DV.w52(DV.cum_log_return(a)),
              lambda a, b: DV.cgo(DV.cum_log_return(a), b / 1e3, 100),
              lambda a, b: DV.rolling_beta(a, b[:, 0], 100), lambda a, b: DV.period_to_date(a, dates, "Q")):
        assert np.array_equal(f(r, v)[: t + 1], f(r2, v2)[: t + 1], equal_nan=True)


def test_column_names_resolve_or_refuse():
    rng = np.random.default_rng(5)
    ret = {k: rng.normal(0, 0.01, 300) for k in ("ES", "TY", "RX", "G")}
    dates = np.arange(np.datetime64("2019-01-02"), np.datetime64("2019-01-02") + 300).astype("datetime64[D]")
    x, c = DV.resolve("RX_minus_G", ret=ret, level={})
    assert c["derivation"] == "log_spread_pit" and np.isfinite(x).all()
    x, c = DV.resolve("corr63_ES_TY", ret=ret, level={})
    assert c["params"] == {"L": 63} and np.isnan(x[61]) and np.isfinite(x[62])
    x, c = DV.resolve("ES_vs_TY_mtd", ret=ret, level={}, dates=dates)
    assert c["params"] == {"period": "M"}
    assert DV.resolve("ES", ret=ret, level={})[1]["derivation"] == "cum_log_return"
    with pytest.raises(KeyError):
        DV.resolve("oilshare", ret=ret, level={})
    assert any("needs" in s for *_, s in DV.COLUMN_RULES)


def test_batch5_runner_columns():
    import numpy as np
    from manhattan.hte import derived as DV
    r = np.array([[0.01, -0.01], [0.02, 0.0], [0.01, -0.02], [-0.01, -0.01], [np.nan, 0.03]])
    s = DV.streak(r)
    assert s[:, 0].tolist() == [1, 2, 3, -1, 0] and s[:, 1].tolist() == [-1, 0, -1, -2, 1]
    oi = np.array([[10, 5], [9, 6], [8, 6], [9, 5], [7, np.nan]], float)
    c = DV.cover_ret(r, oi)
    assert np.isnan(c[0]).all() and np.allclose([c[1, 0], c[2, 0], c[3, 0], c[1, 1], c[2, 1]], [0.02, 0.01, 0.0, 0.0, 0.0])
    assert c[3, 1] == -0.01 and np.isnan(c[4, 1])                       # missing OI is NaN, never 0
    rolled = np.zeros_like(r, bool)
    rolled[2, 0] = True                                                # held contract changes at row 2's close
    c2 = DV.cover_ret(r, oi, rolled)
    assert np.isnan(c2[3, 0]) and c2[2, 0] == c[2, 0]                  # a roll is not a fall
    vol = np.array([[5, 1], [5, 1], [5, 1], [5, 1], [5, 1]], float)
    t = DV.mean_turnover(vol, np.array([[10, 0], [10, 0], [5, 0], [5, 0], [5, 0]], float), 2)
    assert np.isnan(t[0, 0]) and t[1, 0] == 0.5 and t[2, 0] == 0.75 and np.isnan(t[2, 1])
    rng = np.random.default_rng(0)
    m = rng.normal(size=300)
    rr = np.column_stack([2 * m + 0.01 * rng.normal(size=300), 0.5 * m, -m]) / 100
    b = DV.basket_beta(rr, 252)
    assert b[-1, 0] > b[-1, 1] > b[-1, 2] and np.isnan(b[0]).all()
    xs = rr[-252:].mean(axis=1)
    want = np.polyfit(xs, rr[-252:, 0], 1)[0]
    assert np.isclose(b[-1, 0], want)                                  # OLS slope on the basket
    rr2 = rr.copy()
    rr2[-5, 2] = np.nan
    assert np.isnan(DV.basket_beta(rr2, 252)[-1]).all()               # a missing row voids every window holding it
