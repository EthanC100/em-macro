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
| held-out parameter sets 1 to 3, H01 to H12 | `manhattan/sim/heldout_params.py` | done, tested on made-up hashes; its readings are decision 01-D5 |
| the fifteen held-out worlds, as `world.Family` objects the pipeline reads | `manhattan/sim/world_heldout.py` | done, tested on hand-made parameters (`tests/test_manhattan_heldout_worlds.py`); readings in its docstring, decision 01-D5 |
| the runner's refusal | `manhattan/sim/runlog.py` (tag guard), `run.py` ("not built yet") | unchanged: every held-out scenario is refused |

Both new files are outside every development code hash (`run.CODE_FILES*`; a test checks it), so the
development records keep their identity.

## 3. What remains before the runner may accept a held-out scenario

Each item is code for a later session of this lane, in new files, with tests. None of it changes a development
file.

1. **A held-out replication runner** (`pipeline_heldout.py`): `pipeline.run_replication`'s loop over
   `world_heldout.batches` for STD and LONG (`pipeline.evaluate_family` and `pipeline.summarise` are reused as
   they are); `hb_v2`'s loop for HB with three changes the held-out worlds need:
   - **H06:** the model receives the real mechanism classes (`extra["mech"]`), not random ones (SIM_PREREG_v2 §2(f)).
   - **H09:** not-cheap families (`extra["cheap"] = False`) are handled as Protocol §9.2 says, and M8 is also read
     for late-starting families (dormant when their edge began, `extra["edge_start"]`, and not reactivated by the
     second of the dates at years 2, 4, 7, 10 after it; bound 0.25, V7).
   - **H10 and H11:** the protocol's rules for a ledger with missing days at their due time, revisions after the
     7-day lag, and stopped executables, applied to `extra["missing"]`, `extra["revision"]` and `extra["stop_day"]`.
     Today `X` holds the final revised values and zeros after a stop. That is the data, not yet the protocol's
     reading of it. This item needs the protocol's text on missing data, and it is the largest of the three.
2. **Metrics and criteria for the held-out scenarios**: M10 in H08m and H08x; V2 for H08m on the practical truth;
   V1 and V4 not required in H05, H11, H08x; V3 in H01, H02a, H03, H04 and H12 (hedge-aware in H12); V5 in H01, H04;
   V6 to V8 and V12 at HB; V9. They are written in SIM_PREREG §5 and SIM_PREREG_v2 §5. The code has to list
   them.
3. **Routing in `run.py`**: a held-out code hash (`CODE_FILES_HELDOUT` = the development files of the route +
   `world_heldout.py`, `heldout_params.py`, `pipeline_heldout.py`); the set drawn by
   `heldout_params.heldout_set(k, seeds.prereg_hash(), prereg_v2.prereg_v2_hash())` at the start of every call and
   written into the run log; seeds on branch `k` (`seeds.confirmation_branch`). The "not built yet" refusal is
   removed only then. The tag guard of `runlog.py` stays.
4. **Where it runs.** `manhattan-sim.yml` plans development runs only. A confirmation run is started by Ethan, from
   the tagged commit, on the iMac or by a workflow input that a reviewed pull request adds. No session dispatches it.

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
