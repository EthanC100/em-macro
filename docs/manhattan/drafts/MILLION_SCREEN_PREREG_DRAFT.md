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
| **executable** | one unique, frozen configuration: code, parameters, instruments, data binding. Stable identity; registered once |
| **variant** | an executable as a member of its hypothesis's grid (Protocol §1) |
| **hypothesis**, **family** | as Protocol §1. A family is the unit of every across-family statistic and of the forward test |
| **batch** | the families frozen together. A family belongs to one batch |
| **attempt** | a registered execution of an executable on a window (BINDING_ACCOUNTING.md). Census only, never a denominator |

One million executables is a compute target. The evidence is about families (campaign §3, first item).

## 2. The ledger rule (applies to every stage)

1. **Every executable is registered** in the attempt ledger **before** any protected read, with its family,
   hypothesis and identity. Registration never depends on a result.
2. **A stage's outcome for every executable is a terminal record**: passed, or dropped with the stage and the reason.
3. **Dropping retires, it never erases.** A dropped executable takes part in no later stage, but it stays in the
   ledger, in every census, and in **every multiple-testing count it belongs to**:
   - SPA's `m` for its family and window counts every variant evaluated there, dropped ones included (Protocol §5.3);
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
- its signal is degenerate on the exploration window: zero variance, or more than 5% of periods missing;
- its turnover or cost per period exceeds the campaign's declared cap (campaign §3: costs and capacities fixed in
  the staged pre-registration). The caps are fixed numbers in this file;
- it is an **exact alias** of an executable registered earlier (bit-identical position series on the exploration
  window). The earlier-registered one is kept, chosen by registration order, never by results.

**Sign-blind** means the stage reads no return in the direction of the hypothesis's prediction. It may read volume,
missingness, turnover and costs, all without the sign of any P&L.

### Stage (b): minimum predictive correlation (a performance filter on used history: never evidence)

For each executable, on the **exploration window only** (the 1,260 days before its family's reserve window;
Protocol §1):

```
ρ_e = corr( signal_t , r_{t+1} ) × (predicted sign: +1 or −1, fixed in the hypothesis before data)
drop if  ρ_e < ρ_min(f) = θ_min / √(periods per year of the executable's own frequency)
```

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
- **How noisy it is (stated so nobody reads more into it).** On 1,260 daily observations the standard error of `ρ_e` is
  about `1/√1,260 ≈ 0.028`, larger than `ρ_min`. About 29% of executables with no predictive power at all pass it
  (one-sided normal: P(z > 0.0157/0.028)). An executable whose true correlation is exactly `ρ_min` passes half the
  time. It cuts the population; it does not certify anything.

### Stage (c): redundancy pruning of near-duplicates

Within each family, on the exploration window: executables whose daily return series correlate at **0.98 or more**
are behavioural aliases. Each group keeps its **earliest-registered** member, never the best performer. The others
are retired (§2.3: still counted in `m`).

The effective number of tests `M_eff` (Protocol §5.6) of each family before and after pruning is **reported
only**. It decides nothing and enters no threshold.

### Stage (d): the error-controlled screen, candidate (ii)

On the **reserve window**, at family level: candidate (ii) of Protocol §4.4 (e-BH within the batch, e-LOND across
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

**Every family with at least one executable that survives stages (a) to (c) is enrolled in the forward test at its
freeze** (Protocol v4.0 C2: E-ALL, with simultaneous enrolments sharing γ equally), and forward recording starts at
the freeze for every family, enrolled or not (Protocol §6.6 "tracking"). Stage (d) does not decide enrolment while
no screening candidate is selected.

What the forward test can then show, and when (Protocol §6.9, about 300 enrolled at once, no earlier rejections):
"Formally supported" needs a hedged Sharpe ratio of about 2 for about 5.6 years, about 1 for about 18 years, about
0.5 for about 68 years. Every other forward tier needs the model, which stays off.

## 5. What has to be fixed before this file can be frozen (owner steps and decisions)

| item | who | state |
|---|---|---|
| data, licence and point-in-time rules; the exploration and reserve windows (campaign §3: data audit) | Ethan | open |
| cost model, turnover caps, capacity rules (stage (a)'s numbers) | Ethan, with chat 03 | open |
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
