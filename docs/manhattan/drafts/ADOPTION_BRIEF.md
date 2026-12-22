# Adoption brief: what you are signing

> **Status: ready for adoption (2026-12-21).**
>
> **Reviewed head: `35ac6c34`.** Chat 04's final gate check found route A safe to sign at commit `35ac6c34` (2026-12-22). Later commits on the branch touch no file guarded by the adoption record. They change this brief, the owner steps and the unfrozen notes file (`drafts/PROTOCOL_v4.0_NOTES.md`: pending amendment C9-A1), and add the unfrozen core-factor build (`manhattan/factors/core.py`, its tests and `CORE_FACTORS_BUILD.md`; chat 04 reviews it separately). Check this before signing with `git diff --stat 35ac6c34 HEAD`.
>
> - **The drafts are final.** Protocol v4.0 (C1–C5, C7, C9 and Annex A, the pre-screen stages; C6 is "not specified
>   in 4.0"; C8 is unused, with its history in a separate notes file that is not frozen), SIM_PREREG v3 and route A's
>   code, runner and workflow are finished. Chat 04's independent review of route A is fixed: sets bound to routes,
>   no run beyond its count, the fence and verdict code guarded by the adoption record, and "confirmed" a strict
>   yes/no. Every technical decision delegated to the
>   master chat is made and recorded.
> - **Nothing on route A waits for another chat.** The forward e-process stays 3.1's weekly one: a faster daily
>   version failed its serial-correlation pre-check and was reversed. No other change to it was both valid and
>   meaningfully faster ([../FORWARD_POWER.md](../FORWARD_POWER.md)).
> - **What remains is yours,** in [../ROUTE_A_OWNER_STEPS.md](../ROUTE_A_OWNER_STEPS.md):
>   1. Merge PR #125 first (it fixes a pre-existing test error) and PR #123.
>   2. Move the two drafts into place, write the adoption record (`pipeline_v3 record`) and protect the files it
>      lists.
>   3. Run route A's development runs, then tag and run confirmation run 1.
> - **The million-screen pre-registration is a separate, later signature,** once data, windows and the execution
>   rules of chat 03 are fixed.
>
> The content is final as of the head of PR #123 (branch `claude/m01-sim-recovery`) that carries this paragraph.

For Ethan, written 2026-12-21 by worker chat 01. It covers the three drafts in this folder:
[PROTOCOL_v4.0_DRAFT.md](PROTOCOL_v4.0_DRAFT.md) (the rules), [SIM_PREREG_v3_DRAFT.md](SIM_PREREG_v3_DRAFT.md) (how
the rules are tested on synthetic data), and [MILLION_SCREEN_PREREG_DRAFT.md](MILLION_SCREEN_PREREG_DRAFT.md) (the
historical screen). The drafts govern; where this brief and a draft differ, the draft is right. All numbers come from
synthetic simulations, not markets.

## 1. The situation in four sentences

The full simulation of the current rules (Protocol 3.1) failed 7 of its 414 pre-registered checks
([../SIM_DEV_EVALUATION.md](../SIM_DEV_EVALUATION.md)). The failures sit in two places: the within-family significance
test (**SPA**: "is the best variant in this family better than zero?") over-rejects when returns are serially
correlated; and the **model** (the hierarchical Bayesian model behind the middle tiers) is mis-calibrated in three
worlds. The rules in force say nothing can be confirmed until all of that is fixed. The drafts split the work so that
the **forward test** (the live-data test that can say "Formally supported"), which passed everything, can be
confirmed first.

> **The one thing to keep in mind.** Under these drafts, **nothing computed on history is evidence.** Every
> historical statistic (the pre-screen's correlation floor, any screening result, your `p ≤ 0.01` flag) is either a
> **filter** that decides which families are recorded, or a **report** that decides nothing. **Significance comes
> only from the forward test**, on data recorded after each family's freeze, at a 5% error rate that holds however
> often you look. For your present catalogue no historical significance test is even computed: its families were
> written outside the blind environment, so they are never evaluated on the reserve.

## 2. What you commit to by adopting

1. **Protocol v4.0** replaces 3.1 for batches frozen after adoption. It is a *major* version because it changes the
   screening schedule (the rules require that).
2. **The gate becomes per component.** Each part switches on only after passing its *own* simulated checks, both the
   development checks and the held-out ones. Before, nothing switched on until everything passed.
3. **Route A first.** Every family that survives the screen's three non-statistical stages (§5 below) is **enrolled
   in the forward test at its freeze**. Families enrolled on the same day share the error budget equally. Before, the
   budget went by family ID, so the first family's bar was about 2,000 and the 300th's about 11,000 for no reason.
4. **No screening method is chosen yet.** Where a batch may be screened on the reserve (blind families only), both
   screening methods are computed and **reported**, but neither promotes a family. Choosing one waits for held-out
   set 2 (route B). Your present catalogue is not screened at all (see the box above).
5. **The model and its tiers stay off** ("Statistically supported", live experiment, scale, dormancy). Chat 04's
   repair of the model failed and **M research is closed** (2026-12-21). 3.1's model stays the model of record, and
   nothing for it runs on held-out set 3. **The only forward label is "Formally supported."**
6. **You void 407 earlier simulation passes.** A new pre-registration version cancels the passes it re-requires.
   Route A re-runs its own checks, cheaply (about 20 core-hours).
7. **The pre-screen stages (a)–(c) are frozen with v4.0** (its Annex A), so the enrolment rule cannot change after you
   sign. The rest of the million-screen pre-registration (data, windows, stage (d), the execution rules) is a
   separate, later signature, after data and windows are chosen.

## 3. Every number you are fixing

| what | value | plain meaning |
|---|---|---|
| screening error level `α_S` | **0.20 (unchanged)** | at most 20% of screen passes expected to be false |
| forward error level `α_F` | **0.05 (unchanged)** | at most 5% of "Formally supported" expected to be false, at any time, under any dependence between families, **provided each no-edge family's betting process is a supermartingale for the shared filtration** (3.1 §6.8; the variance-ratio rule protects it, and the reversed daily design broke it) |
| smallest edge that matters `θ_min` | **0.25 Sharpe (unchanged)** | |
| screening schedule `N_S` | **1.2 × the planned number of screening batches** (4 for 3 batches) | how the 20% is spread over batches. It was 120: built for about 100 small batches, it wasted the budget on a few big ones |
| forward schedule `N_F` | **300 (unchanged), fixed before the first freeze and never refitted** | how the 5% is spread over enrolled families; 125–275 enrolments expected, the unspent part waits for later batches |
| simultaneous enrolment | **equal split of the γ positions** | same total spend, so validity is unchanged |
| simulated replications | **2,000** for each standard and campaign run; **400** for each twin and model run (unchanged) | |
| new test worlds | **D12**: 3 batches of 300–400 families, `N_S = 4`. **D13**: 300 families enrolled at once, `N_F = 300` | they measure the rules at *your* batch size; the old ones held 4–16 families a batch |
| held-out sets | **set 1** → route A (forward test). **set 2** → route B (screening, SPA, method choice). **set 3** → was the model's; M is closed, so set 3 stays unused (the only set a retry could use) | three sets in all; never re-used once spent |
| burn rule | a failure **burns its own set** (the other route's set is untouched). **A set is spent by the first held-out run started on it, whatever its label or outcome: an abandoned or incomplete run counts as a failure.** A retry needs a new simulation pre-registration | there is no automatic next set |
| stage (b) floor `ρ_min` | **0.25 / √(periods per year)**: 0.0157 daily, 0.0347 weekly, 0.0722 monthly | the correlation a signal needs to imply a Sharpe ratio of 0.25 |
| stage (b) window | **exploration dates only, ending 2019-12-31**; start per instrument is yours (2010-01-01 proposed by chat 03) | the same fence `config/manhattan.yaml` already enforces |
| stage (c) alias cutoff | **daily gross-return correlation ≥ 0.98** within a family | near-duplicates; the earliest-registered one is kept (ties: by identity), never the best |
| stage (a) cost cap (01-D13, adopted) | **average annual cost > 10% of capital** at the 10% volatility target, with chat 03's cost model | drops what needs a Sharpe ratio above 1 just to break even; sign-blind |
| what is screened | **primary executables** (17,205 in batches 1–6); the other ~98% are robustness runs | robustness runs never enter a portfolio, a test or a count |
| forward start-up state (C9, adopted) | **scale, variance-ratio window and hedge are computed by the sealed runner from pre-freeze captures**, never shown and never evidence. A week with fewer than 252 recorded days in its window places no bet. The 252-day burn-in applies only where no start-up history exists | the days just before a freeze (2020 onwards) are protected; this avoids a year's delay and is what the simulations assumed |
| first forward batch (if enrolment is staged) | **eligible = every source served at that freeze; then registration order** up to the batch size | fixed before the first freeze; reads no return, so nobody hand-picks who gets the larger share |
| held-out set binding | **set 1 → route A only, set 2 → route B only, set 3 → nothing** (M closed). **If a route fails on its set, that set is burned, and a retry needs a new simulation pre-registration, which can only use set 3, the one unused set** | enforced by the runner and the workflow. If **both** routes fail they would compete for set 3; an amendment may add a set 4 (version 1 §8.4 allows adding held-out sets), but only before any run on it |
| "confirmed" on a set | **every run at its count and every required row "pass"**, given as a yes/no in the report | no FAIL is not enough: a missing or short run also has no FAIL |
| unit of enrolment | **the family**, with the surviving primary executables fixed as its portfolio at freeze | about 285 planned (259 families + 26 equity units), inside `N_F = 300` |
| your flag | **p ≤ 0.01**, reported only | shown with the number expected by chance |
| SPA repair (route B, not yet adopted) | one-sided prewhitening: filter out *positive* day-to-day correlation before the bootstrap | adopted later as v4.1, only if route B's runs pass |

## 4. What each route can and cannot claim

**Route A (set 1, the forward test):**
- *Can claim:* "Formally supported", which means an e-LOND rejection at 5% on forward data alone, plus the tail-risk
  check. It is the strongest claim the protocol has.
- *Cannot claim:* any screening pass as evidence, any tier from the model, or anything about history.

**Route B (set 2):** adds the repaired SPA test (within-family claims), the screening method choice, and screening
passes that make a family "Promising". *Cannot claim:* model tiers.

**Model:** closed. Chat 04's repair failed (2026-12-21). "Statistically supported" and the live and scale tiers
stay unavailable under this protocol version.

## 5. The honest yields

**The screen, per batch of about 400 families** (development world, the favourable case;
[../SCREEN_YIELD_400.md](../SCREEN_YIELD_400.md)):
- Candidate (ii), the method route A reports, passes **about 0**. It needs a Sharpe ratio of about 1.5 sustained over
  the 7-year history window before it passes a meaningful share.
- Candidate (i) passes about **1–4** under the old schedule and up to about **8–26** with the budget concentrated (5–10%
  of families with an edge), about 1 in 7 of them false. It is route B's candidate after the SPA repair.
- **For your present catalogue neither candidate is computed at all.** Every family chat 02 wrote is adaptive (it was
  written outside the blind environment), and adaptive families are never run on the reserve
  (`reserve.evaluate_adaptive: false`). They go from stage (c) straight to forward enrolment.
- So under route A, **survivors come from stages (a)–(c), not from the statistical screen**. Stage (b) lets
  about **22% of signals with no skill** through on ten years of daily history (29% on five), because it is noisy by
  design. A family's variants are correlated, so they pass or fail together: a synthetic dry run at your catalogue's
  scale enrolled **about 125–250 of the 259 families** (193 in its base case), keeping almost every family with real
  skill. It is a filter, not a verdict.

**Forward confirmation, with about 300 families enrolled at once** (protocol arithmetic):

| true hedged Sharpe | years to "Formally supported" |
|---|---|
| 0.5 | about 68 |
| 1.0 | about 18 |
| 2.0 | about 5.6 |

Every confirmation lowers the bar for the rest, so these are worst cases at the start. The years are the protocol's
arithmetic. With the betting process as it really runs, the synthetic dry run took about **7 years** at Sharpe 2
(5.3–8.9) and confirmed 3 of 60 Sharpe-1 families within 10 years, with no false confirmation
([../MILLION_DRYRUN.md](../MILLION_DRYRUN.md)). **In a more realistic world, where some strategies' returns are
serially correlated and volatility varies, it is slower still:** about 60% of Sharpe-2 families confirmed within
10 years (median about 8.8 years) and about 5% at Sharpe 1. The variance-ratio rule rightly stops betting on
serially correlated records ([../FORWARD_POWER.md](../FORWARD_POWER.md)).

## 6. Integrity points, stated openly

1. **The split was chosen after seeing which parts failed.** It moves no threshold and lets no failed method through,
   and it is written before any held-out run. Its motive is stated in the drafts: time to your million screen.
2. **Voided passes.** 407 development passes are cancelled where the new version re-requires them, and route A re-runs
   them.
3. **Stage (b) uses history that other trials and the model may have seen.** It filters which families are enrolled.
   It is never evidence and never enters a test.
4. **Set 1 never computes the SPA**, so route B's repair cannot be tuned on held-out results.
5. **The candidate (ii) lock-in is avoided.** No screening method is chosen before set 2.
6. **Nothing here is market evidence.** Confirmation comes only from forward data, recorded after the freeze.

## 7. Questions you might want to ask before signing

1. Am I comfortable that route A's survivors are chosen by three non-statistical stages, with only the forward test
   between them and a claim?
2. With about 300 enrolled at once, is waiting about 18 years for formal support at Sharpe 1 acceptable while the
   model is repaired? Or should the campaign enrol fewer, stronger families? Fewer enrolled means a lower bar for each.
3. Is 0.98 the right near-duplicate cutoff for my executables, and is 1.2 × the planned batches the right schedule, if
   the campaign might later run more batches than planned? Batches beyond the plan get very little budget.
4. Do I accept that cancelling 407 passes and re-running is the price of the split?
5. Who holds set 2 and set 3 back until their routes are ready, and how will I know a set is untouched?

## 8. What you must still read yourself

- **Protocol v4.0 draft, C2, C5 and Annex A** (enrolment, the schedule and the pre-screen stages frozen with it):
  the rules that change what happens to your families. About 20 minutes.
- **SIM_PREREG v3 draft, §2 and §3** (which checks decide each part, and which set serves which route, with the burn
  rules). About 15 minutes.
- **Million-screen draft, §3(d) and §4**, before you freeze it later (its stages (a)–(c) are now v4.0's Annex A).
- **[../ROUTE_A_OWNER_STEPS.md](../ROUTE_A_OWNER_STEPS.md)**: what you do, in order. About 5 minutes.

The rest is background, which a session can walk you through.
