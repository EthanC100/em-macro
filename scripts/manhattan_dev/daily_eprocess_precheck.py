"""EXPLORATORY pre-check of the daily e-process (Protocol v4.0 C8, decision 01-D14) on development worlds D07a (serial
correlation +0.2) and D01 (the control), before Ethan adopts it. **Not the registered run.**

- It uses replication numbers from 100,000 upwards: the registered runs use 0 to 1,999, so no record here can ever be
  mistaken for, or merged with, a route A record. It writes nothing under ``results/manhattan_sim/v3/``.
- It never touches held-out worlds and never feeds a confirmation.
- On the same families of each replication it runs E-ALL's forward test twice: 3.1's weekly e-process (``eprocess``)
  and the daily one (``eprocess_daily``), both with the equal split, ``N_F`` = version 1's E-ALL value.

It reports what V2 and V5 measure: the forward false discovery proportion at years 3, 5 and 10 (V2: mean at most
0.06 on the upper confidence end) and the share of null components whose tracking wealth ever reaches 20 and 100
(V5: at most 0.06 and 0.015).

    python scripts/manhattan_dev/daily_eprocess_precheck.py --reps 100
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from manhattan.sim import pipeline, pipeline_v3 as p3, seeds, world  # noqa: E402
from manhattan.stats import elond, eprocess, eprocess_daily  # noqa: E402

FIRST_REP = 100_000
OUT = ROOT / "results" / "manhattan_sim" / "exploratory" / "daily_eprocess_precheck.json"


def weekly_eval(fam, lambdas=None):
    """3.1's weekly e-process on the same family; ``lambdas`` replaces 3.1's six fractions (the top-3 option)."""
    comps = pipeline.components(fam.X)
    n_weeks = (fam.X.shape[2] - world.EXPLORE) // world.WEEK
    wi = eprocess.weekly_inputs(comps, world.EXPLORE, n_weeks, pipeline.SCALE_FLOOR)
    if lambdas is None:
        cum = eprocess.cumulative_log(eprocess.log_increments(wi["Y"], wi["bet"]))
    else:
        cum = eprocess_daily.cumulative_log(eprocess_daily.log_increments(wi["Y"], wi["bet"], lambdas))
    R = pipeline.RESERVE_WEEKS
    cum_fwd = cum[:, :, R:] - cum[:, :, R : R + 1]
    return cum_fwd, wi["Z"][:, R:], np.exp(cum_fwd).mean(axis=1).max(axis=1)


def weekly_forward(fams, weekly, N_F):
    order = sorted(range(len(fams)), key=lambda i: (fams[i].freeze, fams[i].idx))
    W = pipeline.PROGRAMME_WEEKS
    n = len(order)
    wealth, guard, start = np.ones((n, W)), np.zeros((n, W), dtype=bool), np.zeros(n, dtype=int)
    for j, i in enumerate(order):
        cum_fwd, Z, _ = weekly[i]
        week = fams[i].freeze // world.WEEK
        start[j] = week
        cw = eprocess.wealth_paths(cum_fwd, start=0)
        wealth[j, week:] = eprocess.family_wealth(cw)[1:]
        guard[j, week:] = eprocess.family_guard(cw, Z)
    g = p3.equal_split_gammas(start, N_F)
    res = elond.run(wealth, guard, start, N_F, gammas=g)
    day = np.where(res["reject_at"] >= 0, world.WEEK * (res["reject_at"] + 1 + pipeline.LAG_WEEKS), -1)
    day = np.where(day > world.T_END, -1, day)
    out = np.full(len(fams), -1)
    out[order] = day
    return out


def metrics(fams, reject_day, track_max, comp_null):
    fnull = np.array([f.forward_null for f in fams], dtype=bool)
    out = {}
    for y in pipeline.YEAR_CHECKPOINTS:
        hit = (reject_day >= 0) & (reject_day <= y * world.YEAR)
        k, v = int(hit.sum()), int((hit & fnull).sum())
        out[f"fdp_y{y}"] = v / max(k, 1)
        out[f"rej_y{y}"] = k
    tm = np.concatenate(track_max)
    cn = np.concatenate(comp_null)
    out["m5_den"] = int(cn.sum())
    out["m5_20"] = int((tm[cn] >= 20).sum())
    out["m5_100"] = int((tm[cn] >= 100).sum())
    q1 = world.T_END // 4
    target = [i for i, f in enumerate(fams) if not f.forward_null and f.freeze < q1]
    out["power_den"] = len(target)
    out["power_num"] = int(sum(1 for i in target if reject_day[i] >= 0))
    return out


def daily_eval(fam):
    """The daily e-process (``eprocess_daily``, v4.0 C8 as proposed) on the same family: per-day forward record."""
    comps = pipeline.components(fam.X)
    n_days = fam.X.shape[2] - world.EXPLORE
    wi = eprocess_daily.inputs(comps, world.EXPLORE, n_days, pipeline.SCALE_FLOOR)
    cum = eprocess_daily.cumulative_log(eprocess_daily.log_increments(wi["Y"], wi["bet"]))
    R = world.RESERVE
    cum_fwd = cum[:, :, R:] - cum[:, :, R : R + 1]
    return cum_fwd, wi["Z"][:, R:], np.exp(cum_fwd).mean(axis=1).max(axis=1), float(wi["bet"].mean())


def daily_forward(fams, daily, N_F):
    """E-LOND on the weekly clock, reading each family's daily wealth and guard (m = 252 days) at week ends."""
    order = sorted(range(len(fams)), key=lambda i: (fams[i].freeze, fams[i].idx))
    W = pipeline.PROGRAMME_WEEKS
    n = len(order)
    wealth, guard, start = np.ones((n, W)), np.zeros((n, W), dtype=bool), np.zeros(n, dtype=int)
    for j, i in enumerate(order):
        cum_fwd, Z, _, _ = daily[i]
        week = fams[i].freeze // world.WEEK
        start[j] = week
        cw = eprocess_daily.wealth_paths(cum_fwd, start=0)
        fw = eprocess_daily.to_weeks(eprocess_daily.family_wealth(cw)[1:])
        gd = eprocess_daily.to_weeks(eprocess_daily.family_guard(cw, Z))
        k = min(len(fw), W - week)
        wealth[j, week : week + k], guard[j, week : week + k] = fw[:k], gd[:k]
    g = p3.equal_split_gammas(start, N_F)
    res = elond.run(wealth, guard, start, N_F, gammas=g)
    day = np.where(res["reject_at"] >= 0, world.WEEK * (res["reject_at"] + 1 + pipeline.LAG_WEEKS), -1)
    day = np.where(day > world.T_END, -1, day)
    out = np.full(len(fams), -1)
    out[order] = day
    return out


ARMS = ("weekly", "daily", "weekly_top3")


def replication(scenario_id, rep, sha, arms=ARMS):
    scn, size = p3.scenario_of(scenario_id), p3.size_of("STD")
    streams = seeds.Streams(sha, seeds.DEVELOPMENT, scenario_id, "STD", rep)
    fams = [f for _, _, b in world.batches(replace(scn, adaptive=None), size, streams) for f in b]
    comp_null = [f.component_edges <= 0 for f in fams]
    out = {"n_families": len(fams)}
    if "daily" in arms:
        daily = [daily_eval(f) for f in fams]
        out["daily"] = metrics(fams, daily_forward(fams, daily, size.N_F_all), [d[2] for d in daily], comp_null)
        out["bet_rate_daily"] = float(np.mean([d[3] for d in daily]))
    for arm, lams in (("weekly", None), ("weekly_top3", eprocess.lambdas()[:3])):
        if arm in arms:
            w = [weekly_eval(f, lams) for f in fams]
            out[arm] = metrics(fams, weekly_forward(fams, w, size.N_F_all), [x[2] for x in w], comp_null)
    return out


def mean_ci(x):
    x = np.asarray(x, dtype=float)
    m = float(x.mean())
    se = float(x.std(ddof=1) / math.sqrt(len(x))) if len(x) > 1 else float("nan")
    return [round(m, 5), round(m - 1.96 * se, 5), round(m + 1.96 * se, 5)]


def summary(reps):
    out = {}
    for arm in [a for a in ARMS if a in reps[0]]:
        rs = [r[arm] for r in reps]
        s = {f"V2 FDP year {y}": mean_ci([r[f"fdp_y{y}"] for r in rs]) for y in pipeline.YEAR_CHECKPOINTS}
        den = sum(r["m5_den"] for r in rs)
        s["V5 null components reaching 20"] = round(sum(r["m5_20"] for r in rs) / max(den, 1), 5)
        s["V5 null components reaching 100"] = round(sum(r["m5_100"] for r in rs) / max(den, 1), 5)
        s["power by year 10 (families with an edge frozen in the first quarter)"] = round(
            sum(r["power_num"] for r in rs) / max(sum(r["power_den"] for r in rs), 1), 4)
        s["rejections per replication by year 10"] = round(float(np.mean([r["rej_y10"] for r in rs])), 2)
        out[arm] = s
    if "bet_rate_daily" in reps[0]:
        out["bet_rate_daily"] = round(float(np.mean([r["bet_rate_daily"] for r in reps])), 4)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--reps", type=int, default=100)
    ap.add_argument("--scenarios", default="D07a,D01")
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--arms", default="weekly,daily", help=f"any of {','.join(ARMS)}")
    a = ap.parse_args(argv)
    sha = seeds.prereg_hash()
    res = {"label": "exploratory: not a registered run; replications 100,000 and above; never feeds a confirmation",
           "criteria": {"V2": "mean FDP <= 0.06 (upper end)", "V5": "<= 0.06 at 20, <= 0.015 at 100"}}
    for sid in a.scenarios.split(","):
        reps = []
        for r in range(a.reps):
            t0 = time.time()
            reps.append(replication(sid, FIRST_REP + r, sha, tuple(a.arms.split(","))))
            res[sid] = {"replications": len(reps), **summary(reps)}
            a.out.parent.mkdir(parents=True, exist_ok=True)
            a.out.write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
            print(sid, r, round(time.time() - t0, 1), {k: res[sid][k]["V2 FDP year 10"] for k in ARMS if k in res[sid]},
                  flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
