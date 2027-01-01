"""EXPLORATORY: does the core hedge of Protocol 3.1 §2.2 change route A's validity or power? (CORE_FACTORS_DRAFT.md)

Synthetic data only; no market data, no held-out world, nothing written under results/manhattan_sim/v3. Each
replication draws about 190 enrolled families (the million-screen dry run's count) whose component returns are

    r = α · (edge) + Σ_k b_k F_k + noise,      noise: AR(1) with φ drawn from −0.1 to 0.2, varying volatility, t(4)

with K = 4 core factors F (carry, trend, value, buy-and-hold) that earn premia (annual Sharpe 0.5, 0.4, 0.2, 0.3),
each family loading on them (factor variance about 40% of the total, carry loadings mostly positive). Eight families
carry a true edge α (family Sharpe 0.5 ×3, 1 ×3, 2 ×2) on top of their loadings. Then the forward test (3.1's weekly
e-process, e-LOND, N_F = 300, equal split, ten years) is run twice on the same families:

- **unhedged** (β = 0, X = r): what the forward recorder does until the core factors are frozen;
- **hedged**: X = r − β'_{t−1} C_t − Σ_k |Δβ_k| cost_k with 3.1 §2.2's rolling ridge (L_β = 756, κ = 0.1 trace(C'C)/K,
  an intercept), β estimated only from factor returns marked by the decision (one row of mark shift).

Reported: rejections of families with **no edge but factor loadings** (they make money from the premia, so an
unhedged rejection says "this portfolio made money", not "this is new"), true-edge detection, and V5 on hedged
no-edge components.

    python scripts/manhattan_dev/core_factor_hedge_sim.py --reps 20
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
from scipy.signal import lfilter

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from manhattan.sim import pipeline_v3  # noqa: E402
from manhattan.stats import elond, eprocess  # noqa: E402

OUT = ROOT / "results" / "manhattan_sim" / "exploratory" / "core_factor_hedge.json"
YEAR, WEEK = 252, 5
T_HIST, T_F = 1260, 2520                       # pre-freeze history for the hedge and scale, then ten forward years
T = T_HIST + T_F
K = 4
PREMIA = np.array([0.5, 0.4, 0.2, 0.3])        # annual Sharpe of carry, trend, value, buy-and-hold
FACTOR_COST = 2e-4                             # one-way cost per unit of factor traded (fraction of notional)
L_BETA, MARK = 756, 1
N_FAM, N_F, ALPHA = 190, 300, 0.05
PLANTED = ((0.5, 3), (1.0, 3), (2.0, 2))
FLOOR = 0.5


def factors(rng):
    """Daily factor returns in units of daily sd 1, with their premia, mildly correlated, slowly varying vol."""
    cor = np.array([[1, 0.2, -0.1, 0.3], [0.2, 1, -0.2, 0.1], [-0.1, -0.2, 1, 0.0], [0.3, 0.1, 0.0, 1]])
    L = np.linalg.cholesky(cor)
    z = rng.standard_normal((T, K)) @ L.T
    lv = lfilter([math.sqrt(1 - 0.995**2)], [1.0, -0.995], rng.standard_normal(T)) * 0.3
    return z * np.exp(lv - 0.045)[:, None] + PREMIA / math.sqrt(YEAR)


EXPOSURE = 1.0                                 # loading scale: 1 moderate (factors ~40% of variance), 2 heavy


def family(rng, F, S):
    """Component returns (H hypothesis portfolios + the family portfolio), daily sd about 1."""
    H = int(rng.integers(1, 4))
    comps = []
    for _ in range(H):
        b = rng.normal(0, 0.35, K) * EXPOSURE
        b[0] = abs(b[0]) + 0.1 * EXPOSURE        # carry-like loadings are mostly long the premium
        phi = rng.uniform(-0.1, 0.2)
        e = lfilter([math.sqrt(1 - phi * phi)], [1.0, -phi], rng.standard_t(4, T) / math.sqrt(2.0))
        lv = lfilter([math.sqrt(1 - 0.995**2)], [1.0, -0.995], rng.standard_normal(T)) * 0.45
        noise = e * np.exp(lv - 0.1)
        alpha = S / math.sqrt(YEAR * H) if S else 0.0
        r = alpha + F @ b + noise * math.sqrt(max(1 - b @ b * 0.25, 0.25))
        comps.append(r / r[:T_HIST].std())
    ph = np.vstack(comps)
    fam = ph.mean(axis=0)
    return np.vstack([ph, fam / fam[:T_HIST].std()])


def hedge(P, F):
    """3.1 §2.2: rolling ridge with an intercept on rows t − L_β .. t − 1 − MARK (factor marks known at the decision),
    κ = 0.1 trace(C'C)/K; X_t = r_t − β'C_t − Σ|Δβ| cost. P: (components, T)."""
    C = np.concatenate([np.ones((T, 1)), F], axis=1)                     # intercept + K factors
    cc = np.einsum("ti,tj->tij", C, C)
    ccum = np.concatenate([np.zeros((1, K + 1, K + 1)), np.cumsum(cc, axis=0)])
    X = np.full_like(P, np.nan)
    for c in range(P.shape[0]):
        cr = np.einsum("ti,t->ti", C, P[c])
        rcum = np.concatenate([np.zeros((1, K + 1)), np.cumsum(cr, axis=0)])
        t = np.arange(L_BETA + MARK, T)
        hi, lo = t - MARK, t - MARK - L_BETA
        A = ccum[hi] - ccum[lo]
        bvec = rcum[hi] - rcum[lo]
        kap = 0.1 * np.trace(A[:, 1:, 1:], axis1=1, axis2=2) / K
        pen = np.zeros((K + 1, K + 1))
        pen[1:, 1:] = np.eye(K)
        beta = np.linalg.solve(A + kap[:, None, None] * pen, bvec[..., None])[..., 0][:, 1:]
        dcost = np.concatenate([[0.0], (np.abs(np.diff(beta, axis=0)).sum(axis=1)) * FACTOR_COST * 100])
        X[c, t] = P[c, t] - (beta * F[t]).sum(axis=1) - dcost
    X[:, : L_BETA + MARK] = P[:, : L_BETA + MARK]
    return X


def forward(comps_list):
    """3.1's weekly forward test for every family enrolled at once (week 0 = day T_HIST), equal split."""
    n, W = len(comps_list), T_F // WEEK
    wealth, guard = np.ones((n, W)), np.zeros((n, W), dtype=bool)
    v5 = []
    for j, P in enumerate(comps_list):
        wi = eprocess.weekly_inputs(P, T_HIST, W, FLOOR)
        cum = eprocess.cumulative_log(eprocess.log_increments(wi["Y"], wi["bet"]))
        cw = eprocess.wealth_paths(cum)
        wealth[j] = eprocess.family_wealth(cw)[1:]
        guard[j] = eprocess.family_guard(cw, wi["Z"])
        v5.append(cw.max(axis=1))
    start = np.zeros(n, dtype=int)
    res = elond.run(wealth, guard, start, N_F, ALPHA, gammas=pipeline_v3.equal_split_gammas(start, N_F))
    return res["reject_at"], v5


def replication(seed):
    rng = np.random.default_rng(seed)
    F = factors(rng)
    S = np.zeros(N_FAM)
    i = 0
    for s, k in PLANTED:
        S[i : i + k] = s
        i += k
    fams = [family(rng, F, S[j]) for j in range(N_FAM)]
    out = {}
    for arm in ("unhedged", "hedged"):
        comps = fams if arm == "unhedged" else [hedge(P, F) for P in fams]
        rej, v5 = forward(comps)
        null = S == 0
        tm = np.concatenate([v5[j] for j in np.flatnonzero(null)])
        out[arm] = {"no_edge_rejected": int((rej[null] >= 0).sum()), "no_edge": int(null.sum()),
                    "v5_20": float((tm >= 20).mean()), "v5_100": float((tm >= 100).mean()),
                    "planted": {str(s): [None if r < 0 else round((r + 1) * WEEK / YEAR, 2) for r in rej[S == s]]
                                for s, _ in PLANTED},
                    "fwd_sharpe_no_edge_mean": float(np.mean([c[-1, T_HIST:].mean() / c[-1, T_HIST:].std()
                                                              * math.sqrt(YEAR) for c, z in zip(comps, null) if z]))}
    return out


def summarise(reps):
    s = {}
    for arm in ("unhedged", "hedged"):
        rs = [r[arm] for r in reps]
        d = {"no_edge_families": sum(r["no_edge"] for r in rs),
             "no_edge_rejected_10y": sum(r["no_edge_rejected"] for r in rs),
             "v5_null_components_reaching_20": float(np.mean([r["v5_20"] for r in rs])),
             "v5_null_components_reaching_100": float(np.mean([r["v5_100"] for r in rs])),
             "mean_forward_sharpe_of_no_edge_families": float(np.mean([r["fwd_sharpe_no_edge_mean"] for r in rs]))}
        for sname, _ in PLANTED:
            ys = [y for r in rs for y in r["planted"][str(sname)]]
            hit = [y for y in ys if y is not None]
            d[f"S{sname}"] = {"families": len(ys), "rejected_10y": len(hit),
                              "median_years": float(np.median(hit)) if len(hit) * 2 >= len(ys) and hit else None}
        s[arm] = d
    return s


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--reps", type=int, default=20)
    ap.add_argument("--first-seed", type=int, default=100_000)
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--exposure", type=float, default=1.0, help="factor loading scale (1 moderate, 2 heavy)")
    a = ap.parse_args(argv)
    global EXPOSURE
    EXPOSURE = a.exposure
    reps = []
    for r in range(a.reps):
        t0 = time.time()
        reps.append(replication(a.first_seed + r))
        res = {"label": "exploratory; synthetic; seeds 100,000+", "exposure": EXPOSURE, "reps": len(reps),
               "summary": summarise(reps)}
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
        print(r, round(time.time() - t0, 1), {k: (v["no_edge_rejected_10y"], v["S2.0"]["rejected_10y"])
                                               for k, v in res["summary"].items()}, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
