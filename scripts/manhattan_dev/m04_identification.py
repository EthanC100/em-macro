"""Step 3 of worker chat 04's plan: is the edge share of the two-group model (``manhattan/stats/hier_twogroup.py``)
identified by the data an HB programme has? Development scenarios only; outside the runner; decides nothing of
record. The criterion is in ``docs/manhattan/drafts/M_TWO_GROUP_SPEC.md`` section 4, committed before this script
first ran:

    GO if in each of D08, D02 and D10, at year 4 AND at year 10, central model S0, replications 0-11:
      (1) mean posterior sd of the share <= 0.144;
      (2) mean absolute error of the share's posterior mean against the true share <= 0.10, the true share being
          the share of the fitted families whose true apparent edge (true reserve-window Sharpe ratio of the
          family portfolio) is at least theta_min = 0.25;
      (3) pooled over replications, mean posterior probability of the edge group among families with a true
          apparent edge minus among families without >= 0.25 (each pool >= 20 families, else not evaluated);
      (4) every fit passes the grid gate.
    Otherwise NO-GO.

    python scripts/manhattan_dev/m04_identification.py run D08 D02 D10 [--reps 12] [--workers 3]
    python scripts/manhattan_dev/m04_identification.py run D01                 # reported only
    python scripts/manhattan_dev/m04_identification.py verdict

The inputs are the HB pipeline's own (``hb_v2.build_data`` replayed through every quarterly review in order), and
the one-group fit's calibration counts are compared with the records of the pilot of record
(``results/manhattan_sim/v2/reps``) to show it.
"""
from __future__ import annotations

import argparse
import gzip
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
OUT = ROOT / "results/manhattan_sim/v2/m04"

from manhattan.sim import hb, hb_v2, pipeline, seeds, world      # noqa: E402
from manhattan.stats import hier_analytic as ha                  # noqa: E402
from manhattan.stats import hier_twogroup as tg                  # noqa: E402
from manhattan.stats import screening                            # noqa: E402

DECISIVE = ("D08", "D02", "D10")
YEARS = (4, 10)
SD_MAX, ERR_MAX, SEP_MIN, POOL_MIN = 0.144, 0.10, 0.25, 20
HELD_OUT_GUARD = set(world.HELD_OUT)


def calib(pi, edge):
    b = np.minimum((pi * hb.PI_BINS).astype(int), hb.PI_BINS - 1)
    return [np.bincount(b, minlength=hb.PI_BINS).tolist(), np.bincount(b, weights=edge, minlength=hb.PI_BINS).tolist(),
            np.bincount(b, weights=pi, minlength=hb.PI_BINS).tolist()]


def one(job) -> list[dict]:
    scenario, rep = job
    if scenario in HELD_OUT_GUARD or world.is_heldout(scenario):
        raise SystemExit("development scenarios only")
    scn, size = world.SCENARIOS[scenario], world.SIZES["HB"]
    streams = seeds.Streams(seeds.prereg_hash(), seeds.DEVELOPMENT, scenario, "HB", rep)
    mech_rng, est_rng = streams.rng(seeds.MODEL, 0), streams.rng(seeds.ESTIMATE)
    procs = {"i": screening.BatchBH(size.N), "ii": screening.EbhElond(size.N)}
    fams, se_H, hist = [], {}, {}
    for _, _, batch in world.batches(scn, size, streams):
        evs = [pipeline.evaluate_family(f, streams) for f in batch]
        pipeline.decide_batch(evs, procs)
        new = [hb_v2.Fam(f, e, int(mech_rng.integers(hb.N_MECH)), est_rng) for f, e in zip(batch, evs)]
        se = hb.sharpe_se(np.stack([f.P_f[world.EXPLORE : world.HISTORY] for f in new]), est_rng)
        for j, (f, raw) in enumerate(zip(new, batch)):
            se_H[f.idx] = float(se[j])
            hist[f.idx] = float(raw.theta.mean() * raw.mean_sigma / raw.noise_sd_f)     # true apparent edge
        fams.extend(new)
    out = []
    for t in hb_v2.review_days():                     # replay every review: the estimate stream is the pipeline's
        data, live, info = hb_v2.build_data(fams, t, se_H, est_rng)
        if t % world.YEAR or t // world.YEAR not in YEARS:
            continue
        year = t // world.YEAR
        true_f = np.array([f.true for f in live])
        true_h = np.array([hist[f.idx] for f in live])
        edge_f, edge_h = true_f >= world.THETA_MIN, true_h >= world.THETA_MIN
        t0 = time.time()
        two = tg.fit(data)
        t_two = time.time() - t0
        one_ = ha.fit(data)
        out.append({"scenario": scenario, "rep": rep, "year": year, "families": len(live),
                    "with_forward": int(data.has_forward.sum()), "r_F": info["r_F"],
                    "true_share_hist": float(edge_h.mean()), "true_share_fwd": float(edge_f.mean()),
                    "share_mean": two.share_mean, "share_sd": two.share_sd, "share_post": two.share_post.round(6).tolist(),
                    "eg_edge_sum": float(two.edge_group[edge_h].sum()), "eg_edge_n": int(edge_h.sum()),
                    "eg_null_sum": float(two.edge_group[~edge_h].sum()), "eg_null_n": int((~edge_h).sum()),
                    "ok_two": bool(two.ok), "edge_mass_two": two.edge_mass, "ok_one": bool(one_.ok),
                    "hyper_two": {k: round(v, 4) for k, v in two.hyper.items()},
                    "hyper_one": {k: round(v, 4) for k, v in one_.hyper.items()},
                    "grid_points_two": two.grid_points, "seconds_two": round(t_two, 1),
                    "cal_two": calib(two.pi, edge_f), "cal_one": calib(one_.pi, edge_f)})
    return out


def pilot_counts(scenario: str) -> dict:
    """The pilot of record's calibration counts, by (replication, year): the first record of each replication
    reviewed every 63 days (the file also holds records of version 1's four-date calendar, which are skipped)."""
    path = ROOT / f"results/manhattan_sim/v2/reps/{scenario}_HB_b0.jsonl.gz"
    got = {}
    if path.exists():
        with gzip.open(path, "rt", encoding="utf-8") as fh:
            for line in fh:
                r = json.loads(line)
                if r.get("review_step") != hb_v2.REVIEW_STEP:
                    continue
                for y in YEARS:
                    rv = r["reviews"].get(str(y))
                    if rv and (r["rep"], y) not in got:
                        got[(r["rep"], y)] = (rv["cal_n"], rv["cal_true"], rv["cal_p"])
    return got


def matches(row: dict, _cache: dict = {}) -> bool | None:
    """Whether the one-group fit's calibration counts equal the pilot of record's at that replication and date."""
    if row["scenario"] not in _cache:
        _cache[row["scenario"]] = pilot_counts(row["scenario"])
    ref = _cache[row["scenario"]].get((row["rep"], row["year"]))
    if ref is None:
        return None
    return bool(ref[0] == row["cal_one"][0] and ref[1] == row["cal_one"][1]
                and np.allclose(ref[2], row["cal_one"][2], atol=1e-8))


def run(scenarios, reps: int, workers: int) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    done = set()
    for s in scenarios:                               # resume: replications already on file are not run again
        path = OUT / f"identification_{s}.jsonl"
        if path.exists():
            rows = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()]
            done |= {(r["scenario"], r["rep"]) for r in rows if sum(1 for q in rows if q["rep"] == r["rep"]) == len(YEARS)}
    jobs = [(s, r) for s in scenarios for r in range(reps) if (s, r) not in done]
    with ProcessPoolExecutor(workers) as pool:
        for rows in pool.map(one, jobs):
            for row in rows:
                row["one_group_matches_pilot"] = matches(row)
                path = OUT / f"identification_{row['scenario']}.jsonl"
                with path.open("a", encoding="utf-8") as fh:
                    fh.write(json.dumps(row) + "\n")
                print(row["scenario"], row["rep"], row["year"], "true", round(row["true_share_hist"], 3),
                      "share", round(row["share_mean"], 3), "sd", round(row["share_sd"], 3),
                      "pilot match", row["one_group_matches_pilot"], f"{row['seconds_two']}s", flush=True)


def ece(triples) -> float:
    n, t, p = (np.sum([x[i] for x in triples], axis=0) for i in range(3))
    ok = n > 0
    return float(np.abs(t[ok] - p[ok]).sum() / n.sum())


def verdict(scenarios=DECISIVE) -> dict:
    res, go = {}, True
    for s in scenarios:
        path = OUT / f"identification_{s}.jsonl"
        rows = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []
        for y in YEARS:
            v = [r for r in rows if r["year"] == y]
            if not v:
                res[f"{s} y{y}"] = {"missing": True}
                go = False
                continue
            sd = float(np.mean([r["share_sd"] for r in v]))
            err = float(np.mean([abs(r["share_mean"] - r["true_share_hist"]) for r in v]))
            ne, nn = sum(r["eg_edge_n"] for r in v), sum(r["eg_null_n"] for r in v)
            sep = (sum(r["eg_edge_sum"] for r in v) / ne - sum(r["eg_null_sum"] for r in v) / nn) if ne and nn else None
            sep_eval = ne >= POOL_MIN and nn >= POOL_MIN
            c = {"1": sd <= SD_MAX, "2": err <= ERR_MAX, "3": (sep >= SEP_MIN) if sep_eval else None,
                 "4": all(r["ok_two"] for r in v)}
            passed = c["1"] and c["2"] and c["3"] is not False and c["4"] and len(v) == 12
            go &= bool(passed)
            res[f"{s} y{y}"] = {"reps": len(v), "true_share": float(np.mean([r["true_share_hist"] for r in v])),
                               "share_mean": float(np.mean([r["share_mean"] for r in v])), "share_sd": sd, "abs_err": err,
                               "separation": sep, "pools": [ne, nn], "criteria": c, "pass": bool(passed),
                               "ece_one": ece([r["cal_one"] for r in v]), "ece_two": ece([r["cal_two"] for r in v]),
                               "pilot_match": [matches(r) for r in v]}
    res["GO"] = bool(go)
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("run", "verdict"))
    ap.add_argument("scenarios", nargs="*", default=list(DECISIVE))
    ap.add_argument("--reps", type=int, default=12)
    ap.add_argument("--workers", type=int, default=3)
    a = ap.parse_args()
    if a.cmd == "run":
        run(a.scenarios, a.reps, a.workers)
    else:
        print(json.dumps(verdict(a.scenarios or DECISIVE), indent=1))
