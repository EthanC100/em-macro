# Chat 04: confirm of chat 03's c198cce8 and 4c700d3c

Reviewer: chat 04, on master's request of 22 December 2026, at claude/m03-data-fills @ 4c700d3c.

Still open at 5fcf7140: F1, whose test fails there as at 4c700d3c.

Tests: `tests/test_manhattan_confirm_03_c198.py`. One test checks what is right, and F1 is a strict xfail with two
cases. It skips on this branch. On 4c700d3c, F1 fails under `--runxfail` as stated. 03's freeze, vintages, record and
auction tests pass there: 52 passed.

**Checked and correct:**
- **U8-1 addendum.** `freeze_record` refuses frozen core factors with fewer than 252 factor days. My empty-set test
  passes.
- **U8-3 rule.** `reconstructed_from_seen`: a start-up day is reconstructed when its first-seen day is after the
  day's next session on the family calendar, or is unknown. That is master's rule. Test: a day seen on its next
  session counts as live; one seen later, or never seen, is reconstructed.
- **KC spread.** `basismom:KC` → `KC_M1M2`.
- **corr63_ES_TY.** A `corr` view over ES and ZN at 63 rows, crossing domains, as in 02's columns.py.
- **NHC landfalls.** Served from the as-issued advisories, not from the HURDAT2 best track, which is revised later.
  That avoids look-ahead.
- **Known-at rules for the DM auctions.** Each is never the auction day, and each is later than the real
  announcement:
  - GB: the Tuesday of the preceding week (the DMO's 15:30 announcement); this also covers auctions added mid-quarter;
  - JP: the previous weekday (offerings are announced about a week before);
  - DE: the last weekday of the previous quarter (see F3).

| # | severity | finding | test |
|---|---|---|---|
| F1 | medium | the CFTC fallback (Tuesday + 6 days) also applies to weeks inside the 2013 and 2018–19 federal shutdowns | strict xfail (2 cases) |
| F2 | low (note, for 02) | `record:dm_auction_dates` is one calendar of DE, GB and JP auctions for a hypothesis on `instruments: all` | note |
| F3 | low (note) | DE: an auction added mid-quarter would be dated at the previous quarter end | note |

## F1 (medium): the CFTC fallback can be weeks early in a shutdown

c198cce8 lets a week that the `cftc_release` calendar lacks fall back to Tuesday + 6 days, 18:00 New York (master's
rule). Before this commit it failed closed. CFTC published nothing during the federal shutdowns of 1–16 October 2013
and 22 December 2018 – 25 January 2019, and caught up over the following weeks. A calendar that misses those weeks is
exactly the case the fallback serves. Without a calendar entry:
- the report for Tuesday 2018-12-25 is declared known on **2019-01-02**, at least 26 days before CFTC could have
  published it;
- the report for 2013-10-01 is declared known on 2013-10-08.

Fix: no fallback for periods inside the shutdown windows (refuse, so the calendar must hold them), or date them after
the catch-up. Test: `test_f1_no_fallback_release_inside_a_cftc_shutdown`, with a ledger capture and an empty calendar.

## F2 (low, note for chat 02): one merged auction calendar

`record:dm_auction_dates` serves one name, `event:dmo_calendars:auction`, for German, UK and Japanese auctions.
02's B1 hypothesis on U_DMXUS3 uses `scheduled_window, instruments: all`, so a JGB auction opens a window on the
Bund and the gilt too. The mechanism is "futures cheapen into *their* auction". The events carry `country`, so 03
could serve `@country=DE|GB|JP`, and 02 could map each instrument to its own country.

## F3 (low, note): DE intra-quarter additions

The DE rule takes the quarterly calendar's publication (the end of the previous quarter) as the known day of every
auction in the file. An auction the Finanzagentur added or moved during the quarter would be dated too early. The GB
rule avoids this by using the per-auction announcement. A check is possible: compare each year's auctions with the
quarterly calendars in the press archive, or use the per-auction announcement (the Finanzagentur announces the terms
about a week before) as a floor.
