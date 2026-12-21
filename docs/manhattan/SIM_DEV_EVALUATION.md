# Evaluation of the full development run against the pre-registered criteria

Written 2026-12-21 by worker chat 01 (Sim recovery) of Project Manhattan. **Synthetic data only: nothing here is
market evidence.** This file evaluates; it changes no threshold, scenario, metric, count or switch, and it applies
no protocol change. The proposals in section 5 are for Ethan, who owns any change to the statistical protocol.

Governing texts: [SIM_PREREG.md](SIM_PREREG.md) (version 1.0, SHA-256 `e4bbcc44…`), [SIM_PREREG_v2.md](SIM_PREREG_v2.md)
(`65c19e68…`) and [PROTOCOL_v3.1.md](PROTOCOL_v3.1.md) (`c4ce79d2…`), all verified by
`python -m manhattan.prereg_v2 verify` on the evaluated commit. The reports' first lines still call version 2 "drafts
until Ethan adopts them": that sentence is fixed text in `report_v2.py`. The files are protected in CODEOWNERS.

## 1. What was evaluated

- **Records:** development workflow run [43467828524](https://github.com/EthanC100/em-macro/actions/runs/43467828524),
  all 225 pieces (attempt 2 of 2026-11-25 completed the D04h piece that attempt 1 left partial), merged with the
  pilot records on file. **Every run is at its pre-registered count; no replication is missing.** Inventory, code
  identities and dispositions: [results/manhattan_sim/v2/RECOVERY_43467828524.md](../../results/manhattan_sim/v2/RECOVERY_43467828524.md).
- **Code:** commit `1a7f6531`, the commit that made every record (hashes `da641c09…` version 1, `9d1b680f…` version
  2 STD, `4252b971…` version 2 HB). The reports were built there with `python -m manhattan.sim.report --prereg v2`
  and `python -m manhattan.sim.report_v2`, after `--v10a` (identical in D09a and D09b).
- **Reports:** [results/manhattan_sim/REPORT.md](../../results/manhattan_sim/REPORT.md) (version 1's runs) and
  [results/manhattan_sim/v2/REPORT.md](../../results/manhattan_sim/v2/REPORT.md) (D11, twins, HB). Every metric,
  interval, threshold and verdict is there. The tables below copy only the required rows that did not pass.

## 2. HB code identity after the merged ledger changes

Main's HB hash is `45b19cc3…`, not `4252b971…`, because `manhattan/ledger.py` changed (it is hashed with the HB
code since `hier_analytic` imports `evidential_weight` from it). By the runner's rule the 2,000 HB records do not
count for main's code. The change cannot move a number: the one change to `evidential_weight` adds
`and not reconstructed` to the reserve case, and the model calls it with `reconstructed` at its default `False`.
Empirical check: replications 12 and 13 of D01 at HB were re-run with main's code (`cb4ab665`) and compared with
the records of `1a7f6531` field by field. They are identical apart from timings and float rounding (section 8).

Disposition: the HB records are evaluated from a checkout of `1a7f6531`, where they are the code's own records.
Nothing is pooled across codes. Re-running them on main would cost about 520 CPU-hours to reproduce the same numbers.
Owner decision **01-D1**.

## 3. Verdicts

Required criteria, all scenarios: **407 pass, 7 FAIL**. 34 are "not evaluated" under the small-groups rule (fewer
than 200 family observations: candidate (ii)'s M4 in D01, D07a, P1 and D01 LONG; M7 and M9 groups at HB, mostly in
D01 and D02 where few families have an edge). M8 has no data in D01 (no family has an edge). V10(b) applies in D09b:
M11 = 0.335 (0.332 to 0.338), above 0.06, so SPA p-values on windows holding adaptive variants carry the label
"descriptive, not error-controlled". That is a consequence fixed in advance, not a failure.

### Failures

| criterion | scenario | metric | estimate (95% interval) | threshold |
|---|---|---|---|---|
| V3 | D07a (serial correlation +0.2), STD | SPA size at 0.05 | 0.0594 (0.0584 to 0.0604) | upper ≤ 0.06 |
| V3 | D07a, STD | SPA size at 0.001, pooled (911,792 tests) | 0.0017 (0.0016 to 0.0018) | upper ≤ 0.0015 |
| V6 | **D08** (historical selection bias), HB | year 10: central model's expected calibration error | **0.1140 (0.1059 to 0.1220)** | upper ≤ 0.10 |
| V8 | D05 (fat tails), HB | year 4: bias, Promising or higher, candidate (i), 378 obs. | −0.2044 (−0.2703 to −0.1412) | lower ≥ −0.25 |
| V8 | D05, HB | year 10: bias, Statistically supported or higher, candidate (i), 201 obs. | +0.0800 (+0.0310 to +0.1281) | upper ≤ +0.10 |
| V8 | D08, HB | year 4: bias, Promising or higher, candidate (i), 8,277 obs. | −0.2745 (−0.2954 to −0.2539) | lower ≥ −0.25 |
| V8 | D10 (misspecified priors), HB | year 10: bias, Promising or higher, candidate (ii), 2,987 obs. | +0.0867 (+0.0704 to +0.1033) | upper ≤ +0.10 |

### What passed, by component

| component | criteria | result |
|---|---|---|
| Screening, candidates (i) and (ii) | V1 at every checkpoint, V4, V11 (P4) | pass wherever evaluated |
| Forward e-process and e-LOND | V2, V5 | pass everywhere |
| Within-family SPA and Romano-Wolf | V3 | pass in D01 to D06, D07b, D08, D11 (hedge-aware: 0.0459 at 0.05) and **all nine twins** (each twin's precision target met at 400); **fail in D07a** |
| Adaptive channel | V10(a) | identical, D09a and D09b |
| Hierarchical model | V12 (0 of 16,000 reviews not computed in each HB scenario), V7 (M8 0.008 to 0.021, bound 0.10) | pass |
| Hierarchical model | V6 | pass except **D08 at year 10** |
| Hierarchical model | V8 | fail in D05, D08, D10 (four groups) |

**D08 calibration, specifically.** ETHAN_ACTIONS item 21(b) waited for the full run. The pilot read 0.101 (0.034 to
0.136). At 400 replications the year-10 error is 0.114 (0.106 to 0.122): the whole interval is above the bound,
so the failure is decided. Year 4 passes (0.069, upper 0.077). Both `Π^min` groups pass at both years: shares with a
true edge of 0.995 (≥ 0.80) and 0.866 (≥ 0.40) at year 10. The ends of the scale are right; the middle is not,
as diagnosed before (one hump for two groups: `results/manhattan_sim/v2/D08_SPIKE_SLAB.md`). Item 21(b)'s
recommendation was "ask for (ii) only if D08 fails at full count". It has failed.

**D07a, read beside its twin.** D07ah has the same worlds with an estimated hedge on top. There the hedge-aware
test passes (0.0525, upper 0.0546; pooled 0.0012), while the 3.0 test on the *true* hedged returns (the oracle,
the same test as D07a's) reads 0.0603 and 0.0017, as in D07a. The hedge-aware test passes there because it runs
about 0.008 below the oracle, not because it handles serial correlation. It does not repair D07a: version 1
requires V3 in D07a, and by V13 the 3.1 test is the 3.0 test wherever no hedge is estimated.

**The one pooled re-run (SIM_PREREG §8.3) does not rescue D07a.** It applies when the point estimate is at or below
the threshold. That holds at 0.05 (0.0594 ≤ 0.06) but not at 0.001 (0.0017 > 0.0015). V3 fails in D07a whatever an
extension of the 0.05 check showed.

## 4. Consequences, as the pre-registrations fix them

1. **No confirmation run.** SIM_PREREG §8.1(4) and SIM_PREREG_v2 §8: held-out scenarios run only after **all**
   required development criteria are met. Seven are not. The tag `manhattan-sim-confirm-1` must not be made. No
   held-out set is burned, because none was run.
2. **Posterior-based tiers stay off** (SIM_PREREG_v2 §5: "without V6 and V8 there are no posterior-based tiers").
3. **Dormancy stays off.** SIM_PREREG_v2 §5 ties dormancy to V7, which passes. But SIM_PREREG §8.1 rule 2 says
   "without a passing hierarchical model there are no posterior-based tiers and no dormancy", and the dormancy rule
   (Protocol 3.1 §9.1) needs the model's forecast `PP^max`. The model fails V6 and V8, so dormancy stays off on
   both readings that apply. Owner decision **01-D2** confirms this reading.
4. **Candidate (i) cannot be eligible while V3 fails in D07a** (SIM_PREREG §7 step 1: its inputs are SPA p-values).
   The within-family SPA and Romano-Wolf component is not switched on (§7, last paragraph). Candidate (ii)'s
   development criteria (V1, V4, V10(a), V11) pass. Selection happens only after a confirmation run, so nothing
   is selected now.
5. **What does not depend on the failures**: the forward e-process and e-LOND (V2, V5 pass) and screening
   candidate (ii). They still need the held-out confirmation, which waits for point 1.
6. **No switch changed.** `claims.enabled` stays false, the source promotion gate's `ADOPTED_PROTOCOLS` stays empty,
   and this branch touches no configuration.

## 5. Proposed corrections (proposals only; nothing applied)

SIM_PREREG §8.1 rule 1: a failed method is revised as a new protocol version and tested again. Thresholds do not
move. Both proposals need Ethan's decision **01-D3** before any session drafts them. They would be a Protocol v3.2
with a version 3 simulation pre-registration (or amendments where SIM_PREREG §8.4 allows them).

**(a) SPA size under positive serial correlation (D07a).** At +0.2 first-order autocorrelation the test over-rejects
by about 0.009 at 0.05 and by 70% at 0.001. Plausible causes, to be measured on development replications before
any choice: the Politis-White block length selected per family is too short for an AR(1) with this coefficient;
the 999 → 9,999 extension does not reach the 0.001 tail. Candidate repairs, each a protocol change: a floor on the
block length tied to the estimated autocorrelation, or a studentised statistic with a HAC variance in place of
the raw mean. Any repair must be retested in **every** V3 scenario (D01 to D08, D11, the twins), because a longer
block costs power and changes D07b too.

**(b) The hierarchical model: calibration in D08 and selection bias in D05, D08, D10.** The failures have one shape:
too much shrinkage of early, selected families (year 4, Promising: −0.27 in D08, −0.20 with lower bound −0.27 in
D05) and too little late in heavy-tailed or two-group worlds (year 10: +0.08 in D05 Supported, +0.087 in D10
Promising (ii)). Item 21(b)(ii) already names the direction for D08: a prior in two groups **in the apparent edge**
(not in the retention, which was tried and is not identified), with its share and scale learned and no use of the
simulation's convention that a null family's mean is exactly zero. D05 points to a heavier-tailed slab, D10 to the
same two-group form. All five HB scenarios would be judged again, at 400 replications, with V6, V7, V8 and V12.

Until both are adopted and pass on the development scenarios, the held-out confirmation cannot start. The
held-out parameter sets and worlds are now coded and tested. The held-out replication runner, the held-out
criteria and the routing remain ([CONFIRMATION_RUN_1.md](CONFIRMATION_RUN_1.md)).

## 6. Decisions

Ethan delegated the technical decisions to the master chat, within his goals (2026-12-21). Freezes, adoption of protected files, merges and workflow dispatch stay with Ethan.

| # | decision | recommended | what it blocks | answer (decided by master under Ethan's delegation, 2026-12-21) |
|---|---|---|---|---|
| 01-D1 | Accept the 2,000 HB records of code `4252b971…` (commit `1a7f6531`), evaluated at that commit, as the development evidence. The merged `ledger.py` change moved the HB hash without moving a number (sections 2 and 8). The alternative is to re-run all five HB scenarios on main (about 520 CPU-hours, a dispatch by you) | **accept** | whether the HB verdicts above are the verdicts of record | **accept** |
| 01-D2 | Confirm the evaluation of record and its consequences: development fails (V3 D07a; V6 D08; V8 D05, D08, D10); no tag `manhattan-sim-confirm-1`; posterior-based tiers **and** dormancy stay off (both readings of section 4.3); candidate (i) is not eligible while V3 fails | **confirm** | closes ETHAN_ACTIONS items 16 and 21(b)(i); nothing new runs on it | **confirm** |
| 01-D3 | Authorise a session to **draft** (never adopt) Protocol v3.2 with a version 3 simulation pre-registration, covering (a) the SPA test under positive serial correlation and (b) a hierarchical prior in two groups in the apparent edge (item 21(b)(ii)), each judged again on every scenario its criteria require | **yes** | every route to the confirmation run, the posterior-based tiers and dormancy | **yes**: draft Protocol v3.2 and simulation pre-registration v3 (drafts for Ethan to adopt) |
| 01-D4 | Mark this branch's pull request ready and merge it after review: records, reports, compaction fix, this evaluation | **merge after review** | the records and the compaction fix on main | **mark #123 ready for review**; Ethan merges |
| 01-D5 | Approve the readings of the held-out text made while coding the worlds: what a held-out set fixes (an interval or a choice is one value per set; a written distribution is drawn per replication), the draw order, H08x's expected crashes (0.5, not drawn), H02a's model of overlapping positions, H06's class B retention as a set choice, and the rest listed in `manhattan/sim/heldout_params.py` and `world_heldout.py` | **approve**, or name the readings to change before any held-out set is run | the held-out code of record ([CONFIRMATION_RUN_1.md](CONFIRMATION_RUN_1.md)) | **approve** |
| 01-D6 | Split the confirmation gate by component (confirm screening candidate (ii) and the forward test first), **or** keep a single gate ([SCREEN_GATE_ANALYSIS.md](SCREEN_GATE_ANALYSIS.md), revised by [SCREEN_YIELD_400.md](SCREEN_YIELD_400.md)) | **keep a single gate** (revised): candidate (ii) would pass about 0 families per batch of 400, so a split buys speed without survivors | the order of work towards confirmation | **two routes in parallel** (final answer, superseding the earlier ones). **Route A (set 1):** split the gate. Confirm the forward e-process/e-LOND with E-ALL-style enrolment, at freeze, of every family that passes the staged screen's stages (a)–(c). Candidate (ii) is a reported screen only, and **no screening candidate is selected** in the split (§7 selection waits for set 2). Written before any held-out run, with the motive stated, closed component and criteria lists, and burn rules. **Route B (set 2):** v3.2 repairs candidate (i) (V3, serial correlation) and refits `N_S` to the planned batch structure, measured by a new development scenario at about 300–400 families a batch (amendment under §8.4), with `α_S` unchanged |
| 01-D7 | Read "not evaluated" under the small-groups rule as not a failure in §7's eligibility (candidate (ii)'s V4 in D01, D07a, P1, D01 LONG) | **yes** | candidate (ii)'s eligibility on either route | **yes** |
| 01-D8 | The gap rule of the held-out ledger view (H10, H11): accept that a gap's return enters the week the data return, at the ordinary scale, or have §6.6's period of `k` weeks at scale `s √k` built in a new file ([CONFIRMATION_RUN_1.md](CONFIRMATION_RUN_1.md) §3) | **accept the reading** for confirmation run 1 and record it as a limitation. The faithful rule needs a reading §6.6 does not give: how a portfolio forms a period when only some of its executables are missing | the H10 and H11 held-out code of record | **accept** |
| 01-D9 | For the screen to pass families at the planned batch size (about 400), which levers Protocol v3.2 may change: candidate (i) as the screen (with the V3 repair), the batch structure or schedule (`N_S`), the screening level (`α_S`), or forward enrolment without a screening pass (E-ALL) ([SCREEN_YIELD_400.md](SCREEN_YIELD_400.md) §5) | **candidate (i) with the V3 repair plus a schedule fitted to the planned batches**, measured by a development scenario at that batch size before adoption | what v3.2 is drafted to say (01-D3) | **route B of 01-D6**: candidate (i) with the V3 repair, plus `N_S` refitted to the planned batches; `α_S` unchanged; E-ALL enrolment for route A. Whether posterior tiers and dormancy can stay out of set 2's scope: assessed in the v3.2 draft |
| 01-D10 | The staged million screen counts tests by D-1's layered rule: attempts never a denominator; SPA's `m` = every variant evaluated on the window, dropped ones included; `n_b` = every frozen family, including families dropped before stage (d) ([drafts/MILLION_SCREEN_PREREG_DRAFT.md](drafts/MILLION_SCREEN_PREREG_DRAFT.md) §2) | **adopt** | the screen's accounting | **adopt** |
| 01-D11 | Stage (b)'s rule `ρ_min = θ_min / √(periods per year)` on the exploration window only, and stage (c)'s alias threshold of 0.98, fixed before any data are read | **adopt** | freezing the screen's pre-registration | **adopt** |
| 01-D12 | The version number and the voided passes: the protocol draft is **4.0**, because §10.3 makes a schedule change a major version. Simulation pre-registration v3 voids the 407 development passes for every criterion it requires again, and route A re-runs its development runs without the bootstrap ([drafts/SIM_PREREG_v3_DRAFT.md](drafts/SIM_PREREG_v3_DRAFT.md) §1, §4) | **accept** | adopting the drafts | **accept** (version 4.0; voided passes; route A's cheap rerun) |

No workflow needs to be started: nothing is missing, so there is no resume to click.

## 7. Reproduce

On a checkout of `1a7f6531` with this branch's `results/manhattan_sim/` copied in:

```bash
python -m manhattan.prereg_v2 verify
python -m manhattan.sim.collect status          # Every run is at its pre-registered count.
python -m manhattan.sim.report --prereg v2 && python -m manhattan.sim.report_v2
```

On main the same `status` lists the five HB runs as missing, because their code hash differs (section 2).

## 8. The ledger-change equivalence check

`python -m manhattan.sim.run --prereg v2 --scenario D01 --size HB --first 12 --reps 14 --label test` on main
(`cb4ab665`, code `45b19cc3…`), in this session's container (Python 3.13, numpy 2.5.3), compared with the records of
the same replications made by `1a7f6531` (code `4252b971…`) on GitHub's runner (Python 3.12):

- every field of both records is **identical** (screening, tiers, dormancy, M8 counts, edges, every review's fits
  and forecasts), except
- timings, and six of the per-review calibration accumulators `cal_p`, which differ in the 16th significant digit
  (for example 3.5769566276368816 against …825): floating-point summation order on a different platform, not code.

With the source argument of section 2, this is the evidence for 01-D1. A check on one scenario and two replications
shows the change is inert. The source argument shows it is inert everywhere: the only changed function is called
with an argument the change does not read.

The code-property criteria were also re-run at `1a7f6531`: `tests/test_manhattan_adaptive_weight.py` (V14),
`tests/test_manhattan_spa_hedged.py` (V13) and `tests/test_manhattan_tailrisk.py` (V15), **29 passed**.
