# Look-ahead audit: chat 03's new data (claude/m03-data-fills @ 6c73e78)

Chat 04, 22 December 2026, at master's request. Scope:
- beaff3f: `rate_diff_2y` for JP, CH, AU and GB;
- 6c73e78: `current_account` for CO and TH from the IMF;
- aa11247: the release and meeting calendars.

**Severity** is whether the problem could inflate a backtest. No data was read, from the panel or from returns. The
publication rules were read from the agencies' own pages on 22 December 2026 (quotes below).

Tests: `tests/test_manhattan_lookahead_audit_03.py`. It has two strict xfails (A1, A4) and one control. They skip
without chat 03's sources. Each xfail fails on its own assertion at 6c73e78, checked with `--runxfail`.

## Findings

**A1 (high: could inflate). RBA table F2 is published weekly, but history uses it from the next day.**
- `rba_2y` has `release_lag_days=1`. The RBA's release schedule says F2 (daily yields) is updated on "Fridays, for
  daily yields up to 2 business days earlier", at 2.00 pm Sydney
  (rba.gov.au/statistics/tables/frequency-statistical-releases.html).
- So Monday's yield is public on Friday, and Thursday's on the Friday after. The rebuilt history therefore sees
  each AU 2-year yield 3 to 8 days early.
- The forward capture is unaffected, because the first-seen day is the true one. The history used by the screen
  (September 2013 onwards) is affected.
- It matters a lot here. B1-F11 trades the **change** in `rate_diff_2y:AU` against AUD, and FX moves with rate
  changes on the same days. A signal that sees a week of the rate change early can show an edge that is only the
  same-day comovement.

**Fix:** a weekly release calendar (the first Friday at least 2 business days after the observation, 14:00
Sydney), or `release_lag_days=8` as a conservative bound.

Test: `test_a1_rba_2y_is_never_available_before_the_rba_publishes_it`.

**A2 (medium, unverified). The SNB 2-year publication timing is unknown, and its history was recomputed in 2025.**
- The data portal page (data.snb.ch, cube `rendeiduebd`) could not be read: it served only a "browser not
  supported" notice. So the next-day lag is unchecked.
- The cube replaced `rendoblid`/`rendoblim`, which stopped in July 2025. Its history back to 1988 is the SNB's
  current estimate, not what was published at the time. That is a methodology vintage. The fit is cross-sectional,
  per day, so it brings in no later market data. The effect on levels should be a few basis points.
- The timing risk has the same mechanism as A1: a change signal against CHF.

**Fix:** until the SNB's update timing is confirmed, use a conservative lag (for example 7 days), or read the
portal's release information through its API. No test: the timing is not confirmed.

**A3 (low). The next-day rule is right for JP and GB. BoE curves can be revised.**
- MoF: rates are "released at 9:30 a.m. on the next business day" and based on 3 pm closing prices
  (mof.go.jp/english/policy/jgbs/reference/interest_rate/qa.htm). Tokyo 9:30 a.m. of day t+1 is the evening of day t
  in New York, so a next-day lag is conservative.
- BoE: "We aim to publish the latest daily yield curves by noon on the following business day", and "the data are
  subject to revision … revisions will reflect changes in the inclusion of data on different instruments"
  (bankofengland.co.uk/statistics/yield-curves). The page also says:
  - history "up to and including Thursday 17 December will remain unchanged" through the 18 December 2026 switch
    to LSEG and Tullett Prebon data;
  - the only re-estimation of history it describes is the 2017 change to the real curve, not the nominal one.
- The GB value is the Bank's fitted curve. Revisions come from which bonds enter the fit, so they are small and do
  not use later market data.
- `ust_2y` (H.15 through ALFRED, versioned) pairs each date with the foreign date of the same day. Both are used
  from the next day at 18:00 New York, so the time zones are handled conservatively.

The control test checks the next-day rule for MoF and BoE. No change is needed.

**A4 (medium-high: could inflate). `current_account` for CO and TH uses today's revised values for a
first-release hypothesis.**
- The lag rule (quarter end + 120 days) fixes **timing**, not **vintage**. Every history value is the IMF's
  current figure. That includes:
  - the BPM6 restatement of the balance of payments, which changed past current-account balances, for example in
    how goods for processing and merchanting are treated;
  - GDP rebasings, for example DANE's move to base year 2015.
- So the look-ahead is in **levels and changes**, even with the lag.
- What uses it: B2-F53 (EM, universe `U_EMFX_IT10`) declares the data as "first release (vintages needed)". It
  trades 1-4 quarter **changes**, with thresholds of 0, 0.1, 0.25, 0.5 and 1.0 points of GDP. Revisions of that
  size are common for quarterly current-account ratios, so whether a change crosses a threshold can differ between
  the first release and today.
- The other eight economies come from OECD vintages, as issued.
- Exposure: COP and THB are 2 of the 10 currencies in `U_EMFX_IT10`. The alt universe `U_EMFX_IT5` (BRL, MXN, ZAR,
  PLN, KRW) does not use them.
- The served entry (`panel_name`) does not say that the values are latest-only, so the screen cannot tell them
  from as-issued data.

**Fix:**
- Mark the entry latest-only, or leave CO and TH unserved for a first-release key. Run B2-F53 on IT10 without them,
  or report IT10 with and without them.
- Quantify the effect without reading returns, on data to 2019 only: for the eight OECD economies, compare the first
  release with the latest value, and count the share of quarter-on-quarter changes that cross each threshold
  differently.

Test: `test_a4_a_latest_only_current_account_says_it_is_not_a_first_release`.

**A5 (low, power). The 120-day lag is conservative but moves the event.**
- The lag is right as a bound. The Bank of Thailand publishes the balance of payments monthly, within about a
  month. Banco de la República publishes the quarter within about 90 days. GDP is out in 45 to 60 days.
- B2-F53's `max_age_days` (30, 60, 95 or 130) measures signal age from the *reconstructed* release. For CO and TH,
  the windows open 30 to 90 days after the true release.
- That is not look-ahead. But for those two currencies it tests a later drift than the hypothesis describes, which
  costs power. A per-agency lag (for example 60 days for TH and 100 for CO) would be closer, if master accepts the
  agencies' calendars as the evidence.

## Calendars (aa11247): no look-ahead found

- **C1. The previous-release rule (CPI, employment, WASDE, refunding).** Every one of these releases names the
  next one's date, so "known from the previous release" is right. It is if anything conservative, because BLS and
  USDA publish their schedules a year ahead.
  - Dates come from what happened: ALFRED vintage dates and the ESMIS list.
  - The one gap: a release delayed by less than the 38-day threshold is shown as known from the previous release,
    although the delay itself was news. Such delays are rare, and they move a window by days without telling the
    strategy the outcome. Low.
- **C2. The 38-day disruption rule.** It depends only on the gap between consecutive release dates, never on a
  value, so it is ex ante. It catches the October 2013 shutdown and the January 2019 WASDE. After a disruption the
  next release is again known from the previous one, which matches the revised schedules the agencies announced.
- **C3. Scheduled meetings known from 1 January.**
  - The ECB and the BoE publish the next year's calendar during the year before, so this holds for 1999-2019.
  - The listed unscheduled decisions are known only on their day: ECB 17 September 2001 and 8 October 2008; BoE 18
    September 2001 and 8 October 2008. I know of no other intermeeting decision by either bank in 1999-2019.
  - One thing to tighten: `boe_meeting` falls back to "Published on" when a page has no "held on" text. Before 2015
    the minutes were published about two weeks after the decision, so the fallback would date a pre-2015 decision
    two weeks late. That is late, not look-ahead. Better to accept the fallback only for pages from 2015 on, and
    fail otherwise.
- **C4. EIA holiday weeks.** Weeks containing a federal holiday (5 U.S.C. 6103, a fixed statute) are left out, so
  the exclusion is fixed in advance and does not look at data. Shifts for other reasons, such as outages, stay on
  the standard day. That mis-dates a few events but carries no outcome information. Low.

## Summary for master

- **A1** must be fixed before any screen uses `rate_diff_2y:AU`.
- **A2** needs the SNB timing confirmed, or a conservative lag, before `rate_diff_2y:CH` is used.
- **A4** needs CO and TH flagged or excluded for B2-F53, plus the revision study.
- **A3 and C1-C4** are fine as built, apart from small tightenings.
