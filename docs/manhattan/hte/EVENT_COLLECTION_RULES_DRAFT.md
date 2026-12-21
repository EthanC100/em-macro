# DRAFT: outcome-blind collection rules for judgement-based record sources

**Status: a draft for Ethan; not in force.** Worker 03 wrote it at chat 02's request (batch 4, PR #122 at `2cd6f13`).
It covers the record sources whose events a person must find and classify: `export_bans`, `mine_disruptions`, and
the `unscheduled_cb_moves` flag. The event table that stores them is `manhattan/ops/vintages.py`
(`canonical_event`, source `commodity_policy_events` and `cb_decisions`). Items marked **[ETHAN]** are choices this
draft does not make.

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

- **Definition:** a government measure that prohibits, or sets a quantitative cap on, exports of wheat, corn,
  soybeans, rice or vegetable oils, including licensing suspensions and export duties above **[ETHAN: e.g. 20%]**.
- **Actors:** countries whose average share of world exports of that commodity over the five years before the
  event is at least **[ETHAN: e.g. 5%]**. The shares come from a dated public table, e.g. the USDA PSD or FAO
  database as downloaded on a stated date **[ETHAN: which table]**.
- **Sources:** each actor's official gazette or ministry releases; the WTO notifications database; the IFPRI Food
  Export Restrictions Tracker for 2008 and later (**[ETHAN]**: whether a tracker may serve as an index to primary
  statements).
- **Tie-breaks:**
  - an extension or modification of an existing measure is a new event only if it tightens the cap;
  - a lifting is a separate event type (`export_ban_lifted`).

## mine_disruptions

- **Definition:** an announced strike, force majeure, or unplanned stoppage of at least **[ETHAN: e.g. 7]** days at a
  copper mine whose annual output is at least 1% of world mine production.
- **Mine list:** the mines above 1% of world output, from a dated public source **[ETHAN: e.g. USGS Mineral
  Commodity Summaries, ICSG directory]**, fixed per calendar year from the prior year's figures.
- **Sources:** the operators' stock-exchange filings and press releases; regulator or ministry statements.
- **Tie-breaks:**
  - the event starts at the operator's first statement, and a later confirmation does not move it;
  - a stoppage shorter than the threshold that was announced as longer counts, because the announcement is the
    event.

## unscheduled_cb_moves (a flag, not a collection)

Policy-rate decisions already come from `cb_decisions`. A decision is **unscheduled** if its date is not on the
central bank's meeting calendar as published before the decision (`cb_meeting_dates`, which the event table holds
with its announcement dates). The flag is therefore computed, not collected: no judgement is involved.

## Open items for Ethan

| item | question |
|---|---|
| export duty threshold | which ad valorem duty counts as a restriction |
| export share threshold and table | the share and the dated table that fixes the actors |
| trackers | whether IFPRI/WTO databases may serve as an index to primary statements |
| mine stoppage length and list | the minimum duration and the dated mine list |
| collectors | who collects, and whether an independent session may be the second collector |
