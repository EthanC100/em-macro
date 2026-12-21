# Route B: Ethan's steps, in order

Route B repairs the SPA test under positive serial correlation (Protocol v4.0 draft C6: one-sided AR(1)
prewhitening), measures screening at the campaign's batch size (D12, with `N_S = 4`), and leads to confirmation run 2
on held-out set 2. That run decides candidate (i), the within-family test, and §7's choice of a screening candidate.
Written 2026-12-21 by worker chat 01, in the style of [ROUTE_A_OWNER_STEPS.md](ROUTE_A_OWNER_STEPS.md). **Every step
below is Ethan's**; no session takes any of them. The model (M) is chat 04's and is not part of route B.

What is ready on branch `claude/m01-sim-recovery` (PR #123):

- the prewhitened test, plain and hedge-aware (the filter comes before the hedge is re-estimated in each resample):
  `manhattan/stats/spa_prewhiten.py`;
- route B's development runs: `manhattan/sim/pipeline_v3.py` (`plan_b`, `run_replication_b`). They cover every
  version 1 STD and LONG scenario with the prewhitened test and both candidates, D11, the nine twins (SPA only) and
  D12, with an E-ALL comparison arm;
- the runner's and collector's `v3b` route, and the workflow's `prereg` choice `v3b`;
- route B's report: `python -m manhattan.sim.report_v3 --route-b`;
- tests: `tests/test_manhattan_spa_prewhiten.py`, `tests/test_manhattan_sim_v3.py`.

## Before you start

Route A's steps 1–4 are done: PR #123 merged, Protocol v4.0 and SIM_PREREG v3 adopted and protected. Route B's
runs refuse until then (`python -m manhattan.sim.pipeline_v3 verify`). Route B can run while route A's
confirmation is still under way: they share no held-out set.

## The steps

**1. Dispatch route B's development runs** (about 5 minutes of your time; about 1,700 core-hours, **about a day**
at 20 jobs at once):

1. GitHub → **Actions** → **manhattan-sim** → **Run workflow**.
2. **Use workflow from:** `main`.
3. **sizes:** `STD,LONG,CAMP`
4. **only:** leave empty.
5. **earlier_runs:** leave empty.
6. **prereg:** `v3b`
7. **Run workflow.**

Terminal: `gh workflow run manhattan-sim.yml --ref main -f prereg=v3b -f sizes=STD,LONG,CAMP`.

The plan prints about **169 pieces** (more than 256 would be split across runs; this fits in one). Pieces that run
out of time: **Re-run failed jobs**. If the plan reports pieces left for a later run, start the workflow again with
`earlier_runs` set to this run's id.

**2. A session brings the records home and writes the report** (`python -m manhattan.sim.collect merge … --prereg
v3b`, `python -m manhattan.sim.report_v3 --route-b`) in a pull request. You merge it. The gate is **V3 met** in
every V3 scenario (D01–D08, D11, the nine twins): at 0.20, 0.05 and the pooled 0.001 level, and Romano-Wolf.
**D12** must meet V1, V4 and V3. If anything fails, route B goes back to the research step and stops here.

**3. Adopt the repair** (about 20 minutes), only if step 2 passes. A session drafts Protocol **v4.1**: C6 names one-
sided prewhitening as the SPA test of record, citing step 2's report (§10.3 does not list the SPA method, so this is
a minor version). You commit it, add `docs/manhattan/PROTOCOL_v4.1.md` to the hash record and CODEOWNERS, and protect
`manhattan/stats/spa_prewhiten.py`, as in route A's steps 3–4:

```
/docs/manhattan/PROTOCOL_v4.1.md @EthanC100
/manhattan/stats/spa_prewhiten.py @EthanC100
/tests/test_manhattan_spa_prewhiten.py @EthanC100
```

**4. The set 2 runner: built** (no step of yours but merging PR #123, which carries it). The held-out runner has a
route B mode (`run.route(..., "v3b")` gives `heldout-b`: the one-sided prewhitened SPA of record, everything else
computed; in H12 the hedge-aware prewhitened test, with the 3.0 test on the true hedged returns beside it). The
workflow has a `confirm` input: with `confirm` = k every job checks out the tag `manhattan-sim-confirm-k`, and the
plan, the pieces and the collect work on the held-out runs of set k (seed branch k). The runner still refuses any
held-out run unless the checked-out commit carries the tag and the tree is clean, and before adoption it refuses
`v3b` altogether. The run is about 1,200 core-hours with the bootstrap (about 12 days on a 4-core iMac), so it
belongs on the runners. No session dispatches it.

**5. Tag** (about 5 minutes) once 2–4 are merged and route A's step 9 is settled: on that commit of main,

```bash
git fetch origin main && git checkout origin/main
python -m manhattan.sim.pipeline_v3 verify && python -m manhattan.prereg_v2 verify
git tag manhattan-sim-confirm-2 && git push origin manhattan-sim-confirm-2
```

**6. Run confirmation run 2** (about 5 minutes of your time; about a day on the runners). GitHub → **Actions** →
**manhattan-sim** → **Run workflow**:

1. **Use workflow from:** `main` (every job is guarded to main; the code itself comes from the tag).
2. **sizes:** `STD,LONG`
3. **only:** leave empty.
4. **earlier_runs:** leave empty (on a second run, the id of the first, as for route B's development runs).
5. **prereg:** `v3b`
6. **confirm:** `2`
7. **Run workflow.**

The summary says "Confirmation run 2 after this run" with what is still missing. If pieces ran out of time, use
**Re-run failed jobs**. Download the artifact **manhattan-sim-results**, put its `heldout-b/` folder and
`runs.jsonl` under `results/manhattan_sim/` on a branch and open a pull request. Then a session writes
`python -m manhattan.sim.report_heldout --set 2 --route-b` and the §7 selection report.

**7. Read the selection report.** §7 chooses between candidates (i) and (ii) once, here, on set 2. After that,
`config/manhattan.yaml` `screening_method` may be set, by you only.

## Time in all

About 1 hour of your time. The calendar is about **3–5 weeks** after route A's adoption, if step 2 passes first time:
a day of runs, a few days for each session step, the adoption, then a day of confirmation. A failed step 2 sends the
repair back to research.
