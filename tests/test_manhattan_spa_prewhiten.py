"""One-sided AR(1) prewhitening of the SPA test (manhattan/stats/spa_prewhiten.py; Protocol v4.0 draft C6)."""
from __future__ import annotations

import numpy as np
import pytest

from manhattan.stats import spa, spa_hedged, spa_prewhiten as pw


def ar_series(rho, m=6, n=1750, seed=1, mean=0.0):
    rng = np.random.default_rng(seed)
    e = rng.standard_normal((m, n))
    x = np.zeros((m, n))
    for t in range(1, n):
        x[:, t] = rho * x[:, t - 1] + e[:, t]
    return x + mean


def test_the_filter_and_its_coefficient():
    x = ar_series(0.3)
    assert pw.phi_plus(x) == pytest.approx(0.3, abs=0.03)
    assert pw.phi_plus(ar_series(-0.3)) == 0.0                      # negative autocorrelation is left alone
    assert pw.phi_plus(ar_series(0.99, seed=2)) <= 0.95             # capped below 1
    f = pw.prewhiten(x, 0.3)
    assert f.shape == (6, 1749) and np.allclose(f, x[:, 1:] - 0.3 * x[:, :-1])
    # the mean keeps its sign: mean(e) ≈ (1 − φ) mean(d)
    y = ar_series(0.3, mean=0.5)
    assert pw.prewhiten(y, 0.3).mean() == pytest.approx(0.7 * y.mean(), rel=0.02)


def test_with_no_positive_autocorrelation_it_is_the_3_1_test():
    d = np.random.default_rng(4).standard_normal((6, 1750))
    a, b = spa.spa_test(d, np.random.default_rng(5)), pw.spa_test(d, np.random.default_rng(5))
    if b.phi == 0.0:
        assert (a.p_c, a.p_l, a.p_u, a.B) == (b.p_c, b.p_l, b.p_u, b.B)
    neg = ar_series(-0.2)
    a, b = spa.spa_test(neg, np.random.default_rng(5)), pw.spa_test(neg, np.random.default_rng(5))
    assert b.phi == 0.0 and (a.p_c, a.p_u) == (b.p_c, b.p_u)


def test_with_positive_autocorrelation_it_tests_the_filtered_series():
    x = ar_series(0.3)
    b = pw.spa_test(x, np.random.default_rng(5))
    ref = spa.spa_test(pw.prewhiten(x, b.phi), np.random.default_rng(5))
    assert b.phi > 0 and b.n == 1749 and (b.p_c, b.B) == (ref.p_c, ref.B)


def test_the_hedge_aware_form_filters_returns_and_factors_before_the_hedge():
    rng = np.random.default_rng(3)
    C = rng.standard_normal((1, 2506)) * 0.5 + 0.03
    r0 = 0.5 * C + ar_series(-0.3, n=2506, seed=8)                 # negative autocorrelation: nothing is filtered
    a = spa_hedged.spa_test(r0, np.random.default_rng(7), factors=C, window=(756, 1750))
    b = pw.spa_test_hedged(r0, np.random.default_rng(7), factors=C, window=(756, 1750))
    assert b.phi == 0.0 and (a.p_c, a.B) == (b.p_c, b.B)            # no positive autocorrelation: the 3.1 test
    r1 = 0.5 * C + ar_series(0.3, n=2506, seed=9)
    c = pw.spa_test_hedged(r1, np.random.default_rng(7), factors=C, window=(756, 1750))
    ref = spa_hedged.spa_test(pw.prewhiten(r1, c.phi), np.random.default_rng(7), factors=pw.prewhiten(C, c.phi),
                              window=(755, 1750))
    assert c.phi > 0.2 and (c.p_c, c.B) == (ref.p_c, ref.B)
    with pytest.raises(ValueError):
        pw.spa_test_hedged(r1, np.random.default_rng(7), factors=C, window=(0, 1750))
