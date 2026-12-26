# What the development failures mean for the million-executable screen

Written 2026-12-21 by worker chat 01, at the master chat's request. **Analysis only.** It drafts no protocol or
pre-registration text: that waits for owner decision 01-D3. Numbers are from
[SIM_DEV_EVALUATION.md](SIM_DEV_EVALUATION.md) and the two reports it cites.

> **Revised 2026-12-21, same day.** [SCREEN_YIELD_400.md](SCREEN_YIELD_400.md) finds that, for one batch of
> about 400 families under the protocol as written, candidate (ii) passes essentially no families, and so nothing
> would enter the forward test. That weakens this note's recommendation to split the gate (01-D6), which is now
> **keep a single gate**, and adds decision 01-D9. Sections 1 and 2 below stand as written.

## 1. Which components the screen needs, and which failures block them

The campaign ([FORWARD_RECORDING_CAMPAIGN.md](FORWARD_RECORDING_CAMPAIGN.md) §3) runs the historical executables
as a **screen** and sends survivors into owner-frozen **forward** batches, where forward observations confirm.
Under Protocol 3.1 that path is: a screening rejection (§4) → Promising by route (a) (§8.1) → enrolment in the
forward test → e-LOND rejection → Formally supported (§8.5, reachable from Promising "without passing through the
live tiers").

| component | the screen needs it? | its required criteria | development result | blocked by the 7 failures? |
|---|---|---|---|---|
| Screening, candidate (ii) (e-BH/e-LOND on betting e-values, §4.4–4.5; no bootstrap, no model) | **yes**, if it is the chosen candidate | V1, V4, V10(a), V11 | pass wherever evaluated | **no** |
| Screening, candidate (i) (online BH on SPA p-values, §4.3) | only if it is the chosen candidate | the same plus V3 | V3 fails in D07a | **yes** (§7 step 1) |
| Forward e-process and e-LOND (§6), with the tail-risk check (§6.11) for the label | **yes**: it is the confirmation | V2, V5 (V9 held-out), V15 | pass everywhere | **no** |
| Within-family SPA and Romano-Wolf (§5) | no: it makes variant-level claims inside a screened family. It also shortens §8.2's forward requirement from 504 to 252 days, which belongs to a model tier | V3, V13 | V3 fails in D07a | yes, but the screen does not need it |
| Hierarchical model, posterior tiers, dormancy (§7–9) | no: Promising (b), Statistically supported, the live tiers, Scale eligible and dormancy. Without dormancy every enrolled family stays under review, which costs attention but no error control | V6, V7, V8, V12, V14 | V6 fails (D08), V8 fails (D05, D08, D10) | yes, but the screen does not need it |

**So none of the 7 failures touches candidate (ii) or the forward test.** Their development criteria pass at full
count, with code whose hash is unchanged on main. The forward criteria were also tested in exactly the
configuration a model-free route would use: at STD and LONG, enrolment is by screening only (SIM_PREREG §2.5(b)).

Four things this does not settle:

- **Candidate (ii) is the weak candidate.** Screening power in P1/P2/P3/P4 is 0.0001/0.012/0.32/0.99 for (ii)
  against 0.015/0.21/0.76/1.00 for (i). Forward power by the end with enrolment by (ii) is 0.002 in P2 and 0.19 in
  P3, against 0.03 and 0.61 by (i). A screen that runs through (ii) passes only very strong families. And if (ii)
  is chosen, §7.5 makes a later switch to (i) a new major protocol version with a new simulation pass.
- **"Not evaluated" in an eligibility rule.** Candidate (ii)'s V4 is "not evaluated" (fewer than 200 families
  passed) in D01 STD, D07a, P1 and D01 LONG, because it rejects so little. §7 step 1 asks that a candidate
  "meets V1 and V4 in every scenario where they are required". The small-groups rule says the criterion "is not
  evaluated there". The natural reading is that "not evaluated" is not a failure. Ethan should state it
  (decision 01-D7), because candidate (ii)'s eligibility rests on it.
- **Scale.** The simulation validated programmes of about 480 families with 12 variants each (STD), and 1,500
  families at most (S13 §8). One million executables is a compute target. If the screen's families or grids
  exceed the simulated ranges, the validation does not reach them: a scenario at that scale would have to be
  added (SIM_PREREG §8.4 allows adding scenarios), whatever happens to the gate.
- **The rest of the campaign's gates** (attempt accounting, data audit, the staged screen's own pre-registration;
  campaign §1 and §3) are outside this lane and may be the longer path anyway.

## 2. Can candidate (ii) and the forward test be confirmed apart from the model?

**Not under the text in force.** Component by component, the texts allow switching on and confirmation verdicts,
but not starting the confirmation run:

- SIM_PREREG §8.1(4): held-out scenarios run only in a confirmation run "after **all** required criteria are met on
  the development scenarios". SIM_PREREG_v2 §8 repeats it, "**including** D11, the twins and the HB development
  scenarios".
- Component-wise elsewhere: §7 ("each is implemented only if it meets its required criteria"), §8.1(2) (what a
  failure switches off) and §8.2 ("a required criterion fails there **for a component** that has no passing
  alternative"). The texts already treat the components as separable everywhere except at the door of the
  confirmation run.
- An amendment (§8.4) cannot do it. Relaxing "all" to "all of a component's" loosens a gate, which §8.4 does not
  allow. It needs a new version of the simulation pre-registration, which "voids earlier passes" (there are none).

**What a version that splits the gate would have to say** (the content, not the text):

1. **The components and their criteria, closed lists, fixed before any held-out run.** For example: S(ii) = {V1,
   V4 for (ii), V10(a), V11 for (ii)}; F = {V2, V5, V9, V15}; W/S(i) = {V3, V13, V1 and V4 for (i)}; M = {V6, V7,
   V8, V12, V14}. Plus the dependencies: F's enrolment comes from the selected screening candidate; M's tiers need F
   and a screening candidate.
2. **Which held-out scenarios a component's confirmation runs.** S(ii) and F need the STD and LONG held-out runs
   (13 at STD and H11 at LONG), not the seven HB runs.
3. **How a held-out set is used by several confirmations.** This is the hard part. Either (a) a later confirmation
   of M or W/S(i) uses the **next** set (set 2, then set 3: the sets run out faster, and a failure on set 3 exhausts
   the pre-registration), or (b) the same set serves later components, provided no output of those components is
   computed on it first. Today's pipeline computes candidate (i)'s SPA p-values in every replication, so (b) needs
   the SPA outputs not computed (a code change, so a new code identity) or sealed and attested unread. **(a) is the
   clean choice.**
4. **The selection rule under a split.** With (i) ineligible, §7 step 3 selects (ii) at the first confirmation run.
   The text must say whether (i) can later replace it once a revised SPA passes. Under §7.5 that needs a new major
   version.
5. **What a failure burns.** A failure of S(ii) or F on set 1 burns set 1 for every component (§8.2), so nothing
   later is confirmed on it.
6. **What the split is not.** No threshold, count, scenario, metric or criterion changes, and no component is
   switched on before its own confirmation.

**Integrity cost of choosing the split after seeing a development failure.** The decision to split would be made
because the model and the SPA failed, so it is a choice of the gate's structure made after the results. What
limits the cost:

- It cannot let a failed method through. Every component still needs all its own development and held-out
  criteria, with the thresholds unchanged.
- The components and their criteria are already written component by component in the frozen texts (point 2
  above). The split supplies a missing mapping; it does not invent one.
- The forward criteria were measured with model-free enrolment by design.

What it costs:

- **Precedent.** Protocol §10's "rules that can be adjusted after results are seen are not rules". A split made
  now should be recorded as motivated by the development failures, with this note as its evidence.
- **The held-out sets get used earlier and more often.** That is permanent: three sets in all.
- **The (ii) lock-in** of point 4, with (ii)'s low power.
- **Nothing from the screen should be read as model-backed.** Survivors would carry only the screening and forward
  labels; Promising (b) and all model tiers stay off.

In my judgement the cost is moderate and acceptable if the split is written before any held-out run, uses option
3(a), and states its motive. It is not acceptable if it were chosen after seeing any held-out result.

## 3. Wall-clock estimates

Measured anchor: the development workflow made about 2,200 CPU-hours in about 15 hours of wall-clock time at 20
jobs at once (run 43467828524, attempt 1). Owner steps (adoption, tag, dispatch) are counted at the waiting time
of past items (days to two weeks). They are the largest uncertainty.

**Unsplit** (v3.2 repairs the SPA and the model; then everything is confirmed together):

| step | session work | owner | compute (wall) |
|---|---|---|---|
| SPA repair: diagnose D07a, choose a block-length or studentised fix, pilot on every V3 scenario | 3–5 days | | hours |
| Model repair: a two-group prior in the apparent edge. The retention-spike attempt was "not identified", so this is research. Identification check first, then pilots on all five HB scenarios. A larger grid costs more per fit | 1–3 weeks, and may fail | | 1–2 days of pilots |
| Draft v3.2 and simulation pre-registration v3 | 2–3 days | adoption: 1–2 weeks | |
| Rerun development: all V3 scenarios (if `spa.py` changes, every version 1 run: about 1,700 CPU-hours) and five HB runs (520 CPU-hours, possibly 2–3 times more with a bigger grid) | | dispatch | about 1.5–3 days |
| Held-out runner: STD/LONG built; HB runner and report left (this lane) | about 1 week, in parallel | 01-D5, 01-D8 | |
| Confirmation run 1, all held-out scenarios (about 2,100 CPU-hours) and evaluation | 1 day | tag and dispatch | about 1.5–2 days |
| **Total** | | | **about 5–10 weeks if both repairs pass on the first try**. A failed repair adds a cycle of 2–4 weeks |

**Split** (a version 3 simulation pre-registration splits the gate; S(ii) and F are confirmed first, on set 1;
M and W/S(i) follow on set 2 after their repairs):

| step | session work | owner | compute (wall) |
|---|---|---|---|
| Draft the split (text only, no method change, no development rerun: S(ii) and F already pass at full count on unchanged code) | 1–2 days | adoption: 1–2 weeks | |
| Held-out runner, criteria and routing at STD and LONG: **built** on this branch. Left: the held-out report (2–3 days) | 2–3 days, in parallel with adoption | 01-D5, 01-D8 | |
| Confirmation of S(ii) and F: 13 STD runs and H11 LONG (about 950 CPU-hours) and evaluation | 1 day | tag and dispatch | about 1 day |
| **Total to a confirmed screening route and forward test** | | | **about 2–3 weeks**, mostly owner time |
| Then M and W/S(i), as in the unsplit route, confirmed on set 2 | | | +5–10 weeks, not on the screen's path |

**Not on either path:** forward **recording**. The campaign says not to wait. Recording observations is not a
claim, and no simulation gate stops it. Only the evaluation of what was recorded waits for the gate.

## 4. Decisions this adds

| # | decision | recommended | blocks |
|---|---|---|---|
| 01-D6 | Split the confirmation gate by component, in a version 3 simulation pre-registration written before any held-out run and with option 3(a), confirming S(ii) and F first; **or** keep the single gate and wait for both repairs | ~~split~~ **keep a single gate** (revised: see the note at the top) | the screen's route to a confirmed screening method and forward test |
| 01-D7 | Read "not evaluated" under the small-groups rule as not a failure for §7's eligibility (candidate (ii)'s V4 in D01, D07a, P1, D01 LONG) | **yes** | candidate (ii)'s eligibility on either route |
