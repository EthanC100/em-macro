"""Worker chat 04's review of route A, part (c): route A's forward test (e-LOND with the equal γ split, enrolment
E-ALL) reproduced by an independent brute-force implementation on exploratory replications (rep numbers from
100,100; nothing is written to the records), and V2's M2 recomputed. Development scenarios only; outside the runner.

    python scripts/manhattan_dev/m04_route_a_repro.py [reps per scenario, default 20]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from manhattan.sim import pipeline, pipeline_v3, world          # noqa: E402
from manhattan.stats import elond                                # noqa: E402
from test_manhattan_route_a_review import _elond, _equal_split   # noqa: E402

FIRST = 100_100
RUNS = (("D13", "CAMP1"), ("D13null", "CAMP1"), ("D07a", "STD"), ("D01", "STD"))


def one(scenario: str, size: str, rep: int) -> dict:
    calls, real = [], elond.run

    def spy(wealth, guard, start, N_F, alpha=elond.ALPHA_F, gammas=None):
        out = real(wealth, guard, start, N_F, alpha, gammas)
        calls.append((wealth, guard, start, N_F, np.asarray(gammas), out["reject_at"]))
        return out

    fw_keep, real_fw = {}, pipeline_v3.forward_test

    def keep(evals, cand, N_F):
        out = real_fw(evals, cand, N_F)
        fw_keep[cand] = out
        return out

    elond.run, pipeline_v3.forward_test = spy, keep
    try:
        rec = pipeline_v3.run_replication(scenario, size, rep)
    finally:
        elond.run, pipeline_v3.forward_test = real, real_fw
    agree = all(np.array_equal(_elond(w, g_, s, gm), got) and np.allclose(gm, _equal_split(np.sort(s), n))
                for w, g_, s, n, gm, got in calls)
    fw = fw_keep[None]
    null = np.array([e.forward_null for e in fw["families"]])
    m2 = {}
    for y in pipeline.YEAR_CHECKPOINTS:
        hit = (fw["reject_day"] >= 0) & (fw["reject_day"] <= y * world.YEAR)
        m2[y] = float((hit & null).sum() / hit.sum()) if hit.sum() else 0.0
    return {"scenario": scenario, "rep": rep, "agree": bool(agree),
            "m2_matches": all(abs(m2[y] - rec[f"m2_all_y{y}"]) < 1e-12 for y in m2), "m2_y10": m2[10],
            "rejections_y10": int(((fw["reject_day"] >= 0) & (fw["reject_day"] <= 10 * world.YEAR)).sum()),
            "false_y10": int(((fw["reject_day"] >= 0) & null).sum()), "enrolled": len(fw["families"])}


if __name__ == "__main__":
    reps = int(sys.argv[1]) if len(sys.argv) > 1 else 20
    rows = [one(s, z, FIRST + r) for s, z in RUNS for r in range(reps)]
    out = ROOT / "results/manhattan_sim/v2/m04/route_a_repro.json"
    out.write_text(json.dumps(rows, indent=1) + "\n", encoding="utf-8")
    for s, z in RUNS:
        v = [r for r in rows if r["scenario"] == s]
        print(s, z, "reps", len(v), "independent e-LOND agrees", sum(r["agree"] for r in v), "M2 matches", sum(r["m2_matches"] for r in v),
              "mean FDP y10", round(float(np.mean([r["m2_y10"] for r in v])), 4), "rejections", sum(r["rejections_y10"] for r in v),
              "false", sum(r["false_y10"] for r in v), "enrolled/rep", v[0]["enrolled"])
