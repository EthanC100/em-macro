# Chat 04: review of chat 03's COT sources (1b2e2214)

Reviewer: chat 04, on master's request of 22 December 2026. The review covers claude/m03-data-fills @ 1b2e2214:
- the `cftc_disagg` / `cftc_tff` series_map;
- the new `ice_cot` source and layout;
- `_cot_nets`;
- `_cot_answer`.

It was checked against chat 02's `columns.py` (`cot_disagg`, `cot_tff`) at claude/m02-families @ 77006747, its
batch_01 B1-F09, and `instruments_draft.json`.

Tests: `tests/test_manhattan_cot_sources_review.py`. One test checks what is right; three findings are strict xfails
with 12 cases. It skips on this branch. On 1b2e2214: 1 passed and 12 xfailed; under `--runxfail`, 12 fail, each for
its stated reason. 03's own tests pass there: `test_manhattan_cot_sources.py` and `test_manhattan_ops_vintages.py`,
19 passed.

| # | severity | finding | test |
|---|---|---|---|
| D1 | medium | ICE Brent COT known Tuesday + 6 days: on a UK holiday Monday in Easter and Friday-Christmas weeks, before ICE can publish | strict xfail (4 weeks) |
| D2 | — | **withdrawn**: the panel inverts USD-based quotes, so every fx_spot pair is long the non-USD currency | plain test (+1) |
| D3 | low | an ICE file without the mapped market name parses to no rows, silently | strict xfail |

## Checked and correct

- **CFTC codes.** They agree with the CFTC contract market codes as I know them:
  - disaggregated: CL 067651, NG 023651, HO 022651, RB 111659, ZC 002602, ZS 005602, ZW 001602, KE 001612,
    CT 033661, SB 080732, KC 083731, CC 073732, LE 057642, HE 054642, HG 085692, SI 084691, GC 088691;
  - TFF: TU 042601, FV 044601, TY 043602, US 020601, EUR 099741, JPY 097741, GBP 096742, CHF 092741, CAD 090741,
    AUD 232741, NZD 112741.

  03 checked them on CFTC's public reporting API. ICE Brent is not in CFTC's reports; 06765T is NYMEX financial
  Brent. SEK and NOK have no TFF report, so they are `not_captured`, which is correct.
- **Unit and sign against 02's columns.py.** Both define (long − short) of the category divided by total open
  interest, as a fraction (0.10 = 10 points): mm is managed money, pm is producer/merchant, and leveraged funds are
  used for TFF. Futures-only rows only; ICE's `Combined` rows are skipped. The parser reads both the historical-file
  columns (`..._Long_All`) and the API's (`prod_merc_positions_long`). Commodities and Treasury futures: long = long
  the contract, the same as the panel.
- **CFTC known time.** The release date comes from the `cftc_release` calendar (Friday 15:30 ET, later after federal
  holidays). A period without a calendar entry raises `VintageError`. That fails closed, which covers the 2013 and
  2018–19 shutdown delays only if the calendar records the actual dates.
- **Keying.** `cot_disagg:mm:CO` → `cot_disagg:mm:B`, from `ice_cot` only. `cot_tff:FX_USDJPY` → `cot_tff:JPY`.
  A ref answers only with a name that some source writes.

## D1 (medium): ICE Brent COT can be declared known before ICE publishes

`ice_cot` has `release_lag_days=6` at 18:00 New York: Tuesday positions are known the following Monday. ICE publishes
on the Friday at 18:30 London, "subject to change due to public holidays". When the Friday and the Monday after it are
both England bank holidays, the earliest publication is the Tuesday, but the declared day is the holiday Monday.
This happens with Good Friday and Easter Monday, and when 25 December is a Friday (the 28th is the Boxing Day
substitute). Examples:

| Tuesday | declared known | earliest publication |
|---|---|---|
| 2016-03-22 | Mon 2016-03-28 18:00 NY (Easter Monday) | Tue 29th, 18:30 London |
| 2019-04-16 | Mon 2019-04-22 (Easter Monday) | Tue 23rd |
| 2015-12-22 | Mon 2015-12-28 (bank holiday) | Tue 29th |
| 2020-12-22 | Mon 2020-12-28 (bank holiday) | Tue 29th |

That is a one-day look-ahead, about once a year from 2011.

Fix, either:
- 7 days: Tuesday 18:00 New York is 23:00 London, after any Tuesday 18:30 London publication; or
- 6 days, with 7 in the weeks above, via a UK-holiday rule like `YEAR_END_LAG`.

The real publication days are not captured, so a declared conservative lag is the only defence.

Test: `test_d1_ice_cot_is_never_known_before_the_next_london_business_day`.

## D2: withdrawn (the premise was wrong)

**Withdrawn after master's check.** `hte/vendor_panel.py` (l. 497) inverts the return of every instrument not quoted in USD (`last / px − 1`), so FX_USDJPY's return is long the yen (`test_manhattan_hte_realdata.py:448`). Every fx_spot instrument is long the non-USD currency, as a CME futures long is. `sign_vs_panel` is +1 for all seven, and B1-F09 is right. The text below is kept as written, for the record.


CME's G10 currency futures are quoted in USD per unit of currency, so a leveraged-fund long in `cot_tff:JPY` is long
the yen. The panel's instruments follow H.10 quotes (`instruments_draft.json`, `quote_convention`):
- FX_EURUSD, GBPUSD, AUDUSD and NZDUSD are USD per currency: long = long the currency, the same sign as the futures;
- **FX_USDJPY, FX_USDCHF and FX_USDCAD are currency per USD: long = long the dollar**, the opposite sign.

Chat 02's B1-F09 (fx_daily, `series_ts`, zscore, sign "−": fade the crowd) maps `JPY: "cot_tff:JPY"` onto the JPY
instrument, which is FX_USDJPY. 02 has a per-instrument sign only for events (`quote_convention`), and `_cot_answer`
gives no orientation. So when speculators are crowded long yen, the hypothesis shorts FX_USDJPY. That is long the yen:
it follows the crowd in JPY, CHF and CAD while fading it in the other four. The family tests a mixture of the
hypothesis and its opposite.

Fix:
- 03 states the sign of each `cot_tff` series against the panel root. The test proposes `sign_vs_panel`: −1 for
  JPY, CHF and CAD, +1 for the rest. Alternatively, 03 serves the series already in panel orientation and names it
  so.
- 02 applies it (or declares a per-instrument sign for `series_ts`, as `quote_convention` does for events).

Test: `test_d2_cot_tff_states_its_sign_against_the_panel_instrument` (7 currencies).

## D3 (low): an unmatched ICE market name gives no rows, without an error

`ICE_COT_MARKETS` keys on the exact `Market_and_Exchange_Names` string `ICE Brent Crude Futures - ICE Futures Europe`.
A file in which the name differs, for example after a rename by ICE or in an older year, parses to `[]`. The capture
then records an empty vintage, and the Brent families read nothing. Fix: refuse a file in which no mapped market
appears (`VintageError`), as the layout checks already do for missing columns. The CFTC files skip unmapped codes by
design, but would also benefit from the same "at least one mapped row" check. Test:
`test_d3_an_ice_file_without_the_mapped_market_is_refused`.

**To verify, source needed:**
- the exact Brent market string and column names in ICE's COTHist files across 2011–2019, read from the files;
- ICE's publication day in Easter and Christmas weeks (D1 assumes Tuesday at the earliest).

## Confirm of 5fcf7140

I ran my tests on 5fcf7140 with every xfail mark removed, and all pass. 03's own tests pass too.
- D1: ICE Brent is now known the Tuesday after, 18:00 New York. The Tuesday 2016-03-22 report is known on
  2016-03-29.
- D2 (withdrawn): `sign_vs_panel` is +1 for all seven currencies.
- D3: a file without the mapped market is refused.

The test file here now follows 03's copy, with no marks.
