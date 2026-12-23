# What a person must do to keep forward capture complete (Ethan's one list)

**Status:** 23 December 2026, worker 03, at master's request. It covers every source whose forward capture needs a
person, plus the infrastructure steps the automatic capture assumes. Free API keys are in ETHAN_FREE_KEYS.md. The
automatic sources and their checks are in FORWARD_CAPTURE_AUDIT.md.

"Executables" is chat 02's count of screened executables that read the source (dense, after the re-export). A
forward observation of a family that reads a manual source is only as timely as the person. The first-seen rules
record the delay: a late capture is marked late (reconstructed) and carries no confirmatory weight. Nothing is
backdated. The code's own list is `manhattan.ops.forward_capture.human_queue()`.

## 1. Once, before the first forward night

| step | why |
|---|---|
| Apply the drafts in order: `access-startup-state.patch`, `runner-eprocess-step.patch`, `runner-forward-capture.patch`, `access-hte-observation.patch` (tests/test_manhattan_access_hte_patch.py pins the order), and add `--forward-sources auto` to the runner workflow | Without it nothing in this file is captured forward |
| Install poppler-utils (`pdftotext`) on the capture host | `bot_ca`, Thailand's current account, reads the Bank of Thailand's PDF tables |
| Allow the hosts below in the runner's network policy (section 6 of FORWARD_CAPTURE_AUDIT.md lists the first 15) | fred.stlouisfed.org, www.cftc.gov, www.ice.com, api.imf.org, sdmx.oecd.org, www.bis.org, stats.bis.org, www.cpc.ncep.noaa.gov, www.bankofcanada.ca, api.riksbank.se, www.riksbank.se, data-api.ecb.europa.eu, www.ecb.europa.eu, www.mof.go.jp, data.snb.ch, data.norges-bank.no, www.rba.gov.au, www.bankofengland.co.uk, www.treasurydirect.gov, api.fiscaldata.treasury.gov, www.federalreserve.gov, markets.newyorkfed.org, api.statistiken.bundesbank.de, www.matteoiacoviello.com, www.bot.or.th, www.clevelandfed.org, www.stats.gov.cn, www.atlantafed.org |
| Decide the agency-ratings licence question (MANUAL_EVENT_SOURCES) | `agency_ratings` (9,600) stays blocked until then |
| Approve the commodity-policy collection rule (EVENT_COLLECTION_RULES_DRAFT.md) | `commodity_policy_events` (14,160) has no rule to apply until then |

## 2. When something happens (per event)

| source | executables | what to do | how often |
|---|---:|---|---|
| `commodity_policy_events` | 14,160 | Once a week, apply the approved collection rule. Record each qualifying first public statement (export bans, quotas, mine disruptions, duty changes, LNG train starts) with its date and URL | weekly sweep |
| `agency_ratings` | 9,600 | After the licence check: on the day a sovereign rating action is published, capture it from the agency's press release (country, agency, action, date, URL) | about 2-6 a month |
| `energy_events` | 3,840 | Capture each DoE Strategic Petroleum Reserve notice of sale and each BSEE storm shut-in report when issued | a few a year (shut-ins in June-November) |
| `issuance_events` | 3,360 | Capture each sovereign eurobond pricing from the issuer's press release (issuer, date, URL) | about 1-4 a month |
| `china_events` | 3,072 | Capture each China reserve cotton auction notice; in December, add GACC's next-year release calendar | auctions in season; calendar once a year |
| `cme_margins` | 1,200 | After each CME Clearing performance-bond advisory for a mapped root, capture it (effective and announcement dates). CME's notices page refuses scripts | about 2-6 a month |
| `commodity_calendar` (OPEC) | 1,152 | After each OPEC or OPEC+ meeting, add its row to `docs/manhattan/hte/reference/opec_meetings.csv` with the press-release URL | about 2-6 a year |

## 3. Every month

| source | executables | what to do |
|---|---:|---|
| `jp_mof_intervention` | 2,880 | At each month end, capture the MoF's foreign-exchange intervention totals page (and the daily amounts when the quarterly release appears), with the release date |
| `norges_fx` | 1,728 | On the last business day of each month, capture Norges Bank's FX purchase announcement for the next month |

## 4. Every year

| when | source | executables | what to do |
|---|---|---:|---|
| January | `rule_calendars` | 27,984 | Check each rule still holds for the year (statutes, exchange and agency schedules: weather windows, tourism seasons, remittance peaks, RVP dates, tax deadlines, pension dates, index reviews, payout months, harvest months). Add the year's rows to `reference/gold_festivals.csv` and `reference/sunat_annual_return.csv` (SUNAT's resolution, published each December or January) |
| January | `riksbank_bs` | (part of cb_balance_sheets) | Check that the Riksbank's new year folder (`.../eng/<year>/time-series-weekly-report.xlsx`) exists; the plan reads the current year's |
| May and November | `cme_price_limits` | (part of the limit views) | Record CME's new daily price limits per root after the semi-annual reset (`calendar_adapters.cme_price_limit_events` is a fixed table) |
| December | `cb_decisions` | 28,032 | Add the Bank of Canada's next-year fixed announcement dates to `calendar_adapters.BOC_FADS`. If the ECB ever restarts net asset purchases, add its decision rows to `ECB_PSPP_DECISIONS`. Everything else in cb_decisions is automatic |
| December | `us_release_calendar` | 3,744 | Enter BLS's next-year CPI and employment release dates, until a free FRED key automates it (ETHAN_FREE_KEYS.md). FOMC dates are automatic |

## 5. Manual downloads that unblock a source (ledger section E)

| source | what to do | how often |
|---|---|---|
| `rate_diff_2y:NZ` | In a browser, download RBNZ table B2 `hb2-daily.xlsx` unchanged and hand it to the sealed runner's manual capture with the download date | weekly, for the forward end |
| `rate_diff_2y:CO` | In a browser, download BanRep's TES zero-coupon curve series (pesos, with the Nelson-Siegel betas if offered) unchanged; manual capture with the download date | weekly, for the forward end |

## 6. Not automatic, and not a person's job yet (chat 03 builds or finds)

These are gaps, not human steps (FORWARD_CAPTURE_AUDIT.md section 5):
- `cpi_vintages` still serves CL, MX, PL, TH, ZA (no forward converter). BR, CO, KR come from the OECD CPI vintages; HU and CZ are split (OECD to 2025-12, then KSH / CZSO), and both pass master's recent-window splice rule (last 60 months within 0.1pp: HU max 0.098, CZ max 0.049). PL fails it (max 0.90pp), ZA's site refuses scripts (Incapsula), and CL and MX need free keys (BCCh; INEGI or Banxico; ETHAN_FREE_KEYS.md). (`jp_mof_flows` and `imf_iip` are automatic since chunks 5-6.)
- `nyfed_acm`, `cpc_hdd` and `cpc_cdd` are automatic since chunk 5 (their files were found).
- `nhc_events`: **verify at season start (June)**. On 23 December 2026 NHC's 2026 archive page listed no storms and the live advisory feed (index-at.xml) was empty, so a builder cannot be checked live until the Atlantic season opens; chat 03 builds and live-checks it then (master).
- `dmo_calendars` needs a page fetch (the UK DMO is behind a bot check: Ethan reads its terms first); `dane_emm` and `usda_wasde` are automatic since chunks 5 and 7.
- `nrcs_snotel` and `usdm_drought` are automatic since chunks 9 and 6.
- `gacc_imports` refuses scripts, so it may move to section 2.
