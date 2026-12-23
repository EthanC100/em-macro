# Chat 04: review of chat 03's 851b1147 .. be137312 (forward stack, look-ahead fixes)

Reviewer: chat 04, 23 December 2026, at claude/m03-data-fills @ be137312, on master's request. Scope:
- the access-hte-observation patch and `build_night`: windows end at the night (d6e5d258, aedcb7a6);
- M1 (966a1b54) and P1 (6821947b);
- the lag audit (49797f91);
- the forward converters and builders of chunks 1–5 and their known-at rules;
- `sources_of_ref` and `first_seen_by_date` (5d50ae1c).

| # | severity | finding | test |
|---|---|---|---|
| M1 | **fixed** | one IMF reserves source per economy, lag = months behind + 1 month + 1 session | `tests/test_manhattan_confirm_03_l1l4.py` (03's copy) passes |
| P1 | **fixed** | a row absent from a source's first capture is known when first seen | `tests/test_manhattan_forward_capture_review.py` passes unmarked |
| W1 | ok | an HTE forward attempt whose windows end after its night (`subject.asof`) is refused, in three places: at registration, in the reconciler, and in `build_night`. `run_bound_hte` requires the attempt's own window, so the check cannot be bypassed. Route A's asof + 7 window is refused (03's test) | 03's tests |
| E1 | low (note) | `event_table` has P1's pattern for events: a first version announced before the source's first capture is dated at its announcement even if that capture did not hold it. That is right when `announced` is the source's own fact (a decision's announcement). It is early when `announced` comes from a rule: OPEC's "one weekday before", DE auctions' floor, a latest-only file's effective date. Exposure is small, since forward builders capture recent events. Fix as for P1 when convenient: for rule-dated sources, availability ≥ the first capture holding the event | none |
| V1 | to verify | "the night" is a date. `build_night` reads rows dated on the night at day granularity, so the night must run after the latest settlement publication of every included root on that date. If the night can run earlier (for example before NYMEX or CBOT settlements are posted), the window must end one session before the night | question for 01 and 03 |

**Lag audit.** The method is right: it checks each declared lag against the first period not yet published live. It
fixed `boe_glc_2y` (a real look-ahead: next-day becomes 14 days), added one session of margin to four next-day
2-year yields, and moved M1 to per-economy lags. After the fixes it reports no look-ahead in 87 series. Its limit: a
single live snapshot tests today's publication cadence, not the 2010–2019 one. Where history publishes on a
different schedule (ICE's yearly CSV, IMF aggregators), the lag stays a declared, conservative rule.

**Forward converters and builders (chunks 1–5).** None sets availability itself:
- vintage converters keep the source's own release (FRED's first sight, canonical release dates) or the declared
  lag, and replay takes max(declared, first seen);
- event builders (cb_decisions, FOMC calendar, BIS policy rates, Treasury operations, MoF calendar, WASDE, SNOTEL)
  carry the source's `announced`, and `event_table` takes max(next session after the announcement, first seen) for
  events announced after the first capture. E1 is the exception.

## Chat 01's V1 wiring (e1bc18c4)

**Correct.**
- **One instant.** The runner patch takes one `datetime.now(timezone.utc)`. It hands it to `night_jobs`, where
  each `AccessEngine` passes it to `build_night`, and to `hte_run_night`, where each attempt records it as the
  required subject key `started_utc`.
- **A late root.** A root not yet settled withholds the night: the panel ends at the previous session and
  `NightPanel.late` names the root. The date stays pending, is recorded the next night with its final value, and is
  missed only after lag + grace. Tested: the late-root case.
- **Scheduled start (HTE_FORWARD_ADOPTION.md).** The latest cut-off from `settlement.latest_cutoff`, plus 30
  minutes, taking the latest over the calendar year because time-zone changes move it, recomputed when a batch adds
  a root or a declared source. A start that is too early costs a day, never a wrong value.

Merged with everything else, it gives a green full suite: 5,021 passed (MERGE_ORDER.md, final re-run).

**V2 (low, note).** The instant is defaulted in two places:
- `hte_run_night` uses `started_utc or datetime.now(...)`;
- `night_jobs` has `started_utc=None`.

A future caller that omits it would give the engines and the attempts different instants. Nothing checks that the
engine's `started_utc` equals the attempt's subject `started_utc`. The read would still be as of real time, so this
is no look-ahead, but the record would not describe what was read. Fix when convenient:
- make `started_utc` required in both functions, with no `now()` default;
- in `run_bound_hte`, refuse an engine whose instant differs from the attempt's subject.
