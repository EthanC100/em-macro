"""The SPA test with one-sided AR(1) prewhitening: Protocol v4.0 draft, C6 (route B). DRAFT method, not in force.

Why. Under positive serial correlation the 3.1 test over-rejects (development scenario D07a: size 0.0594 at the 0.05
level, bound 0.06; 0.0017 at 0.001, bound 0.0015). The observed statistic is standardised by ``ω̂``, built from the
stationary bootstrap's own kernel, and with short blocks that kernel understates the true long-run variance. Longer
blocks were tried and do not repair it (``results/manhattan_sim/v2/spa_block_floor.json``). Filtering out positive
first-order autocorrelation before the bootstrap does, without harming the other worlds
(``results/manhattan_sim/v2/spa_d07a_repairs.json``).

What. For a family with variants ``d`` (variants × periods) on the window:

    φ̂_k   the lag-1 autocorrelation of variant k on the window
    φ⁺    max(0, mean_k φ̂_k)                                  one coefficient for the family
    e_t   d_t − φ⁺ d_{t−1}                                    (one period shorter)

and the test is the 3.1 test on ``e``. For ``0 ≤ φ⁺ < 1`` the mean of ``e`` is ``(1 − φ⁺)`` times the mean of ``d``
up to one period's edge effect, so ``max_k E[d_k] ≤ 0`` and ``max_k E[e_k] ≤ 0`` are the same null. Negative
autocorrelation is left alone: the 3.1 test already holds its size there (D07b), and filtering it out inflates the
size.

**One coefficient for the family**, not one per variant (the first experiment used one per variant). The
hedge-aware form below must filter the core factors as well, and its resampled hedged means are one matrix
product over factors that every variant shares. One family-level filter keeps the joint test intact.

**The hedge-aware form** (Protocol 3.1 §5.1, for D11, the hedged twins and H12): ``φ⁺`` is estimated on the live
hedged returns of the window. The **unhedged** returns and the **factors** are filtered with it, over the window and
the periods before it. The 3.1 hedge-aware test then runs on the filtered series: in every resample the hedge is
re-estimated on the filtered pseudo-series, so the filter comes **before** the hedge is re-estimated. The window
shifts one period earlier, because filtered period ``t`` is original period ``t + 1``.

With ``φ⁺ = 0`` both forms are the 3.1 tests exactly (a test checks it).
"""
from __future__ import annotations

import numpy as np

from . import hedge, spa, spa_hedged


def ar1(d: np.ndarray) -> np.ndarray:
    """Lag-1 autocorrelation of each row."""
    x = d - d.mean(axis=-1, keepdims=True)
    den = (x * x).sum(axis=-1)
    return np.where(den > 0, (x[..., 1:] * x[..., :-1]).sum(axis=-1) / np.where(den > 0, den, 1.0), 0.0)


def phi_plus(d: np.ndarray) -> float:
    """The family's coefficient: ``max(0, mean_k φ̂_k)``, capped below 1."""
    return float(min(max(0.0, float(np.mean(ar1(np.atleast_2d(d))))), 0.95))


def prewhiten(x: np.ndarray, phi: float) -> np.ndarray:
    """``x_t − φ x_{t−1}`` along the last axis (one period shorter)."""
    x = np.asarray(x, dtype=float)
    return x[..., 1:] - phi * x[..., :-1]


def spa_test(d: np.ndarray, rng: np.random.Generator, **kw) -> spa.SpaResult:
    """The 3.1 SPA test on the one-sided prewhitened variants. ``kw`` is passed to ``spa.spa_test``. The result's
    ``n`` is the filtered length, and the coefficient used is set as its attribute ``phi``."""
    d = np.atleast_2d(np.asarray(d, dtype=float))
    phi = phi_plus(d)
    res = spa.spa_test(d if phi == 0.0 else prewhiten(d, phi), rng, **kw)
    res.phi = phi
    return res


def spa_test_hedged(r: np.ndarray, rng: np.random.Generator, *, factors: np.ndarray, window: tuple[int, int],
                    **kw) -> spa.SpaResult:
    """The 3.1 hedge-aware SPA test on one-sided prewhitened unhedged returns and factors. ``r`` is
    ``(variants, periods)`` of unhedged returns, ``factors`` ``(K, periods)``, ``window = (first, n)``: as
    ``spa_hedged.spa_test``. ``kw`` is passed to it."""
    r = np.atleast_2d(np.asarray(r, dtype=float))
    C = np.atleast_2d(np.asarray(factors, dtype=float))
    w0, n = window
    live, _ = hedge.hedged(r, C)
    phi = phi_plus(live[:, w0 : w0 + n])
    if phi == 0.0:
        res = spa_hedged.spa_test(r, rng, factors=C, window=window, **kw)
    else:
        if w0 < 1:
            raise ValueError("prewhitening needs one period before the window")
        res = spa_hedged.spa_test(prewhiten(r, phi), rng, factors=prewhiten(C, phi), window=(w0 - 1, n), **kw)
    res.phi = phi
    return res
