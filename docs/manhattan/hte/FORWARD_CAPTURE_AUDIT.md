# Forward-capture audit: can every screened source be observed after freeze?

**Status:** 23 December 2026, worker 03, for master. Basis: chat 02's per-source counts. These are 967,056 screened
executables that convert after the re-export (dense, m02-bind/1, at 1cdda9bc), kept in
`tests/data/chat02_source_counts_1cdda9bc.csv`. An executable that reads several sources counts under each of them.

**Built:** `manhattan/ops/forward_capture.py`. It has a plan per source, converters, a check that fails closed, and
the capture itself. **Unapplied:** `docs/manhattan/ops/drafts/runner-forward-capture.patch`, the nightly runner hook.
To regenerate the table below, run `python scripts/manhattan_forward_capture_audit.py [--gaps]`. Nothing here touches
a protected path.

## 1. The answer in five lines

1. **Before this round, no screen source had a forward capture.** The nightly runner (`ops.runner`) fetches only
   `ops.data.SOURCES`: the synthetic source and three FRED FX series. The screen's 80 declared sources in
   `ops.vintages` had parsers and first-seen replay, but no fetcher.
2. **Now 53 sources are automatic**, and each one passed a live fetch, conversion and `check` on 22-23 December 2026.
   That covers 41 of the 82 sources the screen reads, and **343,056** executable-reads.
   - **Still gaps:** 31 sources, **168,000** reads. Each needs a converter, a page fetch for an existing parser, or a
     free key.
   - **Need a person:** 10 sources, **68,976** reads. These are manual events, yearly rule checks and reference tables.
3. **Price inputs sit outside `ops.vintages`.**
   - 290,544 executables read only Norgate prices (licensed; the iMac's nightly export).
   - 79,776 read the H.10 fx_spot panel (`marketdata.spot_capture`, run on the iMac as backfill).
   - Neither has a scheduled forward capture in this repository. Both need the iMac's nightly job (section 5).
4. **The forward evaluator does not read any of this yet.**
   - `ops.runner` evaluates route-A executables compiled over `ops.data` sources (`ops.compiler`, `ops.forward`).
   - No forward path runs an HTE screen executable (a vendor panel plus `hte.declared` over `ops.vintages`
     captures).
   - Capturing is necessary, not sufficient. An enrolled screen family starves until that evaluator exists (section 5).
5. **The live checks found two look-ahead errors in served lags and two wrong FRED ids.** All four are fixed in this
   commit (section 4).

## 2. What "captured forward" means here, per source

- **First-seen stamping.**
  - `capture` hands the bytes to `vintages.capture_vintage_intent` or `capture_event_intent`, with the retrieval time.
  - Replay makes a value available at max(release, first sighting), as for the history.
  - The FRED converter (keyless `fredgraph.csv`) sets each row's `realtime_start` to the day it was seen. A value
    dated ahead, such as IORB's next day, gets its own date instead. Both are conservative.
  - Versioned sources add a vintage only when the value changes, so nightly fetches of an unchanged file add nothing.
- **Fails closed.** `check` refuses a capture in three cases:
  - the layout check fails (`VintageError`);
  - the file has no rows;
  - a series the source maps, or the plan expects, is missing. A renamed column or key would otherwise just give
    fewer rows. For example, the OECD plan expects all 21 current-account economies.

  A refusal is recorded as `forward_capture_failed` with `{source, asof, reason}`, where the reason is a class only
  (`format`, `missing`, an exception name), never a value. The health record lists the source in `forward_failed`.
- **Stale files.** A file whose newest period is older than the plan's `max_age_days` is still captured, and the
  source is listed in `forward_stale`. That separates a source that has stopped updating from one that has changed
  format.
- **Cadence.**
  - Nightly and weekly plans are fetched every run or every Monday.
  - Monthly plans are fetched on the first weekdays of the month and every Monday, so a missed run costs a week at
    most.
  - Per-event and person plans are not fetched (`FC.human_queue()` lists them).
- **Politeness.**
  - Every automatic plan is keyless and uses HTTPS only.
  - The User-Agent names the client (`manhattan-forward-capture/1`). FRED refuses unknown agents, so its plans send
    Python's own. No plan imitates a browser.

## 3. Every source, ranked by the executables that read it (regenerated after chunk 4, 23 December 2026)

Gaps are marked **gap**. "A person" lists what the person does and how often.

| executables | source | route | forward state | missing | what a person does |
|---:|---|---|---|---|---|
| 38,400 | `fred_empire` | fetch_convert | automatic (live-checked) |  |  |
| 38,400 | `fred_payems` | fetch_convert | automatic (live-checked) |  |  |
| 38,400 | `fred_philly` | fetch_convert | automatic (live-checked) |  |  |
| 38,400 | `fred_sloos` | fetch_convert | automatic (live-checked) |  |  |
| 28,032 | `cb_decisions` | adapter | automatic (live-checked) |  | each December, add the BoC's next-year fixed announcement dates (calendar_adapters.BOC_FADS, from the BoC's schedule release); after each ECB decision that changes net asset purchases, add its row to ECB_PSPP_DECISIONS (purchases ended in 2022) |
| 27,984 | `rule_calendars` | rule | a person (annual) |  | each January, check that the rule (statute, exchange or agency schedule) still holds for the year; add the year's rows to reference/gold_festivals.csv and sunat_annual_return.csv (SUNAT's resolution, published each December or January) |
| 19,200 | `oecd_mei_revisions` | fetch | automatic (live-checked) |  |  |
| 17,280 | `eia_wpsr` | adapter | **gap** | a free EIA API key, and a converter to the weekly_table columns |  |
| 17,280 | `fred_icsa` | fetch_convert | automatic (live-checked) |  |  |
| 14,160 | `commodity_policy_events` | manual | a person (per event) |  | apply EVENT_COLLECTION_RULES_DRAFT.md each week: record each qualifying first public statement (Ethan approves the rule first) |
| 10,368 | `cftc_disagg` | fetch_convert | automatic (live-checked) |  |  |
| 10,368 | `ice_cot` | fetch | automatic, **stale at check** | newest week 3 November 2026 on 22 December |  |
| 9,936 | `fred_dgs2` | fetch_convert | automatic (live-checked) |  |  |
| 9,600 | `agency_ratings` | manual | a person (per event); **blocked** | licence of the history unchecked (MANUAL_EVENT_SOURCES) | capture each sovereign rating action from the agency's press release the day it is issued (about 2-6 a month across the countries) |
| 9,600 | `fred_wresbal` | fetch_convert | automatic (live-checked) |  |  |
| 8,928 | `cftc_tff` | fetch_convert | automatic (live-checked) |  |  |
| 8,640 | `cleveland_nowcast` | fetch_convert | automatic (live-checked) |  |  |
| 8,640 | `fred_t10yie` | fetch_convert | automatic (live-checked) |  |  |
| 8,160 | `usda_esr` | none | **gap** | to build: no forward adapter; the historical file is a canonical CSV assembled for the real run (FAS ESR API: free key) |  |
| 7,680 | `fred_swpt` | fetch_convert | automatic (live-checked) |  |  |
| 7,680 | `nbs_pmi` | adapter | automatic (live-checked) |  |  |
| 7,488 | `eia_storage` | adapter | **gap** | a free EIA API key, and a converter to the weekly_table columns |  |
| 7,488 | `nyfed_acm` | fetch_convert | automatic (live-checked) |  |  |
| 6,912 | `fred_dcoilwtico` | fetch_convert | automatic (live-checked) |  |  |
| 6,336 | `nass_crop_progress` | fetch | **gap** | a free NASS Quick Stats key (ETHAN_FREE_KEYS.md) |  |
| 5,856 | `fred_dgs10` | fetch_convert | automatic (live-checked) |  |  |
| 5,760 | `bis_eer_weights` | fetch | automatic (live-checked) |  |  |
| 5,568 | `usda_ams` | none | **gap** | to build: no forward adapter; the historical file is a canonical CSV assembled for the real run (MyMarketNews API: free key) |  |
| 5,184 | `fred_dfii10` | fetch_convert | automatic (live-checked) |  |  |
| 5,136 | `treasury_ops` | adapter | automatic (live-checked) |  |  |
| 4,800 | `fred_houst` | fetch_convert | automatic (live-checked) |  |  |
| 4,800 | `fred_mortgage30us` | fetch_convert | automatic (live-checked) |  |  |
| 4,608 | `fred_iorb` | fetch_convert | automatic (live-checked) |  |  |
| 4,608 | `fred_sofr` | fetch_convert | automatic (live-checked) |  |  |
| 4,608 | `imf_iip` | adapter | automatic (live-checked) |  |  |
| 4,320 | `buba_10y` | fetch_convert | automatic (live-checked) |  |  |
| 4,320 | `fred_baa10y` | fetch_convert | automatic (live-checked) |  |  |
| 4,320 | `fred_dgs5` | fetch_convert | automatic (live-checked) |  |  |
| 4,320 | `fred_stlfsi4` | fetch_convert | automatic (live-checked) |  |  |
| 4,320 | `gpr_daily` | fetch_convert | automatic (live-checked) |  |  |
| 4,032 | `fred_dtwexbgs` | fetch_convert | automatic (live-checked) |  |  |
| 3,888 | `cpc_cdd` | fetch | automatic (live-checked) |  |  |
| 3,888 | `cpc_hdd` | fetch | automatic (live-checked) |  |  |
| 3,840 | `dane_emm` | adapter | automatic (live-checked) |  |  |
| 3,840 | `energy_events` | manual | a person (per event) |  | capture each DoE SPR notice of sale and BSEE storm shut-in report when issued (a few a year) |
| 3,840 | `nyfed_pd` | adapter | automatic (live-checked) |  |  |
| 3,744 | `us_release_calendar` | adapter | automatic (live-checked) |  | CPI and employment release dates (ust_announcement kinds cpi, employment): each December, enter BLS's next-year schedule, until a free FRED key lets the releases API do it |
| 3,456 | `cpc_oni` | fetch | automatic (live-checked) |  |  |
| 3,456 | `usdm_drought` | adapter | automatic (live-checked) |  |  |
| 3,360 | `issuance_events` | manual | a person (per event) |  | capture each sovereign eurobond pricing from the issuer's press release (about 1-4 a month) |
| 3,360 | `nhc_events` | adapter | **gap** | to build: a page fetch for the adapter (the parser exists and is tested) (calendar_adapters.nhc_landfalls reads the advisories; June-November) |  |
| 3,168 | `fiscal_auctions` | fetch_convert | automatic (live-checked) |  |  |
| 3,072 | `china_events` | manual | a person (per event) |  | capture each China reserve cotton auction notice and GACC's annual release calendar (published each December) |
| 2,880 | `alfred_cpi` | fetch_convert | automatic (live-checked) |  |  |
| 2,880 | `alfred_unrate` | fetch_convert | automatic (live-checked) |  |  |
| 2,880 | `atl_gdpnow` | fetch_convert | automatic (live-checked) |  |  |
| 2,880 | `cpi_vintages` | none | **gap** | to build: no forward adapter; the historical file is a canonical CSV assembled for the real run (the US rows can come from ALFRED as alfred_cpi does; other countries need their statistics offices' release pages) |  |
| 2,880 | `fred_wshosho` | fetch_convert | automatic (live-checked) |  |  |
| 2,880 | `gacc_imports` | none | **gap** | to build: no forward adapter; the historical file is a canonical CSV assembled for the real run (GACC's site refuses scripts) |  |
| 2,880 | `jp_mof_intervention` | manual | a person (monthly) |  | at each month end (and each quarterly release), capture MoF's intervention totals page with its release date |
| 2,880 | `nass_cattle_on_feed` | fetch | **gap** | a free NASS Quick Stats key (ETHAN_FREE_KEYS.md) |  |
| 2,400 | `fred_wmtsecl1` | fetch_convert | automatic (live-checked) |  |  |
| 2,400 | `jp_mof_flows` | fetch_convert | automatic (live-checked) |  |  |
| 2,400 | `snb_sight` | fetch | automatic (live-checked) |  |  |
| 2,400 | `usda_wasde` | adapter | automatic (live-checked) |  |  |
| 2,160 | `nrcs_snotel` | adapter | automatic (live-checked) |  |  |
| 1,920 | `alfred_gdp` | fetch_convert | automatic (live-checked) |  |  |
| 1,920 | `fred_walcl` | fetch_convert | automatic (live-checked) |  |  |
| 1,920 | `imf_ctot` | fetch | automatic (live-checked) |  |  |
| 1,920 | `nass_hogs_pigs` | fetch | **gap** | a free NASS Quick Stats key (ETHAN_FREE_KEYS.md) |  |
| 1,728 | `norges_fx` | manual | a person (monthly) |  | on the last business day of each month, capture Norges Bank's FX purchase announcement for the next month |
| 1,200 | `cme_margins` | manual | a person (per event); **blocked** | CME's advisory notices page refuses scripts (Akamai) | after each CME Clearing performance-bond advisory for a mapped root, capture the advisory (effective and announcement dates); about 2-6 a month across roots |
| 1,152 | `commodity_calendar` | reference_table | a person (per event); **blocked** | WASDE dates: to build: a page fetch for the adapter (the parser exists and is tested) | after each OPEC (and OPEC+) meeting, add its row to reference/opec_meetings.csv with the press-release URL; WASDE dates as usda_wasde |
| 960 | `boc_2y` | fetch | automatic (live-checked) |  |  |
| 960 | `boe_glc_2y` | fetch | automatic (live-checked) |  |  |
| 960 | `dmo_calendars` | adapter | **gap** | to build: a page fetch for the adapter (the parser exists and is tested) (dmo_auctions, finanzagentur_auctions, mof_auctions read the files; the quarterly calendars are published ahead) |  |
| 960 | `ecb_yc_2y` | fetch | automatic (live-checked) |  |  |
| 960 | `mof_jgb_2y` | fetch | automatic (live-checked) |  |  |
| 960 | `norges_zc_2y` | fetch | automatic (live-checked) |  |  |
| 960 | `rba_2y` | fetch | automatic (live-checked) |  |  |
| 960 | `riksbank_2y` | fetch | automatic (live-checked) |  |  |
| 960 | `snb_2y` | fetch | automatic (live-checked) |  |  |

These rows read no `ops.vintages` source:
- `norgate_price_only` (290,544), `gold_silver_ratio` and `wheat_corn_ratio` (768 each), and `rows_to_notice`
  (2,880; the contract calendar): the Norgate panel.
- `h10_fx_spot` (79,776): the fx_spot panel.
- `tic_official` (2,400): a manual capture, with no source built.

Chat 02's session-rule anchors (month ends, quarter ends and so on) read the panel calendar only.

## 4. Look-ahead and id errors found by the live checks (fixed in this commit)

| source | found on 22 December 2026 | fix |
|---|---|---|
| `snb_2y` (y2:CH, rate_diff_2y) | The cube's `PublishingDate` was 2026-12-01 14:30, with data to 30 November: the SNB republishes monthly. The declared 12-day lag let a 3 November value be used about 15 November, two weeks before it was published. | `MONTH_END_SESSIONS["snb_2y"] = 5`: month end + 5 sessions, never under 12 days (test in `test_manhattan_rate_diff_2y`) |
| `imf_ctot` (tot_index, 1,920) | The newest month was July 2026; August was unpublished after 4.7 months. Master's rule (item E: one month + 5 business days) was look-ahead. | `MONTH_END_SESSIONS["imf_ctot"] = (6, 5)`, conservative because IMF's update cadence is unpublished. Master or 04 can tighten it with evidence (`test_manhattan_imf_ctot`) |
| `fred_empire`, `fred_philly` (38,400 each) | FRED ids `GACDISA` and `GACDFSA` do not exist (404). | `GACDISA066MSFRBNY` and `GACDFSA066MSFRBPHI`, the seasonally adjusted current general activity indexes |
| `fiscal_auctions` | Fiscal Data's newest announcement was 15 October 2026 on 22 December: weeks late. The historical rows are dated by their announcement day, which is unaffected. Forward, a first-seen date would come weeks late, which is not look-ahead. | Forward plan blocked on a converter from TreasuryDirect's same-day `TA_WS/securities/announced` (checked live: 34 announcements in 30 days) |
| `ice_cot` (10,368) | ICE's `COTHist2026.csv` had 3 November as its newest week. | Flagged stale at capture. ICE updates the yearly file irregularly; the weekly report page is the route to build if master wants timeliness |

## 5. What remains, in order of executables affected

1. **The forward evaluator for screen executables** (all enrolled screen families). It needs a nightly step that:
   builds the vendor panel to the night; builds `hte.declared` from the ledger's `ops.vintages` captures (now fed by
   `forward_capture`); runs each frozen primary executable through `hte.screen_stages`; and writes the observation
   through `ops.forward.plan`'s rules. This belongs to the runner owners (N1 and chat 01). It is not drafted here,
   because it changes `ops.forward` semantics.
2. **The price panels on the iMac** (290,544 + 79,776 + 4,416). These are the Norgate nightly export and
   `marketdata.spot_capture` run each night with first-seen stamping (`capture.jsonl`). It is an Ethan/iMac
   schedule: `scripts/manhattan_sim_run.sh` and the launchd template are the pattern.
3. **`cb_decisions`** (28,032 including `unscheduled_cb_moves`):
   - page fetches for `fomc_events`, `ecb_meetings`, `boe_meeting` and `boc_meetings`, and a converter for
     `bis_policy_rate_changes` (the parsers exist);
   - ECB purchase months after 2019 are a fixed table, so a person adds each new APP/PEPP decision.
4. **`rule_calendars`** (27,984). Each January a person checks each rule and adds the year's rows to the reference
   CSVs (gold festivals, SUNAT). The rules themselves extend without a fetch.
5. **EIA** (`eia_wpsr` 17,280, `eia_storage` 7,488) and **NASS** (`nass_crop_progress`, cattle, hogs: 11,136) need
   free API keys (ETHAN_FREE_KEYS.md) and a converter to `weekly_table` or `nass_quickstats`.
6. **Manual event sources** (`commodity_policy_events` 14,160, `agency_ratings` 9,600, `issuance_events` 3,360,
   `energy_events` 3,840, `china_events` 3,072, `cme_margins` 1,200, `jp_mof_intervention` 2,880, `norges_fx` 1,728).
   - A person captures each event the day it happens. Roughly: 2-6 rating actions a month, 1-4 eurobond pricings a
     month, weekly rule sweeps for commodity policy, 2-6 CME advisories a month, and monthly MoF and Norges Bank
     pages.
   - A forward observation of a manual source is late whenever the person is. The first-seen rules record the
     lateness (`late`, `reconstructed`), and a reconstructed session carries no confirmatory weight.
   - **Agency ratings stay blocked** until the history's licence is checked.
7. **Canonical sources without a forward converter** (`cleveland_nowcast` 8,640, `usda_esr` 8,160, `nbs_pmi` 7,680,
   `usda_ams` 5,568, `gpr_daily` 4,320, `nyfed_pd` 3,840, `atl_gdpnow`,
   `cpi_vintages`, `gacc_imports` 2,880 each; `jp_mof_flows` 2,400 and `nyfed_acm` 7,488 are automatic since chunk 5, `imf_iip` 4,608 since chunk 6: forward only, see the vintage note in chunk 6).
   - Each needs a converter from the publisher's current file to the source's layout. A nightly first-seen capture
     then dates each value honestly.
   - `gacc_imports` stays manual: GACC's site refuses scripts.
8. **Small adapters with existing parsers:** `treasury_ops` 5,136, `us_release_calendar` 3,744,
   `nhc_events` 3,360 (verify in June), `dmo_calendars` 960 (`usda_wasde` 2,400 automatic since chunk 7; `cpc_hdd` and `cpc_cdd`, 3,888 each, and `dane_emm` 3,840 are automatic since chunk 5). Also
   `buba_10y` 4,320 (semicolon CSV), `snb_sight` 2,400 (D0 code to pin), `usdm_drought` 3,456 (automatic since chunk 6: USDA Ag in Drought, chat 02's weekly change) and
   `fiscal_auctions` 3,168.
9. **`cftc_release`.** The CFTC release-schedule page has no parser yet. Until it does, captured weeks use the
   Friday lag, and `NO_FALLBACK_WINDOWS` refuses the 2013 and 2018-19 shutdowns. A future shutdown would need its
   window added by hand.

## 6. The runner hook (unapplied patch)

`docs/manhattan/ops/drafts/runner-forward-capture.patch` (runner.py, blinding.py, one runner test). It applies third, after `access-startup-state.patch` and `runner-eprocess-step.patch` and before `access-hte-observation.patch`; with all four applied, 301 related tests pass. It contains:
- `RunConfig.forward_sources`, and `nightly(..., forward_fetch=...)` for tests;
- after the existing capture loop, one `forward_capture.capture` per due plan, under the same lock;
- four public health fields: `forward_captured` and `forward_unchanged` (counts), and `forward_stale` and
  `forward_failed` (source ids, like `sources_failed`);
- the CLI flag `--forward-sources auto|<ids>` (default empty, so nothing changes until the workflow passes it).

The patch's test drives a nightly run with one good FRED file and one changed format. Expected: one
`capture_vintage` with its retrieval time, one `forward_capture_failed {source, asof, reason: "format"}`, and the
health record lists `fred_dgs10` in `forward_failed`. Checked in a scratch worktree at 1cdda9bc: the runner,
blinding, e2e and forward-recording tests pass with the patch applied (32 + 55).

Applying it is the runner owners' step, with `--forward-sources auto` added to the workflow by Ethan. The
workflow's network policy must allow the 53 plans' hosts:
- fred.stlouisfed.org, www.cftc.gov, www.ice.com, api.imf.org, sdmx.oecd.org, www.bis.org, www.cpc.ncep.noaa.gov;
- www.bankofcanada.ca, api.riksbank.se, data-api.ecb.europa.eu, www.mof.go.jp, data.snb.ch, data.norges-bank.no;
- www.rba.gov.au, www.bankofengland.co.uk.

## 7. Progress (master's order: close the automatic-able gaps; report the share after each chunk)

Share of executable-reads (chat 02's counts, an executable counted under each source it reads) whose source is
captured automatically:

| step | automatic | gaps | a person | automatic share |
|---|---:|---:|---:|---:|
| audit (2de80919) | 343,056 (41 sources) | 168,000 (31) | 68,976 (10) | 59.1% |
| chunk 1: TreasuryDirect converter, cb_decisions, FOMC calendar, BIS policy rates | 378,000 (44) | 133,056 (28) | 68,976 (10) | 65.2% |
| chunk 2: treasury_ops, SNB sight deposits (cube snbgwdchfsgw, TG), Bundesbank 10-year (us_de_10y now UST 10y - Bund 10y), GPR daily, bot_ca | 394,176 (48) | 116,880 (24) | 68,976 (10) | 68.0% |
| chunk 3: Cleveland Fed nowcasts (quarter chart file; headline CPI as `cleveland_nowcast`, core CPI, PCE and core PCE suffixed), NBS manufacturing PMI (English press releases) | 410,496 (50) | 100,560 (22) | 68,976 (10) | 70.8% |
| chunk 4: GDPNow (the workbook moved to atlantafed.org/-/media/Project/...; archives and the current quarter), primary dealer coupon positions (seven buckets of series break SBN2024 summed) | 417,216 (52) | 93,840 (20) | 68,976 (10) | 71.9% |
| chunk 5: MoF weekly bond flows (`jp_mof_flows`: week.csv, residents' long-term debt securities net, column 7, chat 02's definition) and its release calendar (`jp_mof_release`: schedule.htm plus the newest week's Final Update day; history before the first capture on a 10-day fallback, 21 days over Golden Week, Silver Week and the year end); NY Fed ACM (`nyfed_acm`: ACMTermPremium.xls is a workbook again, sheet ACM Daily, newest day 21 December); CPC degree days (`cpc_hdd`, `cpc_cdd`: the current week's wsahddy.txt / wsacddy.txt, fetched nightly); DANE EMMET (`dane_emm`: the newest national annex through `ops.dane_emm`, released on its printed day, 15 December 2026 for October) | 438,720 (57) | 72,336 (15) | 68,976 (10) | 75.6% |
| chunk 6: USDA Ag in Drought (`usdm_drought`: percent of corn, soybean and winter-wheat production area in D1-D4, served as the change on the week, chat 02's pin; history on today's crop weights, reconstructed); IMF IIP (`imf_iip`: nfa_gdp for 14 economies = net IIP / four quarters of USD GDP, chat 02's pin; latest-only API, so values are dated at first sighting. The 2000-2019 history must be first-release or typed latest-only, which is master's call) | 446,784 (59) | 64,272 (13) | 68,976 (10) | 77.0% |
| chunk 7: WASDE (`usda_wasde`: USDA's monthly report data files, ending-stocks revision in pp of use for the newest marketing year in two consecutive reports, chat 02's pin; period = release date). Also cpi_yoy for BR/CO/KR moved to the OECD CPI vintages (no share change: oecd_mei_revisions was already automatic) | 449,184 (60) | 61,872 (12) | 68,976 (10) | 77.4% |
| chunk 8: split-source cpi_yoy:HU (master's rule): OECD first-release vintages to 2025-12, KSH STADAT 1.2.1.2 after (`ksh_cpi`); splice test 2017-01..2025-12, 108 months, max 0.098pp (`scripts/manhattan_cpi_splice.py`). CZ and PL failed the splice; ZA refuses scripts; CL and MX need keys. `cpi_vintages` stays a gap for those | 449,184 (60) | 61,872 (12) | 68,976 (10) | 77.4% |
| chunk 9: SNOTEL (`nrcs_snotel`: West-wide snowpack = 100 x sum SWE / sum 1991-2020 median - 100 over the 11 western states' SNTL sites, Sundays, 1 November to 29 June (melt-out), chat 02's pin; history QC-revised, flagged). NRCS's server needs about 75-240 s, so its host gets a 240 s timeout and the plan runs nightly | 451,344 (61) | 59,712 (11) | 68,976 (10) | 77.8% |
| chunk 10: master's recent-window splice rule (the last 60 overlap months before the splice point within 0.1pp; `source_catalogue.SPLICE_RULE`). HU re-run: max 0.098 (passes). CZ now served: OECD vintages to 2025-12, then CZSO DataStat CEN0101HT02 (`czso_cpi`), max 0.049 over 2021-2025 (0.317 over the whole overlap, before 2017). PL still fails (0.90) | 451,344 (61) | 59,712 (11) | 68,976 (10) | 77.8% |

Person steps and key-gated sources are in HUMAN_QUEUE.md and ETHAN_FREE_KEYS.md. Two automatic sources keep a yearly
person step: cb_decisions (the BoC's fixed dates) and us_release_calendar (CPI and employment dates until a FRED key).
