# Lag audit: declared lags against what each source shows live

**Status:** 23 December 2026, worker 03, for master. Script: `scripts/manhattan_lag_audit.py`. Rerun it with
`python scripts/manhattan_lag_audit.py --md OUT --json OUT`; it exits non-zero on a look-ahead.

## 1. What is checked

The audit covers every served source whose availability comes from a declared lag, meaning its rows carry no
release date (`vintages.NO_RELEASE_IN_ROW` layouts, including a release calendar's fallback lag). Each is fetched
live through its forward plan (`forward_capture`), and two checks run:

- **Look-ahead.** The first period not yet in the live file must not be declared known (`vintages.lag_days`) before
  the fetch day. Declared known on the fetch day itself is flagged "same day".
- **Publication.** Where the file states when it was published (the SNB portal's `PublishingDate`), the newest
  period must not be declared known before that day.

Sources whose rows carry their own release are not lag-declared, so they are out of scope:
- FRED via first sighting;
- canonical files (BOT, DANE, Cleveland, GDPNow, NBS);
- OECD editions;
- the BIS weights (`BIS_EER_PUBLISHED`);
- events.

The script lists them (`not_applicable()`).

## 2. Findings and fixes (23 December 2026)

| source | found | fix |
|---|---|---|
| `boe_glc_2y` (y2:GB) | The newest day in the latest file was 17 December, so the 18th was not out after 5 days. The next-day lag was **look-ahead** | Lag 14 calendar days (at least 8 sessions) |
| `boc_2y`, `riksbank_2y`, `norges_zc_2y`, `ecb_yc_2y` | At about 07:40 UTC the previous day was not yet out. A next-day lag rests on a same-day publication before the US close, which could not be checked from here | Lag 2 days: one session of margin |
| `imf_il_reserves` (fx_reserves, 11 economies) | CO and PE were 11 months behind, CL/KR/TW 3 months (chat 04's M1) | One source per economy, lag = months behind + 1 month, + 1 session |
| `snb_2y` | Republished monthly (`PublishingDate` 1 December for November) | Month end + 5 sessions (fixed in 2de80919) |
| `imf_ctot` | Newest month July, 4.7 months behind | Six months + 5 sessions (fixed in 2de80919) |
| `mof_jgb_2y_hist`, `rba_2y_hist` | History files (one refreshed monthly, one a static 1995-2013 archive) | Not look-ahead: the current values come from `mof_jgb_2y` and `rba_2y`, both checked ok |
| `ice_cot` | The yearly CSV's newest week was 3 November | Not a lag error: ICE publishes the weekly report every Friday (the 7-day lag dates that). Forward capture of the weekly page is a gap (FORWARD_CAPTURE_AUDIT.md) |

These sources show **no look-ahead**:
- CFTC (TFF and disaggregated);
- the IMF aggregators (CTOT, QNEA, ER, BoP, per-economy reserves);
- the 2-year yields of JP, AU (current), DE, CH;
- MoF's weekly bond flows (`jp_mof_flows`: its release days come from MoF's schedule, and the fallback for weeks before the first capture is 10 days, or 21 over Japan's long holidays, `vintages.SEASON_LAG`);
- the GPR index, SNB balance sheet and sight deposits, Riksbank balance sheet, CPC ONI and primary dealers.

## 3. The run after the fixes (23 December 2026, 87 series in 35 sources, look-ahead 0, fetch failures 0; `jp_mof_flows` added in chunk 5, ok)

| source | series | newest period (23 Dec 2026) | published (stated) | first unpublished | declared known | status |
|---|---:|---|---|---|---|---|
| `boc_2y` | 1 | 2026-12-21 |  | 2026-12-22 | 2026-12-24 | ok |
| `boe_glc_2y` | 1 | 2026-12-17 |  | 2026-12-18 | 2027-01-01 | ok |
| `buba_10y` | 1 | 2026-12-22 |  | 2026-12-23 | 2026-12-24 | ok |
| `cftc_disagg` | 34 | 2026-12-16 |  | 2026-12-23 | 2026-12-30 | ok |
| `cftc_tff` | 11 | 2026-12-16 |  | 2026-12-23 | 2026-12-30 | ok |
| `cpc_cdd` | 1 | 2026-12-19 | 2026-12-21 (Last-Modified) | 2026-12-26 | 2026-12-30 | ok (chunk 5; lag 4 days) |
| `cpc_hdd` | 1 | 2026-12-19 | 2026-12-21 (Last-Modified) | 2026-12-26 | 2026-12-30 | ok (chunk 5; lag 4 days) |
| `cpc_oni` | 1 | 2026-10-01 |  | 2026-11-01 | 2027-03-31 | ok |
| `czso_cpi` | 1 | 2026-11-01 |  | 2026-12-01 | 2027-01-25 | ok (chunk 10; month end + 15 sessions) |
| `ecb_yc_2y` | 1 | 2026-12-21 |  | 2026-12-22 | 2026-12-24 | ok |
| `gpr_daily` | 1 | 2026-12-21 |  | 2026-12-22 | 2026-12-29 | ok |
| `ice_cot` | 2 | 2026-11-03 |  | 2026-11-10 | 2026-11-17 | reviewed: the yearly CSV is a compilation ICE refreshes i... |
| `imf_bop_ca` | 1 | 2026-04-01 |  | 2026-07-01 | 2027-01-30 | ok |
| `imf_ctot` | 7 | 2026-07-01 |  | 2026-08-01 | 2027-03-05 | ok |
| `imf_er_q` | 2 | 2026-04-01 / 2026-07-01 |  | 2026-07-01 / 2026-10-01 | 2027-01-30 / 2027-05-02 | ok |
| `imf_il_reserves_br` | 1 | 2026-11-01 |  | 2026-12-01 | 2027-03-01 | ok |
| `imf_il_reserves_cl` | 1 | 2026-09-01 |  | 2026-10-01 | 2027-03-01 | ok |
| `imf_il_reserves_co` | 1 | 2026-01-01 |  | 2026-02-01 | 2027-03-01 | ok |
| `imf_il_reserves_id` | 1 | 2026-10-01 |  | 2026-11-01 | 2027-03-01 | ok |
| `imf_il_reserves_in` | 1 | 2026-10-01 |  | 2026-11-01 | 2027-03-01 | ok |
| `imf_il_reserves_kr` | 1 | 2026-09-01 |  | 2026-10-01 | 2027-03-01 | ok |
| `imf_il_reserves_mx` | 1 | 2026-11-01 |  | 2026-12-01 | 2027-03-01 | ok |
| `imf_il_reserves_pe` | 1 | 2026-01-01 |  | 2026-02-01 | 2027-03-01 | ok |
| `imf_il_reserves_ph` | 1 | 2026-10-01 |  | 2026-11-01 | 2027-03-01 | ok |
| `imf_il_reserves_th` | 1 | 2026-11-01 |  | 2026-12-01 | 2027-03-01 | ok |
| `imf_il_reserves_tw` | 1 | 2026-09-01 |  | 2026-10-01 | 2027-03-01 | ok |
| `imf_qnea_gdp` | 2 | 2026-07-01 |  | 2026-10-01 | 2027-05-02 | ok |
| `jp_mof_flows` | 1 | 2026-12-12 | 2026-12-17 (Final Update) | 2026-12-19 | 2027-01-09 (fallback; MoF's schedule says 2026-12-24) | ok |
| `ksh_cpi` | 1 | 2026-11-01 | 2026-12-08 (Last updated) | 2026-12-01 | 2027-01-25 | ok (chunk 8; month end + 15 sessions) |
| `nrcs_snotel` | 1 | 2026-12-20 |  | 2026-12-27 | 2026-12-28 | ok (chunk 9; Sunday value, known Monday) |
| `nyfed_acm` | 30 | 2026-12-21 |  | 2026-12-22 | 2027-01-26 | ok (chunk 5; declared lag 35 days) |
| `mof_jgb_2y` | 1 | 2026-12-22 |  | 2026-12-23 | 2026-12-24 | ok |
| `mof_jgb_2y_hist` | 1 | 2026-11-30 |  | 2026-12-01 | 2026-12-02 | reviewed: the history file is refreshed monthly; the curr... |
| `norges_zc_2y` | 1 | 2026-12-21 |  | 2026-12-22 | 2026-12-24 | ok |
| `nyfed_pd` | 1 | 2026-12-09 |  | 2026-12-16 | 2026-12-24 | ok |
| `rba_2y` | 1 | 2026-12-16 |  | 2026-12-17 | 2026-12-29 | ok |
| `rba_2y_hist` | 1 | 2013-05-17 |  | 2013-05-18 | 2013-06-14 | reviewed: the 1995-2013 archive (static); y2:AU from 2013... |
| `riksbank_2y` | 1 | 2026-12-21 |  | 2026-12-22 | 2026-12-24 | ok |
| `riksbank_bs` | 1 | 2026-12-15 |  | 2026-12-22 | 2026-12-29 | ok |
| `snb_2y` | 1 | 2026-11-30 | 2026-12-01 | 2026-12-01 | 2027-01-08 | ok |
| `snb_bs` | 1 | 2026-10-01 | 2026-11-30 | 2026-11-01 | 2027-01-04 | ok |
| `snb_sight` | 1 | 2026-12-18 | 2026-12-21 | 2026-12-25 | 2026-12-28 | ok |
| `usdm_drought` | 3 | 2026-12-15 |  | 2026-12-22 | 2026-12-24 | ok (chunk 6; Tuesday map, Thursday release) |
