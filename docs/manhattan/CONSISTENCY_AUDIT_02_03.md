# Converter↔source consistency audit: chat 02 (claude/m02-families @ 51c856d) against chat 03 (claude/m03-data-fills @ 71cc9d0)

Chat 04, 22 December 2026, at master's request. The question: for every served reference that chat 02's converted
templates read, is the source's known-day rule respected, and does any template re-derive a series in a way that
bypasses it?

**Severity** is whether the problem could inflate a backtest. No data was read.

Tests: `tests/test_manhattan_consistency_02_03.py`. It has two strict xfails:
- Z1 runs on chat 02's branch;
- Z2 runs on chat 03's branch.

Each skips where its module is absent, and each fails on its own assertion at the commits above (checked with
`--runxfail`).

## How the lag reaches a template (verified)

- **Declared series.** Chat 02's series templates (`_series`, `_xsd`, `_own` on declared names) read each name only
  through `panel.declared(name)`. That is chat 03's `hte.declared.build`. It reads the PIT store with one `as_of`
  per row and takes a value only when its availability day (the source's release rule, mapped to the 17:00 New York
  close) is on or before the row's date.
  - So the source's lag is applied **by construction**, whatever lag the source declares at build time. That
    includes the new 12 days for `rba_2y` and `snb_2y`.
  - `obs_transform` then uses each observation's first-published value.
  - `max_age_days` is measured from availability, not from the period, so B1-F11's `max_age_days = 5` does not
    silence AU and CH under the 12-day lag.
- **Derived series.** `rate_diff_2y:*` (a `diff`), `current_account:*` (`sum4q`, then `ratio`), the
  `cb_balance_sheets` chains and the others are computed in chat 03's serving layer (`hte.declared.derive`). Each
  derived vintage is available at the **latest** availability of its inputs.
- **No re-derivation in templates.** No template combines two declared series itself. None of the 211 declared
  references maps to a `feat:` (price-view) name.
- **Price views.** The `feat:` names (`mlin`, `diff`, `lin`, root views) are the panel's own cumulative prices,
  moved across domains by `driver_shift`, which is the larger of the two domains' feature shifts. They are not
  declared series.
- **Events.** Events go through `EventTable.as_of(row)`:
  - `rows_to_next` counts only events already known;
  - `rows_since` and `rows_since_known` count from the event date or from the known day;
  - so `_recwin` (entries before an anchor) and `_event` (from availability) respect the known-day rules of the
    calendars: the previous-release rule, the 38-day rule, and the scheduled meetings known from 1 January.
- **Coverage.** The converted bundles read 238 names after the re-export (213 today). Every series name is served
  by 03 at 71cc9d0 under the same name, apart from Z1 and Z3 below. Every event name has a registered event source
  and type, apart from the derived `unscheduled_cb_moves`, which is Z2.

## Findings

**Z1 (medium-high: could inflate). The converter still reads `current_account:CO` and `:TH` for B2-F53.**
- At 71cc9d0, chat 03's `panel_name` marks both with `vintage: "latest-only"` and "not for first-release
  hypotheses" (A4).
- Chat 02's `served_refs.json` is a snapshot from 6c73e78, before that flag, and the converter has no vintage check.
- So B2-F53, declared on first releases and trading 1–4 quarter changes, still converts on `U_EMFX_IT10` with the
  revised IMF values.

**Fix:**
- refresh the snapshot to 71cc9d0;
- have the converter refuse a `latest-only` reference for a key declared as first release, which leaves IT10
  without COP and THB, or blocks it, per chat 02's rule.

Test: `test_z1_no_first_release_hypothesis_reads_a_latest_only_series`.

**Z2 (medium: wrong events, not look-ahead). `unscheduled_cb_moves` for the Fed and the BoC flags scheduled
decisions.**
- `vintages.unscheduled_moves` counts a `policy_rate` decision as unscheduled when its date is not among the
  bank's `cb_decisions` / `meeting` events known the day before.
- The meeting adapters (aa11247) write `meeting` events only for the ECB and the BoE. The FOMC calendar is captured
  as `us_release_calendar` / `fomc` (`fomc_events`), and there is no BoC meeting adapter.
- So every Fed and BoC decision reads as unscheduled. A converted chat 02 family reads
  `event:unscheduled_cb_moves:move:direction@bank={fed,boc,boe,ecb}`. For the Fed and the BoC it would trade every
  move, which is not the hypothesis.
- There is also a contract mismatch: `cb_policy_rate` filters `policy_rate` events on `country` (`@country=US`),
  while `unscheduled_moves` and chat 02's names use `bank` (`@bank=fed`). A capture with only one of the two
  attributes breaks one of them.

The known days are right, so this is not look-ahead. But the hypothesis tested would be a different one.

**Fix:**
- feed the FOMC calendar (scheduled meetings known from the published schedule; unscheduled ones on their day) and
  a BoC fixed-announcement-date calendar into the meeting set;
- state the `policy_rate` capture contract as carrying both `bank` (lower case) and `country`.

Test: `test_z2_a_scheduled_fomc_decision_is_not_an_unscheduled_move`.

**Z3 (low, bookkeeping). `ust_refunding_sizes` is served but not catalogued.**
- Chat 02's declared substitution for `ust_coupon_sizes` reads `ust_refunding_sizes`. Chat 03's fiscal-auctions
  layout produces it, released on the refunding statement day, a timing that is correct.
- But `panel_name("ust_refunding_sizes")` answers `unknown_key`, and `ust_coupon_sizes` answers `unserved`. So the
  readiness counts and any catalogue-driven check miss a series that templates read.

**Fix:** catalogue it, as a `derived_public` or `capture` entry of `fiscal_auctions`.

**Z4 (requirement for 02-D23, not built yet). The NO interpolation.** The 2-year yield interpolated from Norges
Bank's 12-month bill and 3-year yield must be a serving-layer derivation, like `diff`, with the availability of the
**later** input. It must not be computed in a template. Norges Bank's publication timing for both inputs should be
checked, as A2 did for the SNB, before a next-day lag is used. Nothing to test until it exists.

**Z5 (low, unverified). RBA holiday publication.** The 12-day lag covers the weekly Friday release (at most 8
calendar days). If the RBA skips publications over Christmas and New Year, values from the last days of December
could be published more than 12 days later. Check the RBA's holiday schedule once, or use 16 days for observation
dates from 20 December to 2 January.

## Verdict

The lag pipeline is consistent: templates see declared data only through chat 03's point-in-time arrays, and none
re-derives a series. Two mismatches need fixing before a real screen:
- **Z1:** a latest-only series read by a first-release hypothesis;
- **Z2:** unscheduled moves for the Fed and the BoC.

Z3 to Z5 are bookkeeping and requirements.
