# Forward power: what legitimately shortens the wait for "Formally supported"

**Synthetic data only: nothing here is market evidence.** Worker chat 01, 2026-12-21, at the master chat's request.
Harness: `scripts/manhattan_dev/forward_power.py` on the million-screen dry run (`manhattan/sim/million_dryrun.py`:
chat 02's structure, production stages (a)–(c), about 190 families enrolled at once, `N_F = 300`, equal split,
`α_F = 0.05`, ten forward years). Results: `results/manhattan_sim/forward_power/`. Test:
`tests/test_manhattan_forward_power_script.py`. No adopted or protected file was changed.

## Since 2026-12-21: every design is judged with serial correlation and varying volatility

The first version of this note used a world with **no serial correlation**. In that world the daily design looked
best, and then failed its pre-check on D07a ([DAILY_EPROCESS_PRECHECK.md](DAILY_EPROCESS_PRECHECK.md)). The harness's
defaults are now two worlds, and no design is judged without both:

- **stress** (validity): AR(1) +0.2 on every strategy's return noise, as in D07a. On top of that, slowly varying
  volatility (about ×0.4 to ×2.5) and t(4) shocks. Judged on V5 (null components whose tracking wealth reaches 20
  and 100; limits 6% and 1.5%) and on false rejections.
- **main** (power): the same, with the AR(1) coefficient drawn per hypothesis from −0.1 to +0.2.

The tables after this section, under "Designs tested", are from the earlier world **without** serial correlation,
kept for reference only. 20 replications each, about 182 null families enrolled per replication:

| design | stress: V5 at 20 / at 100 | stress: false rejections (pooled FDR) | main: V5 at 20 | main: Sharpe 2 within 10 y (median years) | main: Sharpe 1 within 10 y |
|---|---|---|---|---|---|
| **base (3.1, weekly)** | **0.66% / 0.00%** | 0 | 0.63% | **60% (8.8)** | **5%** |
| weekly, top 3 fractions | 1.50% / 0.19% (2.3× base) | 0 | 1.64% | 68% (8.2) | 8% |
| weekly, top fraction | 4.03% / 0.52% (6× base) | 0 | 4.23% | 68% (7.7) | 13% |
| weekly, plug-in | 1.17% / 0.09% | 0 | 0.97% | 60% (8.5) | 8% |
| **daily** (01-D14, reversed) | 4.10% / **1.16%** | 0 | 2.43% | 78% (6.6) | 7% |
| **daily, top 3** | **7.41% / 2.04%: over both limits** | 2 (12.5%) | 4.78% | 82% (6.2) | 17% |
| weekly, fixed scale | 0.67% / 0.05% | 0 | 0.68% | 42% (over 10) | 2% |
| family portfolio only / hypotheses only | 0.72% / 0.61% | 0 | 0.58% / 0.68% | 60% (8.8) | 5% |
| reference, not valid: no guard | 0.66% / 0.00% | 0 | 0.63% | 60% (8.8) | 5% |

**What the realistic world changes.**
- **The baseline is slower than the protocol's arithmetic.** With serial correlation in some families, the
  variance-ratio rule rightly stops betting on them. Only 60% of Sharpe-2 families reach formal support within ten
  years (median 8.8 years), and 5% of Sharpe-1 families.
- **Every design that gains much power does it by betting through serial correlation**, and that is exactly what
  inflates V5 in the stress world. The daily designs fail outright.
- **Weekly with the top three fractions** keeps V5 well inside the limit (1.5%, against 6%), but at 2.3× the
  baseline in the stress world. Its exploratory D07a/D01 pre-check gave no false rejection in 60 replications each,
  with V5 at 20 of 0.59% (D07a) and 1.05% (D01): 2.7× and 2.6× the weekly baseline (0.22%, 0.40%). It gains about
  half a year at Sharpe 2. **It does not meet master's "no worse than about 1.5× base" bar, so it is not drafted as
  a v4.0 option.** Results: `results/manhattan_sim/exploratory/top3_precheck.json`.
- **Conclusion: keep 3.1's weekly e-process unchanged.** None of the designs tested here is both valid and
  meaningfully faster. Results: `results/manhattan_sim/forward_power/forward_power_{main,stress}.json`.

## The constraint, in one line

An e-process confirms a family once its wealth reaches its bar, here about 5,600. ln(5,600) is 8.6 units of
log-wealth. Even a bettor who knows the true Sharpe ratio `S` and bets the optimal (Kelly) fraction continuously
grows log-wealth by `S²/2` a year. So **no valid design can do better than about `17.3 / S²` years: 4.3 at Sharpe 2,
17 at Sharpe 1 and 69 at Sharpe 0.5.** Every design below is measured against that limit. What remains to gain is
the gap between 3.1's design and the limit. A Sharpe ratio of 1 cannot reach formal support in ten years by any
valid betting design at this bar.

## Designs tested in the earlier world without serial correlation (reference only)

Every design keeps three things:
- a non-negative wealth process built from bets that depend only on earlier periods;
- the same guard on the untruncated record;
- γ summing to at most 1.

Designs marked "reference" only measure what a rule costs; they are not proposals. **Main** is the catalogue as in
the dry run, 40 replications, with 8 planted families each (3 at Sharpe 0.5, 3 at 1, 2 at 2); realised forward
Sharpe ratios averaged 0.48, 0.98 and 1.96. **Hetero** adds slowly varying volatility (about ×0.4 to ×2.5) and t(4)
shocks, 30 replications. **P_f** plants 12 families with two or more hypotheses, the edge spread over all of them
or held by the first only, 30 replications.

| design | what changes | Sharpe 2: median years (main / hetero) | Sharpe 2 within 10 y | Sharpe 1 within 10 y (main / hetero) | Sharpe 0.5 within 10 y | false rejections (main) |
|---|---|---|---|---|---|---|
| **base** (3.1) | weekly periods, six fractions 0.15 to 0.005, VR rule, guard, components = hypotheses + family | **7.1 / 7.2** | 94% | 15% / 8% | 1% | 0 of 7,368 |
| (a) top 3 fractions | 0.15, 0.075, 0.0375 only | 6.6 / 6.7 | 95% | 20% / 12% | 1% | 0 |
| (a) top fraction | 0.15 only (overbets small edges) | 5.7 / – | 96% | 28% / – | 3% | 1 |
| (a) plug-in | predictable plug-in fraction, mixed 50/50 with the six | 6.4 / 6.7 | 94% | 18% / 12% | 1% | 0 |
| (a) ρ prior | fractions centred on the stage (b) estimate, fixed at freeze | 5.9 / 6.3 | 96% | 22% / 12% | 1% | 0 |
| (b) **daily** | daily periods, the six fractions, guard over 252 days | **5.3 / 5.1** | 96% | 17% / 13% | 2% | 1 |
| (a)+(b) **daily, top 3** | daily periods, three largest fractions | **5.0 / 4.8** | 96% | **23% / 18%** | 2% | 2 |
| (b) daily plug-in | daily periods, plug-in fraction | 5.2 / – | 96% | 17% / – | 2% | 2 |
| (b) fixed scale | weekly, one scale fixed at freeze instead of the EWMA | 7.1 / **8.4** | 92% (hetero 77%) | 15% / 2% | 0% | 0 |
| (d) `N_F = 200` | fixed in advance | 6.9 / – | 94% | 16% / – | 1% | 0 |
| (d) reference: `N_F` = number enrolled | chosen after stage (b): not allowed | 6.8 / – | 94% | 17% / – | 1% | 0 |
| (d) reference: 3.1's ID order | no equal split | 7.3 / – | 90% | 12% / – | 1% | 0 |
| reference, **not valid**: no guard | the guard switched off | 7.1 / 7.2 | 94% | 15% / 8% | 1% | 0 |

**Families whose edge sits in different places (P_f experiment, Sharpe 2 / Sharpe 1).** The cells give median years
at Sharpe 2 and the share rejected within ten years.

| design | Sharpe 2, edge spread | Sharpe 2, edge in one hypothesis | Sharpe 1, spread (10 y) | Sharpe 1, one hypothesis (10 y) |
|---|---|---|---|---|
| base: hypotheses + family | 6.9 (88%) | 6.9 (86%) | 8% | 19% |
| family portfolio only | 6.5 (93%) | **9.3 (61%)** | 12% | 11% |
| hypotheses only | **8.9 (72%)** | 7.0 (88%) | 6% | 18% |
| inverse-covariance weights fixed at freeze | 6.9 (88%) | 6.9 (86%) | 8% | 19% |
| daily, top 3 | **5.0 (93%)** | **5.2 (97%)** | 13% | 24% |

False rejections stayed at 0–2 per 5,400–7,400 null-family enrolments in every design and experiment: at most about
2% of rejections, against a 5% bound. The tail-risk label (3.1 §6.11) never came later than the rejection, even with
t(4) shocks.

## Findings, by question

- **(a) The betting design.**
  - Dropping the three smallest fractions gains about 0.5 years. Those fractions only pay for edges far too small to
    be confirmed in ten years anyway.
  - The plug-in bet gains about as much, with more machinery.
  - A prior from stage (b), fixed at freeze, gains about 1.2 years (5.9). It is valid because it is fixed before any
    forward data, but it leans on a biased number: stage (b)'s ρ is selected, so it is too high.
  - A single fraction of 0.15 gains more at Sharpe 2 but overbets small edges.
- **(b) Daily observations: the largest lever.** At Sharpe 2 the Kelly fraction per standardised period is about
  0.28 a week. That is above 3.1's largest fraction (0.15, capped by the truncation at 6), so weekly betting is
  forced to underbet. A day's Kelly fraction (about 0.13) is inside the range, so the existing grid bets near
  optimally. Daily periods give 5.3 years, 5.0 with the top three fractions, near the 4.3 limit. The gain holds
  under varying volatility and fat tails (4.8).
- **Volatility scaling is essential.** With volatility that varies, a scale fixed at freeze loses badly (8.4 years,
  and 2% of Sharpe-1 families in ten years). Keep 3.1's EWMA scale.
- **(c) The family portfolio.** Keep 3.1's components (the hypothesis portfolios plus the family portfolio). Each
  alternative wins where the edge sits one way and loses heavily the other way. The mixture is close to the better
  of the two in both cases. Inverse-covariance weights changed nothing here, because the hypotheses are close to
  independent with equal scaled volatility. With real, correlated hypotheses they would add estimation noise to a
  rule fixed at freeze. Not recommended.
- **(d) The γ sequence.** With one enrolment time and the equal split, the **shape** of γ does not matter at all:
  each family gets the average over positions 1 to `n`. Only `N_F` matters. Fixing `N_F = 200` in advance would make
  confirmation about 4% sooner; master decided to keep 300, which costs that 4% and leaves room for later batches.
  The equal split beats 3.1's ID order (7.1 against 7.3 years).
- **(e) The tail-risk check costs nothing here.** No label came later than its rejection, even with t(4) shocks.
  The guard never delayed a rejection either. Both bind only for the crash-prone records they exist to catch.

## Recommendation (decision 01-D14)

> **Superseded, 2026-12-21: the daily design failed its pre-check.** In D07a (serial correlation +0.2) the daily
> test's forward FDP at year 10 averaged 0.092 against V2's 0.06, while the weekly test on the same families gave 0
> ([DAILY_EPROCESS_PRECHECK.md](DAILY_EPROCESS_PRECHECK.md)). This harness has no serial correlation, so it could
> not show the failure. **01-D14 is suspended and C8 is not in v4.0.** The weekly candidates below (top three
> fractions, the stage (b) prior) keep weekly sums. Each would need the same pre-check before being proposed.

| id | question | recommendation | what it blocks |
|---|---|---|---|
| 01-D14 | Change the forward e-process (3.1 §6.3–§6.4) to **daily test periods** with the **three largest fractions** (0.15, 0.075, 0.0375): standardised daily returns `Z_d = P_d / s_d`, truncated at `−6`; the VR rule decided before each day over the 252 days before it; the guard's start `m` = 252 days; e-LOND still checked weekly; components, scale, truncation, guard form, `α_F` and `N_F` unchanged | **adopt in v4.0, before route A runs** | route A's simulation runs and the held-out set 1 |

**What it buys:** at Sharpe 2, the median time to formal support falls from about 7.1 to about 5.0 years (4.8 under
varying volatility). At Sharpe 1, the share confirmed within ten years rises from about 15% to about 23%. Sharpe 0.5
stays out of reach, as it must at this bar.

**What it costs: route A's checks must be run with it, because it changes component F.**
- The route A development checks of SIM_PREREG v3 (V2 and V5 in D01, D04, D07a, D12 and D13) and held-out set 1 must
  be run with the new e-process.
- D07a, the serially correlated world, is the one to watch: daily betting leans harder on the VR rule.
- Route A has not run yet, so the only cost is about 20 core-hours and the code. The code is a new module
  (`manhattan/stats/eprocess_daily.py`), because `manhattan/stats/eprocess.py` is hashed into version 1's records and
  may not change. Route A's code identity changes with it.
- Chat 03's forward recording already observes daily, so nothing changes there.

**Not recommended:**
- the plug-in bet (small gain, more machinery);
- the stage (b) prior (biased input; adds about 0.3 years over daily alone at most, not tested combined);
- other P_f weightings and a fixed scale (they lose in one of the two cases);
- any `N_F` change (master's decision stands).

## What this does not change

A rejection is still an e-LOND rejection at `α_F = 0.05`, valid however often the record is looked at. No design
here uses data before a family's freeze, except the stage (b) prior, which is fixed at freeze. No threshold moved.
The limit `17.3 / S²` years is a property of the bar, and the bar is the price of enrolling about 190 families at a
5% error rate.
