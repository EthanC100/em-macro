# The hierarchical model with two groups in the apparent edge: specification and identification criterion

**Status: an unprotected development draft, not in force.** Written 2026-12-21 by worker chat 04 (Scoring model M)
of Project Manhattan, step 1 of [../M_TIERS_AND_RESEARCH.md](../M_TIERS_AND_RESEARCH.md) §3.

**Result of step 3 (added after the run): NO-GO.** The share is identified in D08 and D10 and not in D02 (rare
edges). The work stopped at step 3 as section 5 says. Evidence:
[results/manhattan_sim/v2/m04/IDENTIFICATION.md](../../../results/manhattan_sim/v2/m04/IDENTIFICATION.md). Nothing
below was changed after the run. The one authorised revision
([M_TWO_GROUP_REVISION.md](M_TWO_GROUP_REVISION.md)) failed as well, and **M is closed**
([CLOSE_OUT.md](../../../results/manhattan_sim/v2/m04/CLOSE_OUT.md)). **This file was
committed before any fit of the model below was run** (the lesson of the retention spike,
`results/manhattan_sim/v2/D08_SPIKE_SLAB.md`): the go/no-go criterion of section 4 cannot have been chosen after
seeing a result. Development worlds only. No held-out world or set is run by anything this file describes.

Governing texts: Protocol 3.1 §7 (the analytic model, `manhattan/stats/hier_analytic.py`), SIM_PREREG_v2 (V6, V7,
V8, V12 at HB), the evaluation of record ([../SIM_DEV_EVALUATION.md](../SIM_DEV_EVALUATION.md) §5(b)) and
ETHAN_ACTIONS item 21(b)(ii). Protocol v4.0's draft keeps M outside sets 1 and 2; M is confirmed on set 3.

## 1. The model

Everything is Protocol 3.1 §7.1 word for word, except the prior of the apparent edge `a_f`, which gets a second
group:

```
Family f:   a_f ~ (1 − w) · [ (1 − π) · Normal(μ_A, τ_A²)  +  π · Normal(μ_A + Δ, τ_E²) ]  +  w · Normal(μ_A, s_R²)
            θ_f = ρ_{m(f)} · a_f + η_f                                   (unchanged)
            η_f ~ (1 − w) · Normal(0, 0.02²) + w · Normal(0, s_R²)       (unchanged)
Data:       y^H_f, y^F_f, ψ, r, ν                                        (unchanged)
Reported:   Π_f = Pr(θ_f ≥ θ_min | all data),  θ_min = 0.25              (unchanged)
```

- **The base group** `Normal(μ_A, τ_A²)` is 3.1's one hump, with 3.1's priors for `μ_A` and `τ_A` unchanged
  (Normal(0.3, 0.3²) and half-Normal(0.5)). Nothing in it is fixed at zero: its centre and its spread are learned
  as in 3.1. A world where families without an edge have a negative mean (D10: about −0.28) or a small positive one
  is described by the same group.
- **The edge group** `Normal(μ_A + Δ, τ_E²)`, with share `π`. Three new parameters, all learned:

| parameter | prior | grid | reading |
|---|---|---|---|
| `π` (share of the edge group) | Uniform(0, 1) | 10 midpoints 0.05, 0.15, ..., 0.95, equal weight (the retention spike's nodes) | how many families stand apart from the base group |
| `Δ` (distance of the edge group above the base group) | Uniform(0.24, 3.0) | 12 midpoints 0.355, 0.585, ..., 2.885 (step 0.23), equal weight | the edge group sits at least about `θ_min` above the base group, which orders the groups (no label switching) and keeps them distinct at the scale the tiers read |
| `τ_E` (spread of the edge group) | half-Normal(0.5), as `τ_A` | 3 equal-probability nodes (0.105, 0.337, 0.691) | edges differ between families |

- **One link to the future for both groups.** The edge group differs only in where `a_f` sits; `θ_f = ρ a_f + η_f`
  holds in both. This is the repair section 3 of `D08_SPIKE_SLAB.md` asked for: D08's two groups are in `a_f` (two
  thirds near zero on the reserve window, one third at 0.5 to 1.5), not in the retention.
- **Nesting.** With `π` fixed at 0 the model is 3.1's analytic model, number for number (a test).
- **The six models** S0 to S5 of 3.1 §7.2(e) carry over unchanged (S1, S2 move the retention prior; S3 has
  `w = 0.25`; S4 fixes `ψ = 1.5`; S5 decays the forward edge). `Π^min` is the minimum over the six, as in 3.1.
- **Closed form.** Given every hyperparameter, `ν` and the components, a family is jointly normal as in 3.1 §7.1:
  it is now a mixture of **six** normals (three components of `a_f`, two of `η_f`) with closed-form weights.
- **Grid gate.** As in 3.1: a fit is used only if at most 1% of the posterior mass of `μ_A` is on the ends of its
  grid. `Δ` and `π` are bounded by their priors; where the data say nothing about them (no edge group, D01) their
  posterior stays near the prior, which is not a failure of the fit, so they are reported, not gated.

**What it does not use.** No parameter is fixed at the simulation's convention that a family with no edge has a
mean of exactly zero, and no prior is centred on it: the base group's centre and spread keep 3.1's priors. The
edge group's floor `Δ ≥ 0.24` refers to `θ_min`, a protocol constant, not to any scenario.

## 2. Implementation (step 2)

A new file `manhattan/stats/hier_twogroup.py` beside `hier_analytic.py`, reusing its formulas (`_components`) for
each component, so that the algebra checked there is the algebra used here. Checks, as tests:

1. with `π` fixed at 0, every fit of the six models equals `hier_analytic.fit_many` (log evidence, every `Π_f`,
   posterior mean and sd), with a common shock, missing forward records and an adaptive-channel family;
2. a family's closed form at fixed hyperparameters equals brute-force numerical integration over `(a_f, θ_f)`;
3. on small data and a small grid, the grid posterior (`Π_f`, the share's posterior) equals a brute-force sum
   over every node, retention cell, retention-prior node and common-shock node, with two mechanism classes.

## 3. Cost, and the one change made in step 2 (before any identification run)

**Grid amendment, step 2, before step 3.** The first grid (20 nodes of `π`, 23 of `Δ`, 5 of `τ_E`: 2,300 new
nodes) kept 0.8 to 1.7 million apparent-edge nodes after pruning with 40 to 100 families, because the new axes sit
at their prior until many families are in, and a fit ran out of memory. The new axes were coarsened to the table
above (10 × 12 × 3 = 360 nodes). The priors are unchanged; only their quadrature is. Measured on synthetic data with
a third of families in an edge group: 264,000 nodes kept with 40 families, 131,000 with 100, 39,000 with 240.
With 10 nodes the prior standard deviation of `π` is 0.2872, so half of it is 0.1436: criterion (1)'s **0.144**
stands as written, and it is now exactly the retention spike's. Nothing else in this file changed, and no fit of
any development scenario had been made when it was changed.

**Cost.** A fit's work is about (kept nodes) × (families) × 140 retention and shock cells, roughly 1.5 × 10⁹
evaluations whatever the date: one to three minutes for one model on one core, against seconds for 3.1. That is
enough for step 3 (the central model at two dates). It is **far above** the plan's 1.5 to 3 times for the full
run (six models at 40 reviews). If step 3 says GO, the cost is the first problem of step 4, and the full run's
cost is restated before it is proposed.

## 4. The identification criterion (go/no-go for step 4), fixed before any run

**The inputs.** Development scenarios **D08, D02 and D10** at size HB, seed branch 0 (development), replications
0 to 11: the HB pipeline's own estimates (`hb_v2.build_data`, replayed through every quarterly review in order, so
that the inputs at a date are the pilot of record's). The fits are made at the reviews of **year 4 and year 10**
(days 1,008 and 2,520), the dates at which V6 and V8 are decided, with the **central model S0** of the two-group
form.

**The truth.** For each replication and date: the share of the families in the fit whose **true apparent edge** is
at least `θ_min`, where the true apparent edge is the family portfolio's true Sharpe ratio on the reserve window
(the quantity `a_f` describes). In D08 and D02 it equals the forward truth (retention 1). In D10 half the edges are
not retained, so the two differ; the forward share is reported beside it.

**The share is identified** (GO) if, **in each of D08, D02 and D10, at year 4 and at year 10**:

1. the posterior standard deviation of `π`, averaged over the 12 replications, is at most **half the prior's**
   (0.2883 / 2 = **0.144**);
2. the mean absolute error of the posterior mean of `π` against the true share, over the 12 replications, is at
   most **0.10**;
3. the groups separate the right families: pooled over the 12 replications, the mean posterior probability of
   the edge group among families with a true apparent edge, minus the same among families without one, is at
   least **0.25** (evaluated where each pool holds at least 20 families; otherwise "not evaluated", which is not a
   failure, and is reported); and
4. every one of the 72 fits passes the grid gate.

Otherwise the share is **not identified** (NO-GO): the work stops at step 3, nothing is wired into a pipeline, no
other scenario is run with it, and the evidence is reported. Criteria (1) and (2) are the retention spike's, word
for word, so the two attempts are comparable. Criterion (3) is new: the retention spike gave families with and
without an edge probabilities of 0.88 and 0.94 of its slab, and a share could look right with groups that say
nothing about which family is which.

**Reported, not decisive:** the central model's expected calibration error (one group against two, by the
pipeline's estimator) at both dates; the posterior means of `μ_A`, `τ_A`, `Δ`, `τ_E`; the forward share in D10;
the cost of a fit; and the same checks on D01 (no edges: the truth is 0) and on data drawn from the model itself
at the programme's sizes. None of these can turn a NO-GO into a GO.

## 5. After the go/no-go

- **NO-GO:** a report (`results/manhattan_sim/v2/m04/IDENTIFICATION.md`) and a run-log note; the master chat is
  told; the model is kept for repetition, in no code list of the runner.
- **GO:** step 4 of the plan. The pilots of all five HB scenarios (D01, D02, D05, D08, D10; 12 replications,
  quarterly reviews) read V6, V7, V8 and V12 with small-sample intervals, through a separate pipeline file that
  leaves version 2's hashed files untouched. If V8 in D05 still fails, a heavier-tailed edge group is tried as a
  revision, retested, never by moving a threshold. Then unprotected drafts of the protocol change and of the
  simulation pre-registration text, compatible with v4.0's component gate (M decided on set 3), and a prepared,
  not dispatched, full HB run.

Every experiment is logged as a run-log note (`results/manhattan_sim/runs.jsonl`, label `exploration`).
