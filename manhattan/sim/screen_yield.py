"""How many families of one batch would pass the screen: a development experiment (no criterion, no held-out world).

    python -m manhattan.sim.screen_yield [--null 2000] [--edge 600] [--workers 4] [--draws 2000]

The question (from the owner, through the master chat, 2026-12-21): for one batch of about 400 families, how many
pass each screening candidate, how many of those have a true edge, and how many are false, across prevalence and
effect size. The pre-registered development scenarios answer it only for batches of 8 to 16 families. So this
builds the answer from the development **world** and the pre-registered **procedures**:

1. **Pools of single families** drawn from SIM_PREREG §2.3's default world (weights, noise, variants, horizon):
   a pool with no edge, and pools with an edge. Each family gets the protocol's own designated statistics: the SPA
   p-value on its reserve window (``spa.spa_test``, candidate (i)'s input) and the betting e-value replayed through
   the reserve (§4.5, candidate (ii)'s input), via ``pipeline.evaluate_family``.
   Candidate (i)'s p-value is computed as production computes it, continuing to 99,999 resamples (§5.2), not at
   the simulation's declared cap of 9,999 (SIM_PREREG §2.5(a)): in a batch of 400 the bar for a first rejection is
   far below 1/9,999. Both are kept (``p``, ``p_sim``).
2. **Batches of 400** drawn from the pools: ``Binomial(400, π)`` families from an edge pool, the rest from the null
   pool. Each batch goes through ``screening.BatchBH`` (i) and ``screening.EbhElond`` (ii), unchanged, as the
   **first batch** of a programme under two schedules: production's (``N = 120``, ``γ_1 = 0.01715``), and a
   single-batch programme (``N = 1``, ``γ_1 = 0.9``, the most a first batch can be given).

Edge pools: the default mixture of §2.3 (hypothesis edges 0.5, 1.0, 1.5 with probabilities 0.5, 0.3, 0.2; one or both
hypotheses), and three fixed effect sizes where both hypotheses carry ``θ_h`` chosen so that the family portfolio's
expected true Sharpe ratio is 0.25 (``θ_min``), 0.5 or 1.0.

**What it leaves out.** Families of a real batch share one reserve window (the common factor, ``w_c = 0.05``); here
each family is drawn on its own. Candidate (ii) is valid under any dependence; candidate (i)'s across-batch condition
does not concern a first batch. The edge pools use the development world, which is the best case: no fat tails,
serial correlation, selection or hedge. Every figure here is development material and decides nothing.
"""
from __future__ import annotations

import argparse
import json
import math
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

import numpy as np

from manhattan.stats import screening, spa

from . import pipeline, run, seeds, world

SIZE = world.SIZES["STD"]                        # 2 hypotheses x 6 variants, as every STD development run
N_BATCH = 400
PREVALENCE = (0.0, 0.02, 0.05, 0.10)
SCHEDULES = {"production (N = 120)": 120, "single batch (N = 1)": 1}
NOISE_SD_F = math.sqrt(sum(world.DEFAULT_WEIGHTS[:2]) + world.DEFAULT_WEIGHTS[2] / SIZE.H
                       + world.DEFAULT_WEIGHTS[3] / (SIZE.H * SIZE.m))
MEAN_Q = 0.75                                    # E[q_v], q_v uniform on (0.5, 1)


def theta_for_sharpe(s: float) -> float:
    """``θ_h`` (both hypotheses) whose family portfolio has expected true Sharpe ratio ``s``."""
    return s * NOISE_SD_F / MEAN_Q


POOLS = {"null": dict(pi1=0.0),
         "mixture": dict(pi1=1.0),
         "sharpe 0.25": dict(pi1=1.0, both=1.0, theta=((theta_for_sharpe(0.25), 1.0),)),
         "sharpe 0.5": dict(pi1=1.0, both=1.0, theta=((theta_for_sharpe(0.5), 1.0),)),
         "sharpe 1.0": dict(pi1=1.0, both=1.0, theta=((theta_for_sharpe(1.0), 1.0),))}


def one_family(args) -> dict:
    """The designated statistics of family ``i`` of pool ``name`` (its own seed; a scenario id outside every
    pre-registered one, so no development stream is reused)."""
    name, i, sha = args
    scn = replace(world.Scenario(f"SY-{name}", "screen yield", ("STD",)), **POOLS[name])
    streams = seeds.Streams(sha, seeds.DEVELOPMENT, scn.id, "STD", i)
    cm = world.common(scn, streams)
    fam = world.make_family(scn, SIZE, streams, cm, 0, 0, 0)
    ev = pipeline.evaluate_family(fam, streams, keep_forward=False)
    d = fam.X[:, :, world.EXPLORE : world.HISTORY].reshape(-1, world.RESERVE)
    prod = spa.spa_test(d, streams.rng(seeds.BOOTSTRAP, fam.idx), b_steps=spa.B_STEPS)    # production: to 99,999
    return {"p": float(prod.p_c), "p_sim": float(ev.p_c), "E": float(ev.E), "reserve_null": bool(fam.reserve_null),
            "has_edge": bool(fam.has_edge), "sharpe": float(fam.true_sharpe_f)}


def build_pools(n_null: int, n_edge: int, workers: int, sha: str) -> dict:
    jobs = [(name, i, sha) for name in POOLS for i in range(n_null if name == "null" else n_edge)]
    with ProcessPoolExecutor(max_workers=workers) as ex:
        rows = list(ex.map(one_family, jobs, chunksize=8))
    pools: dict = {name: [] for name in POOLS}
    for (name, _, _), r in zip(jobs, rows):
        pools[name].append(r)
    return pools


def screen(pools: dict, edge_pool: str, pi: float, N: int, draws: int, rng: np.random.Generator) -> dict:
    """Mean survivors, true edges among them and false survivors per batch of ``N_BATCH``, for both candidates."""
    null, edge = pools["null"], pools[edge_pool]
    tot = {c: np.zeros(5) for c in ("i", "ii")}     # survivors, with an edge, false (reserve-null), FDP, edge >= θ_min
    for _ in range(draws):
        k = rng.binomial(N_BATCH, pi)
        fams = [null[j] for j in rng.integers(len(null), size=N_BATCH - k)] + \
               [edge[j] for j in rng.integers(len(edge), size=k)]
        for cand, proc, key in (("i", screening.BatchBH(N), "p"), ("ii", screening.EbhElond(N), "E")):
            rej = proc.step(np.array([f[key] for f in fams])).rejected
            n = int(rej.sum())
            true = sum(1 for f, r in zip(fams, rej) if r and f["has_edge"])
            false = sum(1 for f, r in zip(fams, rej) if r and f["reserve_null"])
            big = sum(1 for f, r in zip(fams, rej) if r and f["sharpe"] >= world.THETA_MIN)
            tot[cand] += (n, true, false, false / n if n else 0.0, big)
    return {c: dict(zip(("survivors", "with_edge", "false", "fdr", "with_edge_at_least_theta_min"), (v / draws).tolist()))
            for c, v in tot.items()}


def single_family_rates(pools: dict, N: int) -> dict:
    """Per pool: the share of families whose statistic alone clears the bar a lone first rejection needs in a batch
    of ``N_BATCH``: ``p ≤ α γ_1 / n`` for (i), ``E ≥ n / (α γ_1)`` for (ii). A plain-words yardstick."""
    from manhattan.stats.schedule import gamma
    g = gamma(1, N)
    out = {}
    for name, rows in pools.items():
        p, E = np.array([r["p"] for r in rows]), np.array([r["E"] for r in rows])
        out[name] = {"i": float(np.mean(p <= screening.ALPHA_S * g / N_BATCH)),
                     "ii": float(np.mean(E >= N_BATCH / (screening.ALPHA_S * g))),
                     "median_E": float(np.median(E)), "median_p": float(np.median(p)),
                     "mean_sharpe": float(np.mean([r["sharpe"] for r in rows]))}
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m manhattan.sim.screen_yield", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--null", type=int, default=2000)
    ap.add_argument("--edge", type=int, default=600)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--draws", type=int, default=2000)
    ap.add_argument("--out", type=Path, default=run.OUT / "v2" / "screen_yield.json")
    a = ap.parse_args(argv)
    t0 = time.time()
    sha = seeds.prereg_hash()
    pools = build_pools(a.null, a.edge, a.workers, sha)
    rng = np.random.default_rng(20261221)
    result = {"n_batch": N_BATCH, "pool_sizes": {k: len(v) for k, v in pools.items()}, "draws": a.draws,
              "theta_h": {k: v["theta"][0][0] for k, v in POOLS.items() if "theta" in v},
              "single_family": {s: single_family_rates(pools, N) for s, N in SCHEDULES.items()}, "screen": {}}
    for s, N in SCHEDULES.items():
        for name in POOLS:
            if name == "null":
                continue
            for pi in PREVALENCE:
                if pi == 0 and name != "mixture":
                    continue                          # no edge pool is used at π = 0
                result["screen"][f"{s} | {name} | {pi}"] = screen(pools, name, pi, N, a.draws, rng)
    result["seconds"] = round(time.time() - t0, 1)
    a.out.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    print(f"wrote {a.out} in {result['seconds']} s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
