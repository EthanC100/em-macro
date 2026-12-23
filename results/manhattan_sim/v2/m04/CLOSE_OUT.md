# Close-out: the repair of the hierarchical model (M) is closed

Written 2026-12-21 by worker chat 04 (Scoring model M), as decision **04-D1** requires after a failed revision.
**Synthetic data only. Development scenarios only; no held-out world or set was run, and set 3 is untouched.**

## 1. Outcome

**M closes.** Neither the two-group prior in the apparent edge nor its one authorised revision passed the
identification criterion. That criterion was fixed before either was fitted and was not changed between them.
Under Protocol v4.0 (draft C1 and C7) and SIM_PREREG §8.1(2):

- **The posterior-based tiers stay off**: Promising (b), Statistically supported, Live-experiment eligible and
  Scale eligible.
- **Dormancy stays off.**
- The model of record stays Protocol 3.1's, which fails V6 in D08 and V8 in D05, D08 and D10
  ([../../../../docs/manhattan/SIM_DEV_EVALUATION.md](../../../../docs/manhattan/SIM_DEV_EVALUATION.md)).
- **No further revision** (04-D1), and nothing for M is planned on held-out set 3.
- The only forward label is "Formally supported" (component F). With about 300 families enrolled at once, that
  takes about 5.6 years at a hedged Sharpe ratio of 2, about 18 at 1 and about 68 at 0.5 (Protocol v4.0 draft,
  C2).

## 2. What was tried

| attempt | prior of the edge group | D08 | D02 (rare edges) | D10 | verdict | evidence |
|---|---|---|---|---|---|---|
| first specification | `Δ ≥ 0.24`, share on 10 equal nodes from 0.05 | passes | **fails**: share sd 0.241 / 0.176 (≤ 0.144), error 0.143 at year 4, separation 0.097 at year 10 | passes | NO-GO | [IDENTIFICATION.md](IDENTIFICATION.md) |
| revision 1 (04-D1) | `Δ ≥ 0.76` (two reserve standard errors), share on 15 cells finer near zero | **fails**: error 0.112 at year 4 (≤ 0.10) | **fails**: separation 0.046 at year 10 (≥ 0.25) | **fails**: separation 0.224 at year 10 | NO-GO | [IDENTIFICATION_R1.md](IDENTIFICATION_R1.md) |

Both used the same 72 fits: D08, D02, D10 at HB, replications 0 to 11, years 4 and 10, central model. Inputs were
replayed through the HB pipeline's quarterly reviews, and in every fit the one-group calibration counts equal the
pilot of record's.

## 3. What was learned

1. **The shape of the prior was the cause of D08's calibration failure.** With two groups the year-10 calibration
   error in D08 falls from 0.115 to 0.027 (first specification) or 0.028 (revision), on the same 12 replications.
   That was the V6 failure of the full run (0.114 at 400). It is reported, not decided: V6 needs an interval at
   400 replications and the other criteria.
2. **The floor trades one world for another.** A low floor lets an empty edge group merge with the base hump
   where edges are rare, so the share is not identified (D02). A floor of two standard errors fixes D02's share
   (sd 0.007 to 0.018, error about 0.01), but it reads real edges inside 0.76 as base. That costs D08's share at
   year 4 (0.204 against 0.316), and the groups separate edges from the rest too weakly where most edges are small
   (D02 and D10 at year 10).
3. **Measured cost of the floor** (IDENTIFICATION_R1.md section 2), for families with a true apparent edge between
   `θ_min` and `θ_min + 0.76`: in D08 at year 10, the mean stated `Π` falls from 0.739 (3.1) to 0.629, though every
   such family has a forward edge. In D10, where about half do, it rises from 0.234 to 0.278 (0.163 to 0.214 at
   year 4). The mean bias of the posterior mean is slightly smaller under the revision in all three scenarios.
4. **The two-group model costs much more to fit**: a central-model fit took 70 to 526 s, against seconds for 3.1.
   Decision 04-D2 (numba) is moot.

## 4. What is kept

`manhattan/stats/hier_twogroup.py` (both grids: `grid_v1()` and the revision, the default), its tests,
`scripts/manhattan_dev/m04_identification.py` and the 144 rows behind the two reports. They are a development
record. The runner has none of them in a code list and no pipeline imports them. Run-log notes:
`note-chat04-m-identification` and `note-chat04-m-revision1`.

## 5. What this file does not show

1. That no repair of M exists: only that these two priors fail the criterion fixed for them.
2. Anything at a pre-registered count, or V6, V7, V8 or V12 for either prior (step 4 was never reached).
