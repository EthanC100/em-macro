# G02 owner decision packet (draft, N3, 2026-11-29)

Record: [G02.reply.draft.json](G02.reply.draft.json). Checks: [validation_report.json](validation_report.json),
produced by `python scripts/manhattan_genesis_check.py --write` and pinned by `tests/test_manhattan_genesis_drafts.py`.
Contracts consulted are at commit `8d5b1d8` (file list with blob hashes in [../N3_HANDOFF.md](../N3_HANDOFF.md)).

**What G02 is.** One adaptive family, one hypothesis, 3 variants and 3 primary executables. It goes long BRL, MXN and
ZAR against USD in equal weight while the H.10 date's day of month is in [1, end_day], with end_day in {4, 7, 10}.
The family's current ID is `AF-beee37fc7f9b258c`. That ID will change when the original G01–G12 exposure record is
appended. Hypothesis, variant and executable IDs depend on the two owner fields below, so none exists for the real
binding yet.

**Can compile vs can record.** Filled with any registered cost model and sizing rule, the calendar signal compiles
today against the existing `U_FX_H10` binding: 8 of 8 combinations give 3 executables with no compiler problem and no
critic block. Those runs used labelled synthetic fixture values only. A complete recording configuration also needs
the decisions in sections A and B, and none of them has an owner-approved default.

## A. Needed to freeze the specification

| # | Decision | Exact field / input | Status today | Practical consequence |
|---|---|---|---|---|
| A1 | Cost model | `families[0].hypotheses[0].primary_binding.cost_model_id`: one of `C0`, `C2BP`, `C5BP`, `C10BP` (`manhattan/ops/compiler.py` `COST_MODELS`) | **No owner default.** The registry lists options; it approves none. `config/manhattan.yaml` has no cost key. Protocol v3.1 §10.3's estimator (median recorded half-spread) needs 12 months of records. The repository's cost audit central estimates are one-way MXN 5.0, ZAR 9.0 and BRL 10.0 bp (`results/cost_audit/cost_estimates.csv`) | The compiler applies one rate to all three currencies; no per-currency model exists. With EW sizing the strategy enters and exits once a month at gross 1, which is 24 units of one-way turnover a year. The cost drag is therefore 0, 0.48, 1.2 or 2.4 % a year for C0, C2BP, C5BP or C10BP. That figure is arithmetic on the configuration, not an outcome; under VT10 it scales up by as much as 4×. `C10BP` is the only registered value at or above all three central estimates. `C5BP` is below the ZAR and BRL estimates. `C0` records gross returns. The value enters the hypothesis hash and every executable ID, so changing it after the freeze makes a new hypothesis. *Author's recommendation, not a default:* `C10BP` |
| A2 | Sizing | `families[0].hypotheses[0].primary_binding.sizing_id`: `EW` or `VT10` (`SIZING`) | **No owner default.** Protocol v3.1 §2.3 speaks of "the volatility target its hypothesis declared at freeze", but v3.1 is not adopted (see A3) and fixes no value for this family | `EW`: ±1/3 per currency while on, flat otherwise, 30 days of warm-up. `VT10`: scales by 10 % over the EWMA volatility of the strategy's own unscaled returns, counted from its first position *including the flat days* (`manhattan/engine/backtest.py` `run`). On an intermittent strategy, which is flat on about 60–95 % of sessions depending on end_day, that estimate is depressed, so the scale tends to sit at the `max_scale` cap of 4 on the days it is on. There is also a 60-observation burn-in with no position and 156 days of warm-up. *Author's recommendation, not a default:* `EW` |
| A3 | Protocol recorded in the manifest | `freeze_pr --protocol <file>`, which goes into `manifest.protocol` as the file's SHA-256 | Two files exist: `PROTOCOL_v3.md` (3.0.0, `4fbb5c72…`) and `PROTOCOL_v3.1.md` (3.1.0, `c4ce79d2…`, its own header saying "a draft, not adopted"). `ADOPTED_PROTOCOLS` in `manhattan/ops/promotion.py` is empty. `FORWARD_RECORDING_CAMPAIGN.md` (owner direction, 25 November) says v3.1 and SIM_PREREG v2 "govern evidence". That is a statement of direction; it is not the adoption step of ETHAN_ACTIONS item 19 | A batch is judged to the end by the version it was frozen under (Protocol §10.2). No promotion can happen under either version until one is adopted and validated. The freeze command cannot run without this choice |
| A4 | Spot-only outcome | Accept `U_FX_H10` (spot only, no carry series) as the outcome definition, or require a carry-inclusive universe | Nothing records a decision either way. `U_FX_H10` is the only `fx_daily` universe | **Accept:** recording can start; returns omit the interest differential a long-EM position earns over the days it is held (Protocol §2.1 says cash positions are financed at the local short rate), and every record must be labelled spot-only. **Require carry:** G02 cannot record until a new universe with daily short-rate or forward-point sources is built, with source contracts, capture adapters and `Instrument(kind="cash")` rate series. That is a new data contract, not an option in the compiler |
| A5 | Batch channel and freeze path | Freeze G02 in a batch with `channel: "adaptive"` | **Engineering blocker.** `manhattan/ops/freeze_pr.py` hard-codes `parse_reply(..., "blind")` and `F.prepare(..., channel="blind")`. That would drop `channel` from the family and label the manifest blind; the runner then copies `manifest.channel` into every registration and attempt identity (`manhattan/ops/runner.py` `registration_intents`, `forward_attempt`) | Until `freeze_pr` takes a channel argument, which is a small code change the owner reviews, the only correct path is `manhattan.freeze.prepare(..., channel="adaptive")` called directly. The check script does this in memory. Forward evidential weight does not depend on channel in code (`ledger.evidential_weight`), but a blind label on adaptive specs would be a false identity record |
| A6 | Critic sufficiency | `critic_records` in the manifest; `F.prepare` refuses an empty list | The mechanical critic passes with no blocks and no warnings. The model critic agent is not installed (`docs/manhattan/ops/drafts/manhattan-critic.md`; ETHAN_OPS_ACTIONS step 6) | Choose whether mechanical review alone is enough for an adaptive paper batch, or install the critic first. Installing it delays the freeze by one review round |
| A7 | Batch composition | Freeze G02 alone now, or wait to batch it with other Genesis families | `F.prepare` registers each family in one batch with all of its hypotheses; it does not require batches of any size | Freezing alone starts G02's forward record sooner; the other families follow in later batches. Counting across batches is NT-8/D-1 and stays undecided (section C) |

Values the coordinator supplies at freeze; none is an owner decision: `--code-version` (the main commit the runner will
run, which enters every executable ID), `--generator-model` (the authoring model; kept out of the repository by
session policy), and the batch number.

## B. Needed to begin paper recording (after the freeze)

| # | Item | Status | Consequence |
|---|---|---|---|
| B1 | Recording route and custody: ETHAN_OPS_ACTIONS steps 1–4 (private ledger repository, environment-scoped deploy key, optional mirror) and step 9 (first manual dispatch from main) | Not done, as far as this repository shows. No session may dispatch the runner (CLAUDE.md rule 16) | No observation is recorded until the runner runs. The FRED fetcher has never run; its first real run is its first test (RUNNER.md) |
| B2 | External witness of the manifest hash (OpenTimestamps) | Owner step in the freeze PR checklist | Without a verified witness the registration is `provisional` and every observation has evidential weight 0 until the witness arrives (`timing.registration_time`) |
| B3 | Registration timing (automatic once B1 and B2 are done) | `data_cutoff` is 2026-11-29, which means through the end of that day in New York | The registration time R must be later than that, or the prediction is recorded as ineligible (`data_cutoff_after_registration`). The first eligible observation is the first `us_fed_fx` close after R, plus 1 session |

**Source behaviour the recording relies on.** These facts were checked against the Federal Reserve's H.10 pages; no
values were loaded.

- **What an observation is.** It is the noon New York buying rate for cable transfers, certified by the FRBNY for
  customs purposes. It is a reference rate, not a fill.
- **When it is published.** H.10 is published weekly, on Mondays at 4:15 p.m. A Monday's rate can wait up to 7
  calendar days, or 8 when the Monday release falls on a holiday. The registered contract says lag 1 calendar day
  plus 10 days of grace (`manhattan/ops/data.py`), and the calendar models publication at 16:15 on the next session
  (`timing.py`). Both are earlier than the weekly reality. The first-seen capture rule records the true availability
  regardless, and the 11-day lag plus grace covers the weekly delay, so recording is not late-flagged. The earlier
  nominal publication makes the eligibility check stricter, not looser.
- **Revisions.** The Fed states that past releases are not revised. Any later difference between captures is counted
  as a revision and never replaces the first-seen value.
- **Missing dates.** Dates marked "ND" (US Federal Reserve holidays) are absent from the engine's price calendar.
  The signal reads only the date, so no data availability enters any decision.

## C. Governs later evaluation or claims (not needed to freeze or record)

| # | Item | Status | Consequence for G02 |
|---|---|---|---|
| C1 | Core factors (ETHAN_ACTIONS item 10) | None approved; a proposal exists (CORE_FACTORS_PROPOSAL.md) | Hedged returns `X` (Protocol §2.2) cannot be computed, so recording keeps net returns only. The hedge needs 252 periods before its first forward period, otherwise those periods are burn-in |
| C2 | Protocol adoption, simulation pass, `claims.enabled`, `ADOPTED_PROTOCOLS` | All open or off | No tier, screening or claim is possible for any family |
| C3 | NT-8 / D-1 (counting unit, denominators, error budgets) | **Undecided, and left undecided here** | G02 adds 1 family, 1 hypothesis, 3 variants and 3 executables to the inventory. No denominator is proposed |
| C4 | Track membership | `manhattan/tracks.py` has four tracks (commodities, technology equities, non-technology equities, rates); FX spot is in none. `tally()` refuses an item with no track. The module is dormant and the ops runner does not use it | An owner decision before any per-track report includes G02 |
| C5 | Reserve | Adaptive: no designated reserve evaluation (`freeze.prepare`); `reserve.evaluate_adaptive: false` | G02's evidence can only ever be forward. Promising is reachable only by route (b) of Protocol §8.1 |
| C6 | Execution realism | The H.10 noon rate is not tradable; BRL trades offshore as an NDF settled on PTAX | Paper returns are reference-rate returns. Any later claim needs an execution-realism mapping (EXECUTION_REALISM.md) |

## Shortest list to start G02

1. **A1** cost model, **A2** sizing, **A3** protocol file, **A4** spot-only yes/no, **A7** freeze G02 alone yes/no,
   and **A6** whether mechanical review alone is enough.
2. Approve the small `freeze_pr` channel fix (A5), or freeze through `freeze.prepare(channel="adaptive")`.
3. Operations: B1 (ledger and runner setup, first dispatch) and B2 (timestamp the manifest).

Everything else in this packet is either automatic or belongs to later evaluation.
