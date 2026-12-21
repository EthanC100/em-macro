# DRAFT: outcome-blind collection rules for judgement-based record sources

**Status: a draft for Ethan; not in force.** Worker 03 wrote it at chat 02's request (batch 4, PR #122 at `2cd6f13`).
It covers the record sources whose events a person must find and classify: `export_bans`, `mine_disruptions`, and
the `unscheduled_cb_moves` flag. The event table that stores them is `manhattan/ops/vintages.py`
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
| collectors | two independent Claude Code sessions. Neither has price data or price searches (R3), and each keeps its query log. A third session reconciles by rule text only (R6). Ethan may replace any of them with a person. Collection itself is a later task and has not started |
