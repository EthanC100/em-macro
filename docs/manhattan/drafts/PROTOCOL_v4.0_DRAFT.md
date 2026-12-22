# Protocol v4.0: DRAFT of the changes from Protocol 3.1.0

**Status: an unprotected draft, not in force.** Prepared 2026-12-21 by worker chat 01 under decisions 01-D3, 01-D6
and 01-D9. Those were decided by the master chat under Ethan's delegation (recorded in
[../SIM_DEV_EVALUATION.md](../SIM_DEV_EVALUATION.md) §6). **Adoption is Ethan's**: he reads it, commits a final
text as `docs/manhattan/PROTOCOL_v4.0.md` with its hash, and protects it. Nothing here changes Protocol 3.1.0, which
stays in force until then. It is tested under [SIM_PREREG_v3_DRAFT.md](SIM_PREREG_v3_DRAFT.md).

**Why 4.0 and not 3.2.** The decisions call it "v3.2". But Protocol 3.1 §10.3 says the `γ` schedules, `α_S` and
`α_F` are "not re-estimated; a change is a new major version and needs a new simulation pass". This draft refits
the screening schedule (`N_S`), so it is a major version. The forward schedule `N_F` stays at 300, as 3.1 has it.

**Motive, stated openly** (as 01-D6 requires). The full development run (run 43467828524;
[../SIM_DEV_EVALUATION.md](../SIM_DEV_EVALUATION.md)) failed 7 required criteria: V3 in D07a, V6 in D08, V8 in D05,
D08 and D10. Under 3.1 and SIM_PREREG §8.1(4) nothing can be confirmed until all are repaired. That puts the
owner's million-executable screen ([../FORWARD_RECORDING_CAMPAIGN.md](../FORWARD_RECORDING_CAMPAIGN.md) §3) behind
an open research problem (the model's prior). This version is written **after** seeing those development results and
**before** any held-out run, to let the forward test be confirmed on its own (route A) while the screening test and
the SPA are repaired (route B). It is a change of the gate's structure made with knowledge of which components
failed. It moves no threshold and lets no failed component through.

---

## Changes

Everything not listed here is Protocol 3.1.0 word for word: sections, constants, proofs.

### C1. §10.4, the simulation gate, by component

Replace: "No screening rejection, within-family claim, tier or formal support is produced until the methods have
passed SIM_PREREG.md …"

with: **A component produces output of record only after it has met its own criteria, development and held-out,
under the simulation pre-registration in force** (SIM_PREREG_v3 §2 lists the components and their criteria). The
components:

| component | produces | depends on |
|---|---|---|
| **F**: forward e-process and e-LOND (§6), with the §6.11 tail-risk check for the label | e-LOND rejections; the label "Formally supported" | an enrolment route (C2) |
| **S(i)**, **S(ii)**: the screening candidates (§4.3, §4.4) | screening rejections | S(i): W's test as its input |
| **W**: within-family SPA and Romano-Wolf (§5) | within-family claims | a screening pass (§5.5) |
| **M**: the hierarchical model, posterior tiers, dormancy (§7–§9) | `Π_f`, tiers from Promising (b) up, dormancy | F; a selected screening candidate |

A component whose criteria are not met stays off, with everything that depends on it (3.1 §10.4 and SIM_PREREG
§8.1(2), unchanged in substance).

### C2. §6.8, enrolment: a staged-screen route, used while no screening candidate is selected

Add to "Enrolment": **Until a screening candidate is selected under SIM_PREREG §7, every family of a frozen batch
that passes the pre-screen stages (a) to (c) (at least one primary executable survives them) of the staged-screen
pre-registration
([MILLION_SCREEN_PREREG_DRAFT.md](MILLION_SCREEN_PREREG_DRAFT.md)) is enrolled at its freeze.** The pre-screen stages
are fixed before the batch is frozen and do not use reserve or forward returns. Stage (b) uses history the model may
know: it is a filter, never evidence (C4).

**Families enrolled at the same time share the γ mass of their positions equally.** 3.1 orders ties by family ID. For
a batch of about 300 that gives the first family a bar of about 2,039 and the 300th one of about 11,364, for no
reason but its ID. Here each of the `n` families enrolled at one time gets `γ̄ = (1/n) Σ_{i=r+1}^{r+n} γ(i; N_F)`,
where `r` is the number already enrolled. **`N_F = 300` is fixed before the first batch is frozen and is never refitted**, whatever the number enrolled turns out
to be (a small first batch, an undershoot after stage (b), or later batches): the synthetic dry run at the catalogue's
scale enrols 125–250 families ([../MILLION_DRYRUN.md](../MILLION_DRYRUN.md)), and the unspent γ waits for later
enrolments. Enrolment may be staged (a first forward batch of 15, 02-D5): the equal split applies within each
enrolment time. Validity is unchanged: e-LOND needs only `Σ γ ≤ 1`, and an equal split of
the same positions spends the same total (Appendix A.2 goes through with `γ_i` replaced by `γ̄`).

**Why the forward test may be confirmed with this route.** Enrolment by history or by a pre-screen does not harm
validity: each test process starts after enrolment and uses only later data (3.1 §6.8, "Validity"). The simulation
already measured this design as "E-ALL" (SIM_PREREG §2.5(d)). Its V2 checks pass at full count in D01, D04 and D07a,
with about 480 families enrolled.

**What it costs: power.** 3.1 §6.9: "enrolling all families at freeze would raise every bar several-fold". With
about 300 enrolled at once, `N_F = 300` and the equal split, each family's bar is `1/(0.05 × 0.003) ≈ 6,667` until
the first rejection. Expected years to formal support, by 3.1 §6.9's arithmetic:

| true hedged net Sharpe ratio | years, first of 300 under 3.1's ID order (bar 2,039) | years, equal split of 300 (6,667) | years, last of 300 under ID order (11,364) | years if 1,000 are planned (`N_F` refit; about 22,222) |
|---|---|---|---|---|
| 0.5 | about 59 | about 68 | about 72 | about 77 |
| 1.0 | about 15 | about 18 | about 19 | about 20 |
| 2.0 | about 4.8 | about 5.6 | about 5.9 | about 6.3 |

Each rejection lowers every remaining bar (`R(t−) + k` in §6.8). The other forward tiers (Statistically supported,
Live-experiment eligible, Scale eligible) need M, which stays off. **Under this route a family reaches "Formally
supported" only with a hedged Sharpe ratio of about 2 within six years.** Families below that are recorded,
tracked and kept, and wait for M (route B and later).

### C3. §4 and §8.1, screening while no candidate is selected

- Both candidates are computed for every batch whose families may be evaluated on the reserve (blind channel,
  reserve enabled) and **reported**. Adaptive-channel families are not run on the reserve
  (`reserve.evaluate_adaptive: false`; §5.3): for them neither candidate exists and they go from the pre-screen
  straight to enrolment (C2). That is the whole present catalogue (chat 02, 02-D4). Until §7 selects one, no screening rejection
  makes a family Promising: route (a) of §8.1 is suspended, and route (b) needs M, which is off.
- `config/manhattan.yaml` `screening_method` stays `null` until the selection report exists (unchanged).

### C4. §4.6 and §3, what a pre-screen pass is called

A family that passes stages (a) to (c) "passed the pre-screen". It is never called a discovery, a screening
rejection or evidence. Stage (b) is computed on history that other trials and the model may have seen
(AUDIT §3.1). It filters which families are enrolled; it never enters a test.

### C5. §4.2, the screening schedule fitted to the planned batches (route B)

`N_S` is set, before the first screening batch is frozen, to **1.2 times the planned number of screening batches of
the campaign** (rounded up, at least 1), and is never changed afterwards. With 3.1's `N_S = 120` and a campaign of
a few batches of 300–400, almost all of `α_S` is never spent: section 2 of
[../SCREEN_YIELD_400.md](../SCREEN_YIELD_400.md) shows candidate (i) passing about 1 family where the whole
allowance gives about 8. `α_S = 0.20` is unchanged. The schedule's formula is unchanged; only `N` changes. SIM_PREREG
v3 adds a development scenario at the planned batch structure to measure it (D12).

### C6. §5, the SPA test under positive serial correlation (route B): **not yet specified**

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

### C7. §7–§9, the model and its tiers: outside set 2's scope (assessment)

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

### C8. §6.3–§6.4, daily test periods (01-D14: adopted by master, suspended by its pre-check, then **formally reversed; not in v4.0**)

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

### C9. §2.2, §2.4, §6.7: start-up state from sealed captures (**adopted by master under Ethan's delegation, 2026-12-21**)

**The gap.** 3.1 §2.2 asks for 252 periods of exploration-role returns before an executable's first forward period,
otherwise a burn-in of 252 periods with no evidential weight. Every family written for the campaign has
exploration-role history to 2019-12-31, so the clause is met as written. But the quantities each forward period
needs are functions of the days **immediately** before it:
- the scale (§2.4, an EWMA);
- the variance-ratio window (§6.7, the 252 standardised days before each week);
- the hedge β (§2.2, `L_β = 756` days, at least 252).

For a freeze in 2027 those days are 2020 to the freeze: protected days that nobody may read in the clear. 3.1 does
not say how to fill that gap.

**Rule.**

1. The pre-freeze days after the exploration fence are computed **only by the sealed forward runner**, from
   captures. Days captured after the fact are labelled reconstructed.
2. They are used **solely for the start-up state**: the EWMA scale, the variance-ratio window, the hedge β and its
   ridge `κ`. They are never displayed. They never enter the test wealth, the guard, the tail record, the tracking
   wealth or any reported statistic. Every test process still starts at 1 on the first period after enrolment
   (3.1 §6.6, §6.8).
3. **The variance-ratio rule fails closed:** a week whose window holds fewer than 252 recorded days places no bet.
   3.1's reference code (`manhattan/stats/eprocess.py`) treats a short window as VR = 1, "the rule cannot fire".
   That file is hashed into version 1's records and is **not changed**. The fail-closed rule is implemented in the
   **forward recorder's wrapper** (chat 03, `manhattan/ops/eprocess_record.py`), which passes no bet for such a week.
4. **3.1 §2.2's burn-in is a fallback only:** it applies where the runner cannot produce 252 start-up days for an
   executable. That executable's first 252 forward periods then carry no evidential weight.

**Why it is valid.** E-LOND's error control needs only that every bet is a function of data before its period and
that wealth starts at 1 at enrolment. Captures of pre-freeze days are known before every forward bet, however they
were reconstructed. Their quality affects power, not the 5% bound. Rule 3 closes the one gap: an incomplete window
can no longer switch off the protection against serial correlation.

**Why not the burn-in.** It would delay every family by about a year (in the realistic harness, about 8.8 to about
9.8 years at Sharpe 2), and no simulation modelled it. Route A, D12, D13 and the million-screen dry run all start
the forward e-process at freeze with the full contiguous pre-freeze history. **C9 is therefore what the simulations
did:** adopting it changes no route A criterion and needs no re-run.

## Change-log row (to add to §10 on adoption)

| version | date | change |
|---|---|---|
| 4.0.0 | (on adoption) | after the full development run under 3.1 (7 required failures, SIM_DEV_EVALUATION.md) and before any held-out run: C1 the gate by component; C2 enrolment of pre-screened families at freeze while no screening candidate is selected, with simultaneous enrolments sharing γ equally; C3 both screening candidates reported, neither used, until §7 selects; C4 a pre-screen pass is not evidence; C5 `N_S` = 1.2 × the planned screening batches; C6 the SPA repair under serial correlation, to be specified once one passes V3 on development worlds; C7 M outside set 2's scope. Motive: time to the owner's million-executable screen. No threshold moved |
