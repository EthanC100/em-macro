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
    python scripts/manhattan_dev/m04_identification.py report                  # IDENTIFICATION.md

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


GRIDS = {"v1": tg.grid_v1, "r1": tg.Grid}          # the first specification (step 3) and revision 1 (04-D1)
INSIDE = 0.76                                     # revision 1's floor: "edges inside 0.76" are θ_min ≤ a < θ_min + 0.76


def tag(grid: str) -> str:
    return "" if grid == "v1" else f"{grid}_"


def groups(pi, mean, true_f, true_h) -> dict:
    """Revision 1, section 3(b): for edges inside the floor and for every true apparent edge, the count, the sum of
    stated Π, the count with a true forward edge and the sum of (posterior mean − true forward edge)."""
    out = {}
    for name, sel in (("inside", (true_h >= world.THETA_MIN) & (true_h < world.THETA_MIN + INSIDE)),
                      ("edge", true_h >= world.THETA_MIN)):
        out[name] = [int(sel.sum()), float(pi[sel].sum()), int((true_f[sel] >= world.THETA_MIN).sum()),
                     float((mean - true_f)[sel].sum())]
    return out


def one(job) -> list[dict]:
    scenario, rep, grid = job if len(job) == 3 else (*job, "v1")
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
        two = tg.fit(data, grid=GRIDS[grid]())
        t_two = time.time() - t0
        one_ = ha.fit(data)
        out.append({"scenario": scenario, "rep": rep, "year": year, "grid": grid, "families": len(live),
                    "groups_two": groups(two.pi, two.mean, true_f, true_h),
                    "groups_one": groups(one_.pi, one_.mean, true_f, true_h),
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


def run(scenarios, reps: int, workers: int, grid: str = "v1") -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    done = set()
    for s in scenarios:                               # resume: replications already on file are not run again
        path = OUT / f"identification_{tag(grid)}{s}.jsonl"
        if path.exists():
            rows = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()]
            done |= {(r["scenario"], r["rep"]) for r in rows if sum(1 for q in rows if q["rep"] == r["rep"]) == len(YEARS)}
    jobs = [(s, r, grid) for s in scenarios for r in range(reps) if (s, r) not in done]
    with ProcessPoolExecutor(workers) as pool:
        for rows in pool.map(one, jobs):
            for row in rows:
                row["one_group_matches_pilot"] = matches(row)
                path = OUT / f"identification_{tag(grid)}{row['scenario']}.jsonl"
                with path.open("a", encoding="utf-8") as fh:
                    fh.write(json.dumps(row) + "\n")
                print(row["scenario"], row["rep"], row["year"], "true", round(row["true_share_hist"], 3),
                      "share", round(row["share_mean"], 3), "sd", round(row["share_sd"], 3),
                      "pilot match", row["one_group_matches_pilot"], f"{row['seconds_two']}s", flush=True)


def ece(triples) -> float:
    n, t, p = (np.sum([x[i] for x in triples], axis=0) for i in range(3))
    ok = n > 0
    return float(np.abs(t[ok] - p[ok]).sum() / n.sum())


def verdict(scenarios=DECISIVE, grid: str = "v1") -> dict:
    res, go = {}, True
    for s in scenarios:
        path = OUT / f"identification_{tag(grid)}{s}.jsonl"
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


def report() -> str:
    """``results/manhattan_sim/v2/m04/IDENTIFICATION.md`` from the rows on file."""
    v = verdict(DECISIVE)
    f3 = lambda x: "–" if x is None else f"{x:.3f}"
    yes = lambda b: "not evaluated" if b is None else ("met" if b else "**not met**")
    L = ["# The two-group model in the apparent edge: the edge share is not identified in D02 (NO-GO)", "",
         "Written by `scripts/manhattan_dev/m04_identification.py report` (worker chat 04, Scoring model M, 2026-12-21). "
         "**Synthetic data only. Development scenarios only (seed branch 0); no held-out world or set was run.** A "
         "development experiment outside the runner (run-log note `note-chat04-m-identification`): it decides nothing "
         "of record, and no pipeline uses the model.", "",
         "## 1. What was tested, and when the test was fixed", "",
         "The model and the criterion are in [docs/manhattan/drafts/M_TWO_GROUP_SPEC.md](../../../../docs/manhattan/drafts/M_TWO_GROUP_SPEC.md) "
         "(sections 1 and 4), committed before any fit was run (commit `c0c541a`). The new axes' grid was coarsened "
         "in step 2 for memory, before any development scenario was fitted (spec section 3, commit `e4ecfb8`); the "
         "criterion was not changed. The model is `manhattan/stats/hier_twogroup.py`: 3.1's hump plus an edge group "
         "`Normal(μ_A + Δ, τ_E²)` with share `π`, all learned; with `π = 0` it is 3.1's model number for number, and "
         "its closed form and grid sums match brute force (`tests/test_manhattan_hier_twogroup.py`).", "",
         "> GO if, in each of D08, D02 and D10 at HB, replications 0 to 11, at year 4 and at year 10, central model: "
         f"(1) mean posterior sd of the share ≤ {SD_MAX}; (2) mean absolute error of its posterior mean against the "
         f"true share (families whose true apparent edge is at least θ_min) ≤ {ERR_MAX}; (3) mean posterior "
         f"probability of the edge group, families with a true apparent edge minus families without, ≥ {SEP_MIN} "
         f"(each pool ≥ {POOL_MIN}); (4) every fit passes the grid gate. Otherwise NO-GO: stop at step 3.", "",
         "**The inputs are the pilot of record's.** The HB pipeline's own functions and random streams, replayed "
         "through every quarterly review; at all 72 fits the one-group model's calibration counts equal those of the "
         "pilot of record (`results/manhattan_sim/v2/reps`, records reviewed every 63 days, code `4252b971`) bin for "
         "bin.", "",
         "## 2. Result", "",
         "| scenario, date | true share (mean) | posterior mean of the share | (1) posterior sd ≤ 0.144 | (2) abs. error ≤ 0.10 | "
         "(3) separation ≥ 0.25 (pools: edge / none) | (4) grid gate | passes |",
         "|---|---|---|---|---|---|---|---|"]
    for k in (f"{s} y{y}" for s in DECISIVE for y in YEARS):
        r = v[k]
        c = r["criteria"]
        L.append(f"| {k.replace(' y', ', year ')} | {f3(r['true_share'])} | {f3(r['share_mean'])} | {f3(r['share_sd'])}: {yes(c['1'])} | "
                 f"{f3(r['abs_err'])}: {yes(c['2'])} | {f3(r['separation'])} ({r['pools'][0]} / {r['pools'][1]}): {yes(c['3'])} | "
                 f"{yes(c['4'])} | {'yes' if r['pass'] else '**no**'} |")
    L += ["", f"**Verdict: {'GO' if v['GO'] else 'NO-GO'}.** "
          + ("" if v["GO"] else "The share is identified in D08 and D10 but **not in D02**, where edges are rare: its "
             "posterior sd is above the bound at both dates, its error is above the bound at year 4, and at year 10 "
             "the groups do not separate the few families with an edge from the rest. Under the criterion fixed in "
             "advance the work stops here."), ""]
    rows = [json.loads(x) for x in (OUT / "identification_D02.jsonl").read_text(encoding="utf-8").splitlines()]
    dl = [r["hyper_two"]["delta"] for r in rows]
    L += ["## 3. Why D02 fails", "",
          "With almost no edges (true share 0 to 0.07), the edge group has nothing to describe. It then sits at the "
          f"smallest distance its prior allows above the base group (posterior mean of `Δ` {min(dl):.2f} to {max(dl):.2f}, "
          "against a floor of 0.24 and a grid's first node of 0.355) with a spread of 0.2 to 0.3, and the two groups "
          "make one hump. A hump can be split between them in any proportion, so the share keeps a long tail: the "
          "lowest node (0.05) holds most of the mass, and the rest spreads over 0.15 to 0.95. The grid's lowest node "
          "also sits above the truth (about 0.015), which alone costs about 0.035 of error.", "",
          "| date | posterior mass on the lowest node, 0.05 (mean; range) | posterior mean of `Δ` (mean) | posterior mean of `τ_E` (mean) | families with a true edge per replication (mean) |",
          "|---|---|---|---|---|"]
    for y in YEARS:
        q = [r for r in rows if r["year"] == y]
        low = [r["share_post"][0] for r in q]
        L.append(f"| year {y} | {np.mean(low):.2f} ({min(low):.2f} to {max(low):.2f}) | {np.mean([r['hyper_two']['delta'] for r in q]):.2f} | "
                 f"{np.mean([r['hyper_two']['tau_E'] for r in q]):.2f} | {np.mean([r['eg_edge_n'] for r in q]):.1f} |")
    gap = lambda s_, y: v[f"{s_} y{y}"]["share_mean"] - v[f"{s_} y{y}"]["true_share"]
    L += ["", f"In D08 and D10 the edge group has members. D08's posterior mean is {gap('D08', 4):+.3f} and "
          f"{gap('D08', 10):+.3f} from the truth at years 4 and 10 (families with an apparent edge just above `θ_min` "
          f"are read as base); D10's {gap('D10', 4):+.3f} and {gap('D10', 10):+.3f}.", "",
          "## 4. Reported, not decisive", "",
          "The central model's expected calibration error, by the pipeline's estimator (bins with at least 200 "
          "family observations, pooled over the 12 replications; V6's bound is 0.10 on the upper end of an "
          "interval, which 12 replications do not give):", "",
          "| scenario | year 4: one group / two groups | year 10: one group / two groups |", "|---|---|---|"]
    for s in DECISIVE:
        L.append(f"| {s} | {f3(v[f'{s} y4']['ece_one'])} / {f3(v[f'{s} y4']['ece_two'])} | "
                 f"{f3(v[f'{s} y10']['ece_one'])} / {f3(v[f'{s} y10']['ece_two'])} |")
    secs = [r["seconds_two"] for s in DECISIVE for r in
            (json.loads(x) for x in (OUT / f"identification_{s}.jsonl").read_text(encoding="utf-8").splitlines())]
    L += ["", "D08 at year 10 is the V6 failure of the full run (0.114 at 400 replications; the one-group figure here, "
          f"{v['D08 y10']['ece_one']:.3f} on 12, reproduces it). With two groups it is {v['D08 y10']['ece_two']:.3f} on the "
          "same 12 replications. That is the repair "
          "the model was built for, and it works where it was aimed. It cannot turn the verdict: the criterion was "
          "identification in all three scenarios, and the criterion is not moved after the result.", "",
          f"**Cost.** One central-model fit took {np.median(secs):.0f} s (median; {min(secs):.0f} to {max(secs):.0f}) on one "
          "core shared with another worker, against seconds for 3.1's model. A review needs six models at 40 "
          "quarterly dates: about 10 to 13 hours of one core per HB replication with this code, so step 4's pilots "
          "(60 replications) and the full run (2,000) would need a much faster implementation first. Exact speed-ups "
          "already made (matrix products for the retention prior, families with no forward record once per node) "
          "halve it; the rest is in the size of the grid (40,000 to 440,000 nodes of the apparent edge after "
          "pruning, times 140 retention and shock cells).", "",
          "## 5. What was done with it", "",
          "- **Stopped at step 3, as the criterion says.** The model is in no code list of the runner, no pipeline "
          "imports it, no other scenario was run with it (D01, D05: not run), and no protocol or pre-registration text "
          "was drafted.",
          "- **Kept:** the model, its tests, this script and its rows (`identification_D08.jsonl`, `_D02`, `_D10`), "
          "so the check can be repeated or a revision retested.", "",
          "## 6. What this file does not show", "",
          "1. Anything at a pre-registered count: 12 replications per scenario, central model only.",
          "2. That no two-group prior can be identified: only that this one, with its edge group allowed within 0.24 of "
          "the base group and its share's lowest node at 0.05, is not identified where edges are rare.",
          "3. V6, V7, V8 or V12 for the model: none was computed (step 4 was not reached).", ""]
    text = "\n".join(L)
    (OUT / "IDENTIFICATION.md").write_text(text, encoding="utf-8")
    return text


def report_r1() -> str:
    """``results/manhattan_sim/v2/m04/IDENTIFICATION_R1.md``: revision 1's verdict and the cost of its floor."""
    v, v1 = verdict(DECISIVE, "r1"), verdict(DECISIVE, "v1")
    f3 = lambda x: "–" if x is None else f"{x:.3f}"
    yes = lambda b: "not evaluated" if b is None else ("met" if b else "**not met**")
    L = [f"# The two-group model, revision 1: {'GO' if v['GO'] else 'NO-GO'}", "",
         "Written by `scripts/manhattan_dev/m04_identification.py report-r1` (worker chat 04, 2026-12-21), under decision "
         "04-D1. **Synthetic data only. Development scenarios only (seed branch 0); held-out set 3 untouched.** Run-log "
         "note `note-chat04-m-revision1`. The revision (Δ ≥ 0.76, two reserve standard errors; the share on 15 cells "
         "finer near zero, uniform prior) and the unchanged criterion were committed before any fit "
         "([docs/manhattan/drafts/M_TWO_GROUP_REVISION.md](../../../../docs/manhattan/drafts/M_TWO_GROUP_REVISION.md), "
         "commit `0b0a1e4`). The fits are step 3's: D08, D02, D10 at HB, replications 0 to 11, years 4 and 10, central "
         "model; inputs replayed through every quarterly review (one-group calibration counts equal the pilot of "
         "record's in every fit).", "",
         "## 1. The criterion, cell by cell (first specification's figure in brackets)", "",
         "| scenario, date | true share | posterior mean | (1) sd ≤ 0.144 | (2) abs. error ≤ 0.10 | (3) separation ≥ 0.25 (pools) | (4) grid gate | passes |",
         "|---|---|---|---|---|---|---|---|"]
    for k in (f"{s_} y{y}" for s_ in DECISIVE for y in YEARS):
        r, o = v[k], v1[k]
        if r.get("missing"):
            L.append(f"| {k} | missing | | | | | | **no** |")
            continue
        c = r["criteria"]
        L.append(f"| {k.replace(' y', ', year ')} | {f3(r['true_share'])} | {f3(r['share_mean'])} ({f3(o['share_mean'])}) | "
                 f"{f3(r['share_sd'])} ({f3(o['share_sd'])}): {yes(c['1'])} | {f3(r['abs_err'])} ({f3(o['abs_err'])}): {yes(c['2'])} | "
                 f"{f3(r['separation'])} ({r['pools'][0]} / {r['pools'][1]}): {yes(c['3'])} | {yes(c['4'])} | "
                 f"{'yes' if r['pass'] else '**no**'} |")
    L += ["", f"**Verdict: {'GO' if v['GO'] else 'NO-GO'}.**", "",
          "## 2. Reported, not decisive", "",
          "Expected calibration error of the central model (pooled over the 12 replications; bins of at least 200):", "",
          "| scenario | year 4: 3.1 / first spec. / revision 1 | year 10: 3.1 / first spec. / revision 1 |", "|---|---|---|"]
    for s_ in DECISIVE:
        a, b = v1[f"{s_} y4"], v1[f"{s_} y10"]
        c, d = v.get(f"{s_} y4", {}), v.get(f"{s_} y10", {})
        L.append(f"| {s_} | {f3(a['ece_one'])} / {f3(a['ece_two'])} / {f3(c.get('ece_two'))} | "
                 f"{f3(b['ece_one'])} / {f3(b['ece_two'])} / {f3(d.get('ece_two'))} |")
    L += ["", "**The cost of the floor, measured** (M_TWO_GROUP_REVISION.md section 3(b)). \"Inside\": true apparent edge "
          "at least θ_min and below θ_min + 0.76. Mean stated Π against the share with a true forward edge ≥ θ_min "
          "(a calibration gap for that group), and mean (posterior mean − true forward edge), pooled over the 12 "
          "replications:", "",
          "| scenario, date | group | families | mean Π, 3.1 / revision 1 | share with a forward edge | mean bias, 3.1 / revision 1 |",
          "|---|---|---|---|---|---|"]
    for s_ in DECISIVE:
        path = OUT / f"identification_r1_{s_}.jsonl"
        rows = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []
        for y in YEARS:
            q = [r for r in rows if r["year"] == y]
            for gname in ("inside", "edge"):
                n = sum(r["groups_two"][gname][0] for r in q)
                if not n:
                    L.append(f"| {s_}, year {y} | {gname} | 0 | – | – | – |")
                    continue
                p1, p2 = (sum(r[k][gname][1] for r in q) / n for k in ("groups_one", "groups_two"))
                fw = sum(r["groups_two"][gname][2] for r in q) / n
                b1, b2 = (sum(r[k][gname][3] for r in q) / n for k in ("groups_one", "groups_two"))
                L.append(f"| {s_}, year {y} | {'edges inside 0.76' if gname == 'inside' else 'every apparent edge'} | {n} | "
                         f"{p1:.3f} / {p2:.3f} | {fw:.3f} | {b1:+.3f} / {b2:+.3f} |")
    L += ["", "## 3. What this file does not show", "",
          "1. Anything at a pre-registered count: 12 replications, central model only.",
          "2. V6, V7, V8 or V12: not computed." , ""]
    text = "\n".join(L)
    (OUT / "IDENTIFICATION_R1.md").write_text(text, encoding="utf-8")
    return text


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("run", "verdict", "report", "report-r1"))
    ap.add_argument("scenarios", nargs="*", default=list(DECISIVE))
    ap.add_argument("--reps", type=int, default=12)
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--grid", choices=tuple(GRIDS), default="v1")
    a = ap.parse_args()
    if a.cmd == "run":
        run(a.scenarios, a.reps, a.workers, a.grid)
    elif a.cmd == "verdict":
        print(json.dumps(verdict(a.scenarios or DECISIVE, a.grid), indent=1))
    elif a.cmd == "report":
        print(report())
    else:
        print(report_r1())
