# Signal kinds `scheduled_window` and `event_window`

Status: built on a branch for review. Nothing is frozen, registered, dispatched or run on market data. Synthetic
data and fixtures only. This note holds no performance value.

Code: `manhattan/ops/signal_kinds.py` (the kinds), `manhattan/ops/records.py` (point-in-time record tables and the
record-source contracts), `manhattan/ops/mx_calendar.py` (the two Mexican sources), `manhattan/ops/compiler.py`
(compilation and per-variant horizons), `manhattan/ops/vt10_windows.py` (the sizing report).

## 1. What the kinds are

Both are generic building blocks, like `tsmom` or `calendar`. They are not hypotheses. They emit unsigned raw
weights; the compiler multiplies by the family's predicted sign, as it does for every kind. A spec's `channel`
label is carried exactly as before (the kinds never read or write it).

They are compiled by `manhattan.ops.compiler` but are **not** in `compiler.KINDS`. That list is what the blind
request offers the generator, and the blind prompt is byte-for-byte unchanged (pinned in
`tests/test_manhattan_spec_hash_pins.py`). Offering them to the blind generator is Ethan's decision (open question 9).

**Changes to existing files** (everything else is new files):

- `manhattan/ops/compiler.py`: compiles the two kinds; `horizon_of`, `Executable.horizon_sessions` and
  `Executable.timing`; `warmup_days` adds a window kind's publication lead. `KINDS` and every existing kind's code
  path are untouched.
- `manhattan/ops/runner.py`: one line. `registration_intents` passes `x.timing` (for every existing kind, the same
  mapping as before).
- `manhattan/engine/backtest.py`: `View.has(series)` (whether a series name exists at all) and `View.at(day)` (the
  view of an earlier decision day; a later day is refused).
- `manhattan/engine/lookahead.py`: an optional `tamper` argument to `violations`, and `tampered_dates_after` and
  `seen_early` for stores that hold dated records.

`manhattan/spec.py`, `manhattan/availability.py`, `manhattan/engine/pit.py`, `manhattan/ops/timing.py` and
`manhattan/ops/data.py` are unchanged. No existing executable hash changed
(`tests/test_manhattan_spec_hash_pins.py`).

## 2. Timing convention

Sessions are those of the universe's rule calendar (`manhattan.ops.timing`). `next(t)` is the first session after
`t`; `back(s, n)` and `adv(s, n)` move `n` sessions.

**The target decided at the close of session `t` applies to `next(t)`.** A session `s` is *held* when the decision
taken at the close of `back(s, 1)` carries the position.

In the engine, with the compiler's fixed lag of 1, that decision is filled at the close of `s` and earns the
close-to-close return from `s` to `next(s)`. So "held on `E..X`" means: entered at the close of `E`, closed at the
close of `next(X)`. The number of return intervals equals the number of held sessions.

The signals keep no state: a target is a function of the calendar and of the records known at that close.

### `scheduled_window`

Parameters: `anchor`, `entry_sessions` (0 to 60), `exit_offset` (0 to 60), `reversal_sessions` (0 to 60, default
0), `instruments` (one instrument name, or `"all"`). Optional: `condition` (section 5).

| | |
|---|---|
| `A` | the last session on or before the anchor date |
| `E = back(A, entry_sessions)` | first held session of the main leg |
| `X = adv(A, exit_offset)` | last held session of the main leg |
| first decision | the close of `back(E, 1)` |
| main leg | held on `E..X`, raw weight `+1/N` |
| reversal leg | held on `adv(X, 1)..adv(X, reversal_sessions)`, raw weight `-1/N` |
| horizon | `entry_sessions + exit_offset + 1 + reversal_sessions` |

- `N` is the number of instruments named by `instruments` (the universe size for `"all"`), so a weight never
  changes because another window opened or closed.
- **No stacking.** One unit while any main leg is open. Where a main leg and a reversal leg overlap, the main leg
  wins.
- **Point in time.** A window exists only if its anchor date was usable at the close of `back(E, 1)`. Otherwise the
  whole window is skipped; it is never started late. No known record for a period means no window there.
- Anchors registered: `month_end_last_session` (a rule of the universe's calendar, known without data) and
  `mx_tax_deadline` (reads the record source `mx_tax_deadlines`).

### `event_window`

Parameters: `event_source`, `anchor_rule` (only `"availability"`), `entry_delay_sessions` (0 to 60, default 0),
`hold_sessions` (1 to 250), `instruments` (a mapping from event key to instrument name).

| | |
|---|---|
| `D` | the first session at whose close both the event's date and its determining outcome are available |
| `F = adv(next(D), entry_delay_sessions)` | first held session |
| held | `F..adv(F, hold_sessions - 1)`, raw weight `+1/N` on the event's instrument |
| horizon | `entry_delay_sessions + hold_sessions` |

- `N` is the number of distinct instruments in the mapping.
- An event with no date record, or no outcome record, known at the decision yields no position.
- Windows on one instrument never stack: one unit, to the latest end.
- It reads registered event sources through record tables, so it works on a universe with no built-in event
  series (`U_FX_H10`). The only event source registered is `synthetic_events` (tests).

### Per-variant horizons

`compiler.horizon_of(kind, params, timing)` gives the horizon of one grid point: the formula above for a window
kind, and `timing.horizon_sessions` exactly as declared for every other kind. `Executable.timing` is what
`runner.registration_intents` registers with. For every other kind it is the hypothesis's own `timing` mapping,
unchanged. A window-kind hypothesis must declare `timing.horizon_sessions` equal to the largest horizon of its
grid; each variant then registers with its own.

## 3. Calendar and event records, point in time

A `PitStore` value cannot be available before the period it describes, and a series holds one value per period. A
holiday list breaks both: it is published before the dates it states, and it states many at once. `records.py`
keeps such records inside the store's rules, so that they come out through the one door like every other value:

- value: the date the record states, as whole days since 1970-01-01;
- period: the day the record was published;
- available: the first day at whose close the record may be used;
- lanes: table `name` is the series `name#00`, `name#01`, ...; the i-th record of each publication day is in lane i.

Consequences, all tested:

- **First seen, never retracted.** A later publication adds records; it does not remove or replace one.
- **A record must lie inside the window.** A window that opens after a record was published does not see it, and
  the reader then finds no record (fail closed). The executable's warm-up therefore reaches back by the anchor's or
  event source's publication lead (550 days for `mx_tax_deadline`, 400 for `synthetic_events`).
- A value that is not a whole day number is no record. It is skipped, never rounded.
- The look-ahead tooling works on records as on prices. `lookahead.violations` gained an optional `tamper`
  argument; `records.tampered_after` moves the dates that records state.

**Publication time to day.** `records.usable_day(moment, calendar)` gives the day at whose close a record may first
be used: strictly after the moment by default ("the first close after", used for anchors), or at-or-after with
`inclusive=True` (the `event_window` rule). A publication known by its date only is usable from the day after
(`usable_day_after_date`).

## 4. Prices

Targets depend on calendars and records only. The tests run the same spec on flat prices, on a random walk and with
marks withheld on the entry session, the exit session and the session after it: the targets are identical.

What the engine then does is its existing rule (`manhattan/engine/accounting.py`), unchanged:

- An instrument with no price on a trade day is not traded that day. The skipped trade is counted, the exposure
  stays where it was, and the next daily decision trades it. So a missing mark on the entry fill delays the entry by
  one session, and a missing mark on the exit fill carries the position one more session.
- A one-session window whose only fill has no mark is never entered: the next decision is already flat.
- A session with no mark of any instrument is not on the engine's calendar. No decision is taken at its close, and
  the decision before it is filled at the next close there is.

## 5. Condition hook (designed, nothing implemented)

`scheduled_window` accepts an optional `condition`: the name of a function in `signal_kinds.CONDITIONS`, called as
`condition(view_at_first_decision, legs) -> bool` with the view of the window's first decision session (the close
of `back(E, 1)`). `False` skips the whole window. If that session is not a decision day of the run, the window is
skipped.

`CONDITIONS` is empty, so any spec that names a condition is refused. The hook is exercised by one test with a
test-only stub.

## 6. Sources for A01 (Mexican tax deadlines)

Both are record sources with publication contracts in `records.SOURCES`. **Both contracts are marked UNVERIFIED.**
Nothing was fetched.

- `mx_bank_holidays`: the CNBV annual bank-holiday list published in the DOF. Availability kind `release_dates`. A
  year's list is usable from the first close after its publication date.
- `mx_tax_deadlines`: rule-generated. The 17th of each month (monthly provisional ISR and VAT) and 31 March (annual
  return of legal entities), each rolled forward to the next Mexican banking business day per `mx_bank_holidays`. A
  year's deadlines are usable once the rule and that year's list are both available.
- The rolling calendar is a parameter (`mx_calendar.BusinessDays`). `BankingDays` is the only definition written.
- The fixture `tests/fixtures/manhattan/mx_bank_holidays_unverified.json` is **not** a transcription of the DOF.
  Its closing days come from a stated pattern and its publication dates are placeholders. It is loaded as
  reconstructed, so nothing built on it can be confirmatory evidence.

UNVERIFIED, recorded only (none implemented):

- (a) the statute references;
- (b) the holiday sources;
- (c) whether CFF art. 12 extends a deadline that falls on a Friday when filed through authorised banks;
- (d) whether tax-deadline business days follow the SAT's días inhábiles (for example Holy Thursday and Friday, and
  the authority's vacation periods) rather than the CNBV bank-holiday list.

## 7. G02 expressibility

The original G02 spec is not in the repository (the N3 handoff on `claude/manhattan-genesis-n3-1xkz4i` records that
the owner's G01-G12 draft never arrived). This finding works from its description: kind `calendar`, sign `-`,
`start_day` 24, 26 or 28, to month end.

**It cannot be expressed with `scheduled_window` without changing its spec.** Three reasons:

1. The kind name is part of the spec, so any re-expression is a different hypothesis hash. G02 stays as it is; its
   shape still compiles and is pinned in the step 0 test.
2. Its exit maps cleanly: the last held session is `adv(A, 1)`, so `exit_offset = 1` on `month_end_last_session`.
3. Its entry does not. The `calendar` kind starts the session after the first session on or after a **calendar
   day**. Counted back from the month end, that is a different number of sessions in different months, and
   `entry_sessions` is one number. On the `us_fed_fx` calendar, 1990 to 2060:

| `start_day` | `entry_sessions` that would be needed | months with no window at all |
|---|---|---|
| 24 | 1 to 4 | 0 |
| 26 | -1 to 3 | 0 |
| 28 | -1 to 2 | 18 |

   A value of -1 means the only held session is the one after the month end, which no window on this anchor holds.

**Would a single optional `entry_calendar_day` make it expressible?** Yes, under one definition only: the first
decision is at the close of the first session on or after that day of the anchor's month (so `E` is the session
after it), with `exit_offset = 1`, and a month with no such session has no window. Under that definition the two
kinds hold the same sessions in every month from 1990 to 2060. If it instead named the first *held* session, the
window would start one session early in every month. The parameter was not added and G02 was not altered.

One more difference would remain: the `calendar` kind counts on the engine's price calendar, `scheduled_window` on
the rule calendar. They agree when every session has a price.

## 8. VT10 on a mostly-flat window strategy (report only)

`VT10` scales each decision's targets by `0.10 / vol`, capped at 4. `vol` is the EWMA volatility (half-life 60
sessions) of the unscaled strategy's own daily returns over every day since its first position, **flat days
included**. A flat day counts as zero, so the estimate is roughly held volatility × √(share of days held).

Measured on synthetic prices only (independent driftless random walks, eight years, `scheduled_window` at month
end), with `python -m manhattan.ops.vt10_windows`:

| instruments | held sessions a month | instrument vol | decisions with a position | burn-in (scale 0) | at the cap of 4 | median scale | lowest scale |
|---|---|---|---|---|---|---|---|
| MXN | 1 | 5% | 96 | 3 | 100% | 4.00 | 4.00 |
| MXN | 1 | 10% | 96 | 3 | 70% | 4.00 | 2.62 |
| MXN | 1 | 20% | 96 | 3 | 8% | 2.34 | 1.31 |
| MXN | 3 | 5% | 287 | 9 | 100% | 4.00 | 4.00 |
| MXN | 3 | 10% | 287 | 9 | 0% | 2.63 | 2.03 |
| MXN | 3 | 20% | 287 | 9 | 0% | 1.31 | 1.02 |
| MXN | 6 | 5% | 575 | 18 | 22% | 3.72 | 2.86 |
| MXN | 6 | 10% | 575 | 18 | 0% | 1.86 | 1.43 |
| MXN | 6 | 20% | 575 | 18 | 0% | 0.93 | 0.71 |
| all | 1 | 5% | 96 | 3 | 100% | 4.00 | 4.00 |
| all | 1 | 10% | 96 | 3 | 100% | 4.00 | 4.00 |
| all | 1 | 20% | 96 | 3 | 60% | 4.00 | 2.00 |
| all | 3 | 5% | 287 | 9 | 100% | 4.00 | 4.00 |
| all | 3 | 10% | 287 | 9 | 87% | 4.00 | 3.41 |
| all | 3 | 20% | 287 | 9 | 0% | 2.33 | 1.70 |
| all | 6 | 5% | 575 | 18 | 100% | 4.00 | 4.00 |
| all | 6 | 10% | 575 | 18 | 1% | 3.23 | 2.47 |
| all | 6 | 20% | 575 | 18 | 0% | 1.62 | 1.23 |

"At the cap" and the scale columns are after burn-in. Scale values and counts only: no return, Sharpe ratio,
drawdown or other performance figure was computed.

When the cap binds:

- **When held volatility × √(share of days held) is under 2.5% a year** (the target divided by the cap). For one
  held session in 21 that is a held volatility under about 11.5%; for three, under about 6.6%; for six, under about
  4.7%.
- **More often for `"all"` than for one instrument.** One unit spread over several instruments has a lower held
  volatility. The synthetic instruments here are independent, which overstates that effect for currencies that
  move together.
- **Burn-in.** The scale is 0 until 60 days after the first position, so the first three months' windows are not
  traded at all.

What it means for sizing: where the cap does not bind, VT10 sets the position to about 1/√(share of days held)
times what a held-days-only estimate would give, about 4.6 times for one session a month. Where it binds, the
position is simply 4 times the raw weight, and sizing no longer responds to volatility. This is the behaviour N3
recorded as finding E4. Nothing was changed.

## 9. Decisions made here, and open questions

Decisions (each can be changed before any freeze):

1. **Records live in the `PitStore`** as lane tables, rather than in a side registry, so the role fence, the as-of
   read and the look-ahead tooling apply to them unchanged.
2. **First seen, never retracted**, for records and for a year's holiday list (a later list is counted as a
   revision and not applied).
3. **Date-only publication is usable from the day after.** "The first close after its publication date" was read
   conservatively.
4. **"First close after" (anchors) is strict; "at or after" (events) is inclusive.** Each phrase was implemented as
   written. They differ only when a publication time equals a close exactly.
5. **`event_window` weight is 1/N with N the distinct instruments in the mapping.** The brief fixed N for
   `scheduled_window` only.
6. **Window kinds require `frequency: "D"`**, and the declared `horizon_sessions` must equal the grid's largest.
7. **Defaults are applied at compile time and never written into a spec.** A spec that states
   `reversal_sessions: 0` and one that omits it compile to the same strategy but have different hashes.
8. **`synthetic_events` is registered** so that `event_window` can be compiled and tested. No real event source is.
9. **A hypothesis must declare each record source it reads with the registered contract, word for word.** The
   contract's text (the UNVERIFIED wording included) is therefore part of the spec's hash. Once a spec is frozen,
   a contract is changed by registering a new source name, never by editing the old one.

Open questions:

1. The four UNVERIFIED Mexico items (a) to (d) in section 6.
2. **Engine mark rule.** A missing mark delays an entry or an exit by a session, and a one-session window with no
   mark is never entered (section 4). Is that acceptable for window strategies, or should a window whose entry fill
   is missing be skipped whole?
3. **Amended lists.** A list that withdraws a date cannot retract an anchor already recorded. Retraction needs
   record keys and a supersession rule.
4. **Forward recording.** `manhattan.ops.data` captures daily-lag sources only (N3 finding E6), so the nightly
   runner has no record tables and a window kind that reads records is flat there (fail closed). A capture adapter
   for `release_dates` sources is needed before any such spec is recorded forward.
5. **Publication lead.** A record published longer before its use than the lead (550 days for `mx_tax_deadline`)
   is not seen. The lead is a guess until item (b) is verified.
6. **Rule calendars are treated as known in advance**, as elsewhere in `manhattan.ops.timing`. A special closure
   announced late is not modelled.
7. **Outcome content is not read.** `event_window` uses when the determining outcome became available, never what
   it was. Conditioning on the outcome would be a new `anchor_rule` or a condition.
8. **G02.** Whether to add `entry_calendar_day` under the first-decision definition (section 7).
9. **Blind generator.** Whether to offer the window kinds in the blind request. Doing so changes the prompt.
10. **VT10 on window strategies** (section 8): Ethan's sizing decision.
11. **`timing.execution_lag` is still not passed to the engine** (N3 finding E2). The window kinds assume the
    compiler's lag of 1.

## 10. Not in this work

No freeze, no registration, no dispatch, no schedule. No real data and nothing fetched. No condition
implementations. No rates universe for A03. No change to the protocol, pre-registrations, thresholds, evidential
weights or `config/manhattan.yaml`. No change to G02 or to any existing spec.
