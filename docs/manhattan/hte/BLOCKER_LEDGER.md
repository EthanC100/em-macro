# Blocker ledger: every remaining unserved reference (chat 03 with chat 02; master, 23 December 2026)

Each remaining unserved reference of chat 02's snapshot (`tests/data/chat02_refs_601d746.json`, 1,462 references)
is in exactly one bucket. Regenerate the reference list with `python scripts/manhattan_coverage_table.py`.
Executable counts are chat 02's census m02-bind/1 (dense; served refs at chat 03's c7730a8; chat 02 resends after
4b7ffb5f/b80f500c): **1,176,480 registered; 948,192 convert after the re-export.**

Buckets:
- **S, structural:** the data cannot be served point in time from a free automated source; the reason is the
  catalogue's (`source_catalogue.STRUCTURAL_REASONS`, `licensed`, `manual_capture: no automated free point-in-time
  source`, no HTE domain). Chat 02's SR/1 restricts where its rule allows.
- **E, Ethan-actionable:** one step by Ethan unblocks it (a free key, a manual download, a terms read); the step is
  written out.
- **R, awaiting the Norgate re-export:** served by the catalogue, blocked only because a root is not in the 2026-11
  export.

Not counted: 56 rows of chat 02's own characteristic strings (`coskew252:FX_*`, `idvol63:*`, `resmom:*`, `ret5:*`),
which its converter computes.

## Served since chat 02's census (its blocks drop on refresh)

| family | key | executables |
|---|---|---:|
| B2-F56 | record:mining_tax_dates (Peru added) | 4,608 |
| B2-F54 | industrial_production:CO (DANE vintages from 2006) | part of 3,840 (TH is S) |
| B1-F05 | tot_index (IMF CTOT, flagged low-revision) | 1,920 |
| B1-F39 | record:gold_festival_dates (all three festivals) | 1,728 |
| B1-F18 | record:opec_dates | 576 |
| (fx_reserves) | fx_reserves: all 11 (IMF International Liquidity, latest-only, flagged low-revision (stock); master's L2) | see 02's census |
| (cb_balance_sheets) | cb_balance_sheets:snb_rel and :riks_rel (SNB snbbipo monthly from 1996; Riksbank weekly report from 1999; latest-only, flagged low-revision (stock); master's L3). boe_rel stays unserved: the Bank Return (RPWB75A) ends 24 September 2014 and the Weekly Report has no total-assets line | see 02's census |
| B2-F53 | current_account:TH (BOT first-release vintages from 2006, master's revised L1 guard; GDP denominator latest-only, flagged) | part of 2,880 (CO is S) |

## S: structural

| refs | n | reason | executables (02) |
|---|---:|---|---:|
| cot_tff: SEK, NOK, FX_USDSEK, FX_USDNOK | 4 | not_published (no CFTC TFF report for SEK or NOK futures) | 3,312 (B1-F09, B8-F295) |
| industrial_production:TH | 1 | no_pit_source (OIE's MPI latest-only and rebased; proxy rejected, 02-D27) | part of 3,840 (B2-F54) |
| cb_balance_sheets:boe_rel | 1 | no_pit_source (no free weekly BoE total assets 2014-2019: RPWB75A ends September 2014, the Weekly Report has no total; master) | see 02's census |
| current_account:CO | 1 | no_pit_source (BanRep releases archived 2001-2005 and 2014-2019 only; bot challenge) | part of 2,880 (B2-F53; TH served since L1) |
| record:index_inclusion_dates | 1 | no_complete_free_archive (no free provider archive; a partial table would bias) | 3,456 (B1-F06) |
| record:syndication_dates | 1 | mechanism_needs_unavailable_mandate_dates (mandate dates only for Ireland) | 1,200 (B2-F75) |
| roots outside the subscription: ALI, JB, LBS (e.g. norgate_cumret:HG_minus_ALI, TY_vs_world_mtd) | 2 refs here | not in subscription (no substitution; a reduced universe is a new hypothesis) | 44,832 after the re-export (today ALI 18,432, JB 12,480, LBS 5,280) |
| em_real_5y (9), rrr_changes (9), em_fx_spot (9) and the EM-rates entities | 27+ | no HTE domain (03-D9): read only by EM-swap hypotheses | 58,944 |
| rate_diff_2y: BR, PL, ZA | 3 | no free official daily 2-year series (BR, PL; ZA after master's L4 search: SARB's API has benchmark bonds for recent years only) | part of 2,880 (B1-F11) |
| eq_bond_qtd, levetf_rebalance, MSCI (B2-F68) | 5+ | licensed | 27,024 |
| no_free_fixing (e.g. fx_exporter_basket) | | no_free_fixing (CLP has no free daily fixing) | 1,536 |
| no_adapter | | no_adapter | 960 |
| seasonality beyond the warm-up (B7-F270) | | long-history engine only (02-D24) | 6,912 |

**Manual capture: no automated free point-in-time source** (bucket S; 61,680 executables in all, chat 02's
census), each with a candidate source for a later pass:

| refs | n | candidate source for a later pass |
|---|---:|---|
| foreign_bond_holdings: BR CL CO CZ HU ID KR MX PL TH ZA | 11 | debt offices' and central banks' monthly non-resident holdings tables (e.g. Indonesia DJPPR, Bank of Korea, Banxico); US Treasury TIC for the US side only |
| foreign_equity_netbuy: ID IN KR PH TH TW | 6 | exchanges' daily foreign net-buy statistics (KRX, TWSE, IDX, NSDL/SEBI FPI, PSE, SET) |
| dividend_calendar: ID IN KR PH TH TW | 6 | exchange disclosure systems (KRX KIND, TWSE MOPS, IDX, BSE/NSE, PSE EDGE, SET) |
| ext_debt_service: BR ID TR ZA | 4 | World Bank IDS / QEDS (latest-only) and central banks' external-debt releases |
| fiscal_balance: MX ZA | 2 | SHCP monthly public-finance reports (MX), National Treasury monthly statements (ZA), dated releases |
| bcom_weight_change: 17 roots | 17 | Bloomberg's annual BCOM target-weight press releases (about 8, 2012-2019; terms for collection unchecked) |
| certified_stocks: CC KC SB | 3 | ICE certified stocks (login, paid) |
| exchange_stocks: ALI GC HG SI | 4 | CME daily warehouse reports for COMEX metals (free; no adapter yet); ALI outside the subscription |
| cb_balance_sheets: boe_rel riks_rel snb_rel | 3 | BoE, Riksbank and SNB balance-sheet files (manual downloads) |
| record:em_auction_dates | 1 | EM debt offices' auction calendars (one site per country) |
| record:jp_lifer_plan_dates | 1 | Japanese life insurers' plan announcements (judgement rule) |

## E: Ethan-actionable

| refs | n | step | executables (02) |
|---|---:|---|---:|
| rate_diff_2y:NZ | 1 | In a browser open rbnz.govt.nz, Statistics, Exchange and interest rates, Wholesale interest rates (table B2). Download `hb2-daily.xlsx` (and any historical daily file) **unchanged**; sheet "Data", group "Secondary market government bond yields", series "2 year" (write its series id in the capture note). Hand the files to the sealed runner's manual capture as latest-only, with the download date; repeat weekly for the current end. The site refuses scripted access, and no free mirror carries the 2-year. | part of 2,880 (B1-F11; NZ on G10FX9) |
| rate_diff_2y: KR, TH, CL, MX, CZ | 5 | Register free API keys: BOK ECOS (KR), BOT API (TH), BCCh (CL, registration), Banxico SIE token (MX), CNB ARAD (CZ). Keys go in the environment's network secrets, never the repository (ETHAN_FREE_KEYS.md). | part of 2,880 (B1-F11) |
| rate_diff_2y:CO | 1 | BanRep's daily TES zero-coupon curve (pesos, from January 2003) refuses scripted access. In a browser open banrep.gov.co, Estadísticas, Tasas de interés, "Tasas cero cupón TES" (curva spot), download every series **unchanged** (pesos; the betas file if offered), and hand it to the sealed runner's manual capture as latest-only with the download date. The 2-year comes from the Nelson-Siegel betas. | part of 2,880 (B1-F11) |
| rate_diff_2y:HU | 1 | Searched 23 December 2026: AKK's benchmark-yield page is now `akk.hu/en/statistics/yields-indices-market-turnover/benchmark-yields` (HU: `/hu/statisztika/hozamok-indexek-forgalmi-adatok/referenciahozamok`). Its table loads from AKK's internal data service (`/xpose3-dwh/data?query=getBenchmark`), which answers 404 to scripts on every public host, and the call embedded in the page is dated 23 January 2025. Step: in a browser open that page, set the date range from 2005 to today, and check that the newest date is recent. If it stops at January 2025, tell chat 03: HU has no free source and stays blocked. Otherwise export the table **unchanged** with the grid's export or context menu (CSV or XLSX), and note the column holding the 2-year benchmark (tenor `2 év` / `2 years`, average yield). Hand the file to the sealed runner's manual capture as latest-only, with the download date. Repeat weekly for the current end. | part of 2,880 |
| rig_counts: oil, gas | 2 | Baker Hughes refuses automated fetches: download the weekly archive workbook by hand; it is captured as canonical_vintage, used from the next trading day after Friday 13:00 ET. | in manual_capture |
| tfx_retail_fx (8) | 8 | Read TFX's terms for the Click 365 open-position history before a capture (03-D12). | in manual_capture |
| record:dm_auction_dates, GB part (served) | 0 | Read the UK DMO's terms of use before the first GB capture (the page is behind a bot check). | 0 |

## R: awaiting the Norgate re-export

Served by the catalogue; 311,664 executables blocked today, attributed to the first missing root of each row (chat
02): ZT 125,136; ZF 56,496; ZN 48,960 (+576 B1-F22); CGB 13,392; XT 12,960; C 12,768; FGBS 8,928; TY_M1M2 4,608;
DU_M1M2 4,608; OJ 4,608; RC 4,320; W 4,320; ZO 4,320; DC 3,360; ZQ2 2,304. After the re-export, rows that also hold
JB show JB as their remaining (structural) block.
