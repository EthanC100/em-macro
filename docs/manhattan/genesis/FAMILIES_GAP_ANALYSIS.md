# Genesis families other than G02 and G03: what is missing (N3, 2026-11-29, commit `8d5b1d8`)

## The input problem

The G01–G12 draft that was to be pasted into N3 did not arrive. I searched the repository, the branches and the
owner's other sessions, and found no copy. The only repository record of the original Genesis hypotheses is
`docs/manhattan/ops/genesis_data_readiness.json`. It holds ten families, **F01–F10**, with their data needs and
the decisions left to Claude.

This file works through those ten as recorded, keeping each hypothesis as written there. It does **not** map
F-ids to G-ids. Twelve G families against ten F families means at least two G families have no F counterpart, and any
pairing would be inferred. The coordinator should supply the draft and the crosswalk. The G-column below is left blank
for that reason.

**Naming collision.** `trials.csv` already uses group ids `G01`–`G22`: G01_v1_systematic, G02_gold_event_trades,
G03_fed_decision_model and so on. The Genesis records therefore carry `draft_label: "MANHATTAN-GENESIS-Gnn"`, never a
bare `Gnn`.

## What exists in the compiler today (`manhattan/ops/compiler.py`, blob `8fbafd6921c2`)

| Registry | Contents |
|---|---|
| Universes | `U_SYN6` (synthetic) and `U_FX_H10` (BRL, MXN and ZAR spot from H.10; no carry, no events) |
| Signal kinds | `tsmom`, `xs_momentum`, `reversal`, `carry` (reads `universe.carry`), `calendar` (day of month), `event` (reads `universe.events`, parameter `hold`), `buy_hold` |
| Cost models | `C0`, `C2BP`, `C5BP`, `C10BP`: one uniform rate per executable |
| Sizing | `EW`, `VT10` |
| Capture sources (`ops/data.py`) | `synthetic`, `fred_DEXBZUS`, `fred_DEXMXUS`, `fred_DEXSFUS`. Only `daily_lag` sources can be captured |

Missing for most families:

- a kind that reads a **declared signal series**, cross-sectional or threshold, other than carry (the `carry` slot
  could be reused only by mislabelling);
- futures, options or bond universes, which means wiring `manhattan/marketdata` (asset classes `future`, `fx_spot`,
  `fx_forward`, `bond_cash`, `commodity_spot`, `index`; **no options class**) and `manhattan/execution` into the ops
  compiler;
- capture for non-daily sources.

**Track rules** (`manhattan/tracks.py`, dormant; NT decisions in `docs/manhattan/equities/NON_TECH_TRACK.md`):

- commodities track: commodity futures;
- rates track: **Treasury futures only**;
- cash bonds (NT-4) and bond ETFs (NT-5): no track;
- FX and options: no track and no instrument kind.

Licensed data (Norgate, Databento) stays out of this repository (CLAUDE.md rule 7), and em-macro-data access for
builds is ETHAN_ACTIONS item 20.

## Per family

Every row is a hypothesis of the readiness inventory, unchanged. **Fillable now** lists the schema fields that can be
filled responsibly without the original text or an owner decision. Everything else waits.

| F-id (G-id: blank) | Hypothesis as recorded | Track / instrument | Fillable now | Minimum missing data contracts | Compiler support missing | Owner decisions |
|---|---|---|---|---|---|---|
| F01 | CFTC positioning; "confirm post-volatility-scaling neutrality and real-time CFTC availability rules" | futures; commodities track if commodity roots, otherwise financial futures have no track | `channel: adaptive`, exposure record, `mechanism_class: flow` (positioning pressure) | CFTC report series chosen (legacy, disaggregated or TFF), first-release history with publication timestamps (Tuesday positions released Friday; shutdown delays as per-vintage `release_dates`), contract-to-market mapping; futures reference data and settlements (licensed) | declared-series kind; futures universe; vol-scaled neutrality check | data licence and access (items 8, 20); futures roots (NT-6); core factors for futures (item 10) |
| F02 | Index roll; "specify index-specific contract-pair mapping and calendar versions" | commodity futures (commodities track) | `channel`, exposure record, `mechanism_class: flow` | the roll calendar of each index by version (administrators' methodology documents with effective dates), contract-pair mapping, contract-level settlements (licensed) | `calendar`-like kind on **business days of the index roll window** (day-of-month cannot express it); futures universe with contract-level legs | which indices; licence; roots (NT-6) |
| F03 | Auction cycle; "specify deliverable-basket mapping and overlapping-auction handling" | Treasury futures (rates track) if traded through futures; cash bonds have no track (NT-4) | `channel`, exposure record, `mechanism_class: structural` or `flow`, depending on the original text | auction announcement and result timestamps (Treasury, or other DMOs by sovereign), deliverable baskets, conversion factors, CTD by date | event universe (the same gap as G03 item 3); an auction-calendar capture adapter (the same pattern as the G03 schema) | sovereign universe; instrument choice (futures versus cash, NT-4) |
| F04 | Month-end FX hedging; "specify quote convention and approved exposure proxy with its limitations" | FX (no track) | `channel`, exposure record, quote convention (as in G02: 1/rate, positive = long local currency) | an **exposure proxy** with publication history (for example month-to-date equity or bond returns of the relevant markets, which are market data, or published hedge-ratio surveys); FX reference prices at fix times | declared-series kind (a signal whose sign depends on the proxy); `U_FX_H10` instruments could be reused | approval of the proxy and its limitations; cost and sizing; track membership (C4 of the G02 packet) |
| F05 | Duration supply; "confirm retained universe after dropping the underpowered cross-country variant" | Treasury futures (rates) or cash bonds (no track) | `channel`, exposure record, `mechanism_class: risk_premium` | issuance and duration-supply histories with vintages (DMO quarterly refunding and issuance calendars), bond identifiers and prices | declared-series kind on a low-frequency series; rates universe | retained universe (the original text says the cross-country variant was dropped); NT-4 |
| F06 | Terms of trade and the real exchange rate; "Claude must settle the change-signal/model inconsistency and theoretical model choice" | FX (no track) | `channel`, exposure record | terms-of-trade inputs with first-release vintages (commodity export weights, import prices); real exchange rate inputs (CPI vintages) | declared-series kind; monthly signals with `period_end` sources and per-vintage availability (`ops/data.py` cannot capture them) | **author decision blocked:** the inconsistency between a change signal and a level model has to be settled against the original text, which N3 does not have |
| F07 | Options variance premium around events; "specify variance-premium covariance sign and exact straddle-P&L interpretation" | options: **no instrument kind, no marketdata asset class** | `channel`, exposure record | option contracts, quotes or settlements, expiries, event calendars (the G03 schema can be reused) | options asset class, option execution and accounting (none exists) | data licence; whether options get a track |
| F08 | Fiscal news and EM rates; "specify treatment of common EM and US-rate confounding" | EM local bonds: cash bonds have no track (NT-4); US Treasury futures (rates) | `channel`, exposure record | fiscal and macro first releases with vintages, EM and US rate instruments and prices | declared-series kind; cash-bond accounting in the ops compiler; a hedge leg | NT-4; data sources |
| F09 | Commodity processing margins (crush); "specify contract-unit mathematics and approved crush-spread ratios" | commodity futures (commodities track) | `channel`, exposure record, `mechanism_class: structural` | contract units and multipliers by root, input and output settlement prices (licensed), approved spread ratios | a multi-leg spread kind with unit conversion (`manhattan/execution/units.py` exists but is not wired) | approved ratios; licence; roots (NT-6) |
| F10 | Announcement risk premium in bonds; "specify explicit covariance assumption determining the bond-premium direction" | Treasury futures (rates) | `channel`, exposure record, `mechanism_class: risk_premium` | announcement calendars with release times and revisions (the G03 schema generalises from meetings to data releases), bond futures settlements and timing metadata | event universe on futures; the G03 adapter section 5 items | licence; roots; the covariance assumption is the author's, against the original text |

## Overlaps and shared inputs (findings only; no counting policy)

These are reported for NT-8/D-1. Whether an overlap merges, splits or discounts anything is **not decided here**, and
no numerical rule is proposed.

1. **G02 and F04: same mechanism family.** Both rest on month-end FX hedging and dollar flows, and both would trade
   `U_FX_H10` currencies. G02 is unconditional and calendar-only; F04 conditions on an exposure proxy. If the draft maps
   F04 to a G family, the two share both mechanism and instruments.
2. **G03, F10 and F07: shared event-calendar input.** All three need scheduled-event calendars with publication
   vintages. G03 and F10 may share the announcement-premium mechanism, on FX and bonds respectively. F07 prices the
   same events through options.
3. **F03 and F05: sovereign supply.** Both draw on DMO issuance and auction data and on the duration-supply channel.
4. **F01, F02 and F09: futures reference data.** All share contract specifications, rolls and licensed settlements.
   F01 and F02 are both positioning or flow pressure in futures.
5. **F06, F04 and G02: the same three or more FX instruments.** Their returns share the USD factor.
6. **F06 and F08: shared vintage infrastructure.** Both need macro first-release vintages for the same countries.

## Counts

| | Families | Hypotheses | Variants | Executable configurations (one per variant under its primary binding) |
|---|---|---|---|---|
| G02 (draft records) | 1 | 1 | 3 | 3, once A1 and A2 are set; none exist for a real binding today |
| G03 (skeleton) | 1 | 1 | = number of `hold` values from the draft | the same as variants; cannot compile today |
| F01–F10 / G01, G04–G12 | 0 drafted | 0 | 0 | 0 |

The compatibility fixture compiled 8 bindings × 3 = 24 fixture executables. These are **not** configurations of any
proposal and are not counted.

## Readiness inventory

`manhattan/ops/readiness.py` validates exactly ten families with ids `F01`–`F10`. A twelve-family G-list cannot be
recorded there without a new schema version. That is an engineering change, and it waits on the owner's crosswalk.
