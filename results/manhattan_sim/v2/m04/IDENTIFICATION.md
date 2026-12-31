# The two-group model in the apparent edge: the edge share is not identified in D02 (NO-GO)

Written by `scripts/manhattan_dev/m04_identification.py report` (worker chat 04, Scoring model M, 2026-12-21). **Synthetic data only. Development scenarios only (seed branch 0); no held-out world or set was run.** A development experiment outside the runner (run-log note `note-chat04-m-identification`): it decides nothing of record, and no pipeline uses the model.

## 1. What was tested, and when the test was fixed

The model and the criterion are in [docs/manhattan/drafts/M_TWO_GROUP_SPEC.md](../../../../docs/manhattan/drafts/M_TWO_GROUP_SPEC.md) (sections 1 and 4), committed before any fit was run (commit `c0c541a`). The new axes' grid was coarsened in step 2 for memory, before any development scenario was fitted (spec section 3, commit `e4ecfb8`); the criterion was not changed. The model is `manhattan/stats/hier_twogroup.py`: 3.1's hump plus an edge group `Normal(μ_A + Δ, τ_E²)` with share `π`, all learned; with `π = 0` it is 3.1's model number for number, and its closed form and grid sums match brute force (`tests/test_manhattan_hier_twogroup.py`).

> GO if, in each of D08, D02 and D10 at HB, replications 0 to 11, at year 4 and at year 10, central model: (1) mean posterior sd of the share ≤ 0.144; (2) mean absolute error of its posterior mean against the true share (families whose true apparent edge is at least θ_min) ≤ 0.1; (3) mean posterior probability of the edge group, families with a true apparent edge minus families without, ≥ 0.25 (each pool ≥ 20); (4) every fit passes the grid gate. Otherwise NO-GO: stop at step 3.

**The inputs are the pilot of record's.** The HB pipeline's own functions and random streams, replayed through every quarterly review; at all 72 fits the one-group model's calibration counts equal those of the pilot of record (`results/manhattan_sim/v2/reps`, records reviewed every 63 days, code `4252b971`) bin for bin.

## 2. Result

| scenario, date | true share (mean) | posterior mean of the share | (1) posterior sd ≤ 0.144 | (2) abs. error ≤ 0.10 | (3) separation ≥ 0.25 (pools: edge / none) | (4) grid gate | passes |
|---|---|---|---|---|---|---|---|
| D08, year 4 | 0.316 | 0.254 | 0.129: met | 0.062: met | 0.420 (379 / 821): met | met | yes |
| D08, year 10 | 0.328 | 0.265 | 0.058: met | 0.063: met | 0.555 (944 / 1936): met | met | yes |
| D02, year 4 | 0.015 | 0.158 | 0.241: **not met** | 0.143: **not met** | 0.120 (18 / 1182): not evaluated | met | **no** |
| D02, year 10 | 0.015 | 0.097 | 0.176: **not met** | 0.083: met | 0.097 (42 / 2838): **not met** | met | **no** |
| D10, year 4 | 0.090 | 0.085 | 0.086: met | 0.032: met | 0.267 (108 / 1092): met | met | yes |
| D10, year 10 | 0.088 | 0.057 | 0.033: met | 0.034: met | 0.258 (253 / 2627): met | met | yes |

**Verdict: NO-GO.** The share is identified in D08 and D10 but **not in D02**, where edges are rare: its posterior sd is above the bound at both dates, its error is above the bound at year 4, and at year 10 the groups do not separate the few families with an edge from the rest. Under the criterion fixed in advance the work stops here.

## 3. Why D02 fails

With almost no edges (true share 0 to 0.07), the edge group has nothing to describe. It then sits at the smallest distance its prior allows above the base group (posterior mean of `Δ` 0.40 to 0.67, against a floor of 0.24 and a grid's first node of 0.355) with a spread of 0.2 to 0.3, and the two groups make one hump. A hump can be split between them in any proportion, so the share keeps a long tail: the lowest node (0.05) holds most of the mass, and the rest spreads over 0.15 to 0.95. The grid's lowest node also sits above the truth (about 0.015), which alone costs about 0.035 of error.

| date | posterior mass on the lowest node, 0.05 (mean; range) | posterior mean of `Δ` (mean) | posterior mean of `τ_E` (mean) | families with a true edge per replication (mean) |
|---|---|---|---|---|
| year 4 | 0.73 (0.62 to 0.80) | 0.60 | 0.29 | 1.5 |
| year 10 | 0.88 (0.82 to 0.94) | 0.42 | 0.23 | 3.5 |

In D08 and D10 the edge group has members. D08's posterior mean is -0.062 and -0.063 from the truth at years 4 and 10 (families with an apparent edge just above `θ_min` are read as base); D10's -0.005 and -0.031.

## 4. Reported, not decisive

The central model's expected calibration error, by the pipeline's estimator (bins with at least 200 family observations, pooled over the 12 replications; V6's bound is 0.10 on the upper end of an interval, which 12 replications do not give):

| scenario | year 4: one group / two groups | year 10: one group / two groups |
|---|---|---|
| D08 | 0.049 / 0.055 | 0.115 / 0.027 |
| D02 | 0.032 / 0.039 | 0.021 / 0.026 |
| D10 | 0.017 / 0.022 | 0.019 / 0.026 |

D08 at year 10 is the V6 failure of the full run (0.114 at 400 replications; the one-group figure here, 0.115 on 12, reproduces it). With two groups it is 0.027 on the same 12 replications. That is the repair the model was built for, and it works where it was aimed. It cannot turn the verdict: the criterion was identification in all three scenarios, and the criterion is not moved after the result.

**Cost.** One central-model fit took 160 s (median; 70 to 526) on one core shared with another worker, against seconds for 3.1's model. A review needs six models at 40 quarterly dates: about 10 to 13 hours of one core per HB replication with this code, so step 4's pilots (60 replications) and the full run (2,000) would need a much faster implementation first. Exact speed-ups already made (matrix products for the retention prior, families with no forward record once per node) halve it; the rest is in the size of the grid (40,000 to 440,000 nodes of the apparent edge after pruning, times 140 retention and shock cells).

## 5. What was done with it

- **Stopped at step 3, as the criterion says.** The model is in no code list of the runner, no pipeline imports it, no other scenario was run with it (D01, D05: not run), and no protocol or pre-registration text was drafted.
- **Kept:** the model, its tests, this script and its rows (`identification_D08.jsonl`, `_D02`, `_D10`), so the check can be repeated or a revision retested.

## 6. What this file does not show

1. Anything at a pre-registered count: 12 replications per scenario, central model only.
2. That no two-group prior can be identified: only that this one, with its edge group allowed within 0.24 of the base group and its share's lowest node at 0.05, is not identified where edges are rare.
3. V6, V7, V8 or V12 for the model: none was computed (step 4 was not reached).
