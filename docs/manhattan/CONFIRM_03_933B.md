# Chat 04: confirm of chat 03's 933bb735 and c7730a86

Reviewer: chat 04, on master's request of 23 December 2026, at claude/m03-data-fills @ c7730a86.

Tests: `tests/test_manhattan_confirm_03_933b.py`. Three tests check what is right, and H1 is a strict xfail. It skips
on this branch. On c7730a86: 3 passed and 1 xfailed; under `--runxfail`, H1 fails as stated. 03's own tests pass
there (BIS, calendar adapters, declared names, record calendars: 28 passed).

**Checked and correct:**
- **BIS parser on the real file.** I ran `bis_eer_rows` on the current `weightsb.xlsx`, fetched read-only from
  bis.org and not committed. It has ten sheets, 1993_1995 to 2020_2022, each with an "In the EER for" header and an
  XM row and column. Non-euro economies carry the euro area in XM, with the member columns empty, so there is no
  double count. Every renormalised row sums to 1.
- **Publication dates.** Each vintage is released on a dated notice or later:
  - 1993–2001: 2006-03-31;
  - 2002–2010: 2011-12-17;
  - 2011–13: 2015-11-20;
  - 2014–19: 2023-01-26.

  Undated vintages ride with the next dated one, which can only make them later. 2020–22 is not used.
- **Pre-2006 flag.** Rows before 2006-03-31 read `eer_weight_first`, the 1999–2001 set, under a separate name and
  flagged `pre_publication`. Its weights are as revised (`vintage`), as master decided.
- **ECB purchase calendar.**
  - Each of the seven decisions matches the horizon it announced: Mar 2015–Sep 2016, then to Mar 2017, the
    Apr 2016 pace change, Apr–Dec 2017, Jan–Sep 2018, Oct–Dec 2018, and open-ended from Nov 2019.
  - Every month is known before its first day.
  - There are no events for Jan–Oct 2019, when there were reinvestments only.
  - Open-ended months after Nov 2019 are known on the last weekday of the month before.
- **C3.** `serving_events` runs every producer in `DERIVED_EVENT_PRODUCERS`, and its keys equal
  `DERIVED_EVENT_SOURCES`. The real-mode patch is a draft, not applied, as stated.

| # | severity | finding | test |
|---|---|---|---|
| H1 | medium | the partner set is 02's 14 ref currencies + US; 02's definition is "the H.10 set and the US", which includes China | strict xfail |
| H2 | low (note) | `pace_bn` is the pace of the first decision covering a month; the March 2016 increase to 80 bn never appears | note |

## H1 (medium): China is dropped from the partner set

`EER_PARTNERS` holds AU, BR, CA, CH, XM, GB, IN, JP, KR, MX, NO, NZ, SE, ZA and US: the currencies of 02's
`h10_logfx:partners` refs plus the US. 02's `columns.partners` defines the weights "over the partners in the H.10
set and the US". The H.10 release also covers CNY, HKD, TWD, SGD, MYR, THB, DKK and LKR.

On the real file, China's BIS weight in 2017–19 is 23% for the US, 32% for Japan and 13% for the UK. Renormalising
without it inflates every other partner's share. For example, the US weight on MX becomes 0.215 and on CA 0.175.

So the served index is not the one 02 defined. Either:
- add the H.10 areas the BIS matrix holds (CN, HK, TW, SG, MY, TH, DK); this needs their H.10 dh_j, which the
  panel has as FX views; or
- 02 restates the definition as its refs' currencies.

That choice belongs to master and 02. Test: `test_h1_the_partner_set_is_the_h10_set_02_defines`.

## H2 (low, note): pace attribute

Each month keeps the attributes of the first decision that covered it. For April 2016 – March 2017 that is 60 bn,
from the decisions of 22 January and 3 December 2015, although the decision of 10 March 2016 raised the pace to
80 bn from April 2016. This is correct point-in-time for the month's existence, but `pace_bn` is stale from
10 March 2016. 02's B3-F197 reads only the calendar, so nothing uses `pace_bn` today. If it is ever used, store a new
version on each pace decision.
