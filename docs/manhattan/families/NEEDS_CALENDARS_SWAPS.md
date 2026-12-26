# What the record-calendar and EM-swap families need (for chat 03)

Generated from the converter on the 2026-11 export layout (dense, `m02-bind/1`). It lists every hypothesis-universe
blocked by a record calendar, a holiday anchor or the missing EM swap domain. For each one it gives the calendar or
data it reads, the instruments it trades, and the executables it holds. Nothing here is data.

## Record calendars and holiday anchors

Each calendar is a list of dates: the anchor of a `scheduled_window`. The template holds positions from
`entry_sessions` before the anchor to `exit_offset` after it, then `reversal_sessions` the other way. Every calendar
needs the date itself and the date it became known: as published, or the rule that generates it.

| family | universe | calendar (anchor) | instruments | executables | what the calendar is |
|---|---|---|---|---|---|
| B1-F06 | U_EMFX_DEBT8 | `record:index_inclusion_dates` | BRL, MXN, COP, IDR, ZAR, PLN, HUF, THB | 1,728 | announced effective dates of government-bond index inclusion or weight-step changes (JPM GBI-EM, FTSE WGBI, Bloomberg) per country |
| B1-F06 | U_EMFX_DEBT4 | `record:index_inclusion_dates` | BRL, MXN, IDR, ZAR | 1,728 | announced effective dates of government-bond index inclusion or weight-step changes (JPM GBI-EM, FTSE WGBI, Bloomberg) per country |
| B1-F18 | U_WASDE4 | `record:wasde_dates` | ZC, ZS, ZW, CT | 576 | USDA WASDE release dates |
| B1-F18 | U_CRUDE2 | `record:opec_dates` | CL, CO | 576 | scheduled OPEC and OPEC+ ministerial meeting dates |
| B1-F39 | U_GOLD1 | `record:gold_festival_dates` | GC | 1,728 | dates of Akshaya Tritiya, Dhanteras (Diwali) and Lunar New Year |
| B1-F42 | U_RBHO2 | `record:rvp_transition_dates` | RB, HO | 960 | dates on which the RBOB futures contract switches to summer-grade (low RVP) specification |
| B1-F45 | U_M1M2_8 | `record:first_notice_dates` | CL_M1M2, CO_M1M2, NG_M1M2, HO_M1M2, ZC_M1M2, ZS_M1M2, ZW_M1M2, HG_M1M2 | 1,440 | first notice days of physically delivered front contracts (CL, NG, HO, ZC, ZS, ZW, HG, CO cash-settled excluded) |
| B1-F45 | U_M1M2_4 | `record:first_notice_dates` | CL_M1M2, NG_M1M2, ZC_M1M2, ZS_M1M2 | 1,440 | first notice days of physically delivered front contracts (CL, NG, HO, ZC, ZS, ZW, HG, CO cash-settled excluded) |
| B2-F55 | U_EMFX_REMIT2 | `record:remittance_peak_dates` | MXN, PHP | 4,608 | dates of remittance peaks (Mexican and Philippine Mother's Day, Christmas, school-year start) as a rule calendar |
| B2-F56 | U_EMFX_MINE2 | `record:mining_tax_dates` | CLP, PEN | 4,608 | statutory annual and provisional income-tax payment dates of mining companies (Chile April, Peru March) as a rule calendar |
| B2-F67 | U_EMFX_TOUR2 | `record:tourism_season_dates` | THB, TRY | 3,456 | start dates of the peak foreign-tourist seasons (Thailand November, Turkey June) as a rule calendar |
| B2-F68 | U_EMFX_EQIX6 | `record:equity_index_review_dates` | KRW, TWD, INR, IDR, BRL, ZAR | 4,608 | effective dates of MSCI Emerging Markets index reviews with announced weight changes per country |
| B2-F75 | U_EGB3 | `record:syndication_dates` | RX, OAT, BTP | 1,200 | announced euro-area sovereign syndication dates (mandate announcements) |
| B2-F102 | U_WXPREM2 | `record:weather_windows` | KC, ZC | 4,608 | critical weather windows by crop (Brazil coffee frost season 1 June to 31 August; US corn pollination 1 to 31 July) |
| B2-F111 | U_NG1 | `record:eia_gas_report_dates` | NG | 576 | release dates of the EIA Weekly Natural Gas Storage Report |
| B3-F124 | U_RISK2 | `holiday_eve` | CL, HG | 1,296 | none (rule anchor only); placeholder so a calendar-only hypothesis names its price data |
| B3-F129 | U_HIBETA5 | `record:ust_announcements` | AUD, NZD, MXN, ZAR, BRL | 1,296 | release dates of US CPI, employment report and FOMC statements |
| B3-F129 | U_GC1B | `record:ust_announcements` | GC | 1,296 | release dates of US CPI, employment report and FOMC statements |
| B3-F129 | U_RX1 | `record:cb_meeting_dates` | RX | 1,296 | decision dates of the ECB Governing Council and the Bank of England MPC, columns ecb and boe |
| B3-F129 | U_GILT1 | `record:cb_meeting_dates` | G | 1,296 | decision dates of the ECB Governing Council and the Bank of England MPC, columns ecb and boe |
| B3-F129 | U_CL1 | `record:eia_wpsr_dates` | CL | 1,296 | release dates of the EIA Weekly Petroleum Status Report |
| B3-F197 | U_RX1 | `record:ecb_purchase_dates` | RX | 4,608 | Eurosystem public-sector purchase calendars (APP/PSPP and PEPP periods with purchases), as published |

Notes:
- `first_notice_dates` (B1-F45) can come from the per-contract metadata chat 03 already ingests (first notice date per contract).
- `holiday_eve` (B3-F124) needs the exchange holiday calendar of the traded roots (CME for CL and HG). The anchor is the last session before each holiday.
- `cb_meeting_dates` and `ust_announcements` may already exist as chat 03 event sources (cb_decisions, release calendars). If so, an event name per calendar is enough.

## EM swaps (no HTE domain: 03-D9)

Every hypothesis below trades EM interest-rate swaps (`<CCY><tenor>Y` receivers). It needs an HTE domain of swap
returns: daily receiver P&L of a constant-maturity par swap per currency and tenor, from public or licensed
fixings. Chat 03's instrument draft has 20 IRS records (BRL, MXN, CLP, COP, ZAR, PLN, HUF, CZK and KRW, at 2y, 5y
and 10y). Some also read declared series or calendars, listed with them.

| family | universe (+ alternates) | signal | instruments | data read | executables |
|---|---|---|---|---|---|
| B1-F03 | U_EMR5Y9+['U_EMR5Y4'] | event_window | BRL5Y, CLP5Y, COP5Y, CZK5Y, HUF5Y, KRW5Y, MXN5Y, PLN5Y, ZAR5Y | ['rating_actions'] | 2,880 |
| B1-F06 | U_EMR5Y9+['U_EMR5Y4'] | scheduled_window | BRL5Y, CLP5Y, COP5Y, CZK5Y, HUF5Y, KRW5Y, MXN5Y, PLN5Y, ZAR5Y | ['index_inclusion_dates'] | 3,456 |
| B1-F08 | U_EMR5Y9+['U_EMR5Y4'] | series_ts | BRL5Y, CLP5Y, COP5Y, CZK5Y, HUF5Y, KRW5Y, MXN5Y, PLN5Y, ZAR5Y | ['foreign_bond_holdings'] | 2,304 |
| B1-F15 | U_EMR5Y4+None | scheduled_window | KRW5Y, MXN5Y, PLN5Y, ZAR5Y | ['em_auction_dates'] | 960 |
| B1-F26 | U_EMR5Y9+['U_EMR5Y4'] | series_ts | BRL5Y, CLP5Y, COP5Y, CZK5Y, HUF5Y, KRW5Y, MXN5Y, PLN5Y, ZAR5Y | ['cb_policy_rate'] | 2,592 |
| B1-F26 | U_EMR2Y9+['U_EMR2Y4'] | series_ts | BRL2Y, CLP2Y, COP2Y, CZK2Y, HUF2Y, KRW2Y, MXN2Y, PLN2Y, ZAR2Y | ['cb_policy_rate'] | 2,592 |
| B1-F27 | U_EMR_PENSION3+None | scheduled_window | CLP5Y, COP5Y, MXN5Y | ['pension_contribution_dates'] | 1,920 |
| B1-F28 | U_EMR5Y9+['U_EMR5Y4'] | series_ts | BRL5Y, CLP5Y, COP5Y, CZK5Y, HUF5Y, KRW5Y, MXN5Y, PLN5Y, ZAR5Y | ['ust10_yield'] | 1,920 |
| B1-F29 | U_MXCURVE+None | spread_ts | MXN10Y, MXN2Y | ['fiscal_balance'] | 864 |
| B1-F29 | U_ZACURVE+None | spread_ts | ZAR10Y, ZAR2Y | ['fiscal_balance'] | 864 |
| B1-F30 | U_EMR2Y9+['U_EMR2Y4'] | series_ts | BRL2Y, CLP2Y, COP2Y, CZK2Y, HUF2Y, KRW2Y, MXN2Y, PLN2Y, ZAR2Y | ['cpi_yoy'] | 2,880 |
| B1-F31 | U_EMR2Y9+['U_EMR2Y4'] | scheduled_window | BRL2Y, CLP2Y, COP2Y, CZK2Y, HUF2Y, KRW2Y, MXN2Y, PLN2Y, ZAR2Y | ['calendar_only'] | 4,320 |
| B2-F76 | U_EMR2Y_OILM5+None | series_ts | CLP2Y, CZK2Y, HUF2Y, KRW2Y, PLN2Y | ['wti_spot'] | 3,456 |
| B2-F84 | U_EMR5Y9+['U_EMR5Y4'] | series_ts | BRL5Y, CLP5Y, COP5Y, CZK5Y, HUF5Y, KRW5Y, MXN5Y, PLN5Y, ZAR5Y | ['rrr_changes'] | 3,840 |
| B2-F85 | U_EMR5Y9+['U_EMR5Y4'] | series_xs | BRL5Y, CLP5Y, COP5Y, CZK5Y, HUF5Y, KRW5Y, MXN5Y, PLN5Y, ZAR5Y | ['em_real_5y'] | 4,608 |
| B2-F86 | U_EMR2Y9+['U_EMR2Y4'] | series_ts | BRL2Y, CLP2Y, COP2Y, CZK2Y, HUF2Y, KRW2Y, MXN2Y, PLN2Y, ZAR2Y | ['em_fx_spot'] | 4,800 |
| B2-F87 | U_EMR5Y_EB5+None | event_window | COP5Y, HUF5Y, MXN5Y, PLN5Y, ZAR5Y | ['em_eurobond_dates'] | 3,360 |
| B2-F88 | U_EMR5Y9+['U_EMR5Y4'] | event_window | BRL5Y, CLP5Y, COP5Y, CZK5Y, HUF5Y, KRW5Y, MXN5Y, PLN5Y, ZAR5Y | ['rating_upgrades_ig'] | 6,720 |
| B2-F89 | U_MX2Y1+None | scheduled_window | MXN2Y | ['mx_tax_deadlines'] | 4,608 |

Swap domain fields per instrument: date, par rate at the fixing (as published), and the DV01 or duration needed
to turn rate changes into receiver returns. A carry or roll-down term is optional, declared if used. Fixing
time and source go per currency, as for fx_spot.

## Declared series still to capture (22 December, served snapshot aa11247)

Chat 02's assessment of whether each source is free. For the manual-capture sources, see the README table of
executables per source.

| series (refs) | families | source | free? |
|---|---|---|---|
| `rate_diff_2y:<cc>` (16) | B1-F11 | 2-year government yields per country minus the US 2-year: central banks, OECD MEI, FRED for G10 | free (FRED/OECD/central banks); EM partly per-agency |
| `current_account:CO`, `:TH`; `industrial_production:CO`, `:TH` | B2-F53, B2-F54 | Banco de la República; Bank of Thailand / NESDC | free (agency files, latest-only, so a lag rule applies) |
| `tot_index:<cc>` (7), `h10_logfx:partners:<ccy>` (14) | B1-F05, B4-F218 | UN Comtrade weights (key) plus public commodity prices | free with Ethan's Comtrade key |
| `limit:<root>` (B3-F186) | B3-F186 | daily price limits per root (exchange rulebooks, chat 03's instrument file) plus settlements | free; needs a `limit` feature view (chat 03's derived `limit_move` exists) |
| `inflbeta:<root>` (B4-F204) | B4-F204 | rolling beta of commodity returns on daily T10YIE changes (breakeven_10y is served) | free; needs an `inflbeta` feature view (03's COLUMN_RULES "built (input public)") |
| `downbeta:<root>` for commodities (B5-F244) | B5-F244 | downside beta to ES on ES-down days (now that ES is served) | free; the fx `downbeta` view on the commodity domain |
| `ZQ2` (B3-F141, B4-F207, B6-F257) | three | the second ZQ contract: chat 03's SpreadSpec with one rank-2 leg (columns.py ZQ2) | free with ZQ in the re-export |
| `eq_us_vs_world_mtd`, `eq_bond_qtd:<cc>` | B1-F01, B1-F23 | equity and bond index levels | licensed; no non-US index futures in the subscription |

## Calendars chat 03 lists as "needs_definition"

- `record:dm_auction_dates` (B1-F15, universe U_DMXUS3: RX, G, JB). Auction days of Bunds (Finanzagentur
  issuance calendar), gilts (UK DMO auction calendar) and JGBs (MoF Japan auction calendar). Each entry is the
  auction day, known from the publication date of the quarterly or annual calendar. Use one event name per issuer
  (`@issuer=de|uk|jp`), so each instrument reads its own issuer, as with `cb_meeting_dates`. Note: JB is not in
  the subscription, so this hypothesis stays blocked until the universe question is settled; low priority.
- `record:em_auction_dates` (B1-F15, universe U_EMR5Y4: KRW, MXN, PLN and ZAR swaps). Local-currency government
  bond auction days from the debt offices' calendars: MOEF Korea, Banxico weekly primary auctions, the Polish MoF
  and the SA National Treasury. Each entry is the auction day, known from the calendar's publication, with one name
  per country (`@country=`). The family trades EM swaps, which stay licensed, so this is low priority.
- `record:purchase_ops_dates` (B1-F24, universes U_JGB1 and U_UST4 / U_UST2). Pre-announced bond purchase operation
  days: the BoJ's monthly purchase schedule (JGB leg) and the New York Fed's POMO schedules for Treasuries in the
  periods when they existed. Each entry is the operation day, known from the schedule's publication date, with one
  name per bank (`@bank=boj|fed`). The JGB leg is blocked (JB is not in the subscription), so the Fed schedule is
  the one that matters, and only after the US re-export.
