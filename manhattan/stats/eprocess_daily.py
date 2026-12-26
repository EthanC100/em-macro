"""The forward betting process of Protocol v4.0 C8 (decision 01-D14): **daily** test periods.

Protocol 3.1 §6.3–§6.4 (``manhattan.stats.eprocess``) bets once a week. v4.0 C8 keeps every element and changes three:

    test period     one trading day:  Z_d = P_d / s_d   (s_d the EWMA scale of §6.3, from days before d)
    truncated       Y_d = max(Z_d, −c),  c = 6                                         (unchanged)
    fractions       Λ = {0.15, 0.075, 0.0375}: 3.1's 0.9/c · 2^(−j) for j = 0, 1, 2     (3.1: j = 0..5)
    VR rule         decided before each day over the 252 standardised daily returns before it (limit 1.25)
    guard           §6.3's confidence sequence on the daily untruncated Z, from m = 252 days
    e-LOND          still evaluated once a week, on the wealth and guard at the end of each week (``to_weeks``)

Wealth, family wealth (the mean over components) and the guard's form are 3.1's, and ``eprocess.py`` is not
changed: it is hashed into version 1's records. This module is written for any period length; with ``period=5`` and
3.1's six fractions it reproduces ``eprocess.weekly_inputs`` and its wealth exactly (tested), which is what makes the
daily process a change of one parameter, not a new design.
"""
from __future__ import annotations

import math

import numpy as np

from . import eprocess

PERIOD = 1                                  # days per test period (3.1: 5)
LAMBDAS = eprocess.lambdas()[:3]            # 0.15, 0.075, 0.0375
GUARD_M = 252                               # periods before the guard can hold (3.1: 52 weeks)
VR_WINDOW, VR_LIMIT, VR_LAGS = eprocess.VR_WINDOW, eprocess.VR_LIMIT, eprocess.VR_LAGS
C = eprocess.C_WEEKLY
WEEK = eprocess.DAYS


def variance_ratio_before(z: np.ndarray, first_day: int, n_periods: int, period: int = PERIOD) -> np.ndarray:
    """``VR̂`` over the 252 daily standardised returns before each period's first day; 1 where fewer exist.
    ``(components, n_periods)``. With ``period=5`` this is ``eprocess.weekly_variance_ratio``."""
    z = np.atleast_2d(np.asarray(z, dtype=float))
    out = np.ones((z.shape[0], n_periods))
    starts = first_day + period * np.arange(n_periods)
    ok = starts >= VR_WINDOW
    if not ok.any():
        return out
    win = np.lib.stride_tricks.sliding_window_view(z, VR_WINDOW, axis=1)[:, starts[ok] - VR_WINDOW, :]
    x = win - win.mean(axis=2, keepdims=True)
    den = np.einsum("kwi,kwi->kw", x, x)
    vr = np.ones(den.shape)
    for j in range(1, VR_LAGS + 1):
        vr += 2.0 * (1.0 - j / 5.0) * np.einsum("kwi,kwi->kw", x[:, :, j:], x[:, :, :-j]) / np.where(den > 0, den, 1)
    out[:, ok] = np.where(den > 0, vr, 1.0)
    return out


def inputs(P: np.ndarray, first_day: int, n_periods: int, floor: float, period: int = PERIOD,
           c: float = C) -> dict:
    """Standardised returns per test period for ``n_periods`` periods from day ``first_day``: ``Z``, ``Y``, ``bet``,
    ``vr`` and the period scale ``s``, each ``(components, n_periods)``. ``P`` is ``(components, days)`` and holds the
    days before ``first_day`` that supply the start-up history. Everything for a period uses only earlier days."""
    P = np.atleast_2d(np.asarray(P, dtype=float))
    last = first_day + period * n_periods
    if last > P.shape[1]:
        raise ValueError("not enough days for that many periods")
    s_d = eprocess.daily_scale(P, floor)
    psum = P[:, first_day:last].reshape(P.shape[0], n_periods, period).sum(axis=2)
    s_p = math.sqrt(period) * s_d[:, first_day:last:period]
    Z = psum / s_p
    vr = variance_ratio_before(P / s_d, first_day, n_periods, period)
    return {"Z": Z, "Y": np.maximum(Z, -c), "bet": vr <= VR_LIMIT, "vr": vr, "s": s_p}


def log_increments(Y: np.ndarray, bet: np.ndarray, lambdas: np.ndarray = LAMBDAS) -> np.ndarray:
    """``ln(1 + λ Y)`` for each ``λ``, zero where no bet is placed: ``(components, len(lambdas), periods)``."""
    lam = np.asarray(lambdas, dtype=float)[None, :, None]
    return np.where(bet[:, None, :], np.log1p(lam * Y[:, None, :]), 0.0)


cumulative_log = eprocess.cumulative_log
wealth_paths = eprocess.wealth_paths
family_wealth = eprocess.family_wealth


def guard_lower(Z: np.ndarray, m: int = GUARD_M) -> np.ndarray:
    """§6.3's lower confidence bound after each period, from period ``m`` (``-inf`` before)."""
    return eprocess.guard_lower(Z, m=m)


def family_guard(component_wealth: np.ndarray, Z: np.ndarray, m: int = GUARD_M) -> np.ndarray:
    """Whether the guard holds after each period, for the leading component (3.1's rule, daily ``m``)."""
    low = guard_lower(Z, m)
    lead = np.argmax(component_wealth[:, 1:], axis=0)
    return low[lead, np.arange(low.shape[1])] > 0.0


def to_weeks(path: np.ndarray, period: int = PERIOD) -> np.ndarray:
    """A per-period path after each period (``(..., periods)``), read at the end of each whole week: e-LOND's clock.
    Reading an e-process less often keeps its validity."""
    per = WEEK // period
    if WEEK % period:
        raise ValueError("a week must hold a whole number of periods")
    n = path.shape[-1] // per
    return path[..., per - 1 : n * per : per]
