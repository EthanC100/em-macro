# The staged million-executable screen: DRAFT pre-registration

**Status: an unprotected draft, not in force, and not a freeze.** Prepared 2026-12-21 by worker chat 01 at the master
chat's request, under Ethan's delegation of technical decisions
([../SIM_DEV_EVALUATION.md](../SIM_DEV_EVALUATION.md) §6). It implements FORWARD_RECORDING_CAMPAIGN §3 to the
owner's stated goals. **Freezing it, choosing the data and the windows, and filing it are Ethan's** (campaign,
"Responsibilities"; CLAUDE.md hard rule 4). It runs under Protocol v4.0 ([PROTOCOL_v4.0_DRAFT.md](PROTOCOL_v4.0_DRAFT.md))
once that is adopted, and its statistical stages wait for their components to pass under SIM_PREREG v3
([SIM_PREREG_v3_DRAFT.md](SIM_PREREG_v3_DRAFT.md)).

**The owner's goals, as given:** about one million executables, from as many good families as possible; weak ones
dropped by the data, not by judgement; every attempt accounted for; survivors go to forward recording; Ethan's
`p ≤ 0.01` is a reported flag.

---

## 1. Units

| unit | meaning here |
|---|---|
| **executable** | one unique, frozen configuration: variant, universe, cost model, sizing, execution lag (chat 02's `XB-`, code version left out). Stable identity; registered once |
| **primary executable** | the variant bound to its hypothesis's declared universe, cost model and sizing at execution lag 1 (chat 02's `primary_binding`). One per variant: 17,205 in batches 1 to 6 |
| **robustness binding** | every other executable of a variant (cost stress, other sizings, lags 2 and 3: `m02-bind/1`). **Compute only** (02-D2): it never enters a family portfolio, an e-value, a SPA set or a count of tests |
| **variant** | one grid point of a hypothesis (Protocol §1); its primary executable is the one that is screened |
| **hypothesis**, **family** | as Protocol §1. A family is the unit of every across-family statistic and of the forward test |
| **batch** | the families frozen together. A family belongs to one batch |
| **attempt** | a registered execution of an executable on a window (BINDING_ACCOUNTING.md). Census only, never a denominator |

One million executables is a compute target. The evidence is about families (campaign §3, first item). **Stages (b)
to (d) and enrolment act on primary executables.** A robustness binding goes through stage (a)'s run checks for
the census, then takes its variant's outcome at (b) and (c); its results are reported as robustness, never used to
select.

## 2. The ledger rule (applies to every stage)

1. **Every executable is registered** in the attempt ledger **before** any protected read, with its family,
   hypothesis and identity. Registration never depends on a result.
2. **A stage's outcome for every executable is a terminal record**: passed, or dropped with the stage and the reason.
3. **Dropping retires, it never erases.** A dropped executable takes part in no later stage, but it stays in the
   ledger, in every census, and in **every multiple-testing count it belongs to**:
   - SPA's set `V` for a family on a window is every variant ever evaluated **on that window** (Protocol §5.3). A
     variant retired at stages (a) to (c) is never evaluated on the reserve, so it is not in the reserve's `V`; one
     that is evaluated there stays in `V` whatever happens to it later. Bit-identical aliases enter once (their
     columns are the same, so the test is unchanged; HTE does the same);
   - the screen's `n_b` counts **every family frozen in the batch**, including a family all of whose executables
     were dropped. Such a family enters stage (d) with `E_f = 0`: it cannot pass, and it is counted. Counting only
     surviving families would be anti-conservative (hte_accounting/DECISIONS.md, D-1).
4. Retries, reruns and engine changes are census entries, never extra tests (D-1's layered rule, proposed there and
   adopted here for this screen only: owner decision 01-D10).

## 3. The stages

Stages run in this order, each on the survivors of the one before. Every threshold below is fixed when this file is
frozen and never moved afterwards.

### Stage (a): sign-blind sanity and aliases

Drops an executable for reasons that cannot depend on whether it made money:

- it fails to run, or reads data outside its point-in-time binding (look-ahead), or reads outside its licensed
  scope;
- its signal is degenerate on the exploration window: it never holds a position (HTE's `degenerate`), its signal
  has zero variance, or more than 5% of its periods are missing;
- HTE's dominance bound shows that its net mean cannot be positive (`kernels.stage1`: an exact Hölder bound on
  `|r|` only, so it is sign-blind);
- its cost is above the cap: under the screen's cost model at multiplier 1 (SCREEN_EXECUTION_PREREG E11 and E14)
  and the 10% volatility target (E7), its average annual cost is more than **10% of capital**, so it would need a
  gross Sharpe ratio above 1 just to break even (decision 01-D13, adopted by master under Ethan's delegation,
  2026-12-21). Cost is computed from
  positions, prices, volume and volatility, never from the sign of a P&L;
- it is an **exact alias** of an executable registered earlier (bit-identical position series on the exploration
  window). The earlier-registered one is kept, chosen by registration order, never by results.

**Sign-blind** means the stage reads no return in the direction of the hypothesis's prediction. It may read volume,
missingness, turnover and costs, all without the sign of any P&L.

### Stage (b): minimum predictive correlation (a performance filter on used history: never evidence)

For each primary executable, on the **exploration window only**: the exploration-role dates up to
**2019-12-31** (the fence in `config/manhattan.yaml`, SCREEN_EXECUTION_PREREG E1), from the window start Ethan
fixes per instrument (2010-01-01 proposed there). At least 252 periods are needed, as for the hedge (Protocol §2.2);
an executable with fewer is dropped at stage (a) as degenerate.

```
ρ_e = corr( s_t , r_{t+k} ) × (predicted sign: +1 or −1, fixed in the hypothesis before data)
drop if  ρ_e < ρ_min(f) = θ_min / √(periods per year of the executable's own frequency)
```

`s_t` is the executable's unscaled position signal at decision `t` and `r_{t+k}` the return of the same instrument
over the period it would earn, with the screen's own timing (`k = a + L − 1 + e`, SCREEN_EXECUTION_PREREG E4–E5,
execution lag `L = 1`). Over several instruments, the correlation is pooled over instrument-periods.

With `θ_min = 0.25` (Protocol Appendix B): `ρ_min` = 0.0157 daily, 0.0347 weekly, 0.0722 monthly. That is the
correlation a single-instrument signal needs for a Sharpe ratio of `θ_min` if the correlation were known exactly.

- **What it is.** A filter that retires executables whose history speaks against their own prediction. Weak ones are
  dropped by the data, at a level fixed now.
- **What it is not.** Evidence. The exploration window is history other trials and the model may have seen (AUDIT
  §3.1). A pass is called "passed the pre-screen" (Protocol v4.0 C4), never a discovery. No pass enters a
  test or a claim.
- **Why it cannot spoil the later tests.** It reads only the exploration window. Stage (d) reads only the reserve
  window, which is later and disjoint, and the forward test reads only days after enrolment. Selection on one
  window does not bias a test that uses another, except through persistence the hypothesis claims anyway.
- **How noisy it is (stated so nobody reads more into it).** On ten years of daily data (about 2,500 observations)
  the standard error of `ρ_e` is about `1/√2,500 = 0.020`, larger than `ρ_min`. About 22% of executables with no
  predictive power at all pass it (one-sided normal: P(z > 0.0157/0.020)); on five years, about 29%. An executable
  whose true correlation is exactly `ρ_min` passes half the time. It cuts the population; it does not certify
  anything.

### Stage (c): redundancy pruning of near-duplicates

Within each family, on the exploration window: primary executables whose daily gross return series correlate at
**0.98 or more** are behavioural near-aliases. Groups are formed greedily in registration order: the
earliest-registered executable still unassigned founds a group, and every later one at 0.98 or more with that founder
joins it. Each group keeps its founder, never the best performer; ties in registration time are broken by the `XB-`
identity in byte order. The others are retired (§2.3: still in the ledger and the census). Correlations are computed
on gross returns, so a cost model cannot split or merge a group.

The effective number of tests `M_eff` (Protocol §5.6) of each family before and after pruning is **reported
only**. It decides nothing and enters no threshold.

### Stage (d): the error-controlled screen, candidate (ii)

**Only for families that may be evaluated on the reserve:** blind-channel families, once Ethan has enabled the
reserve (`config/manhattan.yaml` `reserve.enabled`). **Every family chat 02 has written is adaptive** (02-D4), and
`reserve.evaluate_adaptive` is `false`, so for the whole present catalogue stage (d) and both screening candidates
are **not computed**: those families go from stage (c) straight to §4. Adaptive-channel reserve results would carry
zero evidential weight anyway (Protocol §5.3, §7.3).

Where it runs: on the **reserve window**, at family level: candidate (ii) of Protocol §4.4 (e-BH within the batch, e-LOND across
batches, `α_S = 0.20`). The e-value of each family is built from its **surviving** executables (§4.5), and `n_b`
counts every frozen family (§2.3).

- **Status under Protocol v4.0 route A: reported only.** No screening candidate is selected before set 2 of SIM_PREREG
  v3 (v4.0 C3), so stage (d)'s rejections are recorded and published but make no family Promising.
- **Expected yield, stated openly** ([../SCREEN_YIELD_400.md](../SCREEN_YIELD_400.md), development world, the most
  favourable case). For a batch of 400 families, candidate (ii) passes **about 0 families** under the production
  schedule (`N_S = 120`) at any prevalence up to 10% and any effect size up to a family Sharpe ratio of 1. With the
  schedule refitted to three batches (v4.0 C5, `N_S = 4`, `γ_1 ≈ 0.24`, a bar of about 8,300 for a batch of 400) it
  still passes **fewer than 1 family per batch**. Even with 90% of the whole allowance in one batch it passes only
  0.5 (5% of families with an edge) to 1.2 (10%). Candidate (i), if selected at set 2, passes about ten times
  more.

### Ethan's flag: `p ≤ 0.01`

Wherever the SPA p-value of a family exists (once W is confirmed, route B), a family with `p_f ≤ 0.01` is
**flagged**. The flag is **reported**, never a decision. It is not error-controlled, and every report that shows it
also shows the number expected by chance: `0.01 ×` the number of families tested.

## 4. Where survivors go

**Every family with at least one primary executable that survives stages (a) to (c) is enrolled in the forward test
at its freeze** (Protocol v4.0 C2: E-ALL, with simultaneous enrolments sharing γ equally), and forward recording starts at
the freeze for every family, enrolled or not (Protocol §6.6 "tracking"). Stage (d) does not decide enrolment while
no screening candidate is selected.

The **unit of enrolment is the family.** Its forward portfolio `P_f` is fixed at freeze: the surviving primary
executables, equally weighted within each hypothesis, and the hypotheses averaged (chat 02: "the family portfolio
averages its hypotheses"). Retired executables stay in the freeze manifest with their terminal stage; recording them
forward is allowed for the census, but they never enter `P_f`.

How many: batches 1 to 6 hold 259 families and the equity map adds 26 evidence units, so about **285 enrolments**
are planned; `N_F = 300` covers them. With no predictive power, each primary executable passes stage (b) with probability about 0.22. Because a family's
grid points are correlated, its variants pass or fail together: the synthetic dry run at the catalogue's scale
([../MILLION_DRYRUN.md](../MILLION_DRYRUN.md)) enrols 125 to 250 of the 259 families depending on that correlation
(193 in its base case), always fewer than `N_F = 300`. The unspent γ waits for later enrolments. Enrolments at different times split γ
equally within each time (v4.0 C2): a first forward batch of 15 (02-D5) gets a bar of about 2,590 each, and the
next 270 about 7,130, against 6,667 for one enrolment of 300.

What the forward test can then show, and when (Protocol §6.9, about 300 enrolled at once, no earlier rejections):
"Formally supported" needs a hedged Sharpe ratio of about 2 for about 5.6 years, about 1 for about 18 years, about
0.5 for about 68 years. Every other forward tier needs the model, which stays off.

## 5. What has to be fixed before this file can be frozen (owner steps and decisions)

| item | who | state |
|---|---|---|
| data, licence and point-in-time rules; the exploration and reserve windows (campaign §3: data audit) | Ethan | open |
| cost model, turnover caps, capacity rules (stage (a)'s numbers): the cost model is SCREEN_EXECUTION_PREREG E11–E15 (chat 03); the cost cap is 01-D13 | Ethan, with chat 03 | open |
| **01-D13**: stage (a)'s cost cap, average annual cost above 10% of capital at the 10% volatility target | master, under delegation | **adopted, 2026-12-21** |
| hypothesis families and their predicted signs | chat 02 | in progress elsewhere |
| executable identity and attempt registration paths (campaign §1) | chat 03 and Ethan | open |
| **01-D10**: D-1 adopted for this screen as in §2.4 (attempts never a denominator; SPA's `m` = every variant evaluated on the window; `n_b` = every frozen family) | master, under delegation | **recommended: adopt** |
| **01-D11**: stage (b)'s rule `ρ_min = θ_min / √(periods per year)` on the exploration window, and stage (c)'s alias threshold 0.98 | master, under delegation | **recommended: adopt**, before any data are read |
| Protocol v4.0 and SIM_PREREG v3 adopted; route A confirmed (F/E) | Ethan; the simulation | drafts |
| a simulation check at the screen's scale: families with thousands of variants (simulated families had 12), and the planned batch count (D12, D13 of SIM_PREREG v3) | chat 01 | D12 and D13 drafted; the large-grid check is to add |

## 6. What this screen cannot do

- It cannot make a historical pass into evidence. Only the forward test confirms (campaign, "Outcome").
- It cannot be quick for modest edges. Formal support at a hedged Sharpe ratio of 1 takes about 18 years under
  route A.
- It cannot be faster or more permissive by changing a threshold after data are read. Every number here is fixed at
  freeze.
