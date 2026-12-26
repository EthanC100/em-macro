# How many of about 400 families would pass the screen

Written 2026-12-21 by worker chat 01, at the master chat's request, to inform owner decision 01-D6. **Analysis
only.** It drafts no protocol text, touches no held-out scenario, evaluates no criterion and decides nothing.
Synthetic data only.

## The short answer

**For one batch of about 400 families, as the protocol stands, the screen passes almost nothing.**

- **Candidate (ii)** passes **0** families at every prevalence and effect size tried under the production schedule.
  It still passes fewer than 1.3 in the most generous design (the batch given 90% of the whole error allowance),
  even when 10% of the families have an edge.
- **Candidate (i)** passes about 1 to 4 families under the production schedule, all of them true edges, and only
  when the edges are large. With the whole allowance it passes 8 to 26 at 5–10% prevalence. About 1 survivor in
  7 is then false, as a 20% FDR allows.
- Families with an edge near the protocol's `θ_min` (a Sharpe ratio of 0.25) or at 0.5 are essentially never passed
  by either candidate.

Without the model's tiers, the screen is the only way into the forward test (Protocol §6.8 enrols a family once it
is Promising, and Promising needs a screening pass or a model tier, §8.1). So a screen that passes nothing also
**starts no forward confirmation**.

## 1. How the numbers were made

The pre-registered development runs use batches of 8 to 16 families, not 400, so their results cannot simply be
rescaled. Instead, `manhattan/sim/screen_yield.py` (a development experiment, recorded in the run log as
`note-chat01-screen-yield`):

1. draws single families from the **development world** of SIM_PREREG §2.3: default weights, normal noise, 2
   hypotheses × 6 variants, a 1,750-day reserve. That is the most favourable world: no fat tails, serial correlation,
   selection or hedge error. It computes each family's **pre-registered** statistics: the SPA p-value
   (continued to 99,999 resamples, as production does) and the betting e-value replayed through the reserve (§4.5).
   Pools: 2,000 families without an edge, and 600 for each kind of edge below;
2. builds 2,000 batches of 400 for each case: `Binomial(400, π)` families with an edge, the rest without. It
   screens each batch with the **unchanged** procedures of §4.3 (candidate (i)) and §4.4 (candidate (ii)) as the
   **first** batch of a programme, under two schedules:
   - **production**, `N = 120` planned batches, `γ_1 = 0.01715`: the batch gets 1.7% of the 20% allowance;
   - **single batch**, `N = 1`, `γ_1 = 0.9`: the batch gets 90% of it, the most a first batch can be given.
     **This is not the protocol**: `N_S = 120` is fixed, and changing it is a new major version (§10.3). It is shown
     as the upper limit of what any schedule could give.

Kinds of edge (the share of families with one is `π`): the protocol's default mixture (hypothesis edges 0.5, 1.0 or
1.5; one or both hypotheses; mean family Sharpe ratio 0.66 among families with an edge), and families whose
expected Sharpe ratio is 0.25 (`θ_min`), 0.5 or 1.0, with both hypotheses carrying the edge. "False" means a passed
family with no edge on the reserve (SIM_PREREG §2.4).

## 2. Expected survivors per batch of 400

Each cell reads: **survivors (true edges among them / false)**, averaged over 2,000 batches. The output file
(`results/manhattan_sim/v2/screen_yield.json`) also has the realised false-discovery proportion.

**Production schedule (`N = 120`), the protocol as written**

| edges | π = 0 | π = 2% | π = 5% | π = 10% |
|---|---|---|---|---|
| default mixture, candidate (i) | 0.0 | 0.2 (0.2 / 0.0) | 1.1 (1.1 / 0.0) | 3.6 (3.5 / 0.02) |
| default mixture, candidate (ii) | 0.0 | 0.0 | 0.0 | 0.0 |
| Sharpe 1.0, candidate (i) | – | 0.04 (0.04 / 0) | 0.4 (0.4 / 0) | 1.3 (1.3 / 0) |
| Sharpe 1.0, candidate (ii) | – | 0.0 | 0.0 | 0.0 |
| Sharpe 0.5 or 0.25, either candidate | – | 0.0 | 0.0 | 0.0 |

**Single batch (`N = 1`), the most any schedule could give: not the protocol**

| edges | π = 0 | π = 2% | π = 5% | π = 10% |
|---|---|---|---|---|
| default mixture, candidate (i) | 0.2 (0 / 0.2) | 2.5 (2.1 / 0.5) | 8.0 (6.6 / 1.4) | 18.3 (15.6 / 2.6) |
| default mixture, candidate (ii) | 0.0 | 0.15 (0.15 / 0) | 0.5 (0.5 / 0) | 1.2 (1.2 / 0) |
| Sharpe 1.0, candidate (i) | – | 3.0 (2.4 / 0.6) | 10.6 (8.8 / 1.8) | 26.4 (22.7 / 3.8) |
| Sharpe 1.0, candidate (ii) | – | 0.05 (0.05 / 0) | 0.1 (0.1 / 0) | 0.25 (0.25 / 0) |
| Sharpe 0.5, candidate (i) | – | 0.4 (0.1 / 0.2) | 0.8 (0.5 / 0.3) | 1.8 (1.4 / 0.4) |
| Sharpe 0.25, candidate (i) | – | 0.2 (0.0 / 0.2) | 0.3 (0.1 / 0.2) | 0.4 (0.2 / 0.2) |
| Sharpe 0.5 or 0.25, candidate (ii) | – | 0.0 | 0.0 | 0.0 |

For scale: at 5% prevalence a batch of 400 holds about 20 families with an edge. Under the production schedule,
candidate (i) finds about 1 of them in the default mixture, and candidate (ii) none.

**Cross-check with the pre-registered runs** (40 batches of about 12, about 480 families in a programme, full count
of 2,000 replications). Families passed over the whole programme:

| scenario | candidate (i): passed (false) | candidate (ii): passed (false) |
|---|---|---|
| D01, no edges | 0.17 (0.17) | 0.00 |
| D02, 2% default mixture | 1.95 (0.20) | 0.18 (0.00) |
| P1, 5%, family Sharpe about 0.54 | 0.52 (0.16) | 0.00 |
| P2, 5%, about 1.08 | 5.29 (0.26) | 0.29 (0.00) |
| P3, 5%, about 1.62 | 18.66 (0.43) | 7.69 (0.00) |

Many small batches spread over ten years do somewhat better than one batch of 400 at the production schedule,
because each batch's allowance grows with earlier passes. The picture is the same, though: candidate (ii) needs
Sharpe ratios of about 1.5 before it passes a meaningful share.

## 3. What "0.012 against 0.21" means

In scenario P2, 5% of families have an edge with a true Sharpe ratio of about 1, a good strategy. Over the whole
simulated programme:

- **candidate (ii) passed 1.2% of them**: about 1 good family in 80;
- **candidate (i) passed 21%**: about 1 in 5.

Both keep false passes rare: (ii) almost never passes a family without an edge, (i) about one in a programme. The
difference is all in how many good families get through.

**Why (ii) is so strict.** Its score is the money a betting rule would have made replaying the 7-year reserve. A
family passes only when that score clears a bar of `400 / (0.2 × γ_1)` for a batch of 400: about **116,600** under
the production schedule, and 2,222 even with the whole allowance. A strategy with a true Sharpe ratio of 1 typically
grows its play money about 7-fold over the reserve (median 7.2 in the pools above). Reaching thousands needs
Sharpe ratios of about 1.5 to 2 sustained for seven years. Candidate (i) instead ranks p-values within the batch
(Benjamini-Hochberg), which uses the batch's strongest families together. That is why it passes more, and also why
its guarantee needs conditions that (ii)'s does not.

**One more fact about candidate (i) at this batch size.** Under the production schedule a lone first pass in a
batch of 400 needs `p ≤ 0.2 × 0.01715 / 400 ≈ 8.6 × 10⁻⁶`. Production's bootstrap stops at 99,999 resamples, a
floor of about 10⁻⁵. So candidate (i) cannot pass a single family alone. It needs at least two families at the floor
at once, which only large edges produce.

## 4. Does the validated range cover the plan?

**Not in the dimension that matters here.** The simulation validated **programmes** of about 480 families (STD),
about 600 (LONG) and 240 (HB). Those families came in **many small batches** (8–16, 4–8 and 10 a batch) over ten
years, with the schedule planned for 40, 100 or 24 batches. Ethan's plan is one batch of about 400, perhaps more
later. That is inside the validated range in total size, but **outside it in batch size**, by a factor of 25 or more.

- **Error control is not at risk.** Candidate (ii)'s FDR guarantee holds for any batch size and any dependence (§4.4,
  proved). Candidate (i)'s holds within a batch under PRDS. The experiment's realised false-discovery proportions
  stay under 20% throughout.
- **What is not validated is how the screen behaves at that batch size**, and section 2 shows it is very
  different: the production schedule assumes about 100 batches, so a programme of a few large batches leaves most of
  the allowance unused (§4.2, "How it fails": "power was given away").
- The pre-registered criteria (V1, V4) were never measured at a batch of 400. SIM_PREREG §8.4 allows **adding** a
  development scenario at that batch structure by amendment. That would measure it; it would not change a threshold.

## 5. What this means for 01-D6

My earlier recommendation in [SCREEN_GATE_ANALYSIS.md](SCREEN_GATE_ANALYSIS.md) was to split the gate and confirm
candidate (ii) and the forward test first. **This analysis weakens it.** With a batch of 400 under the protocol as
written, candidate (ii) would pass essentially nothing, so nothing would enter the forward test. A faster
confirmation of (ii) would buy a working pipeline that produces no survivors.

The screen's yield is set by three things, and every one of them is a protocol level, not a simulation detail. Each
is Ethan's, and each needs a new protocol version and a new simulation pass:

1. **the screening candidate**: candidate (i) passes about ten times more, and needs the V3 repair (D07a);
2. **the batch structure and schedule** (`N_S = 120` against a few large batches);
3. **the screening level** `α_S = 0.20`, which §10.3 fixes ("may be lowered, never raised without a new protocol
   version", `config/manhattan.yaml`).

Separately, **forward recording does not need the screen**: recording starts at freeze for every family, as a
"tracking" record (§6.6). Only enrolment in the 5% test needs Promising. Any route that lets frozen families enter
the forward test without a screening pass would be a protocol change too. The simulation measured that design as
"E-ALL", where every family is enrolled at its freeze, and its V2 checks pass at full count.

**Revised recommendation for 01-D6:** do not split the gate only to confirm candidate (ii). If the screen is to pass
families at this batch size, decide first which of the three levers above to pull (01-D9). Then fold that change
into the same Protocol v3.2 as the D07a and model repairs, so that one development pass and one confirmation run
cover everything.

| # | decision | recommended | blocks |
|---|---|---|---|
| 01-D6 (revised) | Split the gate to confirm candidate (ii) and the forward test first, or keep a single gate | **keep a single gate**: (ii) alone yields about 0 survivors per batch of 400, so the split buys speed without survivors | the order of work towards confirmation |
| 01-D9 | For the screen to pass families at Ethan's batch size, which levers v3.2 may change: candidate (i) as the screen (with the V3 repair), the batch structure or schedule (`N_S`), the screening level (`α_S`), or enrolment in the forward test without a screening pass (E-ALL) | **candidate (i) with the V3 repair plus a schedule fitted to the planned batches**, measured by a development scenario at that batch size before adoption. Of these, `α_S` is the lever that most weakens the meaning of a pass | what v3.2 is drafted to say (01-D3) |
