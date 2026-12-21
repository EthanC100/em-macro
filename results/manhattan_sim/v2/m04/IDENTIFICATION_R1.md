# The two-group model, revision 1: NO-GO

Written by `scripts/manhattan_dev/m04_identification.py report-r1` (worker chat 04, 2026-12-21), under decision 04-D1. **Synthetic data only. Development scenarios only (seed branch 0); held-out set 3 untouched.** Run-log note `note-chat04-m-revision1`. The revision (Δ ≥ 0.76, two reserve standard errors; the share on 15 cells finer near zero, uniform prior) and the unchanged criterion were committed before any fit ([docs/manhattan/drafts/M_TWO_GROUP_REVISION.md](../../../../docs/manhattan/drafts/M_TWO_GROUP_REVISION.md), commit `0b0a1e4`). The fits are step 3's: D08, D02, D10 at HB, replications 0 to 11, years 4 and 10, central model; inputs replayed through every quarterly review (one-group calibration counts equal the pilot of record's in every fit).

## 1. The criterion, cell by cell (first specification's figure in brackets)

| scenario, date | true share | posterior mean | (1) sd ≤ 0.144 | (2) abs. error ≤ 0.10 | (3) separation ≥ 0.25 (pools) | (4) grid gate | passes |
|---|---|---|---|---|---|---|---|
| D08, year 4 | 0.316 | 0.204 (0.254) | 0.087 (0.129): met | 0.112 (0.062): **not met** | 0.432 (379 / 821): met | met | **no** |
| D08, year 10 | 0.328 | 0.256 (0.265) | 0.051 (0.058): met | 0.072 (0.063): met | 0.559 (944 / 1936): met | met | yes |
| D02, year 4 | 0.015 | 0.016 (0.158) | 0.018 (0.241): met | 0.011 (0.143): met | 0.079 (18 / 1182): not evaluated | met | yes |
| D02, year 10 | 0.015 | 0.008 (0.097) | 0.007 (0.176): met | 0.009 (0.083): met | 0.046 (42 / 2838): **not met** | met | **no** |
| D10, year 4 | 0.090 | 0.045 (0.085) | 0.033 (0.086): met | 0.045 (0.032): met | 0.251 (108 / 1092): met | met | yes |
| D10, year 10 | 0.088 | 0.033 (0.057) | 0.020 (0.033): met | 0.055 (0.034): met | 0.224 (253 / 2627): **not met** | met | **no** |

**Verdict: NO-GO.**

## 2. Reported, not decisive

Expected calibration error of the central model (pooled over the 12 replications; bins of at least 200):

| scenario | year 4: 3.1 / first spec. / revision 1 | year 10: 3.1 / first spec. / revision 1 |
|---|---|---|
| D08 | 0.049 / 0.055 / 0.052 | 0.115 / 0.027 / 0.028 |
| D02 | 0.032 / 0.039 / 0.034 | 0.021 / 0.026 / 0.022 |
| D10 | 0.017 / 0.022 / 0.023 | 0.019 / 0.026 / 0.025 |

**The cost of the floor, measured** (M_TWO_GROUP_REVISION.md section 3(b)). "Inside": true apparent edge at least θ_min and below θ_min + 0.76. Mean stated Π against the share with a true forward edge ≥ θ_min (a calibration gap for that group), and mean (posterior mean − true forward edge), pooled over the 12 replications:

| scenario, date | group | families | mean Π, 3.1 / revision 1 | share with a forward edge | mean bias, 3.1 / revision 1 |
|---|---|---|---|---|---|
| D08, year 4 | edges inside 0.76 | 244 | 0.562 / 0.539 | 1.000 | -0.327 / -0.293 |
| D08, year 4 | every apparent edge | 379 | 0.648 / 0.644 | 1.000 | -0.405 / -0.360 |
| D08, year 10 | edges inside 0.76 | 593 | 0.739 / 0.629 | 1.000 | -0.186 / -0.148 |
| D08, year 10 | every apparent edge | 944 | 0.813 / 0.742 | 1.000 | -0.247 / -0.200 |
| D02, year 4 | edges inside 0.76 | 15 | 0.246 / 0.266 | 1.000 | -0.466 / -0.457 |
| D02, year 4 | every apparent edge | 18 | 0.297 / 0.316 | 1.000 | -0.478 / -0.470 |
| D02, year 10 | edges inside 0.76 | 36 | 0.320 / 0.327 | 1.000 | -0.353 / -0.351 |
| D02, year 10 | every apparent edge | 42 | 0.380 / 0.387 | 1.000 | -0.374 / -0.372 |
| D10, year 4 | edges inside 0.76 | 57 | 0.163 / 0.214 | 0.474 | -0.163 / -0.132 |
| D10, year 4 | every apparent edge | 108 | 0.383 / 0.438 | 0.509 | -0.188 / -0.158 |
| D10, year 10 | edges inside 0.76 | 143 | 0.234 / 0.278 | 0.462 | -0.115 / -0.089 |
| D10, year 10 | every apparent edge | 253 | 0.463 / 0.501 | 0.486 | -0.042 / -0.025 |

## 3. What this file does not show

1. Anything at a pre-registered count: 12 replications, central model only.
2. V6, V7, V8 or V12: not computed.
