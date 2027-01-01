# The staged million screen: synthetic end-to-end dry run at scale

**Synthetic data only: nothing here is market evidence.** Worker chat 01, 2026-12-21, at the master chat's request. The
code is `manhattan/sim/million_dryrun.py` and the tests are `tests/test_manhattan_million_dryrun.py`. Results are in
`results/manhattan_sim/million_dryrun/`. No adopted or protected file was changed. The dry run applies the drafts as
corrected by the [consistency audit](drafts/CONSISTENCY_AUDIT.md), through the production module of stages (a)–(c),
`manhattan/screen/stages.py` (the one chat 03 calls): stages (a)–(c) on primary executables, stage (d)
as if the families were blind, then E-ALL forward e-LOND with `N_F = 300` and the equal split.

## What was simulated

- **Structure: chat 02's census exactly.** Batches 1–6, dense grids, `m02-bind/1`: 259 families, 316 hypotheses,
  17,205 variants (= primary executables) and 1,000,080 executables. Families have 4–288 variants (median 60). Every
  hypothesis is daily. The copy is in `structure.json`: counts and identities only, taken from
  `claude/m02-families` at `6075adb`.
- **Data: no skill, plus eight planted families.** Three have a target family Sharpe ratio of 0.5, three of 1 and two
  of 2. Their realised forward Sharpe ratios averaged 0.48, 0.98 and 1.96. Each hypothesis has one daily instrument.
  Each variant's signal is an AR(1) in time, and neighbouring grid points correlate `a_h` (base case 0.90–0.995).
  In addition, 8% of variants are exact copies, 0.5% never hold a position and 1% miss 8% of their days.
- **Windows:** 2,516 exploration days (2010–2019), then 1,260 reserve days and 2,520 forward days (ten years).
- **Costs:** at multiplier 1 by domain (FX 2 bp, DM rates 1 bp, EM rates 8 bp, commodities 5 bp, gold 2 bp), with a
  10% volatility target. The cost cap is 01-D13.
- **Robustness bindings:** one replication computes all 1,000,080 executables on the exploration window: 3 lags ×
  4 sizings × 4 cost levels per universe. They take their variant's outcome at stages (b) and (c), as F2 requires.
- **Replications:** 20 on primary executables with every stage, plus that one full-binding replication. Two
  sensitivity runs of 5 replications each vary the grid correlation.

## Results (base case, 20 replications: mean, with range)

| stage | primary executables retired | left |
|---|---|---|
| registered | – | 17,205 |
| (a) sign-blind: 1,300 exact aliases, 170 missing > 5%, 140 cost cap, 81 never hold | 1,690 (1,594–1,857) | 15,515 |
| (b) `ρ_e < 0.0157` on the exploration window | 11,829 (11,240–12,175) | 3,686 |
| (c) near-aliases at 0.98, founder kept | 377 (273–526) | **3,309 (3,023–3,956)** |
| families with at least one survivor = **enrolled at freeze** | | **193 of 259 (179–206)** |

Every primary executable has exactly one terminal record; the code asserts it. In the full-binding replication all
1,000,080 executables were computed (equal to the census). 246,118 robustness bindings exceed the cost cap at their
own cost level and sizing; they are reported, and never decide anything.

**Planted families.** Stage (b) kept 158 of 160 planted families across the replications (58 of 60 at Sharpe 0.5, all
the others). Weak ones are dropped by the data, and real skill survives.

**Stage (d), as if blind** (`N_S = 8` = 1.2 × 6 catalogue batches; `n_b` counts every frozen family, with `E = 0`
and `p = 1` for a family with no survivor):

| | rejections per catalogue | of them false |
|---|---|---|
| candidate (i), prewhitened SPA, BatchBH | 1.45 | 0.05 |
| candidate (ii), e-BH / e-LOND | 0.40 | 0.00 |
| Ethan's flag `p ≤ 0.01` (reported only) | 3.65 | 1.10 |

This matches [SCREEN_YIELD_400.md](SCREEN_YIELD_400.md): (ii) passes about nothing, and (i) passes about one family.
**For the real catalogue stage (d) does not run at all**: every chat 02 family is adaptive (audit F8).

**Forward test, E-ALL, `N_F = 300`, equal split, ten years:**

| | one enrolment of all survivors | first forward batch of 15 (02-D5), the rest 26 weeks later |
|---|---|---|
| families enrolled | 193 | 193 |
| bar per family until the first rejection | 5,579 | 2,413 (first 15), 6,003 (the rest) |
| γ spent of the 0.9 head mass | 0.69 (0.21 kept for later enrolments) | 0.69 |
| false rejections, all 20 replications | **0** (about 3,700 null-family enrolments) | 0 |
| planted Sharpe 2: rejected within 10 years | 37 of 40, median **7.1 years** (10%–90%: 5.3–8.9) | 35 of 40, median 7.5 |
| planted Sharpe 1 | 3 of 60, median 7.5 years | 2 of 60 |
| planted Sharpe 0.5 | 0 of 58 | 0 of 58 |

The protocol's arithmetic (v4.0 C2) said about 5.6 years at Sharpe 2 with a bar of 6,667. With the e-process as it
really runs, the time is longer: weekly truncation, no-bet weeks, the guard and the reporting lag together give about
7 years. The bar here was lower (5,579), so the protocol's table is optimistic for Sharpe 2. Its order of magnitude
holds: Sharpe 1 rarely reaches formal support within ten years, and Sharpe 0.5 never does.

## Sensitivity: how correlated the grid points are decides the enrolment count

| neighbouring grid correlation | survivors | families enrolled | stage (c) retired | bar | Sharpe 2 rejected in 10 years |
|---|---|---|---|---|---|
| 0.50–0.90 | 3,487 | **248** | 0 | 6,166 | 9 of 10 |
| 0.90–0.995 (base) | 3,309 | **193** | 377 | 5,579 | 37 of 40 |
| 0.98–0.999 | 1,417 | **129** | 2,165 | 4,788 | 9 of 10 |

With correlated grid points a family's variants pass or fail stage (b) together, so stage (b) acts at family level.
The million-screen draft's line "a family of about 60 variants almost surely keeps one" was wrong; it is corrected
on this branch to the measured 48%–97%. False rejections stayed at 0 in every setting.

## Does it fit `N_F = 300`? What the drafts imply, and the recommendation

- **Enrolment undershoots 300 in every setting: 125–250 of 259 families.** It never exceeds 300 unless more families
  are added. The 26 equity units would bring the total to about 150–275.
- **What the drafts imply.** `N_F` is fixed before the first freeze and never refitted (v4.0 C2, audit R7). An
  undershoot leaves part of the head mass unspent: 0.21 in the base case. That mass waits for later enrolments
  (the equity families, batch 7 and later). It is not an error; it costs power.
- **How much power.** Fitting `N_F` to the realised count (193) would lower the bar from 5,579 to 4,289. The time to
  formal support grows roughly with the log of the bar, so that is about 5% sooner (about 7.1 → 6.8 years at
  Sharpe 2). Choosing `N_F = 200` in advance gives 4,383 at 193, and 5,704 if 285 enrol (the tail mass then
  absorbs the excess).
- **Recommendation: keep `N_F = 300`.** The gain from a smaller `N_F` is about 5% of the time to formal support. A
  value fitted to the stage (b) outcome would be chosen after data, which the protocol forbids. 300 also leaves room
  for the equity units and later batches. If Ethan prefers to tune it, the only clean way is to fix `N_F = 200`
  **before** any freeze, as a stated guess: then 193 enrolments would be about 3% faster, and an overshoot to 285
  would still be valid.

## Wall time, extrapolated to the 8-core iMac

Measured here: one core of this container, BLAS limited to one thread, numbers per full catalogue.

| part | CPU seconds here | on the iMac (8 cores, parallel by family) |
|---|---|---|
| synthetic generation (no real counterpart) | 3.0 | – |
| stages (a)–(c) on 17,205 primary executables (the production module `manhattan/screen/stages.py`) | 3.2 | about 0.4 s |
| all 1,000,080 executables on the exploration window (robustness pass) | 11.6 | about 1.5 s |
| reserve and forward e-processes (193 families) | 0.7 | < 0.1 s |
| prewhitened SPA for candidate (i), 259 families (blind only; does not run for the present catalogue) | 11.2 | about 1.5 s |
| forward e-LOND, ten years | < 0.1 | < 0.1 s |
| **the dry run itself** | **about 30** | **about 4 s** |

These stage costs are negligible next to producing the returns. In the real screen that is chat 03's HTE on real
panels, measured at 1,024,272 executables × 3.64 ms: 1.0 CPU-hour, 0.15 hours wall (REAL_DATA.md, lagged
contract-cost path). **On the 8-core iMac the whole screen is therefore about 10–15 minutes of compute**, plus
loading data and the contract stage for representatives (E13). The cost of the campaign is authoring and custody,
not compute. Per-core speed is assumed equal to this container's; an Apple-silicon core is usually faster, so this
is conservative.

## What this changes in the drafts (this commit)

- MILLION_SCREEN §4: "almost surely keeps one" is replaced by the measured figures: 48%–97% of families enrolled,
  depending on grid correlation, and 193 of 259 in the base case.
- ADOPTION_BRIEF §5: "almost every family is enrolled" is replaced by "about 125–250 of 259". The brief now adds that
  the synthetic dry run found about 7 years, not 5.6, to formal support at Sharpe 2.
- Nothing else. `N_F = 300` stays, as recommended above.
