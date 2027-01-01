# Manhattan simulation, the parts changed by Protocol v3.1: development report

Written 2026-12-21 10:02 UTC by `python -m manhattan.sim.report_v2`. **Synthetic data only: nothing in this file is market evidence.**

- Pre-registration, version 2 (the changed parts): `docs/manhattan/SIM_PREREG_v2.md`, SHA-256 `65c19e68f673e2eb3254e3d4e226ec90e187976645735ea1bde27babfb6cebbf`.
- Pre-registration, version 1 (everything else, and the seeds): `docs/manhattan/SIM_PREREG.md`, SHA-256 `e4bbcc44bebbc601b8bccc0e609131ad5185982f3047108dfaaf2fe2908c21e6` (never edited).
- Method under test here: `docs/manhattan/PROTOCOL_v3.1.md` 3.1.0, SHA-256 `c4ce79d25bf1503981ce72071fcb257fe3f268761341fe256db1bf174dfc78a1`. Both v2 files are drafts until Ethan adopts them.
- Development scenarios only (seed branch 0). Held-out scenarios run: **none**.
- **Some runs below were made under an earlier draft of the version 2 files** (hashes `677073309c09` / `40ad6532b292`; `77496b2f4cb7` / `9fdc8b07838c`; `db9804905522` / `4d7b1063acd6`): the text changed after them. Their replication records carry the hash of the code that made them, and only records of the code now checked out are counted.

## Runs and shortfall

| scenario | size | what | replications run | pre-registered | shortfall | code | seconds per replication |
|---|---|---|---|---|---|---|---|
| D11 | STD | full pipeline, hedge-aware SPA | 2000 | 2000 | 0 | `9d1b680ff7e19ca7` | 319 |
| D01h | STD | three SPA tests only | 400 | 400 | 0 | `9d1b680ff7e19ca7` | 246 |
| D02h | STD | three SPA tests only | 400 | 400 | 0 | `9d1b680ff7e19ca7` | 270 |
| D03h | STD | three SPA tests only | 400 | 400 | 0 | `9d1b680ff7e19ca7` | 350 |
| D04h | STD | three SPA tests only | 400 | 400 | 0 | `9d1b680ff7e19ca7` | 348 |
| D05h | STD | three SPA tests only | 400 | 400 | 0 | `9d1b680ff7e19ca7` | 305 |
| D06h | STD | three SPA tests only | 400 | 400 | 0 | `9d1b680ff7e19ca7` | 317 |
| D07ah | STD | three SPA tests only | 400 | 400 | 0 | `9d1b680ff7e19ca7` | 286 |
| D07bh | STD | three SPA tests only | 400 | 400 | 0 | `9d1b680ff7e19ca7` | 308 |
| D08h | STD | three SPA tests only | 400 | 400 | 0 | `9d1b680ff7e19ca7` | 537 |
| D01 | HB | analytic model, tiers, dormancy | 400 | 400 | 0 | `4252b971831004e3` | 491 |
| D02 | HB | analytic model, tiers, dormancy | 400 | 400 | 0 | `4252b971831004e3` | 544 |
| D05 | HB | analytic model, tiers, dormancy | 400 | 400 | 0 | `4252b971831004e3` | 578 |
| D08 | HB | analytic model, tiers, dormancy | 400 | 400 | 0 | `4252b971831004e3` | 999 |
| D10 | HB | analytic model, tiers, dormancy | 400 | 400 | 0 | `4252b971831004e3` | 744 |

152 replication records on file were made by earlier code (the model, then the dormancy rule, then the review dates changed while the draft was revised) and are **not counted** anywhere in this report: records of different code, or of another review calendar, are never pooled.

## 1. The SPA test where the hedge is estimated

Share of families with no edge rejected at the 0.05 level (the bound on the upper end is 0.06), by three tests on the **same** resamples: the 3.0 test on the hedged returns as given, the 3.1 test that re-estimates the hedge in every resample, and the 3.0 test on the true hedged returns, which no real analysis has. The last column is version 1's own run of the scenario on file (for D11: the 3.0 test on the estimated hedge; for a twin: its version 1 scenario, whose returns need no hedge).

| scenario | replications | 3.0 test, estimated hedge | **3.1 test, hedge re-estimated** | oracle | 3.1 minus oracle (paired) | version 1 run on file |
|---|---|---|---|---|---|---|
| D11 | 2000 | 0.0732 (0.0718 to 0.0747) | **0.0459 (0.0449 to 0.0468)** | 0.0524 (0.0514 to 0.0535) | -0.0066 (-0.0070 to -0.0062) | 0.0774 (0.0611 to 0.0937), 12 replications |
| D01h | 400 | 0.0775 (0.0740 to 0.0810) | **0.0473 (0.0452 to 0.0494)** | 0.0539 (0.0515 to 0.0562) | -0.0066 (-0.0075 to -0.0056) | 0.0524 (0.0513 to 0.0534), 2000 replications |
| D02h | 400 | 0.0732 (0.0700 to 0.0764) | **0.0458 (0.0438 to 0.0478)** | 0.0521 (0.0499 to 0.0544) | -0.0063 (-0.0072 to -0.0054) | 0.0522 (0.0512 to 0.0533), 2000 replications |
| D03h | 400 | 0.0725 (0.0699 to 0.0751) | **0.0469 (0.0454 to 0.0484)** | 0.0525 (0.0509 to 0.0541) | -0.0056 (-0.0065 to -0.0048) | 0.0523 (0.0516 to 0.0531), 2000 replications |
| D04h | 400 | 0.0758 (0.0678 to 0.0839) | **0.0489 (0.0429 to 0.0549)** | 0.0561 (0.0491 to 0.0631) | -0.0072 (-0.0086 to -0.0058) | 0.0528 (0.0498 to 0.0558), 2000 replications |
| D05h | 400 | 0.0739 (0.0706 to 0.0772) | **0.0443 (0.0423 to 0.0463)** | 0.0503 (0.0481 to 0.0526) | -0.0060 (-0.0069 to -0.0051) | 0.0503 (0.0493 to 0.0513), 2000 replications |
| D06h | 400 | 0.0739 (0.0704 to 0.0774) | **0.0426 (0.0406 to 0.0446)** | 0.0502 (0.0478 to 0.0526) | -0.0076 (-0.0086 to -0.0066) | 0.0496 (0.0486 to 0.0506), 2000 replications |
| D07ah | 400 | 0.0788 (0.0756 to 0.0820) | **0.0525 (0.0504 to 0.0546)** | 0.0603 (0.0579 to 0.0626) | -0.0077 (-0.0086 to -0.0069) | 0.0594 (0.0584 to 0.0604), 2000 replications |
| D07bh | 400 | 0.0758 (0.0721 to 0.0796) | **0.0427 (0.0405 to 0.0449)** | 0.0508 (0.0481 to 0.0534) | -0.0081 (-0.0092 to -0.0070) | 0.0486 (0.0475 to 0.0498), 2000 replications |
| D08h | 400 | 0.0725 (0.0690 to 0.0760) | **0.0448 (0.0426 to 0.0469)** | 0.0519 (0.0494 to 0.0543) | -0.0071 (-0.0082 to -0.0061) | 0.0525 (0.0515 to 0.0536), 2000 replications |

### D11 at STD: hedge estimation (2000 of 2000 replications)

The three SPA tests side by side:

| metric | what | estimate | 95% interval | n | threshold | required here | verdict |
|---|---|---|---|---|---|---|---|
| M3 | hedge-aware test (3.1): SPA size at 0.2 | 0.1926 | 0.1901 to 0.1950 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M3 | hedge-aware test (3.1): SPA size at 0.05 | 0.0459 | 0.0449 to 0.0468 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M3 | hedge-aware test (3.1): SPA size at 0.001 (pooled) | 0.0009 | 0.0008 to 0.0009 | 912693 | upper bound ≤ 0.0015 | yes | pass |
| M3 | hedge-aware test (3.1): Romano-Wolf FWER at 0.05 | 0.0454 | 0.0445 to 0.0463 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M3 | hedge-aware test (3.1): SPA size at 0.05, lower p-value | 0.0508 | 0.0499 to 0.0518 | 2000 | - | no | reported |
| M3 | hedge-aware test (3.1): SPA size at 0.05, upper p-value | 0.0458 | 0.0448 to 0.0467 | 2000 | - | no | reported |
| M3 | 3.0 test on the estimated hedge: SPA size at 0.2 | 0.2466 | 0.2436 to 0.2496 | 2000 | - | no | reported |
| M3 | 3.0 test on the estimated hedge: SPA size at 0.05 | 0.0732 | 0.0718 to 0.0747 | 2000 | - | no | reported |
| M3 | 3.0 test on the estimated hedge: SPA size at 0.001 (pooled) | 0.0023 | 0.0022 to 0.0024 | 912693 | - | no | reported |
| M3 | 3.0 test on the estimated hedge: Romano-Wolf FWER at 0.05 | 0.0724 | 0.0710 to 0.0739 | 2000 | - | no | reported |
| M3 | 3.0 test on the estimated hedge: SPA size at 0.05, lower p-value | 0.0816 | 0.0800 to 0.0831 | 2000 | - | no | reported |
| M3 | 3.0 test on the estimated hedge: SPA size at 0.05, upper p-value | 0.0731 | 0.0716 to 0.0745 | 2000 | - | no | reported |
| M3 | 3.0 test on the true hedged returns (oracle): SPA size at 0.2 | 0.2042 | 0.2016 to 0.2069 | 2000 | - | no | reported |
| M3 | 3.0 test on the true hedged returns (oracle): SPA size at 0.05 | 0.0524 | 0.0514 to 0.0535 | 2000 | - | no | reported |
| M3 | 3.0 test on the true hedged returns (oracle): SPA size at 0.001 (pooled) | 0.0012 | 0.0012 to 0.0013 | 912693 | - | no | reported |
| M3 | 3.0 test on the true hedged returns (oracle): Romano-Wolf FWER at 0.05 | 0.0520 | 0.0509 to 0.0530 | 2000 | - | no | reported |
| M3 | 3.0 test on the true hedged returns (oracle): SPA size at 0.05, lower p-value | 0.0582 | 0.0571 to 0.0593 | 2000 | - | no | reported |
| M3 | 3.0 test on the true hedged returns (oracle): SPA size at 0.05, upper p-value | 0.0524 | 0.0513 to 0.0534 | 2000 | - | no | reported |
| M3 | paired difference at 0.2: hedge-aware test (3.1) minus the oracle | -0.0116 | -0.0124 to -0.0109 | 2000 | - | no | reported |
| M3 | paired difference at 0.2: 3.0 test on the estimated hedge minus the oracle | 0.0424 | 0.0408 to 0.0439 | 2000 | - | no | reported |
| M3 | paired difference at 0.2: hedge-aware test minus the 3.0 test on the estimated hedge | -0.0540 | -0.0553 to -0.0528 | 2000 | - | no | reported |
| M3 | paired difference at 0.05: hedge-aware test (3.1) minus the oracle | -0.0066 | -0.0070 to -0.0062 | 2000 | - | no | reported |
| M3 | paired difference at 0.05: 3.0 test on the estimated hedge minus the oracle | 0.0208 | 0.0199 to 0.0217 | 2000 | - | no | reported |
| M3 | paired difference at 0.05: hedge-aware test minus the 3.0 test on the estimated hedge | -0.0274 | -0.0282 to -0.0265 | 2000 | - | no | reported |
| cost | seconds per replication | 318.6456 | - | 2000 | - | no | reported |
| cost | mean bootstrap resamples per family, hedge-aware test (3.1) | 2103.1831 | - | 2000 | - | no | reported |
| cost | mean bootstrap resamples per family, 3.0 test on the estimated hedge | 2468.2240 | - | 2000 | - | no | reported |
| cost | mean bootstrap resamples per family, 3.0 test on the true hedged returns (oracle) | 2204.5299 | - | 2000 | - | no | reported |
| info | families per replication | 480.5525 | - | 2000 | - | no | reported |

Every metric of the pipeline, with the hedge-aware p-values as the p-values of record:

| metric | what | estimate | 95% interval | n | threshold | required here | verdict |
|---|---|---|---|---|---|---|---|
| M1 | screening FDR, candidate (i), batch 10 | 0.0168 | 0.0122 to 0.0214 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (i), batch 20 | 0.0263 | 0.0212 to 0.0314 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (i), batch 40 | 0.0329 | 0.0284 to 0.0373 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (ii), batch 10 | 0.0004 | -0.0002 to 0.0010 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (ii), batch 20 | 0.0004 | -0.0002 to 0.0010 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M1 | screening FDR, candidate (ii), batch 40 | 0.0009 | -0.0002 to 0.0021 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M2 | forward FDR, enrolment by candidate (i), year 3 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (i), year 5 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (i), year 10 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (ii), year 3 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (ii), year 5 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M2 | forward FDR, enrolment by candidate (ii), year 10 | 0.0000 | 0.0000 to 0.0000 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M3 | SPA size at 0.2 | 0.1926 | 0.1901 to 0.1950 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M3 | SPA size at 0.05 | 0.0459 | 0.0449 to 0.0468 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M3 | SPA size at 0.001 (pooled) | 0.0009 | 0.0008 to 0.0009 | 912693 | upper bound ≤ 0.0015 | yes | pass |
| M3 | Romano-Wolf FWER at 0.05 | 0.0454 | 0.0445 to 0.0463 | 2000 | upper bound ≤ 0.06 | yes | pass |
| M3 | SPA size at 0.05, lower p-value (reported) | 0.0508 | 0.0499 to 0.0518 | 2000 | - | no | reported |
| M3 | SPA size at 0.05, upper p-value (reported) | 0.0458 | 0.0448 to 0.0467 | 2000 | - | no | reported |
| M4 | linked average error, candidate (i) (7252 families passed) | 0.0331 | 0.0286 to 0.0376 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M4 | linked average error, candidate (ii) (878 families passed) | 0.0014 | -0.0001 to 0.0029 | 2000 | upper bound ≤ 0.22 | yes | pass |
| M5 | null component wealth ever reaches 20 | 0.0059 | 0.0056 to 0.0061 | 2000 | upper bound ≤ 0.06 | no | reported (within) |
| M5 | null component wealth ever reaches 100 | 0.0006 | 0.0006 to 0.0007 | 2000 | upper bound ≤ 0.015 | no | reported (within) |
| M6 | screening power, candidate (i) | 0.1437 | 0.1403 to 0.1473 | 48412 | lower bound ≥ 0.5 | no | reported (outside) |
| M6 | screening power, candidate (ii) | 0.0181 | 0.0167 to 0.0194 | 48412 | lower bound ≥ 0.5 | no | reported (outside) |
| M6 | forward power by the end (first-quarter families), enrolment by candidate (i) | 0.0442 | 0.0401 to 0.0483 | 12183 | lower bound ≥ 0.5 | no | reported (outside) |
| M6 | median years from freeze to formal support, enrolment by candidate (i) | 7.2520 | - | 538 | - | no | reported |
| M6 | forward power by the end (first-quarter families), enrolment by candidate (ii) | 0.0075 | 0.0058 to 0.0091 | 12183 | lower bound ≥ 0.5 | no | reported (outside) |
| M6 | median years from freeze to formal support, enrolment by candidate (ii) | 7.0440 | - | 91 | - | no | reported |
| cost | seconds per replication | 318.6456 | - | 2000 | - | no | reported |
| cost | mean bootstrap resamples per family | 2103.1831 | - | 2000 | - | no | reported |
| info | share of weeks with a bet (variance-ratio rule) | 0.9679 | - | 2000 | - | no | reported |
| info | families per replication | 480.5525 | - | 2000 | - | no | reported |
| info | families enrolled, E-ALL / (i) / (ii) | - | - | 2000 | - | no | - / 3.6 / 0.4 |

### D01h at STD: no edges, with an estimated core hedge (400 of 400 replications)

| metric | what | estimate | 95% interval | n | threshold | required here | verdict |
|---|---|---|---|---|---|---|---|
| M3 | hedge-aware test (3.1): SPA size at 0.2 | 0.1976 | 0.1920 to 0.2032 | 400 | upper bound ≤ 0.22 | yes | pass |
| M3 | hedge-aware test (3.1): SPA size at 0.05 | 0.0473 | 0.0452 to 0.0494 | 400 | upper bound ≤ 0.06 | yes | pass |
| M3 | hedge-aware test (3.1): SPA size at 0.001 (pooled) | 0.0009 | 0.0008 to 0.0010 | 192269 | upper bound ≤ 0.0015 | yes | pass |
| M3 | hedge-aware test (3.1): Romano-Wolf FWER at 0.05 | 0.0472 | 0.0451 to 0.0493 | 400 | upper bound ≤ 0.06 | yes | pass |
| M3 | hedge-aware test (3.1): SPA size at 0.05, lower p-value | 0.0525 | 0.0503 to 0.0547 | 400 | - | no | reported |
| M3 | hedge-aware test (3.1): SPA size at 0.05, upper p-value | 0.0472 | 0.0451 to 0.0493 | 400 | - | no | reported |
| M3 | 3.0 test on the estimated hedge: SPA size at 0.2 | 0.2554 | 0.2482 to 0.2627 | 400 | - | no | reported |
| M3 | 3.0 test on the estimated hedge: SPA size at 0.05 | 0.0775 | 0.0740 to 0.0810 | 400 | - | no | reported |
| M3 | 3.0 test on the estimated hedge: SPA size at 0.001 (pooled) | 0.0026 | 0.0023 to 0.0030 | 192269 | - | no | reported |
| M3 | 3.0 test on the estimated hedge: Romano-Wolf FWER at 0.05 | 0.0773 | 0.0738 to 0.0808 | 400 | - | no | reported |
| M3 | 3.0 test on the estimated hedge: SPA size at 0.05, lower p-value | 0.0859 | 0.0822 to 0.0896 | 400 | - | no | reported |
| M3 | 3.0 test on the estimated hedge: SPA size at 0.05, upper p-value | 0.0773 | 0.0738 to 0.0808 | 400 | - | no | reported |
| M3 | 3.0 test on the true hedged returns (oracle): SPA size at 0.2 | 0.2083 | 0.2022 to 0.2144 | 400 | - | no | reported |
| M3 | 3.0 test on the true hedged returns (oracle): SPA size at 0.05 | 0.0539 | 0.0515 to 0.0562 | 400 | - | no | reported |
| M3 | 3.0 test on the true hedged returns (oracle): SPA size at 0.001 (pooled) | 0.0013 | 0.0011 to 0.0015 | 192269 | - | no | reported |
| M3 | 3.0 test on the true hedged returns (oracle): Romano-Wolf FWER at 0.05 | 0.0538 | 0.0514 to 0.0562 | 400 | - | no | reported |
| M3 | 3.0 test on the true hedged returns (oracle): SPA size at 0.05, lower p-value | 0.0598 | 0.0573 to 0.0622 | 400 | - | no | reported |
| M3 | 3.0 test on the true hedged returns (oracle): SPA size at 0.05, upper p-value | 0.0538 | 0.0514 to 0.0562 | 400 | - | no | reported |
| M3 | paired difference at 0.2: hedge-aware test (3.1) minus the oracle | -0.0107 | -0.0124 to -0.0090 | 400 | - | no | reported |
| M3 | paired difference at 0.2: 3.0 test on the estimated hedge minus the oracle | 0.0472 | 0.0437 to 0.0507 | 400 | - | no | reported |
| M3 | paired difference at 0.2: hedge-aware test minus the 3.0 test on the estimated hedge | -0.0579 | -0.0609 to -0.0548 | 400 | - | no | reported |
| M3 | paired difference at 0.05: hedge-aware test (3.1) minus the oracle | -0.0066 | -0.0075 to -0.0056 | 400 | - | no | reported |
| M3 | paired difference at 0.05: 3.0 test on the estimated hedge minus the oracle | 0.0236 | 0.0214 to 0.0258 | 400 | - | no | reported |
| M3 | paired difference at 0.05: hedge-aware test minus the 3.0 test on the estimated hedge | -0.0302 | -0.0323 to -0.0281 | 400 | - | no | reported |
| precision | 95% half-width of the hedge-aware size at 0.2 | 0.0056 | - | 400 | at most 0.02 (SIM_PREREG_v2 section 6) | no | met |
| precision | 95% half-width of the hedge-aware size at 0.05 | 0.0021 | - | 400 | at most 0.01 (SIM_PREREG_v2 section 6) | no | met |
| cost | seconds per replication | 246.2599 | - | 400 | - | no | reported |
| cost | mean bootstrap resamples per family, hedge-aware test (3.1) | 1867.1544 | - | 400 | - | no | reported |
| cost | mean bootstrap resamples per family, 3.0 test on the estimated hedge | 2265.9150 | - | 400 | - | no | reported |
| cost | mean bootstrap resamples per family, 3.0 test on the true hedged returns (oracle) | 1954.1789 | - | 400 | - | no | reported |
| info | families per replication | 480.6725 | - | 400 | - | no | reported |

### D02h at STD: rare edges, with an estimated core hedge (400 of 400 replications)

| metric | what | estimate | 95% interval | n | threshold | required here | verdict |
|---|---|---|---|---|---|---|---|
| M3 | hedge-aware test (3.1): SPA size at 0.2 | 0.1925 | 0.1873 to 0.1978 | 400 | upper bound ≤ 0.22 | yes | pass |
| M3 | hedge-aware test (3.1): SPA size at 0.05 | 0.0458 | 0.0438 to 0.0478 | 400 | upper bound ≤ 0.06 | yes | pass |
| M3 | hedge-aware test (3.1): SPA size at 0.001 (pooled) | 0.0008 | 0.0007 to 0.0009 | 188033 | upper bound ≤ 0.0015 | yes | pass |
| M3 | hedge-aware test (3.1): Romano-Wolf FWER at 0.05 | 0.0456 | 0.0436 to 0.0475 | 400 | upper bound ≤ 0.06 | yes | pass |
| M3 | hedge-aware test (3.1): SPA size at 0.05, lower p-value | 0.0511 | 0.0490 to 0.0531 | 400 | - | no | reported |
| M3 | hedge-aware test (3.1): SPA size at 0.05, upper p-value | 0.0457 | 0.0438 to 0.0477 | 400 | - | no | reported |
| M3 | 3.0 test on the estimated hedge: SPA size at 0.2 | 0.2472 | 0.2407 to 0.2538 | 400 | - | no | reported |
| M3 | 3.0 test on the estimated hedge: SPA size at 0.05 | 0.0732 | 0.0700 to 0.0764 | 400 | - | no | reported |
| M3 | 3.0 test on the estimated hedge: SPA size at 0.001 (pooled) | 0.0025 | 0.0022 to 0.0028 | 188033 | - | no | reported |
| M3 | 3.0 test on the estimated hedge: Romano-Wolf FWER at 0.05 | 0.0727 | 0.0695 to 0.0758 | 400 | - | no | reported |
| M3 | 3.0 test on the estimated hedge: SPA size at 0.05, lower p-value | 0.0819 | 0.0785 to 0.0854 | 400 | - | no | reported |
| M3 | 3.0 test on the estimated hedge: SPA size at 0.05, upper p-value | 0.0729 | 0.0698 to 0.0761 | 400 | - | no | reported |
| M3 | 3.0 test on the true hedged returns (oracle): SPA size at 0.2 | 0.2043 | 0.1986 to 0.2101 | 400 | - | no | reported |
| M3 | 3.0 test on the true hedged returns (oracle): SPA size at 0.05 | 0.0521 | 0.0499 to 0.0544 | 400 | - | no | reported |
| M3 | 3.0 test on the true hedged returns (oracle): SPA size at 0.001 (pooled) | 0.0012 | 0.0010 to 0.0013 | 188033 | - | no | reported |
| M3 | 3.0 test on the true hedged returns (oracle): Romano-Wolf FWER at 0.05 | 0.0519 | 0.0496 to 0.0541 | 400 | - | no | reported |
| M3 | 3.0 test on the true hedged returns (oracle): SPA size at 0.05, lower p-value | 0.0580 | 0.0556 to 0.0603 | 400 | - | no | reported |
| M3 | 3.0 test on the true hedged returns (oracle): SPA size at 0.05, upper p-value | 0.0521 | 0.0498 to 0.0543 | 400 | - | no | reported |
| M3 | paired difference at 0.2: hedge-aware test (3.1) minus the oracle | -0.0118 | -0.0134 to -0.0102 | 400 | - | no | reported |
| M3 | paired difference at 0.2: 3.0 test on the estimated hedge minus the oracle | 0.0429 | 0.0395 to 0.0463 | 400 | - | no | reported |
| M3 | paired difference at 0.2: hedge-aware test minus the 3.0 test on the estimated hedge | -0.0547 | -0.0575 to -0.0519 | 400 | - | no | reported |
| M3 | paired difference at 0.05: hedge-aware test (3.1) minus the oracle | -0.0063 | -0.0072 to -0.0054 | 400 | - | no | reported |
| M3 | paired difference at 0.05: 3.0 test on the estimated hedge minus the oracle | 0.0211 | 0.0190 to 0.0232 | 400 | - | no | reported |
| M3 | paired difference at 0.05: hedge-aware test minus the 3.0 test on the estimated hedge | -0.0274 | -0.0293 to -0.0255 | 400 | - | no | reported |
| precision | 95% half-width of the hedge-aware size at 0.2 | 0.0053 | - | 400 | at most 0.02 (SIM_PREREG_v2 section 6) | no | met |
| precision | 95% half-width of the hedge-aware size at 0.05 | 0.0020 | - | 400 | at most 0.01 (SIM_PREREG_v2 section 6) | no | met |
| cost | seconds per replication | 270.1003 | - | 400 | - | no | reported |
| cost | mean bootstrap resamples per family, hedge-aware test (3.1) | 1948.9795 | - | 400 | - | no | reported |
| cost | mean bootstrap resamples per family, 3.0 test on the estimated hedge | 2310.3258 | - | 400 | - | no | reported |
| cost | mean bootstrap resamples per family, 3.0 test on the true hedged returns (oracle) | 2035.3532 | - | 400 | - | no | reported |
| info | families per replication | 479.7250 | - | 400 | - | no | reported |

### D03h at STD: correlated variants, with an estimated core hedge (400 of 400 replications)

| metric | what | estimate | 95% interval | n | threshold | required here | verdict |
|---|---|---|---|---|---|---|---|
| M3 | hedge-aware test (3.1): SPA size at 0.2 | 0.1946 | 0.1908 to 0.1984 | 400 | upper bound ≤ 0.22 | yes | pass |
| M3 | hedge-aware test (3.1): SPA size at 0.05 | 0.0469 | 0.0454 to 0.0484 | 400 | upper bound ≤ 0.06 | yes | pass |
| M3 | hedge-aware test (3.1): SPA size at 0.001 (pooled) | 0.0007 | 0.0006 to 0.0009 | 182876 | upper bound ≤ 0.0015 | yes | pass |
| M3 | hedge-aware test (3.1): Romano-Wolf FWER at 0.05 | 0.0461 | 0.0447 to 0.0476 | 400 | upper bound ≤ 0.06 | yes | pass |
| M3 | hedge-aware test (3.1): SPA size at 0.05, lower p-value | 0.0558 | 0.0541 to 0.0574 | 400 | - | no | reported |
| M3 | hedge-aware test (3.1): SPA size at 0.05, upper p-value | 0.0466 | 0.0451 to 0.0481 | 400 | - | no | reported |
| M3 | 3.0 test on the estimated hedge: SPA size at 0.2 | 0.2447 | 0.2396 to 0.2498 | 400 | - | no | reported |
| M3 | 3.0 test on the estimated hedge: SPA size at 0.05 | 0.0725 | 0.0699 to 0.0751 | 400 | - | no | reported |
| M3 | 3.0 test on the estimated hedge: SPA size at 0.001 (pooled) | 0.0021 | 0.0019 to 0.0024 | 182876 | - | no | reported |
| M3 | 3.0 test on the estimated hedge: Romano-Wolf FWER at 0.05 | 0.0713 | 0.0688 to 0.0738 | 400 | - | no | reported |
| M3 | 3.0 test on the estimated hedge: SPA size at 0.05, lower p-value | 0.0852 | 0.0824 to 0.0880 | 400 | - | no | reported |
| M3 | 3.0 test on the estimated hedge: SPA size at 0.05, upper p-value | 0.0720 | 0.0695 to 0.0746 | 400 | - | no | reported |
| M3 | 3.0 test on the true hedged returns (oracle): SPA size at 0.2 | 0.2050 | 0.2011 to 0.2090 | 400 | - | no | reported |
| M3 | 3.0 test on the true hedged returns (oracle): SPA size at 0.05 | 0.0525 | 0.0509 to 0.0541 | 400 | - | no | reported |
| M3 | 3.0 test on the true hedged returns (oracle): SPA size at 0.001 (pooled) | 0.0011 | 0.0010 to 0.0013 | 182876 | - | no | reported |
| M3 | 3.0 test on the true hedged returns (oracle): Romano-Wolf FWER at 0.05 | 0.0517 | 0.0501 to 0.0532 | 400 | - | no | reported |
| M3 | 3.0 test on the true hedged returns (oracle): SPA size at 0.05, lower p-value | 0.0625 | 0.0608 to 0.0642 | 400 | - | no | reported |
| M3 | 3.0 test on the true hedged returns (oracle): SPA size at 0.05, upper p-value | 0.0522 | 0.0506 to 0.0538 | 400 | - | no | reported |
| M3 | paired difference at 0.2: hedge-aware test (3.1) minus the oracle | -0.0104 | -0.0119 to -0.0090 | 400 | - | no | reported |
| M3 | paired difference at 0.2: 3.0 test on the estimated hedge minus the oracle | 0.0397 | 0.0365 to 0.0429 | 400 | - | no | reported |
| M3 | paired difference at 0.2: hedge-aware test minus the 3.0 test on the estimated hedge | -0.0501 | -0.0528 to -0.0474 | 400 | - | no | reported |
| M3 | paired difference at 0.05: hedge-aware test (3.1) minus the oracle | -0.0056 | -0.0065 to -0.0048 | 400 | - | no | reported |
| M3 | paired difference at 0.05: 3.0 test on the estimated hedge minus the oracle | 0.0200 | 0.0180 to 0.0219 | 400 | - | no | reported |
| M3 | paired difference at 0.05: hedge-aware test minus the 3.0 test on the estimated hedge | -0.0256 | -0.0273 to -0.0239 | 400 | - | no | reported |
| precision | 95% half-width of the hedge-aware size at 0.2 | 0.0038 | - | 400 | at most 0.02 (SIM_PREREG_v2 section 6) | no | met |
| precision | 95% half-width of the hedge-aware size at 0.05 | 0.0015 | - | 400 | at most 0.01 (SIM_PREREG_v2 section 6) | no | met |
| cost | seconds per replication | 350.0367 | - | 400 | - | no | reported |
| cost | mean bootstrap resamples per family, hedge-aware test (3.1) | 2119.2444 | - | 400 | - | no | reported |
| cost | mean bootstrap resamples per family, 3.0 test on the estimated hedge | 2456.9995 | - | 400 | - | no | reported |
| cost | mean bootstrap resamples per family, 3.0 test on the true hedged returns (oracle) | 2200.3656 | - | 400 | - | no | reported |
| info | families per replication | 480.9500 | - | 400 | - | no | reported |

### D04h at STD: correlated families, with an estimated core hedge (400 of 400 replications)

| metric | what | estimate | 95% interval | n | threshold | required here | verdict |
|---|---|---|---|---|---|---|---|
| M3 | hedge-aware test (3.1): SPA size at 0.2 | 0.1981 | 0.1832 to 0.2130 | 400 | upper bound ≤ 0.22 | yes | pass |
| M3 | hedge-aware test (3.1): SPA size at 0.05 | 0.0489 | 0.0429 to 0.0549 | 400 | upper bound ≤ 0.06 | yes | pass |
| M3 | hedge-aware test (3.1): SPA size at 0.001 (pooled) | 0.0009 | 0.0006 to 0.0012 | 182784 | upper bound ≤ 0.0015 | yes | pass |
| M3 | hedge-aware test (3.1): Romano-Wolf FWER at 0.05 | 0.0486 | 0.0426 to 0.0546 | 400 | upper bound ≤ 0.06 | yes | pass |
| M3 | hedge-aware test (3.1): SPA size at 0.05, lower p-value | 0.0498 | 0.0438 to 0.0559 | 400 | - | no | reported |
| M3 | hedge-aware test (3.1): SPA size at 0.05, upper p-value | 0.0489 | 0.0429 to 0.0549 | 400 | - | no | reported |
| M3 | 3.0 test on the estimated hedge: SPA size at 0.2 | 0.2500 | 0.2336 to 0.2665 | 400 | - | no | reported |
| M3 | 3.0 test on the estimated hedge: SPA size at 0.05 | 0.0758 | 0.0678 to 0.0839 | 400 | - | no | reported |
| M3 | 3.0 test on the estimated hedge: SPA size at 0.001 (pooled) | 0.0026 | 0.0020 to 0.0032 | 182784 | - | no | reported |
| M3 | 3.0 test on the estimated hedge: Romano-Wolf FWER at 0.05 | 0.0754 | 0.0674 to 0.0834 | 400 | - | no | reported |
| M3 | 3.0 test on the estimated hedge: SPA size at 0.05, lower p-value | 0.0788 | 0.0707 to 0.0869 | 400 | - | no | reported |
| M3 | 3.0 test on the estimated hedge: SPA size at 0.05, upper p-value | 0.0758 | 0.0678 to 0.0839 | 400 | - | no | reported |
| M3 | 3.0 test on the true hedged returns (oracle): SPA size at 0.2 | 0.2088 | 0.1929 to 0.2247 | 400 | - | no | reported |
| M3 | 3.0 test on the true hedged returns (oracle): SPA size at 0.05 | 0.0561 | 0.0491 to 0.0631 | 400 | - | no | reported |
| M3 | 3.0 test on the true hedged returns (oracle): SPA size at 0.001 (pooled) | 0.0013 | 0.0009 to 0.0016 | 182784 | - | no | reported |
| M3 | 3.0 test on the true hedged returns (oracle): Romano-Wolf FWER at 0.05 | 0.0558 | 0.0488 to 0.0628 | 400 | - | no | reported |
| M3 | 3.0 test on the true hedged returns (oracle): SPA size at 0.05, lower p-value | 0.0570 | 0.0500 to 0.0640 | 400 | - | no | reported |
| M3 | 3.0 test on the true hedged returns (oracle): SPA size at 0.05, upper p-value | 0.0561 | 0.0491 to 0.0631 | 400 | - | no | reported |
| M3 | paired difference at 0.2: hedge-aware test (3.1) minus the oracle | -0.0106 | -0.0127 to -0.0086 | 400 | - | no | reported |
| M3 | paired difference at 0.2: 3.0 test on the estimated hedge minus the oracle | 0.0413 | 0.0377 to 0.0449 | 400 | - | no | reported |
| M3 | paired difference at 0.2: hedge-aware test minus the 3.0 test on the estimated hedge | -0.0519 | -0.0551 to -0.0488 | 400 | - | no | reported |
| M3 | paired difference at 0.05: hedge-aware test (3.1) minus the oracle | -0.0072 | -0.0086 to -0.0058 | 400 | - | no | reported |
| M3 | paired difference at 0.05: 3.0 test on the estimated hedge minus the oracle | 0.0197 | 0.0173 to 0.0222 | 400 | - | no | reported |
| M3 | paired difference at 0.05: hedge-aware test minus the 3.0 test on the estimated hedge | -0.0269 | -0.0296 to -0.0243 | 400 | - | no | reported |
| precision | 95% half-width of the hedge-aware size at 0.2 | 0.0149 | - | 400 | at most 0.02 (SIM_PREREG_v2 section 6) | no | met |
| precision | 95% half-width of the hedge-aware size at 0.05 | 0.0060 | - | 400 | at most 0.01 (SIM_PREREG_v2 section 6) | no | met |
| cost | seconds per replication | 347.5121 | - | 400 | - | no | reported |
| cost | mean bootstrap resamples per family, hedge-aware test (3.1) | 2131.1697 | - | 400 | - | no | reported |
| cost | mean bootstrap resamples per family, 3.0 test on the estimated hedge | 2484.2170 | - | 400 | - | no | reported |
| cost | mean bootstrap resamples per family, 3.0 test on the true hedged returns (oracle) | 2225.0656 | - | 400 | - | no | reported |
| info | families per replication | 480.6700 | - | 400 | - | no | reported |

### D05h at STD: fat tails, with an estimated core hedge (400 of 400 replications)

| metric | what | estimate | 95% interval | n | threshold | required here | verdict |
|---|---|---|---|---|---|---|---|
| M3 | hedge-aware test (3.1): SPA size at 0.2 | 0.1927 | 0.1872 to 0.1981 | 400 | upper bound ≤ 0.22 | yes | pass |
| M3 | hedge-aware test (3.1): SPA size at 0.05 | 0.0443 | 0.0423 to 0.0463 | 400 | upper bound ≤ 0.06 | yes | pass |
| M3 | hedge-aware test (3.1): SPA size at 0.001 (pooled) | 0.0006 | 0.0005 to 0.0007 | 182596 | upper bound ≤ 0.0015 | yes | pass |
| M3 | hedge-aware test (3.1): Romano-Wolf FWER at 0.05 | 0.0441 | 0.0421 to 0.0461 | 400 | upper bound ≤ 0.06 | yes | pass |
| M3 | hedge-aware test (3.1): SPA size at 0.05, lower p-value | 0.0491 | 0.0470 to 0.0511 | 400 | - | no | reported |
| M3 | hedge-aware test (3.1): SPA size at 0.05, upper p-value | 0.0443 | 0.0423 to 0.0463 | 400 | - | no | reported |
| M3 | 3.0 test on the estimated hedge: SPA size at 0.2 | 0.2500 | 0.2432 to 0.2567 | 400 | - | no | reported |
| M3 | 3.0 test on the estimated hedge: SPA size at 0.05 | 0.0739 | 0.0706 to 0.0772 | 400 | - | no | reported |
| M3 | 3.0 test on the estimated hedge: SPA size at 0.001 (pooled) | 0.0020 | 0.0017 to 0.0023 | 182596 | - | no | reported |
| M3 | 3.0 test on the estimated hedge: Romano-Wolf FWER at 0.05 | 0.0732 | 0.0700 to 0.0765 | 400 | - | no | reported |
| M3 | 3.0 test on the estimated hedge: SPA size at 0.05, lower p-value | 0.0823 | 0.0789 to 0.0858 | 400 | - | no | reported |
| M3 | 3.0 test on the estimated hedge: SPA size at 0.05, upper p-value | 0.0737 | 0.0704 to 0.0770 | 400 | - | no | reported |
| M3 | 3.0 test on the true hedged returns (oracle): SPA size at 0.2 | 0.2041 | 0.1981 to 0.2100 | 400 | - | no | reported |
| M3 | 3.0 test on the true hedged returns (oracle): SPA size at 0.05 | 0.0503 | 0.0481 to 0.0526 | 400 | - | no | reported |
| M3 | 3.0 test on the true hedged returns (oracle): SPA size at 0.001 (pooled) | 0.0009 | 0.0007 to 0.0010 | 182596 | - | no | reported |
| M3 | 3.0 test on the true hedged returns (oracle): Romano-Wolf FWER at 0.05 | 0.0500 | 0.0478 to 0.0523 | 400 | - | no | reported |
| M3 | 3.0 test on the true hedged returns (oracle): SPA size at 0.05, lower p-value | 0.0559 | 0.0536 to 0.0583 | 400 | - | no | reported |
| M3 | 3.0 test on the true hedged returns (oracle): SPA size at 0.05, upper p-value | 0.0503 | 0.0480 to 0.0525 | 400 | - | no | reported |
| M3 | paired difference at 0.2: hedge-aware test (3.1) minus the oracle | -0.0114 | -0.0129 to -0.0099 | 400 | - | no | reported |
| M3 | paired difference at 0.2: 3.0 test on the estimated hedge minus the oracle | 0.0459 | 0.0424 to 0.0494 | 400 | - | no | reported |
| M3 | paired difference at 0.2: hedge-aware test minus the 3.0 test on the estimated hedge | -0.0573 | -0.0603 to -0.0543 | 400 | - | no | reported |
| M3 | paired difference at 0.05: hedge-aware test (3.1) minus the oracle | -0.0060 | -0.0069 to -0.0051 | 400 | - | no | reported |
| M3 | paired difference at 0.05: 3.0 test on the estimated hedge minus the oracle | 0.0236 | 0.0214 to 0.0257 | 400 | - | no | reported |
| M3 | paired difference at 0.05: hedge-aware test minus the 3.0 test on the estimated hedge | -0.0295 | -0.0315 to -0.0276 | 400 | - | no | reported |
| precision | 95% half-width of the hedge-aware size at 0.2 | 0.0054 | - | 400 | at most 0.02 (SIM_PREREG_v2 section 6) | no | met |
| precision | 95% half-width of the hedge-aware size at 0.05 | 0.0020 | - | 400 | at most 0.01 (SIM_PREREG_v2 section 6) | no | met |
| cost | seconds per replication | 305.1835 | - | 400 | - | no | reported |
| cost | mean bootstrap resamples per family, hedge-aware test (3.1) | 2087.6962 | - | 400 | - | no | reported |
| cost | mean bootstrap resamples per family, 3.0 test on the estimated hedge | 2479.0796 | - | 400 | - | no | reported |
| cost | mean bootstrap resamples per family, 3.0 test on the true hedged returns (oracle) | 2192.5073 | - | 400 | - | no | reported |
| info | families per replication | 480.6125 | - | 400 | - | no | reported |

### D06h at STD: volatility clustering, with an estimated core hedge (400 of 400 replications)

| metric | what | estimate | 95% interval | n | threshold | required here | verdict |
|---|---|---|---|---|---|---|---|
| M3 | hedge-aware test (3.1): SPA size at 0.2 | 0.1936 | 0.1880 to 0.1993 | 400 | upper bound ≤ 0.22 | yes | pass |
| M3 | hedge-aware test (3.1): SPA size at 0.05 | 0.0426 | 0.0406 to 0.0446 | 400 | upper bound ≤ 0.06 | yes | pass |
| M3 | hedge-aware test (3.1): SPA size at 0.001 (pooled) | 0.0006 | 0.0005 to 0.0007 | 182539 | upper bound ≤ 0.0015 | yes | pass |
| M3 | hedge-aware test (3.1): Romano-Wolf FWER at 0.05 | 0.0423 | 0.0403 to 0.0443 | 400 | upper bound ≤ 0.06 | yes | pass |
| M3 | hedge-aware test (3.1): SPA size at 0.05, lower p-value | 0.0474 | 0.0453 to 0.0495 | 400 | - | no | reported |
| M3 | hedge-aware test (3.1): SPA size at 0.05, upper p-value | 0.0426 | 0.0406 to 0.0446 | 400 | - | no | reported |
| M3 | 3.0 test on the estimated hedge: SPA size at 0.2 | 0.2546 | 0.2475 to 0.2617 | 400 | - | no | reported |
| M3 | 3.0 test on the estimated hedge: SPA size at 0.05 | 0.0739 | 0.0704 to 0.0774 | 400 | - | no | reported |
| M3 | 3.0 test on the estimated hedge: SPA size at 0.001 (pooled) | 0.0020 | 0.0017 to 0.0024 | 182539 | - | no | reported |
| M3 | 3.0 test on the estimated hedge: Romano-Wolf FWER at 0.05 | 0.0730 | 0.0696 to 0.0765 | 400 | - | no | reported |
| M3 | 3.0 test on the estimated hedge: SPA size at 0.05, lower p-value | 0.0824 | 0.0787 to 0.0861 | 400 | - | no | reported |
| M3 | 3.0 test on the estimated hedge: SPA size at 0.05, upper p-value | 0.0736 | 0.0701 to 0.0771 | 400 | - | no | reported |
| M3 | 3.0 test on the true hedged returns (oracle): SPA size at 0.2 | 0.2059 | 0.1998 to 0.2119 | 400 | - | no | reported |
| M3 | 3.0 test on the true hedged returns (oracle): SPA size at 0.05 | 0.0502 | 0.0478 to 0.0526 | 400 | - | no | reported |
| M3 | 3.0 test on the true hedged returns (oracle): SPA size at 0.001 (pooled) | 0.0008 | 0.0007 to 0.0010 | 182539 | - | no | reported |
| M3 | 3.0 test on the true hedged returns (oracle): Romano-Wolf FWER at 0.05 | 0.0497 | 0.0474 to 0.0521 | 400 | - | no | reported |
| M3 | 3.0 test on the true hedged returns (oracle): SPA size at 0.05, lower p-value | 0.0556 | 0.0531 to 0.0581 | 400 | - | no | reported |
| M3 | 3.0 test on the true hedged returns (oracle): SPA size at 0.05, upper p-value | 0.0502 | 0.0478 to 0.0525 | 400 | - | no | reported |
| M3 | paired difference at 0.2: hedge-aware test (3.1) minus the oracle | -0.0122 | -0.0140 to -0.0105 | 400 | - | no | reported |
| M3 | paired difference at 0.2: 3.0 test on the estimated hedge minus the oracle | 0.0487 | 0.0449 to 0.0526 | 400 | - | no | reported |
| M3 | paired difference at 0.2: hedge-aware test minus the 3.0 test on the estimated hedge | -0.0610 | -0.0641 to -0.0578 | 400 | - | no | reported |
| M3 | paired difference at 0.05: hedge-aware test (3.1) minus the oracle | -0.0076 | -0.0086 to -0.0066 | 400 | - | no | reported |
| M3 | paired difference at 0.05: 3.0 test on the estimated hedge minus the oracle | 0.0237 | 0.0213 to 0.0260 | 400 | - | no | reported |
| M3 | paired difference at 0.05: hedge-aware test minus the 3.0 test on the estimated hedge | -0.0313 | -0.0334 to -0.0291 | 400 | - | no | reported |
| precision | 95% half-width of the hedge-aware size at 0.2 | 0.0056 | - | 400 | at most 0.02 (SIM_PREREG_v2 section 6) | no | met |
| precision | 95% half-width of the hedge-aware size at 0.05 | 0.0020 | - | 400 | at most 0.01 (SIM_PREREG_v2 section 6) | no | met |
| cost | seconds per replication | 317.3415 | - | 400 | - | no | reported |
| cost | mean bootstrap resamples per family, hedge-aware test (3.1) | 2069.4991 | - | 400 | - | no | reported |
| cost | mean bootstrap resamples per family, 3.0 test on the estimated hedge | 2490.7106 | - | 400 | - | no | reported |
| cost | mean bootstrap resamples per family, 3.0 test on the true hedged returns (oracle) | 2184.3343 | - | 400 | - | no | reported |
| info | families per replication | 480.8225 | - | 400 | - | no | reported |

### D07ah at STD: serial correlation +0.2, with an estimated core hedge (400 of 400 replications)

| metric | what | estimate | 95% interval | n | threshold | required here | verdict |
|---|---|---|---|---|---|---|---|
| M3 | hedge-aware test (3.1): SPA size at 0.2 | 0.2076 | 0.2024 to 0.2127 | 400 | upper bound ≤ 0.22 | yes | pass |
| M3 | hedge-aware test (3.1): SPA size at 0.05 | 0.0525 | 0.0504 to 0.0546 | 400 | upper bound ≤ 0.06 | yes | pass |
| M3 | hedge-aware test (3.1): SPA size at 0.001 (pooled) | 0.0012 | 0.0010 to 0.0014 | 182324 | upper bound ≤ 0.0015 | yes | pass |
| M3 | hedge-aware test (3.1): Romano-Wolf FWER at 0.05 | 0.0520 | 0.0499 to 0.0541 | 400 | upper bound ≤ 0.06 | yes | pass |
| M3 | hedge-aware test (3.1): SPA size at 0.05, lower p-value | 0.0571 | 0.0550 to 0.0593 | 400 | - | no | reported |
| M3 | hedge-aware test (3.1): SPA size at 0.05, upper p-value | 0.0525 | 0.0504 to 0.0546 | 400 | - | no | reported |
| M3 | 3.0 test on the estimated hedge: SPA size at 0.2 | 0.2553 | 0.2491 to 0.2614 | 400 | - | no | reported |
| M3 | 3.0 test on the estimated hedge: SPA size at 0.05 | 0.0788 | 0.0756 to 0.0820 | 400 | - | no | reported |
| M3 | 3.0 test on the estimated hedge: SPA size at 0.001 (pooled) | 0.0027 | 0.0024 to 0.0030 | 182324 | - | no | reported |
| M3 | 3.0 test on the estimated hedge: Romano-Wolf FWER at 0.05 | 0.0779 | 0.0747 to 0.0811 | 400 | - | no | reported |
| M3 | 3.0 test on the estimated hedge: SPA size at 0.05, lower p-value | 0.0869 | 0.0835 to 0.0903 | 400 | - | no | reported |
| M3 | 3.0 test on the estimated hedge: SPA size at 0.05, upper p-value | 0.0786 | 0.0754 to 0.0818 | 400 | - | no | reported |
| M3 | 3.0 test on the true hedged returns (oracle): SPA size at 0.2 | 0.2188 | 0.2135 to 0.2242 | 400 | - | no | reported |
| M3 | 3.0 test on the true hedged returns (oracle): SPA size at 0.05 | 0.0603 | 0.0579 to 0.0626 | 400 | - | no | reported |
| M3 | 3.0 test on the true hedged returns (oracle): SPA size at 0.001 (pooled) | 0.0017 | 0.0015 to 0.0019 | 182324 | - | no | reported |
| M3 | 3.0 test on the true hedged returns (oracle): Romano-Wolf FWER at 0.05 | 0.0597 | 0.0573 to 0.0620 | 400 | - | no | reported |
| M3 | 3.0 test on the true hedged returns (oracle): SPA size at 0.05, lower p-value | 0.0658 | 0.0633 to 0.0682 | 400 | - | no | reported |
| M3 | 3.0 test on the true hedged returns (oracle): SPA size at 0.05, upper p-value | 0.0602 | 0.0579 to 0.0626 | 400 | - | no | reported |
| M3 | paired difference at 0.2: hedge-aware test (3.1) minus the oracle | -0.0113 | -0.0127 to -0.0099 | 400 | - | no | reported |
| M3 | paired difference at 0.2: 3.0 test on the estimated hedge minus the oracle | 0.0364 | 0.0334 to 0.0394 | 400 | - | no | reported |
| M3 | paired difference at 0.2: hedge-aware test minus the 3.0 test on the estimated hedge | -0.0477 | -0.0502 to -0.0452 | 400 | - | no | reported |
| M3 | paired difference at 0.05: hedge-aware test (3.1) minus the oracle | -0.0077 | -0.0086 to -0.0069 | 400 | - | no | reported |
| M3 | paired difference at 0.05: 3.0 test on the estimated hedge minus the oracle | 0.0185 | 0.0166 to 0.0204 | 400 | - | no | reported |
| M3 | paired difference at 0.05: hedge-aware test minus the 3.0 test on the estimated hedge | -0.0262 | -0.0280 to -0.0245 | 400 | - | no | reported |
| precision | 95% half-width of the hedge-aware size at 0.2 | 0.0052 | - | 400 | at most 0.02 (SIM_PREREG_v2 section 6) | no | met |
| precision | 95% half-width of the hedge-aware size at 0.05 | 0.0021 | - | 400 | at most 0.01 (SIM_PREREG_v2 section 6) | no | met |
| cost | seconds per replication | 286.2543 | - | 400 | - | no | reported |
| cost | mean bootstrap resamples per family, hedge-aware test (3.1) | 2181.9834 | - | 400 | - | no | reported |
| cost | mean bootstrap resamples per family, 3.0 test on the estimated hedge | 2514.0195 | - | 400 | - | no | reported |
| cost | mean bootstrap resamples per family, 3.0 test on the true hedged returns (oracle) | 2280.3340 | - | 400 | - | no | reported |
| info | families per replication | 480.3200 | - | 400 | - | no | reported |

### D07bh at STD: serial correlation -0.2, with an estimated core hedge (400 of 400 replications)

| metric | what | estimate | 95% interval | n | threshold | required here | verdict |
|---|---|---|---|---|---|---|---|
| M3 | hedge-aware test (3.1): SPA size at 0.2 | 0.1889 | 0.1826 to 0.1951 | 400 | upper bound ≤ 0.22 | yes | pass |
| M3 | hedge-aware test (3.1): SPA size at 0.05 | 0.0427 | 0.0405 to 0.0449 | 400 | upper bound ≤ 0.06 | yes | pass |
| M3 | hedge-aware test (3.1): SPA size at 0.001 (pooled) | 0.0007 | 0.0005 to 0.0008 | 182470 | upper bound ≤ 0.0015 | yes | pass |
| M3 | hedge-aware test (3.1): Romano-Wolf FWER at 0.05 | 0.0423 | 0.0401 to 0.0445 | 400 | upper bound ≤ 0.06 | yes | pass |
| M3 | hedge-aware test (3.1): SPA size at 0.05, lower p-value | 0.0482 | 0.0459 to 0.0505 | 400 | - | no | reported |
| M3 | hedge-aware test (3.1): SPA size at 0.05, upper p-value | 0.0426 | 0.0404 to 0.0448 | 400 | - | no | reported |
| M3 | 3.0 test on the estimated hedge: SPA size at 0.2 | 0.2547 | 0.2470 to 0.2624 | 400 | - | no | reported |
| M3 | 3.0 test on the estimated hedge: SPA size at 0.05 | 0.0758 | 0.0721 to 0.0796 | 400 | - | no | reported |
| M3 | 3.0 test on the estimated hedge: SPA size at 0.001 (pooled) | 0.0024 | 0.0021 to 0.0027 | 182470 | - | no | reported |
| M3 | 3.0 test on the estimated hedge: Romano-Wolf FWER at 0.05 | 0.0749 | 0.0712 to 0.0785 | 400 | - | no | reported |
| M3 | 3.0 test on the estimated hedge: SPA size at 0.05, lower p-value | 0.0854 | 0.0815 to 0.0894 | 400 | - | no | reported |
| M3 | 3.0 test on the estimated hedge: SPA size at 0.05, upper p-value | 0.0756 | 0.0718 to 0.0793 | 400 | - | no | reported |
| M3 | 3.0 test on the true hedged returns (oracle): SPA size at 0.2 | 0.2030 | 0.1962 to 0.2098 | 400 | - | no | reported |
| M3 | 3.0 test on the true hedged returns (oracle): SPA size at 0.05 | 0.0508 | 0.0481 to 0.0534 | 400 | - | no | reported |
| M3 | 3.0 test on the true hedged returns (oracle): SPA size at 0.001 (pooled) | 0.0010 | 0.0008 to 0.0012 | 182470 | - | no | reported |
| M3 | 3.0 test on the true hedged returns (oracle): Romano-Wolf FWER at 0.05 | 0.0503 | 0.0477 to 0.0529 | 400 | - | no | reported |
| M3 | 3.0 test on the true hedged returns (oracle): SPA size at 0.05, lower p-value | 0.0577 | 0.0550 to 0.0605 | 400 | - | no | reported |
| M3 | 3.0 test on the true hedged returns (oracle): SPA size at 0.05, upper p-value | 0.0507 | 0.0480 to 0.0533 | 400 | - | no | reported |
| M3 | paired difference at 0.2: hedge-aware test (3.1) minus the oracle | -0.0142 | -0.0160 to -0.0124 | 400 | - | no | reported |
| M3 | paired difference at 0.2: 3.0 test on the estimated hedge minus the oracle | 0.0517 | 0.0478 to 0.0556 | 400 | - | no | reported |
| M3 | paired difference at 0.2: hedge-aware test minus the 3.0 test on the estimated hedge | -0.0658 | -0.0691 to -0.0626 | 400 | - | no | reported |
| M3 | paired difference at 0.05: hedge-aware test (3.1) minus the oracle | -0.0081 | -0.0092 to -0.0070 | 400 | - | no | reported |
| M3 | paired difference at 0.05: 3.0 test on the estimated hedge minus the oracle | 0.0251 | 0.0226 to 0.0275 | 400 | - | no | reported |
| M3 | paired difference at 0.05: hedge-aware test minus the 3.0 test on the estimated hedge | -0.0331 | -0.0354 to -0.0309 | 400 | - | no | reported |
| precision | 95% half-width of the hedge-aware size at 0.2 | 0.0063 | - | 400 | at most 0.02 (SIM_PREREG_v2 section 6) | no | met |
| precision | 95% half-width of the hedge-aware size at 0.05 | 0.0022 | - | 400 | at most 0.01 (SIM_PREREG_v2 section 6) | no | met |
| cost | seconds per replication | 308.1354 | - | 400 | - | no | reported |
| cost | mean bootstrap resamples per family, hedge-aware test (3.1) | 2082.1334 | - | 400 | - | no | reported |
| cost | mean bootstrap resamples per family, 3.0 test on the estimated hedge | 2521.4132 | - | 400 | - | no | reported |
| cost | mean bootstrap resamples per family, 3.0 test on the true hedged returns (oracle) | 2208.6526 | - | 400 | - | no | reported |
| info | families per replication | 479.9200 | - | 400 | - | no | reported |

### D08h at STD: historical selection bias, with an estimated core hedge (400 of 400 replications)

| metric | what | estimate | 95% interval | n | threshold | required here | verdict |
|---|---|---|---|---|---|---|---|
| M3 | hedge-aware test (3.1): SPA size at 0.2 | 0.1897 | 0.1841 to 0.1953 | 400 | upper bound ≤ 0.22 | yes | pass |
| M3 | hedge-aware test (3.1): SPA size at 0.05 | 0.0448 | 0.0426 to 0.0469 | 400 | upper bound ≤ 0.06 | yes | pass |
| M3 | hedge-aware test (3.1): SPA size at 0.001 (pooled) | 0.0008 | 0.0006 to 0.0010 | 125684 | upper bound ≤ 0.0015 | yes | pass |
| M3 | hedge-aware test (3.1): Romano-Wolf FWER at 0.05 | 0.0429 | 0.0408 to 0.0449 | 400 | upper bound ≤ 0.06 | yes | pass |
| M3 | hedge-aware test (3.1): SPA size at 0.05, lower p-value | 0.0498 | 0.0475 to 0.0521 | 400 | - | no | reported |
| M3 | hedge-aware test (3.1): SPA size at 0.05, upper p-value | 0.0447 | 0.0425 to 0.0469 | 400 | - | no | reported |
| M3 | 3.0 test on the estimated hedge: SPA size at 0.2 | 0.2446 | 0.2377 to 0.2515 | 400 | - | no | reported |
| M3 | 3.0 test on the estimated hedge: SPA size at 0.05 | 0.0725 | 0.0690 to 0.0760 | 400 | - | no | reported |
| M3 | 3.0 test on the estimated hedge: SPA size at 0.001 (pooled) | 0.0025 | 0.0021 to 0.0028 | 125684 | - | no | reported |
| M3 | 3.0 test on the estimated hedge: Romano-Wolf FWER at 0.05 | 0.0691 | 0.0658 to 0.0724 | 400 | - | no | reported |
| M3 | 3.0 test on the estimated hedge: SPA size at 0.05, lower p-value | 0.0810 | 0.0773 to 0.0848 | 400 | - | no | reported |
| M3 | 3.0 test on the estimated hedge: SPA size at 0.05, upper p-value | 0.0723 | 0.0688 to 0.0758 | 400 | - | no | reported |
| M3 | 3.0 test on the true hedged returns (oracle): SPA size at 0.2 | 0.2004 | 0.1944 to 0.2063 | 400 | - | no | reported |
| M3 | 3.0 test on the true hedged returns (oracle): SPA size at 0.05 | 0.0519 | 0.0494 to 0.0543 | 400 | - | no | reported |
| M3 | 3.0 test on the true hedged returns (oracle): SPA size at 0.001 (pooled) | 0.0011 | 0.0009 to 0.0013 | 125684 | - | no | reported |
| M3 | 3.0 test on the true hedged returns (oracle): Romano-Wolf FWER at 0.05 | 0.0500 | 0.0476 to 0.0523 | 400 | - | no | reported |
| M3 | 3.0 test on the true hedged returns (oracle): SPA size at 0.05, lower p-value | 0.0580 | 0.0554 to 0.0606 | 400 | - | no | reported |
| M3 | 3.0 test on the true hedged returns (oracle): SPA size at 0.05, upper p-value | 0.0518 | 0.0494 to 0.0543 | 400 | - | no | reported |
| M3 | paired difference at 0.2: hedge-aware test (3.1) minus the oracle | -0.0107 | -0.0124 to -0.0089 | 400 | - | no | reported |
| M3 | paired difference at 0.2: 3.0 test on the estimated hedge minus the oracle | 0.0442 | 0.0406 to 0.0479 | 400 | - | no | reported |
| M3 | paired difference at 0.2: hedge-aware test minus the 3.0 test on the estimated hedge | -0.0549 | -0.0578 to -0.0520 | 400 | - | no | reported |
| M3 | paired difference at 0.05: hedge-aware test (3.1) minus the oracle | -0.0071 | -0.0082 to -0.0061 | 400 | - | no | reported |
| M3 | paired difference at 0.05: 3.0 test on the estimated hedge minus the oracle | 0.0206 | 0.0184 to 0.0228 | 400 | - | no | reported |
| M3 | paired difference at 0.05: hedge-aware test minus the 3.0 test on the estimated hedge | -0.0277 | -0.0297 to -0.0257 | 400 | - | no | reported |
| precision | 95% half-width of the hedge-aware size at 0.2 | 0.0056 | - | 400 | at most 0.02 (SIM_PREREG_v2 section 6) | no | met |
| precision | 95% half-width of the hedge-aware size at 0.05 | 0.0022 | - | 400 | at most 0.01 (SIM_PREREG_v2 section 6) | no | met |
| cost | seconds per replication | 537.1635 | - | 400 | - | no | reported |
| cost | mean bootstrap resamples per family, hedge-aware test (3.1) | 4068.3513 | - | 400 | - | no | reported |
| cost | mean bootstrap resamples per family, 3.0 test on the estimated hedge | 4395.1077 | - | 400 | - | no | reported |
| cost | mean bootstrap resamples per family, 3.0 test on the true hedged returns (oracle) | 4232.4828 | - | 400 | - | no | reported |
| info | families per replication | 481.6675 | - | 400 | - | no | reported |

## 2. The analytic hierarchical model (HB scenarios)

### D01 at HB: no edges (400 of 400 replications)

| metric | what | estimate | 95% interval | n | threshold | required here | verdict |
|---|---|---|---|---|---|---|---|
| M12 | reviews not computed (a fit fails the grid gate), of 16000 | 0.0000 | - | 16000 | exactly 0 | yes | pass |
| fit | largest posterior mass on the ends of the grid of μ_A, any fit of any review | 0.0002 | - | 16000 | gate: at most 0.01 | no | reported |
| info | review calendar | - | - | 400 | - | no | a review every 63 trading days (40 reviews a replication); M7 and M9 read at years 2, 4, 7, 10 |
| M7 | year 2: share with a true edge among families with Π^min ≥ 0.8 (0 family observations) | - | - | 0 | - | no | reported |
| M7 | year 2: share with a true edge among families with Π^min ≥ 0.4 (4 family observations) | 0.0000 | 0.0000 to 0.0000 | 4 | - | no | reported |
| M7 | year 2: expected calibration error of the central model | 0.0453 | 0.0437 to 0.0469 | 20000 | - | no | reported |
| M7 | year 2: share of family evaluations with Π^min ≥ 0.80 (no edges exist) | 0.0000 | 0.0000 to 0.0000 | 20000 | - | no | reported |
| M9 | year 2: bias of the model's Sharpe ratio, Promising or higher, candidate (i) (18 obs.) | 0.7195 | 0.3050 to 1.1860 | 18 | - | no | reported |
| M9 | year 2: bias of the naive estimate, Promising or higher, candidate (i) | 0.6700 | 0.5519 to 0.7789 | 18 | - | no | reported |
| M9 | year 2: bias of the model's Sharpe ratio, Statistically supported or higher, candidate (i) (0 obs.) | - | - | 0 | - | no | reported |
| M9 | year 2: bias of the naive estimate, Statistically supported or higher, candidate (i) | - | - | 0 | - | no | reported |
| M9 | year 2: bias of the model's Sharpe ratio, Promising or higher, candidate (ii) (6 obs.) | 1.8697 | 1.0433 to 2.5973 | 6 | - | no | reported |
| M9 | year 2: bias of the naive estimate, Promising or higher, candidate (ii) | 0.4364 | 0.3185 to 0.5754 | 6 | - | no | reported |
| M9 | year 2: bias of the model's Sharpe ratio, Statistically supported or higher, candidate (ii) (0 obs.) | - | - | 0 | - | no | reported |
| M9 | year 2: bias of the naive estimate, Statistically supported or higher, candidate (ii) | - | - | 0 | - | no | reported |
| M7 | year 4: share with a true edge among families with Π^min ≥ 0.8 (1 family observations) | 0.0000 | 0.0000 to 0.0000 | 1 | lower bound ≥ 0.7 | yes | not evaluated: fewer than 200 observations |
| M7 | year 4: share with a true edge among families with Π^min ≥ 0.4 (5 family observations) | 0.0000 | 0.0000 to 0.0000 | 5 | lower bound ≥ 0.3 | yes | not evaluated: fewer than 200 observations |
| M7 | year 4: expected calibration error of the central model | 0.0361 | 0.0351 to 0.0371 | 40000 | upper bound ≤ 0.1 | yes | pass |
| M7 | year 4: share of family evaluations with Π^min ≥ 0.80 (no edges exist) | 0.0000 | 0.0000 to 0.0001 | 40000 | upper bound ≤ 0.01 | yes | pass |
| M9 | year 4: bias of the model's Sharpe ratio, Promising or higher, candidate (i) (25 obs.) | 0.7396 | 0.4688 to 1.0239 | 25 | upper bound ≤ +0.1 and lower bound ≥ -0.25 | yes | not evaluated: fewer than 200 observations |
| M9 | year 4: bias of the naive estimate, Promising or higher, candidate (i) | 0.7121 | 0.6011 to 0.8206 | 25 | - | no | reported |
| M9 | year 4: bias of the model's Sharpe ratio, Statistically supported or higher, candidate (i) (0 obs.) | - | - | 0 | upper bound ≤ +0.1 and lower bound ≥ -0.25 | yes | not evaluated: fewer than 200 observations |
| M9 | year 4: bias of the naive estimate, Statistically supported or higher, candidate (i) | - | - | 0 | - | no | reported |
| M9 | year 4: bias of the model's Sharpe ratio, Promising or higher, candidate (ii) (12 obs.) | 1.3391 | 1.0608 to 1.6822 | 12 | upper bound ≤ +0.1 and lower bound ≥ -0.25 | yes | not evaluated: fewer than 200 observations |
| M9 | year 4: bias of the naive estimate, Promising or higher, candidate (ii) | 0.5442 | 0.4013 to 0.6784 | 12 | - | no | reported |
| M9 | year 4: bias of the model's Sharpe ratio, Statistically supported or higher, candidate (ii) (0 obs.) | - | - | 0 | upper bound ≤ +0.1 and lower bound ≥ -0.25 | yes | not evaluated: fewer than 200 observations |
| M9 | year 4: bias of the naive estimate, Statistically supported or higher, candidate (ii) | - | - | 0 | - | no | reported |
| M7 | year 7: share with a true edge among families with Π^min ≥ 0.8 (0 family observations) | - | - | 0 | - | no | reported |
| M7 | year 7: share with a true edge among families with Π^min ≥ 0.4 (6 family observations) | 0.0000 | 0.0000 to 0.0000 | 6 | - | no | reported |
| M7 | year 7: expected calibration error of the central model | 0.0304 | 0.0298 to 0.0312 | 68000 | - | no | reported |
| M7 | year 7: share of family evaluations with Π^min ≥ 0.80 (no edges exist) | 0.0000 | 0.0000 to 0.0000 | 68000 | - | no | reported |
| M9 | year 7: bias of the model's Sharpe ratio, Promising or higher, candidate (i) (24 obs.) | 0.9071 | 0.6495 to 1.1797 | 24 | - | no | reported |
| M9 | year 7: bias of the naive estimate, Promising or higher, candidate (i) | 0.7271 | 0.6424 to 0.8068 | 24 | - | no | reported |
| M9 | year 7: bias of the model's Sharpe ratio, Statistically supported or higher, candidate (i) (1 obs.) | 1.5713 | 1.5713 to 1.5713 | 1 | - | no | reported |
| M9 | year 7: bias of the naive estimate, Statistically supported or higher, candidate (i) | 0.8150 | 0.8150 to 0.8150 | 1 | - | no | reported |
| M9 | year 7: bias of the model's Sharpe ratio, Promising or higher, candidate (ii) (17 obs.) | 1.2168 | 0.9483 to 1.4674 | 17 | - | no | reported |
| M9 | year 7: bias of the naive estimate, Promising or higher, candidate (ii) | 0.6584 | 0.5696 to 0.7386 | 17 | - | no | reported |
| M9 | year 7: bias of the model's Sharpe ratio, Statistically supported or higher, candidate (ii) (1 obs.) | 1.5713 | 1.5713 to 1.5713 | 1 | - | no | reported |
| M9 | year 7: bias of the naive estimate, Statistically supported or higher, candidate (ii) | 0.8150 | 0.8150 to 0.8150 | 1 | - | no | reported |
| M7 | year 10: share with a true edge among families with Π^min ≥ 0.8 (0 family observations) | - | - | 0 | lower bound ≥ 0.7 | yes | not evaluated: fewer than 200 observations |
| M7 | year 10: share with a true edge among families with Π^min ≥ 0.4 (7 family observations) | 0.0000 | 0.0000 to 0.0000 | 7 | lower bound ≥ 0.3 | yes | not evaluated: fewer than 200 observations |
| M7 | year 10: expected calibration error of the central model | 0.0262 | 0.0256 to 0.0271 | 96000 | upper bound ≤ 0.1 | yes | pass |
| M7 | year 10: share of family evaluations with Π^min ≥ 0.80 (no edges exist) | 0.0000 | 0.0000 to 0.0000 | 96000 | upper bound ≤ 0.01 | yes | pass |
| M9 | year 10: bias of the model's Sharpe ratio, Promising or higher, candidate (i) (25 obs.) | 0.9605 | 0.7228 to 1.2197 | 25 | upper bound ≤ +0.1 and lower bound ≥ -0.25 | yes | not evaluated: fewer than 200 observations |
| M9 | year 10: bias of the naive estimate, Promising or higher, candidate (i) | 0.6444 | 0.5371 to 0.7430 | 25 | - | no | reported |
| M9 | year 10: bias of the model's Sharpe ratio, Statistically supported or higher, candidate (i) (0 obs.) | - | - | 0 | upper bound ≤ +0.1 and lower bound ≥ -0.25 | yes | not evaluated: fewer than 200 observations |
| M9 | year 10: bias of the naive estimate, Statistically supported or higher, candidate (i) | - | - | 0 | - | no | reported |
| M9 | year 10: bias of the model's Sharpe ratio, Promising or higher, candidate (ii) (18 obs.) | 1.2574 | 1.0686 to 1.4692 | 18 | upper bound ≤ +0.1 and lower bound ≥ -0.25 | yes | not evaluated: fewer than 200 observations |
| M9 | year 10: bias of the naive estimate, Promising or higher, candidate (ii) | 0.5692 | 0.4496 to 0.6828 | 18 | - | no | reported |
| M9 | year 10: bias of the model's Sharpe ratio, Statistically supported or higher, candidate (ii) (0 obs.) | - | - | 0 | upper bound ≤ +0.1 and lower bound ≥ -0.25 | yes | not evaluated: fewer than 200 observations |
| M9 | year 10: bias of the naive estimate, Statistically supported or higher, candidate (ii) | - | - | 0 | - | no | reported |
| M8 | premature elimination: families with a true edge that end dormant, candidate (i) | - | - | 0 | upper bound ≤ 0.1 | yes | no data |
| info | at the end, candidate (i): passed screening / Promising / supported / dormant (means) | - | - | 400 | - | no | 0.2 / 0.1 / 0.0 / 37.4 |
| M8 | premature elimination: families with a true edge that end dormant, candidate (ii) | - | - | 0 | upper bound ≤ 0.1 | yes | no data |
| info | at the end, candidate (ii): passed screening / Promising / supported / dormant (means) | - | - | 400 | - | no | 0.0 / 0.0 / 0.0 / 37.4 |
| cost | seconds per replication | 491.0525 | - | 400 | - | no | reported |
| cost | year 2: seconds for the six fits of a review (50 families) | 15.8963 | - | 400 | - | no | reported |
| info | year 2: common share r of the forward estimates' variance | 0.0728 | - | 400 | - | no | reported |
| info | year 2: posterior means under S0 of μ_A / τ_A / ψ / the classes' ρ (means over reviews) | - | - | 400 | - | no | 0.023 / 0.090 / 1.065 / 0.38, 0.38, 0.37 |
| cost | year 4: seconds for the six fits of a review (100 families) | 9.8702 | - | 400 | - | no | reported |
| info | year 4: common share r of the forward estimates' variance | 0.0683 | - | 400 | - | no | reported |
| info | year 4: posterior means under S0 of μ_A / τ_A / ψ / the classes' ρ (means over reviews) | - | - | 400 | - | no | 0.017 / 0.067 / 1.054 / 0.36, 0.36, 0.36 |
| cost | year 7: seconds for the six fits of a review (170 families) | 7.0238 | - | 400 | - | no | reported |
| info | year 7: common share r of the forward estimates' variance | 0.0683 | - | 400 | - | no | reported |
| info | year 7: posterior means under S0 of μ_A / τ_A / ψ / the classes' ρ (means over reviews) | - | - | 400 | - | no | 0.013 / 0.054 / 1.053 / 0.34, 0.34, 0.34 |
| cost | year 10: seconds for the six fits of a review (240 families) | 5.8763 | - | 400 | - | no | reported |
| info | year 10: common share r of the forward estimates' variance | 0.0688 | - | 400 | - | no | reported |
| info | year 10: posterior means under S0 of μ_A / τ_A / ψ / the classes' ρ (means over reviews) | - | - | 400 | - | no | 0.006 / 0.047 / 1.053 / 0.32, 0.32, 0.32 |
| cost | attention: reviews written per replication, candidate (i) (of 5080 family-reviews; a family dormant before and after a date needs none) | 4533.3825 | 4513.8580 to 4552.9070 | 400 | - | no | reported |
| cost | attention: share of the families with no edge of at least θ_min that are dormant at the end, candidate (i) | 0.1556 | 0.1499 to 0.1614 | 96000 | - | no | reported |
| info | year 2: families dormant after the review / reviews written / families evaluated (means), candidate (i) | - | - | 400 | - | no | 1.5 / 48.9 / 50.0 |
| info | year 4: families dormant after the review / reviews written / families evaluated (means), candidate (i) | - | - | 400 | - | no | 7.9 / 93.1 / 100.0 |
| info | year 7: families dormant after the review / reviews written / families evaluated (means), candidate (i) | - | - | 400 | - | no | 22.0 / 149.7 / 170.0 |
| info | year 10: families dormant after the review / reviews written / families evaluated (means), candidate (i) | - | - | 400 | - | no | 37.4 / 202.7 / 240.0 |
| cost | attention: reviews written per replication, candidate (ii) (of 5080 family-reviews; a family dormant before and after a date needs none) | 4533.6250 | 4514.0841 to 4553.1659 | 400 | - | no | reported |
| cost | attention: share of the families with no edge of at least θ_min that are dormant at the end, candidate (ii) | 0.1556 | 0.1499 to 0.1614 | 96000 | - | no | reported |
| info | dormancy rule | - | - | 400 | - | no | protocol-3.1-section-9.1-forward-record |
| cost | seconds per replication spent on the model (estimates, six fits at every review, forecasts) | 473.2925 | - | 400 | - | no | reported |
| cost | of which the dormancy forecasts | 32.7278 | - | 400 | - | no | reported |
| cost | seconds for the six fits of a review, mean over every review | 10.9556 | - | 16000 | - | no | reported |
| info | model | - | - | 400 | - | no | analytic-normal-normal-3.1 |

### D02 at HB: rare edges (400 of 400 replications)

| metric | what | estimate | 95% interval | n | threshold | required here | verdict |
|---|---|---|---|---|---|---|---|
| M12 | reviews not computed (a fit fails the grid gate), of 16000 | 0.0000 | - | 16000 | exactly 0 | yes | pass |
| fit | largest posterior mass on the ends of the grid of μ_A, any fit of any review | 0.0000 | - | 16000 | gate: at most 0.01 | no | reported |
| info | review calendar | - | - | 400 | - | no | a review every 63 trading days (40 reviews a replication); M7 and M9 read at years 2, 4, 7, 10 |
| M7 | year 2: share with a true edge among families with Π^min ≥ 0.8 (1 family observations) | 1.0000 | 1.0000 to 1.0000 | 1 | - | no | reported |
| M7 | year 2: share with a true edge among families with Π^min ≥ 0.4 (21 family observations) | 0.9048 | 0.7500 to 1.0000 | 21 | - | no | reported |
| M7 | year 2: expected calibration error of the central model | 0.0302 | 0.0281 to 0.0323 | 20000 | - | no | reported |
| M9 | year 2: bias of the model's Sharpe ratio, Promising or higher, candidate (i) (96 obs.) | -0.4027 | -0.5001 to -0.3057 | 96 | - | no | reported |
| M9 | year 2: bias of the naive estimate, Promising or higher, candidate (i) | 0.4790 | 0.4022 to 0.5495 | 96 | - | no | reported |
| M9 | year 2: bias of the model's Sharpe ratio, Statistically supported or higher, candidate (i) (1 obs.) | -0.1908 | -0.1908 to -0.1908 | 1 | - | no | reported |
| M9 | year 2: bias of the naive estimate, Statistically supported or higher, candidate (i) | -0.2450 | -0.2450 to -0.2450 | 1 | - | no | reported |
| M9 | year 2: bias of the model's Sharpe ratio, Promising or higher, candidate (ii) (30 obs.) | -0.2437 | -0.4630 to 0.0091 | 30 | - | no | reported |
| M9 | year 2: bias of the naive estimate, Promising or higher, candidate (ii) | 0.3155 | 0.1819 to 0.4397 | 30 | - | no | reported |
| M9 | year 2: bias of the model's Sharpe ratio, Statistically supported or higher, candidate (ii) (0 obs.) | - | - | 0 | - | no | reported |
| M9 | year 2: bias of the naive estimate, Statistically supported or higher, candidate (ii) | - | - | 0 | - | no | reported |
| M7 | year 4: share with a true edge among families with Π^min ≥ 0.8 (7 family observations) | 1.0000 | 1.0000 to 1.0000 | 7 | lower bound ≥ 0.7 | yes | not evaluated: fewer than 200 observations |
| M7 | year 4: share with a true edge among families with Π^min ≥ 0.4 (60 family observations) | 0.9333 | 0.8750 to 0.9851 | 60 | lower bound ≥ 0.3 | yes | not evaluated: fewer than 200 observations |
| M7 | year 4: expected calibration error of the central model | 0.0241 | 0.0224 to 0.0257 | 40000 | upper bound ≤ 0.1 | yes | pass |
| M9 | year 4: bias of the model's Sharpe ratio, Promising or higher, candidate (i) (142 obs.) | -0.1922 | -0.2970 to -0.0867 | 142 | upper bound ≤ +0.1 and lower bound ≥ -0.25 | yes | not evaluated: fewer than 200 observations |
| M9 | year 4: bias of the naive estimate, Promising or higher, candidate (i) | 0.4382 | 0.3767 to 0.4997 | 142 | - | no | reported |
| M9 | year 4: bias of the model's Sharpe ratio, Statistically supported or higher, candidate (i) (8 obs.) | -0.0523 | -0.3691 to 0.3998 | 8 | upper bound ≤ +0.1 and lower bound ≥ -0.25 | yes | not evaluated: fewer than 200 observations |
| M9 | year 4: bias of the naive estimate, Statistically supported or higher, candidate (i) | 0.1344 | -0.0900 to 0.3755 | 8 | - | no | reported |
| M9 | year 4: bias of the model's Sharpe ratio, Promising or higher, candidate (ii) (82 obs.) | -0.0481 | -0.2113 to 0.1102 | 82 | upper bound ≤ +0.1 and lower bound ≥ -0.25 | yes | not evaluated: fewer than 200 observations |
| M9 | year 4: bias of the naive estimate, Promising or higher, candidate (ii) | 0.3227 | 0.2501 to 0.3934 | 82 | - | no | reported |
| M9 | year 4: bias of the model's Sharpe ratio, Statistically supported or higher, candidate (ii) (8 obs.) | -0.0523 | -0.3691 to 0.3998 | 8 | upper bound ≤ +0.1 and lower bound ≥ -0.25 | yes | not evaluated: fewer than 200 observations |
| M9 | year 4: bias of the naive estimate, Statistically supported or higher, candidate (ii) | 0.1344 | -0.0900 to 0.3755 | 8 | - | no | reported |
| M7 | year 7: share with a true edge among families with Π^min ≥ 0.8 (21 family observations) | 0.9524 | 0.8333 to 1.0000 | 21 | - | no | reported |
| M7 | year 7: share with a true edge among families with Π^min ≥ 0.4 (123 family observations) | 0.9512 | 0.9083 to 0.9843 | 123 | - | no | reported |
| M7 | year 7: expected calibration error of the central model | 0.0189 | 0.0178 to 0.0203 | 68000 | - | no | reported |
| M9 | year 7: bias of the model's Sharpe ratio, Promising or higher, candidate (i) (250 obs.) | -0.1639 | -0.2293 to -0.0979 | 250 | - | no | reported |
| M9 | year 7: bias of the naive estimate, Promising or higher, candidate (i) | 0.3762 | 0.3325 to 0.4189 | 250 | - | no | reported |
| M9 | year 7: bias of the model's Sharpe ratio, Statistically supported or higher, candidate (i) (33 obs.) | 0.0783 | -0.0667 to 0.2542 | 33 | - | no | reported |
| M9 | year 7: bias of the naive estimate, Statistically supported or higher, candidate (i) | 0.2129 | 0.1249 to 0.3098 | 33 | - | no | reported |
| M9 | year 7: bias of the model's Sharpe ratio, Promising or higher, candidate (ii) (183 obs.) | -0.0553 | -0.1295 to 0.0250 | 183 | - | no | reported |
| M9 | year 7: bias of the naive estimate, Promising or higher, candidate (ii) | 0.2916 | 0.2493 to 0.3348 | 183 | - | no | reported |
| M9 | year 7: bias of the model's Sharpe ratio, Statistically supported or higher, candidate (ii) (32 obs.) | 0.1018 | -0.0474 to 0.2834 | 32 | - | no | reported |
| M9 | year 7: bias of the naive estimate, Statistically supported or higher, candidate (ii) | 0.2202 | 0.1309 to 0.3170 | 32 | - | no | reported |
| M7 | year 10: share with a true edge among families with Π^min ≥ 0.8 (40 family observations) | 1.0000 | 1.0000 to 1.0000 | 40 | lower bound ≥ 0.7 | yes | not evaluated: fewer than 200 observations |
| M7 | year 10: share with a true edge among families with Π^min ≥ 0.4 (198 family observations) | 0.9545 | 0.9222 to 0.9813 | 198 | lower bound ≥ 0.3 | yes | not evaluated: fewer than 200 observations |
| M7 | year 10: expected calibration error of the central model | 0.0160 | 0.0150 to 0.0172 | 96000 | upper bound ≤ 0.1 | yes | pass |
| M9 | year 10: bias of the model's Sharpe ratio, Promising or higher, candidate (i) (340 obs.) | -0.0880 | -0.1407 to -0.0318 | 340 | upper bound ≤ +0.1 and lower bound ≥ -0.25 | yes | pass |
| M9 | year 10: bias of the naive estimate, Promising or higher, candidate (i) | 0.3236 | 0.2866 to 0.3589 | 340 | - | no | reported |
| M9 | year 10: bias of the model's Sharpe ratio, Statistically supported or higher, candidate (i) (60 obs.) | 0.1051 | 0.0156 to 0.1986 | 60 | upper bound ≤ +0.1 and lower bound ≥ -0.25 | yes | not evaluated: fewer than 200 observations |
| M9 | year 10: bias of the naive estimate, Statistically supported or higher, candidate (i) | 0.2772 | 0.2008 to 0.3553 | 60 | - | no | reported |
| M9 | year 10: bias of the model's Sharpe ratio, Promising or higher, candidate (ii) (287 obs.) | -0.0103 | -0.0668 to 0.0473 | 287 | upper bound ≤ +0.1 and lower bound ≥ -0.25 | yes | pass |
| M9 | year 10: bias of the naive estimate, Promising or higher, candidate (ii) | 0.2895 | 0.2539 to 0.3250 | 287 | - | no | reported |
| M9 | year 10: bias of the model's Sharpe ratio, Statistically supported or higher, candidate (ii) (59 obs.) | 0.1115 | 0.0189 to 0.2067 | 59 | upper bound ≤ +0.1 and lower bound ≥ -0.25 | yes | not evaluated: fewer than 200 observations |
| M9 | year 10: bias of the naive estimate, Statistically supported or higher, candidate (ii) | 0.2794 | 0.2018 to 0.3593 | 59 | - | no | reported |
| M8 | premature elimination: families with a true edge that end dormant, candidate (i) | 0.0137 | 0.0088 to 0.0193 | 1822 | upper bound ≤ 0.1 | yes | pass |
| info | at the end, candidate (i): passed screening / Promising / supported / dormant (means) | - | - | 400 | - | no | 1.2 / 0.8 / 0.1 / 36.2 |
| M8 | premature elimination: families with a true edge that end dormant, candidate (ii) | 0.0137 | 0.0088 to 0.0193 | 1822 | upper bound ≤ 0.1 | yes | pass |
| info | at the end, candidate (ii): passed screening / Promising / supported / dormant (means) | - | - | 400 | - | no | 0.1 / 0.7 / 0.1 / 36.2 |
| cost | seconds per replication | 544.2443 | - | 400 | - | no | reported |
| cost | year 2: seconds for the six fits of a review (50 families) | 17.3089 | - | 400 | - | no | reported |
| info | year 2: common share r of the forward estimates' variance | 0.0727 | - | 400 | - | no | reported |
| info | year 2: families with a true edge (393 observations): mean Π^min / mean Π under S0 / mean Π^max | - | - | 393 | - | no | 0.123 / 0.235 / 0.351 |
| info | year 2: families with a true edge: the most cautious model is S0 / S1 / S2 / S3 / S4 / S5 (shares) | - | - | 393 | - | no | 0.00 / 0.43 / 0.01 / 0.00 / 0.51 / 0.04 |
| info | year 2: families with a true edge: share Statistically supported / share dormant, candidate (i) | - | - | 393 | - | no | 0.003 / 0.013 |
| info | year 2: posterior means under S0 of μ_A / τ_A / ψ / the classes' ρ (means over reviews) | - | - | 400 | - | no | 0.011 / 0.095 / 1.067 / 0.38, 0.38, 0.38 |
| cost | year 4: seconds for the six fits of a review (100 families) | 11.1243 | - | 400 | - | no | reported |
| info | year 4: common share r of the forward estimates' variance | 0.0682 | - | 400 | - | no | reported |
| info | year 4: families with a true edge (760 observations): mean Π^min / mean Π under S0 / mean Π^max | - | - | 760 | - | no | 0.136 / 0.267 / 0.378 |
| info | year 4: families with a true edge: the most cautious model is S0 / S1 / S2 / S3 / S4 / S5 (shares) | - | - | 760 | - | no | 0.00 / 0.23 / 0.00 / 0.00 / 0.57 / 0.20 |
| info | year 4: families with a true edge: share Statistically supported / share dormant, candidate (i) | - | - | 760 | - | no | 0.011 / 0.017 |
| info | year 4: posterior means under S0 of μ_A / τ_A / ψ / the classes' ρ (means over reviews) | - | - | 400 | - | no | 0.001 / 0.071 / 1.055 / 0.38, 0.38, 0.39 |
| cost | year 7: seconds for the six fits of a review (170 families) | 7.9247 | - | 400 | - | no | reported |
| info | year 7: common share r of the forward estimates' variance | 0.0682 | - | 400 | - | no | reported |
| info | year 7: families with a true edge (1263 observations): mean Π^min / mean Π under S0 / mean Π^max | - | - | 1263 | - | no | 0.148 / 0.315 / 0.414 |
| info | year 7: families with a true edge: the most cautious model is S0 / S1 / S2 / S3 / S4 / S5 (shares) | - | - | 1263 | - | no | 0.00 / 0.11 / 0.00 / 0.00 / 0.52 / 0.37 |
| info | year 7: families with a true edge: share Statistically supported / share dormant, candidate (i) | - | - | 1263 | - | no | 0.025 / 0.017 |
| info | year 7: posterior means under S0 of μ_A / τ_A / ψ / the classes' ρ (means over reviews) | - | - | 400 | - | no | -0.002 / 0.056 / 1.053 / 0.39, 0.39, 0.39 |
| cost | year 10: seconds for the six fits of a review (240 families) | 6.6420 | - | 400 | - | no | reported |
| info | year 10: common share r of the forward estimates' variance | 0.0686 | - | 400 | - | no | reported |
| info | year 10: families with a true edge (1822 observations): mean Π^min / mean Π under S0 / mean Π^max | - | - | 1822 | - | no | 0.145 / 0.350 / 0.437 |
| info | year 10: families with a true edge: the most cautious model is S0 / S1 / S2 / S3 / S4 / S5 (shares) | - | - | 1822 | - | no | 0.00 / 0.08 / 0.00 / 0.00 / 0.41 / 0.51 |
| info | year 10: families with a true edge: share Statistically supported / share dormant, candidate (i) | - | - | 1822 | - | no | 0.033 / 0.012 |
| info | year 10: posterior means under S0 of μ_A / τ_A / ψ / the classes' ρ (means over reviews) | - | - | 400 | - | no | -0.000 / 0.048 / 1.053 / 0.40, 0.40, 0.39 |
| cost | attention: reviews written per replication, candidate (i) (of 5080 family-reviews; a family dormant before and after a date needs none) | 4534.2425 | 4513.4334 to 4555.0516 | 400 | - | no | reported |
| cost | attention: share of the families with no edge of at least θ_min that are dormant at the end, candidate (i) | 0.1537 | 0.1474 to 0.1602 | 94178 | - | no | reported |
| info | year 2: families dormant after the review / reviews written / families evaluated (means), candidate (i) | - | - | 400 | - | no | 1.6 / 48.8 / 50.0 |
| info | year 4: families dormant after the review / reviews written / families evaluated (means), candidate (i) | - | - | 400 | - | no | 8.7 / 92.4 / 100.0 |
| info | year 7: families dormant after the review / reviews written / families evaluated (means), candidate (i) | - | - | 400 | - | no | 21.7 / 149.9 / 170.0 |
| info | year 10: families dormant after the review / reviews written / families evaluated (means), candidate (i) | - | - | 400 | - | no | 36.2 / 203.8 / 240.0 |
| cost | attention: reviews written per replication, candidate (ii) (of 5080 family-reviews; a family dormant before and after a date needs none) | 4534.2425 | 4513.4546 to 4555.0304 | 400 | - | no | reported |
| cost | attention: share of the families with no edge of at least θ_min that are dormant at the end, candidate (ii) | 0.1537 | 0.1474 to 0.1602 | 94178 | - | no | reported |
| info | dormancy rule | - | - | 400 | - | no | protocol-3.1-section-9.1-forward-record |
| cost | seconds per replication spent on the model (estimates, six fits at every review, forecasts) | 525.6442 | - | 400 | - | no | reported |
| cost | of which the dormancy forecasts | 35.1808 | - | 400 | - | no | reported |
| cost | seconds for the six fits of a review, mean over every review | 12.1989 | - | 16000 | - | no | reported |
| info | model | - | - | 400 | - | no | analytic-normal-normal-3.1 |

### D05 at HB: fat tails (400 of 400 replications)

| metric | what | estimate | 95% interval | n | threshold | required here | verdict |
|---|---|---|---|---|---|---|---|
| M12 | reviews not computed (a fit fails the grid gate), of 16000 | 0.0000 | - | 16000 | exactly 0 | yes | pass |
| fit | largest posterior mass on the ends of the grid of μ_A, any fit of any review | 0.0000 | - | 16000 | gate: at most 0.01 | no | reported |
| info | review calendar | - | - | 400 | - | no | a review every 63 trading days (40 reviews a replication); M7 and M9 read at years 2, 4, 7, 10 |
| M7 | year 2: share with a true edge among families with Π^min ≥ 0.8 (7 family observations) | 1.0000 | 1.0000 to 1.0000 | 7 | - | no | reported |
| M7 | year 2: share with a true edge among families with Π^min ≥ 0.4 (64 family observations) | 0.8906 | 0.8070 to 0.9623 | 64 | - | no | reported |
| M7 | year 2: expected calibration error of the central model | 0.0146 | 0.0119 to 0.0177 | 20000 | - | no | reported |
| M9 | year 2: bias of the model's Sharpe ratio, Promising or higher, candidate (i) (232 obs.) | -0.3431 | -0.4246 to -0.2528 | 232 | - | no | reported |
| M9 | year 2: bias of the naive estimate, Promising or higher, candidate (i) | 0.5144 | 0.4706 to 0.5602 | 232 | - | no | reported |
| M9 | year 2: bias of the model's Sharpe ratio, Statistically supported or higher, candidate (i) (6 obs.) | 0.5278 | 0.0951 to 0.9588 | 6 | - | no | reported |
| M9 | year 2: bias of the naive estimate, Statistically supported or higher, candidate (i) | 0.3391 | 0.2022 to 0.5024 | 6 | - | no | reported |
| M9 | year 2: bias of the model's Sharpe ratio, Promising or higher, candidate (ii) (91 obs.) | -0.0008 | -0.1757 to 0.1852 | 91 | - | no | reported |
| M9 | year 2: bias of the naive estimate, Promising or higher, candidate (ii) | 0.4842 | 0.4129 to 0.5560 | 91 | - | no | reported |
| M9 | year 2: bias of the model's Sharpe ratio, Statistically supported or higher, candidate (ii) (4 obs.) | 0.3916 | -0.1285 to 1.2571 | 4 | - | no | reported |
| M9 | year 2: bias of the naive estimate, Statistically supported or higher, candidate (ii) | 0.4043 | 0.1804 to 0.6431 | 4 | - | no | reported |
| M7 | year 4: share with a true edge among families with Π^min ≥ 0.8 (29 family observations) | 1.0000 | 1.0000 to 1.0000 | 29 | lower bound ≥ 0.7 | yes | not evaluated: fewer than 200 observations |
| M7 | year 4: share with a true edge among families with Π^min ≥ 0.4 (163 family observations) | 0.9448 | 0.9040 to 0.9808 | 163 | lower bound ≥ 0.3 | yes | not evaluated: fewer than 200 observations |
| M7 | year 4: expected calibration error of the central model | 0.0089 | 0.0070 to 0.0115 | 40000 | upper bound ≤ 0.1 | yes | pass |
| M9 | year 4: bias of the model's Sharpe ratio, Promising or higher, candidate (i) (378 obs.) | -0.2044 | -0.2703 to -0.1412 | 378 | upper bound ≤ +0.1 and lower bound ≥ -0.25 | yes | FAIL |
| M9 | year 4: bias of the naive estimate, Promising or higher, candidate (i) | 0.4430 | 0.4079 to 0.4785 | 378 | - | no | reported |
| M9 | year 4: bias of the model's Sharpe ratio, Statistically supported or higher, candidate (i) (35 obs.) | 0.2334 | 0.0582 to 0.4323 | 35 | upper bound ≤ +0.1 and lower bound ≥ -0.25 | yes | not evaluated: fewer than 200 observations |
| M9 | year 4: bias of the naive estimate, Statistically supported or higher, candidate (i) | 0.3065 | 0.2303 to 0.3841 | 35 | - | no | reported |
| M9 | year 4: bias of the model's Sharpe ratio, Promising or higher, candidate (ii) (212 obs.) | 0.0039 | -0.0833 to 0.0932 | 212 | upper bound ≤ +0.1 and lower bound ≥ -0.25 | yes | pass |
| M9 | year 4: bias of the naive estimate, Promising or higher, candidate (ii) | 0.3849 | 0.3381 to 0.4330 | 212 | - | no | reported |
| M9 | year 4: bias of the model's Sharpe ratio, Statistically supported or higher, candidate (ii) (32 obs.) | 0.2028 | 0.0283 to 0.4051 | 32 | upper bound ≤ +0.1 and lower bound ≥ -0.25 | yes | not evaluated: fewer than 200 observations |
| M9 | year 4: bias of the naive estimate, Statistically supported or higher, candidate (ii) | 0.2988 | 0.2129 to 0.3824 | 32 | - | no | reported |
| M7 | year 7: share with a true edge among families with Π^min ≥ 0.8 (77 family observations) | 1.0000 | 1.0000 to 1.0000 | 77 | - | no | reported |
| M7 | year 7: share with a true edge among families with Π^min ≥ 0.4 (333 family observations) | 0.9760 | 0.9527 to 0.9944 | 333 | - | no | reported |
| M7 | year 7: expected calibration error of the central model | 0.0060 | 0.0045 to 0.0087 | 68000 | - | no | reported |
| M9 | year 7: bias of the model's Sharpe ratio, Promising or higher, candidate (i) (586 obs.) | -0.0916 | -0.1367 to -0.0457 | 586 | - | no | reported |
| M9 | year 7: bias of the naive estimate, Promising or higher, candidate (i) | 0.3909 | 0.3635 to 0.4199 | 586 | - | no | reported |
| M9 | year 7: bias of the model's Sharpe ratio, Statistically supported or higher, candidate (i) (102 obs.) | 0.0832 | 0.0039 to 0.1626 | 102 | - | no | reported |
| M9 | year 7: bias of the naive estimate, Statistically supported or higher, candidate (i) | 0.2727 | 0.2255 to 0.3220 | 102 | - | no | reported |
| M9 | year 7: bias of the model's Sharpe ratio, Promising or higher, candidate (ii) (441 obs.) | -0.0016 | -0.0509 to 0.0467 | 441 | - | no | reported |
| M9 | year 7: bias of the naive estimate, Promising or higher, candidate (ii) | 0.3384 | 0.3076 to 0.3712 | 441 | - | no | reported |
| M9 | year 7: bias of the model's Sharpe ratio, Statistically supported or higher, candidate (ii) (100 obs.) | 0.0868 | 0.0062 to 0.1677 | 100 | - | no | reported |
| M9 | year 7: bias of the naive estimate, Statistically supported or higher, candidate (ii) | 0.2699 | 0.2211 to 0.3204 | 100 | - | no | reported |
| M7 | year 10: share with a true edge among families with Π^min ≥ 0.8 (131 family observations) | 1.0000 | 1.0000 to 1.0000 | 131 | lower bound ≥ 0.7 | yes | not evaluated: fewer than 200 observations |
| M7 | year 10: share with a true edge among families with Π^min ≥ 0.4 (548 family observations) | 0.9854 | 0.9750 to 0.9944 | 548 | lower bound ≥ 0.3 | yes | pass |
| M7 | year 10: expected calibration error of the central model | 0.0052 | 0.0037 to 0.0069 | 96000 | upper bound ≤ 0.1 | yes | pass |
| M9 | year 10: bias of the model's Sharpe ratio, Promising or higher, candidate (i) (888 obs.) | -0.0603 | -0.0897 to -0.0302 | 888 | upper bound ≤ +0.1 and lower bound ≥ -0.25 | yes | pass |
| M9 | year 10: bias of the naive estimate, Promising or higher, candidate (i) | 0.3641 | 0.3428 to 0.3871 | 888 | - | no | reported |
| M9 | year 10: bias of the model's Sharpe ratio, Statistically supported or higher, candidate (i) (201 obs.) | 0.0800 | 0.0310 to 0.1281 | 201 | upper bound ≤ +0.1 and lower bound ≥ -0.25 | yes | FAIL |
| M9 | year 10: bias of the naive estimate, Statistically supported or higher, candidate (i) | 0.2544 | 0.2117 to 0.2967 | 201 | - | no | reported |
| M9 | year 10: bias of the model's Sharpe ratio, Promising or higher, candidate (ii) (753 obs.) | 0.0029 | -0.0287 to 0.0351 | 753 | upper bound ≤ +0.1 and lower bound ≥ -0.25 | yes | pass |
| M9 | year 10: bias of the naive estimate, Promising or higher, candidate (ii) | 0.3379 | 0.3158 to 0.3616 | 753 | - | no | reported |
| M9 | year 10: bias of the model's Sharpe ratio, Statistically supported or higher, candidate (ii) (194 obs.) | 0.0839 | 0.0383 to 0.1307 | 194 | upper bound ≤ +0.1 and lower bound ≥ -0.25 | yes | not evaluated: fewer than 200 observations |
| M9 | year 10: bias of the naive estimate, Statistically supported or higher, candidate (ii) | 0.2561 | 0.2125 to 0.2989 | 194 | - | no | reported |
| M8 | premature elimination: families with a true edge that end dormant, candidate (i) | 0.0208 | 0.0161 to 0.0258 | 4530 | upper bound ≤ 0.1 | yes | pass |
| info | at the end, candidate (i): passed screening / Promising / supported / dormant (means) | - | - | 400 | - | no | 2.9 / 2.2 / 0.5 / 35.3 |
| M8 | premature elimination: families with a true edge that end dormant, candidate (ii) | 0.0208 | 0.0161 to 0.0258 | 4530 | upper bound ≤ 0.1 | yes | pass |
| info | at the end, candidate (ii): passed screening / Promising / supported / dormant (means) | - | - | 400 | - | no | 0.4 / 1.9 / 0.5 / 35.3 |
| cost | seconds per replication | 577.9407 | - | 400 | - | no | reported |
| cost | year 2: seconds for the six fits of a review (50 families) | 17.9839 | - | 400 | - | no | reported |
| info | year 2: common share r of the forward estimates' variance | 0.0742 | - | 400 | - | no | reported |
| info | year 2: families with a true edge (945 observations): mean Π^min / mean Π under S0 / mean Π^max | - | - | 945 | - | no | 0.130 / 0.242 / 0.354 |
| info | year 2: families with a true edge: the most cautious model is S0 / S1 / S2 / S3 / S4 / S5 (shares) | - | - | 945 | - | no | 0.00 / 0.48 / 0.01 / 0.00 / 0.46 / 0.06 |
| info | year 2: families with a true edge: share Statistically supported / share dormant, candidate (i) | - | - | 945 | - | no | 0.006 / 0.007 |
| info | year 2: posterior means under S0 of μ_A / τ_A / ψ / the classes' ρ (means over reviews) | - | - | 400 | - | no | 0.028 / 0.103 / 1.072 / 0.40, 0.39, 0.39 |
| cost | year 4: seconds for the six fits of a review (100 families) | 12.2695 | - | 400 | - | no | reported |
| info | year 4: common share r of the forward estimates' variance | 0.0685 | - | 400 | - | no | reported |
| info | year 4: families with a true edge (1868 observations): mean Π^min / mean Π under S0 / mean Π^max | - | - | 1868 | - | no | 0.140 / 0.275 / 0.383 |
| info | year 4: families with a true edge: the most cautious model is S0 / S1 / S2 / S3 / S4 / S5 (shares) | - | - | 1868 | - | no | 0.00 / 0.20 / 0.01 / 0.00 / 0.57 / 0.22 |
| info | year 4: families with a true edge: share Statistically supported / share dormant, candidate (i) | - | - | 1868 | - | no | 0.019 / 0.013 |
| info | year 4: posterior means under S0 of μ_A / τ_A / ψ / the classes' ρ (means over reviews) | - | - | 400 | - | no | 0.024 / 0.079 / 1.057 / 0.42, 0.42, 0.42 |
| cost | year 7: seconds for the six fits of a review (170 families) | 9.0611 | - | 400 | - | no | reported |
| info | year 7: common share r of the forward estimates' variance | 0.0676 | - | 400 | - | no | reported |
| info | year 7: families with a true edge (3200 observations): mean Π^min / mean Π under S0 / mean Π^max | - | - | 3200 | - | no | 0.150 / 0.317 / 0.414 |
| info | year 7: families with a true edge: the most cautious model is S0 / S1 / S2 / S3 / S4 / S5 (shares) | - | - | 3200 | - | no | 0.00 / 0.10 / 0.00 / 0.00 / 0.53 / 0.37 |
| info | year 7: families with a true edge: share Statistically supported / share dormant, candidate (i) | - | - | 3200 | - | no | 0.032 / 0.016 |
| info | year 7: posterior means under S0 of μ_A / τ_A / ψ / the classes' ρ (means over reviews) | - | - | 400 | - | no | 0.021 / 0.065 / 1.053 / 0.46, 0.46, 0.45 |
| cost | year 10: seconds for the six fits of a review (240 families) | 7.5296 | - | 400 | - | no | reported |
| info | year 10: common share r of the forward estimates' variance | 0.0685 | - | 400 | - | no | reported |
| info | year 10: families with a true edge (4530 observations): mean Π^min / mean Π under S0 / mean Π^max | - | - | 4530 | - | no | 0.154 / 0.369 / 0.454 |
| info | year 10: families with a true edge: the most cautious model is S0 / S1 / S2 / S3 / S4 / S5 (shares) | - | - | 4530 | - | no | 0.00 / 0.05 / 0.00 / 0.00 / 0.42 / 0.53 |
| info | year 10: families with a true edge: share Statistically supported / share dormant, candidate (i) | - | - | 4530 | - | no | 0.044 / 0.019 |
| info | year 10: posterior means under S0 of μ_A / τ_A / ψ / the classes' ρ (means over reviews) | - | - | 400 | - | no | 0.018 / 0.055 / 1.053 / 0.50, 0.50, 0.50 |
| cost | attention: reviews written per replication, candidate (i) (of 5080 family-reviews; a family dormant before and after a date needs none) | 4546.8525 | 4525.3784 to 4568.3266 | 400 | - | no | reported |
| cost | attention: share of the families with no edge of at least θ_min that are dormant at the end, candidate (i) | 0.1535 | 0.1470 to 0.1601 | 91470 | - | no | reported |
| info | year 2: families dormant after the review / reviews written / families evaluated (means), candidate (i) | - | - | 400 | - | no | 1.5 / 48.9 / 50.0 |
| info | year 4: families dormant after the review / reviews written / families evaluated (means), candidate (i) | - | - | 400 | - | no | 8.2 / 92.9 / 100.0 |
| info | year 7: families dormant after the review / reviews written / families evaluated (means), candidate (i) | - | - | 400 | - | no | 21.2 / 150.2 / 170.0 |
| info | year 10: families dormant after the review / reviews written / families evaluated (means), candidate (i) | - | - | 400 | - | no | 35.3 / 204.7 / 240.0 |
| cost | attention: reviews written per replication, candidate (ii) (of 5080 family-reviews; a family dormant before and after a date needs none) | 4546.8325 | 4525.3502 to 4568.3148 | 400 | - | no | reported |
| cost | attention: share of the families with no edge of at least θ_min that are dormant at the end, candidate (ii) | 0.1535 | 0.1470 to 0.1601 | 91470 | - | no | reported |
| info | dormancy rule | - | - | 400 | - | no | protocol-3.1-section-9.1-forward-record |
| cost | seconds per replication spent on the model (estimates, six fits at every review, forecasts) | 558.0060 | - | 400 | - | no | reported |
| cost | of which the dormancy forecasts | 33.2564 | - | 400 | - | no | reported |
| cost | seconds for the six fits of a review, mean over every review | 13.0585 | - | 16000 | - | no | reported |
| info | model | - | - | 400 | - | no | analytic-normal-normal-3.1 |

### D08 at HB: historical selection bias (400 of 400 replications)

| metric | what | estimate | 95% interval | n | threshold | required here | verdict |
|---|---|---|---|---|---|---|---|
| M12 | reviews not computed (a fit fails the grid gate), of 16000 | 0.0000 | - | 16000 | exactly 0 | yes | pass |
| fit | largest posterior mass on the ends of the grid of μ_A, any fit of any review | 0.0000 | - | 16000 | gate: at most 0.01 | no | reported |
| info | review calendar | - | - | 400 | - | no | a review every 63 trading days (40 reviews a replication); M7 and M9 read at years 2, 4, 7, 10 |
| M7 | year 2: share with a true edge among families with Π^min ≥ 0.8 (65 family observations) | 1.0000 | 1.0000 to 1.0000 | 65 | - | no | reported |
| M7 | year 2: share with a true edge among families with Π^min ≥ 0.4 (1838 family observations) | 0.9461 | 0.9271 to 0.9642 | 1838 | - | no | reported |
| M7 | year 2: expected calibration error of the central model | 0.0540 | 0.0486 to 0.0631 | 20000 | - | no | reported |
| M9 | year 2: bias of the model's Sharpe ratio, Promising or higher, candidate (i) (3416 obs.) | -0.4874 | -0.5104 to -0.4640 | 3416 | - | no | reported |
| M9 | year 2: bias of the naive estimate, Promising or higher, candidate (i) | 0.4357 | 0.4223 to 0.4487 | 3416 | - | no | reported |
| M9 | year 2: bias of the model's Sharpe ratio, Statistically supported or higher, candidate (i) (56 obs.) | -0.1093 | -0.2445 to -0.0065 | 56 | - | no | reported |
| M9 | year 2: bias of the naive estimate, Statistically supported or higher, candidate (i) | 0.3235 | 0.2564 to 0.3744 | 56 | - | no | reported |
| M9 | year 2: bias of the model's Sharpe ratio, Promising or higher, candidate (ii) (1883 obs.) | -0.3956 | -0.4245 to -0.3665 | 1883 | - | no | reported |
| M9 | year 2: bias of the naive estimate, Promising or higher, candidate (ii) | 0.4032 | 0.3829 to 0.4206 | 1883 | - | no | reported |
| M9 | year 2: bias of the model's Sharpe ratio, Statistically supported or higher, candidate (ii) (41 obs.) | -0.1830 | -0.3130 to -0.0626 | 41 | - | no | reported |
| M9 | year 2: bias of the naive estimate, Statistically supported or higher, candidate (ii) | 0.3110 | 0.2410 to 0.3788 | 41 | - | no | reported |
| M7 | year 4: share with a true edge among families with Π^min ≥ 0.8 (590 family observations) | 0.9966 | 0.9920 to 1.0000 | 590 | lower bound ≥ 0.7 | yes | pass |
| M7 | year 4: share with a true edge among families with Π^min ≥ 0.4 (5823 family observations) | 0.8800 | 0.8628 to 0.8980 | 5823 | lower bound ≥ 0.3 | yes | pass |
| M7 | year 4: expected calibration error of the central model | 0.0692 | 0.0613 to 0.0772 | 40000 | upper bound ≤ 0.1 | yes | pass |
| M9 | year 4: bias of the model's Sharpe ratio, Promising or higher, candidate (i) (8277 obs.) | -0.2745 | -0.2954 to -0.2539 | 8277 | upper bound ≤ +0.1 and lower bound ≥ -0.25 | yes | FAIL |
| M9 | year 4: bias of the naive estimate, Promising or higher, candidate (i) | 0.4232 | 0.4115 to 0.4343 | 8277 | - | no | reported |
| M9 | year 4: bias of the model's Sharpe ratio, Statistically supported or higher, candidate (i) (592 obs.) | -0.0846 | -0.1158 to -0.0514 | 592 | upper bound ≤ +0.1 and lower bound ≥ -0.25 | yes | pass |
| M9 | year 4: bias of the naive estimate, Statistically supported or higher, candidate (i) | 0.2986 | 0.2725 to 0.3234 | 592 | - | no | reported |
| M9 | year 4: bias of the model's Sharpe ratio, Promising or higher, candidate (ii) (6494 obs.) | -0.2114 | -0.2321 to -0.1915 | 6494 | upper bound ≤ +0.1 and lower bound ≥ -0.25 | yes | pass |
| M9 | year 4: bias of the naive estimate, Promising or higher, candidate (ii) | 0.4167 | 0.4021 to 0.4301 | 6494 | - | no | reported |
| M9 | year 4: bias of the model's Sharpe ratio, Statistically supported or higher, candidate (ii) (555 obs.) | -0.0865 | -0.1161 to -0.0547 | 555 | upper bound ≤ +0.1 and lower bound ≥ -0.25 | yes | pass |
| M9 | year 4: bias of the naive estimate, Statistically supported or higher, candidate (ii) | 0.3001 | 0.2734 to 0.3259 | 555 | - | no | reported |
| M7 | year 7: share with a true edge among families with Π^min ≥ 0.8 (2290 family observations) | 0.9930 | 0.9873 to 0.9977 | 2290 | - | no | reported |
| M7 | year 7: share with a true edge among families with Π^min ≥ 0.4 (11695 family observations) | 0.8700 | 0.8567 to 0.8838 | 11695 | - | no | reported |
| M7 | year 7: expected calibration error of the central model | 0.1017 | 0.0938 to 0.1096 | 68000 | - | no | reported |
| M9 | year 7: bias of the model's Sharpe ratio, Promising or higher, candidate (i) (15960 obs.) | -0.1670 | -0.1833 to -0.1514 | 15960 | - | no | reported |
| M9 | year 7: bias of the naive estimate, Promising or higher, candidate (i) | 0.4052 | 0.3947 to 0.4155 | 15960 | - | no | reported |
| M9 | year 7: bias of the model's Sharpe ratio, Statistically supported or higher, candidate (i) (2775 obs.) | -0.0835 | -0.0996 to -0.0685 | 2775 | - | no | reported |
| M9 | year 7: bias of the naive estimate, Statistically supported or higher, candidate (i) | 0.3037 | 0.2868 to 0.3197 | 2775 | - | no | reported |
| M9 | year 7: bias of the model's Sharpe ratio, Promising or higher, candidate (ii) (14589 obs.) | -0.1430 | -0.1587 to -0.1279 | 14589 | - | no | reported |
| M9 | year 7: bias of the naive estimate, Promising or higher, candidate (ii) | 0.3999 | 0.3882 to 0.4108 | 14589 | - | no | reported |
| M9 | year 7: bias of the model's Sharpe ratio, Statistically supported or higher, candidate (ii) (2664 obs.) | -0.0800 | -0.0961 to -0.0649 | 2664 | - | no | reported |
| M9 | year 7: bias of the naive estimate, Statistically supported or higher, candidate (ii) | 0.3017 | 0.2849 to 0.3173 | 2664 | - | no | reported |
| M7 | year 10: share with a true edge among families with Π^min ≥ 0.8 (3875 family observations) | 0.9954 | 0.9926 to 0.9977 | 3875 | lower bound ≥ 0.7 | yes | pass |
| M7 | year 10: share with a true edge among families with Π^min ≥ 0.4 (15747 family observations) | 0.8664 | 0.8556 to 0.8771 | 15747 | lower bound ≥ 0.3 | yes | pass |
| M7 | year 10: expected calibration error of the central model | 0.1140 | 0.1059 to 0.1220 | 96000 | upper bound ≤ 0.1 | yes | FAIL |
| M9 | year 10: bias of the model's Sharpe ratio, Promising or higher, candidate (i) (21296 obs.) | -0.1213 | -0.1351 to -0.1076 | 21296 | upper bound ≤ +0.1 and lower bound ≥ -0.25 | yes | pass |
| M9 | year 10: bias of the naive estimate, Promising or higher, candidate (i) | 0.3943 | 0.3842 to 0.4035 | 21296 | - | no | reported |
| M9 | year 10: bias of the model's Sharpe ratio, Statistically supported or higher, candidate (i) (4993 obs.) | -0.0738 | -0.0857 to -0.0615 | 4993 | upper bound ≤ +0.1 and lower bound ≥ -0.25 | yes | pass |
| M9 | year 10: bias of the naive estimate, Statistically supported or higher, candidate (i) | 0.3037 | 0.2905 to 0.3167 | 4993 | - | no | reported |
| M9 | year 10: bias of the model's Sharpe ratio, Promising or higher, candidate (ii) (20317 obs.) | -0.1086 | -0.1220 to -0.0953 | 20317 | upper bound ≤ +0.1 and lower bound ≥ -0.25 | yes | pass |
| M9 | year 10: bias of the naive estimate, Promising or higher, candidate (ii) | 0.3911 | 0.3805 to 0.4006 | 20317 | - | no | reported |
| M9 | year 10: bias of the model's Sharpe ratio, Statistically supported or higher, candidate (ii) (4745 obs.) | -0.0681 | -0.0804 to -0.0560 | 4745 | upper bound ≤ +0.1 and lower bound ≥ -0.25 | yes | pass |
| M9 | year 10: bias of the naive estimate, Statistically supported or higher, candidate (ii) | 0.3011 | 0.2881 to 0.3138 | 4745 | - | no | reported |
| M8 | premature elimination: families with a true edge that end dormant, candidate (i) | 0.0079 | 0.0068 to 0.0091 | 32264 | upper bound ≤ 0.1 | yes | pass |
| info | at the end, candidate (i): passed screening / Promising / supported / dormant (means) | - | - | 400 | - | no | 42.7 / 53.2 / 12.5 / 23.8 |
| M8 | premature elimination: families with a true edge that end dormant, candidate (ii) | 0.0078 | 0.0067 to 0.0090 | 32264 | upper bound ≤ 0.1 | yes | pass |
| info | at the end, candidate (ii): passed screening / Promising / supported / dormant (means) | - | - | 400 | - | no | 10.2 / 50.8 / 11.9 / 23.8 |
| cost | seconds per replication | 999.3977 | - | 400 | - | no | reported |
| cost | year 2: seconds for the six fits of a review (50 families) | 26.9193 | - | 400 | - | no | reported |
| info | year 2: common share r of the forward estimates' variance | 0.0724 | - | 400 | - | no | reported |
| info | year 2: families with a true edge (6657 observations): mean Π^min / mean Π under S0 / mean Π^max | - | - | 6657 | - | no | 0.291 / 0.517 / 0.632 |
| info | year 2: families with a true edge: the most cautious model is S0 / S1 / S2 / S3 / S4 / S5 (shares) | - | - | 6657 | - | no | 0.00 / 0.34 / 0.00 / 0.00 / 0.59 / 0.07 |
| info | year 2: families with a true edge: share Statistically supported / share dormant, candidate (i) | - | - | 6657 | - | no | 0.008 / 0.001 |
| info | year 2: posterior means under S0 of μ_A / τ_A / ψ / the classes' ρ (means over reviews) | - | - | 400 | - | no | 0.268 / 0.336 / 1.115 / 0.51, 0.50, 0.51 |
| cost | year 4: seconds for the six fits of a review (100 families) | 24.3262 | - | 400 | - | no | reported |
| info | year 4: common share r of the forward estimates' variance | 0.0680 | - | 400 | - | no | reported |
| info | year 4: families with a true edge (13426 observations): mean Π^min / mean Π under S0 / mean Π^max | - | - | 13426 | - | no | 0.358 / 0.686 / 0.738 |
| info | year 4: families with a true edge: the most cautious model is S0 / S1 / S2 / S3 / S4 / S5 (shares) | - | - | 13426 | - | no | 0.00 / 0.02 / 0.00 / 0.01 / 0.74 / 0.23 |
| info | year 4: families with a true edge: share Statistically supported / share dormant, candidate (i) | - | - | 13426 | - | no | 0.044 / 0.005 |
| info | year 4: posterior means under S0 of μ_A / τ_A / ψ / the classes' ρ (means over reviews) | - | - | 400 | - | no | 0.273 / 0.380 / 1.081 / 0.66, 0.65, 0.66 |
| cost | year 7: seconds for the six fits of a review (170 families) | 20.7383 | - | 400 | - | no | reported |
| info | year 7: common share r of the forward estimates' variance | 0.0685 | - | 400 | - | no | reported |
| info | year 7: families with a true edge (22876 observations): mean Π^min / mean Π under S0 / mean Π^max | - | - | 22876 | - | no | 0.390 / 0.783 / 0.804 |
| info | year 7: families with a true edge: the most cautious model is S0 / S1 / S2 / S3 / S4 / S5 (shares) | - | - | 22876 | - | no | 0.00 / 0.00 / 0.00 / 0.01 / 0.48 / 0.50 |
| info | year 7: families with a true edge: share Statistically supported / share dormant, candidate (i) | - | - | 22876 | - | no | 0.121 / 0.006 |
| info | year 7: posterior means under S0 of μ_A / τ_A / ψ / the classes' ρ (means over reviews) | - | - | 400 | - | no | 0.274 / 0.407 / 1.061 / 0.76, 0.76, 0.76 |
| cost | year 10: seconds for the six fits of a review (240 families) | 18.0214 | - | 400 | - | no | reported |
| info | year 10: common share r of the forward estimates' variance | 0.0687 | - | 400 | - | no | reported |
| info | year 10: families with a true edge (32264 observations): mean Π^min / mean Π under S0 / mean Π^max | - | - | 32264 | - | no | 0.365 / 0.822 / 0.835 |
| info | year 10: families with a true edge: the most cautious model is S0 / S1 / S2 / S3 / S4 / S5 (shares) | - | - | 32264 | - | no | 0.00 / 0.00 / 0.00 / 0.02 / 0.30 / 0.68 |
| info | year 10: families with a true edge: share Statistically supported / share dormant, candidate (i) | - | - | 32264 | - | no | 0.154 / 0.007 |
| info | year 10: posterior means under S0 of μ_A / τ_A / ψ / the classes' ρ (means over reviews) | - | - | 400 | - | no | 0.275 / 0.418 / 1.055 / 0.80, 0.80, 0.80 |
| cost | attention: reviews written per replication, candidate (i) (of 5080 family-reviews; a family dormant before and after a date needs none) | 4730.3600 | 4715.5573 to 4745.1627 | 400 | - | no | reported |
| cost | attention: share of the families with no edge of at least θ_min that are dormant at the end, candidate (i) | 0.1459 | 0.1400 to 0.1521 | 63736 | - | no | reported |
| info | year 2: families dormant after the review / reviews written / families evaluated (means), candidate (i) | - | - | 400 | - | no | 0.8 / 49.5 / 50.0 |
| info | year 4: families dormant after the review / reviews written / families evaluated (means), candidate (i) | - | - | 400 | - | no | 5.0 / 95.8 / 100.0 |
| info | year 7: families dormant after the review / reviews written / families evaluated (means), candidate (i) | - | - | 400 | - | no | 14.4 / 156.8 / 170.0 |
| info | year 10: families dormant after the review / reviews written / families evaluated (means), candidate (i) | - | - | 400 | - | no | 23.8 / 216.2 / 240.0 |
| cost | attention: reviews written per replication, candidate (ii) (of 5080 family-reviews; a family dormant before and after a date needs none) | 4730.6550 | 4715.8688 to 4745.4412 | 400 | - | no | reported |
| cost | attention: share of the families with no edge of at least θ_min that are dormant at the end, candidate (ii) | 0.1459 | 0.1400 to 0.1522 | 63736 | - | no | reported |
| info | dormancy rule | - | - | 400 | - | no | protocol-3.1-section-9.1-forward-record |
| cost | seconds per replication spent on the model (estimates, six fits at every review, forecasts) | 961.5366 | - | 400 | - | no | reported |
| cost | of which the dormancy forecasts | 29.8258 | - | 400 | - | no | reported |
| cost | seconds for the six fits of a review, mean over every review | 23.2358 | - | 16000 | - | no | reported |
| info | model | - | - | 400 | - | no | analytic-normal-normal-3.1 |

### D10 at HB: misspecified priors (400 of 400 replications)

| metric | what | estimate | 95% interval | n | threshold | required here | verdict |
|---|---|---|---|---|---|---|---|
| M12 | reviews not computed (a fit fails the grid gate), of 16000 | 0.0000 | - | 16000 | exactly 0 | yes | pass |
| fit | largest posterior mass on the ends of the grid of μ_A, any fit of any review | 0.0093 | - | 16000 | gate: at most 0.01 | no | reported |
| info | review calendar | - | - | 400 | - | no | a review every 63 trading days (40 reviews a replication); M7 and M9 read at years 2, 4, 7, 10 |
| M7 | year 2: share with a true edge among families with Π^min ≥ 0.8 (38 family observations) | 0.8947 | 0.7894 to 0.9773 | 38 | - | no | reported |
| M7 | year 2: share with a true edge among families with Π^min ≥ 0.4 (292 family observations) | 0.6233 | 0.5719 to 0.6732 | 292 | - | no | reported |
| M7 | year 2: expected calibration error of the central model | 0.0134 | 0.0114 to 0.0156 | 20000 | - | no | reported |
| M9 | year 2: bias of the model's Sharpe ratio, Promising or higher, candidate (i) (882 obs.) | -0.1719 | -0.2088 to -0.1351 | 882 | - | no | reported |
| M9 | year 2: bias of the naive estimate, Promising or higher, candidate (i) | 1.1878 | 1.1472 to 1.2285 | 882 | - | no | reported |
| M9 | year 2: bias of the model's Sharpe ratio, Statistically supported or higher, candidate (i) (34 obs.) | -0.4019 | -0.6071 to -0.1822 | 34 | - | no | reported |
| M9 | year 2: bias of the naive estimate, Statistically supported or higher, candidate (i) | 0.3859 | 0.1699 to 0.6375 | 34 | - | no | reported |
| M9 | year 2: bias of the model's Sharpe ratio, Promising or higher, candidate (ii) (525 obs.) | -0.1156 | -0.1678 to -0.0649 | 525 | - | no | reported |
| M9 | year 2: bias of the naive estimate, Promising or higher, candidate (ii) | 1.2065 | 1.1438 to 1.2671 | 525 | - | no | reported |
| M9 | year 2: bias of the model's Sharpe ratio, Statistically supported or higher, candidate (ii) (32 obs.) | -0.3717 | -0.5801 to -0.1380 | 32 | - | no | reported |
| M9 | year 2: bias of the naive estimate, Statistically supported or higher, candidate (ii) | 0.4180 | 0.1903 to 0.6755 | 32 | - | no | reported |
| M7 | year 4: share with a true edge among families with Π^min ≥ 0.8 (200 family observations) | 0.8600 | 0.8032 to 0.9086 | 200 | lower bound ≥ 0.7 | yes | pass |
| M7 | year 4: share with a true edge among families with Π^min ≥ 0.4 (791 family observations) | 0.6549 | 0.6240 to 0.6868 | 791 | lower bound ≥ 0.3 | yes | pass |
| M7 | year 4: expected calibration error of the central model | 0.0184 | 0.0167 to 0.0205 | 40000 | upper bound ≤ 0.1 | yes | pass |
| M9 | year 4: bias of the model's Sharpe ratio, Promising or higher, candidate (i) (1549 obs.) | -0.0258 | -0.0539 to 0.0018 | 1549 | upper bound ≤ +0.1 and lower bound ≥ -0.25 | yes | pass |
| M9 | year 4: bias of the naive estimate, Promising or higher, candidate (i) | 1.1468 | 1.1146 to 1.1803 | 1549 | - | no | reported |
| M9 | year 4: bias of the model's Sharpe ratio, Statistically supported or higher, candidate (i) (197 obs.) | -0.0677 | -0.1542 to 0.0223 | 197 | upper bound ≤ +0.1 and lower bound ≥ -0.25 | yes | not evaluated: fewer than 200 observations |
| M9 | year 4: bias of the naive estimate, Statistically supported or higher, candidate (i) | 0.6233 | 0.5141 to 0.7340 | 197 | - | no | reported |
| M9 | year 4: bias of the model's Sharpe ratio, Promising or higher, candidate (ii) (1185 obs.) | 0.0237 | -0.0079 to 0.0561 | 1185 | upper bound ≤ +0.1 and lower bound ≥ -0.25 | yes | pass |
| M9 | year 4: bias of the naive estimate, Promising or higher, candidate (ii) | 1.1377 | 1.0982 to 1.1779 | 1185 | - | no | reported |
| M9 | year 4: bias of the model's Sharpe ratio, Statistically supported or higher, candidate (ii) (195 obs.) | -0.0675 | -0.1535 to 0.0228 | 195 | upper bound ≤ +0.1 and lower bound ≥ -0.25 | yes | not evaluated: fewer than 200 observations |
| M9 | year 4: bias of the naive estimate, Statistically supported or higher, candidate (ii) | 0.6288 | 0.5178 to 0.7416 | 195 | - | no | reported |
| M7 | year 7: share with a true edge among families with Π^min ≥ 0.8 (534 family observations) | 0.8539 | 0.8213 to 0.8835 | 534 | - | no | reported |
| M7 | year 7: share with a true edge among families with Π^min ≥ 0.4 (1589 family observations) | 0.7338 | 0.7119 to 0.7564 | 1589 | - | no | reported |
| M7 | year 7: expected calibration error of the central model | 0.0190 | 0.0177 to 0.0203 | 68000 | - | no | reported |
| M9 | year 7: bias of the model's Sharpe ratio, Promising or higher, candidate (i) (2488 obs.) | 0.0422 | 0.0206 to 0.0632 | 2488 | - | no | reported |
| M9 | year 7: bias of the naive estimate, Promising or higher, candidate (i) | 1.0281 | 1.0016 to 1.0554 | 2488 | - | no | reported |
| M9 | year 7: bias of the model's Sharpe ratio, Statistically supported or higher, candidate (i) (598 obs.) | 0.0437 | 0.0011 to 0.0847 | 598 | - | no | reported |
| M9 | year 7: bias of the naive estimate, Statistically supported or higher, candidate (i) | 0.6609 | 0.6088 to 0.7147 | 598 | - | no | reported |
| M9 | year 7: bias of the model's Sharpe ratio, Promising or higher, candidate (ii) (2179 obs.) | 0.0699 | 0.0476 to 0.0928 | 2179 | - | no | reported |
| M9 | year 7: bias of the naive estimate, Promising or higher, candidate (ii) | 1.0129 | 0.9854 to 1.0425 | 2179 | - | no | reported |
| M9 | year 7: bias of the model's Sharpe ratio, Statistically supported or higher, candidate (ii) (595 obs.) | 0.0446 | 0.0023 to 0.0862 | 595 | - | no | reported |
| M9 | year 7: bias of the naive estimate, Statistically supported or higher, candidate (ii) | 0.6616 | 0.6084 to 0.7154 | 595 | - | no | reported |
| M7 | year 10: share with a true edge among families with Π^min ≥ 0.8 (841 family observations) | 0.8823 | 0.8607 to 0.9040 | 841 | lower bound ≥ 0.7 | yes | pass |
| M7 | year 10: share with a true edge among families with Π^min ≥ 0.4 (2163 family observations) | 0.7642 | 0.7467 to 0.7813 | 2163 | lower bound ≥ 0.3 | yes | pass |
| M7 | year 10: expected calibration error of the central model | 0.0188 | 0.0178 to 0.0199 | 96000 | upper bound ≤ 0.1 | yes | pass |
| M9 | year 10: bias of the model's Sharpe ratio, Promising or higher, candidate (i) (3232 obs.) | 0.0721 | 0.0564 to 0.0893 | 3232 | upper bound ≤ +0.1 and lower bound ≥ -0.25 | yes | pass |
| M9 | year 10: bias of the naive estimate, Promising or higher, candidate (i) | 0.9629 | 0.9407 to 0.9845 | 3232 | - | no | reported |
| M9 | year 10: bias of the model's Sharpe ratio, Statistically supported or higher, candidate (i) (983 obs.) | 0.0683 | 0.0391 to 0.0983 | 983 | upper bound ≤ +0.1 and lower bound ≥ -0.25 | yes | pass |
| M9 | year 10: bias of the naive estimate, Statistically supported or higher, candidate (i) | 0.6474 | 0.6086 to 0.6855 | 983 | - | no | reported |
| M9 | year 10: bias of the model's Sharpe ratio, Promising or higher, candidate (ii) (2987 obs.) | 0.0867 | 0.0704 to 0.1033 | 2987 | upper bound ≤ +0.1 and lower bound ≥ -0.25 | yes | FAIL |
| M9 | year 10: bias of the naive estimate, Promising or higher, candidate (ii) | 0.9482 | 0.9249 to 0.9714 | 2987 | - | no | reported |
| M9 | year 10: bias of the model's Sharpe ratio, Statistically supported or higher, candidate (ii) (981 obs.) | 0.0667 | 0.0377 to 0.0971 | 981 | upper bound ≤ +0.1 and lower bound ≥ -0.25 | yes | pass |
| M9 | year 10: bias of the naive estimate, Statistically supported or higher, candidate (ii) | 0.6456 | 0.6065 to 0.6834 | 981 | - | no | reported |
| M8 | premature elimination: families with a true edge that end dormant, candidate (i) | 0.0178 | 0.0140 to 0.0216 | 4618 | upper bound ≤ 0.1 | yes | pass |
| info | at the end, candidate (i): passed screening / Promising / supported / dormant (means) | - | - | 400 | - | no | 13.6 / 8.1 / 2.5 / 72.4 |
| M8 | premature elimination: families with a true edge that end dormant, candidate (ii) | 0.0178 | 0.0140 to 0.0216 | 4618 | upper bound ≤ 0.1 | yes | pass |
| info | at the end, candidate (ii): passed screening / Promising / supported / dormant (means) | - | - | 400 | - | no | 7.8 / 7.5 / 2.5 / 72.4 |
| cost | seconds per replication | 744.1650 | - | 400 | - | no | reported |
| cost | year 2: seconds for the six fits of a review (50 families) | 22.5026 | - | 400 | - | no | reported |
| info | year 2: common share r of the forward estimates' variance | 0.0724 | - | 400 | - | no | reported |
| info | year 2: families with a true edge (982 observations): mean Π^min / mean Π under S0 / mean Π^max | - | - | 982 | - | no | 0.222 / 0.387 / 0.499 |
| info | year 2: families with a true edge: the most cautious model is S0 / S1 / S2 / S3 / S4 / S5 (shares) | - | - | 982 | - | no | 0.00 / 0.28 / 0.02 / 0.00 / 0.66 / 0.05 |
| info | year 2: families with a true edge: share Statistically supported / share dormant, candidate (i) | - | - | 982 | - | no | 0.032 / 0.009 |
| info | year 2: posterior means under S0 of μ_A / τ_A / ψ / the classes' ρ (means over reviews) | - | - | 400 | - | no | -0.188 / 0.135 / 1.082 / 0.42, 0.42, 0.41 |
| cost | year 4: seconds for the six fits of a review (100 families) | 16.6597 | - | 400 | - | no | reported |
| info | year 4: common share r of the forward estimates' variance | 0.0680 | - | 400 | - | no | reported |
| info | year 4: families with a true edge (1938 observations): mean Π^min / mean Π under S0 / mean Π^max | - | - | 1938 | - | no | 0.281 / 0.475 / 0.570 |
| info | year 4: families with a true edge: the most cautious model is S0 / S1 / S2 / S3 / S4 / S5 (shares) | - | - | 1938 | - | no | 0.00 / 0.09 / 0.01 / 0.00 / 0.75 / 0.15 |
| info | year 4: families with a true edge: share Statistically supported / share dormant, candidate (i) | - | - | 1938 | - | no | 0.082 / 0.012 |
| info | year 4: posterior means under S0 of μ_A / τ_A / ψ / the classes' ρ (means over reviews) | - | - | 400 | - | no | -0.208 / 0.108 / 1.063 / 0.48, 0.48, 0.47 |
| cost | year 7: seconds for the six fits of a review (170 families) | 13.2034 | - | 400 | - | no | reported |
| info | year 7: common share r of the forward estimates' variance | 0.0687 | - | 400 | - | no | reported |
| info | year 7: families with a true edge (3271 observations): mean Π^min / mean Π under S0 / mean Π^max | - | - | 3271 | - | no | 0.336 / 0.559 / 0.632 |
| info | year 7: families with a true edge: the most cautious model is S0 / S1 / S2 / S3 / S4 / S5 (shares) | - | - | 3271 | - | no | 0.00 / 0.04 / 0.01 / 0.00 / 0.61 / 0.34 |
| info | year 7: families with a true edge: share Statistically supported / share dormant, candidate (i) | - | - | 3271 | - | no | 0.156 / 0.016 |
| info | year 7: posterior means under S0 of μ_A / τ_A / ψ / the classes' ρ (means over reviews) | - | - | 400 | - | no | -0.221 / 0.086 / 1.056 / 0.55, 0.54, 0.55 |
| cost | year 10: seconds for the six fits of a review (240 families) | 11.2709 | - | 400 | - | no | reported |
| info | year 10: common share r of the forward estimates' variance | 0.0686 | - | 400 | - | no | reported |
| info | year 10: families with a true edge (4618 observations): mean Π^min / mean Π under S0 / mean Π^max | - | - | 4618 | - | no | 0.340 / 0.603 / 0.665 |
| info | year 10: families with a true edge: the most cautious model is S0 / S1 / S2 / S3 / S4 / S5 (shares) | - | - | 4618 | - | no | 0.00 / 0.02 / 0.01 / 0.00 / 0.46 / 0.51 |
| info | year 10: families with a true edge: share Statistically supported / share dormant, candidate (i) | - | - | 4618 | - | no | 0.186 / 0.015 |
| info | year 10: posterior means under S0 of μ_A / τ_A / ψ / the classes' ρ (means over reviews) | - | - | 400 | - | no | -0.226 / 0.076 / 1.055 / 0.59, 0.58, 0.58 |
| cost | attention: reviews written per replication, candidate (i) (of 5080 family-reviews; a family dormant before and after a date needs none) | 4028.7450 | 4001.7119 to 4055.7781 | 400 | - | no | reported |
| cost | attention: share of the families with no edge of at least θ_min that are dormant at the end, candidate (i) | 0.3164 | 0.3083 to 0.3246 | 91382 | - | no | reported |
| info | year 2: families dormant after the review / reviews written / families evaluated (means), candidate (i) | - | - | 400 | - | no | 3.0 / 47.6 / 50.0 |
| info | year 4: families dormant after the review / reviews written / families evaluated (means), candidate (i) | - | - | 400 | - | no | 14.9 / 86.8 / 100.0 |
| info | year 7: families dormant after the review / reviews written / families evaluated (means), candidate (i) | - | - | 400 | - | no | 40.8 / 131.8 / 170.0 |
| info | year 10: families dormant after the review / reviews written / families evaluated (means), candidate (i) | - | - | 400 | - | no | 72.4 / 167.6 / 240.0 |
| cost | attention: reviews written per replication, candidate (ii) (of 5080 family-reviews; a family dormant before and after a date needs none) | 4028.8475 | 4001.8059 to 4055.8891 | 400 | - | no | reported |
| cost | attention: share of the families with no edge of at least θ_min that are dormant at the end, candidate (ii) | 0.3163 | 0.3083 to 0.3246 | 91382 | - | no | reported |
| info | dormancy rule | - | - | 400 | - | no | protocol-3.1-section-9.1-forward-record |
| cost | seconds per replication spent on the model (estimates, six fits at every review, forecasts) | 726.3855 | - | 400 | - | no | reported |
| cost | of which the dormancy forecasts | 36.4499 | - | 400 | - | no | reported |
| cost | seconds for the six fits of a review, mean over every review | 17.1860 | - | 16000 | - | no | reported |
| info | model | - | - | 400 | - | no | analytic-normal-normal-3.1 |

### Dormancy under Protocol 3.1 §9.1: what it retires and what it leaves to review (candidate (i))

Premature elimination is M8 (bound 0.10 on the upper end of the interval). The other columns have no threshold: they are the attention the rule saves. A review is written for every family that is not dormant both before and after a review. **The small-sample interval** beside M8 is the one to read on a pilot: the same estimate with the delete-one-replication jackknife and a Student-t quantile, and, where no replication retired a family, the exact bound over replications, `1 − 0.025^(1/R)` (`manhattan.sim.cluster_ci`). "0.000 (0.000 to 0.000)" in the pre-registered form means no event in the replications run, not a rate of zero.

| scenario | replications | families with a true edge | retired | premature elimination (M8), pre-registered interval | **the same, small-sample interval** | families with no edge dormant at the end | families dormant at the end, of 240 | reviews written per replication | family-reviews per replication |
|---|---|---|---|---|---|---|---|---|---|
| D01 | 400 | 0 | - | - (no family has an edge) | - | 0.156 (0.150 to 0.161) | 37.4 (36.0 to 38.7) | 4533.4 (4513.9 to 4552.9) | 5080 |
| D02 | 400 | 1822 | 25 | 0.014 (0.009 to 0.019) | **0.014 (0.009 to 0.019)** | 0.154 (0.147 to 0.160) | 36.2 (34.7 to 37.8) | 4534.2 (4513.4 to 4555.1) | 5080 |
| D05 | 400 | 4530 | 94 | 0.021 (0.016 to 0.026) | **0.021 (0.016 to 0.026)** | 0.153 (0.147 to 0.160) | 35.3 (33.8 to 36.8) | 4546.9 (4525.4 to 4568.3) | 5080 |
| D08 | 400 | 32264 | 255 | 0.008 (0.007 to 0.009) | **0.008 (0.007 to 0.009)** | 0.146 (0.140 to 0.152) | 23.8 (22.8 to 24.9) | 4730.4 (4715.6 to 4745.2) | 5080 |
| D10 | 400 | 4618 | 82 | 0.018 (0.014 to 0.022) | **0.018 (0.014 to 0.022)** | 0.316 (0.308 to 0.325) | 72.4 (70.5 to 74.4) | 4028.7 (4001.7 to 4055.8) | 5080 |

### Who reaches Statistically supported, by true Sharpe ratio (candidate (i); reported, no threshold)

Among the families with a true edge that were frozen before the date, the share that held the tier at that date or an earlier one. The Sharpe ratio is the true one of the family portfolio, hedged and net. Entry needs Π^min ≥ 0.80 (the most cautious of six models), a positive forward mean, 504 forward days (252 if Romano-Wolf named a variant on the reserve) and the tier Promising. A dormant family is not evaluated. Each cell: the share, its 95% interval over replications, and the number of families it rests on; a cell with few families says little.

**D01: no edges** (400 replications): no family has an edge.

**D02: rare edges** (400 replications)

| true Sharpe ratio | by year 2 | by year 4 | by year 7 | by year 10 |
|---|---|---|---|---|
| 0.25 to 0.5 | 0.00 (0.00 to 0.00), 110 | 0.00 (0.00 to 0.00), 214 | 0.00 (0.00 to 0.00), 345 | 0.00 (0.00 to 0.00), 503 |
| 0.5 to 0.75 | 0.00 (0.00 to 0.00), 99 | 0.00 (0.00 to 0.00), 193 | 0.00 (0.00 to 0.01), 334 | 0.01 (0.00 to 0.01), 493 |
| 0.75 to 1 | 0.00 (0.00 to 0.00), 105 | 0.00 (0.00 to 0.02), 208 | 0.01 (0.00 to 0.02), 333 | 0.02 (0.01 to 0.04), 464 |
| 1 to 1.5 | 0.00 (0.00 to 0.00), 73 | 0.03 (0.01 to 0.06), 132 | 0.09 (0.06 to 0.13), 232 | 0.15 (0.11 to 0.19), 335 |
| 1.5 and above | 0.17 (0.00 to 0.57), 6 | 0.23 (0.00 to 0.46), 13 | 0.47 (0.24 to 0.71), 19 | 0.52 (0.33 to 0.70), 27 |
| all with a true edge | 0.00 (0.00 to 0.01), 393 | 0.01 (0.00 to 0.02), 760 | 0.03 (0.02 to 0.04), 1263 | 0.04 (0.03 to 0.05), 1822 |

**D05: fat tails** (400 replications)

| true Sharpe ratio | by year 2 | by year 4 | by year 7 | by year 10 |
|---|---|---|---|---|
| 0.25 to 0.5 | 0.00 (0.00 to 0.00), 261 | 0.00 (0.00 to 0.00), 512 | 0.00 (0.00 to 0.00), 897 | 0.00 (0.00 to 0.00), 1212 |
| 0.5 to 0.75 | 0.00 (0.00 to 0.00), 280 | 0.00 (0.00 to 0.00), 565 | 0.00 (0.00 to 0.00), 987 | 0.00 (0.00 to 0.01), 1401 |
| 0.75 to 1 | 0.00 (0.00 to 0.00), 217 | 0.00 (0.00 to 0.01), 418 | 0.02 (0.01 to 0.03), 711 | 0.03 (0.02 to 0.04), 1030 |
| 1 to 1.5 | 0.02 (0.01 to 0.05), 168 | 0.08 (0.05 to 0.11), 339 | 0.14 (0.11 to 0.17), 550 | 0.20 (0.18 to 0.24), 796 |
| 1.5 and above | 0.11 (0.00 to 0.28), 19 | 0.21 (0.08 to 0.35), 34 | 0.40 (0.27 to 0.54), 55 | 0.55 (0.45 to 0.65), 91 |
| all with a true edge | 0.01 (0.00 to 0.01), 945 | 0.02 (0.01 to 0.03), 1868 | 0.04 (0.03 to 0.04), 3200 | 0.05 (0.05 to 0.06), 4530 |

**D08: historical selection bias** (400 replications)

| true Sharpe ratio | by year 2 | by year 4 | by year 7 | by year 10 |
|---|---|---|---|---|
| 0.25 to 0.5 | 0.00 (0.00 to 0.00), 660 | 0.00 (0.00 to 0.00), 1321 | 0.00 (0.00 to 0.01), 2244 | 0.01 (0.01 to 0.01), 3130 |
| 0.5 to 0.75 | 0.00 (0.00 to 0.00), 1339 | 0.00 (0.00 to 0.00), 2691 | 0.02 (0.01 to 0.02), 4694 | 0.03 (0.03 to 0.04), 6676 |
| 0.75 to 1 | 0.00 (0.00 to 0.01), 1926 | 0.01 (0.01 to 0.02), 3922 | 0.07 (0.05 to 0.08), 6644 | 0.11 (0.10 to 0.13), 9363 |
| 1 to 1.5 | 0.01 (0.00 to 0.02), 2411 | 0.08 (0.06 to 0.09), 4870 | 0.22 (0.20 to 0.24), 8233 | 0.34 (0.32 to 0.36), 11579 |
| 1.5 and above | 0.08 (0.05 to 0.11), 321 | 0.27 (0.23 to 0.30), 622 | 0.55 (0.51 to 0.58), 1061 | 0.71 (0.68 to 0.73), 1516 |
| all with a true edge | 0.01 (0.01 to 0.01), 6657 | 0.04 (0.04 to 0.05), 13426 | 0.13 (0.12 to 0.14), 22876 | 0.20 (0.18 to 0.21), 32264 |

**D10: misspecified priors** (400 replications)

| true Sharpe ratio | by year 2 | by year 4 | by year 7 | by year 10 |
|---|---|---|---|---|
| 0.25 to 0.5 | 0.00 (0.00 to 0.00), 363 | 0.00 (0.00 to 0.00), 737 | 0.00 (0.00 to 0.00), 1227 | 0.00 (0.00 to 0.01), 1751 |
| 0.5 to 0.75 | 0.00 (0.00 to 0.00), 13 | 0.00 (0.00 to 0.00), 24 | 0.06 (0.00 to 0.16), 33 | 0.04 (0.00 to 0.11), 46 |
| 0.75 to 1 | 0.00 (0.00 to 0.00), 177 | 0.02 (0.01 to 0.04), 348 | 0.06 (0.04 to 0.08), 577 | 0.11 (0.08 to 0.13), 795 |
| 1 to 1.5 | 0.02 (0.01 to 0.04), 362 | 0.09 (0.07 to 0.11), 703 | 0.25 (0.22 to 0.28), 1215 | 0.36 (0.34 to 0.39), 1712 |
| 1.5 and above | 0.33 (0.22 to 0.44), 67 | 0.74 (0.66 to 0.81), 126 | 0.84 (0.80 to 0.89), 219 | 0.89 (0.86 to 0.92), 314 |
| all with a true edge | 0.03 (0.02 to 0.04), 982 | 0.08 (0.07 to 0.10), 1938 | 0.16 (0.15 to 0.18), 3271 | 0.22 (0.20 to 0.23), 4618 |


## 3. Cost of the whole development programme under version 2

Replications still to run times the seconds per replication on file (one core). Seconds measured while more jobs than cores were running are too high; the runbook gives timings on an idle core.

| part | runs | replications still to run | runs with a timing | CPU-hours |
|---|---|---|---|---|
| version 1 code: STD and LONG scenarios other than D11 | 17 | 0 | 17 of 17 | 0 |
| version 2 code: D11, full pipeline with the hedge-aware SPA test | 1 | 0 | 1 of 1 | 0 |
| version 2 code: nine hedged twins, SPA only | 9 | 0 | 9 of 9 | 0 |
| version 2 code: HB scenarios, analytic model | 5 | 0 | 5 of 5 | 0 |
| **all development runs** | 32 | 0 | | **0** |

The six fits of one review took 15.3 seconds on average over 80000 reviews (so 2.55 seconds a fit), and the model's share of a replication 649 seconds. The sampled model of 3.0 did not finish one replication in 2 hours 31 minutes of CPU time at a fifth of its budget.

## 4. The adaptive channel on the reserve: the evidence on file

Version 1's pilot of D09b (2000 replications): the SPA test recomputed on the full set after three adaptive rounds on the reserve rejects **0.3348 (0.3318 to 0.3377)** of families with no edge at the 0.05 level. This is the evidence Protocol 3.1 §5.3 cites for the rule that adaptive-channel families carry zero evidential weight on the reserve. The rule is enforced by `tests/test_manhattan_adaptive_weight.py` (criterion V14); D09b itself is unchanged by version 2 and is decided, with V10(b), on the full run.

## Readings of SIM_PREREG_v2.md

Every place where the code had to fix a detail the text leaves open.

- **Seeds and worlds.** Version 1's master seed and stream keys, so D11 and the HB scenarios are the worlds version 1 drew. A twin draws from its version 1 scenario's streams: its true hedged returns are those of that scenario's version 1 run, and its oracle column reproduces that run's SPA counts replication by replication.
- **D11 and the twins: the hedge layer.** One core factor for the whole programme (daily volatility 1, annualised Sharpe ratio 0.6); one β path per hypothesis, a random walk from 0.5 with annual standard deviation 0.3; hedge cost 0; no hedge in a family's first 252 days. The unhedged returns are rebuilt from the same random streams the world used; a test checks that hedging them reproduces the family's returns exactly.
- **Hedge-aware SPA (Protocol 3.1 §5.1).** The pseudo-series of a resample is the 756 actual days before the reserve window followed by the resampled window. Each family's three tests (hedge-aware, 3.0 on the estimated hedge, 3.0 on the true hedged returns) start from the same generator state, so they see the same block draws; the number of resamples (999, then 9,999 when p ≤ 0.10) is decided by each test's own p-value.
- **Twins.** The three SPA tests and Romano-Wolf at 0.05 only: no screening, no forward test (those belong to the version 1 scenario). D09a and D09b have no twin.
- **HB: estimates.** Annualised sample Sharpe ratios of the family portfolio on the reserve window and on the forward record (63 forward days at least). Standard errors from a joint stationary bootstrap per batch (199 resamples).
- **HB: the common share r.** For every pair of families with a forward estimate, the sample correlation of the two forward return series over common dates times the number of common dates over the geometric mean of the two lengths; r is the average over pairs, floored at 0. It is the only dependence between families the model is given.
- **HB: mechanism classes.** Three classes assigned at random at freeze (the truth has none).
- **HB: when a fit is used.** At most 1% of the posterior mass of μ_A on the two end nodes of its grid; a review needs all six fits. There is no sampler and no convergence diagnostic.
- **HB: dormancy forecast.** Version 1's normal-update approximation (no refit), fed with 200 draws of θ_f per family and model from the closed-form posterior; not evaluated at the last date.
- **HB: dormancy rule.** Protocol 3.1 §9.1 (the forward-record rule, a pre-adoption change): dormant when the forecast PP^max and the one-sided p-value p^F of the family's own forward record against an edge of θ_min are both below 0.05 at two consecutive reviews (p^F is 1 until the family has 252 forward days); reactivated when either is at least 0.15. p^F is computed from the forward Sharpe estimate and standard error handed to the model. At the last review there is no forecast, so no family becomes dormant there; a dormant family is reactivated there if p^F ≥ 0.15. A review is "written" for every family that is not dormant both before and after the review.
- **HB: who reaches Statistically supported.** A family counts from the first review at which it holds the tier, whether or not it leaves later. Its true Sharpe ratio is that of the family portfolio over its forward life (SIM_PREREG section 2.4). The table reads the state at years 2, 4, 7 and 10.
- **HB: review dates.** Every 63 trading days, 40 reviews (SIM_PREREG_v2 amendment 1: the cadence production uses, in place of version 1's four dates). M7 and M9 are read at years 2, 4, 7 and 10; M12 is counted over all 40 reviews; M8 is the state after the last. Consecutive reviews are a quarter apart. Records made with any other step are refused.
- **HB: naive estimate (M9).** Version 1's: the largest sample Sharpe ratio among the family's variants, each over all its data up to the evaluation date.
- **Timing.** Seconds are wall-clock per replication inside a worker and are inflated whenever more jobs than cores run at once.

## Runs of the changed parts on record

From `results/manhattan_sim/runs.jsonl`: every run made with `--prereg v2`, and every note written during this revision (a start with no end is an abandoned run).

| time (UTC) | run | event | scenario | size | label | replications | status | commit | v2 hash |
|---|---|---|---|---|---|---|---|---|---|
| 2026-11-12T15:01:00Z | 5d91c1ab5300 | start | D01 | HB | pilot | 0/12 | started | `d046e2a` | `67707330` |
| 2026-11-12T15:04:44Z | 5d91c1ab5300 | end | D01 | HB | pilot | 12/12 | completed | `d046e2a` | `67707330` |
| 2026-11-12T15:04:45Z | 971ddabe2e45 | start | D02 | HB | pilot | 0/12 | started | `d046e2a` | `67707330` |
| 2026-11-12T15:09:21Z | 971ddabe2e45 | end | D02 | HB | pilot | 12/12 | completed | `d046e2a` | `67707330` |
| 2026-11-12T15:09:22Z | 0398140eaa7d | start | D05 | HB | pilot | 0/12 | started | `d046e2a` | `67707330` |
| 2026-11-12T15:13:03Z | ad59d7770757 | start | D11 | STD | pilot | 0/36 | started | `d046e2a` | `67707330` |
| 2026-11-12T16:11:22Z | ad59d7770757 | end | D11 | STD | pilot | 36/36 | completed | `d046e2a` | `67707330` |
| 2026-11-12T16:11:34Z | 9e0e43a40f93 | start | D05h | STD | pilot | 0/6 | started | `d046e2a` | `67707330` |
| 2026-11-12T16:20:32Z | 9e0e43a40f93 | end | D05h | STD | pilot | 6/6 | completed | `d046e2a` | `67707330` |
| 2026-11-12T16:20:33Z | bd9f6f7f18e2 | start | D07ah | STD | pilot | 0/6 | started | `d046e2a` | `67707330` |
| 2026-11-12T16:31:32Z | bd9f6f7f18e2 | end | D07ah | STD | pilot | 6/6 | completed | `d046e2a` | `67707330` |
| 2026-11-12T16:31:33Z | c383bf24b6a0 | start | D03h | STD | pilot | 0/6 | started | `d046e2a` | `67707330` |
| 2026-11-12T16:41:37Z | c383bf24b6a0 | end | D03h | STD | pilot | 6/6 | completed | `d046e2a` | `67707330` |
| 2026-11-12T16:41:38Z | 6878b7704297 | start | D06h | STD | pilot | 0/6 | started | `d046e2a` | `67707330` |
| 2026-11-12T16:50:19Z | 6878b7704297 | end | D06h | STD | pilot | 6/6 | completed | `d046e2a` | `67707330` |
| 2026-11-12T16:50:20Z | bd6caadd5ad0 | start | D08h | STD | pilot | 0/6 | started | `d046e2a` | `67707330` |
| 2026-11-12T17:10:04Z | bd6caadd5ad0 | end | D08h | STD | pilot | 6/6 | completed | `d046e2a` | `67707330` |
| 2026-11-12T17:10:04Z | c009e681fde3 | start | D04h | STD | pilot | 0/6 | started | `d046e2a` | `67707330` |
| 2026-11-12T17:17:13Z | c009e681fde3 | end | D04h | STD | pilot | 6/6 | completed | `d046e2a` | `67707330` |
| 2026-11-12T17:17:14Z | 98ae6456ae63 | start | D07bh | STD | pilot | 0/6 | started | `d046e2a` | `67707330` |
| 2026-11-12T17:25:22Z | 98ae6456ae63 | end | D07bh | STD | pilot | 6/6 | completed | `d046e2a` | `67707330` |
| 2026-11-12T17:25:22Z | 6d8b09c66e33 | start | D01h | STD | pilot | 0/6 | started | `d046e2a` | `67707330` |
| 2026-11-12T17:34:56Z | 6d8b09c66e33 | end | D01h | STD | pilot | 6/6 | completed | `d046e2a` | `67707330` |
| 2026-11-12T17:34:57Z | f83e62a9fb6f | start | D02h | STD | pilot | 0/6 | started | `d046e2a` | `67707330` |
| 2026-11-12T17:44:27Z | f83e62a9fb6f | end | D02h | STD | pilot | 6/6 | completed | `d046e2a` | `67707330` |
| 2026-11-12T17:44:28Z | 18ddf07d6aa9 | start | D01 | HB | pilot | 0/12 | started | `8ba5b3a` | `67707330` |
| 2026-11-12T17:48:07Z | 18ddf07d6aa9 | end | D01 | HB | pilot | 12/12 | completed | `8ba5b3a` | `67707330` |
| 2026-11-12T17:48:08Z | 59e64b5cc1f9 | start | D02 | HB | pilot | 0/12 | started | `8ba5b3a` | `67707330` |
| 2026-11-12T17:52:05Z | 59e64b5cc1f9 | end | D02 | HB | pilot | 12/12 | completed | `8ba5b3a` | `67707330` |
| 2026-11-12T17:52:06Z | 2fd94f28390c | start | D05 | HB | pilot | 0/12 | started | `8ba5b3a` | `67707330` |
| 2026-11-12T17:56:39Z | 2fd94f28390c | end | D05 | HB | pilot | 12/12 | completed | `8ba5b3a` | `67707330` |
| 2026-11-12T17:56:40Z | 57bb4e9fab20 | start | D08 | HB | pilot | 0/12 | started | `8ba5b3a` | `67707330` |
| 2026-11-12T18:04:37Z | 57bb4e9fab20 | end | D08 | HB | pilot | 12/12 | completed | `8ba5b3a` | `67707330` |
| 2026-11-12T18:04:38Z | 9a14591faac1 | start | D10 | HB | pilot | 0/12 | started | `8ba5b3a` | `67707330` |
| 2026-11-12T18:09:07Z | 9a14591faac1 | end | D10 | HB | pilot | 12/12 | completed | `8ba5b3a` | `67707330` |
| 2026-11-12T18:09:24Z | note-5M-01 | note | D11 | STD | development | 40/40 | note | `b0ec9c3` (dirty) | `67707330` |
| 2026-11-12T18:09:24Z | note-5M-02 | note | D11 | STD | development | 12/12 | note | `b0ec9c3` (dirty) | `67707330` |
| 2026-11-12T18:09:24Z | note-5M-03 | note | D01,D02,D05,D08,D10 | HB | development | 20/20 | note | `b0ec9c3` (dirty) | `67707330` |
| 2026-11-12T23:18:37Z | 9e0b73ea7505 | start | D01 | HB | pilot | 0/12 | started | `9b1f068` | `77496b2f` |
| 2026-11-12T23:22:09Z | 9e0b73ea7505 | end | D01 | HB | pilot | 12/12 | completed | `9b1f068` | `77496b2f` |
| 2026-11-12T23:22:09Z | e8ebeba718f3 | start | D02 | HB | pilot | 0/12 | started | `9b1f068` | `77496b2f` |
| 2026-11-12T23:25:50Z | e8ebeba718f3 | end | D02 | HB | pilot | 12/12 | completed | `9b1f068` | `77496b2f` |
| 2026-11-12T23:25:50Z | 2b3b7fe9ba21 | start | D05 | HB | pilot | 0/12 | started | `9b1f068` | `77496b2f` |
| 2026-11-12T23:29:54Z | 2b3b7fe9ba21 | end | D05 | HB | pilot | 12/12 | completed | `9b1f068` | `77496b2f` |
| 2026-11-12T23:29:54Z | 6f44098d637b | start | D08 | HB | pilot | 0/12 | started | `9b1f068` | `77496b2f` |
| 2026-11-12T23:37:29Z | 6f44098d637b | end | D08 | HB | pilot | 12/12 | completed | `9b1f068` | `77496b2f` |
| 2026-11-12T23:37:29Z | 763f0b2fbc9d | start | D10 | HB | pilot | 0/12 | started | `9b1f068` | `77496b2f` |
| 2026-11-12T23:41:40Z | 763f0b2fbc9d | end | D10 | HB | pilot | 12/12 | completed | `9b1f068` | `77496b2f` |
| 2026-11-13T00:24:25Z | note-6M-01 | note | D02,D05,D08,D10 | HB | development | 48/48 | note | `b5e64c3` | `77496b2f` |
| 2026-11-13T00:24:25Z | note-6M-02 | note | D02,D05,D08,D10 | HB | development | 48/48 | note | `b5e64c3` | `77496b2f` |
| 2026-11-13T00:24:25Z | note-6M-03 | note | D02,D05,D08,D10 | HB | development | 48/48 | note | `b5e64c3` | `77496b2f` |
| 2026-11-13T00:24:25Z | note-6M-04 | note | D02,D05,D08,D10 | HB | development | 48/48 | note | `9b1f068` (dirty) | `77496b2f` |
| 2026-11-13T02:01:48Z | note-6Mb-01 | note | D02,D05,D08,D10 | HB | development | 48/48 | note | `c914421` (dirty) | `77496b2f` |
| 2026-11-13T02:01:48Z | note-6Mb-02 | note | D02,D05,D08,D10 | HB | development | 96/96 | note | `c914421` (dirty) | `77496b2f` |
| 2026-11-13T02:01:48Z | note-6Mb-03 | note | none | STD | development | 0/0 | note | `c914421` (dirty) | `77496b2f` |
| 2026-11-13T02:01:48Z | note-6Mb-04 | note | D02,D08,D11,D05h | STD | development | 20/20 | note | `c914421` (dirty) | `77496b2f` |
| 2026-11-13T02:01:48Z | note-6Mb-05 | note | D02,D10 | HB | development | 54/54 | note | `c914421` (dirty) | `77496b2f` |
| 2026-11-13T11:14:00Z | note-10M-01 | note | D08 | HB | development | 12/12 | note | `02f3c0e` (dirty) | `db980490` |
| 2026-11-13T11:18:54Z | 324840ecc1b1 | start | D01 | HB | pilot | 0/6 | started | `8bcfd72` | `65c19e68` |
| 2026-11-13T11:39:51Z | 324840ecc1b1 | end | D01 | HB | pilot | 6/6 | completed | `8bcfd72` | `65c19e68` |
| 2026-11-13T11:39:52Z | e386ab2988f8 | start | D02 | HB | pilot | 0/6 | started | `8bcfd72` | `65c19e68` |
| 2026-11-13T12:02:48Z | e386ab2988f8 | end | D02 | HB | pilot | 6/6 | completed | `8bcfd72` | `65c19e68` |
| 2026-11-13T12:02:49Z | 56b789f676ba | start | D05 | HB | pilot | 0/6 | started | `8bcfd72` | `65c19e68` |
| 2026-11-13T12:30:54Z | 9e227e84eed4 | start | D10 | HB | pilot | 0/6 | started | `90bb59f` | `65c19e68` |
| 2026-11-13T12:33:24Z | 56b789f676ba | end | D05 | HB | pilot | 6/6 | completed | `8bcfd72` | `65c19e68` |
| 2026-11-13T12:33:25Z | 78a4ce38ac9e | start | D08 | HB | pilot | 0/6 | started | `8bcfd72` | `65c19e68` |
| 2026-11-13T13:27:50Z | 78a4ce38ac9e | end | D08 | HB | pilot | 6/6 | completed | `8bcfd72` | `65c19e68` |
| 2026-11-13T13:27:51Z | 369c3b8bef4c | start | D10 | HB | pilot | 0/6 | started | `8bcfd72` | `65c19e68` |
| 2026-11-13T14:00:05Z | 369c3b8bef4c | end | D10 | HB | pilot | 6/6 | completed | `8bcfd72` | `65c19e68` |
| 2026-11-13T14:00:07Z | 2e0c1c211095 | start | D01 | HB | pilot | 0/6 | started | `8bcfd72` | `65c19e68` |
| 2026-11-13T14:18:50Z | 9e227e84eed4 | end | D10 | HB | pilot | 6/6 | completed | `90bb59f` | `65c19e68` |
| 2026-11-13T14:18:51Z | ac7b97af4527 | start | D08 | HB | pilot | 0/3 | started | `90bb59f` | `65c19e68` |
| 2026-11-13T14:25:51Z | 2e0c1c211095 | end | D01 | HB | pilot | 6/6 | completed | `8bcfd72` | `65c19e68` |
| 2026-11-13T14:25:52Z | a7fc1d188cef | start | D02 | HB | pilot | 0/6 | started | `8bcfd72` | `65c19e68` |
| 2026-11-13T14:54:53Z | a7fc1d188cef | end | D02 | HB | pilot | 6/6 | completed | `8bcfd72` | `65c19e68` |
| 2026-11-13T14:54:54Z | 5d837fc3582f | start | D05 | HB | pilot | 0/6 | started | `8bcfd72` | `65c19e68` |
| 2026-11-13T15:24:30Z | 5d837fc3582f | end | D05 | HB | pilot | 6/6 | completed | `8bcfd72` | `65c19e68` |
| 2026-11-13T15:24:34Z | 5be62146b4f1 | start | D08 | HB | pilot | 0/3 | started | `90bb59f` | `65c19e68` |
| 2026-11-13T15:29:11Z | ac7b97af4527 | end | D08 | HB | pilot | 3/3 | completed | `90bb59f` | `65c19e68` |
| 2026-11-13T15:49:46Z | 5be62146b4f1 | end | D08 | HB | pilot | 3/3 | completed | `90bb59f` | `65c19e68` |
| 2026-11-13T11:13:04Z | 4a387aab2161 | start | D01 | HB | pilot | 0/6 | started | `02f3c0e` | `db980490` |
| 2026-11-13T15:49:59Z | note-10M-02 | note | D01 | HB | pilot | 0/6 | note | `90bb59f` (dirty) | `65c19e68` |
| 2026-11-13T15:49:59Z | note-10M-03 | note | D02,D05,D08,D10 | HB | development | 0/0 | note | `90bb59f` (dirty) | `65c19e68` |
| 2026-11-13T21:45:59Z | 922dd8992dd3 | start | D11 | STD | part | 0/109 | started | `1a7f653` | `65c19e68` |
| 2026-11-13T21:56:54Z | aa997a467dee | start | D11 | STD | part | 0/109 | started | `1a7f653` | `65c19e68` |
| 2026-11-13T21:56:56Z | 70039b8feae9 | start | D11 | STD | part | 0/109 | started | `1a7f653` | `65c19e68` |
| 2026-11-13T21:59:02Z | b50a08fd1f51 | start | D11 | STD | part | 0/109 | started | `1a7f653` | `65c19e68` |
| 2026-11-13T22:06:19Z | 671df9e66711 | start | D11 | STD | part | 0/109 | started | `1a7f653` | `65c19e68` |
| 2026-11-13T22:09:26Z | 1f2e8de130d1 | start | D11 | STD | part | 0/109 | started | `1a7f653` | `65c19e68` |
| 2026-11-13T22:15:57Z | dbd280d5b714 | start | D11 | STD | part | 0/109 | started | `1a7f653` | `65c19e68` |
| 2026-11-13T22:16:35Z | b47d16685c3b | start | D11 | STD | part | 0/109 | started | `1a7f653` | `65c19e68` |
| 2026-11-13T22:21:16Z | 93933e0c3e7d | start | D11 | STD | part | 0/109 | started | `1a7f653` | `65c19e68` |
| 2026-11-13T22:24:49Z | 2cef6f942f2b | start | D11 | STD | part | 0/109 | started | `1a7f653` | `65c19e68` |
| 2026-11-13T22:34:17Z | eed63f96642d | start | D11 | STD | part | 0/109 | started | `1a7f653` | `65c19e68` |
| 2026-11-13T22:36:05Z | 60637f4c9d2f | start | D11 | STD | part | 0/109 | started | `1a7f653` | `65c19e68` |
| 2026-11-13T22:38:43Z | cf89a7546b20 | start | D11 | STD | part | 0/109 | started | `1a7f653` | `65c19e68` |
| 2026-11-13T22:43:48Z | 8e508d522d41 | start | D11 | STD | part | 0/109 | started | `1a7f653` | `65c19e68` |
| 2026-11-13T22:46:33Z | d7249fc023fb | start | D11 | STD | part | 0/109 | started | `1a7f653` | `65c19e68` |
| 2026-11-13T22:49:16Z | f596e99bde23 | start | D11 | STD | part | 0/109 | started | `1a7f653` | `65c19e68` |
| 2026-11-13T22:53:36Z | 984f37cef946 | start | D11 | STD | part | 0/109 | started | `1a7f653` | `65c19e68` |
| 2026-11-13T22:55:12Z | 18a1392ae162 | start | D11 | STD | part | 0/109 | started | `1a7f653` | `65c19e68` |
| 2026-11-13T23:18:09Z | cc38a543eee2 | start | D11 | STD | part | 0/2 | started | `1a7f653` | `65c19e68` |
| 2026-11-13T23:23:36Z | cc38a543eee2 | end | D11 | STD | part | 2/2 | completed | `1a7f653` | `65c19e68` |
| 2026-11-13T23:52:24Z | aa997a467dee | end | D11 | STD | part | 109/109 | completed | `1a7f653` | `65c19e68` |
| 2026-11-13T23:56:46Z | 70039b8feae9 | end | D11 | STD | part | 109/109 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T00:04:43Z | dbd280d5b714 | end | D11 | STD | part | 109/109 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T00:12:24Z | 922dd8992dd3 | end | D11 | STD | part | 109/109 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T00:35:31Z | 1f2e8de130d1 | end | D11 | STD | part | 109/109 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T00:38:34Z | b47d16685c3b | end | D11 | STD | part | 109/109 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T00:39:14Z | b50a08fd1f51 | end | D11 | STD | part | 109/109 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T00:40:02Z | 93933e0c3e7d | end | D11 | STD | part | 109/109 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T00:40:41Z | f596e99bde23 | end | D11 | STD | part | 109/109 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T00:42:40Z | 984f37cef946 | end | D11 | STD | part | 109/109 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T00:53:21Z | cf89a7546b20 | end | D11 | STD | part | 109/109 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T01:03:29Z | 60637f4c9d2f | end | D11 | STD | part | 109/109 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T01:04:27Z | 18a1392ae162 | end | D11 | STD | part | 109/109 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T01:14:33Z | 2cef6f942f2b | end | D11 | STD | part | 109/109 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T01:18:01Z | d7249fc023fb | end | D11 | STD | part | 109/109 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T01:35:53Z | eed63f96642d | end | D11 | STD | part | 109/109 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T01:36:52Z | 671df9e66711 | end | D11 | STD | part | 109/109 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T01:49:28Z | efbfb523d710 | start | D01h | STD | part | 0/141 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T02:00:58Z | d7e3495f36c1 | start | D01h | STD | part | 0/141 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T02:01:10Z | 8910499dec43 | start | D01h | STD | part | 0/112 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T02:02:53Z | 8e508d522d41 | end | D11 | STD | part | 109/109 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T02:03:30Z | 17e7d620e1ee | start | D02h | STD | part | 0/157 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T02:12:52Z | 36365da911ae | start | D02h | STD | part | 0/157 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T02:15:32Z | ed7986eb17e7 | start | D02h | STD | part | 0/80 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T02:47:15Z | 4e78696d8139 | start | D03h | STD | part | 0/134 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T02:53:06Z | 93358c5296ec | start | D03h | STD | part | 0/134 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T02:53:39Z | 9e37c5ab97fd | start | D03h | STD | part | 0/126 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T02:56:56Z | b9b11ad0587d | start | D04h | STD | part | 0/198 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T03:07:37Z | 31177aec17b6 | start | D04h | STD | part | 0/196 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T03:08:08Z | d7bbd2af02be | start | D05h | STD | part | 0/140 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T03:08:21Z | 957288cf0acb | start | D05h | STD | part | 0/140 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T03:10:25Z | ed0c1a3742a8 | start | D05h | STD | part | 0/114 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T03:31:22Z | 9a0aea1b7f90 | start | D06h | STD | part | 0/163 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T03:31:41Z | bc6881fb8054 | start | D06h | STD | part | 0/163 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T03:36:58Z | 8910499dec43 | end | D01h | STD | part | 112/112 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T03:37:43Z | 2690befa98ac | start | D06h | STD | part | 0/68 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T03:43:42Z | 8c10bd566c4a | start | D07ah | STD | part | 0/134 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T03:45:02Z | ae36d7b74f87 | start | D07ah | STD | part | 0/134 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T03:47:05Z | 4da549e98d40 | start | D07ah | STD | part | 0/126 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T03:50:00Z | 902d054f0af7 | start | D07bh | STD | part | 0/167 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T03:55:24Z | ed7986eb17e7 | end | D02h | STD | part | 80/80 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T03:56:09Z | 9c7a48a10edf | start | D07bh | STD | part | 0/167 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T04:30:38Z | efbfb523d710 | end | D01h | STD | part | 141/141 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T04:31:20Z | a2a3a5cf71aa | start | D07bh | STD | part | 0/60 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T04:31:39Z | d7e3495f36c1 | end | D01h | STD | part | 141/141 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T04:32:13Z | 28f94831bdde | start | D08h | STD | part | 0/68 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T04:55:02Z | 17e7d620e1ee | end | D02h | STD | part | 157/157 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T04:55:38Z | 94595d6b623d | start | D08h | STD | part | 0/68 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T05:08:53Z | 36365da911ae | end | D02h | STD | part | 157/157 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T05:09:28Z | 4d716cca258b | start | D08h | STD | part | 0/68 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T05:18:14Z | 2690befa98ac | end | D06h | STD | part | 68/68 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T05:18:48Z | cc4942096f91 | start | D08h | STD | part | 0/68 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T05:22:03Z | ed0c1a3742a8 | end | D05h | STD | part | 114/114 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T05:22:39Z | 9d256fff81a8 | start | D08h | STD | part | 0/68 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T05:40:14Z | 4e78696d8139 | end | D03h | STD | part | 134/134 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T05:40:57Z | 504e335378cf | start | D08h | STD | part | 0/54 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T05:45:16Z | a2a3a5cf71aa | end | D07bh | STD | part | 60/60 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T05:45:56Z | 1a4ef5a5806c | start | D01 | HB | part | 0/47 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T05:57:17Z | 8c10bd566c4a | end | D07ah | STD | part | 134/134 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T05:57:56Z | a571a233a536 | start | D01 | HB | part | 0/47 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T06:04:23Z | 93358c5296ec | end | D03h | STD | part | 134/134 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T06:04:58Z | ed58911cd376 | start | D01 | HB | part | 0/47 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T06:14:06Z | 957288cf0acb | end | D05h | STD | part | 140/140 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T06:15:38Z | d7bbd2af02be | end | D05h | STD | part | 140/140 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T06:16:11Z | f2d816874e63 | start | D01 | HB | part | 0/47 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T06:17:12Z | 4da549e98d40 | end | D07ah | STD | part | 126/126 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T06:17:44Z | 396217086834 | start | D01 | HB | part | 0/47 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T06:29:39Z | 99b087ba5cb8 | start | D01 | HB | part | 0/47 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T06:29:43Z | 9e37c5ab97fd | end | D03h | STD | part | 126/126 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T06:30:34Z | e280d899586a | start | D01 | HB | part | 0/47 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T06:54:22Z | ae36d7b74f87 | end | D07ah | STD | part | 134/134 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T06:55:10Z | 7e50f84dd5c3 | start | D01 | HB | part | 0/47 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T07:00:29Z | 28f94831bdde | end | D08h | STD | part | 68/68 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T07:00:58Z | 14b55d1ed6fa | start | D01 | HB | part | 0/12 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T07:02:27Z | bc6881fb8054 | end | D06h | STD | part | 163/163 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T07:03:17Z | a3cd7dd50096 | start | D02 | HB | part | 0/42 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T07:04:59Z | 902d054f0af7 | end | D07bh | STD | part | 167/167 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T07:05:40Z | 1a8b2d66e044 | start | D02 | HB | part | 0/42 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T07:06:59Z | 9a0aea1b7f90 | end | D06h | STD | part | 163/163 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T07:07:33Z | db166d581256 | start | D02 | HB | part | 0/42 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T07:09:09Z | 31177aec17b6 | end | D04h | STD | part | 196/196 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T07:09:50Z | ce60949e23ad | start | D02 | HB | part | 0/42 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T07:23:59Z | 14b55d1ed6fa | end | D01 | HB | part | 12/12 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T07:24:41Z | cd24b74b4477 | start | D02 | HB | part | 0/42 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T07:25:07Z | 94595d6b623d | end | D08h | STD | part | 68/68 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T07:25:42Z | 3afb1c2f28db | start | D02 | HB | part | 0/42 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T07:32:47Z | cc4942096f91 | end | D08h | STD | part | 68/68 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T07:33:31Z | 09249152dece | start | D02 | HB | part | 0/42 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T07:34:50Z | 4d716cca258b | end | D08h | STD | part | 68/68 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T07:35:27Z | 6bdb4aeee10f | start | D02 | HB | part | 0/42 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T07:47:04Z | 396217086834 | end | D01 | HB | part | 47/47 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T07:47:40Z | b9b11ad0587d | end | D04h | STD | part | 166/198 | interrupted | `1a7f653` | `65c19e68` |
| 2026-11-14T07:47:45Z | 6cdb2efc43af | start | D02 | HB | part | 0/42 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T07:48:13Z | 47369db98e1e | start | D02 | HB | part | 0/10 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T07:56:38Z | a571a233a536 | end | D01 | HB | part | 47/47 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T07:57:08Z | 3c8fa9e4ea6b | start | D05 | HB | part | 0/35 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T07:58:15Z | 504e335378cf | end | D08h | STD | part | 54/54 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T07:58:56Z | ffe69e869c0a | start | D05 | HB | part | 0/35 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T07:59:12Z | 9c7a48a10edf | end | D07bh | STD | part | 167/167 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T08:00:00Z | 400dca1a29c3 | start | D05 | HB | part | 0/35 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T08:15:03Z | 47369db98e1e | end | D02 | HB | part | 10/10 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T08:15:33Z | abba831b4db9 | start | D05 | HB | part | 0/35 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T08:17:50Z | e280d899586a | end | D01 | HB | part | 47/47 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T08:18:25Z | 57ac9a36882f | start | D05 | HB | part | 0/35 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T08:18:30Z | 99b087ba5cb8 | end | D01 | HB | part | 47/47 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T08:19:18Z | e3a68cce4ad0 | start | D05 | HB | part | 0/35 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T08:21:44Z | 9d256fff81a8 | end | D08h | STD | part | 68/68 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T08:22:26Z | 16a59d9279db | start | D05 | HB | part | 0/35 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T08:29:49Z | f2d816874e63 | end | D01 | HB | part | 47/47 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T08:30:24Z | 13f92b9d1076 | start | D05 | HB | part | 0/35 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T08:34:36Z | 1a4ef5a5806c | end | D01 | HB | part | 47/47 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T08:35:18Z | 20985e5f658b | start | D05 | HB | part | 0/35 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T08:40:15Z | ed58911cd376 | end | D01 | HB | part | 47/47 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T08:40:52Z | 5d54597528cf | start | D05 | HB | part | 0/35 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T08:48:34Z | db166d581256 | end | D02 | HB | part | 42/42 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T08:49:08Z | 6efe69b3cffa | start | D05 | HB | part | 0/35 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T09:09:08Z | 3c8fa9e4ea6b | end | D05 | HB | part | 35/35 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T09:09:48Z | b3be2c90a1d3 | start | D05 | HB | part | 0/3 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T09:21:50Z | b3be2c90a1d3 | end | D05 | HB | part | 3/3 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T09:22:38Z | 18783ad260dc | start | D08 | HB | part | 0/20 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T09:25:46Z | cd24b74b4477 | end | D02 | HB | part | 42/42 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T09:26:22Z | 7d6d09de21f5 | start | D08 | HB | part | 0/20 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T09:26:27Z | 09249152dece | end | D02 | HB | part | 42/42 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T09:27:04Z | abf09290cfbf | start | D08 | HB | part | 0/20 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T09:28:04Z | 6cdb2efc43af | end | D02 | HB | part | 42/42 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T09:28:43Z | 1a8b2d66e044 | end | D02 | HB | part | 42/42 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T09:28:49Z | b767179d701c | start | D08 | HB | part | 0/20 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T09:29:22Z | a3cd7dd50096 | end | D02 | HB | part | 42/42 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T09:29:23Z | ea48515c242f | start | D08 | HB | part | 0/20 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T09:29:51Z | 0632c631e723 | start | D08 | HB | part | 0/20 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T09:31:05Z | abba831b4db9 | end | D05 | HB | part | 35/35 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T09:31:19Z | 7e50f84dd5c3 | end | D01 | HB | part | 47/47 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T09:31:40Z | f9a0c51d5806 | start | D08 | HB | part | 0/20 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T09:31:53Z | c0c5f0aa9717 | start | D08 | HB | part | 0/20 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T09:37:26Z | ce60949e23ad | end | D02 | HB | part | 42/42 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T09:38:01Z | a4bd645b2f93 | start | D08 | HB | part | 0/20 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T09:48:37Z | 3afb1c2f28db | end | D02 | HB | part | 42/42 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T09:49:13Z | 32bcc9168101 | start | D08 | HB | part | 0/20 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T09:58:32Z | 6bdb4aeee10f | end | D02 | HB | part | 42/42 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T09:59:15Z | 74f3269f79a2 | start | D08 | HB | part | 0/20 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T10:06:10Z | 6efe69b3cffa | end | D05 | HB | part | 35/35 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T10:06:50Z | 240ba88f78e6 | start | D08 | HB | part | 0/20 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T10:07:45Z | ffe69e869c0a | end | D05 | HB | part | 35/35 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T10:08:19Z | 35f4ef6bf335 | start | D08 | HB | part | 0/20 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T10:13:21Z | 5d54597528cf | end | D05 | HB | part | 35/35 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T10:14:02Z | 7c176fe54161 | start | D08 | HB | part | 0/20 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T10:16:33Z | 400dca1a29c3 | end | D05 | HB | part | 35/35 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T10:17:05Z | f0e74e085b5b | start | D08 | HB | part | 0/20 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T10:31:58Z | 16a59d9279db | end | D05 | HB | part | 35/35 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T10:32:40Z | 5b5acad6405d | start | D08 | HB | part | 0/20 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T10:34:01Z | 57ac9a36882f | end | D05 | HB | part | 35/35 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T10:34:39Z | e34f5d1b83e1 | start | D08 | HB | part | 0/20 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T10:35:15Z | e3a68cce4ad0 | end | D05 | HB | part | 35/35 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T10:35:56Z | 8391152da387 | start | D08 | HB | part | 0/20 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T10:39:28Z | 13f92b9d1076 | end | D05 | HB | part | 35/35 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T10:40:08Z | d03b898defe4 | start | D08 | HB | part | 0/20 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T10:48:14Z | 7d6d09de21f5 | end | D08 | HB | part | 20/20 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T10:48:55Z | 4c9261206758 | start | D08 | HB | part | 0/8 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T10:49:11Z | 20985e5f658b | end | D05 | HB | part | 35/35 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T10:49:55Z | a123844e5e2d | start | D10 | HB | part | 0/30 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T10:51:42Z | 0632c631e723 | end | D08 | HB | part | 20/20 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T10:52:13Z | 7d2fe83687d1 | start | D10 | HB | part | 0/30 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T11:05:46Z | abf09290cfbf | end | D08 | HB | part | 20/20 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T11:06:27Z | 3eb69721cebf | start | D10 | HB | part | 0/30 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T11:10:03Z | ea48515c242f | end | D08 | HB | part | 20/20 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T11:10:38Z | f9a0c51d5806 | end | D08 | HB | part | 20/20 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T11:10:44Z | f7006c4baa06 | start | D10 | HB | part | 0/30 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T11:11:21Z | f7d6ccc34859 | start | D10 | HB | part | 0/30 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T11:19:26Z | a4bd645b2f93 | end | D08 | HB | part | 20/20 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T11:20:08Z | 4a078afb3ad2 | start | D10 | HB | part | 0/30 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T11:20:20Z | 18783ad260dc | end | D08 | HB | part | 20/20 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T11:21:07Z | 8da707a9958a | start | D10 | HB | part | 0/30 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T11:31:17Z | 35f4ef6bf335 | end | D08 | HB | part | 20/20 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T11:31:23Z | 32bcc9168101 | end | D08 | HB | part | 20/20 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T11:31:55Z | 0a83d6447f65 | start | D10 | HB | part | 0/30 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T11:31:56Z | aa855ba932cc | start | D10 | HB | part | 0/30 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T11:32:00Z | 4c9261206758 | end | D08 | HB | part | 8/8 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T11:32:41Z | 8ced63dd098a | start | D10 | HB | part | 0/30 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T11:37:29Z | f0e74e085b5b | end | D08 | HB | part | 20/20 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T11:37:44Z | c0c5f0aa9717 | end | D08 | HB | part | 20/20 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T11:38:12Z | 4f1d73f9e64d | start | D10 | HB | part | 0/30 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T11:38:13Z | 010913be5328 | start | D10 | HB | part | 0/30 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T11:55:08Z | b767179d701c | end | D08 | HB | part | 20/20 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T11:55:42Z | 371207951894 | start | D10 | HB | part | 0/28 | started | `1a7f653` | `65c19e68` |
| 2026-11-14T12:22:57Z | 74f3269f79a2 | end | D08 | HB | part | 20/20 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T12:24:31Z | 5b5acad6405d | end | D08 | HB | part | 20/20 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T12:27:57Z | 7d2fe83687d1 | end | D10 | HB | part | 30/30 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T12:31:46Z | e34f5d1b83e1 | end | D08 | HB | part | 20/20 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T12:31:56Z | 240ba88f78e6 | end | D08 | HB | part | 20/20 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T12:37:16Z | 8391152da387 | end | D08 | HB | part | 20/20 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T12:50:14Z | 0a83d6447f65 | end | D10 | HB | part | 30/30 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T12:59:35Z | 010913be5328 | end | D10 | HB | part | 30/30 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T13:04:58Z | d03b898defe4 | end | D08 | HB | part | 20/20 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T13:07:34Z | 7c176fe54161 | end | D08 | HB | part | 20/20 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T13:14:07Z | a123844e5e2d | end | D10 | HB | part | 30/30 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T13:28:26Z | f7006c4baa06 | end | D10 | HB | part | 30/30 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T13:31:30Z | 3eb69721cebf | end | D10 | HB | part | 30/30 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T13:32:34Z | 371207951894 | end | D10 | HB | part | 28/28 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T13:37:41Z | f7d6ccc34859 | end | D10 | HB | part | 30/30 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T13:39:07Z | 4a078afb3ad2 | end | D10 | HB | part | 30/30 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T13:46:16Z | 8da707a9958a | end | D10 | HB | part | 30/30 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T13:50:53Z | 8ced63dd098a | end | D10 | HB | part | 30/30 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T13:54:20Z | aa855ba932cc | end | D10 | HB | part | 30/30 | completed | `1a7f653` | `65c19e68` |
| 2026-11-14T13:57:08Z | 4f1d73f9e64d | end | D10 | HB | part | 30/30 | completed | `1a7f653` | `65c19e68` |
| 2026-11-25T03:13:27Z | d5eaefc216e6 | start | D04h | STD | part | 0/32 | started | `1a7f653` | `65c19e68` |
| 2026-11-25T03:59:46Z | d5eaefc216e6 | end | D04h | STD | part | 32/32 | completed | `1a7f653` | `65c19e68` |

Notes:

- `note-5M-01` (D11, STD): Session 5M, outside the runner, on uncommitted code: replications 0 to 39 of D11's world, SPA only, a fixed 999 resamples per family, to choose the centre of the hedge-aware resamples. Six tests on the same resamples: the 3.0 test, the hedge re-estimated and centred at the live mean, at the resamples' own mean, at the window's least-squares intercept (adopted in PROTOCOL_v3.1 section 5.1), the in-window intercept as the statistic, and the 3.0 test on the true hedged returns. Numbers: results/manhattan_sim/v2/DEVELOPMENT_NOTES.md section 1. Not a pilot of record. No held-out scenario was run.
- `note-5M-02` (D11, STD): Session 5M, outside the runner, on uncommitted code: replications 0 to 11 of D11's world with the factor's annualised Sharpe ratio raised from 0.6 to 0.8 and the exposure's annual standard deviation from 0.3 to 0.4 (in memory only: no scenario was added), the same six tests at 999 resamples. Numbers: DEVELOPMENT_NOTES.md section 2. It is the top corner of the one-factor ranges SIM_PREREG_v2 gives held-out scenario H12; it is not H12, which is not coded.
- `note-5M-03` (D01,D02,D05,D08,D10, HB): Session 5M, outside the runner, on uncommitted code: replications 0 to 3 of each HB development scenario with the first version of the analytic model (families independent, no common shock). It showed shared luck read as a shared edge in D05 replication 1, which is why PROTOCOL_v3.1 section 7.1 has a common forward shock. Numbers: DEVELOPMENT_NOTES.md section 3. Also by hand: D02 replication 0 (three times) and D05 replication 1 (three times) with per-family printouts or timings, and runner smoke tests on programmes of a few batches written to a temporary directory.
- `note-6M-01` (D02,D05,D08,D10, HB): Session 6M, outside the runner: the pilot's 12 replications of each of D02, D05, D08 and D10 at HB replayed with the pilot's own code (c22815235975c486, before any edit), keeping for every family and review its true Sharpe ratio, estimates, the six models' Pi, the forecast PP under each model and its tier. Each of the 48 replays equals its run record on the counts behind M8. Variants of the dormancy rule were then scored on the stored fits, one element changed at a time: cut-offs 0.02, 0.01 and exactly 0; reactivation at 0.05; 1, 2 and 3 forward years; three consecutive reviews; the forecast under the central model only; and a second condition Pi^max below 0.05, 0.10 or 0.20 with 0, 252 or 504 forward days. Numbers: results/manhattan_sim/v2/DORMANCY_DIAGNOSIS.md part 1. It is the evidence for change 5 of PROTOCOL_v3.1 (section 9.1). Not a pilot of record. No held-out scenario was run.
- `note-6M-02` (D02,D05,D08,D10, HB): Session 6M, outside the runner, on the stored fits of note-6M-01: the forecast PP recomputed from the stored posterior draws with two other definitions of its event (each model judges its own future; the Promising tier instead of Statistically supported), with this session's random numbers, and the pilot's rule replayed on each. Numbers: DORMANCY_DIAGNOSIS.md section 1.3. Neither was adopted.
- `note-6M-03` (D02,D05,D08,D10, HB): Session 6M, outside the runner, on the stored estimates of note-6M-01: for every family and review, three posteriors of an edge of at least 0.25 from the same reserve and forward estimates and standard errors: the central model's, a plain normal prior with the population's own mean and variance, and the population's true shape. Calibration error at year 10 in D08: 0.101, 0.102 and 0.009. Numbers: DORMANCY_DIAGNOSIS.md part 2. It is the evidence for the limitation stated in PROTOCOL_v3.1 section 7.2(d). The model was not changed.
- `note-6M-04` (D02,D05,D08,D10, HB): Session 6M, outside the runner: 48 replications (12 of each of D02, D05, D08 and D10, the pilot's worlds) at HB with yearly reviews (MANHATTAN_SIM_EVAL_YEARS=1,...,10 in place of the pre-registered years 2, 4, 7 and 10), with the code of commit 9b1f068 and the revised dormancy rule; the first nine ran while the working tree held uncommitted edits to other files, and the experiment was stopped once and resumed. The dormancy rule of 3.0 and variants of the revised rule were replayed on the stored fits. Reported: premature elimination under both rules at this cadence, and the share of families with a true edge that reach Statistically supported by years 4, 6 and 10, by true Sharpe ratio. Numbers: DORMANCY_DIAGNOSIS.md parts 3 and 4. It changes a declared reduction of the pre-registered pipeline (SIM_PREREG section 2.5(c)), so it is a development experiment only: it decides nothing and is pooled with no run of record.
- `note-6Mb-01` (D02,D05,D08,D10, HB): Session "6M Manhattan C: dormancy fix and statistical checks" (the second session of 2026-11-13 on this branch), outside the runner: replications 0 to 11 of each scenario run exactly as session 5M's pilot ran them (the same seeds and streams, the dormancy rule of 3.0, code c22815235975c486 in a clean state at the time), keeping every family's six posterior probabilities, forecasts, forward estimate and tier state at each review, and the same forecast with other bars and horizons and with the true edge in place of the posterior draws. All 48 reproduce the recorded counts of retired families. The tier state machine was then replayed with one part of the rule changed at a time, and the central model's reliability curve and a two-group prior fitted to the same estimates were computed for the calibration question. Scripts and outputs: results/manhattan_sim/v2/dev_6M_b/ (trace_hb.py, analyse_traces.py, who.py, calib.py). No held-out scenario was run.
- `note-6Mb-02` (D02,D05,D08,D10, HB): Session "6M Manhattan C: dormancy fix and statistical checks" (the second session of 2026-11-13 on this branch), outside the runner, on the code of commit c914421 with uncommitted new files beside it and no pipeline file edited: replications 0 to 11 of each scenario through manhattan.sim.hb_v2's own functions, with the tiers stepped four ways on the same fits (the rule on the branch, the rule of 3.0, an alternative second condition on the family's own forward record that is not adopted, no dormancy), once at the pre-registered review dates (48 replications; the branch's path equals the pilot of record and the 3.0 path equals session 5M's pilot in 48 of 48) and once with a review every year (48 replications, a change of the declared reduction 2.5(c)). Records: dev_6M_b/paths_4_dates.jsonl and paths_yearly.jsonl; numbers: results/manhattan_sim/v2/DORMANCY_SECOND_LOOK.md. No held-out scenario was run.
- `note-6Mb-03` (none, STD): Session "6M Manhattan C: dormancy fix and statistical checks" (the second session of 2026-11-13 on this branch), outside the runner: manhattan.sim.estimand_study, single return series on a grid of processes written in the module (normal, Student-t, GARCH, one-sided and two-sided jumps), 2,000 paths of ten years each, run through manhattan.stats.eprocess's scale, weekly sums, truncation and variance-ratio rule. Not a scenario of the pre-registration and not a held-out scenario: no programme, no screening, no e-LOND, no pre-registered metric, nothing drawn from the held-out generator, its own random streams (seed 20261113). No method was changed after it. Numbers: results/manhattan_sim/v2/ESTIMAND_AND_TAIL_RISK.md.
- `note-6Mb-04` (D02,D08,D11,D05h, STD): Session "6M Manhattan C: dormancy fix and statistical checks" (the second session of 2026-11-13 on this branch), outside the runner: manhattan.sim.benchmark, a timing slice. One replication (number 0) of D02 STD, D08 STD, D02 LONG, D11 STD, D05h STD and D08 HB alone on an idle machine, then replications 0 to 3 of each with four workers. Timing only: the replications' results were discarded and no replication record was written. Numbers: results/manhattan_sim/v2/benchmark.json and COMPUTE_OPTIONS.md.
- `note-6Mb-05` (D02,D10, HB): Session "6M Manhattan C: dormancy fix and statistical checks" (the second session of 2026-11-13 on this branch), outside the runner, before it found that another session had already revised Protocol 3.1 section 9.1 on this branch: an alternative revision (the forecast and the family's own forward record) was written, committed on another branch (claude/epic-mayer-kfhpsh, commits 1c1f648 and 1124fe7) and piloted through the runner from a clean checkout of 1c1f648: 36 replications of D02 and 18 of D10 at HB, interrupted once by a restart of the session's machine (a start record with no end) and then stopped for good. Fifteen replications with yearly reviews were also run on that code. None of those records, run-log lines or hashes is on build/manhattan, and none is counted in any report. They retired 2 of 143 families with an edge in D02 and none of 190 in D10.
- `note-10M-01` (D08, HB): Session "10M Manhattan C: final pre-adoption changes", outside the runner:  a two-group candidate for D08 (manhattan/stats/hier_spike.py: slab = the analytic model, spike = the slab at retention 0 with the 0.02 innovation, edge share uniform on ten nodes; with the share fixed at 1 it reproduces hier_analytic) was checked for identification before being wired into any pipeline, against a criterion written into the script before its first run. Inputs: the HB pipeline's own estimates for replications 0 to 11 of D08 at years 4 and 10 (the one-group fit reproduces the pilot of record's calibration counts at year 10), and data drawn from the candidate itself. Result: the share is not identified (posterior mean 0.777 at year 4 and 0.896 at year 10 against true shares 0.316 and 0.328; calibration error at year 10 0.096 against 0.101). The candidate was not adopted, no other scenario was run with it and no run of record uses it. Numbers: results/manhattan_sim/v2/D08_SPIKE_SLAB.md; script and outputs: results/manhattan_sim/v2/dev_10M/.
- `note-10M-02` (D01, HB): Session "10M Manhattan C: final pre-adoption changes". The start record just above (run 4a387aab2161, D01 at HB, commit 02f3c0e, v2 hashes db980490 / 4d7b1063) has no end record: that pilot was stopped by the session about three minutes after it began, before any replication had finished, so that the pilot of record could be started again from a clean checkout of commit 8bcfd72, whose hash record (65c19e68 / c4ce79d2) is the one put before Ethan for adoption. Nothing of it is on file. The pilot of record is the runs labelled pilot that follow note-10M-01 in this log: the five HB scenarios, replications 0 to 11, forward-record dormancy rule, a review every 63 days. Most were run from a clean checkout of 8bcfd72 with three workers; replications run by a fourth worker, added when a core came free, were run from a clean checkout of 90bb59f, which has the same HB code hash (4252b971831004e3) and the same hash record. The record appears here out of time order because the work tree it was written in was replaced.
- `note-10M-03` (D02,D05,D08,D10, HB): Session "10M Manhattan C: final pre-adoption changes", outside the runner: what the forward-record dormancy rule does to a family by arithmetic alone, at four review dates, yearly and quarterly (results/manhattan_sim/v2/dev_10M/dormancy_cadence.py). No world, no model, no pipeline: a forward record that is a random walk around a given true edge, the forecast taken as zero at every review that has one, the rule's own code (dormancy.step, dormancy.forward_p), counted as M8 counts; 4,000 paths a cell. A family whose edge is exactly 0.25 is retired in 0.026 of paths at four dates, 0.062 with yearly reviews and 0.086 with quarterly reviews; at an edge of 0.40, 0.012, 0.022 and 0.040. It was run to read the small counts of the pilot (D10 has many families with an edge just above 0.25) and decides nothing.

Held-out runs refused: 0. Held-out runs made: 0.
