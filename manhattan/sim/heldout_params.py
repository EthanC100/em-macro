"""The held-out parameter sets of SIM_PREREG section 8.2 and SIM_PREREG_v2 section 3.2.

Set ``k`` (1, 2, 3) fixes every range of SIM_PREREG section 3.2 "by draws from a random generator seeded with the
SHA-256 of the text ``manhattan-sim-heldout-<k>-`` followed by this file's SHA-256" (``seeds.heldout_rng``). H12's
values come from the same construction with **SIM_PREREG_v2's** SHA-256, so they do not disturb version 1's draws.

**Readings** (stated here, before any held-out world has been run; they are owner decision 01-D5):

1. *What a set fixes.* A range written as an interval ("in [0.3, 0.6]", "1-5%", "5..21", "2-5 years") or as a
   finite choice ("in {10, 30, 100}", "0.3 or 0.7" without probabilities) is **one value per set**. A
   distribution written as such ("uniform", "log-uniform", "with probability", "at a uniform date") is drawn
   afresh inside every replication, from the replication's own streams.
2. *How a value is drawn.* An interval of reals: uniform. An interval of integers: uniform on the integers, both
   ends included. A finite choice: uniform over its members.
3. *Order.* One generator per set; the scenarios in the order of SIM_PREREG section 3.2's table, and inside each
   scenario its ranges in the order they are written. Composite H11 draws nothing: it takes the values of the
   scenarios it names (H01, H05 with ``K = 10``, H06, H10). H12 has its own generator (version 2's hash).
4. *H08x's crash rate.* Section 3.2 says only "fewer than 1 crash expected in the forward life". It is not a
   range, so no value is drawn for it: the expected number of crashes in a family's forward life is fixed at
   **0.5** (``H08X_EXPECTED_CRASHES``). H08m's is fixed at **2**, the section's floor.
5. *H02c.* The mixing weight ``k`` is computed from the drawn first-order autocorrelation ``ρ`` by solving
   ``k(1 − k) / ((1 − k)² + k²) = ρ`` for ``k < 1/2``.

Nothing here runs a method. Drawing a set is deterministic arithmetic on two public hashes; the runner still
refuses every held-out scenario outside a tagged confirmation run.
"""
from __future__ import annotations

import math

import numpy as np

from . import seeds

ORDER = ("H01", "H02a", "H02b", "H02c", "H03", "H04", "H05", "H06", "H07", "H08m", "H08x", "H09", "H10", "H11")
H08M_EXPECTED_CRASHES = 2.0
H08X_EXPECTED_CRASHES = 0.5


def _u(rng: np.random.Generator, lo: float, hi: float) -> float:
    return float(rng.uniform(lo, hi))


def _i(rng: np.random.Generator, lo: int, hi: int) -> int:
    return int(rng.integers(lo, hi + 1))


def _c(rng: np.random.Generator, options: tuple):
    return options[int(rng.integers(len(options)))]


def staleness_weight(rho: float) -> float:
    """``k`` in ``(1 − k) x_t + k x_{t−1}`` with first-order autocorrelation ``rho`` (0 ≤ rho < 1/2), ``k < 1/2``."""
    if not 0 <= rho < 0.5:
        raise ValueError("rho must lie in [0, 0.5)")
    if rho == 0:
        return 0.0
    # rho((1-k)^2 + k^2) = k(1-k)  <=>  (2 rho + 1) k^2 - (2 rho + 1) k + rho = 0
    a = 2 * rho + 1
    return (a - math.sqrt(a * a - 4 * a * rho)) / (2 * a)


def draw_v1(rng: np.random.Generator) -> dict:
    """Every value of SIM_PREREG section 3.2 for one set, in the order of reading 3."""
    p: dict = {}
    p["H01"] = {"w_c": _u(rng, 0.3, 0.6), "mirror_share": _u(rng, 0.2, 0.5), "mirror_r": _u(rng, 0.6, 0.9)}
    p["H02a"] = {"H": _i(rng, 5, 21)}
    p["H02b"] = {"H": _i(rng, 2, 21)}
    rho = _u(rng, 0.03, 0.10)
    p["H02c"] = {"rho": rho, "k": staleness_weight(rho)}
    p["H03"] = {"calm_stay": _u(rng, 500, 1500), "stress_stay": _u(rng, 60, 250), "stress_vol": _u(rng, 2, 3)}
    p["H04"] = {"episodes_per_decade": _i(rng, 1, 3), "episode_days": _i(rng, 20, 60),
                "w_c_stress": _u(rng, 0.7, 0.9), "stress_vol": _u(rng, 2, 4), "share_plus": _u(rng, 0.5, 1.0)}
    p["H05"] = {"K": _c(rng, (10, 30, 100)), "pi1": _u(rng, 0.01, 0.05)}
    p["H06"] = {"retention_B": _c(rng, (0.3, 0.7)), "half_life_B": _u(rng, 3, 6), "half_life_C": _u(rng, 1, 2)}
    p["H07"] = {}
    p["H08m"] = {"share": _u(rng, 0.05, 0.20), "J": _u(rng, 15, 40), "expected_crashes": H08M_EXPECTED_CRASHES}
    p["H08x"] = {"share": _u(rng, 0.05, 0.20), "J": _u(rng, 100, 400), "expected_crashes": H08X_EXPECTED_CRASHES}
    p["H09"] = {"late_share": _u(rng, 0.2, 0.4), "late_years": _u(rng, 2, 5), "loss_years": _u(rng, 2, 5)}
    p["H10"] = {"missing": _u(rng, 0.01, 0.05), "gap_days": _i(rng, 1, 5), "revised": _u(rng, 0.02, 0.05),
                "stopped": _u(rng, 0.01, 0.03), "final_loss": _u(rng, 5, 20)}
    p["H11"] = {"H01": p["H01"], "H05": dict(p["H05"], K=10), "H06": p["H06"], "H10": p["H10"]}
    return p


def draw_h12(rng: np.random.Generator) -> dict:
    """SIM_PREREG_v2 section 3.2: H12's values for one set."""
    K = _c(rng, (1, 2, 3, 4))
    return {"K": K, "factor_sharpe": [_u(rng, 0.0, 0.8) for _ in range(K)], "factor_corr": _u(rng, 0.0, 0.5),
            "beta_annual_sd": _u(rng, 0.05, 0.4), "constant_beta_share": _u(rng, 0.0, 0.5)}


def heldout_set(k: int, sha_v1: str, sha_v2: str) -> dict:
    """``{scenario id: parameters}`` of held-out set ``k``, H01 to H12. ``sha_v1`` and ``sha_v2`` are the recorded
    SHA-256 of SIM_PREREG.md and SIM_PREREG_v2.md (``seeds.prereg_hash()``, ``prereg_v2.prereg_v2_hash()``)."""
    out = draw_v1(seeds.heldout_rng(k, sha_v1))
    out["H12"] = draw_h12(seeds.heldout_rng(k, sha_v2))
    return out
