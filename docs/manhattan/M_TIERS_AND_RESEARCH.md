# What the hierarchical model would unlock, and what repairing it involves

> **Closed, 2026-12-21: M research is over.** Chat 04 tried the two-group prior in the apparent edge and its one
> authorised revision. Both failed the identification criterion fixed before either was fitted: revision 1 is NO-GO
> under decision 04-D1 (PR #126, `results/manhattan_sim/v2/m04/CLOSE_OUT.md` on `claude/m04-hb-model`).
> - **The model of record stays Protocol 3.1's.** The posterior-based tiers stay off (Promising (b), Statistically
>   supported, Live-experiment eligible, Scale eligible), and so does dormancy.
> - **Nothing for M runs on held-out set 3.**
> - **The only forward label is "Formally supported".**
>
> The rest of this note is kept as the record of what a repaired M would have unlocked. Its timings for the model's
> tiers no longer apply to anything planned.

Written 2026-12-21 by worker chat 01, at the master chat's request, to help decide whether to open a separate worker
chat for the model (M). **Analysis only.** Synthetic data; no protocol text; nothing decided.

## 1. In plain words: what M unlocks

Without M, the only forward label is **"Formally supported"**. It is the 5% e-LOND claim, built from forward data
alone. With about 300 families enrolled at once it takes about **18 years at a hedged Sharpe ratio of 1**, about
**5.6 at 2**, and about 68 at 0.5 (Protocol v4.0 draft, C2).

M combines a family's history with its forward record and with what all the other families show, and turns them
into a probability that the family has an edge (`Π_f`). If M passed its checks it would switch on:

| tier | what it would mean for Ethan | its entry rule (Protocol 3.1 §8) |
|---|---|---|
| **Promising** (route b) | "worth watching", without a screening pass. Under route A every pre-screened family is enrolled anyway, so this adds a label, not a test | the most cautious of six models gives `Π^min ≥ 0.40`; at least 126 forward days |
| **Statistically supported** | **the earlier signal**: history and live results agree, under cautious assumptions. Not an error rate | `Π^min ≥ 0.80`; positive forward mean; at least 504 forward days (252 if the reserve's within-family test named a variant) |
| **Live-experiment eligible** | Ethan *may* try it with a small, capped amount. No real-money path is built | Statistically supported at two consecutive quarterly reviews; at least 3 months of measured paper costs; capacity; a critic's review; the tail-risk check; Ethan's approval; `loss_cap_usd > 0` |
| **Scale eligible** | worth more capital after measured costs and tail risk | at least 12 months as a live experiment; certainty-equivalent gain positive under all six models |
| **Dormancy** | stops spending review time on families whose record has turned against them | the forecast and the family's own forward test both below 0.05 at two reviews |

## 2. Roughly when, if M were repaired

The only measurements are those of the model that **failed** V6 and V8, at the full development count
(`results/manhattan_sim/v2/REPORT.md`, "Who reaches Statistically supported"). A repaired model would differ, and in
the direction of fewer passes where the failed one was over-confident. The table is an order of magnitude, not a
forecast. It gives the share of families with a true edge that held "Statistically supported" by a given number of
years of forward data, across the scenarios D02, D05 and D08 (low to high):

| true hedged Sharpe ratio | by 2 years | by 4 years | by 7 years | by 10 years | "Formally supported", 300 enrolled (for comparison) |
|---|---|---|---|---|---|
| about 0.5 (0.5–0.75) | 0% | 0% | 0–2% | 0–3% | about 68 years |
| about 1 (0.75–1.5) | 0–2% | 0–8% | 1–22% | 2–34% | about 18 years |
| 1.5 and above (2 lies here) | 8–17% | 21–27% | 40–55% | 52–71% | about 5.6 years at 2 |

The live tier follows "Statistically supported" by at least a quarter, plus the operational conditions. "Scale
eligible" comes at least 15 months after that.

**What this says:**
- At a Sharpe ratio of 1, M would turn "about 18 years" into "a minority of families within 4–7 years, a third at
  best by 10". That is the earlier signal Ethan is asking for.
- At a Sharpe ratio of 2, M brings a quarter of such families forward to about 4 years, and half by about 7. Formal
  support itself takes about 5.6 years.
- At a Sharpe ratio of 0.5, nothing reaches any tier within ten years, with or without M.
- The bottleneck is the tier's own rule: the **most cautious of six** models must reach 0.80. For families with an
  edge that is usually the decay model or the model with inflated standard errors (ETHAN_ACTIONS item 21(a)).
  Loosening it is a protocol change, and V6 is then measured on the new rule.

## 3. What repairing M involves

The failures: V6 in D08 (calibration at year 10: 0.114 against 0.10), and V8 in D05 (fat tails), D08 (selection) and
D10 (misspecified priors). The model over-shrinks selected families early and under-shrinks late in heavy-tailed or
two-group worlds. The direction is ETHAN_ACTIONS 21(b)(ii): **a prior in two groups in the apparent edge**, with its
share and scale learned. A spike in the *retention* was tried and was not identified (`D08_SPIKE_SLAB.md`).

| step | days | risk |
|---|---|---|
| 1. Write the model and the identification criterion **before** any run (the lesson of the retention spike) | 1 | – |
| 2. Implement it in closed form on the grid (a new file beside `hier_analytic.py`, reusing `hier_spike.py`'s scaffolding), checked against brute-force integration | 2–3 | the grid grows; fits cost about 1.5 to 3 times more |
| 3. Identification check on D08, D02, D10 pilots (12 replications, quarterly reviews) | 1–2 | **the main risk**: if the share is not identified, stop here, as the spike did |
| 4. Pilot all five HB scenarios (12 replications), read V6 and V8 with small-sample intervals | 2 | V8 in D05 may need a heavier-tailed slab: +2–4 days |
| 5. Draft the protocol change and its simulation text | 1–2 | – |
| 6. Full HB development run (2,000 replications; about 520 core-hours today, 800–1,600 with the larger grid) | 1–2 on the runners, after Ethan's dispatch | a failure sends it back to step 2 |
| **total** | **about 2–3 weeks of focused work** if it identifies, plus owner steps; **about 1 week to a stop** if it does not | |

M's confirmation then needs set 3, the last held-out set (SIM_PREREG v3 draft §3). A failure there exhausts the
pre-registration for M.

**Recommendation on a separate chat.** **Open one**, if the earlier signal matters to Ethan within months. The work
sits in its own files and its own scenarios (HB), shares nothing with route A, and touches only route B's set
choice. Run in this chat, it would queue behind route B's SPA repair. Its first gate (step 3) answers within about a
week whether the approach is viable, which bounds the cost of trying.
