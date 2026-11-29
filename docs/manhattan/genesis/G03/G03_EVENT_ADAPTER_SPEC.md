# G03: scheduled-meeting event-calendar adapter (interface specification, draft, N3)

Status: **draft, not frozen; no compiler support yet.** Contracts consulted are at commit `8d5b1d8`.

Files:

- input contract: [meeting_calendar.schema.json](meeting_calendar.schema.json)
- executable trigger rule: `scripts/manhattan_genesis_g03_reference.py`
- behaviour pinned by `tests/test_manhattan_genesis_g03_reference.py` (12 synthetic tests, including an end-to-end run
  through the compiler's `event` kind and the engine)
- record skeleton: [G03.reply.skeleton.json](G03.reply.skeleton.json)

**What is missing from N3.** The G03 hypothesis text was in the G01–G12 draft that did not arrive. I do not know
which bank or banks it names, its sign, or whether it trades before or after the announcement. Nothing below chooses
those for it. Everything that does not depend on them is specified here, so that the coordinator only has to fill
four parameters from the draft (section 6). The adapter covers the four banks that touch `U_FX_H10`: FOMC (the USD
leg), BCB Copom (BRL), Banxico's Junta de Gobierno (MXN) and the SARB MPC (ZAR).

## 1. Why the existing repository files cannot be used as they are

`data/events/rate_decisions.csv` (built by `em_macro/events.py`) has 1,251 rows. Brazil, Mexico and South Africa
are included; there is no FOMC. Its schema has these gaps:

| Field | Problem for a decision-time signal |
|---|---|
| `scheduled` (Y/N) | **Assigned after the fact.** For Brazil it comes from the BCB's `ReuniaoExtraordinaria` flag in today's history. It says nothing about whether the meeting was publicly scheduled at the time of a decision |
| — | No schedule publication time and no vintages, so "known as of close(E)" cannot be checked |
| `announce_time_local` | Free text (for example "after market close (~18:00-18:30 BRT)") with no time zone, so it cannot be converted to an instant |
| `announce_date` | The date of the actual decision, not the scheduled one; reschedules are invisible |
| `rate_after_pct`, `change_bp`, `decision`, `expected_change_bp` | Outcome fields. A schedule adapter must not carry them, and the critic refuses specs that hold outcome keys |

The file can serve only as a cross-check of meeting dates after capture. It cannot serve as the adapter's source.

## 2. Input schema

The full contract is [meeting_calendar.schema.json](meeting_calendar.schema.json). Its essentials:

- **One row per publication.** Row types are `schedule_entry`, `reschedule_notice`, `cancellation_notice`,
  `unscheduled_announcement_notice` and `actual_announcement`. A later row never edits an earlier one: reschedules and
  cancellations name the row they `supersede`.
- **`meeting_key`.** The bank plus the meeting's *original* scheduled announcement date, so every row of one meeting
  shares the key even after a reschedule.
- **Time.** `scheduled_announcement_local` is a wall-clock time and is always paired with an IANA `tz`
  (America/New_York, America/Sao_Paulo, America/Mexico_City, Africa/Johannesburg). It is converted with `zoneinfo`,
  and `tzdata_version` is recorded. A local time that falls inside a DST gap or overlap is refused.
- **Publication evidence.** `published_utc` and `published_basis` take one of four values:
  - `official_timestamp`;
  - `official_date_only`, which is taken as 23:59:59 local time on that date (the latest moment);
  - `first_seen_capture`, the retrieval time of the first capture that contained the row (forward monitoring);
  - `conservative_assumption`, allowed only with owner approval in the source contract. Every trigger built from such
    a row is `reconstructed`, with weight 0.
- **Capture provenance.** Every row carries `source_url`, `source_sha256` (of the raw bytes) and `retrieved_utc`, as
  `manhattan.ops.data` captures do.
- **No outcome fields.** Policy rates, decision directions and market reactions are excluded by the schema
  (`additionalProperties: false`).

## 3. Source contract (one per bank)

The contract below is valid under `manhattan.availability.validate_source` today. For example:

```json
{"name": "cal_fed_fomc", "frequency": "irregular", "period_label": "publication_date",
 "availability": {"kind": "release_dates",
                  "reference": "https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm",
                  "day_mapping": "a calendar row is usable at the close (17:00 America/New_York, us_fed_fx) of the first H.10 session whose close is at or after published_utc"}}
```

The day mapping is the same rule as `manhattan.ops.data._seen_day`: a row published after the 17:00 close is usable at
the next session. The reference URLs for Copom, Banxico and the SARB must be verified from the banks' own sites when
the adapter is built. N3 did not verify them, so none is written here as fact.

## 4. The trigger rule: how the signal knows a meeting was scheduled at its decision time

The definitions below are the same as in `scripts/manhattan_genesis_g03_reference.py`. All dates are sessions of the
`us_fed_fx` calendar.

- `noon(d)` is 12:00 America/New_York, the H.10 observation time. `close(d)` is 17:00 America/New_York, the engine's
  decision time.
- **Anchor.** For the announcement instant `T`, `A` is the first H.10 date with `noon(A) > T`, and `P` is the H.10
  date before it. `(P, A]` is the noon-to-noon interval that contains the announcement.
- **Offset `o`** fixes where the holding starts:
  - `o = 0` holds `(P, A]`;
  - `o < 0` starts `|o|` sessions earlier;
  - `o ≥ 1` starts at `noon(A + o − 1)`.
- **Start and decision dates.** The holding starts at `s = P` shifted by `o` sessions. The decision date is
  `E = prev_session(s)`, because the compiler fills a decision taken at `close(E)` at the next H.10 rate,
  `noon(s)` (`Executable.strategy`, lag 1).
- **Known-as-of test (pre-announcement and `o = 0`).**
  1. At `close(E)`, the row in force for the meeting is the latest row published by then, after removing superseded
     rows.
  2. That row must not be a cancellation.
  3. It must imply the same `T`.
  4. `close(E) < T` must hold.

  If any of these fails, there is **no trigger**: no late entry, because a late pre-meeting trade is a different
  hypothesis.
- **Post-announcement (`o ≥ 1`).** The `actual_announcement` row must have been published by `close(E)`. Unscheduled
  meetings can therefore produce only post-announcement triggers, unless an `unscheduled_announcement_notice` was
  published by `close(E)`.

  Example (tested): a 10:00 New York announcement cannot be traded at `o = 1` without look-ahead, so the first causal
  trigger is at `o = 2`. A 14:00 announcement can be traded at `o = 1`.
- **Reschedules and cancellations.** Only one trigger exists per (meeting_key, offset), and the first one seen wins.
  A change published before `close(E)` is followed. A change published after a trigger exists is logged as a revision.
  It never adds a second trigger and never edits the first, following Protocol §6.6: revisions never rewrite the
  process.
- **Bank timing.** This is resolved per row from `scheduled_announcement_local` and `tz`, never from a bank-level
  assumption. An afternoon New York FOMC statement, a Copom decision after the Brazilian close, and a Banxico decision
  in the Mexico City afternoon all fall after H.10 noon, so `P` is the announcement day. A SARB statement in the
  Johannesburg afternoon falls in the New York morning, so `P` is the previous H.10 date. These are typical times, for
  orientation only; the rule uses each row's own time.
- **H.10 "ND" dates** (Federal Reserve holidays) are never a decision date or a holding date. The rule computes on
  sessions; this is tested on Veterans Day.

**Engine records.** The adapter emits one event series per instrument. Each trigger becomes a value with period equal
to availability equal to `E` (`engine_series`), and the family's sign multiplies it in the compiler.
`manhattan.engine.events.event_signal` enters an event at the first decision on or after its availability and holds it
for `hold` sessions. The tests show the trigger holds exactly the intended interval.

**Consistency with repository conventions.**
- Decision at close, fill at the next price: `engine/backtest.py`.
- Availability as a date usable at that date's close: `PitStore.add(available=...)`.
- First-seen capture and revisions counted, never applied: `ops/data.py`.
- Registration timing: `ops/timing.py`. Its `us_fed_fx` close of 17:00 New York is later than H.10 noon, which is
  conservative.

## 5. What has to be built (compiler and data support)

| # | Item | Today | Needed |
|---|---|---|---|
| 1 | Capture adapter for a non-daily source | `manhattan.ops.data.Source.publication_contract()` always emits `publication_lag_days`, so a `release_dates` source fails `validate_source` ("publication_lag_days conflicts with per-vintage availability semantics", checked in N3). Even past that, `validate_capture_source` accepts only `daily_lag` ("capture adapter requires explicit per-vintage availability") | A capture parser for each bank's calendar page that emits schema rows with `first_seen_capture` publication, plus a replay that derives availability per row. `PitStore.add_source` already accepts `release_dates` with explicit availability |
| 2 | History before monitoring (warm-up, reconstruction) | none | Official publication dates for each year's calendar and for each change, or owner-approved conservative assumptions, which make the result reconstructed with weight 0 |
| 3 | Universe | `U_FX_H10` has `events = {}`, so `check_hypothesis` refuses the `event` kind ("signal kind event needs events series") | A new universe, for example `U_FX_H10_EVT_<bank>_<o>`, with the same three instruments and an events mapping |
| 4 | Entry offset as a parameter | The `event` kind has one parameter, `hold`. The offset is baked into the series, so varying `o` means one universe per offset | Either one universe per offset, or a new kind (for example `scheduled_event` with parameters `offset_sessions` and `hold`) that reads the calendar series and applies section 4 inside the signal |
| 5 | Weights when one bank moves one currency | `make_signal('event')` divides every instrument's value by the number of instruments (3), and instruments without an event series get 0 | A single-currency hypothesis, such as Copom and BRL, is recorded at 1/3 weight. That is acceptable if it is declared; otherwise a per-universe normalisation is needed |
| 6 | Frequency | `frequency: "event"` is required for the `event` kind (`check_hypothesis`) | Nothing to build |

## 6. Parameters the G03 draft must supply (not chosen here)

1. The bank or banks (`bank_id` set), and therefore the instruments that carry events.
2. The family sign (`+` or `-`) and the mechanism, counterparty, kill condition and tail exposure text.
3. The offset `o`: before the announcement (`o ≤ −1`), the announcement interval (`o = 0`) or after it (`o ≥ 1`).
   Whether unscheduled meetings are in scope follows from this.
4. The `hold` values and their economic reasons (the grid). The `event` kind accepts 1 to 60.

With these four, the skeleton becomes a complete reply. It compiles once items 3 and 6 of section 5 exist, and can
record once items 1 and 2 exist.
