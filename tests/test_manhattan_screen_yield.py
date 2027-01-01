"""The screen-yield development experiment (``manhattan/sim/screen_yield.py``): it uses the development world and
the pre-registered procedures unchanged, and decides nothing."""
from __future__ import annotations

import math

import numpy as np
import pytest

from manhattan.sim import screen_yield as sy
from manhattan.sim import world
from manhattan.stats.schedule import gamma

FAKE = "ab" * 32


def test_effect_sizes_are_family_sharpe_ratios():
    assert sy.NOISE_SD_F == pytest.approx(math.sqrt(0.05 + 0.25 + 0.30 / 2 + 0.40 / 12))
    assert sy.theta_for_sharpe(0.25) * sy.MEAN_Q / sy.NOISE_SD_F == pytest.approx(0.25)
    assert sy.POOLS["null"]["pi1"] == 0.0 and all(v["pi1"] == 1.0 for k, v in sy.POOLS.items() if k != "null")


def test_pools_and_the_screen_run_end_to_end(monkeypatch):
    monkeypatch.setattr(sy, "POOLS", {"null": sy.POOLS["null"], "sharpe 0.25": sy.POOLS["sharpe 0.25"]})
    pools = sy.build_pools(12, 6, 1, FAKE)
    assert len(pools["null"]) == 12 and len(pools["sharpe 0.25"]) == 6
    assert all(r["reserve_null"] and not r["has_edge"] for r in pools["null"])
    assert all(r["has_edge"] and not r["reserve_null"] for r in pools["sharpe 0.25"])
    assert all(0 < r["p"] <= 1 and r["E"] > 0 for rows in pools.values() for r in rows)
    out = sy.screen(pools, "sharpe 0.25", 0.05, 120, 3, np.random.default_rng(1))
    for cand in ("i", "ii"):
        v = out[cand]
        assert v["survivors"] >= v["with_edge"] + v["false"] - 1e-9 and 0 <= v["fdr"] <= 1
    rates = sy.single_family_rates(pools, 120)
    assert set(rates) == {"null", "sharpe 0.25"} and 0 <= rates["null"]["ii"] <= 1


def test_the_lone_rejection_bars_quoted_in_the_note():
    g = gamma(1, 120)
    assert g == pytest.approx(0.01715, abs=5e-6)
    assert 0.2 * g / sy.N_BATCH == pytest.approx(8.6e-6, rel=0.01)         # candidate (i), production schedule
    assert sy.N_BATCH / (0.2 * g) == pytest.approx(116_600, rel=0.01)      # candidate (ii), production schedule
    assert gamma(1, 1) == pytest.approx(0.9)
    assert sy.N_BATCH / (0.2 * 0.9) == pytest.approx(2222.2, rel=1e-3)     # candidate (ii), single batch
