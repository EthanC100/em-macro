# The two-group model, revision 1 (the only one): specification, fixed before any fit

**Status: an unprotected development draft, not in force.** Written 2026-12-21 by worker chat 04 under decision
**04-D1** (master chat, Ethan's delegation): after the NO-GO of
[M_TWO_GROUP_SPEC.md](M_TWO_GROUP_SPEC.md) (evidence:
[results/manhattan_sim/v2/m04/IDENTIFICATION.md](../../../results/manhattan_sim/v2/m04/IDENTIFICATION.md)), **one**
revision is retested. **This file is committed before any fit of the revised model is run.** If the revision fails
any criterion, M closes: a close-out is written, the posterior-based tiers and dormancy stay off under Protocol
v4.0, and there is no second revision. Development worlds only; held-out set 3 stays untouched.

**Result (added after the run): NO-GO, and M closes.** It fails criterion (2) in D08 at year 4 (0.112) and (3) in
D02 and D10 at year 10 (0.046, 0.224). Evidence:
[IDENTIFICATION_R1.md](../../../results/manhattan_sim/v2/m04/IDENTIFICATION_R1.md); close-out:
[CLOSE_OUT.md](../../../results/manhattan_sim/v2/m04/CLOSE_OUT.md). Nothing below was changed after the run.

## 1. What changes, and why

Everything in [M_TWO_GROUP_SPEC.md](M_TWO_GROUP_SPEC.md) section 1 stands except two priors of the edge group.

**(a) The edge group must stand clearly apart: `Δ ~ Uniform(0.76, 3.0)`** (was Uniform(0.24, 3.0)), on 12 equal
cells (midpoints 0.8533, 1.04, ..., 2.9067; step 0.18667), equal weight.

- *Derivation.* The floor is **two reserve standard errors of a family's apparent edge**: a family portfolio's
  annualised Sharpe ratio over the 1,750-day reserve window has a standard error of `√(252 / 1,750) = 0.3795` for
  independent returns (the HB pipeline's bootstrap standard errors have median 0.379 in D08, replication 0, year
  10). `2 × 0.3795 = 0.759`, rounded to **0.76**. A protocol constant (the reserve window's length), not a
  scenario's parameter.
- *Why.* In D02 the edge group, with nothing to describe, sat at Δ ≈ 0.4 to 0.6 and merged with the base hump
  (IDENTIFICATION.md section 3). Two groups less than about two standard errors apart cannot be told apart family by
  family, so their split is not identified. At two standard errors a large share of an empty edge group is
  contradicted by the data.
- *Cost, stated in advance.* A family whose apparent edge lies within about 0.76 of the base group's centre is
  described by the base group, which may shrink it more. Section 3(b) measures what that costs.

**(b) Share nodes near zero, weighted by cell width.** `π ~ Uniform(0, 1)` as before, now on 15 cells with edges
0, 0.01, 0.02, 0.04, 0.07, 0.10, 0.15, 0.20, 0.30, 0.40, 0.50, 0.60, 0.70, 0.80, 0.90, 1.0. Each node is its
cell's midpoint and carries its cell's width as prior weight, so the prior is still uniform. In D02 the true share
is about 0.015 and the lowest node was 0.05.

Nothing else changes: `μ_A`, `τ_A`, `ψ`, `τ_E` (3 nodes), retention, shock, the six models, the grid gate,
pruning.

## 2. The identification criterion: unchanged, word for word

[M_TWO_GROUP_SPEC.md](M_TWO_GROUP_SPEC.md) section 4, with its numbers: (1) mean posterior sd of the share ≤
**0.144** (half the uniform prior's 0.2887, which the cell-width weights keep); (2) mean absolute error ≤ **0.10**
against the share of fitted families whose true apparent edge is at least `θ_min`; (3) separation ≥ **0.25**
(pools ≥ 20, else not evaluated); (4) every fit passes the grid gate. **In each of D08, D02 and D10, at year 4 and
at year 10.** GO only if every evaluated criterion is met in all six cells.

**The exact fits** (the same as step 3): development scenarios D08, D02, D10 at HB; seed branch 0; **replications
0, 1, ..., 11**; the reviews of day 1,008 (year 4) and day 2,520 (year 10), inputs replayed through every
quarterly review; central model S0. 72 fits. Nothing else is fitted before the verdict.

## 3. Reported beside the verdict (measured, not decisive)

(a) The central model's expected calibration error at both dates, revised model against 3.1's model, as in step 3.

(b) **The cost of the floor, measured on the same fits:** among families whose true apparent edge is at least
`θ_min` and less than `θ_min + 0.76`, i.e. "edges inside 0.76": their number; the mean of their stated `Π_f` and
the share of them with a true forward edge of at least `θ_min`, under 3.1's model and the revised model; and the
mean of (posterior mean of `θ_f` − true `θ_f`) under both. Also over all families with a true apparent edge.
In D10, half the edges are not retained, so the forward truth differs from the apparent one, as in V8.

## 4. After the verdict

- **NO-GO:** close-out report (`results/manhattan_sim/v2/m04/CLOSE_OUT.md`): M closes, posterior-based tiers
  and dormancy stay off under v4.0, no further revision. Master is told.
- **GO:** step 4 of [../M_TIERS_AND_RESEARCH.md](../M_TIERS_AND_RESEARCH.md), starting with the speed measurement
  of decision 04-D2 (numba as an optional dependency with a pure-NumPy fallback, identical results on the
  brute-force fixtures, adopted only at a measured speed-up of at least 10×).
