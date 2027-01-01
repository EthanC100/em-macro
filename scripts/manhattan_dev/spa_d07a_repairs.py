"""Development experiment for the D07a V3 failure (route B, Protocol v4.0 draft C6). Synthetic, development worlds only.

    PYTHONPATH=. python scripts/manhattan_dev/spa_d07a_repairs.py 4000 1000 out.json

Three versions of the SPA test on the same families and the same block draws:

- ``base``: ``manhattan.stats.spa.spa_test`` as it stands (Protocol 3.1);
- ``prewhiten``: each variant filtered by its own estimated AR(1), ``e_t = d_t − φ̂ d_{t−1}``, then the same test on
  ``e``. For |φ| < 1 the mean of ``e`` is ``(1 − φ)`` times the mean of ``d``, so the null ``mean ≤ 0`` is unchanged;
- ``prewhiten_pos`` (a follow-up run, ``--pos``): as ``prewhiten`` with ``φ⁺ = max(φ̂, 0)``, so variants with
  negative estimated autocorrelation are left as they are;
- ``hac``: the observed statistic studentised by a Newey-West (Bartlett) long-run variance with Andrews' (1991) AR(1)
  plug-in bandwidth; the resampled statistics keep the bootstrap's own scale ``ω̂`` (the stationary-bootstrap
  kernel). Each is then a standard normal under the null: the observed one by the HAC estimate of the true
  long-run variance, the resampled one by the bootstrap's own.

Size: families with no edge from the D07a, D01 and D07b worlds (scenario ids RB-*). Power: families of the D07a and
D01 worlds where both hypotheses carry an edge giving the family portfolio an expected Sharpe ratio of 1.0. Nothing
here decides anything. The run is logged as an exploration note in results/manhattan_sim/runs.jsonl.
"""
from __future__ import annotations

import json
import math
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

import numpy as np

from manhattan.sim import seeds, world
from manhattan.stats import blocklen, bootstrap, spa

SIZE = world.SIZES["STD"]
ONLY_POS = False          # True: the follow-up run, one-sided prewhitening only (φ⁺ = max(φ̂, 0))
NOISE_SD_F = math.sqrt(0.05 + 0.25 + 0.30 / 2 + 0.40 / 12)
THETA_SHARPE_1 = 1.0 * NOISE_SD_F / 0.75
METHODS = ("base", "prewhiten", "hac", "prewhiten_pos")


def ar1_coef(d: np.ndarray) -> np.ndarray:
    x = d - d.mean(axis=1, keepdims=True)
    return np.clip((x[:, 1:] * x[:, :-1]).sum(axis=1) / (x * x).sum(axis=1), -0.95, 0.95)


def newey_west(d: np.ndarray) -> np.ndarray:
    """Bartlett-kernel long-run variance with Andrews' AR(1) plug-in bandwidth, per row."""
    n = d.shape[1]
    rho = ar1_coef(d)
    alpha = 4 * rho**2 / ((1 - rho) ** 2 * (1 + rho) ** 2)
    S = np.minimum(np.floor(1.1447 * (alpha * n) ** (1 / 3)), n // 4).astype(int)
    x = d - d.mean(axis=1, keepdims=True)
    out = (x * x).mean(axis=1)
    for k in range(d.shape[0]):
        for i in range(1, S[k] + 1):
            out[k] += 2 * (1 - i / (S[k] + 1)) * (x[k, i:] * x[k, :-i]).mean()
    return np.maximum(out, 1e-12)


def spa_hac(d: np.ndarray, rng: np.random.Generator, b_steps=spa.B_STEPS[:2], continue_at=spa.B_CONTINUE_AT) -> float:
    """``spa.spa_test`` with the observed statistic studentised by Newey-West; the resamples by the bootstrap's ω."""
    m, n = d.shape
    L = blocklen.protocol_block_length(d)
    q = 1.0 / L
    dbar = d.mean(axis=1)
    omega = np.sqrt(np.maximum(bootstrap.long_run_var(d, q), 0.0))
    omega_hac = np.sqrt(newey_west(d))
    rootn = math.sqrt(n)
    tstat = rootn * dbar / omega_hac
    T = max(0.0, float(tstat.max()))
    recentred = dbar >= -spa.recentring_threshold(omega_hac, n)
    shift_c = np.where(recentred, 0.0, tstat)
    parts, done = [], 0
    p_c = 1.0
    for i, to in enumerate(b_steps):
        while done < to:
            b = min(spa.CHUNK, to - done)
            means = bootstrap.block_means(d, bootstrap.draw_blocks(rng, n, q, b))
            parts.append(rootn * (means - dbar) / omega)
            done += b
        base = np.concatenate(parts)
        p_c = spa.p_value(np.maximum((base + shift_c).max(axis=1), 0.0), T)
        if i < len(continue_at) and p_c > continue_at[i]:
            break
    return float(p_c)


def one(args) -> list[float]:
    sid, kind, i, sha = args
    base = world.SCENARIOS[sid]
    over = {"pi1": 0.0} if kind == "null" else {"pi1": 1.0, "both": 1.0, "theta": ((THETA_SHARPE_1, 1.0),)}
    scn = replace(base, id=f"RB-{sid}-{kind}", **over)
    st = seeds.Streams(sha, 0, scn.id, "STD", i)
    fam = world.make_family(scn, SIZE, st, world.common(scn, st), 0, 0, 0)
    d = fam.X[:, :, world.EXPLORE:world.HISTORY].reshape(-1, world.RESERVE)
    rng = lambda: st.rng(seeds.BOOTSTRAP, 0)
    e = d[:, 1:] - ar1_coef(d)[:, None] * d[:, :-1]
    if ONLY_POS:
        ep = d[:, 1:] - np.maximum(ar1_coef(d), 0.0)[:, None] * d[:, :-1]
        return [float(spa.spa_test(ep, rng()).p_c)]
    return [float(spa.spa_test(d, rng()).p_c), float(spa.spa_test(e, rng()).p_c), spa_hac(d, rng())]


def main(n_null: int, n_edge: int, path: str) -> None:
    sha = seeds.prereg_hash()
    t0 = time.time()
    out = {"n_null": n_null, "n_edge": n_edge, "size": {}, "power": {}}
    jobs = [(s, "null", i, sha) for s in ("D07a", "D01", "D07b") for i in range(n_null)]
    jobs += [(s, "edge", i, sha) for s in ("D07a", "D01") for i in range(n_edge)]
    with ProcessPoolExecutor(3) as ex:
        res = list(ex.map(one, jobs, chunksize=16))
    by = {}
    for (s, kind, _, _), r in zip(jobs, res):
        by.setdefault((s, kind), []).append(r)
    for (s, kind), rows in by.items():
        p = np.array(rows)
        names = ("prewhiten_pos",) if ONLY_POS else METHODS[:3]
        stats = {m: {str(a): float((p[:, j] <= a).mean()) for a in (0.2, 0.05, 0.01)} for j, m in enumerate(names)}
        out["size" if kind == "null" else "power"][s] = stats
    out["seconds"] = round(time.time() - t0)
    json.dump(out, open(path, "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    if "--pos" in sys.argv:
        sys.argv.remove("--pos")
        ONLY_POS = True
    main(int(sys.argv[1]), int(sys.argv[2]), sys.argv[3])
