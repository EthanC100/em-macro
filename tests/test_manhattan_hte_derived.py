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
