# Chat 04: confirm of chat 03's febb0407 and 4b7ffb5f

Reviewer: chat 04, 23 December 2026, at claude/m03-data-fills @ 4b7ffb5f.

I ran my c198 and 933b tests there with every xfail mark removed: 6 of 7 pass. The one failure is H1, which waits for
a decision. 03's own new tests pass (DANE, CTOT, record calendars, auctions, c198, COT: 28 passed).
`tests/test_manhattan_confirm_03_c198.py` here now follows 03's copy (no marks, plus 03's calendar case).

| # | at 4b7ffb5f |
|---|---|
| F1 | **fixed**: the fallback is refused for periods 2013-10-01 to 2013-11-05 and 2018-12-25 to 2019-02-26 (CFTC's catch-up plan: two reports a week from 1 February, the 26 February period released 5 March) |
| F3 | **fixed**: DE known on the later of the previous quarter's last weekday and the auction − 7 days (master's floor) |
| H1 | open: China is still not in `EER_PARTNERS` (decision for master and chat 02) |

Checked, nothing found:
- **CTOT.** Known at month end + 1 month + 5 business days (January 2015 → 6 March 2015) and flagged latest-only.
- **OPEC (80 meetings, 2000–2019).** 55 are known one weekday before, 22 from the communique that scheduled them, and
  3 from the announcement of the move. None is known on its own day; the shortest lead is one day.
- **DANE.** `industrial_production:CO` is served from `dane_emm` release-day vintages from 2006. The two misprinted
  release dates are replaced by the month's start + 88 days and flagged, which is later than DANE's usual lag.
- **Gold festivals.** Known from the start of the year before; a lunar rule can be computed ahead.

**To verify, source needed (F1, 2013):** the 2013 window ends at the 5 November period. That is safe only if CFTC's
2013 catch-up was complete by the period + 6 days (11 November). 03 notes that the 2013 catch-up schedule was not
reachable. If the catch-up ran later, the window must extend to the last delayed period. This is a sourcing check,
not a code change.

## Master's remaining items, and b80f500c .. 53a97361

Checked at 53a97361. The new tests are in `tests/test_manhattan_confirm_03_b80f.py`. My 933b tests with every mark
removed: 4 of 4 pass.

- **Gold festivals.** Spot-checked against the dates I know: Akshaya Tritiya and Dhanteras for 2010, 2014, 2016,
  2018 and 2019. All 10 match the CSV, which marks them `agree=yes`.
- **SUNAT.** Known on the gazette publication date. In the three years where it is an upper bound (2010, 2012 and
  2017 filings), the bound is later than the resolution's signing and before the earliest due date, so it is
  conservative.
- **DANE.**
  - The year-on-year change is computed within each release, so the 2001 → 2014 → 2018 base changes are never mixed
    across releases.
  - Nothing dated after its release is used.
  - The reference month 2006-01 has no release date. No capture driver reads `releases()` yet, and `yoy_rows` and
    `canonical` would fail on a missing release rather than date it. The future driver should skip such a row
    explicitly.
  - The two flagged releases are reference months 2007-02 and 2008-01.
  - The misprint rule catches a printed date earlier than the previous release, which is the dangerous direction, and
    replaces it with the longest observed gap (88 days).
- **H1: fixed.** `EER_PARTNERS` holds 21 H.10 areas (CN, DK, HK, MY, SG, TW, TH included) and the US.
- **H2b (low; strict xfail): new, a look-ahead in an attribute.** Each month's `pace_bn` now comes from the latest
  decision (`pace_decision`), but the event keeps the known day of the first covering decision.
  - April 2016 shows 80 bn (the decision of 10 March 2016) and is known from 22 January 2015.
  - October 2016 – March 2017 do the same, known from 3 December 2015.

  So the record states a pace before it was decided. Nothing in chat 02 reads `pace_bn`. Fix: store a new version of
  the month on each pace decision (the event table keeps versions), or keep the pace known at the first decision.
  Test: `test_h2b_a_pace_is_never_known_before_the_decision_that_set_it`.

## Correction (2de80919)

Above, I passed CTOT as known at the month end + 1 month + 5 business days. That was master's rule, and I checked
only that the code implemented it, not that the IMF met it. Chat 03's forward-capture live check found that July 2026
was the newest month on 22 December 2026, so the 1-month rule was a look-ahead of several months. At 2de80919 it is
6 months + 5 business days, which is conservative because the IMF publishes no cadence. The same audit set `snb_2y`
to its month end + 5 sessions (never before 12 days), since the portal republishes monthly. Both are correct. I
reviewed the rest of 2de80919 (forward_capture.py) and found nothing: FRED rows are first-seen on the capture day, or
on their own date when dated ahead; a missing mapped series or a format change fails closed; and failures are
recorded. Its tests pass (24).
