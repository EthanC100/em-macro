# The weekly e-process step: a review (worker chat 04)

Written 2026-12-22 for the master chat. The object is chat 03's `manhattan/ops/eprocess_step.py`, its rehearsal
test and the unapplied runner patch `docs/manhattan/ops/drafts/runner-eprocess-step.patch`, on
`claude/m03-data-fills` at `e8c4f27` (the branch tip `1e2bfed` contains it). I edited nothing on chat 03's branch.
Synthetic returns only.

Tests: `tests/test_manhattan_ops_eprocess_step_review.py` skips here, where the step is absent. Run against
`e8c4f27`, it gives **4 strict xfails**, each confirmed with `--runxfail` to fail for the reason stated.
Chat 03's own tests pass (16), and the patch applies cleanly (`git apply --check`).

## Findings

| # | severity | where | finding | failure scenario (measured) | fix | test |
|---|---|---|---|---|---|---|
| E1 | **high** | `eprocess_step.py:37-47` (`_days_and_net`) with `eprocess_record.component_weeks` (VR window) | **One union calendar for every executable stops families from betting.** The step puts all executables of all freezes on one day list, so any day another executable traded becomes a NaN day in this one's series. C9's fail-closed VR rule takes the 252 *positions* before the week and requires all of them finite, so one foreign trading day in the window means no bet. Executables on different calendars (futures exchanges, H.10 FX, a family's members on different exchanges) make this the normal case. Within a family, `family_components` also averages members with `np.mean`, so one member's closed day is a NaN for the whole component. | Family A alone: bets, wealth about 486 by 2029. **The same family with a second family whose exchange trades on 1 day in 37 that A's does not: never bets, wealth 1.0 in every week.** Validity is untouched; the forward test's power is silently gone, and adding any later batch changes earlier families' records. | Run each family on **its own members' calendar** (or each executable on its own), never the union. Take the VR window as the last 252 **recorded** standardised days, as C9 states ("fewer than 252 recorded days"). Average members with `nanmean` over the days they trade, with the gap rule of §6.6 for a member's missing day. Set `s_w` from the recorded days of the week. | `test_another_calendar_does_not_change_a_familys_weeks` |
| E2 | **high** | `eprocess_step.py:58-73` (recomputing everything nightly), `:71` (`have`) | **A late value rewrites a due week, silently.** Each night recomputes every week from the series in memory. A day missing when its week fell due, and captured later, is recomputed into that past week. The written record keeps the old week (`have` skips its key), but the state every later week and e-LOND step builds on is the new one. 3.1 §6.6 (revisions after the lag never rewrite the process) is broken. And because `have` skips the key, the "conflict, never an overwrite" the docstring promises is never recorded. | A forward day missing on night 1 (its week due) and captured on night 2: the recomputed week's wealth differs from the written one, and the next weeks' records continue from the recomputed path. `verify_weeks` would then fail at evaluation, or pass only on recomputed values that were never what was due. | Every value carries its first-seen date. A value first seen after its week's due date enters the **next due week** as a gap return (§6.6), never its own past week. Compare each due key's recomputed `payload_sha256` with the stored one and write a conflict and a health flag when they differ, rather than skipping. | `test_a_late_value_never_rewrites_a_due_week` |
| E3 | medium | `eprocess_record.py` `family_components` (`net[m["executable"]]`), called by the patch after the observations are written | **A member with no series tonight crashes the night.** A source failure for one executable means no `series` entry, and the step raises `KeyError` after the observation write, so the health record is not written. | One market's source fails, the nightly job errors, and the run's health is lost for every family. | Treat a missing member as a missing day (NaN) for tonight. Count it in the health record. | `test_a_member_without_a_series_tonight_is_missing_not_a_crash` |
| E4 | medium | the patch's `NEEDS (open)` comment; `eprocess_step.weekly_intents` | **Records are written before the start-up window exists.** With the patch as is, `series` holds only the forward window. The VR window cannot fill for the first 252 forward days (fail-closed: no bet), and those weeks are written as sealed, append-only records. When the start-up window is added later, the recomputation differs from what is stored (E2). | A year of no-bet weeks fixed in the ledger for every first-batch family, and the e-LOND path then rests on records the protocol (C9: start-up state from sealed captures) did not intend. | Refuse to write any e-process record for a family until `series` covers its freeze record's start-up days (`startup_days` ≥ 252 per member, or its declared burn-in). Apply the patch only together with the access-rules change for the start-up window (N1). | `test_no_records_are_written_without_the_start_up_window` |
| E5 | low | `eprocess_step.freezes_from` | Batches are sorted by their id as a string: `AB-10` sorts before `AB-9`. The γ positions live in each freeze record, so no number moves. But "enrolment order across batches" is not what the sort gives, and anything that later derives `prior_enrolled` from this order would be wrong. | – | Sort by freeze time (then batch number as an integer), or carry `j_first` and sort by it. | – |

## Checked and holding

- **Due weeks:** a week enters when its last trading day + 7 calendar days ≤ `asof` (§6.6's lag). Short and holiday
  ISO weeks are handled by the recorder's `√days` scale (R13, checked earlier).
- **Replay of an unchanged night:** the same series gives the same sealed bytes, and a replayed night appends
  nothing (chat 03's rehearsal).
- **e-LOND across freezes:** `elond_path` now runs on one calendar-week clock over every freeze. Each family is
  enrolled from its first test week, `R(t−)` counts every rejection, γ comes from each freeze record's equal split
  of its global positions, and `N_F = 300` is fixed.
- **Sealing:** every record is sealed and padded to 4 KiB. An unsealed write is refused outside an explicit
  rehearsal. Public digests are HMACs under the pepper. The runner never opens a sealed value.
- **The health record:** weeks due, weeks pending and e-LOND steps due. These are counts of calendar weeks and
  families, independent of any outcome.
- **The patch** applies cleanly to `runner.py` and `blinding.py`, and adds only the three counters to the health
  schema.
- **3.1 and v4.0:** start-up days feed only the scale, the VR window and the hedge (C9 rule 2); the first test week
  is derived from the freeze (R2); the burn-in fallback applies only to a member with fewer than 252 recorded
  start-up days (C9 rule 4); the freeze-order rule refuses a freeze without frozen core factors unless it is
  explicitly unhedged for life.

## Routing

E1 and E2 should be fixed before the patch is applied: each changes what is written into an append-only ledger.
E3 and E4 should be fixed with the patch, E5 at any time.
