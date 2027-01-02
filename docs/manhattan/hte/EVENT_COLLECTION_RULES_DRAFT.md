# DRAFT: outcome-blind collection rules for judgement-based record sources

**Status: a draft for Ethan; not in force.** Worker 03 wrote it at chat 02's request (batch 4, PR #122 at `2cd6f13`).
It covers the record sources whose events a person must find and classify: `export_bans`, `mine_disruptions`, and
the `unscheduled_cb_moves` flag, plus the batch 5-6 event types (section below). The event table that stores them is `manhattan/ops/vintages.py`
(`canonical_event`, source `commodity_policy_events` and `cb_decisions`).

**Rule version 1 (03-D20), 21 December 2026.** The former [ETHAN] items now carry concrete defaults: decided by master under delegation; Ethan may revise before freeze.
They were chosen from public definitions and volume tables only, without looking at any price, return or market
reaction. Every source was retrieved or checked on 21 December 2026. Where a threshold is a round number with no
published source behind it, the text says so.

## Why a rule is needed

A list of "important" export bans or mine strikes compiled by someone who has seen prices is selected on outcomes:
the events that moved markets are remembered, and the ones that did not are forgotten. A family tested on such a list
measures the selection, not the mechanism. The list must be defined before collection, applied mechanically, and
complete for its stated universe whatever the market did.

## Rules (all three sources)

R1. **Universe fixed in advance.** The list of eligible actors and the threshold are written here before collection
starts, with dated public reference figures for each threshold, and are never revised after collection has begun.
A revision is a new rule version, and both versions are kept.

R2. **Sources fixed in advance.** Only the primary sources named below are searched, and every one of them is
searched for every month of the window. Secondary reports (news wires) may point to a primary statement but are
never the record.

R3. **Blind collection.** The collector does not look at prices, returns or charts of the affected markets while
collecting. The collection log records the collector, the dates searched and the queries used.

R4. **Event date = first public statement.** The event's `announced` timestamp is the earliest public statement by
the actor (decree, ministry release, company filing). The `event_date` is the effective date. An event first
recorded after the fact is captured with its first-seen time and is `reconstructed` (the event table does this).

R5. **Inclusion is mechanical.** An event is in the list if and only if it meets the definition and the threshold.
There is no "significance" judgement. Ambiguous cases follow the tie-break rules below and are listed with the rule
applied.

R6. **Two collectors, then reconciliation.** Two people (or one person and one independent session) collect
independently. Disagreements are resolved by the rule text alone, and each resolution is recorded.

R7. **Everything is kept.** Candidates that were found and excluded are recorded with the reason, so the exclusion
rate is auditable.

## export_bans

- **Definition:** a government measure that does one of these to exports of wheat, corn, soybeans, rice or
  vegetable oils (palm, soybean, sunflower, rapeseed):
  - prohibits them;
  - sets a quantitative cap or quota on them;
  - suspends export licences for them;
  - sets an export duty of **at least 20% ad valorem** on them.
- **Export duties** (decided by master under delegation; Ethan may revise before freeze):
  - A new duty counts. So does an increase that takes the rate to 20% or more.
  - A specific (per-tonne) or formula duty is included and tagged `duty_specific`, because its ad valorem rate
    depends on the price. A family can then test with or without these.
  - 20% is a round, conservative threshold chosen before collection. No published table sets it. The OECD inventory
    of export restrictions on staple crops and FAO's FAPDA classification (export taxes as trade-oriented tax
    measures) count any export tax as a restriction:
    - https://www.oecd.org/en/publications/oecd-inventory-of-export-restrictions-on-staple-crops_3280c871-en/full-report.html
    - https://www.fao.org/fileadmin/templates/fapda/docs/FAPDA_policy_classification_final.pdf
- **Actors** (decided by master under delegation; Ethan may revise before freeze):
  - **Threshold.** A country is an actor if its average share of world exports of that commodity is **at least 5%**
    over the five marketing years that ended before the calendar year of the event.
  - **Table.** The shares come from the USDA FAS Production, Supply and Distribution database (PSD Online,
    https://apps.fas.usda.gov/psdonline/app/index.html; commodities Wheat, Corn, Soybeans, Rice Milled, Oil Palm,
    Oil Soybean, Oil Sunflowerseed, Oil Rapeseed; attribute Exports). It is downloaded once before collection starts.
  - **Recording.** The collection log records the download date and the file's SHA-256. The actor list is computed
    from that file, then fixed. It is never recomputed from later PSD revisions.
  - The table holds export volumes only. No price enters the actor list.
- **Sources:**
  - Each actor's official gazette or ministry releases. These are the record.
  - Two indexes, used only to find primary statements:
    - the WTO Trade Monitoring Database (https://tmdb.wto.org/), which covers measures since October 2008;
    - FAO FAPDA (https://www.fao.org/in-action/fapda/en/). Its coverage of 2010–2019 is checked on first use, and
      the check is written in the log.
  - The IFPRI Food and Fertilizer Export Restrictions Tracker begins with the 2020–2022 episodes. It is outside the
    2010–2019 window, so it is not used. (An earlier version of this draft said "2008 and later"; that was wrong.)
  - A measure found in an index without a primary statement is recorded as excluded, with the reason
    "no primary statement" (R7).
- **Tie-breaks:**
  - an extension or modification of an existing measure is a new event only if it tightens the cap or raises the
    duty;
  - a lifting is a separate event type (`export_ban_lifted`).

## mine_disruptions

- **Definition:** an announced strike, force majeure, or unplanned stoppage of **at least 7 days** at a listed copper
  mine (decided by master under delegation; Ethan may revise before freeze).
  - The length is the one stated or implied in the operator's first statement (R4).
  - A stoppage with no stated length is included if a later statement by the operator or a regulator shows it lasted
    7 days or more. The event date stays the first statement.
  - Seven days is a round, conservative threshold chosen before collection. It is long enough to exclude routine
    maintenance, and no published table sets it.
- **Mine list** (decided by master under delegation; Ethan may revise before freeze):
  - **Rule.** For calendar year Y, a mine is listed if its copper production in year Y−2 was at least 1% of world
    copper mine production in Y−2. Both figures were published before Y began, so the list is fixed before the
    year it is used in.
  - **Mine production:** the operator's annual report for Y−2 (contained or payable copper, as reported).
  - **World production:** the USGS Mineral Commodity Summaries copper chapter for Y−1, which reports Y−2. The URL
    pattern is https://pubs.usgs.gov/periodicals/mcsYYYY/mcsYYYY-copper.pdf (for example
    https://pubs.usgs.gov/periodicals/mcs2020/mcs2020-copper.pdf, dated 7 February 2020). For editions with another
    path, the Minerals Yearbook copper chapter (https://pubs.usgs.gov/myb/vol1/2019/myb1-2019-copper.pdf) is used.
  - Each year's list is written down with its two figures before any event of that year is collected.
  - The list uses only production volumes. No price enters it.
- **Sources:** the operators' stock-exchange filings and press releases; regulator or ministry statements.
- **Tie-breaks:**
  - the event starts at the operator's first statement, and a later confirmation does not move it;
  - a stoppage shorter than the threshold that was announced as longer counts, because the announcement is the
    event.

## Batch 5-6 event types (rule version 1, 21 December 2026)

Every default below is decided by master under delegation; Ethan may revise before freeze. They were chosen from public definitions only, with no price reaction looked at. All
are stored in `commodity_policy_events`, apart from landfalls (`nhc_events`). R1-R7 apply to each, and so does the
rule that a candidate found and excluded is kept, with its reason. Source URLs below were not fetched in this session: the
first collector checks each one and logs the check.

### lng_train_start (`lng_train_starts`)

- **Universe:** every US LNG export liquefaction train listed in the EIA's US liquefaction capacity table
  (https://www.eia.gov/naturalgas/U.S.liquefactioncapacity.xlsx), as downloaded once before collection. The
  download date and SHA-256 go in the log.
- **Event:** the operator's first public statement (press release or SEC filing) of either:
  - first LNG production or first cargo from the train;
  - substantial completion or commercial operation of the train.

  Both are recorded as separate subtypes, `first_cargo` and `commercial_operation`, with no choice between them.
- **Sources:** operators' SEC filings (EDGAR 8-K) and press releases; FERC and DOE/FECM notices as an index only.

### landfall (`hurricane_landfalls`)

- **Universe:** Atlantic hurricanes whose centre crosses the US Gulf coast between Corpus Christi, Texas
  (97.4°W) and Mobile, Alabama (88.0°W).
- **Event:** a landfall at category 1 or above (Saffir-Simpson), as stated in the NHC public advisory or tropical
  cyclone update that first reports it. That advisory's issue time is `announced`.
- **Not used:** later reanalysis (Tropical Cyclone Reports, HURDAT2) changes neither the category nor the time.
- **Sources:** the NHC advisory archive (https://www.nhc.noaa.gov/archive/).
- **Rule v2 (automated, `ops.calendar_adapters.nhc_landfalls`, 22 Dec 2026):** the Tropical Cyclone Update that
  first reports a landfall is not in NHC's archive. The record is therefore the first public advisory whose headline
  reports a landfall as having happened ("MAKES/MADE LANDFALL", not a forecast clause), with its centre between
  97.4°W and 88.0°W. Its category is the one the advisory states ("AS A CATEGORY n"); otherwise it is the
  Saffir-Simpson category of the maximum sustained wind in the last advisory issued before it. Category 1+ only.
  `announced` is the advisory's issue date.

### import_duty_change (`india_gold_duty`)

- **Universe:** India's effective import duty on gold bars: basic customs duty plus any surcharge, cess or agriculture
  infrastructure and development cess that applies to gold.
- **Event:** every change in the effective rate, with no threshold. The change is in percentage points.
  - `announced` is the Union Budget speech or the CBIC customs notification, whichever is first public.
  - `event_date` is the effective date.
  - Tariff-value (base price) notifications are not duty changes.
- **Sources:** CBIC customs notifications (https://www.cbic.gov.in, Customs, Notifications, Tariff); Union Budget
  documents (https://www.indiabudget.gov.in).

### farmgate_price (`ci_farmgate`)

- **Universe:** the official minimum farmgate cocoa price in Côte d'Ivoire, for the main crop (October) and the mid
  crop (April).
- **Event:** every official announcement by the Conseil du Café-Cacao or the government, unchanged prices included.
  An unchanged price is recorded with a change of 0, so the list does not depend on the size of the change.
- **Sources:** Conseil du Café-Cacao communiqués (https://www.conseilcafecacao.ci); government communiqués.

### production_target (`opec_quota_change`)

- **Universe:** the OPEC (from December 2016, OPEC+) aggregate production target, as stated in the communiqué of each
  Ordinary or Extraordinary OPEC Conference and of each OPEC and non-OPEC Ministerial Meeting.
- **Event:** every meeting with a communiqué, with the change in the aggregate target in thousand barrels per day.
  - A meeting that keeps the target is recorded with 0.
  - Voluntary cuts announced by single countries outside a communiqué are a separate subtype,
    `voluntary_country`.
- **Sources:** OPEC press releases (https://www.opec.org/opec_web/en/press_room/), which are the record. News wires
  only point to them.

### tariff (`tariff_events`)

- **Universe:** tariff measures that cover US-origin soybeans (HS 1201):
  - Actors are importing countries with at least 5% of world soybean imports. This is the export-ban actor rule
    applied to imports: USDA PSD Online, Soybeans, attribute Imports, five-year average, one dated download.
  - The United States is also an actor, for measures that prompt retaliation. A US measure is recorded only if an
    actor's official retaliation list that names HS 1201 cites it.
- **Event:** each official announcement that imposes, raises, suspends, exempts or removes such a tariff.
  - `announced` is the first official publication: a gazette, a ministry release, or the Customs Tariff Commission of
    the State Council (China).
  - `event_date` is the effective date.
- **Sources:** MOFCOM and the Customs Tariff Commission of the State Council (China); USTR press releases and Federal
  Register notices (US); the WTO Trade Monitoring Database as an index only.

## Attributes each event row carries (the serving contract)

Chat 02's `event_window` and event-series families read events by name: `event:<source>:<type>[:<attribute>]@<key>=<value>`
(`ops.source_catalogue.event_window_name` and `panel_name`). So every collected row carries these attributes:

| source / type | filter attribute | value attribute | notes |
|---|---|---|---|
| `agency_ratings` / `rating_action` | `country` (ISO 3166-1 alpha-2) | `direction`: +1 upgrade, -1 downgrade (long-term foreign-currency sovereign rating; outlook changes are not actions) | `agency` and `from`/`to` ratings recorded too |
| `agency_ratings` / `upgrade_to_ig` | `country` | none (value 1) | the first agency move to investment grade |
| `issuance_events` / `eurobond_pricing` | `country` | none | the pricing date of a sovereign USD or EUR benchmark bond |
| `commodity_policy_events` / `export_ban` | `commodity` (wheat, corn, soybeans, rice, vegetable_oils) | none | `country` (actor) and `duty_specific` where applicable |
| `commodity_policy_events` / `mine_disruption` | `commodity` (copper) | none | `mine` and stated `days` |
| `commodity_policy_events` / `tariff` | `commodity` (soybeans) | `direction`: +1 imposed or raised, -1 suspended, exempted or removed | `country` (actor) |
| `commodity_policy_events` / `lng_train_start` | none | none | `terminal`, `train`, `subtype` (first_cargo or commercial_operation) |
| `nhc_events` / `landfall` | none | `category` (1-5, as first advised) | |
| `unscheduled_cb_moves` / `move` | `bank` | `direction`: +1 hike, -1 cut, 0 unchanged | derived from `cb_decisions` (`ops.vintages.with_unscheduled`), never collected |

## unscheduled_cb_moves (a flag, not a collection)

Policy-rate decisions already come from `cb_decisions`. A decision is **unscheduled** if its date is not on the
central bank's meeting calendar as published before the decision (`cb_meeting_dates`, which the event table holds
with its announcement dates). The flag is therefore computed, not collected: no judgement is involved.

## Defaults in force for rule version 1 (03-D20)

All defaults below are decided by master under delegation; Ethan may revise before freeze. They were chosen without looking at any price reaction.

| item | default |
|---|---|
| export duty threshold | 20% ad valorem; specific and formula duties included, tagged `duty_specific` |
| export share threshold and table | at least 5% of world exports, five-year average, USDA PSD Online downloaded once (date and SHA-256 logged) |
| trackers | the WTO TMDB and FAO FAPDA as indexes only; a primary statement is the record; IFPRI's tracker is outside the window |
| mine stoppage length and list | at least 7 days; mines at 1% or more of USGS world production in Y−2, from operator reports |
| batch 5-6 event types | LNG train starts (EIA table universe, operator statements), Gulf landfalls (first NHC advisory, category 1+), India gold duty (every change), Côte d'Ivoire farmgate (every announcement), OPEC targets (every communiqué, 0 when unchanged), soybean tariffs (actors with at least 5% of imports, plus US measures cited by them) |
| collectors | two independent Claude Code sessions. Neither has price data or price searches (R3), and each keeps its query log. A third session reconciles by rule text only (R6). Ethan may replace any of them with a person. Collection itself is a later task and has not started |
