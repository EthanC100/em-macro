# Chat 04: review of chat 03's freeze night (U8) and the CO → B keying

Reviewer: chat 04 (scoring model), on master's request of 22 December 2026. The review covers chat 03's
claude/m03-data-fills at 0a80e01 (keying) and aa0405cc:
- U8 `manhattan/ops/eprocess_freeze.py`;
- CO → B for every kind;
- the K3 rule;
- `scripts/manhattan_coverage_table.py`.

Tests:
- `tests/test_manhattan_catalogue_keying_review.py`: A1, now plain regression tests;
- `tests/test_manhattan_freeze_night_review.py`: U8-1..U8-7, strict xfails.

Both skip on this branch and run on 03's. Each xfail was checked with `--runxfail` on aa0405cc: 9 of 9 fail, each
for its stated reason. 03's own tests pass there: `test_manhattan_ops_eprocess_freeze.py`, `..._coverage_table.py`
and `..._rate_diff_2y.py`, 17 passed.

| # | severity | finding | state at aa0405cc |
|---|---|---|---|
| A1 | medium | CO → B reached only the panel `root`; series names and event filters kept CO | **fixed** |
| A2 | medium, pre-existing | nothing writes `cot_disagg:<pos>:<root>`; ICE Brent may not be in CFTC's report | open (no test) |
| U8-1 | medium | API shape matches 01's post-restore spec (5a7003a2); an empty regression set writes a hedged freeze with 0 rows | open, strict xfail |
| U8-2 | medium | one hedge window for the batch, on the union calendar, not each family's | open, strict xfail |
| U8-3 | medium | `startup_reconstructed_days` is always 0 | open, strict xfail |
| U8-4 | low | two refusals are `ValueError`, not `FreezeError` | open, strict xfail |
| U8-5 | low | a registration without a UTC time is anchored by its first 10 characters | open, strict xfail |
| U8-6 | low | coverage table reports served intermediates as unserved `unknown_key` | open, strict xfail |
| U8-7 | low | coverage table calls `rate_diff_2y` latest-only | open, strict xfail |
| K3 | | `rba_2y_hist` at month end + 10 sessions, never sooner than 12 days | **ok** |

## Part 1: CO → B, per-namespace keying (0a80e01)

What 0a80e01 adds: `INSTRUMENT_KEYED`, `ENTITY_KEYED`, `ROOT_ALIASES = {"CO": "B"}`, `keying(key)`, and a
`panel_name` wrapper that replaces `out["root"]` when the namespace is instrument-keyed.

Correct:
- Entity-keyed namespaces keep CO as Colombia (`current_account:CO`, `cpi_yoy:CO`, `rate_diff_2y:CO`, ...).
- An instrument-keyed panel answer maps CO to B and keeps chat 02's name in `root_alias`
  (`norgate_cumret:downbeta:CO`, `norgate_cumret:inflbeta:CO`).
- Unserved CO refs (`norgate_cumret:CO`, `ret5:CO`, ...) answer exactly as their CL and B twins do.

### A1 (medium; fixed at aa0405cc): the alias reaches the panel `root` field only, not every kind

Over the 1,462 refs of `tests/data/chat02_refs_601d746.json`, the alias fires on 2 (the two panel answers above).
The wrapper changes `root`; series and event answers carry their root inside `name`, which it never touches:

| ref | answer at 0a80e01 | its B twin |
|---|---|---|
| `cot_disagg:mm:CO` | series `cot_disagg:mm:CO` | series `cot_disagg:mm:B` |
| `cot_disagg:pm:CO` | series `cot_disagg:pm:CO` | series `cot_disagg:pm:B` |
| `cme_margin_changes:CO` (latent: 02 declares none today) | event `...pct_change@root=CO` | `...@root=B` |

Chat 02 declares both the CO and the B refs for `cot_disagg` (mm and pm), so ICE Brent positioning is served under
two names. The capture contract (source_catalogue: "a captured series ... is emitted under its reference") would write
one of them. The families on the other name then read an empty series: it is never a wrong value, but it is a silent
loss, and the NA/1 near-alias check cannot see that the two are one market, because one of them never fills.
Event filters on `@root=CO` would match no margin event, since the margin source keys by exchange root.

**Fixed at aa0405cc.** For instrument-keyed namespaces only, `panel_name` now rewrites the last sub-key before
`_panel_name` runs: `cot_disagg:mm:CO` → series `cot_disagg:mm:B`, and the event filter becomes `@root=B`.
`root_alias = CO` stays on the answer, and entity-keyed CO is still Colombia. The two A1 tests were strict xfails at
0a80e01; they passed (XPASS) at aa0405cc and are now plain regression tests.

### A2 (medium, pre-existing; observation, no test): nothing writes `cot_disagg:<pos>:<root>` names

`cftc_disagg` and `cftc_tff` have an empty `series_map`, so the `cftc_cot` parser emits raw
`"<CFTC_Contract_Market_Code>:<column>"` names (`vintages._name`). No adapter maps a contract code and column to
`cot_disagg:mm:<root>`, so the catalogue's `sources: ['cftc_disagg']` for those names has no writer yet. This is
where the root naming (CO or B) will be fixed. It needs a code→root table and position columns
(mm = `M_Money_Positions_Long_All` − `..._Short_All`, pm = producer/merchant, per chat 02's definitions).

**To verify, source needed:** to my knowledge, the CFTC disaggregated report does **not** cover ICE Futures Europe
Brent. ICE publishes its own Commitments of Traders for Brent. The CFTC "Brent last day" contract is the NYMEX
financial Brent (code 06765T), a different contract. If that holds, `cot_disagg:*:B` either needs ICE's COT as a
second source or must be marked unserved. It should not silently map to NYMEX Brent.

## Part 2: U8 freeze night (aa0405cc)

Checked and correct:
- **C9 flag.** Refused while `startup_state.ENABLED` is off, before anything is computed.
- **Sealed start-up.** Each member's state is `state_of(dates, net, freeze_day)`: its last 756 valued sessions
  strictly before the freeze day, rounded and sealed. `matches_freeze` holds on a later night (03's test).
- **H3.** The anchor is refused for a missing or non-witnessed registration, or when the witnessed days differ.
- **H1b.** `config_problems` runs before any computation and names the members.
- **Freeze order.** Refused without either a core-factor record or `unhedged_for_life`. A short start-up (<252)
  sets `burn_in` through `freeze_record`.
- **Complete rows.** `factors_slot` refuses a window with fewer than 252 complete rows.

### U8-1 (medium; revised against chat 01's post-restore API): an empty regression set fails open

At first this was reported against c7046542, which has no `regression_set` and a 2-tuple `hedge_matrix`. Master
then confirmed chat 01's API at its local 5a7003a2, to be pushed after #123 merges:
- `regression_set(series, names, days, min_rows=252) -> (use, rows)`;
- `hedge_matrix -> (C, closed, live)`;
- the caller enforces the 252-row minimum.

03's slot matches that shape, so the API mismatch is resolved. Reviewed against that spec, the caller-side 252
check works in one case and not the other:

- **Short set: refused (correct).** A non-empty `use` with fewer than 252 complete rows raises `FreezeError`
  ("fewer than 252"). Test: `test_u8_1_a_short_regression_set_is_refused_by_the_caller`, which passes.
- **Empty set: written (fails open).** When `regression_set` returns `use == []`, `factors_slot` returns
  `{"dates": [], "returns": {}}`. `freeze_record` then skips its 252–756 check, because it fires only when `returns`
  is non-empty. The batch is written:
  - with `core_factors_sha256` set;
  - with `hedge_window_days` 0;
  - with `unhedged_for_life` False.

  That is a family frozen as hedged, but hedged on nothing, which is exactly what the freeze-order rule forbids
  without the explicit marker. Probed on aa0405cc: "WRITTEN hedge_window_days 0, unhedged False". Fix: refuse an
  empty `use` with `FreezeError` in `factors_slot`. Test: `test_u8_1_an_empty_regression_set_refuses_the_freeze`
  (strict xfail).

### U8-2 (medium): one hedge window per batch, on the union calendar

`freeze_night` takes the union of every member's start-up dates across the batch, keeps its last 756 days, and calls
`factors_slot` once with one `factor_names` list. Chat 01's capture spec says the hedge needs "the last 756 sessions
of factor returns on **the family's** calendar" (C9-A1). Batches hold families from several domains, and these
calendars differ: FX weekdays, CME holidays, local EM-rates holidays, and ES.

In the test, one weekday family and one Monday/Wednesday/Friday family share a batch:
- the union window holds only **453** of the sparse family's sessions, not 756;
- it starts on 2023-12-21, while the family's own 756 sessions start on 2022-01-14.

A single factor list also hedges every family on the same factors, where chat 01's design has one list per domain
(`hedge_names(domain)`). The nightly path `week_records` likewise takes one factor matrix for all families. That is
outside U8, but the same question.

Fix: compute the factors slot per family, or per domain and calendar: its own window, and `hedge_names` for its
domain. Seal it as `{family: slot}`. Test: `test_u8_2_each_family_gets_756_sessions_of_its_own_calendar`.

### U8-3 (medium): reconstructed start-up days are never labelled

Option A (FORWARD_RECORDING_READINESS open point 1, decided by master) requires that "reconstructed days are labelled,
and the freeze record counts them publicly (`startup_reconstructed_days`)". `state_of` takes a `reconstructed`
labeller, but `freeze_night` has no such input. It also ignores the optional third element (`seen`) of each series.
So every freeze record says 0 reconstructed days, whatever the history. Test:
`test_u8_3_the_freeze_night_can_label_reconstructed_start_up_days` checks for the input. If the fix names it
differently, the test is renamed with it.

### U8-4 (low): two refusals escape as `ValueError`

`freeze_night` leaves two checks to `freeze_record`, at the end, after the start-up and factor computations:
- a core-factor record whose SHA-256 does not match its definitions;
- core factors given together with `unhedged_for_life=True`.

`freeze_record` raises a plain `ValueError`. A runner that catches `FreezeError` ("refused; nothing is written")
crashes the night instead of refusing the batch. Nothing is written either way. Fix: check both up front, beside the
freeze-order check, and raise `FreezeError`. Test: `test_u8_4_every_refusal_is_a_freeze_error` (2 cases).

### U8-5 (low): the anchor reads the first 10 characters of `registration_utc`

- A date-only stamp is accepted, and gets an invented enrolment time of 21:00Z.
- A stamp with an offset (`2026-11-13T23:30:00-05:00`, which is the 14th in UTC) is anchored on its local date.

Witnessed registrations should always carry a UTC time, so refuse anything else. Test:
`test_u8_5_an_anchor_needs_a_utc_registration_time` (2 cases).

Note, not a finding: a batch whose witnessed registrations straddle 00:00 UTC is refused as two anchors. That is
fail-safe, but the runner should register a batch well clear of midnight UTC.

## Part 3: K3 and the coverage script

### K3: ok

`vintages.MONTH_END_SESSIONS = {"rba_2y_hist": 10}`. `lag_days` takes the calendar month end, advances 10 sessions
of the source's calendar, and takes the larger of that and the 12-day lag. `lag_days` is the only path a
no-release-date row's release goes through (`vintages.py:913`). `YEAR_END_LAG` for `rba_2y_hist` is now never
reached, which is harmless: month end + 10 sessions is always at least 14 days later. `rba_2y` keeps Z5. The revised
history is flagged (`HISTORY_NOTES["rate_diff_2y:AU"]`). Checked against 03's own cases: 2012-12-03 and 2012-12-31
→ 2013-01-15, and 2013-05-17 → 2013-06-14.

One small point: the calendar is `us_fed_fx`, not Australian business days. The rule is a conservative convention, not
the RBA's own practice, so this is acceptable as declared.

### Coverage script: read-only, ok. Two reporting errors

The script reads no data and writes only with `--out`. It ran on the 1,462 refs in about a second, and the worktree
was unchanged.

- **U8-6 (low).** 79 rows are `unserved (unknown_key)`. 56 of them are chat 02's internal characteristic strings
  (`coskew252:FX_*`, `ret5:*`, ...), which the snapshot holds because it is "every quoted key:sub". The other 23 are
  chat 03's own served intermediates:
  - `y2:*`, emitted by the rate sources' `series_map`;
  - `gdp_usd:*`, `ca_4q:*`, `fx_xdc_usd:*`, ... in the current-account `requires` chains;
  - `cb_share:*` and `gdp_4q:*`, in the central-bank balance-sheet chains.

  The table understates coverage. Fix: answer served series names (`_leaf_sources`) and chain intermediates before
  `unknown_key`, or drop non-refs from the snapshot. Test: `test_u8_6_a_served_intermediate_is_not_reported_unserved`.
- **U8-7 (low).** The summary line "Latest-only (not for first-release hypotheses)" lists every key with any
  vintage flag, so it shows `rate_diff_2y`, which is revised history. Both are unfit for a first-release hypothesis,
  but the label is wrong. Test: `test_u8_7_revised_history_is_not_listed_as_latest_only`.
- Nit (no test): the default snapshot is `sorted(glob("chat02_refs_*.json"))[-1]`. File names carry a commit hash,
  so this picks the last hash in sort order, not the latest snapshot. There is one file today.

## Confirm of 3ed26854 (U8-1..U8-7 fixes)

Run on claude/m03-data-fills @ 3ed26854:
- 03's own freeze, keying, coverage and review tests: 23 passed.
- My f43385cd tests with every xfail mark removed: 9 of 10 passed.
- The one failure (U8-5, offset stamp) is a test that was too narrow, not a defect; see below.

| # | at 3ed26854 |
|---|---|
| U8-1 | **fixed.** `core_api` refuses chat 01's pre-5a7003a2 module with a FreezeError instead of an AttributeError. An **empty `use` now refuses** (the fail-open case of f43385cd). A short set is still refused by the caller's 252 check |
| U8-2 | fixed: a factors slot per family on its own calendar (the MWF family gets its own 756 sessions) |
| U8-3 | fixed: `freeze_night` takes `reconstructed` |
| U8-4 | fixed: both refusals are FreezeError, before the computation |
| U8-5 | fixed. A date-only or naive stamp is refused. A stamp with an offset is **converted to UTC** (`2026-11-13T23:30:00-05:00` → freeze day 2026-11-14, enrolment `04:30:00Z`) rather than refused. That is correct: my test asked for a refusal, which was narrower than the finding (anchored on the local date). 03 replaced that case with a naive stamp, and a plain test now checks the conversion |
| U8-6, U8-7 | fixed (coverage table) |

The test files on this branch now follow 03's copies (no marks), plus three plain tests:
- the empty and short regression sets (U8-1);
- the UTC conversion of an offset stamp (U8-5).
