# Daily e-process (01-D14, v4.0 C8): exploratory pre-check on D07a and D01: **failed**

**Exploratory. Synthetic data only. Not a registered run.** Worker chat 01, 2026-12-21, at the master chat's request.
The run used replications 100,000–100,019, outside the registered 0–1,999, so none of its records can be mistaken
for or merged with a route A record. It wrote nothing under `results/manhattan_sim/v3/`, read no held-out world, and
feeds no confirmation. Script: `scripts/manhattan_dev/daily_eprocess_precheck.py`. Numbers:
`results/manhattan_sim/exploratory/daily_eprocess_precheck.json`. The daily module itself is
`manhattan/stats/eprocess_daily.py`. With weekly periods and six fractions it reproduces `eprocess.py` exactly
(tested).

## Design

The pre-check uses version 1's development worlds and streams: D07a (serial correlation +0.2) and the D01 control.
On the same families of each replication it runs E-ALL's forward test twice: 3.1's weekly e-process, and the daily
one of C8 (daily periods, Λ = {0.15, 0.075, 0.0375}, VR rule decided daily over 252 days, guard from 252 days,
e-LOND read weekly). Both use the equal split and version 1's E-ALL `N_F` (576). It runs 20 replications per
scenario.

## Results (20 replications each; mean with a 95% interval)

| | D07a weekly | D07a **daily** | D01 weekly | D01 daily | limit |
|---|---|---|---|---|---|
| V2: forward FDP, year 5 | 0 | 0.050 (−0.048 to 0.148) | 0 | 0 | 0.06 |
| V2: forward FDP, year 10 | 0 | **0.092 (0.005 to 0.179)** | 0 | 0.050 (−0.048 to 0.148) | 0.06 |
| V5: null components reaching 20 | 0.0021 | **0.046** | 0.0049 | 0.032 | 0.06 |
| V5: null components reaching 100 | 0.0003 | **0.0099** | 0.0006 | 0.0054 | 0.015 |
| rejections per replication by year 10 | 0 | 0.85 | 0 | 0.05 | |
| share of days with a bet (VR rule) | | 0.43 | | 0.97 | |

**In D07a the daily test's year-10 FDP is above V2's limit on its point estimate alone**, and its lower end is
above 0. With 2,000 replications it would very probably fail V2. The weekly test on the same families is at 0.
Even in D01 the daily process is about seven times less conservative on V5 than the weekly one, though inside the
limit.

## Why

The e-process is a valid test of "the conditional mean given the past is at most zero". It approximately tests
3.1's null, "the mean is at most zero", only when returns carry little serial correlation. With daily
autocorrelation of +0.2, yesterday's return predicts today's. A constant-sign bet then gains on the cross terms
(`λ² E[Y_t Y_{t−1}] > 0`), and the wealth drifts up under the null. Weekly sums dilute a +0.2 daily
autocorrelation to a small weekly one, which is why 3.1 bets weekly. The VR rule exists to catch this. On daily
periods it stops 57% of the bets in D07a, which is not enough.

## Consequence

- **C8 is not part of v4.0.** Route A keeps 3.1's weekly e-process. The route A wiring of this round was not
  committed; `pipeline_v3`, the runner's code identity and the held-out runner are unchanged.
- The forward-power figures for daily periods ([FORWARD_POWER.md](FORWARD_POWER.md)) came from a harness with no
  serial correlation. They stand as a statement about that world only.
- Weekly designs that gained power in the harness, and keep weekly sums, are untouched by this failure: the top
  three fractions (6.6 years at Sharpe 2) and the stage (b) prior (5.9). They would need the same pre-check before
  being proposed. A design that bets daily on prewhitened returns would test a different null and is not proposed.

## What a forward recorder must store (daily or weekly e-process)

Both processes are deterministic functions of the daily returns. The recorder must keep the **inputs**; the state
can always be recomputed and should be stored only as checked snapshots.

1. **At freeze, sealed with the batch:**
   - each enrolled family's id, enrolment time and γ position (with the equal split, the batch's `n` and `r`);
   - its portfolio members: each surviving primary executable's `XB-` id and its hypothesis (`P_f` is built from
     these, equally weighted within a hypothesis, hypotheses averaged);
   - the start-up history: each component's daily returns for at least the 252 days before the freeze, which the VR
     rule reads (the EWMA scale's renormalised weights use what exists). The 756-day hedge window of 3.1 §2.2 is
     needed too, for the core hedge.
2. **Every trading day, per primary executable:**
   - the realised net return (after the screen's costs) with its value date;
   - the point-in-time availability timestamp, the eligibility and reconstruction flags and the weight
     (FORWARD_RECORDING_READINESS);
   - the core factor returns of the day, so the hedge `β` (3.1 §2.2) can be re-estimated from the past only.
3. **Derived each day:**
   - per component: the core-hedged return `P_d`, and the EWMA scale state (the two running sums of
     `eprocess.daily_scale`, or equivalently the full history);
   - for the weekly process (the one in force): the week's sum `P_w` and scale `s_w`, `Z_w`, `Y_w = max(Z_w, −6)`,
     the bet decision (VR̂ over the 252 standardised daily returns before the week), and the six log-wealths;
   - for the guard: the running `t`, `ΣZ`, `ΣZ²` and the variance at `m`;
   - for the tail check (3.1 §6.11): `ΣY`, `ΣZ`, `N_trunc` and the worst week.
   Each snapshot carries a hash of the input days it was computed from.
4. **For e-LOND:** the family wealth and guard at each week's end, the running number of rejections `R`, and every
   rejection with its week.
