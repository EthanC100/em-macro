# Route A: Ethan's steps, in order

Route A confirms the forward test (e-process and e-LOND), with every pre-screened family enrolled at freeze, on
held-out set 1 (Protocol v4.0 draft C2; SIM_PREREG v3 draft §3). Written 2026-12-21 by worker chat 01. **Every step
below is Ethan's**: adoption, protection, merges, dispatch and tags. No session takes any of them (CLAUDE.md hard
rules 1, 2 and 16). Times are Ethan's own time; machine time is listed separately.

What is ready on branch `claude/m01-sim-recovery` (PR #123):

- route A's development code: `manhattan/sim/pipeline_v3.py` (no SPA, equal γ split, D13, D12);
- the runner's and collector's version 3 route: `run.py`, `collect.py`;
- the workflow's `prereg` input (default `v2`; `v3` is refused until adoption);
- route A's reports: `manhattan/sim/report_v3.py` (development), `report_heldout.py --route-a` (set 1);
- the held-out runner's route A mode (no SPA computed on set 1);
- tests: `tests/test_manhattan_sim_v3.py`, `tests/test_manhattan_heldout_worlds.py`.

## The steps

**1. Read the three drafts** (about 1–2 hours): `docs/manhattan/drafts/PROTOCOL_v4.0_DRAFT.md`,
`SIM_PREREG_v3_DRAFT.md`, `MILLION_SCREEN_PREREG_DRAFT.md`. Comment on the PR. A session revises the drafts; you
never edit them by hand.

**2. Merge PR #125, then PR #123** (about 10 minutes), each once its `tests / pytest` check is green. #125 fixes
the one test error every session sees on main; #123 carries the code above.

**3. Adopt** (about 20 minutes). On a branch from main, commit the final texts and their hash record:

```bash
git switch -c adopt-v4
cp docs/manhattan/drafts/PROTOCOL_v4.0_DRAFT.md docs/manhattan/PROTOCOL_v4.0.md
cp docs/manhattan/drafts/SIM_PREREG_v3_DRAFT.md docs/manhattan/SIM_PREREG_v3.md
# edit only the two status paragraphs at the top: "an unprotected draft, not in force" -> "adopted on <date>"
sha256sum docs/manhattan/SIM_PREREG_v3.md docs/manhattan/PROTOCOL_v4.0.md > docs/manhattan/sim_prereg_v3.sha256
python -m manhattan.sim.pipeline_v3 verify      # must print: ... adopted, hashes verify
git add docs/manhattan/PROTOCOL_v4.0.md docs/manhattan/SIM_PREREG_v3.md docs/manhattan/sim_prereg_v3.sha256
git commit -m "Adopt Protocol v4.0 and simulation pre-registration v3"
```

**4. Protect them** (about 5 minutes). In the same branch, paste these lines into `.github/CODEOWNERS`
**inside** the protected block, just above `# protected:end`:

```
# Manhattan, Protocol v4.0 and version 3 of the simulation pre-registration: the frozen files, their hashes,
# and the code and test that check them and make route A's records
/docs/manhattan/PROTOCOL_v4.0.md @EthanC100
/docs/manhattan/SIM_PREREG_v3.md @EthanC100
/docs/manhattan/sim_prereg_v3.sha256 @EthanC100
/manhattan/sim/pipeline_v3.py @EthanC100
/tests/test_manhattan_sim_v3.py @EthanC100
```

Open the pull request, let `tests / pytest` go green, and merge it. (Protecting `pipeline_v3.py` means route B's later
change to D12 also needs your review. That is intended.)

**5. Dispatch route A's development runs** (about 5 minutes of your time; about 1 to 2 hours of machine time):

1. GitHub → the repository's **Actions** tab → **manhattan-sim** (left) → **Run workflow**.
2. **Use workflow from:** `main`.
3. **sizes:** `STD,LONG,CAMP1`
4. **only:** leave empty.
5. **earlier_runs:** leave empty.
6. **prereg:** `v3`
7. **Run workflow.**

From a terminal, the same thing: `gh workflow run manhattan-sim.yml --ref main -f prereg=v3 -f sizes=STD,LONG,CAMP1`.

The plan job prints about **20 pieces** (18 version 1 scenarios at STD and LONG, D13, D13null; 2,000 replications
each). It estimates about 56 core-hours; route A measures about 2 seconds a replication, so about 20 core-hours. The
collect job goes green when every run is at its count. If a piece fails: **Re-run failed jobs** on the run's page.

**6. A session brings the records home** (no step of yours but merging its pull request). It downloads the pieces,
merges them with `python -m manhattan.sim.collect merge ... --prereg v3`, writes
`python -m manhattan.sim.report_v3`, and opens a pull request with the records and the verdicts. **If any required
criterion fails, route A stops there** and the component is revised: no tag.

**7. Tag** (about 5 minutes), only if step 6 reports every route A criterion met. On the commit of main that holds
the merged step 6 records:

```bash
git fetch origin main && git checkout origin/main
python -m manhattan.sim.pipeline_v3 verify && python -m manhattan.prereg_v2 verify
git tag manhattan-sim-confirm-1 && git push origin manhattan-sim-confirm-1
```

Until this tag exists, the runner refuses every held-out scenario (`runlog.check_heldout`).

**8. Run confirmation run 1** (about 15 minutes of your time; about 5 to 6 hours on a 4-core machine). Either on the
runners: **Run workflow** from `main` with **sizes** `STD,LONG`, **prereg** `v3`, **confirm** `1` (every job then
checks out the tag; download **manhattan-sim-results** and commit its `heldout-a/` folder and `runs.jsonl`). Or on
the iMac or any machine, from a **clean** checkout of the tag:

```bash
git checkout manhattan-sim-confirm-1
for run in H01:STD H02a:STD H02b:STD H02c:STD H03:STD H04:STD H05:STD H06:STD H08m:STD H08x:STD H10:STD H11:STD H12:STD H11:LONG; do
  python -m manhattan.sim.run --prereg v3 --confirm 1 --scenario "${run%%:*}" --size "${run##*:}" --reps 2000 --workers 4 || break
done
python -m manhattan.sim.report_heldout --set 1 --route-a      # results/manhattan_sim/heldout/REPORT_set1_route_A.md
```

The 14 runs are route A's set 1 (SIM_PREREG v3 §3). No SPA is computed: route B later gets a clean set 2. If a run
stops, run the loop again: it continues where it stopped. Then commit `results/manhattan_sim/` on a branch and open a
pull request.

**9. Decision on the report** (a session evaluates it and you read it). If the component "forward test, E-ALL" has
no FAIL, the forward test is confirmed under Protocol v4.0. Otherwise set 1 is burned and the burn rules of
SIM_PREREG v3 §3 apply.

## Time in all

Your time is about 3 hours, spread over steps 1–9. The calendar is set by the waits between them: reviews, CI, the
machine time above (about 2 hours plus about 6 hours) and the session steps (about a day each for 6 and 9). **About
2 to 3 weeks** if each step follows within a few days of the previous one.
