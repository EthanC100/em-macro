# DRAFT: execution methodology of the HTE historical screen (for Ethan to edit and freeze)

**Status: draft text only (decision 03-D7).** This text is not pre-registered, frozen, hashed into any record, or
in force. Worker 03 (Project Manhattan) wrote it on branch `claude/m03-data-fills` as the proposed wording. Only
Ethan freezes a pre-registration (CLAUDE.md hard rule 4; FORWARD_RECORDING_CAMPAIGN.md section 3). To freeze it, he
edits it, moves it to the location the protocol prescribes and records its SHA-256 there. Items marked **[ETHAN]**
are choices this draft does not make. Code references point at branch `claude/m03-data-fills` (PR #124).

**Governing texts on adoption (R1).** On adoption, Protocol v4.0 C2-C4 and the million-screen pre-registration
govern. This text is limited to execution. Its stage decisions are those of chat 01's `manhattan.screen.stages`
(stages (a)-(c)), which the real screen calls through `manhattan.hte.screen_stages`. **Stage (d) does not run for
adaptive families.** All current families are adaptive, and `reserve.evaluate_adaptive` is false, so no current
family reaches stage (d).

It governs **how a candidate's positions become returns** in the screen: timing, clock, contracts and rolls,
costs, sizing, window and missing data. It does not govern which families, hypotheses or variants are screened
(chat 02), the screening statistic or its threshold (SIM_PREREG_v2 / Protocol v3.1), or the counting unit (D-1).

## 1. Scope and role

E1. The screen runs on exploration-role dates only, with the market-data fence of main's `config/manhattan.yaml`
(exploration to 2019-12-31). No reserve, forward or embargoed date is read. Results carry evidential weight 0 and
are screening material. On adoption, Protocol v4.0 C2-C4 and the million-screen pre-registration replace the
Protocol v3.1 references of this draft. Stages (a)-(c) decide the pre-screen, and stage (d) does not run for
adaptive families (all current families; `reserve.evaluate_adaptive` is false).

E2. Data: unadjusted per-contract daily settlements from the sources Ethan authorizes (03-D1, 03-D3, 03-D4),
ingested by `manhattan.marketdata` and read only through PIT windows (`manhattan.hte.vendor_panel`). A Norgate
snapshot is backfilled history (`reconstructed: true`).

## 2. Timing

E3. **Research clock:** one decision time per calendar day, **17:00 America/New_York** [ETHAN: confirm or change].

E4. **Information set:** a position computed for session `t` uses values whose availability (DESIGN.md section 5:
declared delay, vendor receipt time or first-seen) is at or before the decision time of row `t + a`. Here `a` is
the domain's feature shift: the smallest whole number of rows that covers every value of the window, taken as the
worst case over the domain's instruments.

E5. **Execution lag:** `L = 1`. The fill is at the settlement of the `L`-th close strictly after the decision time.
If any close of the decision row comes at or before the decision time, the whole domain fills one row later.
Offset: `k = a + L − 1 + e` (REAL_DATA.md section 3). **Same-close fills are not part of the screen.**

E6. **Publication delay** of each end-of-day source: the value answered in 03-D1 (960 minutes, decided by master under Ethan's delegation, 2026-12-21), stated in minutes after the
exchange close [ETHAN]. Receipt-time sources use their receipt timestamps.

E7. **Vol scaling (VT10, the primary sizing; R3):** a 10% annualised target, a 20-day half-life EWMA of the candidate's own net returns over its
active days, a minimum of 20 observations, and leverage capped at 5 (HTE `Policy` defaults). Period `i` uses the
scale of period `i − (k − a + m)`, where `m` is the mark shift: the scale never uses a return before its mark is
published.
- Chat 02's `VT10` is E7, and it is the primary sizing. `EW` is HTE's `equal` sizing under E7.
- `unit_risk`, `VT5` and `VT20` are robustness bindings.
- A variant's primary executable is its `c1` × `equal` binding under E7 (`hte.screen_stages.PRIMARY_BINDING`).

## 3. Contracts and rolls

E8. **Held contract:** the contract with the earliest notice date (the earlier of first notice and last trade)
that is more than **5 weekdays** away (`roll_sessions = 5`) [ETHAN]. Notice dates come from the reviewed instrument
file (03-D2), never from prices.

E9. **Returns:** same-contract settlement changes. The calendar gap between months is never a return. A roll is
the close at which the held month changes. If either roll-day price is missing, the screen stops; nothing is
filled in.

E10. **Missing settlements** on the weekday calendar are zero returns, and the next return spans the gap. More than
5 consecutive missing settlements of a held contract stop the build. Exchange holiday calendars may replace the
weekday calendar if Ethan supplies them [ETHAN].

## 4. Costs and sizing

E11. **Screen costs (vectorised tier; at multiplier 1, the primary cost model, R2):** per row and contract, from the cost model of section 5, evaluated at the
price, ADV (20-day EWMA of volume) and volatility (20-day EWMA of settlement changes) known at the decision:

- linear cost `c = (half-spread + slippage) × tick / |price| + fees / (|price| × point value)`;
- impact `k = coefficient × (vol / |price|) × sqrt(capital / (|price| × point value × ADV))` on `|trade|^1.5`;
- both legs charged on a roll.

E12. **Capital:** a fixed `capital` of [ETHAN: amount and currency], with no compounding. It enters the impact term
and the contract stage's sizing, and it is part of the run identity.

E13. **Contract stage (representatives):** whole contracts sized at the level known at the decision, rounded to
nearest. Fills are adverse to the tick. The participation cap is 10% of ADV per contract per day, and shortfalls are
clipped and recorded. Under the `hold` policy, missing marks keep the last mark. FX is converted at the day's fix
with a conversion cost. It runs through `manhattan.execution_realism.adapter` (`contract_stage.py`) on **every**
stage-3 representative, with no outcome-based subset.

E14. **Cost multipliers per candidate:** `c1 = 1×` and `c2 = 2×` of the model (HTE `COST_MODELS`), registered as
bindings.
- **E11 at multiplier 1 (`c1`) is the primary cost model of every primary executable (R2).**
- `c2` and chat 02's XB- cost levels (`C2`, `C5`, `C10` and `C20` bp) are **robustness bindings**.
- Each XB- cost id names exactly one of them.
- A robustness binding follows its primary executable's stage decision. Its own cost against the cap is recorded
  and decides nothing (chat 01's stages module).

## 5. Cost model and its sources

E15. Fees per contract per side are taken from the recorded schedules in `docs/manhattan/hte/INSTRUMENTS_AND_COSTS_DRAFT.md` section 5 and `reference/cost_sources_draft.json`
(03-D8), with each schedule's date range. Spread and slippage are in ticks, from the cited public estimates, and
the conservative defaults there apply where nothing public exists. The impact coefficient is a scenario value
[ETHAN].

E16. Every cost term carries its `Source` class. Until fees are `published_schedule` and the rest are estimated
with a recorded method, every result is labelled `screening_net`.

## 6. Sensitivity rows (computed and reported, never used to choose)

E17. For every candidate that reaches the contract stage, report each row, in the same run family and counted as
looks:

- lag 2;
- costs × 2;
- costs × 0.5;
- roll 10 weekdays before notice;
- research clock 20:00 New York.

A candidate whose sign flips between rows is flagged. The rows never select a winner.

## 7. Identity, accounting and what may not change

E18. Each of the following is in the run identity:

- every item above;
- the data identity (dataset ids, PIT store hashes, panel hash);
- the engine digest and the numerical environment.

Changing any of them is a new run, counted as another look at the same candidates.

E19. Every variant evaluated is logged (hard rule 6 for night work; the HTE attempt log for runs). Failed and
interrupted evaluations stay in every count.

E20. Nothing in sections 2-5 may be changed after any screen result of the window has been seen, except by a new,
dated version of this document. That version must state the reason and list the runs made under the old one.

## 8. Open items for Ethan before freezing

| item | question |
|---|---|
| E3 | decision clock (17:00 New York proposed) |
| E6 | publication delay per source (03-D1) |
| E8 | roll rule (5 weekdays before notice proposed) |
| E10 | holiday calendars, or weekdays |
| E12 | capital (sets impact and contract rounding) |
| E15 | impact coefficient and spread defaults; accept INSTRUMENTS_AND_COSTS_DRAFT.md section 5 |
| window | first date per instrument; whether 2010-2019 is the screen window |
