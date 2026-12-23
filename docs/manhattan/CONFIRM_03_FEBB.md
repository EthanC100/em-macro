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
