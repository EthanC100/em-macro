# Confirmation run 1: preparation (not started, not to be started yet)

Written 2026-12-21 by worker chat 01 (Sim recovery). It prepares the held-out confirmation run of
[SIM_PREREG.md](SIM_PREREG.md) §8 and [SIM_PREREG_v2.md](SIM_PREREG_v2.md) §8. **Nothing here has been run on a
held-out set, and nothing may be until the conditions below hold.**

## 1. Status: blocked

SIM_PREREG §8.1(4): held-out scenarios run only from a tagged commit, **after all required criteria are met on the
development scenarios**. They are not: [SIM_DEV_EVALUATION.md](SIM_DEV_EVALUATION.md) records 7 failures (V3 in D07a;
V6 in D08; V8 in D05, D08, D10). The method must first be revised (a new protocol version, owner decision 01-D3)
and pass every development criterion. **Do not create the tag `manhattan-sim-confirm-1` before then.** No held-out
set has been burned.

## 2. What is built

| part | file | state |
|---|---|---|
| held-out parameter sets 1 to 3, H01 to H12 | `manhattan/sim/heldout_params.py` | done, tested on made-up hashes; readings: decision 01-D5 |
| the fifteen held-out worlds, as `world.Family` objects the pipeline reads | `manhattan/sim/world_heldout.py` | done, tested on hand-made parameters; readings in its docstring, decision 01-D5 |
| the held-out replication runner at **STD and LONG** (14 of the 21 runs: 13 at STD and H11 at LONG) | `manhattan/sim/pipeline_heldout.py` | done. The development pipeline unchanged; H12 with the hedge-aware test on `K` factors; M10 for H08m and H08x; the ledger view of H10 and H11 (values at the 7-day lag, gaps). The gap rule is a reading: decision 01-D8 |
| which criteria each held-out run decides | `pipeline_heldout.required_criteria`, from `criteria.required` and `criteria_v2` | done, tested against the pre-registrations' tables |
| routing | `run.py` | done: a held-out run has its own code identity (`CODE_FILES_HELDOUT`), its records go to `results/manhattan_sim/heldout/`, the set is drawn at the start of every call and written into the run log, seeds are on branch `k` |
| the held-out report | `manhattan/sim/report_heldout.py` | done (section 3, item 2) |
| the refusals | `runlog.check_heldout` (tag guard), `run.py` | unchanged: no held-out run starts without `--confirm k` on a clean commit tagged `manhattan-sim-confirm-k`. HB held-out runs are refused as not built |

The new files are outside every development code hash (a test checks it), so the development records keep their
identity. No method has been run on any held-out set. The runner tests use hand-made parameters, a made-up hash
and a programme of eight families.

## 3. What remains before the whole confirmation run can start

1. **The held-out runner at HB** (H03, H05, H06, H07, H09, H10, H11: seven runs). It is `hb_v2.run_replication`'s
   loop over `world_heldout.batches`, with three changes. That loop is version 2 code, so the held-out version is
   a copy in a new file, with a test that it equals `hb_v2` on a development world:
   - **H06:** the model receives the real mechanism classes (`extra["mech"]`), not random ones (SIM_PREREG_v2 §2(f)).
   - **H09:** not-cheap families (`extra["cheap"] = False`) are handled as Protocol §9.2 says, and M8 is also read
     for late-starting families (dormant when their edge began, `extra["edge_start"]`, and not reactivated by the
     second of the dates at years 2, 4, 7, 10 after it; bound 0.25, V7).
   - **H10, H11:** the reserve and forward estimates read through `pipeline_heldout.as_seen`.
   Only the unsplit route needs it before confirmation. Under a split gate (decision 01-D6) the HB runs wait for
   the model's repair.
2. ~~A held-out report~~ **done**: `python -m manhattan.sim.report_heldout --set k` writes
   `results/manhattan_sim/heldout/REPORT_set<k>.md` and its summary. It contains every run's metrics with
   intervals and verdicts (the development metrics, called, not copied), M10 for V9, a verdict table by component
   (it serves a single gate and a split gate alike, decision 01-D6) and §7's eligibility on the held-out half.
3. **Decision 01-D8** on the gap rule: accept the reading above, or have the faithful §6.6 rule built (a gap
   across a week's end as one period covering `k` weeks at scale `s √k`). The faithful rule can be a new file
   that only gapped records use, because no development world has gaps: no development record would change.
   It is code that no development scenario exercises, which is true of the gap rule either way. It also needs a
   reading §6.6 does not give: the test runs on portfolios of executables, and a gap in some of them is not a gap
   in the portfolio's price. Recommended: accept the reading for run 1 and record it as a limitation.
4. **Where it runs.** `manhattan-sim.yml` plans development runs only. Ethan starts a confirmation run from the
   tagged commit, on the iMac or through a workflow input that a reviewed pull request adds. No session
   dispatches it.

## 4. The run, once section 1 and section 3 hold

From a clean checkout of the commit Ethan tags `manhattan-sim-confirm-1`, with `python -m manhattan.prereg_v2
verify` passing:

| scenario | sizes (replications) | also |
|---|---|---|
| H01 | STD (2,000) | E-ALL |
| H02a | STD (2,000) | |
| H02b, H02c | STD (2,000) | E-ALL |
| H03 | STD (2,000), HB (400) | |
| H04 | STD (2,000) | E-ALL |
| H05 | STD (2,000), HB (400) | |
| H06 | STD (2,000), HB (400) | |
| H07 | HB (400) | |
| H08m, H08x | STD (2,000) | E-ALL |
| H09 | HB (400) | |
| H10 | STD (2,000), HB (400) | E-ALL at STD |
| H11 | STD (2,000), LONG (2,000), HB (400) | |
| H12 | STD (2,000) | under SIM_PREREG_v2 |

The command for each piece is the development one with the held-out set:
`python -m manhattan.sim.run --prereg v2 --scenario <id> --size <size> --reps <count> --confirm 1`. It can also be
made in pieces (`--first`, `--label part`). **Cost**, from the development timings (an estimate, since the worlds
differ): 13 STD runs, 1 LONG run and 7 HB runs. About 950 CPU-hours at STD and LONG (H12 at D11's 380 s a
replication, H05 more for its `K` up to 100) and about 1,170 at HB. **About 2,100 CPU-hours** in all, as large as the
development programme.

## 5. After it

SIM_PREREG §7 selects the screening candidate from this run's evidence. §8.2 decides what a failure burns: set 1
becomes development material, the method is revised, the development scenarios are run again, and confirmation
run 2 uses set 2. §8.3 allows one pooled re-run, at three times the count, of a rate criterion whose estimate
lies between the nominal level and the threshold.
