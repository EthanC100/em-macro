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
| **M**: the hierarchical model, posterior tiers, dormancy (§7–§9) | `Π_f`, tiers from Promising (b) up, dormancy: **off under 4.0** (C7) | F; a selected screening candidate |

A component whose criteria are not met stays off, with everything that depends on it (3.1 §10.4 and SIM_PREREG
§8.1(2), unchanged in substance).

### C2. §6.8, enrolment: a staged-screen route, used while no screening candidate is selected

Add to "Enrolment": **Until a screening candidate is selected under SIM_PREREG §7, every family of a frozen batch
that passes the pre-screen stages (a) to (c) of **Annex A** of this protocol (at least one of its primary
executables survives them) is enrolled at its freeze.** Annex A is part of this text and frozen with it; the rest of
the staged-screen pre-registration is a later, separate signature. The pre-screen stages
are fixed before the batch is frozen and do not use reserve or forward returns. Stage (b) uses history the model may
know: it is a filter, never evidence (C4).

**Families enrolled at the same time share the γ mass of their positions equally.** 3.1 orders ties by family ID. For
a batch of about 300 that gives the first family a bar of about 2,039 and the 300th one of about 11,336, for no
reason but its ID. Here each of the `n` families enrolled at one time gets `γ̄ = (1/n) Σ_{i=r+1}^{r+n} γ(i; N_F)`,
where `r` is the number already enrolled. **`N_F = 300` is fixed before the first batch is frozen and is never refitted**, whatever the number enrolled turns out
to be (a small first batch, an undershoot after stage (b), or later batches): the synthetic dry run at the catalogue's
scale enrols 125–250 families ([../MILLION_DRYRUN.md](../MILLION_DRYRUN.md)), and the unspent γ waits for later
enrolments. Enrolment may be staged: the equal split then applies within each enrolment time. **Who enters an earlier
enrolment is decided by a rule fixed before the first freeze that reads no return:** a family is eligible when every
source its primary executables read is served at that freeze, and eligible families enter in registration order
(earliest registered first) up to the enrolment's declared size. A family is never placed in an earlier enrolment by
judgement or by its history. Validity is unchanged: e-LOND needs only `Σ γ ≤ 1`, and an equal split of
the same positions spends the same total (Appendix A.2 goes through with `γ_i` replaced by `γ̄`).

**Why the forward test may be confirmed with this route.** Enrolment by history or by a pre-screen does not harm
validity: each test process starts after enrolment and uses only later data (3.1 §6.8, "Validity"). The simulation
already measured this design as "E-ALL" (SIM_PREREG §2.5(d)). Its V2 checks pass at full count in D01, D04 and D07a,
with about 480 families enrolled, measured under 3.1's ID order (version 1's E-ALL records); route A re-measures
them under the equal split.

**What it costs: power.** 3.1 §6.9: "enrolling all families at freeze would raise every bar several-fold". With
about 300 enrolled at once, `N_F = 300` and the equal split, each family's bar is `1/(0.05 × 0.003) ≈ 6,667` until
the first rejection. Expected years to formal support, by 3.1 §6.9's arithmetic:

| true hedged net Sharpe ratio | years, first of 300 under 3.1's ID order (bar 2,039) | years, equal split of 300 (6,667) | years, last of 300 under ID order (11,336) | years if 1,000 are planned (`N_F` refit; about 22,222) |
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

### C6. §5, the SPA test under positive serial correlation (route B)

**Not specified in 4.0.** Route B's repair of the within-family SPA test is specified, simulated and adopted in a
later version, if it passes. Until then, nothing in 4.0 uses the SPA test: route A does not compute it, and no
screening candidate is selected (C3).

### C7. §7–§9, the model and its tiers

**The model's repair is closed** (chat 04, decision 04-D1: its two-group prior and the one authorised revision failed
their identification criterion; `results/manhattan_sim/v2/m04/CLOSE_OUT.md`). Under 4.0:
- the model of record is 3.1's, and nothing reads its posterior;
- the posterior-based tiers (Promising (b), Statistically supported, Live-experiment eligible, Scale eligible) and
  dormancy are **off**;
- **the only forward label is "Formally supported"** (component F, C2 and 3.1 §6.8–§6.11).

A repaired model would need a new protocol version and a new simulation pre-registration. Held-out set 3, which
was the model's, serves no component under SIM_PREREG v3.

### C8. (not used)

No rule. A proposal under this number (daily test periods) was withdrawn after it failed its pre-check; its record
is in PROTOCOL_v4.0_NOTES.md, which is not part of this text.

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
5. **No forward batch is frozen before the core factors** (adopted by master under Ethan's delegation,
   2026-12-21). A family's test is fixed at its enrolment, so a family enrolled before the factors are frozen would
   be tested unhedged for life (CORE_FACTORS_DRAFT.md: in a synthetic check, families with no edge of their own but
   carry-like exposure then reach "Formally supported" on the factor premia). The forward recorder refuses to freeze
   a batch without a frozen, hashed core-factor record.

**Why it is valid.** E-LOND's error control needs only that every bet is a function of data before its period and
that wealth starts at 1 at enrolment. Captures of pre-freeze days are known before every forward bet, however they
were reconstructed. Their quality affects power, not the 5% bound. Rule 3 closes the one gap: an incomplete window
can no longer switch off the protection against serial correlation.

**Why not the burn-in.** It would delay every family by about a year (in the realistic harness, about 8.8 to about
9.8 years at Sharpe 2), and no simulation modelled it. Route A, D12, D13 and the million-screen dry run all start
the forward e-process at freeze with the full contiguous pre-freeze history. **C9 is therefore what the simulations
did:** adopting it changes no route A criterion and needs no re-run.

## Annex A. The pre-screen stages (a) to (c) (frozen with this protocol; referred to by C2)

Implemented by `manhattan/screen/stages.py` (version `m01-stages/2`), whose hash is in the adoption record. Where the
code and this text differ, this text governs and the code is corrected.

**Units.** An executable is one frozen configuration: variant, universe, cost model, sizing, execution lag. The
**primary executable** of a variant is its binding with the declared universe, cost model at multiplier 1 and the
10% volatility target, at execution lag 1. Every other binding is a **robustness binding**: compute only, never in
a family portfolio, a test or a count of tests. Stages (b) and (c), and enrolment, act on primary executables.

**Ledger rule.** Every executable is registered before any protected read. Every one ends with exactly one terminal
record: passed, or retired with its stage and reason. Retiring never erases: a retired executable stays in the
ledger and in every census.

**Stage (a), sign-blind.** An executable is retired, in this order of reasons, if:
1. it failed to run, breached its point-in-time binding, or read outside its licence;
2. it never holds a position;
3. more than 5% of its periods are missing;
4. it has fewer than 252 periods;
5. its signal has zero variance;
6. an exact bound on the absolute returns shows its net mean cannot be positive (sign-blind);
7. its average annual cost exceeds **10% of capital**, under the screen's cost model at multiplier 1 and the 10%
   volatility target;
8. its positions are bit-identical to those of an executable of the same family registered earlier (the earlier one
   is kept).

A robustness binding gets reason 1 for the census and otherwise follows its primary executable. A robustness binding
whose variant has no primary executable is retired with reason "no_primary_binding". Stage (a) reads no return in
the direction of a P&L.

**Stage (b), minimum predictive correlation (a filter on used history, never evidence).** On exploration-role dates
only, ending **2019-12-31**:

```
ρ_e = corr( s_t , r_{t+k} ) × (the hypothesis's predicted sign)       pooled over the executable's instrument-periods
retired if  ρ_e < θ_min / √(periods per year),   θ_min = 0.25:  0.0157 daily, 0.0347 weekly, 0.0722 monthly
```

`s_t` is the unscaled position signal at decision `t`. `r_{t+k}` is the return the decision at `t` earns with the
screen's own timing (the execution offset `k`, lag 1). Any series breaching the exploration date refuses the batch:
nothing is decided for it.

**Stage (c), near-aliases.** Within each family, among stage (b)'s survivors, daily gross returns correlating at
**0.98 or more** form groups. Groups are formed greedily in registration order: the earliest unassigned executable
founds a group, and a later one joins the first founder it correlates with at 0.98 or more. Each group keeps its
founder. Ties in registration time are broken by the executable's identity in byte order. Never by performance.

**Passing.** A family passed the pre-screen if at least one of its primary executables passed. Its portfolio is
those primary executables, equally weighted within each hypothesis, with the hypotheses averaged. It is fixed at
freeze.

## Change-log row (to add to §10 on adoption)

| version | date | change |
|---|---|---|
| 4.0.0 | (on adoption) | after the full development run under 3.1 (7 required failures, SIM_DEV_EVALUATION.md) and before any held-out run: C1 the gate by component; C2 enrolment of pre-screened families at freeze while no screening candidate is selected, with simultaneous enrolments sharing γ equally; C3 both screening candidates reported, neither used, until §7 selects; C4 a pre-screen pass is not evidence; C5 `N_S` = 1.2 × the planned screening batches; C6 the SPA repair not specified in 4.0 (a later version); C7 M closed: 3.1's model of record, posterior tiers and dormancy off, "Formally supported" the only forward label; C9 the forward start-up state from sealed captures, the variance-ratio rule failing closed; Annex A the pre-screen stages (a)–(c), frozen with this text. Motive: time to the owner's million-executable screen. No threshold moved |
