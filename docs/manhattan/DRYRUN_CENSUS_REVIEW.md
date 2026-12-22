# End-to-end dry run: chat 02's census through chat 01's million screen (synthetic)

Chat 04, 22 December 2026, at master's request. **Synthetic returns only:** the census gives the structure and nothing
else.
- The code is chat 01's `manhattan/sim/million_dryrun.py` with the production stages (a)-(c) of
  `manhattan/screen/stages.py`, both at claude/m01-sim-recovery @ 8f9c602e.
- The census is chat 02's at claude/m02-families @ 0f1dd49: batches 1-7, dense, `m02-bind/1`. It includes SR/1, B1-F25's
  U_GOLD1 retired, and B7-F270 kept in the census but outside the screen (02-D24).
- Driver: `scripts/manhattan_dev/m04_dryrun_census.py`.
- Outputs: `results/manhattan_sim/v2/m04/dryrun_census/structure.json` (structure and hashes only) and
  `dryrun.json` (10 replications on primary executables, plus 1 with every binding).
- Tests: `tests/test_manhattan_dryrun_census_review.py`, one test and one strict xfail.

## 1. Census ↔ screen input (W3)

| | families | hypotheses | variants (primaries) | executables |
|---|---|---|---|---|
| census (02 @ 0f1dd49) | 289 | 368 | 19,648 | **1,137,024** (unique; 0 identity duplicates) |
| not screened: B7-F270 (02-D24, long-history engine) | 1 | 3 | 144 | 6,912 |
| **screen input** | **288** | **365** | **19,504** | **1,130,112** |

- The run's robustness pass computed **exactly 1,130,112** executables, the screen input, in the full replication.
  Every replication screened the same set.
- So nothing is screened that is not counted. That is the dangerous direction of W3, and it holds.
- **D1 (low, bookkeeping).** The number master quoted, "about 1,137,024 with B7-F270 excluded", *includes* B7-F270.
  Excluding it gives 1,130,112.
  - Counting the 6,912 unscreened executables in N is conservative for multiplicity. But the census has no figure
    for the screened set.
  - The dry run's own `equals_census` compares the robustness count with the structure it was given, so it cannot
    see this gap. It is true by construction.
  - The exclusion is also only incidental in the converter (BATCH_07_REVIEW). B7-F270's three rows are unconverted
    because `seas` is not served, not because of 02-D24.

  **Fix:**
  - in the converter, an explicit exclusion keyed on 02-D24;
  - in the census, a `screened` total (the census minus the declared exclusions);
  - in the stage runner, a check of the batch's executable ids against it, by `executables_sha256`.

  Test: `test_d1_b7_f270_is_excluded_by_its_decision_not_by_accident` (strict xfail, runs on chat 02's branch).
  `test_d1_the_screen_input_is_the_census_minus_the_declared_exclusions` pins the recorded run.

**The HTE input is another object.** Chat 02's converter turns the census into HTE bundles with HTE's own bindings
(02-D2), on the data served today:

| | bundles | HTE candidates | families |
|---|---|---|---|
| today | 238 | 41,624 | 170 |
| after the re-export | 333 | 59,000 | 222 |

There, too, B7-F270 is absent and the SR/1 rows are present (4 today, 5 after the re-export). The million-screen
stages run on census executables; HTE evaluates its candidates. A W3 statement should name which of the two it means.

## 2. Stage counts and families (synthetic; median and range over 10 replications)

| | earlier run (259 families, 1,000,080; chat 01, 20 replications, rep 0 shown) | this run (288 families, 1,130,112) |
|---|---|---|
| stage (a) excluded | 1,695 | 1,896 (1,822–2,085) |
| (a) reasons | exact alias 1,316 · missing 196 · cost cap 118 · never holds 65 | exact alias 1,459 · missing 201 · never holds 101 · cost cap 69 (rep 0) |
| stage (b) excluded | 11,799 | 13,518 (13,233–13,818) |
| stage (c) excluded | 402 | 391 (290–503) |
| survivors (primary executables) | 3,309 | 3,661 (3,441–3,999) |
| families with a survivor = enrolled | 189 | 215.5 (208–228) |
| γ spent by the one enrolment (of the `N_F = 300` schedule) | 0.683 | 0.74 (0.72–0.76) |
| e-LOND bar per family | 5,537 | 5,831 |
| false forward rejections in 10 years | 0 | **0 in every replication** |
| planted families with family Sharpe ratio 2 rejected | 2 of 2 | 2 of 2 in 8 replications, 1 in one, 0 in one; 4.4–9.8 years (median about 6.8) |
| planted families with Sharpe ratio 1 or 0.5 | 0 | 0 |

The pass rates and the survivors per family scale with the census, as they should. The bar per family rises by
about 5%, because about 26 more families share the first enrolment's γ. That leaves about 26% of the forward γ for
everything enrolled later: batch 7b and any successor.

**Stage (d), as if the families were blind** (not run on the real catalogue: CONSISTENCY_AUDIT F8):
- candidate (i) rejected 0-2 per replication;
- candidate (ii) rejected 0-1;
- 2 false rejections in one replication, at α_S = 0.20.

## 3. Runtime and memory

- **This dry run** (one container core, x86):
  - 22.9 s per replication on primary executables (17.9–25.4 s): SPA 48 CPU-s, stages (a)-(c) 18, generation 16,
    e-process 4;
  - 36.5 s for the replication with every binding (robustness 46 CPU-s);
  - peak RSS 297 MB.
  - Against the 259-family run that is +30% time, with +13% executables and +16% hypotheses. Ten replications plus
    the full one took 262 s.
  - On the iMac's faster cores, expect about the same or less.
- **The real screen's compute is HTE, not this dry run.** Chat 03's benchmark (BENCHMARKS.md §5) measured one million
  synthetic candidates through the full funnel in **7.4 minutes** on 4 vCPUs, with about 1.8 GB parent RSS and about
  0.9 GB of files.
  - The converted input is far smaller: 41,624 candidates today and 59,000 after the re-export. By linear scaling
    that is **well under a minute** of funnel compute, and under 0.2 GB of files.
  - Even 1.13 million candidates would scale to about 8.5 minutes, 2.0 GB RSS and 1.1 GB on disk.
  - Building the real-data panel (captures, declared series) is not in the benchmark. It dominates on the iMac and
    should be timed in the engineering pilot (03-D7).

## 4. What could break at the new size: nothing broke

- **~SR1 ids.** The universes are named `U_DMXUS3~SR1[-JB]`, `U_INDCMD4~SR1[-ALI]` and so on (7 hypotheses). The
  dry run never reads universe ids. The census has 0 identity duplicates. W2's content naming (`[-JB]`) is in.
- **Batch 7's `parent:` families** are separate families everywhere:
  - in the census;
  - in the dry run's stage (d) batch loop (batch 7 is just the seventh batch);
  - in the forward enrolment (its own γ).

  As BATCH_07_REVIEW notes, that is right for validity.
- **Batches.** Stage (d) loops over batches 1-7, and `FIRST_FORWARD_BATCH`'s 15 keys all exist.
- **D2 (low, decision input).** The dry run's `N_S = 8` was fitted to 6 batches (C5: `⌈1.2 × planned batches⌉`).
  - With batches 1-7 and 7b, the planned count is 8, so `N_S = 10`.
  - With `N_S = 8`, a ninth batch would get γ 0.061 and a tenth 0.015, against 0.12-0.13 for the first ones.
  - `N_S` is set once, before the first screening batch. Fix the planned batch count, 7b included, before that.
    The dry run's default should follow the census's batch count.

## 5. Verdict

The census of 1,130,112 executables (288 families) runs end to end through the staged screen in this synthetic
dry run:
- the counts scale with the census;
- no false forward rejection in any of 10 replications;
- runtime and memory are trivial at this size.

D1 (state the screened set and the 02-D24 exclusion explicitly) and D2 (fix `N_S` from the final planned batch
count) are bookkeeping, before the first screening batch is frozen.
