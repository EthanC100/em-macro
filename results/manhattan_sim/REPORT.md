# Manhattan simulation: development report

Written 2026-12-21 10:02 UTC by `python -m manhattan.sim.report`. **Synthetic data only: nothing in this file is market evidence.**

- Pre-registration: `docs/manhattan/SIM_PREREG.md`, SHA-256 `e4bbcc44bebbc601b8bccc0e609131ad5185982f3047108dfaaf2fe2908c21e6` (never edited).
- Method under test: `docs/manhattan/PROTOCOL_v3.md` 3.0.0, SHA-256 `4fbb5c72ad7214710aea7417fbf2fe131edb56f4eb83bffccac97478472f3a9f` (the pre-rename hash named in SIM_PREREG.md is the same text before the project was renamed).
- Development scenarios only (seed branch 0). Held-out scenarios run: **none**.
- **D11 and every HB scenario are not in this report.** Under `docs/manhattan/SIM_PREREG_v2.md` they are run with Protocol v3.1's methods and reported, with the hedged twins, in `results/manhattan_sim/v2/REPORT.md`. Version 1's pilot of D11 stays on file.

## Runs and shortfall

| scenario | size | replications run | pre-registered | shortfall | code | seconds per replication |
|---|---|---|---|---|---|---|
| D01 | STD | 2000 | 2000 | 0 | `da641c096d17bbf4` | 48 |
| D02 | STD | 2000 | 2000 | 0 | `da641c096d17bbf4` | 49 |
| D03 | STD | 2000 | 2000 | 0 | `da641c096d17bbf4` | 58 |
| D04 | STD | 2000 | 2000 | 0 | `da641c096d17bbf4` | 56 |
| D05 | STD | 2000 | 2000 | 0 | `da641c096d17bbf4` | 51 |
| D06 | STD | 2000 | 2000 | 0 | `da641c096d17bbf4` | 50 |
| D07a | STD | 2000 | 2000 | 0 | `da641c096d17bbf4` | 52 |
| D07b | STD | 2000 | 2000 | 0 | `da641c096d17bbf4` | 53 |
| D08 | STD | 2000 | 2000 | 0 | `da641c096d17bbf4` | 118 |
| D09a | STD | 2000 | 2000 | 0 | `da641c096d17bbf4` | 61 |
| D09b | STD | 2000 | 2000 | 0 | `da641c096d17bbf4` | 198 |
| P1 | STD | 2000 | 2000 | 0 | `da641c096d17bbf4` | 51 |
| P2 | STD | 2000 | 2000 | 0 | `da641c096d17bbf4` | 48 |
| P3 | STD | 2000 | 2000 | 0 | `da641c096d17bbf4` | 56 |
| P4 | STD | 2000 | 2000 | 0 | `da641c096d17bbf4` | 55 |
| D01 | LONG | 2000 | 2000 | 0 | `da641c096d17bbf4` | 51 |
| D02 | LONG | 2000 | 2000 | 0 | `da641c096d17bbf4` | 57 |

Remaining cost of the development runs that have a timing above: about **0 CPU-hours** (one core; divide by the number of cores). Held-out scenarios are extra. Seconds are wall-clock per replication inside a worker and are inflated whenever more jobs than cores run at once; on an idle core a STD replication of a default scenario took about 60 seconds.

## Results by scenario

### D01 at STD: no edges (2000 of 2000 replications)

| metric | what | estimate | 95% interval | n | threshold | required here | verdict |
|---|---|---|---|---|---|---|---|
| M1 | screening FDR, candidate (i), batch 10 | 0.0535 | 0.0436 to 0.0634 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (i), batch 20 | 0.0875 | 0.0751 to 0.0999 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (i), batch 40 | 0.1500 | 0.1343 to 0.1657 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (ii), batch 10 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (ii), batch 20 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (ii), batch 40 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M2 | forward FDR, enrolment by candidate (i), year 3 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (i), year 5 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (i), year 10 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (ii), year 3 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (ii), year 5 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (ii), year 10 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by E-ALL, year 3 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by E-ALL, year 5 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by E-ALL, year 10 | 0.0005 | -0.0005 to 0.0015 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M3 | SPA size at 0.2 | 0.2040 | 0.2013 to 0.2066 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M3 | SPA size at 0.05 | 0.0524 | 0.0513 to 0.0534 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M3 | SPA size at 0.001 (pooled) | 0.0012 | 0.0011 to 0.0013 | 958998 | upper bound ≤ 0.0015 | yes | pass |
| M3 | Romano-Wolf FWER at 0.05 | 0.0523 | 0.0513 to 0.0534 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M3 | SPA size at 0.05, lower p-value (reported) | 0.0584 | 0.0573 to 0.0595 | 2000 | - | no | reported |
| M3 | SPA size at 0.05, upper p-value (reported) | 0.0523 | 0.0513 to 0.0534 | 2000 | - | no | reported |
| M4 | linked average error, candidate (i) (348 families passed) | 0.1500 | 0.1343 to 0.1657 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M4 | linked average error, candidate (ii) (0 families passed) | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.22 | yes | not evaluated: fewer than 200 observations |
| M5 | null component wealth ever reaches 20 | 0.0035 | 0.0033 to 0.0037 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M5 | null component wealth ever reaches 100 | 0.0003 | 0.0003 to 0.0003 | 2000 | upper bound ≤ 0.015 | yes | pass |
| M6 | screening power, candidate (i) | - | - | 0 | lower bound ≥ 0.5 | no | no data |
| M6 | screening power, candidate (ii) | - | - | 0 | lower bound ≥ 0.5 | no | no data |
| M6 | forward power by the end (first-quarter families), enrolment by candidate (i) | - | - | 0 | lower bound ≥ 0.5 | no | no data |
| M6 | median years from freeze to formal support, enrolment by candidate (i) | - | - | 0 | - | no | reported |
| M6 | forward power by the end (first-quarter families), enrolment by candidate (ii) | - | - | 0 | lower bound ≥ 0.5 | no | no data |
| M6 | median years from freeze to formal support, enrolment by candidate (ii) | - | - | 0 | - | no | reported |
| M6 | forward power by the end (first-quarter families), enrolment by E-ALL | - | - | 0 | lower bound ≥ 0.5 | no | no data |
| M6 | median years from freeze to formal support, enrolment by E-ALL | - | - | 0 | - | no | reported |
| cost | seconds per replication | 48.2710 | - | 2000 | - | no | reported |
| cost | mean bootstrap resamples per family | 1928.4910 | - | 2000 | - | no | reported |
| info | share of weeks with a bet (variance-ratio rule) | 0.9682 | - | 2000 | - | no | reported |
| info | families per replication | 479.4990 | - | 2000 | - | no | reported |
| info | families enrolled, E-ALL / (i) / (ii) | - | - | 2000 | - | no | 479.5 / 0.2 / 0.0 |

### D02 at STD: rare edges (2000 of 2000 replications)

| metric | what | estimate | 95% interval | n | threshold | required here | verdict |
|---|---|---|---|---|---|---|---|
| M1 | screening FDR, candidate (i), batch 10 | 0.0426 | 0.0345 to 0.0507 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (i), batch 20 | 0.0602 | 0.0513 to 0.0691 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (i), batch 40 | 0.0747 | 0.0662 to 0.0832 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (ii), batch 10 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (ii), batch 20 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (ii), batch 40 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M2 | forward FDR, enrolment by candidate (i), year 3 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (i), year 5 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (i), year 10 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (ii), year 3 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (ii), year 5 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (ii), year 10 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M3 | SPA size at 0.2 | 0.2042 | 0.2016 to 0.2069 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M3 | SPA size at 0.05 | 0.0522 | 0.0512 to 0.0533 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M3 | SPA size at 0.001 (pooled) | 0.0012 | 0.0011 to 0.0013 | 940704 | upper bound ≤ 0.0015 | yes | pass |
| M3 | Romano-Wolf FWER at 0.05 | 0.0520 | 0.0509 to 0.0530 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M3 | SPA size at 0.05, lower p-value (reported) | 0.0581 | 0.0570 to 0.0592 | 2000 | - | no | reported |
| M3 | SPA size at 0.05, upper p-value (reported) | 0.0522 | 0.0511 to 0.0532 | 2000 | - | no | reported |
| M4 | linked average error, candidate (i) (3909 families passed) | 0.0747 | 0.0662 to 0.0832 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M4 | linked average error, candidate (ii) (360 families passed) | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M5 | null component wealth ever reaches 20 | 0.0035 | 0.0033 to 0.0036 | 2000 | upper bound ≤ 0.06 | no | reported (within) |
| M5 | null component wealth ever reaches 100 | 0.0003 | 0.0003 to 0.0003 | 2000 | upper bound ≤ 0.015 | no | reported (within) |
| M6 | screening power, candidate (i) | 0.1828 | 0.1769 to 0.1884 | 19173 | lower bound ≥ 0.5 | no | reported (outside) |
| M6 | screening power, candidate (ii) | 0.0188 | 0.0168 to 0.0208 | 19173 | lower bound ≥ 0.5 | no | reported (outside) |
| M6 | forward power by the end (first-quarter families), enrolment by candidate (i) | 0.0570 | 0.0503 to 0.0637 | 4757 | lower bound ≥ 0.5 | no | reported (outside) |
| M6 | median years from freeze to formal support, enrolment by candidate (i) | 7.1230 | - | 271 | - | no | reported |
| M6 | forward power by the end (first-quarter families), enrolment by candidate (ii) | 0.0088 | 0.0061 to 0.0116 | 4757 | lower bound ≥ 0.5 | no | reported (outside) |
| M6 | median years from freeze to formal support, enrolment by candidate (ii) | 6.8450 | - | 42 | - | no | reported |
| cost | seconds per replication | 48.7683 | - | 2000 | - | no | reported |
| cost | mean bootstrap resamples per family | 2036.8100 | - | 2000 | - | no | reported |
| info | share of weeks with a bet (variance-ratio rule) | 0.9682 | - | 2000 | - | no | reported |
| info | families per replication | 479.9385 | - | 2000 | - | no | reported |
| info | families enrolled, E-ALL / (i) / (ii) | - | - | 2000 | - | no | - / 2.0 / 0.2 |

### D03 at STD: correlated variants (2000 of 2000 replications)

| metric | what | estimate | 95% interval | n | threshold | required here | verdict |
|---|---|---|---|---|---|---|---|
| M1 | screening FDR, candidate (i), batch 10 | 0.0353 | 0.0289 to 0.0416 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (i), batch 20 | 0.0376 | 0.0322 to 0.0430 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (i), batch 40 | 0.0399 | 0.0358 to 0.0440 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (ii), batch 10 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (ii), batch 20 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (ii), batch 40 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M2 | forward FDR, enrolment by candidate (i), year 3 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (i), year 5 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (i), year 10 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (ii), year 3 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (ii), year 5 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (ii), year 10 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M3 | SPA size at 0.2 | 0.2044 | 0.2026 to 0.2061 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M3 | SPA size at 0.05 | 0.0523 | 0.0516 to 0.0531 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M3 | SPA size at 0.001 (pooled) | 0.0012 | 0.0011 to 0.0012 | 912790 | upper bound ≤ 0.0015 | yes | pass |
| M3 | Romano-Wolf FWER at 0.05 | 0.0515 | 0.0508 to 0.0522 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M3 | SPA size at 0.05, lower p-value (reported) | 0.0625 | 0.0618 to 0.0633 | 2000 | - | no | reported |
| M3 | SPA size at 0.05, upper p-value (reported) | 0.0520 | 0.0513 to 0.0528 | 2000 | - | no | reported |
| M4 | linked average error, candidate (i) (10479 families passed) | 0.0399 | 0.0359 to 0.0440 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M4 | linked average error, candidate (ii) (362 families passed) | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M5 | null component wealth ever reaches 20 | 0.0034 | 0.0033 to 0.0035 | 2000 | upper bound ≤ 0.06 | no | reported (within) |
| M5 | null component wealth ever reaches 100 | 0.0003 | 0.0003 to 0.0003 | 2000 | upper bound ≤ 0.015 | no | reported (within) |
| M6 | screening power, candidate (i) | 0.2089 | 0.2047 to 0.2128 | 47923 | lower bound ≥ 0.5 | no | reported (outside) |
| M6 | screening power, candidate (ii) | 0.0076 | 0.0067 to 0.0085 | 47923 | lower bound ≥ 0.5 | no | reported (outside) |
| M6 | forward power by the end (first-quarter families), enrolment by candidate (i) | 0.0387 | 0.0351 to 0.0425 | 11828 | lower bound ≥ 0.5 | no | reported (outside) |
| M6 | median years from freeze to formal support, enrolment by candidate (i) | 7.4700 | - | 458 | - | no | reported |
| M6 | forward power by the end (first-quarter families), enrolment by candidate (ii) | 0.0025 | 0.0016 to 0.0036 | 11828 | lower bound ≥ 0.5 | no | reported (outside) |
| M6 | median years from freeze to formal support, enrolment by candidate (ii) | 7.1035 | - | 30 | - | no | reported |
| cost | seconds per replication | 57.6931 | - | 2000 | - | no | reported |
| cost | mean bootstrap resamples per family | 2201.0972 | - | 2000 | - | no | reported |
| info | share of weeks with a bet (variance-ratio rule) | 0.9682 | - | 2000 | - | no | reported |
| info | families per replication | 480.3565 | - | 2000 | - | no | reported |
| info | families enrolled, E-ALL / (i) / (ii) | - | - | 2000 | - | no | - / 5.2 / 0.2 |

### D04 at STD: correlated families (2000 of 2000 replications)

| metric | what | estimate | 95% interval | n | threshold | required here | verdict |
|---|---|---|---|---|---|---|---|
| M1 | screening FDR, candidate (i), batch 10 | 0.0220 | 0.0172 to 0.0269 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (i), batch 20 | 0.0257 | 0.0212 to 0.0301 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (i), batch 40 | 0.0295 | 0.0250 to 0.0339 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (ii), batch 10 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (ii), batch 20 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (ii), batch 40 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M2 | forward FDR, enrolment by candidate (i), year 3 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (i), year 5 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (i), year 10 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (ii), year 3 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (ii), year 5 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (ii), year 10 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by E-ALL, year 3 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by E-ALL, year 5 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by E-ALL, year 10 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M3 | SPA size at 0.2 | 0.2035 | 0.1966 to 0.2104 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M3 | SPA size at 0.05 | 0.0528 | 0.0498 to 0.0558 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M3 | SPA size at 0.001 (pooled) | 0.0011 | 0.0010 to 0.0013 | 911986 | upper bound ≤ 0.0015 | yes | pass |
| M3 | Romano-Wolf FWER at 0.05 | 0.0526 | 0.0496 to 0.0556 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M3 | SPA size at 0.05, lower p-value (reported) | 0.0537 | 0.0507 to 0.0567 | 2000 | - | no | reported |
| M3 | SPA size at 0.05, upper p-value (reported) | 0.0528 | 0.0498 to 0.0558 | 2000 | - | no | reported |
| M4 | linked average error, candidate (i) (9777 families passed) | 0.0300 | 0.0255 to 0.0345 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M4 | linked average error, candidate (ii) (415 families passed) | 0.0003 | -0.0001 to 0.0007 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M5 | null component wealth ever reaches 20 | 0.0031 | 0.0027 to 0.0035 | 2000 | upper bound ≤ 0.06 | no | reported (within) |
| M5 | null component wealth ever reaches 100 | 0.0002 | 0.0002 to 0.0003 | 2000 | upper bound ≤ 0.015 | no | reported (within) |
| M6 | screening power, candidate (i) | 0.1834 | 0.1778 to 0.1890 | 48062 | lower bound ≥ 0.5 | no | reported (outside) |
| M6 | screening power, candidate (ii) | 0.0086 | 0.0075 to 0.0098 | 48062 | lower bound ≥ 0.5 | no | reported (outside) |
| M6 | forward power by the end (first-quarter families), enrolment by candidate (i) | 0.0357 | 0.0315 to 0.0396 | 12001 | lower bound ≥ 0.5 | no | reported (outside) |
| M6 | median years from freeze to formal support, enrolment by candidate (i) | 7.7180 | - | 428 | - | no | reported |
| M6 | forward power by the end (first-quarter families), enrolment by candidate (ii) | 0.0025 | 0.0016 to 0.0034 | 12001 | lower bound ≥ 0.5 | no | reported (outside) |
| M6 | median years from freeze to formal support, enrolment by candidate (ii) | 6.9445 | - | 30 | - | no | reported |
| M6 | forward power by the end (first-quarter families), enrolment by E-ALL | 0.0297 | 0.0262 to 0.0334 | 12001 | lower bound ≥ 0.5 | no | reported (outside) |
| M6 | median years from freeze to formal support, enrolment by E-ALL | 8.0160 | - | 357 | - | no | reported |
| cost | seconds per replication | 56.2075 | - | 2000 | - | no | reported |
| cost | mean bootstrap resamples per family | 2193.6544 | - | 2000 | - | no | reported |
| info | share of weeks with a bet (variance-ratio rule) | 0.9686 | - | 2000 | - | no | reported |
| info | families per replication | 480.0240 | - | 2000 | - | no | reported |
| info | families enrolled, E-ALL / (i) / (ii) | - | - | 2000 | - | no | 480.0 / 4.9 / 0.2 |

### D05 at STD: fat tails (2000 of 2000 replications)

| metric | what | estimate | 95% interval | n | threshold | required here | verdict |
|---|---|---|---|---|---|---|---|
| M1 | screening FDR, candidate (i), batch 10 | 0.0256 | 0.0201 to 0.0311 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (i), batch 20 | 0.0315 | 0.0264 to 0.0366 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (i), batch 40 | 0.0314 | 0.0275 to 0.0354 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (ii), batch 10 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (ii), batch 20 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (ii), batch 40 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M2 | forward FDR, enrolment by candidate (i), year 3 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (i), year 5 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (i), year 10 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (ii), year 3 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (ii), year 5 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (ii), year 10 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M3 | SPA size at 0.2 | 0.2027 | 0.2000 to 0.2053 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M3 | SPA size at 0.05 | 0.0503 | 0.0493 to 0.0513 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M3 | SPA size at 0.001 (pooled) | 0.0009 | 0.0009 to 0.0010 | 912056 | upper bound ≤ 0.0015 | yes | pass |
| M3 | Romano-Wolf FWER at 0.05 | 0.0499 | 0.0489 to 0.0510 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M3 | SPA size at 0.05, lower p-value (reported) | 0.0558 | 0.0548 to 0.0569 | 2000 | - | no | reported |
| M3 | SPA size at 0.05, upper p-value (reported) | 0.0502 | 0.0492 to 0.0513 | 2000 | - | no | reported |
| M4 | linked average error, candidate (i) (10087 families passed) | 0.0317 | 0.0277 to 0.0356 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M4 | linked average error, candidate (ii) (1257 families passed) | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M5 | null component wealth ever reaches 20 | 0.0037 | 0.0036 to 0.0038 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M5 | null component wealth ever reaches 100 | 0.0003 | 0.0003 to 0.0004 | 2000 | upper bound ≤ 0.015 | yes | pass |
| M6 | screening power, candidate (i) | 0.2020 | 0.1980 to 0.2060 | 48121 | lower bound ≥ 0.5 | no | reported (outside) |
| M6 | screening power, candidate (ii) | 0.0261 | 0.0244 to 0.0279 | 48121 | lower bound ≥ 0.5 | no | reported (outside) |
| M6 | forward power by the end (first-quarter families), enrolment by candidate (i) | 0.0706 | 0.0656 to 0.0755 | 12077 | lower bound ≥ 0.5 | no | reported (outside) |
| M6 | median years from freeze to formal support, enrolment by candidate (i) | 7.2220 | - | 853 | - | no | reported |
| M6 | forward power by the end (first-quarter families), enrolment by candidate (ii) | 0.0137 | 0.0115 to 0.0160 | 12077 | lower bound ≥ 0.5 | no | reported (outside) |
| M6 | median years from freeze to formal support, enrolment by candidate (ii) | 6.8250 | - | 165 | - | no | reported |
| cost | seconds per replication | 50.9204 | - | 2000 | - | no | reported |
| cost | mean bootstrap resamples per family | 2185.8671 | - | 2000 | - | no | reported |
| info | share of weeks with a bet (variance-ratio rule) | 0.9711 | - | 2000 | - | no | reported |
| info | families per replication | 480.0885 | - | 2000 | - | no | reported |
| info | families enrolled, E-ALL / (i) / (ii) | - | - | 2000 | - | no | - / 5.0 / 0.6 |

### D06 at STD: volatility clustering (2000 of 2000 replications)

| metric | what | estimate | 95% interval | n | threshold | required here | verdict |
|---|---|---|---|---|---|---|---|
| M1 | screening FDR, candidate (i), batch 10 | 0.0262 | 0.0203 to 0.0321 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (i), batch 20 | 0.0269 | 0.0220 to 0.0319 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (i), batch 40 | 0.0325 | 0.0278 to 0.0372 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (ii), batch 10 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (ii), batch 20 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (ii), batch 40 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M2 | forward FDR, enrolment by candidate (i), year 3 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (i), year 5 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (i), year 10 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (ii), year 3 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (ii), year 5 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (ii), year 10 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M3 | SPA size at 0.2 | 0.2046 | 0.2020 to 0.2072 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M3 | SPA size at 0.05 | 0.0496 | 0.0486 to 0.0506 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M3 | SPA size at 0.001 (pooled) | 0.0008 | 0.0008 to 0.0009 | 912778 | upper bound ≤ 0.0015 | yes | pass |
| M3 | Romano-Wolf FWER at 0.05 | 0.0491 | 0.0481 to 0.0501 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M3 | SPA size at 0.05, lower p-value (reported) | 0.0552 | 0.0542 to 0.0563 | 2000 | - | no | reported |
| M3 | SPA size at 0.05, upper p-value (reported) | 0.0495 | 0.0485 to 0.0505 | 2000 | - | no | reported |
| M4 | linked average error, candidate (i) (7413 families passed) | 0.0327 | 0.0280 to 0.0375 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M4 | linked average error, candidate (ii) (732 families passed) | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M5 | null component wealth ever reaches 20 | 0.0034 | 0.0033 to 0.0035 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M5 | null component wealth ever reaches 100 | 0.0003 | 0.0003 to 0.0003 | 2000 | upper bound ≤ 0.015 | yes | pass |
| M6 | screening power, candidate (i) | 0.1475 | 0.1437 to 0.1513 | 48392 | lower bound ≥ 0.5 | no | reported (outside) |
| M6 | screening power, candidate (ii) | 0.0151 | 0.0139 to 0.0164 | 48392 | lower bound ≥ 0.5 | no | reported (outside) |
| M6 | forward power by the end (first-quarter families), enrolment by candidate (i) | 0.0409 | 0.0372 to 0.0449 | 12018 | lower bound ≥ 0.5 | no | reported (outside) |
| M6 | median years from freeze to formal support, enrolment by candidate (i) | 7.2820 | - | 492 | - | no | reported |
| M6 | forward power by the end (first-quarter families), enrolment by candidate (ii) | 0.0064 | 0.0049 to 0.0080 | 12018 | lower bound ≥ 0.5 | no | reported (outside) |
| M6 | median years from freeze to formal support, enrolment by candidate (ii) | 7.2220 | - | 77 | - | no | reported |
| cost | seconds per replication | 49.7632 | - | 2000 | - | no | reported |
| cost | mean bootstrap resamples per family | 2171.6604 | - | 2000 | - | no | reported |
| info | share of weeks with a bet (variance-ratio rule) | 0.9491 | - | 2000 | - | no | reported |
| info | families per replication | 480.5850 | - | 2000 | - | no | reported |
| info | families enrolled, E-ALL / (i) / (ii) | - | - | 2000 | - | no | - / 3.7 / 0.4 |

### D07a at STD: serial correlation +0.2 (2000 of 2000 replications)

| metric | what | estimate | 95% interval | n | threshold | required here | verdict |
|---|---|---|---|---|---|---|---|
| M1 | screening FDR, candidate (i), batch 10 | 0.0532 | 0.0448 to 0.0616 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (i), batch 20 | 0.0654 | 0.0574 to 0.0734 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (i), batch 40 | 0.0717 | 0.0653 to 0.0781 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (ii), batch 10 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (ii), batch 20 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (ii), batch 40 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M2 | forward FDR, enrolment by candidate (i), year 3 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (i), year 5 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (i), year 10 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (ii), year 3 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (ii), year 5 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (ii), year 10 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by E-ALL, year 3 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by E-ALL, year 5 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by E-ALL, year 10 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M3 | SPA size at 0.2 | 0.2160 | 0.2136 to 0.2184 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M3 | SPA size at 0.05 | 0.0594 | 0.0584 to 0.0604 | 2000 | upper bound ≤ 0.06 | yes | FAIL |
| M3 | SPA size at 0.001 (pooled) | 0.0017 | 0.0016 to 0.0018 | 911792 | upper bound ≤ 0.0015 | yes | FAIL |
| M3 | Romano-Wolf FWER at 0.05 | 0.0588 | 0.0578 to 0.0598 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M3 | SPA size at 0.05, lower p-value (reported) | 0.0650 | 0.0639 to 0.0660 | 2000 | - | no | reported |
| M3 | SPA size at 0.05, upper p-value (reported) | 0.0593 | 0.0583 to 0.0604 | 2000 | - | no | reported |
| M4 | linked average error, candidate (i) (7634 families passed) | 0.0731 | 0.0666 to 0.0796 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M4 | linked average error, candidate (ii) (30 families passed) | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.22 | yes | not evaluated: fewer than 200 observations |
| M5 | null component wealth ever reaches 20 | 0.0021 | 0.0020 to 0.0021 | 2000 | upper bound ≤ 0.06 | no | reported (within) |
| M5 | null component wealth ever reaches 100 | 0.0002 | 0.0001 to 0.0002 | 2000 | upper bound ≤ 0.015 | no | reported (within) |
| M6 | screening power, candidate (i) | 0.1451 | 0.1418 to 0.1488 | 48031 | lower bound ≥ 0.5 | no | reported (outside) |
| M6 | screening power, candidate (ii) | 0.0006 | 0.0004 to 0.0009 | 48031 | lower bound ≥ 0.5 | no | reported (outside) |
| M6 | forward power by the end (first-quarter families), enrolment by candidate (i) | 0.0022 | 0.0013 to 0.0030 | 12091 | lower bound ≥ 0.5 | no | reported (outside) |
| M6 | median years from freeze to formal support, enrolment by candidate (i) | 7.4205 | - | 26 | - | no | reported |
| M6 | forward power by the end (first-quarter families), enrolment by candidate (ii) | 0.0000 | 0.0000 to 0.0000 | 12091 | lower bound ≥ 0.5 | no | reported (outside) |
| M6 | median years from freeze to formal support, enrolment by candidate (ii) | - | - | 0 | - | no | reported |
| M6 | forward power by the end (first-quarter families), enrolment by E-ALL | 0.0012 | 0.0007 to 0.0019 | 12091 | lower bound ≥ 0.5 | no | reported (outside) |
| M6 | median years from freeze to formal support, enrolment by E-ALL | 8.0950 | - | 15 | - | no | reported |
| cost | seconds per replication | 52.1681 | - | 2000 | - | no | reported |
| cost | mean bootstrap resamples per family | 2268.7526 | - | 2000 | - | no | reported |
| info | share of weeks with a bet (variance-ratio rule) | 0.4354 | - | 2000 | - | no | reported |
| info | families per replication | 479.9115 | - | 2000 | - | no | reported |
| info | families enrolled, E-ALL / (i) / (ii) | - | - | 2000 | - | no | 479.9 / 3.8 / 0.0 |

### D07b at STD: serial correlation -0.2 (2000 of 2000 replications)

| metric | what | estimate | 95% interval | n | threshold | required here | verdict |
|---|---|---|---|---|---|---|---|
| M1 | screening FDR, candidate (i), batch 10 | 0.0220 | 0.0173 to 0.0266 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (i), batch 20 | 0.0267 | 0.0225 to 0.0308 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (i), batch 40 | 0.0268 | 0.0239 to 0.0298 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (ii), batch 10 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (ii), batch 20 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (ii), batch 40 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M2 | forward FDR, enrolment by candidate (i), year 3 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (i), year 5 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (i), year 10 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (ii), year 3 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (ii), year 5 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (ii), year 10 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M3 | SPA size at 0.2 | 0.1979 | 0.1949 to 0.2008 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M3 | SPA size at 0.05 | 0.0486 | 0.0475 to 0.0498 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M3 | SPA size at 0.001 (pooled) | 0.0010 | 0.0009 to 0.0010 | 911799 | upper bound ≤ 0.0015 | yes | pass |
| M3 | Romano-Wolf FWER at 0.05 | 0.0482 | 0.0471 to 0.0493 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M3 | SPA size at 0.05, lower p-value (reported) | 0.0555 | 0.0543 to 0.0567 | 2000 | - | no | reported |
| M3 | SPA size at 0.05, upper p-value (reported) | 0.0486 | 0.0474 to 0.0497 | 2000 | - | no | reported |
| M4 | linked average error, candidate (i) (13078 families passed) | 0.0271 | 0.0241 to 0.0301 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M4 | linked average error, candidate (ii) (1514 families passed) | 0.0002 | -0.0002 to 0.0005 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M5 | null component wealth ever reaches 20 | 0.0018 | 0.0017 to 0.0019 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M5 | null component wealth ever reaches 100 | 0.0001 | 0.0001 to 0.0001 | 2000 | upper bound ≤ 0.015 | yes | pass |
| M6 | screening power, candidate (i) | 0.2661 | 0.2613 to 0.2709 | 47619 | lower bound ≥ 0.5 | no | reported (outside) |
| M6 | screening power, candidate (ii) | 0.0318 | 0.0297 to 0.0339 | 47619 | lower bound ≥ 0.5 | no | reported (outside) |
| M6 | forward power by the end (first-quarter families), enrolment by candidate (i) | 0.1232 | 0.1168 to 0.1301 | 11846 | lower bound ≥ 0.5 | no | reported (outside) |
| M6 | median years from freeze to formal support, enrolment by candidate (i) | 7.3610 | - | 1460 | - | no | reported |
| M6 | forward power by the end (first-quarter families), enrolment by candidate (ii) | 0.0170 | 0.0145 to 0.0196 | 11846 | lower bound ≥ 0.5 | no | reported (outside) |
| M6 | median years from freeze to formal support, enrolment by candidate (ii) | 7.0240 | - | 201 | - | no | reported |
| cost | seconds per replication | 52.7277 | - | 2000 | - | no | reported |
| cost | mean bootstrap resamples per family | 2173.9880 | - | 2000 | - | no | reported |
| info | share of weeks with a bet (variance-ratio rule) | 0.9999 | - | 2000 | - | no | reported |
| info | families per replication | 479.7090 | - | 2000 | - | no | reported |
| info | families enrolled, E-ALL / (i) / (ii) | - | - | 2000 | - | no | - / 6.5 / 0.8 |

### D08 at STD: historical selection bias (2000 of 2000 replications)

| metric | what | estimate | 95% interval | n | threshold | required here | verdict |
|---|---|---|---|---|---|---|---|
| M1 | screening FDR, candidate (i), batch 10 | 0.0091 | 0.0081 to 0.0100 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (i), batch 20 | 0.0118 | 0.0110 to 0.0126 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (i), batch 40 | 0.0167 | 0.0159 to 0.0175 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (ii), batch 10 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (ii), batch 20 | 0.0001 | -0.0000 to 0.0003 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (ii), batch 40 | 0.0002 | 0.0001 to 0.0003 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M2 | forward FDR, enrolment by candidate (i), year 3 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (i), year 5 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (i), year 10 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (ii), year 3 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (ii), year 5 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (ii), year 10 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M3 | SPA size at 0.2 | 0.2039 | 0.2012 to 0.2065 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M3 | SPA size at 0.05 | 0.0525 | 0.0515 to 0.0536 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M3 | SPA size at 0.001 (pooled) | 0.0012 | 0.0011 to 0.0013 | 626294 | upper bound ≤ 0.0015 | yes | pass |
| M3 | Romano-Wolf FWER at 0.05 | 0.0507 | 0.0496 to 0.0517 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M3 | SPA size at 0.05, lower p-value (reported) | 0.0584 | 0.0572 to 0.0595 | 2000 | - | no | reported |
| M3 | SPA size at 0.05, upper p-value (reported) | 0.0525 | 0.0514 to 0.0536 | 2000 | - | no | reported |
| M4 | linked average error, candidate (i) (173108 families passed) | 0.0185 | 0.0177 to 0.0193 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M4 | linked average error, candidate (ii) (37747 families passed) | 0.0023 | 0.0018 to 0.0028 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M5 | null component wealth ever reaches 20 | 0.0034 | 0.0032 to 0.0035 | 2000 | upper bound ≤ 0.06 | no | reported (within) |
| M5 | null component wealth ever reaches 100 | 0.0003 | 0.0003 to 0.0003 | 2000 | upper bound ≤ 0.015 | no | reported (within) |
| M6 | screening power, candidate (i) | 0.5081 | 0.5044 to 0.5119 | 334409 | lower bound ≥ 0.5 | no | reported (within) |
| M6 | screening power, candidate (ii) | 0.1128 | 0.1097 to 0.1159 | 334409 | lower bound ≥ 0.5 | no | reported (outside) |
| M6 | forward power by the end (first-quarter families), enrolment by candidate (i) | 0.2528 | 0.2482 to 0.2578 | 83399 | lower bound ≥ 0.5 | no | reported (outside) |
| M6 | median years from freeze to formal support, enrolment by candidate (i) | 7.1030 | - | 21081 | - | no | reported |
| M6 | forward power by the end (first-quarter families), enrolment by candidate (ii) | 0.0378 | 0.0356 to 0.0399 | 83399 | lower bound ≥ 0.5 | no | reported (outside) |
| M6 | median years from freeze to formal support, enrolment by candidate (ii) | 7.1030 | - | 3150 | - | no | reported |
| cost | seconds per replication | 118.2541 | - | 2000 | - | no | reported |
| cost | mean bootstrap resamples per family | 4249.2305 | - | 2000 | - | no | reported |
| info | share of weeks with a bet (variance-ratio rule) | 0.9681 | - | 2000 | - | no | reported |
| info | families per replication | 480.3515 | - | 2000 | - | no | reported |
| info | families enrolled, E-ALL / (i) / (ii) | - | - | 2000 | - | no | - / 86.6 / 18.9 |

### D09a at STD: adaptive variants from the exploration window (2000 of 2000 replications)

| metric | what | estimate | 95% interval | n | threshold | required here | verdict |
|---|---|---|---|---|---|---|---|
| M1 | screening FDR, candidate (i), batch 10 | 0.0343 | 0.0279 to 0.0407 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (i), batch 20 | 0.0390 | 0.0334 to 0.0446 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (i), batch 40 | 0.0390 | 0.0349 to 0.0432 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (ii), batch 10 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (ii), batch 20 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (ii), batch 40 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M2 | forward FDR, enrolment by candidate (i), year 3 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (i), year 5 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (i), year 10 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (ii), year 3 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (ii), year 5 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (ii), year 10 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M3 | SPA size at 0.2 | 0.2044 | 0.2018 to 0.2070 | 2000 | upper bound ≤ 0.22 | no | reported (within) |
| M3 | SPA size at 0.05 | 0.0526 | 0.0515 to 0.0536 | 2000 | upper bound ≤ 0.06 | no | reported (within) |
| M3 | SPA size at 0.001 (pooled) | 0.0011 | 0.0011 to 0.0012 | 911327 | upper bound ≤ 0.0015 | no | reported (within) |
| M3 | Romano-Wolf FWER at 0.05 | 0.0521 | 0.0511 to 0.0531 | 2000 | upper bound ≤ 0.06 | no | reported (within) |
| M3 | SPA size at 0.05, lower p-value (reported) | 0.0584 | 0.0574 to 0.0595 | 2000 | - | no | reported |
| M3 | SPA size at 0.05, upper p-value (reported) | 0.0525 | 0.0515 to 0.0535 | 2000 | - | no | reported |
| M4 | linked average error, candidate (i) (10174 families passed) | 0.0400 | 0.0358 to 0.0442 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M4 | linked average error, candidate (ii) (1030 families passed) | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M5 | null component wealth ever reaches 20 | 0.0035 | 0.0033 to 0.0036 | 2000 | upper bound ≤ 0.06 | no | reported (within) |
| M5 | null component wealth ever reaches 100 | 0.0003 | 0.0003 to 0.0003 | 2000 | upper bound ≤ 0.015 | no | reported (within) |
| M6 | screening power, candidate (i) | 0.2022 | 0.1980 to 0.2064 | 47993 | lower bound ≥ 0.5 | no | reported (outside) |
| M6 | screening power, candidate (ii) | 0.0215 | 0.0200 to 0.0230 | 47993 | lower bound ≥ 0.5 | no | reported (outside) |
| M6 | forward power by the end (first-quarter families), enrolment by candidate (i) | 0.0640 | 0.0590 to 0.0690 | 11851 | lower bound ≥ 0.5 | no | reported (outside) |
| M6 | median years from freeze to formal support, enrolment by candidate (i) | 7.3210 | - | 759 | - | no | reported |
| M6 | forward power by the end (first-quarter families), enrolment by candidate (ii) | 0.0105 | 0.0087 to 0.0125 | 11851 | lower bound ≥ 0.5 | no | reported (outside) |
| M6 | median years from freeze to formal support, enrolment by candidate (ii) | 6.9840 | - | 125 | - | no | reported |
| cost | seconds per replication | 60.9583 | - | 2000 | - | no | reported |
| cost | mean bootstrap resamples per family | 2200.8785 | - | 2000 | - | no | reported |
| info | share of weeks with a bet (variance-ratio rule) | 0.9683 | - | 2000 | - | no | reported |
| info | families per replication | 479.6600 | - | 2000 | - | no | reported |
| info | families enrolled, E-ALL / (i) / (ii) | - | - | 2000 | - | no | - / 5.1 / 0.5 |

### D09b at STD: adaptive variants from the reserve window (2000 of 2000 replications)

| metric | what | estimate | 95% interval | n | threshold | required here | verdict |
|---|---|---|---|---|---|---|---|
| M1 | screening FDR, candidate (i), batch 10 | 0.0327 | 0.0265 to 0.0389 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (i), batch 20 | 0.0405 | 0.0346 to 0.0464 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (i), batch 40 | 0.0425 | 0.0380 to 0.0470 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (ii), batch 10 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (ii), batch 20 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (ii), batch 40 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M2 | forward FDR, enrolment by candidate (i), year 3 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (i), year 5 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (i), year 10 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (ii), year 3 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (ii), year 5 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (ii), year 10 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M3 | SPA size at 0.2 | 0.2061 | 0.2034 to 0.2087 | 2000 | upper bound ≤ 0.22 | no | reported (within) |
| M3 | SPA size at 0.05 | 0.0531 | 0.0521 to 0.0542 | 2000 | upper bound ≤ 0.06 | no | reported (within) |
| M3 | SPA size at 0.001 (pooled) | 0.0012 | 0.0011 to 0.0013 | 911641 | upper bound ≤ 0.0015 | no | reported (within) |
| M3 | Romano-Wolf FWER at 0.05 | 0.0526 | 0.0515 to 0.0537 | 2000 | upper bound ≤ 0.06 | no | reported (within) |
| M3 | SPA size at 0.05, lower p-value (reported) | 0.0592 | 0.0581 to 0.0604 | 2000 | - | no | reported |
| M3 | SPA size at 0.05, upper p-value (reported) | 0.0531 | 0.0520 to 0.0541 | 2000 | - | no | reported |
| M4 | linked average error, candidate (i) (10217 families passed) | 0.0436 | 0.0390 to 0.0482 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M4 | linked average error, candidate (ii) (1019 families passed) | 0.0010 | -0.0004 to 0.0024 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M5 | null component wealth ever reaches 20 | 0.0034 | 0.0033 to 0.0035 | 2000 | upper bound ≤ 0.06 | no | reported (within) |
| M5 | null component wealth ever reaches 100 | 0.0003 | 0.0003 to 0.0003 | 2000 | upper bound ≤ 0.015 | no | reported (within) |
| M6 | screening power, candidate (i) | 0.2028 | 0.1988 to 0.2071 | 47965 | lower bound ≥ 0.5 | no | reported (outside) |
| M6 | screening power, candidate (ii) | 0.0212 | 0.0197 to 0.0228 | 47965 | lower bound ≥ 0.5 | no | reported (outside) |
| M6 | forward power by the end (first-quarter families), enrolment by candidate (i) | 0.0714 | 0.0666 to 0.0766 | 12074 | lower bound ≥ 0.5 | no | reported (outside) |
| M6 | median years from freeze to formal support, enrolment by candidate (i) | 7.2920 | - | 862 | - | no | reported |
| M6 | forward power by the end (first-quarter families), enrolment by candidate (ii) | 0.0094 | 0.0076 to 0.0112 | 12074 | lower bound ≥ 0.5 | no | reported (outside) |
| M6 | median years from freeze to formal support, enrolment by candidate (ii) | 6.9640 | - | 113 | - | no | reported |
| M11 | adaptive SPA size at 0.05 on the full set | 0.3348 | 0.3318 to 0.3377 | 2000 | if upper bound > 0.06: label | yes | label needed: descriptive, not error-controlled |
| cost | seconds per replication | 197.6666 | - | 2000 | - | no | reported |
| cost | mean bootstrap resamples per family | 2213.8850 | - | 2000 | - | no | reported |
| info | share of weeks with a bet (variance-ratio rule) | 0.9683 | - | 2000 | - | no | reported |
| info | families per replication | 479.8030 | - | 2000 | - | no | reported |
| info | families enrolled, E-ALL / (i) / (ii) | - | - | 2000 | - | no | - / 5.1 / 0.5 |

### P1 at STD: power, both hypotheses at 0.5 (2000 of 2000 replications)

| metric | what | estimate | 95% interval | n | threshold | required here | verdict |
|---|---|---|---|---|---|---|---|
| M1 | screening FDR, candidate (i), batch 10 | 0.0465 | 0.0376 to 0.0553 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (i), batch 20 | 0.0767 | 0.0655 to 0.0879 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (i), batch 40 | 0.1084 | 0.0957 to 0.1212 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (ii), batch 10 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (ii), batch 20 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (ii), batch 40 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M2 | forward FDR, enrolment by candidate (i), year 3 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (i), year 5 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (i), year 10 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (ii), year 3 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (ii), year 5 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (ii), year 10 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M3 | SPA size at 0.2 | 0.2058 | 0.2032 to 0.2085 | 2000 | upper bound ≤ 0.22 | no | reported (within) |
| M3 | SPA size at 0.05 | 0.0528 | 0.0517 to 0.0539 | 2000 | upper bound ≤ 0.06 | no | reported (within) |
| M3 | SPA size at 0.001 (pooled) | 0.0012 | 0.0011 to 0.0013 | 912230 | upper bound ≤ 0.0015 | no | reported (within) |
| M3 | Romano-Wolf FWER at 0.05 | 0.0527 | 0.0517 to 0.0538 | 2000 | upper bound ≤ 0.06 | no | reported (within) |
| M3 | SPA size at 0.05, lower p-value (reported) | 0.0586 | 0.0575 to 0.0597 | 2000 | - | no | reported |
| M3 | SPA size at 0.05, upper p-value (reported) | 0.0527 | 0.0517 to 0.0538 | 2000 | - | no | reported |
| M4 | linked average error, candidate (i) (1046 families passed) | 0.1084 | 0.0957 to 0.1212 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M4 | linked average error, candidate (ii) (3 families passed) | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.22 | yes | not evaluated: fewer than 200 observations |
| M5 | null component wealth ever reaches 20 | 0.0035 | 0.0033 to 0.0036 | 2000 | upper bound ≤ 0.06 | no | reported (within) |
| M5 | null component wealth ever reaches 100 | 0.0003 | 0.0003 to 0.0003 | 2000 | upper bound ≤ 0.015 | no | reported (within) |
| M6 | screening power, candidate (i) | 0.0153 | 0.0141 to 0.0165 | 47918 | lower bound ≥ 0.5 | no | reported (outside) |
| M6 | screening power, candidate (ii) | 0.0001 | 0.0000 to 0.0001 | 47918 | lower bound ≥ 0.5 | no | reported (outside) |
| M6 | forward power by the end (first-quarter families), enrolment by candidate (i) | 0.0000 | 0.0000 to 0.0000 | 12097 | lower bound ≥ 0.5 | no | reported (outside) |
| M6 | median years from freeze to formal support, enrolment by candidate (i) | - | - | 0 | - | no | reported |
| M6 | forward power by the end (first-quarter families), enrolment by candidate (ii) | 0.0000 | 0.0000 to 0.0000 | 12097 | lower bound ≥ 0.5 | no | reported (outside) |
| M6 | median years from freeze to formal support, enrolment by candidate (ii) | - | - | 0 | - | no | reported |
| cost | seconds per replication | 50.9469 | - | 2000 | - | no | reported |
| cost | mean bootstrap resamples per family | 2118.5247 | - | 2000 | - | no | reported |
| info | share of weeks with a bet (variance-ratio rule) | 0.9681 | - | 2000 | - | no | reported |
| info | families per replication | 480.0740 | - | 2000 | - | no | reported |
| info | families enrolled, E-ALL / (i) / (ii) | - | - | 2000 | - | no | - / 0.5 / 0.0 |

### P2 at STD: power, both hypotheses at 1.0 (2000 of 2000 replications)

| metric | what | estimate | 95% interval | n | threshold | required here | verdict |
|---|---|---|---|---|---|---|---|
| M1 | screening FDR, candidate (i), batch 10 | 0.0334 | 0.0274 to 0.0394 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (i), batch 20 | 0.0400 | 0.0344 to 0.0456 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (i), batch 40 | 0.0416 | 0.0372 to 0.0460 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (ii), batch 10 | 0.0003 | -0.0002 to 0.0007 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (ii), batch 20 | 0.0003 | -0.0002 to 0.0007 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (ii), batch 40 | 0.0003 | -0.0002 to 0.0007 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M2 | forward FDR, enrolment by candidate (i), year 3 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (i), year 5 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (i), year 10 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (ii), year 3 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (ii), year 5 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (ii), year 10 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M3 | SPA size at 0.2 | 0.2049 | 0.2023 to 0.2076 | 2000 | upper bound ≤ 0.22 | no | reported (within) |
| M3 | SPA size at 0.05 | 0.0527 | 0.0517 to 0.0538 | 2000 | upper bound ≤ 0.06 | no | reported (within) |
| M3 | SPA size at 0.001 (pooled) | 0.0012 | 0.0011 to 0.0013 | 911471 | upper bound ≤ 0.0015 | no | reported (within) |
| M3 | Romano-Wolf FWER at 0.05 | 0.0527 | 0.0516 to 0.0537 | 2000 | upper bound ≤ 0.06 | no | reported (within) |
| M3 | SPA size at 0.05, lower p-value (reported) | 0.0586 | 0.0575 to 0.0597 | 2000 | - | no | reported |
| M3 | SPA size at 0.05, upper p-value (reported) | 0.0527 | 0.0516 to 0.0537 | 2000 | - | no | reported |
| M4 | linked average error, candidate (i) (10576 families passed) | 0.0416 | 0.0372 to 0.0460 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M4 | linked average error, candidate (ii) (583 families passed) | 0.0003 | -0.0002 to 0.0007 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M5 | null component wealth ever reaches 20 | 0.0034 | 0.0033 to 0.0035 | 2000 | upper bound ≤ 0.06 | no | reported (within) |
| M5 | null component wealth ever reaches 100 | 0.0003 | 0.0003 to 0.0003 | 2000 | upper bound ≤ 0.015 | no | reported (within) |
| M6 | screening power, candidate (i) | 0.2099 | 0.2047 to 0.2147 | 47903 | lower bound ≥ 0.5 | no | reported (outside) |
| M6 | screening power, candidate (ii) | 0.0121 | 0.0110 to 0.0133 | 47903 | lower bound ≥ 0.5 | no | reported (outside) |
| M6 | forward power by the end (first-quarter families), enrolment by candidate (i) | 0.0303 | 0.0265 to 0.0339 | 12062 | lower bound ≥ 0.5 | no | reported (outside) |
| M6 | median years from freeze to formal support, enrolment by candidate (i) | 7.8170 | - | 365 | - | no | reported |
| M6 | forward power by the end (first-quarter families), enrolment by candidate (ii) | 0.0020 | 0.0012 to 0.0028 | 12062 | lower bound ≥ 0.5 | no | reported (outside) |
| M6 | median years from freeze to formal support, enrolment by candidate (ii) | 7.5495 | - | 24 | - | no | reported |
| cost | seconds per replication | 48.0581 | - | 2000 | - | no | reported |
| cost | mean bootstrap resamples per family | 2295.2828 | - | 2000 | - | no | reported |
| info | share of weeks with a bet (variance-ratio rule) | 0.9683 | - | 2000 | - | no | reported |
| info | families per replication | 479.6870 | - | 2000 | - | no | reported |
| info | families enrolled, E-ALL / (i) / (ii) | - | - | 2000 | - | no | - / 5.3 / 0.3 |

### P3 at STD: power, both hypotheses at 1.5 (2000 of 2000 replications)

| metric | what | estimate | 95% interval | n | threshold | required here | verdict |
|---|---|---|---|---|---|---|---|
| M1 | screening FDR, candidate (i), batch 10 | 0.0165 | 0.0138 to 0.0192 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (i), batch 20 | 0.0181 | 0.0161 to 0.0201 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (i), batch 40 | 0.0206 | 0.0191 to 0.0221 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (ii), batch 10 | 0.0001 | -0.0001 to 0.0004 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (ii), batch 20 | 0.0002 | -0.0000 to 0.0005 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (ii), batch 40 | 0.0003 | 0.0001 to 0.0005 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M2 | forward FDR, enrolment by candidate (i), year 3 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (i), year 5 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (i), year 10 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (ii), year 3 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (ii), year 5 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (ii), year 10 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M3 | SPA size at 0.2 | 0.2049 | 0.2022 to 0.2075 | 2000 | upper bound ≤ 0.22 | no | reported (within) |
| M3 | SPA size at 0.05 | 0.0527 | 0.0517 to 0.0538 | 2000 | upper bound ≤ 0.06 | no | reported (within) |
| M3 | SPA size at 0.001 (pooled) | 0.0012 | 0.0011 to 0.0012 | 910919 | upper bound ≤ 0.0015 | no | reported (within) |
| M3 | Romano-Wolf FWER at 0.05 | 0.0526 | 0.0516 to 0.0537 | 2000 | upper bound ≤ 0.06 | no | reported (within) |
| M3 | SPA size at 0.05, lower p-value (reported) | 0.0586 | 0.0575 to 0.0597 | 2000 | - | no | reported |
| M3 | SPA size at 0.05, upper p-value (reported) | 0.0526 | 0.0516 to 0.0537 | 2000 | - | no | reported |
| M4 | linked average error, candidate (i) (37330 families passed) | 0.0206 | 0.0191 to 0.0221 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M4 | linked average error, candidate (ii) (15381 families passed) | 0.0003 | 0.0001 to 0.0005 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M5 | null component wealth ever reaches 20 | 0.0035 | 0.0034 to 0.0036 | 2000 | upper bound ≤ 0.06 | no | reported (within) |
| M5 | null component wealth ever reaches 100 | 0.0003 | 0.0003 to 0.0003 | 2000 | upper bound ≤ 0.015 | no | reported (within) |
| M6 | screening power, candidate (i) | 0.7625 | 0.7576 to 0.7675 | 47839 | lower bound ≥ 0.5 | no | reported (within) |
| M6 | screening power, candidate (ii) | 0.3213 | 0.3142 to 0.3288 | 47839 | lower bound ≥ 0.5 | no | reported (outside) |
| M6 | forward power by the end (first-quarter families), enrolment by candidate (i) | 0.6115 | 0.6003 to 0.6222 | 11938 | lower bound ≥ 0.5 | no | reported (within) |
| M6 | median years from freeze to formal support, enrolment by candidate (i) | 6.5480 | - | 7300 | - | no | reported |
| M6 | forward power by the end (first-quarter families), enrolment by candidate (ii) | 0.1948 | 0.1852 to 0.2041 | 11938 | lower bound ≥ 0.5 | no | reported (outside) |
| M6 | median years from freeze to formal support, enrolment by candidate (ii) | 6.6270 | - | 2325 | - | no | reported |
| cost | seconds per replication | 56.2521 | - | 2000 | - | no | reported |
| cost | mean bootstrap resamples per family | 2332.1517 | - | 2000 | - | no | reported |
| info | share of weeks with a bet (variance-ratio rule) | 0.9682 | - | 2000 | - | no | reported |
| info | families per replication | 479.3790 | - | 2000 | - | no | reported |
| info | families enrolled, E-ALL / (i) / (ii) | - | - | 2000 | - | no | - / 18.7 / 7.7 |

### P4 at STD: power, both hypotheses at 2.5 (2000 of 2000 replications)

| metric | what | estimate | 95% interval | n | threshold | required here | verdict |
|---|---|---|---|---|---|---|---|
| M1 | screening FDR, candidate (i), batch 10 | 0.0173 | 0.0147 to 0.0199 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (i), batch 20 | 0.0186 | 0.0168 to 0.0205 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (i), batch 40 | 0.0203 | 0.0189 to 0.0217 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (ii), batch 10 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (ii), batch 20 | 0.0002 | 0.0000 to 0.0003 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (ii), batch 40 | 0.0004 | 0.0002 to 0.0006 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M2 | forward FDR, enrolment by candidate (i), year 3 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (i), year 5 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (i), year 10 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (ii), year 3 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (ii), year 5 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (ii), year 10 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M3 | SPA size at 0.2 | 0.2063 | 0.2036 to 0.2090 | 2000 | upper bound ≤ 0.22 | no | reported (within) |
| M3 | SPA size at 0.05 | 0.0532 | 0.0521 to 0.0542 | 2000 | upper bound ≤ 0.06 | no | reported (within) |
| M3 | SPA size at 0.001 (pooled) | 0.0012 | 0.0012 to 0.0013 | 912226 | upper bound ≤ 0.0015 | no | reported (within) |
| M3 | Romano-Wolf FWER at 0.05 | 0.0531 | 0.0521 to 0.0542 | 2000 | upper bound ≤ 0.06 | no | reported (within) |
| M3 | SPA size at 0.05, lower p-value (reported) | 0.0590 | 0.0579 to 0.0601 | 2000 | - | no | reported |
| M3 | SPA size at 0.05, upper p-value (reported) | 0.0531 | 0.0521 to 0.0542 | 2000 | - | no | reported |
| M4 | linked average error, candidate (i) (49176 families passed) | 0.0202 | 0.0188 to 0.0216 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M4 | linked average error, candidate (ii) (47795 families passed) | 0.0004 | 0.0002 to 0.0006 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M5 | null component wealth ever reaches 20 | 0.0034 | 0.0033 to 0.0036 | 2000 | upper bound ≤ 0.06 | no | reported (within) |
| M5 | null component wealth ever reaches 100 | 0.0003 | 0.0003 to 0.0003 | 2000 | upper bound ≤ 0.015 | no | reported (within) |
| M6 | screening power, candidate (i) | 0.9997 | 0.9996 to 0.9999 | 48146 | lower bound ≥ 0.5 | yes | pass |
| M6 | screening power, candidate (ii) | 0.9923 | 0.9914 to 0.9931 | 48146 | lower bound ≥ 0.5 | yes | pass |
| M6 | forward power by the end (first-quarter families), enrolment by candidate (i) | 0.9996 | 0.9992 to 0.9999 | 12011 | lower bound ≥ 0.5 | yes | pass |
| M6 | median years from freeze to formal support, enrolment by candidate (i) | 3.7300 | - | 12006 | - | no | reported |
| M6 | forward power by the end (first-quarter families), enrolment by candidate (ii) | 0.9843 | 0.9818 to 0.9864 | 12011 | lower bound ≥ 0.5 | yes | pass |
| M6 | median years from freeze to formal support, enrolment by candidate (ii) | 3.7300 | - | 11822 | - | no | reported |
| cost | seconds per replication | 54.6434 | - | 2000 | - | no | reported |
| cost | mean bootstrap resamples per family | 2344.1553 | - | 2000 | - | no | reported |
| info | share of weeks with a bet (variance-ratio rule) | 0.9682 | - | 2000 | - | no | reported |
| info | families per replication | 480.1860 | - | 2000 | - | no | reported |
| info | families enrolled, E-ALL / (i) / (ii) | - | - | 2000 | - | no | - / 24.6 / 23.9 |

### D01 at LONG: no edges (2000 of 2000 replications)

| metric | what | estimate | 95% interval | n | threshold | required here | verdict |
|---|---|---|---|---|---|---|---|
| M1 | screening FDR, candidate (i), batch 25 | 0.0565 | 0.0464 to 0.0666 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (i), batch 50 | 0.0910 | 0.0784 to 0.1036 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (i), batch 100 | 0.1410 | 0.1257 to 0.1563 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (ii), batch 25 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (ii), batch 50 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (ii), batch 100 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M2 | forward FDR, enrolment by candidate (i), year 3 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (i), year 5 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (i), year 10 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (ii), year 3 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (ii), year 5 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (ii), year 10 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M3 | SPA size at 0.2 | 0.2040 | 0.2015 to 0.2066 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M3 | SPA size at 0.05 | 0.0522 | 0.0512 to 0.0532 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M3 | SPA size at 0.001 (pooled) | 0.0012 | 0.0011 to 0.0012 | 1198728 | upper bound ≤ 0.0015 | yes | pass |
| M3 | Romano-Wolf FWER at 0.05 | 0.0522 | 0.0512 to 0.0532 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M3 | SPA size at 0.05, lower p-value (reported) | 0.0586 | 0.0575 to 0.0596 | 2000 | - | no | reported |
| M3 | SPA size at 0.05, upper p-value (reported) | 0.0522 | 0.0512 to 0.0532 | 2000 | - | no | reported |
| M4 | linked average error, candidate (i) (333 families passed) | 0.1410 | 0.1257 to 0.1563 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M4 | linked average error, candidate (ii) (0 families passed) | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.22 | yes | not evaluated: fewer than 200 observations |
| M5 | null component wealth ever reaches 20 | 0.0033 | 0.0032 to 0.0034 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M5 | null component wealth ever reaches 100 | 0.0003 | 0.0002 to 0.0003 | 2000 | upper bound ≤ 0.015 | yes | pass |
| M6 | screening power, candidate (i) | - | - | 0 | lower bound ≥ 0.5 | no | no data |
| M6 | screening power, candidate (ii) | - | - | 0 | lower bound ≥ 0.5 | no | no data |
| M6 | forward power by the end (first-quarter families), enrolment by candidate (i) | - | - | 0 | lower bound ≥ 0.5 | no | no data |
| M6 | median years from freeze to formal support, enrolment by candidate (i) | - | - | 0 | - | no | reported |
| M6 | forward power by the end (first-quarter families), enrolment by candidate (ii) | - | - | 0 | lower bound ≥ 0.5 | no | no data |
| M6 | median years from freeze to formal support, enrolment by candidate (ii) | - | - | 0 | - | no | reported |
| cost | seconds per replication | 50.8488 | - | 2000 | - | no | reported |
| cost | mean bootstrap resamples per family | 1929.4160 | - | 2000 | - | no | reported |
| info | share of weeks with a bet (variance-ratio rule) | 0.9681 | - | 2000 | - | no | reported |
| info | families per replication | 599.3640 | - | 2000 | - | no | reported |
| info | families enrolled, E-ALL / (i) / (ii) | - | - | 2000 | - | no | - / 0.2 / 0.0 |

### D02 at LONG: rare edges (2000 of 2000 replications)

| metric | what | estimate | 95% interval | n | threshold | required here | verdict |
|---|---|---|---|---|---|---|---|
| M1 | screening FDR, candidate (i), batch 25 | 0.0361 | 0.0288 to 0.0435 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (i), batch 50 | 0.0534 | 0.0454 to 0.0614 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (i), batch 100 | 0.0678 | 0.0598 to 0.0758 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (ii), batch 25 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (ii), batch 50 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (ii), batch 100 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M2 | forward FDR, enrolment by candidate (i), year 3 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (i), year 5 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (i), year 10 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (ii), year 3 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (ii), year 5 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (ii), year 10 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M3 | SPA size at 0.2 | 0.2026 | 0.2000 to 0.2052 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M3 | SPA size at 0.05 | 0.0518 | 0.0508 to 0.0528 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M3 | SPA size at 0.001 (pooled) | 0.0012 | 0.0011 to 0.0012 | 1175396 | upper bound ≤ 0.0015 | yes | pass |
| M3 | Romano-Wolf FWER at 0.05 | 0.0516 | 0.0506 to 0.0526 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M3 | SPA size at 0.05, lower p-value (reported) | 0.0579 | 0.0569 to 0.0590 | 2000 | - | no | reported |
| M3 | SPA size at 0.05, upper p-value (reported) | 0.0517 | 0.0507 to 0.0528 | 2000 | - | no | reported |
| M4 | linked average error, candidate (i) (4280 families passed) | 0.0681 | 0.0601 to 0.0761 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M4 | linked average error, candidate (ii) (352 families passed) | 0.0005 | -0.0005 to 0.0015 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M5 | null component wealth ever reaches 20 | 0.0032 | 0.0031 to 0.0034 | 2000 | upper bound ≤ 0.06 | no | reported (within) |
| M5 | null component wealth ever reaches 100 | 0.0003 | 0.0002 to 0.0003 | 2000 | upper bound ≤ 0.015 | no | reported (within) |
| M6 | screening power, candidate (i) | 0.1628 | 0.1579 to 0.1676 | 23885 | lower bound ≥ 0.5 | no | reported (outside) |
| M6 | screening power, candidate (ii) | 0.0147 | 0.0132 to 0.0164 | 23885 | lower bound ≥ 0.5 | no | reported (outside) |
| M6 | forward power by the end (first-quarter families), enrolment by candidate (i) | 0.0440 | 0.0387 to 0.0494 | 5995 | lower bound ≥ 0.5 | no | reported (outside) |
| M6 | median years from freeze to formal support, enrolment by candidate (i) | 7.4800 | - | 264 | - | no | reported |
| M6 | forward power by the end (first-quarter families), enrolment by candidate (ii) | 0.0077 | 0.0055 to 0.0102 | 5995 | lower bound ≥ 0.5 | no | reported (outside) |
| M6 | median years from freeze to formal support, enrolment by candidate (ii) | 7.3015 | - | 46 | - | no | reported |
| cost | seconds per replication | 57.0308 | - | 2000 | - | no | reported |
| cost | mean bootstrap resamples per family | 2024.3286 | - | 2000 | - | no | reported |
| info | share of weeks with a bet (variance-ratio rule) | 0.9683 | - | 2000 | - | no | reported |
| info | families per replication | 599.6405 | - | 2000 | - | no | reported |
| info | families enrolled, E-ALL / (i) / (ii) | - | - | 2000 | - | no | - / 2.1 / 0.2 |

## Selection rule (SIM_PREREG section 7): numbers only

| scenario | screening power, candidate (i) | candidate (ii) |
|---|---|---|
| P1 | 0.015 | 0.000 |
| P2 | 0.210 | 0.012 |
| P3 | 0.763 | 0.321 |
| P4 | 1.000 | 0.992 |
| **average** | **0.497** | **0.331** |

Difference (i) − (ii): +0.165, 95% bootstrap interval +0.163 to +0.167. The rule chooses (i) only if both are eligible, the difference is at least 0.05 and the interval excludes zero; otherwise (ii). **The choice is made once, after the first confirmation run with an eligible candidate; it is not made here.**

## Criterion V10(a): blind statistics with and without the adaptive channel

- D09a: designated blind p-values and e-values of 80 families (first 3 batches of 2 replications at STD) are **bit-for-bit identical** with and without the adaptive channel.
- D09b: designated blind p-values and e-values of 74 families (first 3 batches of 2 replications at STD) are **bit-for-bit identical** with and without the adaptive channel.

This is a property of the code (the adaptive channel has its own random stream and never touches the frozen grid), so a few batches show it as well as 2,000 replications would; `tests/test_manhattan_sim_pipeline.py` checks it on every test run.

## Deviations from, and readings of, SIM_PREREG.md

Every place where the code had to fix a detail the pre-registration leaves open, or departs from it.

- **Replications.** Pilot runs use fewer replications than section 6 fixes (2,000 at STD and LONG, 400 at HB). No criterion is decided on them. The shortfall per run is in the table below.
- **Held-out scenarios.** None was run. Their worlds (H01-H11) are not coded yet; the runner refuses them outside a tagged confirmation run and logs the refusal.
- **Freeze dates (§2.1).** Batch b (from 0) is frozen on day 5·⌊504·b/B⌋: equal intervals to the week, first batch on day 0, so that weeks line up across families and the last batch has a forward life.
- **Reviews and enrolment (§2.5).** Quarterly reviews are every 63 days from day 63. A family that passed screening is enrolled at the first review on or after its freeze and its test starts with the first week beginning on or after that review. E-ALL enrols at the freeze.
- **Settlement lag.** A week's return enters the forward process one week after the week ends (Protocol v3 §6.6), so a rejection is dated two weeks after the start of the week that produced it; a rejection that would be known only after day 2,520 is not counted.
- **Scale (Protocol §2.4).** Every executable's declared volatility target is 1 a day (the simulated unit), so the daily scale floor is 0.5. The EWMA standard deviation is taken about zero with weights renormalised over the days available. The weekly scale is √5 times the daily scale on the week's first day (which uses earlier days only).
- **SPA sensitivity.** p-values at L/2 and 2L are not computed (Protocol §5.2 says they decide nothing).
- **Edges (§2.3).** θ_h is drawn independently for each hypothesis that has the edge. Under D06 a family's true Sharpe ratio uses the realised mean of σ over its forward days.
- **D08.** Each of the 20 pool draws is a full default draw (5% have an edge), so selection also concentrates real edges; the score is the family portfolio's sample Sharpe ratio on the 1,260 exploration days.
- **D09.** An adaptive copy has the copied variant's true edge and correlation 0.9 with its noise; 'best so far' is by sample Sharpe ratio on the window the channel sees, among the hypothesis's frozen and adaptive variants. M11's truth label requires the adaptive variants to be null as well.
- **D10.** Retention multiplies positive edges only; variants with no edge keep a mean of −0.2 forward.
- **D11.** One core factor for the whole programme with daily volatility 1 and Sharpe ratio 0.6; one β path per hypothesis, started at 0.5; hedge trading cost 0 (returns are net by assumption, §10.6); no hedge in a family's first 252 days.
- **M3 Romano-Wolf.** The family-wise rate is the share of families with at least one no-edge variant in which the step-down at 0.05 names a no-edge variant.
- **M5.** A component's wealth is its tracking wealth from the freeze over its whole forward life, for every family (enrolled or not).
- **M6.** Years to formal support are counted from the freeze. Forward power's denominator is every family that is not forward-null and was frozen before day 630, enrolled or not.
- **HB: estimates and covariances (Protocol §7.1).** Standard errors from a joint stationary bootstrap per batch (199 resamples). Correlations are the sample correlation of returns over common dates times the share of common dates, shrunk half-way to zero: one joint bootstrap across batches is not possible, their windows differ. A hypothesis has a forward estimate once its family has 63 forward days.
- **HB: mechanism classes.** Three classes assigned at random at freeze (the truth has none, §2.3).
- **HB: sampling coordinates.** δ_h, A_f and ρ_f are sampled through exact changes of variable (quantile tables for the two mixtures; a standardised logit for retention) because the model does not mix in its original coordinates. The priors are unchanged up to the tables' interpolation error.
- **HB: a review needs all six fits.** If any of S0-S5 fails the gate (R̂ ≤ 1.01 for every parameter, effective sample size ≥ 400, no divergence) the review is 'model not converged' and changes no tier.
- **HB: dormancy forecast (Protocol §9.1).** PP_f is computed by a normal update of each model's current posterior with simulated future records, not by refitting the model on each simulated future; not evaluated at the last date.
- **HB: naive estimate (M9).** The largest sample Sharpe ratio among the family's variants, each over all its data up to the evaluation date.
- **Unlogged debug runs.** Before the runner existed, replication 0 of D01 and of P3 at STD was run once each on uncommitted code; this is recorded as a note in runs.jsonl.

## Every run on record

From `results/manhattan_sim/runs.jsonl` (start and end records; a start with no end is an abandoned run).

| time (UTC) | run | event | scenario | size | label | held-out set | replications | status | commit |
|---|---|---|---|---|---|---|---|---|---|
| 2026-11-12T09:09:58Z | note-0001 | note | D01,P3 | STD | debug | - | 1/1 | note | `dfa29c0` |
| 2026-11-12T09:10:05Z | aed5033dd607 | start | D01 | STD | pilot | - | 0/12 | started | `d48ac6e` |
| 2026-11-12T09:18:56Z | aed5033dd607 | end | D01 | STD | pilot | - | 12/12 | completed | `d48ac6e` |
| 2026-11-12T09:18:56Z | 1968f93af49e | start | D02 | STD | pilot | - | 0/12 | started | `d48ac6e` (dirty) |
| 2026-11-12T09:28:26Z | 1968f93af49e | end | D02 | STD | pilot | - | 12/12 | completed | `d48ac6e` (dirty) |
| 2026-11-12T09:28:26Z | 54b8fca7220b | start | D03 | STD | pilot | - | 0/12 | started | `d48ac6e` (dirty) |
| 2026-11-12T09:39:02Z | 54b8fca7220b | end | D03 | STD | pilot | - | 12/12 | completed | `d48ac6e` (dirty) |
| 2026-11-12T09:39:02Z | 489222f085d4 | start | D04 | STD | pilot | - | 0/12 | started | `d48ac6e` (dirty) |
| 2026-11-12T09:52:50Z | 489222f085d4 | end | D04 | STD | pilot | - | 12/12 | completed | `d48ac6e` (dirty) |
| 2026-11-12T09:52:50Z | 98e9d5d6ea6b | start | D05 | STD | pilot | - | 0/12 | started | `d48ac6e` (dirty) |
| 2026-11-12T10:08:05Z | 9ea84b59c243 | start | D01 | STD | pilot | - | 0/0 | started | `d48ac6e` (dirty) |
| 2026-11-12T10:08:05Z | 9ea84b59c243 | end | D01 | STD | pilot | - | 0/0 | completed | `d48ac6e` (dirty) |
| 2026-11-12T10:08:05Z | d0714286f27f | start | D02 | STD | pilot | - | 0/0 | started | `d48ac6e` (dirty) |
| 2026-11-12T10:08:05Z | d0714286f27f | end | D02 | STD | pilot | - | 0/0 | completed | `d48ac6e` (dirty) |
| 2026-11-12T10:08:05Z | 1208d6229ff4 | start | D03 | STD | pilot | - | 0/0 | started | `d48ac6e` (dirty) |
| 2026-11-12T10:08:05Z | 1208d6229ff4 | end | D03 | STD | pilot | - | 0/0 | completed | `d48ac6e` (dirty) |
| 2026-11-12T10:08:05Z | 088d8129e676 | start | D04 | STD | pilot | - | 0/0 | started | `d48ac6e` (dirty) |
| 2026-11-12T10:08:05Z | 088d8129e676 | end | D04 | STD | pilot | - | 0/0 | completed | `d48ac6e` (dirty) |
| 2026-11-12T10:08:05Z | be050d81cd69 | start | D05 | STD | pilot | - | 0/1 | started | `d48ac6e` (dirty) |
| 2026-11-12T10:09:10Z | be050d81cd69 | end | D05 | STD | pilot | - | 1/1 | completed | `d48ac6e` (dirty) |
| 2026-11-12T10:09:10Z | c288852bc70f | start | D06 | STD | pilot | - | 0/12 | started | `d48ac6e` (dirty) |
| 2026-11-12T10:11:30Z | 2986b4f41989 | start | D09a | STD | v10a-check | - | 0/2 | started | `c0b68db` (dirty) |
| 2026-11-12T10:11:48Z | 2986b4f41989 | end | D09a | STD | v10a-check | - | 2/2 | completed | `c0b68db` (dirty) |
| 2026-11-12T10:11:48Z | a92904569a4d | start | D09b | STD | v10a-check | - | 0/2 | started | `c0b68db` (dirty) |
| 2026-11-12T10:12:05Z | a92904569a4d | end | D09b | STD | v10a-check | - | 2/2 | completed | `c0b68db` (dirty) |
| 2026-11-12T10:13:46Z | c288852bc70f | end | D06 | STD | pilot | - | 12/12 | completed | `d48ac6e` (dirty) |
| 2026-11-12T10:13:46Z | 48581af14f2f | start | D07a | STD | pilot | - | 0/12 | started | `c0b68db` (dirty) |
| 2026-11-12T10:21:06Z | 48581af14f2f | end | D07a | STD | pilot | - | 12/12 | completed | `c0b68db` (dirty) |
| 2026-11-12T10:21:06Z | 3d37a1b5a76b | start | D07b | STD | pilot | - | 0/12 | started | `419b3c1` |
| 2026-11-12T10:28:58Z | 3d37a1b5a76b | end | D07b | STD | pilot | - | 12/12 | completed | `419b3c1` |
| 2026-11-12T10:28:58Z | 8d91fdd33241 | start | D08 | STD | pilot | - | 0/12 | started | `9a1f527` (dirty) |
| 2026-11-12T10:34:39Z | bc0cc650c09e | start | D10 | HB | pilot | - | 0/1 | started | `7656ad9` |
| 2026-11-12T10:36:59Z | 8d91fdd33241 | end | D08 | STD | pilot | - | 12/12 | completed | `9a1f527` (dirty) |
| 2026-11-12T10:36:59Z | 850d1e57d52e | start | D09a | STD | pilot | - | 0/12 | started | `7656ad9` (dirty) |
| 2026-11-12T10:41:57Z | 850d1e57d52e | end | D09a | STD | pilot | - | 12/12 | completed | `7656ad9` (dirty) |
| 2026-11-12T10:41:57Z | 99da1e5c58f0 | start | D09b | STD | pilot | - | 0/12 | started | `7656ad9` (dirty) |
| 2026-11-12T11:06:30Z | 99da1e5c58f0 | end | D09b | STD | pilot | - | 12/12 | completed | `7656ad9` (dirty) |
| 2026-11-12T11:06:30Z | af014e7f4bf3 | start | D11 | STD | pilot | - | 0/12 | started | `7656ad9` (dirty) |
| 2026-11-12T11:15:06Z | af014e7f4bf3 | end | D11 | STD | pilot | - | 12/12 | completed | `7656ad9` (dirty) |
| 2026-11-12T11:15:06Z | 945a41c80668 | start | P1 | STD | pilot | - | 0/12 | started | `7656ad9` (dirty) |
| 2026-11-12T11:22:13Z | 945a41c80668 | end | P1 | STD | pilot | - | 12/12 | completed | `7656ad9` (dirty) |
| 2026-11-12T11:22:13Z | 2577918e9366 | start | P2 | STD | pilot | - | 0/12 | started | `ce4c5d6` |
| 2026-11-12T11:29:22Z | 2577918e9366 | end | P2 | STD | pilot | - | 12/12 | completed | `ce4c5d6` |
| 2026-11-12T11:29:22Z | 290c40ff8b4d | start | P3 | STD | pilot | - | 0/12 | started | `ce4c5d6` (dirty) |
| 2026-11-12T11:34:35Z | 290c40ff8b4d | end | P3 | STD | pilot | - | 12/12 | completed | `ce4c5d6` (dirty) |
| 2026-11-12T11:34:35Z | e42f54b994ac | start | P4 | STD | pilot | - | 0/12 | started | `ce4c5d6` (dirty) |
| 2026-11-12T11:39:21Z | e42f54b994ac | end | P4 | STD | pilot | - | 12/12 | completed | `ce4c5d6` (dirty) |
| 2026-11-12T11:39:21Z | a29f7f5b22a9 | start | D01 | LONG | pilot | - | 0/6 | started | `ce4c5d6` (dirty) |
| 2026-11-12T11:42:10Z | a29f7f5b22a9 | end | D01 | LONG | pilot | - | 6/6 | completed | `ce4c5d6` (dirty) |
| 2026-11-12T11:42:10Z | a31f35cd23e7 | start | D02 | LONG | pilot | - | 0/6 | started | `ce4c5d6` (dirty) |
| 2026-11-12T11:44:58Z | a31f35cd23e7 | end | D02 | LONG | pilot | - | 6/6 | completed | `ce4c5d6` (dirty) |
| 2026-11-12T12:20:57Z | bc0cc650c09e | note | D10 | HB | pilot | - | 0/1 | stopped | `7656ad9` |
| 2026-11-12T15:01:00Z | 5d91c1ab5300 | start | D01 | HB | pilot | - | 0/12 | started | `d046e2a` |
| 2026-11-12T15:04:44Z | 5d91c1ab5300 | end | D01 | HB | pilot | - | 12/12 | completed | `d046e2a` |
| 2026-11-12T15:04:45Z | 971ddabe2e45 | start | D02 | HB | pilot | - | 0/12 | started | `d046e2a` |
| 2026-11-12T15:09:21Z | 971ddabe2e45 | end | D02 | HB | pilot | - | 12/12 | completed | `d046e2a` |
| 2026-11-12T15:09:22Z | 0398140eaa7d | start | D05 | HB | pilot | - | 0/12 | started | `d046e2a` |
| 2026-11-12T15:13:03Z | ad59d7770757 | start | D11 | STD | pilot | - | 0/36 | started | `d046e2a` |
| 2026-11-12T16:11:22Z | ad59d7770757 | end | D11 | STD | pilot | - | 36/36 | completed | `d046e2a` |
| 2026-11-12T16:11:34Z | 9e0e43a40f93 | start | D05h | STD | pilot | - | 0/6 | started | `d046e2a` |
| 2026-11-12T16:20:32Z | 9e0e43a40f93 | end | D05h | STD | pilot | - | 6/6 | completed | `d046e2a` |
| 2026-11-12T16:20:33Z | bd9f6f7f18e2 | start | D07ah | STD | pilot | - | 0/6 | started | `d046e2a` |
| 2026-11-12T16:31:32Z | bd9f6f7f18e2 | end | D07ah | STD | pilot | - | 6/6 | completed | `d046e2a` |
| 2026-11-12T16:31:33Z | c383bf24b6a0 | start | D03h | STD | pilot | - | 0/6 | started | `d046e2a` |
| 2026-11-12T16:41:37Z | c383bf24b6a0 | end | D03h | STD | pilot | - | 6/6 | completed | `d046e2a` |
| 2026-11-12T16:41:38Z | 6878b7704297 | start | D06h | STD | pilot | - | 0/6 | started | `d046e2a` |
| 2026-11-12T16:50:19Z | 6878b7704297 | end | D06h | STD | pilot | - | 6/6 | completed | `d046e2a` |
| 2026-11-12T16:50:20Z | bd6caadd5ad0 | start | D08h | STD | pilot | - | 0/6 | started | `d046e2a` |
| 2026-11-12T17:10:04Z | bd6caadd5ad0 | end | D08h | STD | pilot | - | 6/6 | completed | `d046e2a` |
| 2026-11-12T17:10:04Z | c009e681fde3 | start | D04h | STD | pilot | - | 0/6 | started | `d046e2a` |
| 2026-11-12T17:17:13Z | c009e681fde3 | end | D04h | STD | pilot | - | 6/6 | completed | `d046e2a` |
| 2026-11-12T17:17:14Z | 98ae6456ae63 | start | D07bh | STD | pilot | - | 0/6 | started | `d046e2a` |
| 2026-11-12T17:25:22Z | 98ae6456ae63 | end | D07bh | STD | pilot | - | 6/6 | completed | `d046e2a` |
| 2026-11-12T17:25:22Z | 6d8b09c66e33 | start | D01h | STD | pilot | - | 0/6 | started | `d046e2a` |
| 2026-11-12T17:34:56Z | 6d8b09c66e33 | end | D01h | STD | pilot | - | 6/6 | completed | `d046e2a` |
| 2026-11-12T17:34:57Z | f83e62a9fb6f | start | D02h | STD | pilot | - | 0/6 | started | `d046e2a` |
| 2026-11-12T17:44:27Z | f83e62a9fb6f | end | D02h | STD | pilot | - | 6/6 | completed | `d046e2a` |
| 2026-11-12T17:44:28Z | 18ddf07d6aa9 | start | D01 | HB | pilot | - | 0/12 | started | `8ba5b3a` |
| 2026-11-12T17:48:07Z | 18ddf07d6aa9 | end | D01 | HB | pilot | - | 12/12 | completed | `8ba5b3a` |
| 2026-11-12T17:48:08Z | 59e64b5cc1f9 | start | D02 | HB | pilot | - | 0/12 | started | `8ba5b3a` |
| 2026-11-12T17:52:05Z | 59e64b5cc1f9 | end | D02 | HB | pilot | - | 12/12 | completed | `8ba5b3a` |
| 2026-11-12T17:52:06Z | 2fd94f28390c | start | D05 | HB | pilot | - | 0/12 | started | `8ba5b3a` |
| 2026-11-12T17:56:39Z | 2fd94f28390c | end | D05 | HB | pilot | - | 12/12 | completed | `8ba5b3a` |
| 2026-11-12T17:56:40Z | 57bb4e9fab20 | start | D08 | HB | pilot | - | 0/12 | started | `8ba5b3a` |
| 2026-11-12T18:04:37Z | 57bb4e9fab20 | end | D08 | HB | pilot | - | 12/12 | completed | `8ba5b3a` |
| 2026-11-12T18:04:38Z | 9a14591faac1 | start | D10 | HB | pilot | - | 0/12 | started | `8ba5b3a` |
| 2026-11-12T18:09:07Z | 9a14591faac1 | end | D10 | HB | pilot | - | 12/12 | completed | `8ba5b3a` |
| 2026-11-12T18:09:24Z | note-5M-01 | note | D11 | STD | development | - | 40/40 | note | `b0ec9c3` (dirty) |
| 2026-11-12T18:09:24Z | note-5M-02 | note | D11 | STD | development | - | 12/12 | note | `b0ec9c3` (dirty) |
| 2026-11-12T18:09:24Z | note-5M-03 | note | D01,D02,D05,D08,D10 | HB | development | - | 20/20 | note | `b0ec9c3` (dirty) |
| 2026-11-12T23:18:37Z | 9e0b73ea7505 | start | D01 | HB | pilot | - | 0/12 | started | `9b1f068` |
| 2026-11-12T23:22:09Z | 9e0b73ea7505 | end | D01 | HB | pilot | - | 12/12 | completed | `9b1f068` |
| 2026-11-12T23:22:09Z | e8ebeba718f3 | start | D02 | HB | pilot | - | 0/12 | started | `9b1f068` |
| 2026-11-12T23:25:50Z | e8ebeba718f3 | end | D02 | HB | pilot | - | 12/12 | completed | `9b1f068` |
| 2026-11-12T23:25:50Z | 2b3b7fe9ba21 | start | D05 | HB | pilot | - | 0/12 | started | `9b1f068` |
| 2026-11-12T23:29:54Z | 2b3b7fe9ba21 | end | D05 | HB | pilot | - | 12/12 | completed | `9b1f068` |
| 2026-11-12T23:29:54Z | 6f44098d637b | start | D08 | HB | pilot | - | 0/12 | started | `9b1f068` |
| 2026-11-12T23:37:29Z | 6f44098d637b | end | D08 | HB | pilot | - | 12/12 | completed | `9b1f068` |
| 2026-11-12T23:37:29Z | 763f0b2fbc9d | start | D10 | HB | pilot | - | 0/12 | started | `9b1f068` |
| 2026-11-12T23:41:40Z | 763f0b2fbc9d | end | D10 | HB | pilot | - | 12/12 | completed | `9b1f068` |
| 2026-11-13T00:24:25Z | note-6M-01 | note | D02,D05,D08,D10 | HB | development | - | 48/48 | note | `b5e64c3` |
| 2026-11-13T00:24:25Z | note-6M-02 | note | D02,D05,D08,D10 | HB | development | - | 48/48 | note | `b5e64c3` |
| 2026-11-13T00:24:25Z | note-6M-03 | note | D02,D05,D08,D10 | HB | development | - | 48/48 | note | `b5e64c3` |
| 2026-11-13T00:24:25Z | note-6M-04 | note | D02,D05,D08,D10 | HB | development | - | 48/48 | note | `9b1f068` (dirty) |
| 2026-11-13T02:01:48Z | note-6Mb-01 | note | D02,D05,D08,D10 | HB | development | - | 48/48 | note | `c914421` (dirty) |
| 2026-11-13T02:01:48Z | note-6Mb-02 | note | D02,D05,D08,D10 | HB | development | - | 96/96 | note | `c914421` (dirty) |
| 2026-11-13T02:01:48Z | note-6Mb-03 | note | none | STD | development | - | 0/0 | note | `c914421` (dirty) |
| 2026-11-13T02:01:48Z | note-6Mb-04 | note | D02,D08,D11,D05h | STD | development | - | 20/20 | note | `c914421` (dirty) |
| 2026-11-13T02:01:48Z | note-6Mb-05 | note | D02,D10 | HB | development | - | 54/54 | note | `c914421` (dirty) |
| 2026-11-13T11:14:00Z | note-10M-01 | note | D08 | HB | development | - | 12/12 | note | `02f3c0e` (dirty) |
| 2026-11-13T11:18:54Z | 324840ecc1b1 | start | D01 | HB | pilot | - | 0/6 | started | `8bcfd72` |
| 2026-11-13T11:39:51Z | 324840ecc1b1 | end | D01 | HB | pilot | - | 6/6 | completed | `8bcfd72` |
| 2026-11-13T11:39:52Z | e386ab2988f8 | start | D02 | HB | pilot | - | 0/6 | started | `8bcfd72` |
| 2026-11-13T12:02:48Z | e386ab2988f8 | end | D02 | HB | pilot | - | 6/6 | completed | `8bcfd72` |
| 2026-11-13T12:02:49Z | 56b789f676ba | start | D05 | HB | pilot | - | 0/6 | started | `8bcfd72` |
| 2026-11-13T12:30:54Z | 9e227e84eed4 | start | D10 | HB | pilot | - | 0/6 | started | `90bb59f` |
| 2026-11-13T12:33:24Z | 56b789f676ba | end | D05 | HB | pilot | - | 6/6 | completed | `8bcfd72` |
| 2026-11-13T12:33:25Z | 78a4ce38ac9e | start | D08 | HB | pilot | - | 0/6 | started | `8bcfd72` |
| 2026-11-13T13:27:50Z | 78a4ce38ac9e | end | D08 | HB | pilot | - | 6/6 | completed | `8bcfd72` |
| 2026-11-13T13:27:51Z | 369c3b8bef4c | start | D10 | HB | pilot | - | 0/6 | started | `8bcfd72` |
| 2026-11-13T14:00:05Z | 369c3b8bef4c | end | D10 | HB | pilot | - | 6/6 | completed | `8bcfd72` |
| 2026-11-13T14:00:07Z | 2e0c1c211095 | start | D01 | HB | pilot | - | 0/6 | started | `8bcfd72` |
| 2026-11-13T14:18:50Z | 9e227e84eed4 | end | D10 | HB | pilot | - | 6/6 | completed | `90bb59f` |
| 2026-11-13T14:18:51Z | ac7b97af4527 | start | D08 | HB | pilot | - | 0/3 | started | `90bb59f` |
| 2026-11-13T14:25:51Z | 2e0c1c211095 | end | D01 | HB | pilot | - | 6/6 | completed | `8bcfd72` |
| 2026-11-13T14:25:52Z | a7fc1d188cef | start | D02 | HB | pilot | - | 0/6 | started | `8bcfd72` |
| 2026-11-13T14:54:53Z | a7fc1d188cef | end | D02 | HB | pilot | - | 6/6 | completed | `8bcfd72` |
| 2026-11-13T14:54:54Z | 5d837fc3582f | start | D05 | HB | pilot | - | 0/6 | started | `8bcfd72` |
| 2026-11-13T15:24:30Z | 5d837fc3582f | end | D05 | HB | pilot | - | 6/6 | completed | `8bcfd72` |
| 2026-11-13T15:24:34Z | 5be62146b4f1 | start | D08 | HB | pilot | - | 0/3 | started | `90bb59f` |
| 2026-11-13T15:29:11Z | ac7b97af4527 | end | D08 | HB | pilot | - | 3/3 | completed | `90bb59f` |
| 2026-11-13T15:49:46Z | 5be62146b4f1 | end | D08 | HB | pilot | - | 3/3 | completed | `90bb59f` |
| 2026-11-13T11:13:04Z | 4a387aab2161 | start | D01 | HB | pilot | - | 0/6 | started | `02f3c0e` |
| 2026-11-13T15:49:59Z | note-10M-02 | note | D01 | HB | pilot | - | 0/6 | note | `90bb59f` (dirty) |
| 2026-11-13T15:49:59Z | note-10M-03 | note | D02,D05,D08,D10 | HB | development | - | 0/0 | note | `90bb59f` (dirty) |
| 2026-11-13T16:58:06Z | f3196b05e56e | start | D03 | STD | part | - | 0/269 | started | `1a7f653` |
| 2026-11-13T16:58:07Z | e88f1426f1c9 | start | D01 | STD | part | - | 0/319 | started | `1a7f653` |
| 2026-11-13T16:58:09Z | 61d5009c9554 | start | D01 | STD | part | - | 0/319 | started | `1a7f653` |
| 2026-11-13T16:58:09Z | 070d40fbb4b6 | start | D02 | STD | part | - | 0/164 | started | `1a7f653` |
| 2026-11-13T16:58:10Z | 682122a18c95 | start | D02 | STD | part | - | 0/304 | started | `1a7f653` |
| 2026-11-13T16:58:13Z | a912ac45c477 | start | D02 | STD | part | - | 0/304 | started | `1a7f653` |
| 2026-11-13T16:58:13Z | fe88c39318af | start | D03 | STD | part | - | 0/269 | started | `1a7f653` |
| 2026-11-13T16:58:16Z | a1c0bb9d106a | start | D01 | STD | part | - | 0/319 | started | `1a7f653` |
| 2026-11-13T16:58:16Z | fd2608d5b94c | start | D01 | STD | part | - | 0/319 | started | `1a7f653` |
| 2026-11-13T16:58:17Z | c76410865c8e | start | D01 | STD | part | - | 0/319 | started | `1a7f653` |
| 2026-11-13T16:58:17Z | bc745a8dc39d | start | D01 | STD | part | - | 0/74 | started | `1a7f653` |
| 2026-11-13T16:58:17Z | b05b109f9737 | start | D02 | STD | part | - | 0/304 | started | `1a7f653` |
| 2026-11-13T16:58:17Z | f7e8e1381397 | start | D03 | STD | part | - | 0/269 | started | `1a7f653` |
| 2026-11-13T16:58:18Z | a74e1fbb456f | start | D02 | STD | part | - | 0/304 | started | `1a7f653` |
| 2026-11-13T16:58:18Z | 54a4fd54ad9a | start | D03 | STD | part | - | 0/269 | started | `1a7f653` |
| 2026-11-13T16:58:21Z | 4f0f6ad5fd25 | start | D01 | STD | part | - | 0/319 | started | `1a7f653` |
| 2026-11-13T16:58:21Z | 737fafcd886a | start | D02 | STD | part | - | 0/304 | started | `1a7f653` |
| 2026-11-13T16:58:21Z | 201519567f65 | start | D03 | STD | part | - | 0/269 | started | `1a7f653` |
| 2026-11-13T16:58:25Z | 855265c68c52 | start | D03 | STD | part | - | 0/269 | started | `1a7f653` |
| 2026-11-13T16:58:50Z | af21b3881e8f | start | D02 | STD | part | - | 0/304 | started | `1a7f653` |
| 2026-11-13T17:11:34Z | bc745a8dc39d | end | D01 | STD | part | - | 74/74 | completed | `1a7f653` |
| 2026-11-13T17:12:13Z | 350ff329a7d9 | start | D03 | STD | part | - | 0/269 | started | `1a7f653` |
| 2026-11-13T17:22:23Z | 070d40fbb4b6 | end | D02 | STD | part | - | 164/164 | completed | `1a7f653` |
| 2026-11-13T17:30:35Z | 874ac63e459e | start | D03 | STD | part | - | 0/105 | started | `1a7f653` |
| 2026-11-13T17:45:23Z | e88f1426f1c9 | end | D01 | STD | part | - | 319/319 | completed | `1a7f653` |
| 2026-11-13T17:45:56Z | 682122a18c95 | end | D02 | STD | part | - | 304/304 | completed | `1a7f653` |
| 2026-11-13T17:46:06Z | f3196b05e56e | end | D03 | STD | part | - | 269/269 | completed | `1a7f653` |
| 2026-11-13T17:46:20Z | 4b8ff511ff6a | start | D04 | STD | part | - | 0/203 | started | `1a7f653` |
| 2026-11-13T17:46:41Z | 645415e474ac | start | D04 | STD | part | - | 0/203 | started | `1a7f653` |
| 2026-11-13T17:46:46Z | 5c068128ae4b | start | D04 | STD | part | - | 0/203 | started | `1a7f653` |
| 2026-11-13T17:53:19Z | a74e1fbb456f | end | D02 | STD | part | - | 304/304 | completed | `1a7f653` |
| 2026-11-13T17:54:04Z | c9c9277902d8 | start | D04 | STD | part | - | 0/203 | started | `1a7f653` |
| 2026-11-13T17:54:36Z | 4f0f6ad5fd25 | end | D01 | STD | part | - | 319/319 | completed | `1a7f653` |
| 2026-11-13T17:55:18Z | 874ac63e459e | end | D03 | STD | part | - | 105/105 | completed | `1a7f653` |
| 2026-11-13T17:55:26Z | 89acd1178484 | start | D04 | STD | part | - | 0/203 | started | `1a7f653` |
| 2026-11-13T17:56:01Z | 089f7a32192f | start | D04 | STD | part | - | 0/203 | started | `1a7f653` |
| 2026-11-13T17:56:04Z | a912ac45c477 | end | D02 | STD | part | - | 304/304 | completed | `1a7f653` |
| 2026-11-13T17:56:38Z | 23caa5554bd9 | start | D04 | STD | part | - | 0/203 | started | `1a7f653` |
| 2026-11-13T17:57:04Z | fe88c39318af | end | D03 | STD | part | - | 269/269 | completed | `1a7f653` |
| 2026-11-13T17:57:45Z | dce77358dc80 | start | D04 | STD | part | - | 0/203 | started | `1a7f653` |
| 2026-11-13T17:59:29Z | fd2608d5b94c | end | D01 | STD | part | - | 319/319 | completed | `1a7f653` |
| 2026-11-13T18:00:06Z | b99fa781db02 | start | D04 | STD | part | - | 0/203 | started | `1a7f653` |
| 2026-11-13T18:01:24Z | 737fafcd886a | end | D02 | STD | part | - | 304/304 | completed | `1a7f653` |
| 2026-11-13T18:02:16Z | a541807516ef | start | D04 | STD | part | - | 0/161 | started | `1a7f653` |
| 2026-11-13T18:03:05Z | c76410865c8e | end | D01 | STD | part | - | 319/319 | completed | `1a7f653` |
| 2026-11-13T18:03:42Z | 1de7d11d6622 | start | D05 | STD | part | - | 0/196 | started | `1a7f653` |
| 2026-11-13T18:04:01Z | f7e8e1381397 | end | D03 | STD | part | - | 269/269 | completed | `1a7f653` |
| 2026-11-13T18:04:04Z | af21b3881e8f | end | D02 | STD | part | - | 304/304 | completed | `1a7f653` |
| 2026-11-13T18:04:37Z | e8a0c5b1ce26 | start | D05 | STD | part | - | 0/196 | started | `1a7f653` |
| 2026-11-13T18:04:39Z | 0dcc997bd605 | start | D05 | STD | part | - | 0/196 | started | `1a7f653` |
| 2026-11-13T18:05:17Z | 61d5009c9554 | end | D01 | STD | part | - | 319/319 | completed | `1a7f653` |
| 2026-11-13T18:05:57Z | 9b2770e12a2d | start | D05 | STD | part | - | 0/196 | started | `1a7f653` |
| 2026-11-13T18:08:23Z | 855265c68c52 | end | D03 | STD | part | - | 269/269 | completed | `1a7f653` |
| 2026-11-13T18:08:56Z | 238f585094fa | start | D05 | STD | part | - | 0/196 | started | `1a7f653` |
| 2026-11-13T18:09:12Z | 54a4fd54ad9a | end | D03 | STD | part | - | 269/269 | completed | `1a7f653` |
| 2026-11-13T18:09:56Z | ebc30a66635e | start | D05 | STD | part | - | 0/196 | started | `1a7f653` |
| 2026-11-13T18:10:20Z | 201519567f65 | end | D03 | STD | part | - | 269/269 | completed | `1a7f653` |
| 2026-11-13T18:11:02Z | e8320298f54d | start | D05 | STD | part | - | 0/196 | started | `1a7f653` |
| 2026-11-13T18:18:01Z | 350ff329a7d9 | end | D03 | STD | part | - | 269/269 | completed | `1a7f653` |
| 2026-11-13T18:18:32Z | b7c414693607 | start | D05 | STD | part | - | 0/196 | started | `1a7f653` |
| 2026-11-13T18:25:33Z | a1c0bb9d106a | end | D01 | STD | part | - | 319/319 | completed | `1a7f653` |
| 2026-11-13T18:26:12Z | 8a6199b5c21b | start | D05 | STD | part | - | 0/196 | started | `1a7f653` |
| 2026-11-13T18:26:31Z | b05b109f9737 | end | D02 | STD | part | - | 304/304 | completed | `1a7f653` |
| 2026-11-13T18:27:10Z | 3010a31c965d | start | D05 | STD | part | - | 0/196 | started | `1a7f653` |
| 2026-11-13T18:32:08Z | 5c068128ae4b | end | D04 | STD | part | - | 203/203 | completed | `1a7f653` |
| 2026-11-13T18:32:44Z | a6d79a0dec69 | start | D05 | STD | part | - | 0/28 | started | `1a7f653` |
| 2026-11-13T18:33:25Z | 4b8ff511ff6a | end | D04 | STD | part | - | 203/203 | completed | `1a7f653` |
| 2026-11-13T18:34:01Z | abc81f62547c | start | D06 | STD | part | - | 0/613 | started | `1a7f653` |
| 2026-11-13T18:35:20Z | 23caa5554bd9 | end | D04 | STD | part | - | 203/203 | completed | `1a7f653` |
| 2026-11-13T18:35:25Z | 645415e474ac | end | D04 | STD | part | - | 203/203 | completed | `1a7f653` |
| 2026-11-13T18:35:58Z | dce77358dc80 | end | D04 | STD | part | - | 203/203 | completed | `1a7f653` |
| 2026-11-13T18:36:02Z | b322c44887f4 | start | D06 | STD | part | - | 0/613 | started | `1a7f653` |
| 2026-11-13T18:36:07Z | 687e984cda75 | start | D06 | STD | part | - | 0/613 | started | `1a7f653` |
| 2026-11-13T18:36:32Z | 3df3f4effa15 | start | D06 | STD | part | - | 0/149 | started | `1a7f653` |
| 2026-11-13T18:38:19Z | e8a0c5b1ce26 | end | D05 | STD | part | - | 196/196 | completed | `1a7f653` |
| 2026-11-13T18:38:51Z | 5e8dc204e0d0 | start | D07a | STD | part | - | 0/399 | started | `1a7f653` |
| 2026-11-13T18:40:22Z | a6d79a0dec69 | end | D05 | STD | part | - | 28/28 | completed | `1a7f653` |
| 2026-11-13T18:40:50Z | c9c9277902d8 | end | D04 | STD | part | - | 203/203 | completed | `1a7f653` |
| 2026-11-13T18:41:02Z | 9c01add5874c | start | D07a | STD | part | - | 0/399 | started | `1a7f653` |
| 2026-11-13T18:41:19Z | a541807516ef | end | D04 | STD | part | - | 161/161 | completed | `1a7f653` |
| 2026-11-13T18:41:29Z | 5fd049856fb6 | start | D07a | STD | part | - | 0/399 | started | `1a7f653` |
| 2026-11-13T18:42:27Z | a624cbd90818 | start | D07a | STD | part | - | 0/399 | started | `1a7f653` |
| 2026-11-13T18:42:54Z | 1de7d11d6622 | end | D05 | STD | part | - | 196/196 | completed | `1a7f653` |
| 2026-11-13T18:43:14Z | 089f7a32192f | end | D04 | STD | part | - | 203/203 | completed | `1a7f653` |
| 2026-11-13T18:43:50Z | a87ef58dd3ce | start | D07a | STD | part | - | 0/392 | started | `1a7f653` |
| 2026-11-13T18:43:58Z | f9f6b1401b45 | start | D07b | STD | part | - | 0/369 | started | `1a7f653` |
| 2026-11-13T18:44:19Z | 238f585094fa | end | D05 | STD | part | - | 196/196 | completed | `1a7f653` |
| 2026-11-13T18:45:02Z | 5dfa9d8b1be4 | start | D07b | STD | part | - | 0/369 | started | `1a7f653` |
| 2026-11-13T18:47:15Z | 89acd1178484 | end | D04 | STD | part | - | 203/203 | completed | `1a7f653` |
| 2026-11-13T18:48:04Z | 1125470094ae | start | D07b | STD | part | - | 0/369 | started | `1a7f653` |
| 2026-11-13T18:49:35Z | 0dcc997bd605 | end | D05 | STD | part | - | 196/196 | completed | `1a7f653` |
| 2026-11-13T18:50:15Z | f5e134df737b | start | D07b | STD | part | - | 0/369 | started | `1a7f653` |
| 2026-11-13T18:51:27Z | 9b2770e12a2d | end | D05 | STD | part | - | 196/196 | completed | `1a7f653` |
| 2026-11-13T18:51:57Z | b7c414693607 | end | D05 | STD | part | - | 196/196 | completed | `1a7f653` |
| 2026-11-13T18:52:13Z | 89887609e172 | start | D07b | STD | part | - | 0/369 | started | `1a7f653` |
| 2026-11-13T18:52:34Z | 77442bd2d9ae | start | D07b | STD | part | - | 0/143 | started | `1a7f653` |
| 2026-11-13T18:55:07Z | e8320298f54d | end | D05 | STD | part | - | 196/196 | completed | `1a7f653` |
| 2026-11-13T18:55:52Z | 9ff41877a639 | start | D08 | STD | part | - | 0/344 | started | `1a7f653` |
| 2026-11-13T18:57:01Z | ebc30a66635e | end | D05 | STD | part | - | 196/196 | completed | `1a7f653` |
| 2026-11-13T18:57:32Z | 9542d45395fa | start | D08 | STD | part | - | 0/344 | started | `1a7f653` |
| 2026-11-13T18:58:57Z | b99fa781db02 | end | D04 | STD | part | - | 203/203 | completed | `1a7f653` |
| 2026-11-13T18:59:43Z | a42d01f02b4b | start | D08 | STD | part | - | 0/344 | started | `1a7f653` |
| 2026-11-13T19:05:05Z | 3df3f4effa15 | end | D06 | STD | part | - | 149/149 | completed | `1a7f653` |
| 2026-11-13T19:05:42Z | 966c27b09155 | start | D08 | STD | part | - | 0/344 | started | `1a7f653` |
| 2026-11-13T19:06:53Z | 3010a31c965d | end | D05 | STD | part | - | 196/196 | completed | `1a7f653` |
| 2026-11-13T19:07:35Z | 0a3f2799f550 | start | D08 | STD | part | - | 0/344 | started | `1a7f653` |
| 2026-11-13T19:12:17Z | 8a6199b5c21b | end | D05 | STD | part | - | 196/196 | completed | `1a7f653` |
| 2026-11-13T19:13:01Z | 481a027b01e2 | start | D08 | STD | part | - | 0/268 | started | `1a7f653` |
| 2026-11-13T19:30:22Z | 77442bd2d9ae | end | D07b | STD | part | - | 143/143 | completed | `1a7f653` |
| 2026-11-13T19:31:03Z | 2e0122723139 | start | D09a | STD | part | - | 0/581 | started | `1a7f653` |
| 2026-11-13T19:46:04Z | 5e8dc204e0d0 | end | D07a | STD | part | - | 399/399 | completed | `1a7f653` |
| 2026-11-13T19:47:02Z | 31802aace9b8 | start | D09a | STD | part | - | 0/581 | started | `1a7f653` |
| 2026-11-13T19:54:31Z | f9f6b1401b45 | end | D07b | STD | part | - | 369/369 | completed | `1a7f653` |
| 2026-11-13T19:55:12Z | 969d033c3f45 | start | D09a | STD | part | - | 0/581 | started | `1a7f653` |
| 2026-11-13T20:04:15Z | 1125470094ae | end | D07b | STD | part | - | 369/369 | completed | `1a7f653` |
| 2026-11-13T20:04:58Z | 7d9af6a49929 | start | D09a | STD | part | - | 0/245 | started | `1a7f653` |
| 2026-11-13T20:05:27Z | a624cbd90818 | end | D07a | STD | part | - | 399/399 | completed | `1a7f653` |
| 2026-11-13T20:05:34Z | 5dfa9d8b1be4 | end | D07b | STD | part | - | 369/369 | completed | `1a7f653` |
| 2026-11-13T20:05:58Z | d9f179803438 | start | D09b | STD | part | - | 0/115 | started | `1a7f653` |
| 2026-11-13T20:06:15Z | 4e58fd46a32e | start | D09b | STD | part | - | 0/115 | started | `1a7f653` |
| 2026-11-13T20:08:38Z | f5e134df737b | end | D07b | STD | part | - | 369/369 | completed | `1a7f653` |
| 2026-11-13T20:09:15Z | e84307c8a217 | start | D09b | STD | part | - | 0/115 | started | `1a7f653` |
| 2026-11-13T20:14:19Z | 5fd049856fb6 | end | D07a | STD | part | - | 399/399 | completed | `1a7f653` |
| 2026-11-13T20:15:04Z | 1adef8558038 | start | D09b | STD | part | - | 0/115 | started | `1a7f653` |
| 2026-11-13T20:16:04Z | 9c01add5874c | end | D07a | STD | part | - | 399/399 | completed | `1a7f653` |
| 2026-11-13T20:16:13Z | a87ef58dd3ce | end | D07a | STD | part | - | 392/392 | completed | `1a7f653` |
| 2026-11-13T20:16:44Z | 2ff5dd818148 | start | D09b | STD | part | - | 0/115 | started | `1a7f653` |
| 2026-11-13T20:16:51Z | 5cd1f1a2c627 | start | D09b | STD | part | - | 0/115 | started | `1a7f653` |
| 2026-11-13T20:24:05Z | 89887609e172 | end | D07b | STD | part | - | 369/369 | completed | `1a7f653` |
| 2026-11-13T20:24:46Z | 05c75b1b1343 | start | D09b | STD | part | - | 0/115 | started | `1a7f653` |
| 2026-11-13T20:33:36Z | abc81f62547c | end | D06 | STD | part | - | 613/613 | completed | `1a7f653` |
| 2026-11-13T20:34:11Z | 5c6ffe4c9e53 | start | D09b | STD | part | - | 0/115 | started | `1a7f653` |
| 2026-11-13T20:40:18Z | b322c44887f4 | end | D06 | STD | part | - | 613/613 | completed | `1a7f653` |
| 2026-11-13T20:40:59Z | dcf1fca357cb | start | D09b | STD | part | - | 0/115 | started | `1a7f653` |
| 2026-11-13T20:50:01Z | 9542d45395fa | end | D08 | STD | part | - | 344/344 | completed | `1a7f653` |
| 2026-11-13T20:50:45Z | 3528691513c3 | start | D09b | STD | part | - | 0/115 | started | `1a7f653` |
| 2026-11-13T20:56:02Z | 687e984cda75 | end | D06 | STD | part | - | 613/613 | completed | `1a7f653` |
| 2026-11-13T20:56:33Z | 944bea343154 | start | D09b | STD | part | - | 0/115 | started | `1a7f653` |
| 2026-11-13T21:03:37Z | 7d9af6a49929 | end | D09a | STD | part | - | 245/245 | completed | `1a7f653` |
| 2026-11-13T21:04:22Z | af4ff8690f43 | start | D09b | STD | part | - | 0/115 | started | `1a7f653` |
| 2026-11-13T21:18:23Z | d9f179803438 | end | D09b | STD | part | - | 115/115 | completed | `1a7f653` |
| 2026-11-13T21:19:05Z | cb9ec46dfd21 | start | D09b | STD | part | - | 0/115 | started | `1a7f653` |
| 2026-11-13T21:20:43Z | e84307c8a217 | end | D09b | STD | part | - | 115/115 | completed | `1a7f653` |
| 2026-11-13T21:21:23Z | cebe57fe727a | start | D09b | STD | part | - | 0/115 | started | `1a7f653` |
| 2026-11-13T21:26:35Z | 9ff41877a639 | end | D08 | STD | part | - | 344/344 | completed | `1a7f653` |
| 2026-11-13T21:27:12Z | 6aa66f94d326 | start | D09b | STD | part | - | 0/115 | started | `1a7f653` |
| 2026-11-13T21:40:37Z | a42d01f02b4b | end | D08 | STD | part | - | 344/344 | completed | `1a7f653` |
| 2026-11-13T21:41:24Z | 2ff5dd818148 | end | D09b | STD | part | - | 115/115 | completed | `1a7f653` |
| 2026-11-13T21:41:25Z | 87e5a2210947 | start | D09b | STD | part | - | 0/115 | started | `1a7f653` |
| 2026-11-13T21:42:08Z | ce9d922fdb18 | start | D09b | STD | part | - | 0/115 | started | `1a7f653` |
| 2026-11-13T21:43:01Z | 0a3f2799f550 | end | D08 | STD | part | - | 344/344 | completed | `1a7f653` |
| 2026-11-13T21:43:42Z | e2df3c8de18a | start | D09b | STD | part | - | 0/33 | started | `1a7f653` |
| 2026-11-13T21:45:17Z | 4e58fd46a32e | end | D09b | STD | part | - | 115/115 | completed | `1a7f653` |
| 2026-11-13T21:45:59Z | 922dd8992dd3 | start | D11 | STD | part | - | 0/109 | started | `1a7f653` |
| 2026-11-13T21:56:24Z | 5cd1f1a2c627 | end | D09b | STD | part | - | 115/115 | completed | `1a7f653` |
| 2026-11-13T21:56:27Z | 1adef8558038 | end | D09b | STD | part | - | 115/115 | completed | `1a7f653` |
| 2026-11-13T21:56:54Z | aa997a467dee | start | D11 | STD | part | - | 0/109 | started | `1a7f653` |
| 2026-11-13T21:56:56Z | 70039b8feae9 | start | D11 | STD | part | - | 0/109 | started | `1a7f653` |
| 2026-11-13T21:58:19Z | 5c6ffe4c9e53 | end | D09b | STD | part | - | 115/115 | completed | `1a7f653` |
| 2026-11-13T21:59:02Z | b50a08fd1f51 | start | D11 | STD | part | - | 0/109 | started | `1a7f653` |
| 2026-11-13T22:05:41Z | 944bea343154 | end | D09b | STD | part | - | 115/115 | completed | `1a7f653` |
| 2026-11-13T22:06:19Z | 671df9e66711 | start | D11 | STD | part | - | 0/109 | started | `1a7f653` |
| 2026-11-13T22:08:45Z | 31802aace9b8 | end | D09a | STD | part | - | 581/581 | completed | `1a7f653` |
| 2026-11-13T22:09:26Z | 1f2e8de130d1 | start | D11 | STD | part | - | 0/109 | started | `1a7f653` |
| 2026-11-13T22:12:00Z | e2df3c8de18a | end | D09b | STD | part | - | 33/33 | completed | `1a7f653` |
| 2026-11-13T22:15:29Z | 969d033c3f45 | end | D09a | STD | part | - | 581/581 | completed | `1a7f653` |
| 2026-11-13T22:15:57Z | 2e0122723139 | end | D09a | STD | part | - | 581/581 | completed | `1a7f653` |
| 2026-11-13T22:15:57Z | dbd280d5b714 | start | D11 | STD | part | - | 0/109 | started | `1a7f653` |
| 2026-11-13T22:16:35Z | b47d16685c3b | start | D11 | STD | part | - | 0/109 | started | `1a7f653` |
| 2026-11-13T22:21:16Z | 93933e0c3e7d | start | D11 | STD | part | - | 0/109 | started | `1a7f653` |
| 2026-11-13T22:24:06Z | 966c27b09155 | end | D08 | STD | part | - | 344/344 | completed | `1a7f653` |
| 2026-11-13T22:24:49Z | 2cef6f942f2b | start | D11 | STD | part | - | 0/109 | started | `1a7f653` |
| 2026-11-13T22:33:38Z | 3528691513c3 | end | D09b | STD | part | - | 115/115 | completed | `1a7f653` |
| 2026-11-13T22:34:17Z | eed63f96642d | start | D11 | STD | part | - | 0/109 | started | `1a7f653` |
| 2026-11-13T22:35:22Z | 05c75b1b1343 | end | D09b | STD | part | - | 115/115 | completed | `1a7f653` |
| 2026-11-13T22:36:05Z | 60637f4c9d2f | start | D11 | STD | part | - | 0/109 | started | `1a7f653` |
| 2026-11-13T22:37:55Z | 481a027b01e2 | end | D08 | STD | part | - | 268/268 | completed | `1a7f653` |
| 2026-11-13T22:38:43Z | cf89a7546b20 | start | D11 | STD | part | - | 0/109 | started | `1a7f653` |
| 2026-11-13T22:43:08Z | dcf1fca357cb | end | D09b | STD | part | - | 115/115 | completed | `1a7f653` |
| 2026-11-13T22:43:48Z | 8e508d522d41 | start | D11 | STD | part | - | 0/109 | started | `1a7f653` |
| 2026-11-13T22:45:48Z | af4ff8690f43 | end | D09b | STD | part | - | 115/115 | completed | `1a7f653` |
| 2026-11-13T22:46:33Z | d7249fc023fb | start | D11 | STD | part | - | 0/109 | started | `1a7f653` |
| 2026-11-13T22:48:45Z | cebe57fe727a | end | D09b | STD | part | - | 115/115 | completed | `1a7f653` |
| 2026-11-13T22:49:16Z | f596e99bde23 | start | D11 | STD | part | - | 0/109 | started | `1a7f653` |
| 2026-11-13T22:53:07Z | 6aa66f94d326 | end | D09b | STD | part | - | 115/115 | completed | `1a7f653` |
| 2026-11-13T22:53:36Z | 984f37cef946 | start | D11 | STD | part | - | 0/109 | started | `1a7f653` |
| 2026-11-13T22:54:32Z | cb9ec46dfd21 | end | D09b | STD | part | - | 115/115 | completed | `1a7f653` |
| 2026-11-13T22:55:12Z | 18a1392ae162 | start | D11 | STD | part | - | 0/109 | started | `1a7f653` |
| 2026-11-13T23:17:27Z | ce9d922fdb18 | end | D09b | STD | part | - | 115/115 | completed | `1a7f653` |
| 2026-11-13T23:18:09Z | cc38a543eee2 | start | D11 | STD | part | - | 0/2 | started | `1a7f653` |
| 2026-11-13T23:23:36Z | cc38a543eee2 | end | D11 | STD | part | - | 2/2 | completed | `1a7f653` |
| 2026-11-13T23:24:19Z | 64bc93e94316 | start | P1 | STD | part | - | 0/404 | started | `1a7f653` |
| 2026-11-13T23:36:01Z | 87e5a2210947 | end | D09b | STD | part | - | 115/115 | completed | `1a7f653` |
| 2026-11-13T23:36:45Z | 70fe687ec1e6 | start | P1 | STD | part | - | 0/404 | started | `1a7f653` |
| 2026-11-13T23:52:24Z | aa997a467dee | end | D11 | STD | part | - | 109/109 | completed | `1a7f653` |
| 2026-11-13T23:53:05Z | 6794cbf110d9 | start | P1 | STD | part | - | 0/404 | started | `1a7f653` |
| 2026-11-13T23:56:46Z | 70039b8feae9 | end | D11 | STD | part | - | 109/109 | completed | `1a7f653` |
| 2026-11-13T23:57:14Z | 88b1c54e6c5f | start | P1 | STD | part | - | 0/404 | started | `1a7f653` |
| 2026-11-14T00:04:43Z | dbd280d5b714 | end | D11 | STD | part | - | 109/109 | completed | `1a7f653` |
| 2026-11-14T00:05:27Z | ded9e0baa555 | start | P1 | STD | part | - | 0/372 | started | `1a7f653` |
| 2026-11-14T00:12:24Z | 922dd8992dd3 | end | D11 | STD | part | - | 109/109 | completed | `1a7f653` |
| 2026-11-14T00:12:58Z | 7e1d37083d57 | start | P2 | STD | part | - | 0/397 | started | `1a7f653` |
| 2026-11-14T00:35:31Z | 1f2e8de130d1 | end | D11 | STD | part | - | 109/109 | completed | `1a7f653` |
| 2026-11-14T00:36:14Z | 8a389abb9e58 | start | P2 | STD | part | - | 0/397 | started | `1a7f653` |
| 2026-11-14T00:38:34Z | b47d16685c3b | end | D11 | STD | part | - | 109/109 | completed | `1a7f653` |
| 2026-11-14T00:39:10Z | 5b1c49ff3af8 | start | P2 | STD | part | - | 0/397 | started | `1a7f653` |
| 2026-11-14T00:39:14Z | b50a08fd1f51 | end | D11 | STD | part | - | 109/109 | completed | `1a7f653` |
| 2026-11-14T00:39:43Z | 6368d62c60fb | start | P2 | STD | part | - | 0/397 | started | `1a7f653` |
| 2026-11-14T00:40:02Z | 93933e0c3e7d | end | D11 | STD | part | - | 109/109 | completed | `1a7f653` |
| 2026-11-14T00:40:37Z | 6185630c43f2 | start | P2 | STD | part | - | 0/397 | started | `1a7f653` |
| 2026-11-14T00:40:41Z | f596e99bde23 | end | D11 | STD | part | - | 109/109 | completed | `1a7f653` |
| 2026-11-14T00:41:23Z | 1215c5fc4e7f | start | P2 | STD | part | - | 0/3 | started | `1a7f653` |
| 2026-11-14T00:42:11Z | 1215c5fc4e7f | end | P2 | STD | part | - | 3/3 | completed | `1a7f653` |
| 2026-11-14T00:42:40Z | 984f37cef946 | end | D11 | STD | part | - | 109/109 | completed | `1a7f653` |
| 2026-11-14T00:42:52Z | 1de41f547953 | start | P3 | STD | part | - | 0/580 | started | `1a7f653` |
| 2026-11-14T00:43:30Z | bd2f8d95f34a | start | P3 | STD | part | - | 0/580 | started | `1a7f653` |
| 2026-11-14T00:53:21Z | cf89a7546b20 | end | D11 | STD | part | - | 109/109 | completed | `1a7f653` |
| 2026-11-14T00:53:56Z | 64bc93e94316 | end | P1 | STD | part | - | 404/404 | completed | `1a7f653` |
| 2026-11-14T00:53:58Z | 42fbcd8e0c5f | start | P3 | STD | part | - | 0/580 | started | `1a7f653` |
| 2026-11-14T00:54:35Z | 0c5e6bac2c21 | start | P3 | STD | part | - | 0/248 | started | `1a7f653` |
| 2026-11-14T01:03:02Z | 88b1c54e6c5f | end | P1 | STD | part | - | 404/404 | completed | `1a7f653` |
| 2026-11-14T01:03:29Z | 60637f4c9d2f | end | D11 | STD | part | - | 109/109 | completed | `1a7f653` |
| 2026-11-14T01:04:06Z | 669e59e1996e | start | P4 | STD | part | - | 0/596 | started | `1a7f653` |
| 2026-11-14T01:04:27Z | 18a1392ae162 | end | D11 | STD | part | - | 109/109 | completed | `1a7f653` |
| 2026-11-14T01:04:42Z | acfc151b7029 | start | P4 | STD | part | - | 0/596 | started | `1a7f653` |
| 2026-11-14T01:05:31Z | c420ae88a3b4 | start | P4 | STD | part | - | 0/596 | started | `1a7f653` |
| 2026-11-14T01:08:55Z | 70fe687ec1e6 | end | P1 | STD | part | - | 404/404 | completed | `1a7f653` |
| 2026-11-14T01:09:57Z | b20ccb00a61b | start | P4 | STD | part | - | 0/200 | started | `1a7f653` |
| 2026-11-14T01:14:33Z | 2cef6f942f2b | end | D11 | STD | part | - | 109/109 | completed | `1a7f653` |
| 2026-11-14T01:15:10Z | 18ddf43ffc61 | start | D01 | LONG | part | - | 0/535 | started | `1a7f653` |
| 2026-11-14T01:18:01Z | d7249fc023fb | end | D11 | STD | part | - | 109/109 | completed | `1a7f653` |
| 2026-11-14T01:18:31Z | 697e4222464b | start | D01 | LONG | part | - | 0/535 | started | `1a7f653` |
| 2026-11-14T01:19:54Z | 7e1d37083d57 | end | P2 | STD | part | - | 397/397 | completed | `1a7f653` |
| 2026-11-14T01:20:36Z | 99f138484a85 | start | D01 | LONG | part | - | 0/535 | started | `1a7f653` |
| 2026-11-14T01:21:07Z | 6794cbf110d9 | end | P1 | STD | part | - | 404/404 | completed | `1a7f653` |
| 2026-11-14T01:21:44Z | 8b422fd4ad46 | start | D01 | LONG | part | - | 0/389 | started | `1a7f653` |
| 2026-11-14T01:30:46Z | ded9e0baa555 | end | P1 | STD | part | - | 372/372 | completed | `1a7f653` |
| 2026-11-14T01:31:29Z | 62085230e081 | start | D02 | LONG | part | - | 0/515 | started | `1a7f653` |
| 2026-11-14T01:35:53Z | eed63f96642d | end | D11 | STD | part | - | 109/109 | completed | `1a7f653` |
| 2026-11-14T01:36:34Z | 5b5fd5a07696 | start | D02 | LONG | part | - | 0/515 | started | `1a7f653` |
| 2026-11-14T01:36:52Z | 671df9e66711 | end | D11 | STD | part | - | 109/109 | completed | `1a7f653` |
| 2026-11-14T01:37:32Z | 95beb02bf387 | start | D02 | LONG | part | - | 0/515 | started | `1a7f653` |
| 2026-11-14T01:46:34Z | b20ccb00a61b | end | P4 | STD | part | - | 200/200 | completed | `1a7f653` |
| 2026-11-14T01:47:07Z | 5a24c2fda4e7 | start | D02 | LONG | part | - | 0/449 | started | `1a7f653` |
| 2026-11-14T01:48:55Z | 6368d62c60fb | end | P2 | STD | part | - | 397/397 | completed | `1a7f653` |
| 2026-11-14T01:49:28Z | efbfb523d710 | start | D01h | STD | part | - | 0/141 | started | `1a7f653` |
| 2026-11-14T02:00:21Z | 5b1c49ff3af8 | end | P2 | STD | part | - | 397/397 | completed | `1a7f653` |
| 2026-11-14T02:00:38Z | 6185630c43f2 | end | P2 | STD | part | - | 397/397 | completed | `1a7f653` |
| 2026-11-14T02:00:58Z | d7e3495f36c1 | start | D01h | STD | part | - | 0/141 | started | `1a7f653` |
| 2026-11-14T02:01:10Z | 8910499dec43 | start | D01h | STD | part | - | 0/112 | started | `1a7f653` |
| 2026-11-14T02:02:53Z | 8e508d522d41 | end | D11 | STD | part | - | 109/109 | completed | `1a7f653` |
| 2026-11-14T02:03:30Z | 17e7d620e1ee | start | D02h | STD | part | - | 0/157 | started | `1a7f653` |
| 2026-11-14T02:12:07Z | 0c5e6bac2c21 | end | P3 | STD | part | - | 248/248 | completed | `1a7f653` |
| 2026-11-14T02:12:52Z | 36365da911ae | start | D02h | STD | part | - | 0/157 | started | `1a7f653` |
| 2026-11-14T02:14:46Z | 8a389abb9e58 | end | P2 | STD | part | - | 397/397 | completed | `1a7f653` |
| 2026-11-14T02:15:32Z | ed7986eb17e7 | start | D02h | STD | part | - | 0/80 | started | `1a7f653` |
| 2026-11-14T02:44:25Z | 8b422fd4ad46 | end | D01 | LONG | part | - | 389/389 | completed | `1a7f653` |
| 2026-11-14T02:46:32Z | bd2f8d95f34a | end | P3 | STD | part | - | 580/580 | completed | `1a7f653` |
| 2026-11-14T02:47:15Z | 4e78696d8139 | start | D03h | STD | part | - | 0/134 | started | `1a7f653` |
| 2026-11-14T02:52:33Z | 42fbcd8e0c5f | end | P3 | STD | part | - | 580/580 | completed | `1a7f653` |
| 2026-11-14T02:53:06Z | 93358c5296ec | start | D03h | STD | part | - | 0/134 | started | `1a7f653` |
| 2026-11-14T02:53:39Z | 9e37c5ab97fd | start | D03h | STD | part | - | 0/126 | started | `1a7f653` |
| 2026-11-14T02:55:56Z | 697e4222464b | end | D01 | LONG | part | - | 535/535 | completed | `1a7f653` |
| 2026-11-14T02:56:56Z | b9b11ad0587d | start | D04h | STD | part | - | 0/198 | started | `1a7f653` |
| 2026-11-14T03:06:59Z | 669e59e1996e | end | P4 | STD | part | - | 596/596 | completed | `1a7f653` |
| 2026-11-14T03:07:28Z | 5a24c2fda4e7 | end | D02 | LONG | part | - | 449/449 | completed | `1a7f653` |
| 2026-11-14T03:07:37Z | 31177aec17b6 | start | D04h | STD | part | - | 0/196 | started | `1a7f653` |
| 2026-11-14T03:07:39Z | 18ddf43ffc61 | end | D01 | LONG | part | - | 535/535 | completed | `1a7f653` |
| 2026-11-14T03:08:08Z | d7bbd2af02be | start | D05h | STD | part | - | 0/140 | started | `1a7f653` |
| 2026-11-14T03:08:21Z | 957288cf0acb | start | D05h | STD | part | - | 0/140 | started | `1a7f653` |
| 2026-11-14T03:09:48Z | 1de41f547953 | end | P3 | STD | part | - | 580/580 | completed | `1a7f653` |
| 2026-11-14T03:10:25Z | ed0c1a3742a8 | start | D05h | STD | part | - | 0/114 | started | `1a7f653` |
| 2026-11-14T03:30:38Z | acfc151b7029 | end | P4 | STD | part | - | 596/596 | completed | `1a7f653` |
| 2026-11-14T03:30:42Z | 99f138484a85 | end | D01 | LONG | part | - | 535/535 | completed | `1a7f653` |
| 2026-11-14T03:31:22Z | 9a0aea1b7f90 | start | D06h | STD | part | - | 0/163 | started | `1a7f653` |
| 2026-11-14T03:31:41Z | bc6881fb8054 | start | D06h | STD | part | - | 0/163 | started | `1a7f653` |
| 2026-11-14T03:33:16Z | c420ae88a3b4 | end | P4 | STD | part | - | 596/596 | completed | `1a7f653` |
| 2026-11-14T03:36:58Z | 8910499dec43 | end | D01h | STD | part | - | 112/112 | completed | `1a7f653` |
| 2026-11-14T03:37:43Z | 2690befa98ac | start | D06h | STD | part | - | 0/68 | started | `1a7f653` |
| 2026-11-14T03:43:42Z | 8c10bd566c4a | start | D07ah | STD | part | - | 0/134 | started | `1a7f653` |
| 2026-11-14T03:44:01Z | 5b5fd5a07696 | end | D02 | LONG | part | - | 515/515 | completed | `1a7f653` |
| 2026-11-14T03:45:02Z | ae36d7b74f87 | start | D07ah | STD | part | - | 0/134 | started | `1a7f653` |
| 2026-11-14T03:46:31Z | 62085230e081 | end | D02 | LONG | part | - | 515/515 | completed | `1a7f653` |
| 2026-11-14T03:47:05Z | 4da549e98d40 | start | D07ah | STD | part | - | 0/126 | started | `1a7f653` |
| 2026-11-14T03:49:22Z | 95beb02bf387 | end | D02 | LONG | part | - | 515/515 | completed | `1a7f653` |
| 2026-11-14T03:50:00Z | 902d054f0af7 | start | D07bh | STD | part | - | 0/167 | started | `1a7f653` |
| 2026-11-14T03:55:24Z | ed7986eb17e7 | end | D02h | STD | part | - | 80/80 | completed | `1a7f653` |
| 2026-11-14T03:56:09Z | 9c7a48a10edf | start | D07bh | STD | part | - | 0/167 | started | `1a7f653` |
| 2026-11-14T04:30:38Z | efbfb523d710 | end | D01h | STD | part | - | 141/141 | completed | `1a7f653` |
| 2026-11-14T04:31:20Z | a2a3a5cf71aa | start | D07bh | STD | part | - | 0/60 | started | `1a7f653` |
| 2026-11-14T04:31:39Z | d7e3495f36c1 | end | D01h | STD | part | - | 141/141 | completed | `1a7f653` |
| 2026-11-14T04:32:13Z | 28f94831bdde | start | D08h | STD | part | - | 0/68 | started | `1a7f653` |
| 2026-11-14T04:55:02Z | 17e7d620e1ee | end | D02h | STD | part | - | 157/157 | completed | `1a7f653` |
| 2026-11-14T04:55:38Z | 94595d6b623d | start | D08h | STD | part | - | 0/68 | started | `1a7f653` |
| 2026-11-14T05:08:53Z | 36365da911ae | end | D02h | STD | part | - | 157/157 | completed | `1a7f653` |
| 2026-11-14T05:09:28Z | 4d716cca258b | start | D08h | STD | part | - | 0/68 | started | `1a7f653` |
| 2026-11-14T05:18:14Z | 2690befa98ac | end | D06h | STD | part | - | 68/68 | completed | `1a7f653` |
| 2026-11-14T05:18:48Z | cc4942096f91 | start | D08h | STD | part | - | 0/68 | started | `1a7f653` |
| 2026-11-14T05:22:03Z | ed0c1a3742a8 | end | D05h | STD | part | - | 114/114 | completed | `1a7f653` |
| 2026-11-14T05:22:39Z | 9d256fff81a8 | start | D08h | STD | part | - | 0/68 | started | `1a7f653` |
| 2026-11-14T05:40:14Z | 4e78696d8139 | end | D03h | STD | part | - | 134/134 | completed | `1a7f653` |
| 2026-11-14T05:40:57Z | 504e335378cf | start | D08h | STD | part | - | 0/54 | started | `1a7f653` |
| 2026-11-14T05:45:16Z | a2a3a5cf71aa | end | D07bh | STD | part | - | 60/60 | completed | `1a7f653` |
| 2026-11-14T05:45:56Z | 1a4ef5a5806c | start | D01 | HB | part | - | 0/47 | started | `1a7f653` |
| 2026-11-14T05:57:17Z | 8c10bd566c4a | end | D07ah | STD | part | - | 134/134 | completed | `1a7f653` |
| 2026-11-14T05:57:56Z | a571a233a536 | start | D01 | HB | part | - | 0/47 | started | `1a7f653` |
| 2026-11-14T06:04:23Z | 93358c5296ec | end | D03h | STD | part | - | 134/134 | completed | `1a7f653` |
| 2026-11-14T06:04:58Z | ed58911cd376 | start | D01 | HB | part | - | 0/47 | started | `1a7f653` |
| 2026-11-14T06:14:06Z | 957288cf0acb | end | D05h | STD | part | - | 140/140 | completed | `1a7f653` |
| 2026-11-14T06:15:38Z | d7bbd2af02be | end | D05h | STD | part | - | 140/140 | completed | `1a7f653` |
| 2026-11-14T06:16:11Z | f2d816874e63 | start | D01 | HB | part | - | 0/47 | started | `1a7f653` |
| 2026-11-14T06:17:12Z | 4da549e98d40 | end | D07ah | STD | part | - | 126/126 | completed | `1a7f653` |
| 2026-11-14T06:17:44Z | 396217086834 | start | D01 | HB | part | - | 0/47 | started | `1a7f653` |
| 2026-11-14T06:29:39Z | 99b087ba5cb8 | start | D01 | HB | part | - | 0/47 | started | `1a7f653` |
| 2026-11-14T06:29:43Z | 9e37c5ab97fd | end | D03h | STD | part | - | 126/126 | completed | `1a7f653` |
| 2026-11-14T06:30:34Z | e280d899586a | start | D01 | HB | part | - | 0/47 | started | `1a7f653` |
| 2026-11-14T06:54:22Z | ae36d7b74f87 | end | D07ah | STD | part | - | 134/134 | completed | `1a7f653` |
| 2026-11-14T06:55:10Z | 7e50f84dd5c3 | start | D01 | HB | part | - | 0/47 | started | `1a7f653` |
| 2026-11-14T07:00:29Z | 28f94831bdde | end | D08h | STD | part | - | 68/68 | completed | `1a7f653` |
| 2026-11-14T07:00:58Z | 14b55d1ed6fa | start | D01 | HB | part | - | 0/12 | started | `1a7f653` |
| 2026-11-14T07:02:27Z | bc6881fb8054 | end | D06h | STD | part | - | 163/163 | completed | `1a7f653` |
| 2026-11-14T07:03:17Z | a3cd7dd50096 | start | D02 | HB | part | - | 0/42 | started | `1a7f653` |
| 2026-11-14T07:04:59Z | 902d054f0af7 | end | D07bh | STD | part | - | 167/167 | completed | `1a7f653` |
| 2026-11-14T07:05:40Z | 1a8b2d66e044 | start | D02 | HB | part | - | 0/42 | started | `1a7f653` |
| 2026-11-14T07:06:59Z | 9a0aea1b7f90 | end | D06h | STD | part | - | 163/163 | completed | `1a7f653` |
| 2026-11-14T07:07:33Z | db166d581256 | start | D02 | HB | part | - | 0/42 | started | `1a7f653` |
| 2026-11-14T07:09:09Z | 31177aec17b6 | end | D04h | STD | part | - | 196/196 | completed | `1a7f653` |
| 2026-11-14T07:09:50Z | ce60949e23ad | start | D02 | HB | part | - | 0/42 | started | `1a7f653` |
| 2026-11-14T07:23:59Z | 14b55d1ed6fa | end | D01 | HB | part | - | 12/12 | completed | `1a7f653` |
| 2026-11-14T07:24:41Z | cd24b74b4477 | start | D02 | HB | part | - | 0/42 | started | `1a7f653` |
| 2026-11-14T07:25:07Z | 94595d6b623d | end | D08h | STD | part | - | 68/68 | completed | `1a7f653` |
| 2026-11-14T07:25:42Z | 3afb1c2f28db | start | D02 | HB | part | - | 0/42 | started | `1a7f653` |
| 2026-11-14T07:32:47Z | cc4942096f91 | end | D08h | STD | part | - | 68/68 | completed | `1a7f653` |
| 2026-11-14T07:33:31Z | 09249152dece | start | D02 | HB | part | - | 0/42 | started | `1a7f653` |
| 2026-11-14T07:34:50Z | 4d716cca258b | end | D08h | STD | part | - | 68/68 | completed | `1a7f653` |
| 2026-11-14T07:35:27Z | 6bdb4aeee10f | start | D02 | HB | part | - | 0/42 | started | `1a7f653` |
| 2026-11-14T07:47:04Z | 396217086834 | end | D01 | HB | part | - | 47/47 | completed | `1a7f653` |
| 2026-11-14T07:47:40Z | b9b11ad0587d | end | D04h | STD | part | - | 166/198 | interrupted | `1a7f653` |
| 2026-11-14T07:47:45Z | 6cdb2efc43af | start | D02 | HB | part | - | 0/42 | started | `1a7f653` |
| 2026-11-14T07:48:13Z | 47369db98e1e | start | D02 | HB | part | - | 0/10 | started | `1a7f653` |
| 2026-11-14T07:56:38Z | a571a233a536 | end | D01 | HB | part | - | 47/47 | completed | `1a7f653` |
| 2026-11-14T07:57:08Z | 3c8fa9e4ea6b | start | D05 | HB | part | - | 0/35 | started | `1a7f653` |
| 2026-11-14T07:58:15Z | 504e335378cf | end | D08h | STD | part | - | 54/54 | completed | `1a7f653` |
| 2026-11-14T07:58:56Z | ffe69e869c0a | start | D05 | HB | part | - | 0/35 | started | `1a7f653` |
| 2026-11-14T07:59:12Z | 9c7a48a10edf | end | D07bh | STD | part | - | 167/167 | completed | `1a7f653` |
| 2026-11-14T08:00:00Z | 400dca1a29c3 | start | D05 | HB | part | - | 0/35 | started | `1a7f653` |
| 2026-11-14T08:15:03Z | 47369db98e1e | end | D02 | HB | part | - | 10/10 | completed | `1a7f653` |
| 2026-11-14T08:15:33Z | abba831b4db9 | start | D05 | HB | part | - | 0/35 | started | `1a7f653` |
| 2026-11-14T08:17:50Z | e280d899586a | end | D01 | HB | part | - | 47/47 | completed | `1a7f653` |
| 2026-11-14T08:18:25Z | 57ac9a36882f | start | D05 | HB | part | - | 0/35 | started | `1a7f653` |
| 2026-11-14T08:18:30Z | 99b087ba5cb8 | end | D01 | HB | part | - | 47/47 | completed | `1a7f653` |
| 2026-11-14T08:19:18Z | e3a68cce4ad0 | start | D05 | HB | part | - | 0/35 | started | `1a7f653` |
| 2026-11-14T08:21:44Z | 9d256fff81a8 | end | D08h | STD | part | - | 68/68 | completed | `1a7f653` |
| 2026-11-14T08:22:26Z | 16a59d9279db | start | D05 | HB | part | - | 0/35 | started | `1a7f653` |
| 2026-11-14T08:29:49Z | f2d816874e63 | end | D01 | HB | part | - | 47/47 | completed | `1a7f653` |
| 2026-11-14T08:30:24Z | 13f92b9d1076 | start | D05 | HB | part | - | 0/35 | started | `1a7f653` |
| 2026-11-14T08:34:36Z | 1a4ef5a5806c | end | D01 | HB | part | - | 47/47 | completed | `1a7f653` |
| 2026-11-14T08:35:18Z | 20985e5f658b | start | D05 | HB | part | - | 0/35 | started | `1a7f653` |
| 2026-11-14T08:40:15Z | ed58911cd376 | end | D01 | HB | part | - | 47/47 | completed | `1a7f653` |
| 2026-11-14T08:40:52Z | 5d54597528cf | start | D05 | HB | part | - | 0/35 | started | `1a7f653` |
| 2026-11-14T08:48:34Z | db166d581256 | end | D02 | HB | part | - | 42/42 | completed | `1a7f653` |
| 2026-11-14T08:49:08Z | 6efe69b3cffa | start | D05 | HB | part | - | 0/35 | started | `1a7f653` |
| 2026-11-14T09:09:08Z | 3c8fa9e4ea6b | end | D05 | HB | part | - | 35/35 | completed | `1a7f653` |
| 2026-11-14T09:09:48Z | b3be2c90a1d3 | start | D05 | HB | part | - | 0/3 | started | `1a7f653` |
| 2026-11-14T09:21:50Z | b3be2c90a1d3 | end | D05 | HB | part | - | 3/3 | completed | `1a7f653` |
| 2026-11-14T09:22:38Z | 18783ad260dc | start | D08 | HB | part | - | 0/20 | started | `1a7f653` |
| 2026-11-14T09:25:46Z | cd24b74b4477 | end | D02 | HB | part | - | 42/42 | completed | `1a7f653` |
| 2026-11-14T09:26:22Z | 7d6d09de21f5 | start | D08 | HB | part | - | 0/20 | started | `1a7f653` |
| 2026-11-14T09:26:27Z | 09249152dece | end | D02 | HB | part | - | 42/42 | completed | `1a7f653` |
| 2026-11-14T09:27:04Z | abf09290cfbf | start | D08 | HB | part | - | 0/20 | started | `1a7f653` |
| 2026-11-14T09:28:04Z | 6cdb2efc43af | end | D02 | HB | part | - | 42/42 | completed | `1a7f653` |
| 2026-11-14T09:28:43Z | 1a8b2d66e044 | end | D02 | HB | part | - | 42/42 | completed | `1a7f653` |
| 2026-11-14T09:28:49Z | b767179d701c | start | D08 | HB | part | - | 0/20 | started | `1a7f653` |
| 2026-11-14T09:29:22Z | a3cd7dd50096 | end | D02 | HB | part | - | 42/42 | completed | `1a7f653` |
| 2026-11-14T09:29:23Z | ea48515c242f | start | D08 | HB | part | - | 0/20 | started | `1a7f653` |
| 2026-11-14T09:29:51Z | 0632c631e723 | start | D08 | HB | part | - | 0/20 | started | `1a7f653` |
| 2026-11-14T09:31:05Z | abba831b4db9 | end | D05 | HB | part | - | 35/35 | completed | `1a7f653` |
| 2026-11-14T09:31:19Z | 7e50f84dd5c3 | end | D01 | HB | part | - | 47/47 | completed | `1a7f653` |
| 2026-11-14T09:31:40Z | f9a0c51d5806 | start | D08 | HB | part | - | 0/20 | started | `1a7f653` |
| 2026-11-14T09:31:53Z | c0c5f0aa9717 | start | D08 | HB | part | - | 0/20 | started | `1a7f653` |
| 2026-11-14T09:37:26Z | ce60949e23ad | end | D02 | HB | part | - | 42/42 | completed | `1a7f653` |
| 2026-11-14T09:38:01Z | a4bd645b2f93 | start | D08 | HB | part | - | 0/20 | started | `1a7f653` |
| 2026-11-14T09:48:37Z | 3afb1c2f28db | end | D02 | HB | part | - | 42/42 | completed | `1a7f653` |
| 2026-11-14T09:49:13Z | 32bcc9168101 | start | D08 | HB | part | - | 0/20 | started | `1a7f653` |
| 2026-11-14T09:58:32Z | 6bdb4aeee10f | end | D02 | HB | part | - | 42/42 | completed | `1a7f653` |
| 2026-11-14T09:59:15Z | 74f3269f79a2 | start | D08 | HB | part | - | 0/20 | started | `1a7f653` |
| 2026-11-14T10:06:10Z | 6efe69b3cffa | end | D05 | HB | part | - | 35/35 | completed | `1a7f653` |
| 2026-11-14T10:06:50Z | 240ba88f78e6 | start | D08 | HB | part | - | 0/20 | started | `1a7f653` |
| 2026-11-14T10:07:45Z | ffe69e869c0a | end | D05 | HB | part | - | 35/35 | completed | `1a7f653` |
| 2026-11-14T10:08:19Z | 35f4ef6bf335 | start | D08 | HB | part | - | 0/20 | started | `1a7f653` |
| 2026-11-14T10:13:21Z | 5d54597528cf | end | D05 | HB | part | - | 35/35 | completed | `1a7f653` |
| 2026-11-14T10:14:02Z | 7c176fe54161 | start | D08 | HB | part | - | 0/20 | started | `1a7f653` |
| 2026-11-14T10:16:33Z | 400dca1a29c3 | end | D05 | HB | part | - | 35/35 | completed | `1a7f653` |
| 2026-11-14T10:17:05Z | f0e74e085b5b | start | D08 | HB | part | - | 0/20 | started | `1a7f653` |
| 2026-11-14T10:31:58Z | 16a59d9279db | end | D05 | HB | part | - | 35/35 | completed | `1a7f653` |
| 2026-11-14T10:32:40Z | 5b5acad6405d | start | D08 | HB | part | - | 0/20 | started | `1a7f653` |
| 2026-11-14T10:34:01Z | 57ac9a36882f | end | D05 | HB | part | - | 35/35 | completed | `1a7f653` |
| 2026-11-14T10:34:39Z | e34f5d1b83e1 | start | D08 | HB | part | - | 0/20 | started | `1a7f653` |
| 2026-11-14T10:35:15Z | e3a68cce4ad0 | end | D05 | HB | part | - | 35/35 | completed | `1a7f653` |
| 2026-11-14T10:35:56Z | 8391152da387 | start | D08 | HB | part | - | 0/20 | started | `1a7f653` |
| 2026-11-14T10:39:28Z | 13f92b9d1076 | end | D05 | HB | part | - | 35/35 | completed | `1a7f653` |
| 2026-11-14T10:40:08Z | d03b898defe4 | start | D08 | HB | part | - | 0/20 | started | `1a7f653` |
| 2026-11-14T10:48:14Z | 7d6d09de21f5 | end | D08 | HB | part | - | 20/20 | completed | `1a7f653` |
| 2026-11-14T10:48:55Z | 4c9261206758 | start | D08 | HB | part | - | 0/8 | started | `1a7f653` |
| 2026-11-14T10:49:11Z | 20985e5f658b | end | D05 | HB | part | - | 35/35 | completed | `1a7f653` |
| 2026-11-14T10:49:55Z | a123844e5e2d | start | D10 | HB | part | - | 0/30 | started | `1a7f653` |
| 2026-11-14T10:51:42Z | 0632c631e723 | end | D08 | HB | part | - | 20/20 | completed | `1a7f653` |
| 2026-11-14T10:52:13Z | 7d2fe83687d1 | start | D10 | HB | part | - | 0/30 | started | `1a7f653` |
| 2026-11-14T11:05:46Z | abf09290cfbf | end | D08 | HB | part | - | 20/20 | completed | `1a7f653` |
| 2026-11-14T11:06:27Z | 3eb69721cebf | start | D10 | HB | part | - | 0/30 | started | `1a7f653` |
| 2026-11-14T11:10:03Z | ea48515c242f | end | D08 | HB | part | - | 20/20 | completed | `1a7f653` |
| 2026-11-14T11:10:38Z | f9a0c51d5806 | end | D08 | HB | part | - | 20/20 | completed | `1a7f653` |
| 2026-11-14T11:10:44Z | f7006c4baa06 | start | D10 | HB | part | - | 0/30 | started | `1a7f653` |
| 2026-11-14T11:11:21Z | f7d6ccc34859 | start | D10 | HB | part | - | 0/30 | started | `1a7f653` |
| 2026-11-14T11:19:26Z | a4bd645b2f93 | end | D08 | HB | part | - | 20/20 | completed | `1a7f653` |
| 2026-11-14T11:20:08Z | 4a078afb3ad2 | start | D10 | HB | part | - | 0/30 | started | `1a7f653` |
| 2026-11-14T11:20:20Z | 18783ad260dc | end | D08 | HB | part | - | 20/20 | completed | `1a7f653` |
| 2026-11-14T11:21:07Z | 8da707a9958a | start | D10 | HB | part | - | 0/30 | started | `1a7f653` |
| 2026-11-14T11:31:17Z | 35f4ef6bf335 | end | D08 | HB | part | - | 20/20 | completed | `1a7f653` |
| 2026-11-14T11:31:23Z | 32bcc9168101 | end | D08 | HB | part | - | 20/20 | completed | `1a7f653` |
| 2026-11-14T11:31:55Z | 0a83d6447f65 | start | D10 | HB | part | - | 0/30 | started | `1a7f653` |
| 2026-11-14T11:31:56Z | aa855ba932cc | start | D10 | HB | part | - | 0/30 | started | `1a7f653` |
| 2026-11-14T11:32:00Z | 4c9261206758 | end | D08 | HB | part | - | 8/8 | completed | `1a7f653` |
| 2026-11-14T11:32:41Z | 8ced63dd098a | start | D10 | HB | part | - | 0/30 | started | `1a7f653` |
| 2026-11-14T11:37:29Z | f0e74e085b5b | end | D08 | HB | part | - | 20/20 | completed | `1a7f653` |
| 2026-11-14T11:37:44Z | c0c5f0aa9717 | end | D08 | HB | part | - | 20/20 | completed | `1a7f653` |
| 2026-11-14T11:38:12Z | 4f1d73f9e64d | start | D10 | HB | part | - | 0/30 | started | `1a7f653` |
| 2026-11-14T11:38:13Z | 010913be5328 | start | D10 | HB | part | - | 0/30 | started | `1a7f653` |
| 2026-11-14T11:55:08Z | b767179d701c | end | D08 | HB | part | - | 20/20 | completed | `1a7f653` |
| 2026-11-14T11:55:42Z | 371207951894 | start | D10 | HB | part | - | 0/28 | started | `1a7f653` |
| 2026-11-14T12:22:57Z | 74f3269f79a2 | end | D08 | HB | part | - | 20/20 | completed | `1a7f653` |
| 2026-11-14T12:24:31Z | 5b5acad6405d | end | D08 | HB | part | - | 20/20 | completed | `1a7f653` |
| 2026-11-14T12:27:57Z | 7d2fe83687d1 | end | D10 | HB | part | - | 30/30 | completed | `1a7f653` |
| 2026-11-14T12:31:46Z | e34f5d1b83e1 | end | D08 | HB | part | - | 20/20 | completed | `1a7f653` |
| 2026-11-14T12:31:56Z | 240ba88f78e6 | end | D08 | HB | part | - | 20/20 | completed | `1a7f653` |
| 2026-11-14T12:37:16Z | 8391152da387 | end | D08 | HB | part | - | 20/20 | completed | `1a7f653` |
| 2026-11-14T12:50:14Z | 0a83d6447f65 | end | D10 | HB | part | - | 30/30 | completed | `1a7f653` |
| 2026-11-14T12:59:35Z | 010913be5328 | end | D10 | HB | part | - | 30/30 | completed | `1a7f653` |
| 2026-11-14T13:04:58Z | d03b898defe4 | end | D08 | HB | part | - | 20/20 | completed | `1a7f653` |
| 2026-11-14T13:07:34Z | 7c176fe54161 | end | D08 | HB | part | - | 20/20 | completed | `1a7f653` |
| 2026-11-14T13:14:07Z | a123844e5e2d | end | D10 | HB | part | - | 30/30 | completed | `1a7f653` |
| 2026-11-14T13:28:26Z | f7006c4baa06 | end | D10 | HB | part | - | 30/30 | completed | `1a7f653` |
| 2026-11-14T13:31:30Z | 3eb69721cebf | end | D10 | HB | part | - | 30/30 | completed | `1a7f653` |
| 2026-11-14T13:32:34Z | 371207951894 | end | D10 | HB | part | - | 28/28 | completed | `1a7f653` |
| 2026-11-14T13:37:41Z | f7d6ccc34859 | end | D10 | HB | part | - | 30/30 | completed | `1a7f653` |
| 2026-11-14T13:39:07Z | 4a078afb3ad2 | end | D10 | HB | part | - | 30/30 | completed | `1a7f653` |
| 2026-11-14T13:46:16Z | 8da707a9958a | end | D10 | HB | part | - | 30/30 | completed | `1a7f653` |
| 2026-11-14T13:50:53Z | 8ced63dd098a | end | D10 | HB | part | - | 30/30 | completed | `1a7f653` |
| 2026-11-14T13:54:20Z | aa855ba932cc | end | D10 | HB | part | - | 30/30 | completed | `1a7f653` |
| 2026-11-14T13:57:08Z | 4f1d73f9e64d | end | D10 | HB | part | - | 30/30 | completed | `1a7f653` |
| 2026-11-25T03:13:27Z | d5eaefc216e6 | start | D04h | STD | part | - | 0/32 | started | `1a7f653` |
| 2026-11-25T03:59:46Z | d5eaefc216e6 | end | D04h | STD | part | - | 32/32 | completed | `1a7f653` |

Held-out runs refused: 0. Held-out runs made: 0.
