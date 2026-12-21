# Draft instrument reference file (03-D2) and cost sources (03-D8)

**Draft for Ethan's review; not in force.** Compiled on 2026-12-21 by Project Manhattan worker 03 from public
exchange, central-bank, index-administrator and broker pages (web search and page reads). Machine-readable files:

- [`reference/instruments_draft.json`](reference/instruments_draft.json);
- [`reference/cost_sources_draft.json`](reference/cost_sources_draft.json).

Loaders:

- `manhattan.marketdata.reference` builds instruments and gives the file's SHA-256 for the authorization;
- `manhattan.hte.cost_reference` builds an execution-realism cost model with honest provenance classes.

**Verification rule.** A field group is *verified* only when its value came from the exchange's, central bank's or
administrator's own domain or rulebook, including the search-result text of such a page; cmegroup.com refused
direct reads, so CME values are from that text. Everything else is unverified, and unknown values are **null**:
nothing was guessed. Every record lists its URLs.

## 1. Futures (49 roots; 15 fully verified)

| root | name | exch | ccy | multiplier | tick | settle (local) | zone | batch | unverified groups |
|---|---|---|---|---|---|---|---|---|---|
| ZT (TU) | 2-Year T-Note | CBOT | USD | 2000 | 0.00390625 | 14:00 | America/Chicago | 1 | trading_hours, fees |
| ZF (FV) | 5-Year T-Note | CBOT | USD | 1000 | 0.0078125 | 14:00 | America/Chicago | 1 | fees |
| ZN (TY) | 10-Year T-Note | CBOT | USD | 1000 | 0.015625 | 14:00 | America/Chicago | 1 | fees |
| ZB (US) | U.S. Treasury Bond | CBOT | USD | 1000 | 0.03125 | 14:00 | America/Chicago | 1 | trading_hours, fees |
| ZC (ZC) | Corn | CBOT | USD | 50 | 0.25 | 13:15 | America/Chicago | 1 | fees |
| ZW (ZW) | Chicago SRW Wheat | CBOT | USD | 50 | 0.25 | 13:15 | America/Chicago | 1 | trading_hours, fees |
| KE (KE) | KC HRW Wheat | CBOT | USD | 50 | 0.25 | 13:15 | America/Chicago | 1 | fees |
| ZS (ZS) | Soybeans | CBOT | USD | 50 | 0.25 | 13:15 | America/Chicago | 1 | fees |
| ZM (ZM) | Soybean Meal | CBOT | USD | 100 | 0.1 | 13:15 | America/Chicago | 1 | fees |
| ZL (ZL) | Soybean Oil | CBOT | USD | 600 | 0.01 | 13:15 | America/Chicago | 1 | trading_hours, fees |
| CL (CL) | WTI Light Sweet Crude Oil | NYMEX | USD | 1000 | 0.01 | 14:30 | America/New_York | 1 | fees, first_notice |
| HO (HO) | NY Harbor ULSD | NYMEX | USD | 42000 | 0.0001 | 14:30 | America/New_York | 1 | fees, first_notice |
| RB (RB) | RBOB Gasoline | NYMEX | USD | 42000 | 0.0001 | 14:30 | America/New_York | 1 | months, trading_hours, fees, first_notice |
| NG (NG) | Henry Hub Natural Gas | NYMEX | USD | 10000 | 0.001 | 14:30 | America/New_York | 1 | fees, first_notice |
| HG (HG) | Copper | COMEX | USD | 25000 | 0.0005 | 13:00 | America/New_York | 1 | fees |
| SI (SI) | Silver | COMEX | USD | 5000 | 0.005 | 13:25 | America/New_York | 1 | fees |
| GC (GC) | Gold | COMEX | USD | 100 | 0.1 | 13:30 | America/New_York | 1 | fees |
| LE (LE) | Live Cattle | CME | USD | 400 | 0.025 | 13:00 | America/Chicago | 1 | fees |
| HE (HE) | Lean Hogs | CME | USD | 400 | 0.025 | 13:00 | America/Chicago | 1 | fees |
| FGBL (Bund) | Euro-Bund Futures | Eurex | EUR | 1000 | 0.01 | 17:15 | Europe/Berlin | 1 | none |
| R (Gilt) | Long Gilt Future | ICE Futures Europe | GBP | 1000 | 0.01 | 16:15 | Europe/London | 1 | none |
| JB (JGB) | 10-year JGB Futures | Osaka Exchange | JPY | 1000000 | 0.01 | null | Asia/Tokyo | 1 | settlement_time |
| XT (ACGB 10y) | ASX 10 Year Treasury Bond Futures | ASX 24 | AUD | None | 0.005 | null | Australia/Sydney | 1 | settlement_time |
| YT (ACGB 3y) | ASX 3 Year Treasury Bond Futures | ASX 24 | AUD | None | 0.005 | null | Australia/Sydney | 1 | settlement_time |
| CGB (CGB) | Ten-Year Government of Canada Bond Futures | Montreal Exchange | CAD | 1000 | 0.01 | 15:00 | America/Toronto | 1 | none |
| B (CO (Brent)) | Brent Crude Futures | ICE Futures Europe | USD | 1000 | 0.01 | 19:30 | Europe/London | 1 | none |
| KC (KC) | Coffee "C" Futures | ICE Futures U.S. | USD | 375 | 0.05 | 12:25 | America/New_York | 1 | none |
| SB (SB) | Sugar No. 11 Futures | ICE Futures U.S. | USD | 1120 | 0.01 | 12:55 | America/New_York | 1 | none |
| CC (CC) | Cocoa Futures | ICE Futures U.S. | USD | 10 | 1.0 | 11:50 | America/New_York | 1 | none |
| CT (CT) | Cotton No. 2 Futures | ICE Futures U.S. | USD | 500 | 0.01 | 14:15 | America/New_York | 1 | none |
| AH (aluminium) | LME Aluminium (primary aluminium) | London Metal Exchange | USD | 25 | 0.5 | null | Europe/London | 1 | contract, tick, months, expiry_rules, settlement_method, settlement_time, trading_hours, fees |
| FGBS (DU (Schatz)) | Euro-Schatz Futures | Eurex | EUR | 1000.0 | 0.005 | 17:15 | Europe/Berlin | 2 | none |
| FOAT (OAT) | Euro-OAT Futures | Eurex | EUR | 1000.0 | 0.01 | 17:15 | Europe/Berlin | 2 | none |
| FBTP (BTP) | Long-Term Euro-BTP Futures | Eurex | EUR | 1000.0 | 0.01 | 17:15 | Europe/Berlin | 2 | none |
| PL (PL) | Platinum Futures | NYMEX | USD | 50.0 | 0.1 | 13:05 | America/New_York | 2 | trading_hours, fees |
| PA (PA) | Palladium Futures | NYMEX | USD | 100.0 | 0.5 | 13:00 | America/New_York | 2 | trading_hours, fees |
| ES (ES) | E-mini S&P 500 | CME | USD | 50 | 0.25 | 15:00 | America/Chicago | 3 | daily_limit, fees |
| ZQ (ZQ) | 30-Day Federal Funds | CBOT | USD | 4167 | 0.005 | 14:00 | America/Chicago | 3 | trading_hours, daily_limit, fees |
| GF (GF) | Feeder Cattle | CME | USD | 500 | 0.025 | 13:00 | America/Chicago | 3 | fees |
| ZO (ZO) | Oats | CBOT | USD | 50 | 0.25 | 13:15 | America/Chicago | 3 | first_notice, fees |
| DC (DC) | Class III Milk | CME | USD | 2000 | 0.01 | 13:10 | America/Chicago | 3 | trading_hours, fees |
| LBR (lumber (physically delivered, since 2022-08-08)) | Lumber (physically delivered, current) | CME | USD | 27.5 | 0.5 | 15:00 | America/Chicago | 3 | daily_limit, fees |
| LBS (lumber (Random Length, delisted 2023-05-16)) | Random Length Lumber (DELISTED) | CME | USD | 110 | 0.1 | null | America/Chicago | 3 | contract, months |
| OJ (OJ) | FCOJ-A (Frozen Concentrated Orange Juice) | ICE Futures U.S. | USD | 150 | 0.05 | 13:30 | America/New_York | 3 | none |
| RC (robusta) | Robusta Coffee | ICE Futures Europe | USD | 10 | 1.0 | 17:25 | Europe/London | 3 | none |
| C (LCC (London cocoa)) | London Cocoa (LCC) | ICE Futures Europe | GBP | 10 | 1.0 | 16:50 | Europe/London | 3 | none |
| W (LSU (white sugar)) | White Sugar No. 5 (LSU) | ICE Futures Europe | USD | 50 | 0.1 | 17:55 | Europe/London | 3 | none |
| G (LGO (gasoil)) | Low Sulphur Gasoil (LGO) | ICE Futures Europe | USD | 100 | 0.25 | 16:30 | Europe/London | 3 | first_notice, daily_limit |
| ALI (COMEX aluminium (exchange zone Chicago; daily settlement London 16:30)) | Aluminum | COMEX | USD | 25 | 0.25 | 16:30 | Europe/London | 3 | daily_limit, fees |

Points to check:

- **CME fees** could not be read. The fee PDFs were refused and the search text was garbled.
- **JGB and ASX settlement times are unknown.**
- **ASX bond futures** have no fixed multiplier: they are quoted as 100 minus the yield, so P&L needs the ASX
  pricing formula.
- **LME aluminium** is unverified, because lme.com refused every read. It is also not a monthly future: the
  3-month price rolls daily. Use the third-Wednesday monthly prompt, or COMEX ALI (thin), as the owner decides
  (03-D11).
- **KC:** ICE lists no Coffee "C" month beyond March 2028, and the successor is Coffee "C" Metric (AC).
- **PL:** whether the last trading day falls in the contract month or the month before is unverified (the sources
  conflict).
- **Energies** have no first notice day before expiry, so they roll 5 weekdays before the last trade. This is the
  research agent's understanding, not a cited source.
- The per-record `notes` hold the conflicts between older and current CME documents, which mostly concern listing
  windows.

Batch 3 points:

- **Lumber:** LBR (physically delivered, since 8 August 2022) replaced LBS (Random Length, delisted 16 May
  2023). Use LBS only for history before 2022 and LBR after; the roll between the two is an owner choice.
- **ICE London fees** (RC, C, W) are charged in GBP although RC and W are priced in USD.
- **COMEX ALI** settles at 16:30 London time; its exchange zone is Chicago.
- **Daily limits** are recorded where they are fixed in points: GF, ZO, DC. They are null where the limit is a
  percentage (ES, ALI, LBR) or was not found (OJ, ZQ, G).
- **CME fees** for ES, ZQ, GF, ZO, DC, ALI and LBR are unread, like the other CME roots.

## 2. Spreads (16)

- **Original 8:** front minus second contract of CL, Brent, NG, HO, ZC, ZS, ZW and HG.
- **Batch 3 adds:** TY, FV, US, Bund (RX), Schatz (DU) and GC front minus second, and two inter-commodity spreads,
  HO − RB and RB × 42 − CL.

All are derived from licensed settlements, so they are runner-side only (02-D9).

## 2b. The original eight (batch 1)

These are derived instruments: front minus second contract of CL, Brent, NG, HO, ZC, ZS, ZW and HG, both legs from
the held-contract schedule. They are computed from licensed settlements, so they are runner-side only (02-D9).

## 3. Spot FX (28 pairs) and the broad dollar index

| pair | group | quote | H.10 / FRED id | NDF | pip | free fixing |
|---|---|---|---|---|---|---|
| EURUSD | G10 | USD per EUR | DEXUSEU | False | 0.0001 | H.10 noon buying rate, New York |
| USDJPY | G10 | JPY per USD | DEXJPUS | False | 0.01 | H.10 noon buying rate, New York |
| GBPUSD | G10 | USD per GBP | DEXUSUK | False | 0.0001 | H.10 noon buying rate, New York |
| USDCHF | G10 | CHF per USD | DEXSZUS | False | 0.0001 | H.10 noon buying rate, New York |
| AUDUSD | G10 | USD per AUD | DEXUSAL | False | 0.0001 | H.10 noon buying rate, New York |
| NZDUSD | G10 | USD per NZD | DEXUSNZ | False | 0.0001 | H.10 noon buying rate, New York |
| USDCAD | G10 | CAD per USD | DEXCAUS | False | 0.0001 | H.10 noon buying rate, New York |
| USDSEK | G10 | SEK per USD | DEXSDUS | False | 0.0001 | H.10 noon buying rate, New York |
| USDNOK | G10 | NOK per USD | DEXNOUS | False | 0.0001 | H.10 noon buying rate, New York |
| USDBRL | EM | BRL per USD | DEXBZUS | True | 0.0001 | H.10 noon buying rate, New York |
| USDMXN | EM | MXN per USD | DEXMXUS | False | 0.0001 | H.10 noon buying rate, New York |
| USDCLP | EM | CLP per USD | not in H.10 | True | None | no free fixing in the project |
| USDCOP | EM | COP per USD | not in H.10 | True | None | no free fixing in the project |
| USDPEN | EM | PEN per USD | not in H.10 | deliverable_with_active_ndf_market | None | no free fixing in the project |
| USDKRW | EM | KRW per USD | DEXKOUS | True | None | H.10 noon buying rate, New York |
| USDTWD | EM | TWD per USD | DEXTAUS | True | None | H.10 noon buying rate, New York |
| USDINR | EM | INR per USD | DEXINUS | True | None | H.10 noon buying rate, New York |
| USDIDR | EM | IDR per USD | not in H.10 | True | None | no free fixing in the project |
| USDPHP | EM | PHP per USD | not in H.10 | True | None | no free fixing in the project |
| USDTHB | EM | THB per USD | DEXTHUS | False | None | H.10 noon buying rate, New York |
| USDZAR | EM | ZAR per USD | DEXSFUS | False | 0.0001 | H.10 noon buying rate, New York |
| USDTRY | EM | TRY per USD | not in H.10 | False | 0.0001 | no free fixing in the project |
| USDPLN | EM | PLN per USD | not in H.10 | False | 0.0001 | no free fixing in the project |
| USDHUF | EM | HUF per USD | not in H.10 | False | None | no free fixing in the project |
| USDCZK | EM | CZK per USD | not in H.10 | False | None | no free fixing in the project |

- H.10 is the noon buying rate in New York, published weekly on Mondays at 16:15 ET (federalreserve.gov), which is
  verified. Its availability delay is the owner's declared assumption, like 03-D1. Nine pairs are not in H.10: CLP,
  COP, PEN, IDR, PHP, TRY, PLN, HUF and CZK.
- PTAX (BCB) covers BRL: four windows a day, with the closing rate the average of the four bulletins. It is
  verified, but its exact publication time is unknown.
- The WMR 4pm fix needs an LSEG licence. It is not free.
- **Batch 3** adds USDSGD (DEXSIUS), USDMYR (DEXMAUS) and USDCNY (DEXCHUS), all units per USD, and the nominal
  broad dollar index DTWEXBGS (Jan 2006 = 100, from 2006-01-02). The older goods-only DTWEXB ran 1995-2019 and is
  discontinued.
- **TRY (02-D14, option only, not built):** TRY is not on H.10. The CBRT publishes indicative rates each business
  day at 15:30 Turkey time (its data release calendar, www3.tcmb.gov.tr/veriyaytakvim). The USD rate is the average
  of six hourly interbank snapshots from 10:00 to 15:00. An adapter would follow `fred_h10`'s design with a 15:30
  Istanbul release. Whether the EVDS API is updated at the same time is UNVERIFIED.

## 4. EM swaps (20 tenor records): conventions only, no price source (03-D9)

The conventions are from TP ICAP term templates cross-checked with LCH, MNB, KRX and Banxico:

- floating indices, day counts and payment frequencies are in the JSON;
- TIIE 28d has been banned in new MXN contracts since 2025 (F-TIIE OIS replaces it);
- JIBAR ceases after 31 May 2027 (SARB);
- the only free daily history found is the MNB BIRS fixing for HUF, 2-15y from 2006. B3 publishes DI x Pre but
  forbids automated collection.

## 5. Cost sources (draft)

| venue | exchange fee per side (verified) | broker, first tier (IBKR, 2026-12-21) |
|---|---|---|
| Eurex (FGBL, FGBS, FOAT, FBTP) | EUR 0.27 (A-account order book; per side not stated) | EUR 0.90 |
| ICE Futures Europe | Gilt GBP 0.11 + 0.29 clearing; Brent USD 0.28 + 0.60 clearing | GBP 0.65; USD 1.05 (Brent) |
| OSE (JGB) | JPY 95 + 49 clearing (participant rates) | JPY 350 |
| ASX 24 | AUD 0.90 (schedule of Nov 2024, may be superseded) | AUD 3.55 |
| Montreal (CGB) | CAD 0.82 + CDCC 0.26 | CAD 1.25 |
| ICE Futures US (softs) | USD 2.10 combined exchange and clearing | not researched |
| CME / CBOT / NYMEX / COMEX | **unreadable**; conservative default USD 2.50 (scenario); LE/HE USD 2.10 unverified; NFA USD 0.01 | USD 0.85 plus exchange fees |
| LME | unknown | not researched |

**Spreads and slippage.** A half-spread of 0.5 tick and slippage of 0.5 tick for liquid front months; 1.0 and 1.0
for less liquid contracts. Both are conservative defaults:

- CME states that Treasury futures quote one-tick markets more than 99% of the day (a 2017 article, read as search
  text only);
- Eurex reports Bund spreads of 0.80 bp (time-weighted, Q2 2026), whose basis is unstated.

**Spot FX half-spreads.** 1.5 bp for G10 and 7.5 bp for EM, both defaults. Interdealer G10 spreads in Mancini,
Ranaldo and Wrampelmeyer (Journal of Finance, 2013) were 0.9-2.6 bp before the crisis and 54 bp for AUDUSD in
October 2008.

**Impact coefficient and participation cap** are scenario values (0.1, 10%).

**Window warning.** All of these are 2026 schedules. Applied to a 2010-2019 screen, they are not known costs for
those dates: `Source.for_window` turns a 2026 `published_schedule` into `extrapolated` (class estimated), and a test
pins this. Recording historical fee schedules for the window is open (03-D8).

