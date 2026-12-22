# Protocol v4.0: notes kept outside the frozen text (not adopted, not frozen)

These passages were drafted inside PROTOCOL_v4.0_DRAFT.md and moved out of it before adoption (route A review F9 and
F10, chat 04), so that no rule that is not adopted sits in the text Ethan freezes. They are the record of what was
proposed, measured and decided. **Nothing here is in force.**

## Formerly C6 (route B's SPA repair: the candidate, measured)


V3 fails in D07a (serial correlation +0.2): size 0.0594 at 0.05 (bound 0.06) and 0.0017 at 0.001 (bound 0.0015).
The obvious repair was tried and **does not work** (`results/manhattan_sim/v2/spa_block_floor.json`, run-log note
`note-chat01-spa-block-floor`). Raising the block-length floor `L_min` from 5 to 10 or 20 leaves D07a's size at
0.056–0.059, and raises the size where it was right (D01: 0.0485 → 0.0575; D07b: 0.047 → 0.059, 4,000 families
each). This draft therefore **specifies no repair yet**. Three further candidates were measured on development worlds
(`results/manhattan_sim/v2/spa_d07a_repairs.json`; run-log notes `note-chat01-spa-repairs-1` and `-2`; 4,000 families
without an edge per world, 1,000 with an edge at a family Sharpe ratio of 1):

| SPA size at 0.05 (power at 0.05) | 3.1 test | AR(1) prewhitening | **one-sided prewhitening** (`φ⁺ = max(φ̂, 0)`) | Newey-West studentisation |
|---|---|---|---|---|
| D07a (+0.2) | 0.0580 (0.700) | 0.0495 (0.675) | **0.0495 (0.675)** | 0.0565 (0.693) |
| D01 (none) | 0.0525 (0.776) | 0.0548 (0.776) | **0.0525 (0.776)** | 0.0525 (0.777) |
| D07b (−0.2) | 0.0508 | 0.0583 | **0.0515** | 0.0512 |

**One-sided prewhitening is the leading candidate.** Before the bootstrap, each variant is filtered by its estimated
first-order autocorrelation when that estimate is positive (`e_t = d_t − φ⁺_k d_{t−1}`). The mean's sign is
unchanged for `0 ≤ φ⁺ < 1`. It holds the size in all three worlds, for about 2.5 points of power in D07a and none
in D01. Two-sided prewhitening breaks D07b, and Newey-West studentisation barely helps. **Before this text can name
it, it must still meet:** V3 at the pooled 0.001 level, which needs about 900,000 tests that only full development
runs provide; V3 in every V3 scenario (D02–D08 as well); and a form inside the hedge-aware test of §5.1 for D11 and
the twins, where the filter must come before the hedge is re-estimated in each resample. Those are route B's
development runs (SIM_PREREG v3 §4). Until they pass, W and S(i) stay off.

**The family-level form, measured.** The implementation (`manhattan/stats/spa_prewhiten.py`) uses one coefficient per
family (`φ⁺ = max(0, mean of the variants' φ̂)`). The hedge-aware form needs that: it filters the factors too, and
its resampled hedged means are one matrix product over shared factors. It filters the unhedged returns and the
factors before the hedge is re-estimated in each resample. On new families (run-log note
`note-chat01-spa-prewhiten-family`), size at 0.05 for the 3.1 test against the family-level prewhitened test is:
D07a 0.0590/0.0512; D01 0.0568/0.0563; D07b 0.0462/0.0462 (nothing filtered); hedge-aware D11 0.0440/0.0440;
D07ah 0.0465/0.0400.

## Formerly C7 (the model's tiers: the assessment written while M's repair was open)


> **Update, 2026-12-21: M research is closed.** Chat 04's repair and its one revision both failed their
> identification criterion: revision 1 is NO-GO under decision 04-D1 (PR #126, `results/manhattan_sim/v2/m04/CLOSE_OUT.md`).
> - **The model of record stays 3.1's**, and the posterior-based tiers and dormancy stay **off** under v4.0.
> - **Nothing for M is planned on held-out set 3**, which stays unused.
> - **The only forward label is "Formally supported"** (component F). Promising (b) and every tier that reads a
>   posterior are unavailable for as long as this protocol version stands.
>
> The assessment below, written while the repair was open, is kept as the record.

Route B may confirm S(i), W and the selection of a screening candidate on held-out set 2 **without** M. Nothing in
F, S or W reads a posterior; the dependence runs the other way (C1). Keeping M off through set 2 costs this:

- M must then be confirmed on set 3, the last. A failure there exhausts the pre-registration for M (SIM_PREREG §8.2),
  and a new pre-registration would be needed.
- Until M passes, there is no Promising (b), no Statistically supported, no live tier and no dormancy. Every
  enrolled family stays under review, which costs attention, not error control.

**Assessment: acceptable**, because M's repair (a two-group prior in the apparent edge) is research with no date.
Set 2 should not wait for it.

---

## Formerly C8 (daily test periods: proposed, adopted by master, failed its pre-check, reversed)


> **Status, 2026-12-21.** Master adopted 01-D14 under delegation, on the condition that an exploratory pre-check of
> D07a (serial correlation +0.2) came out clean. **It did not.** Over 20 exploratory replications, the daily forward
> test's false discovery proportion at year 10 averaged **0.092 (0.005 to 0.179)** against V2's 0.06. The weekly test
> on the same families gave 0. Null components reaching a tracking wealth of 20 were 4.6% (weekly 0.2%). Daily bets
> on serially correlated returns are not a supermartingale under the "mean at most zero" null: the conditional mean
> given yesterday is not zero, and the VR rule stops betting on only 57% of days. Weekly sums dilute the correlation.
> **01-D14 was formally reversed by master under Ethan's delegation (2026-12-21). C8 is not part of v4.0**: the
> forward e-process stays 3.1's weekly one. `manhattan/stats/eprocess_daily.py` stays on the branch as a tested
> utility, wired into nothing. See
> [../DAILY_EPROCESS_PRECHECK.md](../DAILY_EPROCESS_PRECHECK.md). The text below is kept as the record of what was
> proposed.

**As proposed:** The forward e-process bets on
**daily** standardised returns instead of weekly ones, with the **three largest** fractions of 3.1's grid:

- test period: one trading day. `Z_d = P_d / s_d`, with `s_d` the EWMA scale of §6.3 from days before `d`;
  `Y_d = max(Z_d, −c)`, `c = 6`;
- fractions `Λ = {0.15, 0.075, 0.0375}` (3.1's `0.9/c · 2^(−j)`, `j = 0, 1, 2`);
- the VR rule is decided before each day over the 252 standardised daily returns before it (limit 1.25, unchanged);
- the guard of §6.3 runs on the daily `Z`, with start `m = 252` days;
- e-LOND (§6.8) is still evaluated once a week, on the wealth at the week's end. Checking less often keeps validity.

Unchanged: the components (hypothesis portfolios plus the family portfolio), the scale, the truncation, the guard's
form, the tail-risk check, `α_F = 0.05`, `N_F = 300` and the equal split.

**Why.** At Sharpe 2 the optimal weekly fraction (about 0.28) is above 3.1's largest (0.15), so weekly betting
underbets. A day's optimal fraction (about 0.13) is inside the grid. On the million-screen harness
([../FORWARD_POWER.md](../FORWARD_POWER.md)), the median time to "Formally supported" at Sharpe 2 falls from about
7.1 to about 5.0 years (4.8 with varying volatility and t(4) shocks); the limit for any valid design at this bar is
about 4.3. Sharpe-1 families confirmed within ten years rise from about 15% to about 23%. False rejections stayed at
0–2 per about 7,000 null-family enrolments.

**What it requires: route A's checks must be run with it.** It changes component F. Route A's development checks
(V2 and V5 in D01, D04, D07a, D12 and D13) and held-out set 1 must use it, with D07a (serial correlation) the one to
watch. The code is a new module, `manhattan/stats/eprocess_daily.py`, because `eprocess.py` is hashed into version 1's
records.

