# Back-fill proposal: replacing the permanently unservable executables

**Status: proposal only.** Nothing here is in the census. Chat 02 adds it only once the master approves (02-D20
below), as batch 7, and nothing in it is frozen or pre-registered (hard rule 4). No family here was chosen with any
return, backtest or exploration result. The choice uses economics, the served data and the existing catalogue only.

## 1. The gap

Census after SR/1 (02-D19): **1,014,384 executables**, 323 hypotheses. After the re-export, the converter serves
768,144 (75.7%). The rest is blocked. Some blocks are temporary: chat 03 is still capturing series, calendars and
views. Others are permanent:

| permanent block (after the re-export) | hypothesis-universes | executables | share |
|---|---|---|---|
| EM swaps: no HTE domain (03-D9, licensed) | 19 | 58,944 | 5.8% |
| declared series unserved: manual capture (unlikely ever) | 34 | 61,680 | 6.1% |
| not in the Norgate subscription (JB, ALI, AH, LBS) | 18 | 44,832 | 4.4% |
| declared series unserved: licensed | 5 | 10,512 | 1.0% |
| declared series unserved: no free fixing, no adapter | 3 | 2,496 | 0.2% |
| **total** | **79** | **178,464** | **17.6%** |

Another 10,944 (1.1%) are blocked by chat 02's partial-calendar judgements and are left out of this count. The
temporary blocks come to 56,832. If every one of them resolves, the servable ceiling is 1,014,384 − 178,464 =
**835,920**. The master's "about 15%" was measured on the census before SR/1, against 1,000,080.

**Target: about 170,000 new executables on served or re-export data, to bring the servable census back to about
1,000,000.**

**Delta from chat 03's rate_diff_2y delivery and the current_account widening (snapshot 6c73e78):**
- Servable after the re-export: +3,840, to 768,144.
- B1-F11 converts on `U_G10FX_CORE4`. B2-F53 converts on four universes and B2-F54 on one.
- The permanent blocks are unchanged at 178,464, and the back-fill target is unchanged.
- The rate_diff_2y gaps are not permanent:
  - NZ: manual download only;
  - NO: no 2-year tenor, see 02-D23;
  - KR, TH, CL, MX, CZ: keyed;
  - BR, CO, HU, PL, ZA: not found yet.
- They stay "awaiting", and SR/1 does not apply to them (W5: only `NOT_IN_SUBSCRIPTION` is permanent).

## 2. Rules for the back-fill

- **Data.** Every proposal reads only what chat 03 serves today or after the requested re-export: the 2026-11
  export plus `POST_REEXPORT_LAYOUT` roots, and declared series with a served source in `served_refs.json` (snapshot
  6c73e78). No series needs manual capture, a licence or a new subscription. Two items need a rule calendar of fixed
  months (no capture; chat 03 publishes it the way it publishes `holiday_eve`). They are marked "rule calendar".
- **Distinctness by construction (rule NA/1, proposed).** A proposed hypothesis P is a near-alias of a hypothesis H
  if either:
  - P has H's signal kind and H's driver and shares at least half of H's instruments (Jaccard ≥ 0.5). The driver is
    the series, characteristic or calendar anchor, together with its transform class: level and z-score form one
    class, change the other. A policy-rate *level* (carry) is a different driver from a policy-rate *change*
    (policy cycle); or
  - P is H's mirror (same driver and instruments, opposite sign).

  A proposal goes in only if no existing hypothesis, and no other proposal, is a near-alias of it. On approval,
  chat 02 adds NA/1 to the census as a check across every pair of hypotheses, beside the existing exact-duplicate
  and mirror checks (02-D6). Each row below names the nearest existing hypothesis and what separates it.
- **Grids.** Grids come from the existing ladders (02-D1 dense): `r_daily`, `xs_slow`, `ev` and the window ladders.
  No new ladder is created, and no grid is tuned.
- **Counting.** Under `m02-bind/1`, each universe gives 48 executables per variant (4 cost models × 4 sizings × 3
  lags). Variant counts are the dense medians of each signal kind in the census: series_ts 50, series_xs 48,
  scheduled_window 45, event_window 70, spread_ts 90. The counts below are estimates; the census gives the exact
  numbers once the grids exist.
- **Identity.** Each proposal is a new `AH-` id. Part A and C hypotheses join existing families (same `AF-`). Part B
  hypotheses are new families. No existing `AF-`, `AH-`, `AV-` or `XB-` id changes: no `alt_universes` are added to
  existing hypotheses, because that would change their ids (02-D5).

New universes used (instrument labels as in the catalogue):
- `U_EMFX19`: BRL, MXN, CLP, COP, PEN, KRW, TWD, INR, IDR, PHP, THB, ZAR, TRY, PLN, HUF, CZK, SGD, MYR, CNY. These
  are the served EM spot rates.
- `U_DMBOND12`: TU, FV, TY, US, RX, Schatz, Gilt, OAT, BTP, CN (CGB), XM (XT), YT.
- `U_DM10Y7`: TY, RX, Gilt, OAT, BTP, CN, XM.
- `U_DMXUS_POST5`: RX, Gilt, OAT, CN, XM (no JB).
- `U_CMDTY29`: every served outright commodity root after the re-export.
- `U_CARRY9`: CL, CO, NG, HO, ZC, ZS, ZW, HG, GC (the roots with a served M1M2 spread).
- `U_CNDEM4`: HG, ZS, CT, CL.
- `U_MXN1`, `U_CATTLE2` (LE, GF), `U_HEAT2` (NG, HO), `U_CL_M1M2_1` (CL_M1M2), `U_NG_M1M2_1` (NG_M1M2)
  and `U_GRAIN_M1M2_3` (ZC_M1M2, ZS_M1M2, ZW_M1M2).

No universe trades ES: equity index exposure belongs to the equities track (02-D17, 02-D18).

## 3. Part A: re-expressions inside blocked families (11 hypotheses, 35,520 executables)

These are new hypotheses in a family whose existing hypothesis cannot be served. The mechanism is unchanged; the
driver or market moves to served data. The blocked parent stays in the census, still unserved.

| # | family (blocked by) | technique | new hypothesis: driver → instruments | kind, universes | executables | economic rationale | citation | nearest servable hypothesis; what separates it |
|---|---|---|---|---|---|---|---|---|
| A1 | B1-F19 Refinancing waves force convexity receiving (mba_refi licensed) | flows | 30-year mortgage rate (`fred_housing:mortgage30`), its drop below the 52-week low → UST | series_ts; U_UST4, U_UST2 | 4,800 | MBS duration shortens as rates fall below outstanding coupons; servicers and MBS holders receive duration to re-hedge, which pushes yields down further | Hanson (2014) JFE "Mortgage convexity"; Malkhozov, Mueller, Vedolin, Venter (2016) JFE | B3-F166 reads the same series on lumber (no instrument shared) |
| A2 | B1-F46 Lunar New Year lull in industrial metals (ALI, AH) | seasonality | `record:lunar_new_year_dates` → China-demand commodities | scheduled_window; U_CNDEM4 | 2,160 | Chinese physical buying pauses over the holiday, and restocking follows it | none found (industry seasonal) | B3-F125 Golden Week (different calendar) |
| A3 | B1-F50 Copper weak into China's quarter-end credit tightening (ALI) | seasonality | the same quarter-end window → copper alone | scheduled_window; U_HG1 | 2,160 | Quarter-end loan-to-deposit checks tighten metal-backed financing, and copper is the main collateral | none found | SR/1 refused it (one root left); this is the deliberate single-root version, for the master to accept or reject |
| A4 | B2-F99 China's official PMI leads base metals (ALI) | macro surprise | `nbs_pmi` change → copper; → China-demand basket | series_ts; U_HG1, U_CNDEM4 | 4,800 | China is about half of world metal demand; its PMI is news about that demand, and prices absorb it slowly | none found | B3-F175 reads the same series on FX (no instrument shared) |
| A5 | B2-F89 Mexican tax dates drain peso liquidity (EM swaps) | event / seasonality | `record:mx_tax_deadlines` → USDMXN spot | scheduled_window; U_MXN1 | 2,160 | Firms sell dollars for pesos to pay taxes, which supports the peso into the deadline | none found | B2-F56 (mining tax: CLP and PEN, other calendar) |
| A6 | B2-F87 Eurobond issuance relieves local supply (EM swaps) | event | `em_eurobond_dates` pricing → the issuer's spot currency | event_window; U_EMFX_EB5 (COP, HUF, MXN, PLN, ZAR: the served issuers) | 3,360 | Sovereigns convert part of the dollar proceeds, and the issue signals that local supply will be lighter | none found | B2-F88 (IG upgrades: other event) |
| A7 | B1-F07 Dividend repatriation season (dividend_calendar manual) | seasonality | rule calendar of fixed payout months (Korea April; Taiwan July-August) → KRW, TWD | scheduled_window; U_EMFX_ASIA6, U_EMFX_CNY4 | 4,320 | Foreign shareholders convert dividends in a known season | none found | B1-F10 (month-end exporters: other anchor) |
| A8 | B2-F95 Southern-hemisphere harvest pressure on soybeans (manual) | seasonality | rule calendar (Brazil February-April, Argentina April-June) → ZS, ZM | scheduled_window; U_SOY2 | 2,160 | Southern harvest and farmer selling add supply in fixed months | none found | B3-F195 (softs and cotton calendar: no instrument shared) |
| A9 | B2-F62 Asian currencies follow the CNY fixing signal (cny_fix_gap manual) | momentum / lead-lag | USDCNY spot return → Asian spot rates | series_ts (lead); U_EMFX_CNY4, U_EMFX_ASIA6 | 4,800 | Regional central banks and traders treat the CNY as an anchor, so its moves reach Asian currencies with a lag | Fratzscher & Mehl (2014) EJ "China's dominance hypothesis" | B3-F135 (US front-end driver) |
| A10 | B2-F71 Foreign official demand for Treasuries (tic_official manual) | flows | H.4.1 custody holdings for foreign official accounts (`h41:custody`, WMTSECL1), weekly change → long Treasuries | series_ts; U_UST_LONG2 | 2,400 | Official reserve managers buy Treasuries price-insensitively, and the weekly custody data shows it before TIC | Warnock & Warnock (2009) JIMF | B3-F198 reads the same series on Asian FX (no instrument shared) |
| A11 | B1-F04 Inflation news strengthens credible inflation targeters' currencies | macro surprise | Cleveland Fed inflation nowcast (`cleveland_nowcast`) change → the dollar against G10 (US CPI vintages are not served) | series_ts; U_G10FX9 | 2,400 | With a credible Fed, higher inflation means higher expected policy rates and a stronger dollar | Clarida & Waldman (2008), in Asset Prices and Monetary Policy (NBER) | B1-F04 reads local CPIs on EM IT10; B5-F234 reads the nowcast on TU (no instrument shared with either) |

(A11 sits in an unblocked family; it is listed here because it re-expresses an existing mechanism on a new driver.)

## 4. Part B: new families (16 families, 26 hypotheses, 98,304 executables)

These are the techniques the catalogue lacks. It has no plain carry, momentum, long-horizon value or return
seasonality family outside equities, where the TE/NT single-stock families are related but not designated
(XM-MOMENTUM, XM-VALUE).

| # | family | technique | hypotheses: driver → instruments | kind, universes | executables | economic rationale | citation | nearest existing; what separates it |
|---|---|---|---|---|---|---|---|---|
| B1 | Policy-rate carry in G10 currencies | carry | h0: policy-rate differential against the USD (`cb_policy_rate`, served for the G10) ranked across currencies; h1: dollar carry, the average foreign-minus-US differential → the dollar basket | series_xs, U_G10FX9; series_ts, U_G10FX9 | 4,704 | High-rate currencies pay a premium for crash and global-risk exposure, and the dollar premium moves with the average differential | Lustig, Roussanov, Verdelhan (2011 RFS; 2014 JFE); Koijen, Moskowitz, Pedersen, Vrugt (2018 JFE) | B3-F176 trades policy *changes*, not levels; B6-F250 uses NFA |
| B2 | Commodity term-structure carry | carry | h0: annualised M1-M2 slope ranked; h1: own slope sign | series_xs and series_ts; U_CARRY9 | 4,704 | Backwardation means low inventories and a convenience yield, and the long earns the roll | Erb & Harvey (2006 FAJ); Gorton, Hayashi, Rouwenhorst (2013 RoF); Koijen et al. (2018) | B1-F33 (COT hedging pressure: other driver); B1-F32 (roll window: calendar) |
| B3 | Basis-momentum | momentum (term structure) | 12-month momentum of M1 minus that of M2, ranked | series_xs; U_CARRY9 | 2,304 | Slope changes reveal imbalances between hedgers and speculators along the curve | Boons & Prado (2019 JF) | B2 (level of slope, not its momentum) |
| B4 | Currency momentum | momentum | h0: own 1-12 month return, volatility-scaled; h1: past return ranked | series_ts, U_G10FX9 and U_EMFX19; series_xs, U_H10_14 and U_EMFX19 | 9,408 | Investors underreact to currency news; limits to arbitrage keep the drift alive | Menkhoff, Sarno, Schmeling, Schrimpf (2012 JFE); Moskowitz, Ooi, Pedersen (2012 JFE) | B3-F170 (short-horizon reversal after large moves, managed currencies: other driver and horizon, not a mirror) |
| B5 | Commodity momentum | momentum | h0: own return, volatility-scaled; h1: past return ranked | series_ts and series_xs; U_CMDTY16, U_CMDTY29 | 9,408 | Slow diffusion of supply and demand news | Miffre & Rallis (2007 JBF); Asness, Moskowitz, Pedersen (2013 JF) | B4-F209 (52-week-high proximity: other characteristic); B5-F247 (streaks) |
| B6 | Bond-futures momentum | momentum | h0: own return, volatility-scaled; h1: past return ranked | series_ts, U_DMBOND12 and U_DM10Y7; series_xs, U_DM10Y7 | 7,104 | Rate cycles are persistent and priced late | Moskowitz, Ooi, Pedersen (2012); Asness, Moskowitz, Pedersen (2013) | B3-F177 (Fed cycle via policy-rate data, UST only) |
| B7 | Currency value (long-horizon reversal) | value | minus the 5-year return, ranked | series_xs; U_H10_14, U_EMFX19 | 4,608 | Real exchange rates mean-revert over years | Asness, Moskowitz, Pedersen (2013); Menkhoff, Sarno, Schmeling, Schrimpf (2017 RFS) | none on this horizon |
| B8 | Commodity value (long-horizon reversal) | value | minus the 5-year return, ranked | series_xs; U_CMDTY16, U_CMDTY29 | 4,608 | Supply responds to high prices over years | Asness, Moskowitz, Pedersen (2013) | none on this horizon |
| B9 | Return seasonality across asset classes | seasonality | average return in the same calendar month over past years, ranked | series_xs; U_CMDTY29, U_H10_14, U_DMBOND12, U_EMFX19 | 9,216 | Recurring calendar demand (harvest, heating, fiscal and reporting dates) earns a premium | Heston & Sadka (2008 JFE); Keloharju, Linnainmaa, Nyberg (2016 JF) | calendar families use fixed windows, not a ranked same-month history |
| B10 | US macro news moves the dollar | macro surprise | h0: payrolls (`us_surveys:payrolls`, first vintage); h1: jobless claims (`jobless_claims`); h2: GDPNow (`gdpnow`); h3: Empire and Philly surveys (`us_surveys:empire`, `us_surveys:philly`) → the dollar | series_ts; U_G10FX9, U_EMFX19 | 19,200 | US growth news moves expected rate differentials; FX absorbs it with a lag | Andersen, Bollerslev, Diebold, Vega (2003 AER); Faust, Rogers, Wang, Wright (2007 JME) | B2-F77, B4-F223 and B5-F235 read these series on Treasuries (no instrument shared) |
| B11 | US term premium spills into other DM bonds | macro / cross-market | ACM term premium change (`acm_term_premium`) → DM ex-US 10-year futures | series_ts; U_DMXUS_POST5 | 2,400 | Global investors arbitrage term premia across markets, and the US premium leads | Jotikasthira, Le, Lundblad (2015 JFE) | B4-F206 (same series on UST: no instrument shared); B1-F22 (daily close spillover: other driver) |
| B12 | FOMC-cycle even weeks | event / seasonality | even weeks 0, 2, 4, 6 after FOMC meetings (`record:cb_meeting_dates@bank=fed`: see §7) | scheduled_window; U_UST4, U_G10FX9 | 4,320 | Fed information leaks into markets through the intermeeting cycle in even weeks | Cieslak, Morse, Vissing-Jorgensen (2019 JF) | B1-F18 and B3-F129 (announcement-day premium: other offsets) |
| B13 | Treasury curve momentum | momentum (spread) | own trend of the 2s10s futures spread | spread_ts; U_UST4 legs TU/TY | 4,320 | Monetary cycles move the curve slowly and persistently | Durham (2015) FRBNY Staff Report 657 | B1-F21 (conditioned on policy surprises); B3-F141 (policy-path data) |
| B14 | Inventories set the calendar spread (theory of storage) | value / fundamentals | h0: EIA crude stocks (`eia_storage:crude`) against the 5-year seasonal → CL M1M2; h1: gas storage level (`eia_gas_storage_level`) → NG M1M2; h2: WASDE ending-stocks revision → grain M1M2 | series_ts; U_CL_M1M2_1, U_NG_M1M2_1, U_GRAIN_M1M2_3 | 7,200 | Low stocks raise the convenience yield and steepen backwardation | Working (1949 AER); Gorton, Hayashi, Rouwenhorst (2013) | B1-F34, B4-F232 and B6-F258 read the same data on outrights (instruments differ: spreads) |
| B15 | Drought forces cattle herd liquidation | macro / fundamentals | `drought_monitor:wheat` (winter-wheat drought, the Southern Plains grazing that stocker cattle use; pasture drought is not served) → LE, GF | series_ts; U_CATTLE2 | 2,400 | Drought on wheat pasture forces stocker and cow sales now (more supply) and a smaller herd later | none peer-reviewed (USDA ERS analyses) | B3-F184 (same series on ZW: no instrument shared) |
| B16 | El Niño warms the US winter and weakens heating fuels | macro / weather | `oni_index` → NG, HO | series_ts; U_HEAT2 | 2,400 | El Niño winters are milder in the northern US, so heating demand falls | Brunner (2002 REStat) | B1-F48 and B3-F182 (same series on softs and soy: no instrument shared) |

## 5. Part C: existing mechanisms on new served markets (16 hypotheses, 37,200 executables)

These are new hypotheses inside servable families, with the family's characteristic on a market it does not yet
trade. Under NA/1 they share no instrument with the parent hypothesis. They add breadth, not new economics, but
without them the servable census stops near 970,000. Most have a citation showing the effect in that asset class.

| # | family | new universe | kind | executables | citation for the new market |
|---|---|---|---|---|---|
| C1 | B4-F209 Anchoring on the 52-week high | U_H10_14 | series_xs | 2,304 | George & Hwang (2004 JF), stocks; none for FX |
| C2 | B4-F209 | U_DMBOND12 | series_xs | 2,304 | none |
| C3 | B4-F208 Commodity lottery preference | U_H10_14 | series_xs | 2,304 | Bali, Cakici, Whitelaw (2011 JFE), stocks |
| C4 | B4-F208 | U_DMBOND12 | series_xs | 2,304 | none |
| C5 | B4-F210 Disposition effect in futures | U_H10_14 | series_xs | 2,304 | Grinblatt & Han (2005 JFE), stocks |
| C6 | B5-F243 Betting against beta | U_DMBOND12 | series_xs | 2,304 | Frazzini & Pedersen (2014 JFE): Treasuries |
| C7 | B5-F243 | U_H10_14 | series_xs | 2,304 | Frazzini & Pedersen (2014): currencies |
| C8 | B4-F203 Illiquidity premium | U_DMBOND12 | series_xs | 2,304 | Amihud (2002 JFM), stocks |
| C9 | B5-F245 Speculative turnover predicts reversal | U_DMBOND12 | series_xs | 2,304 | none |
| C10 | B3-F188 Open-interest growth signals demand | U_DMBOND12 | series_xs | 2,304 | Hong & Yogo (2012 JFE): bonds and currencies |
| C11 | B4-F211 Moves on thin sessions revert | U_EMFX19 | series_ts | 2,400 | none |
| C12 | B5-F247 Extrapolation after long streaks reverses | U_H10_14 | series_ts | 2,400 | none |
| C13 | B3-F187 Volatility targeting forces selling | U_G10FX9 | series_ts | 2,400 | none |
| C14 | B3-F185 Abnormal-volume moves reverse | U_DM10Y7 | series_ts | 2,400 | Gervais, Kaniel, Mingelgrin (2001 JF), stocks |
| C15 | B4-F233 Low-liquidity holiday sessions in FX revert | U_EMFX19 | series_ts | 2,400 | none |
| C16 | B3-F172 New-year allocations leave the dollar | U_EMFX19 | scheduled_window | 2,160 | none |

## 6. Counts

| part | families (new) | hypotheses | hypothesis-universes | executables (est.) |
|---|---|---|---|---|
| A: re-expressions in blocked families | 0 (11 existing) | 11 | 15 | 35,520 |
| B: new families | 16 | 26 | 41 | 98,304 |
| C: existing mechanisms on new markets | 0 (13 existing) | 16 | 16 | 37,200 |
| **total** | **16** | **53** | **72** | **171,024** |

By technique:

| technique | executables |
|---|---|
| carry | 9,408 |
| momentum (time-series, cross-section, basis, curve, lead-lag) | 37,344 |
| value (long-horizon reversal, storage) | 16,416 |
| macro surprise | 28,800 |
| seasonality and calendar | 26,496 |
| event | 3,360 |
| flows | 7,200 |
| existing characteristics on new markets (Part C) | 37,200 |
| weather and fundamentals | 4,800 |

Census after the back-fill: 259 + 16 = **275 families**, 323 + 53 = **376 hypotheses**, and about 1,185,408
executables. Of these, about **1,007,000** are servable once the temporary blocks clear (835,920 + 171,024). The
permanently blocked 178,464 stay in the census as registered, unserved hypotheses. Dropping them would change
nothing already registered.

## 7. What it needs before it can be added

- **Characteristics** (chat 02, in `hte_bundles`; code only, no data): own and ranked past return (`mom`), minus the
  5-year return (`lhr`), same-calendar-month mean (`seas`), M1-M2 slope and its momentum (`carry`, `basismom`), and
  policy-rate differential as a fam_xs series. A synthetic-panel test runs each one, as for the existing
  characteristics.
- **FOMC dates in the meeting calendar** (chat 03, a mapping): `record:cb_meeting_dates` serves ECB and BoE
  meetings today. Its source, `cb_decisions`, already holds the US decisions behind `cb_policy_rate:US`. Without
  this, B12 is dropped (4,320).
- **Two rule calendars** (chat 03): payout months (A7) and southern harvest months (A8). Both are fixed months with
  no capture. Without them, A7 and A8 are dropped (6,480).
- **New universes** (§2), all on served roots.

## 8. Decision

| id | decision | recommended answer | what it blocks |
|---|---|---|---|
| 02-D20 | Approve the back-fill as batch 7: parts A, B and C, or a subset | **Approve A, B and C (171,024; servable census about 1,007,000)**. A and B alone give 133,824 (about 970,000 servable) | batch 7 authoring, the NA/1 check, the new characteristics |
| 02-D21 | Adopt NA/1 as a census check for every batch, not only batch 7 | **Yes** | the distinctness test on all 376 hypotheses |
| 02-D23 | B1-F11 on `U_G10FX9`: NO has no 2-year government yield (Norges Bank publishes bills and 3, 5 and 10 years) | **Interpolate linearly between the 12-month bill and the 3-year yield, both from Norges Bank's own curve, each day as published.** That keeps the 2-year tenor; a 3-year proxy would change it. NZ stays awaiting (a manual download, not permanent) | B1-F11 on U_G10FX9 (with NZ) |
| 02-D22 | A3: copper alone in B1-F50, which SR/1 refused for having one root | **Reject** (SR/1's two-root floor exists for a reason) | 2,160 |

## 9. Decisions and what was authored (batch 7)

The master decided on 22 December 2026:
- 02-D20: approved, with the CF/1 cut. B1, B2, B4, B5, B6, B7 and B8 (core-factor replicas, about 44,544) are
  dropped.
- 02-D21: NA/1 census-wide. Registered pairs are reported, never dropped.
- 02-D22: A3 rejected.
- 02-D23: NO 2-year by interpolation.

**Batch 7 as authored** (`manhattan/families/batch_07.yaml`, cards in `BATCH_07.md`): **30 families, 46
hypotheses, 123,600 executables** at dense under `m02-bind/1`. With B1-F25's gold hypothesis retired (NA/1),
the census is **289 families, 368 hypotheses, 19,648 variants and 1,137,024 executables**, with no duplicate, mirror, NA/1 pair or CF/1 replica in batch 7.

Changes from the approved list, each for a stated reason:
- **Parts A and C are new families with a `parent`**, not new hypotheses inside the old families. A batch cannot
  add hypotheses to an inherited family without leaving them out of every batch's committed mapping. `parent` is
  the catalogue's existing form for "the same mechanism on a new market or new data" (02-D11). Each is its own
  scientific class.
- **A10 is dropped.** B2-F71 already has a hypothesis on H.4.1 custody holdings for Treasuries; A10 would have
  duplicated it.
- **B7-F262 has no copper-only universe.** NA/1 flagged it against B2-F99 (Jaccard 0.5); it is the single-root
  case A3 was rejected for.
- **B12 (FOMC-cycle even weeks) is dropped.** The effect is documented for equities, and ES belongs to the
  equities track. The catalogue's window kinds cannot express "weeks after an anchor", and the event form needs
  the FOMC mapping that is still queued.
- **C11 (thin sessions in EM currencies) is dropped.** Spot FX has no volume, so thin sessions cannot be detected.
- **B10's jobless claims are their own family (B7-F272).** Rising claims are bad news, so the family's sign is the
  opposite of B7-F271's.
- **The FX characteristics are on H.10 currencies only**, because the fx panel serves those spot series under the
  `h10_logfx` names.
- **C5 (disposition) is on bond futures, not currencies (B7-F280).** The capital-gains overhang needs turnover,
  and spot FX has no volume or open interest.

Converter status after the re-export (detail in the README):
- Converts: every batch-7 hypothesis except the ones below.
  - Basis-momentum has a new template, `fam_bxs`. It ranks the 252-row change of each root's own M1M2 spread,
    paired by root name (Brent: root B, spread CO_M1M2).
  - FX spot characteristics are computed on the panel. Chat 03 types them as `cum` roots that do not exist, so
    its name is not used (README).
- Waits on chat 03:
  - the two rule calendars (B7-F265 and B7-F266, already queued);
  - EM holiday calendars for `holiday_ret` (B7-F288).
- **Cannot run in HTE: B7-F270 (return seasonality).** A same-month mean over 5 to 20 years needs years of
  history, and HTE's warm-up is 260 rows (`manhattan.hte.templates.MAX_LOOKBACK`). The data are served, but only a
  long-history engine can screen it. It stays in the census unless the master prefers to replace it (02-D24).

## 10. Addendum: factor-distinct replacements for the CF/1 cut (for approval, not in the census)

Replaces the about 44,544 cut by CF/1. The same standard applies: served or re-export data only, NA/1 against
the census and batch 7, and CF/1 by construction. No characteristic below is the carry, trend, value or
buy-and-hold definition of chat 01's CORE_FACTORS_DRAFT on its domain. Counts use the dense medians of §2.

| # | proposed family | technique | hypotheses: characteristic → universe | kind | executables | economic rationale | citation | nearest existing; why not a near-alias or a core factor |
|---|---|---|---|---|---|---|---|---|
| R1 | Residual momentum | momentum, factor-neutral | the 126-row sum of residual returns after regressing each market on its domain's equal-weight basket over the previous 126 rows, ranked → U_CMDTY30, U_H10_14, U_DMBOND11 | series_xs | 6,912 | Momentum in the part of the return that the common factor does not explain: firm-specific underreaction without the crash risk of raw momentum | Blitz, Huij and Martens (2011, JEF) | The core trend factor is raw own-return momentum. This is the residual of a basket regression, so the hedge does not remove it by construction. NA/1: a new characteristic |
| R2 | Idiosyncratic volatility in futures and currencies | risk / behavioural | 63-row residual volatility against the domain basket, ranked → U_CMDTY30, U_H10_14 | series_xs | 4,608 | Investors overpay for volatile, lottery-like markets; the high-idiosyncratic-volatility markets earn less | Fuertes, Miffre and Fernandez-Perez (2015, JFM) | B4-F208 and B7-F279 rank skewness, not volatility |
| R3 | Coskewness with equities | risk premium | 252-row coskewness with ES returns, ranked → U_CMDTY30, U_H10_14, U_DMBOND11 | series_xs | 6,912 | Assets that crash when equities crash pay a premium; this is the third-moment version of downside beta | Harvey and Siddique (2000, JF) | B4-F201 and B5-F244 use downside beta, the second moment, and only on FX and commodities |
| R4 | Short-term reversal across futures and currencies | liquidity provision | minus the 5-row return, ranked → U_CMDTY30, U_H10_14, U_DMBOND11 | series_xs | 6,912 | Liquidity providers are paid for absorbing a week's order imbalance, which reverses | Lehmann (1990, QJE); Bianchi, Drew and Fan (2016, JBF) | The core trend factor is 1 to 12 months (CF/1: a lookback under 21 rows is not trend). B4-F211 and B3-F185 are conditional reversals (thin or heavy volume) |
| R5 | Speculators pay for immediacy | hedging pressure (flow) | the weekly change in managed-money net positions, ranked (`cot_disagg:mm`, change) → U_CMDTY16; and per market → U_CMDTY8 | series_xs, series_ts | 4,704 | Speculators who trade demand liquidity from hedgers; the price concession reverses over the next weeks | Bessembinder (1992, RFS); De Roon, Nijman and Veld (2000, JF) (a 2020 citation replaced, §13) | B1-F09 reads the level of the same positions (crowding, the level class); this reads the change (NA/1: another transform class). B1-F33 reads producers' positions |
| R6 | Leveraged funds' flows in Treasury and currency futures | hedging pressure (flow) | the weekly change in leveraged-fund net positions (`cot_tff`, change) → U_UST4, U_G10FX9 | series_ts | 4,800 | Hedge funds' position changes demand liquidity from dealers and asset managers and partly reverse | De Roon, Nijman and Veld (2000, JF), financial futures included (a 2020 citation replaced, §13) | B1-F09 reads the TFF level on the same instruments (the level class) |
| R7 | Seasonal calendar spreads | seasonality (term structure) | the NG M1M2 spread into the withdrawal season (October end); the corn and soybean M1M2 spreads through the old-crop/new-crop switch (August end); the HO M1M2 spread into winter (September end) | scheduled_window | 6,480 | Storage cycles make the front-against-next spread swing on fixed seasonal dates, and hedgers pay to roll across them | Working (1949, AER); Fama and French (1987, JB) | B3-F194 (NG outright in spring) and B3-F191 (the heating oil to gasoline spread) trade other instruments. The instruments here are calendar spreads, not the carry factor's ranked slope |
| **total** | | | | | **41,328** | | | |

R1 to R4 need new runner-side characteristics in `hte_bundles` (code only, no data). R1, R2 and R4 fit HTE's
260-row warm-up (126+126, 63 and 5 rows). R3 needs ES on the panel, which it holds. R5 to R7 use templates that
exist today.

With the addendum, the replacement total is 123,600 + 41,328 = **164,928**, against the 178,464 that can never be
served. The servable ceiling becomes about 835,920 + 164,928 = **1,000,848**.

| id | decision | recommended answer | what it blocks |
|---|---|---|---|
| 02-D24 | B7-F270 (return seasonality) cannot run in HTE (its history exceeds the 260-row warm-up). Keep it for a long-history engine, or replace it? | **Keep it** in the census, marked "long-history engine", and do not count it as HTE-servable | the HTE coverage count (9,216 executables) |
| 02-D25 | Approve the addendum R1 to R7 as batch 8 | **Approve all seven (41,328)** | batch 8 authoring and the four new characteristics |

## 11. Batch 8: the CF/1 replacements as authored (02-D24, 02-D25)

The master decided:
- 02-D24: keep B7-F270 for a long-history engine, out of the HTE screen's input and the servable count;
- 02-D25: approved R1 to R7, authored as batch 8 (`manhattan/families/batch_08.yaml`, cards in `BATCH_08.md`).

| family | R | hypotheses | executables |
|---|---|---|---|
| B8-F290 residual momentum | R1 | commodities 30, H.10 14, DM bonds 11 | 6,912 |
| B8-F291 idiosyncratic volatility | R2 | commodities 30, H.10 14 | 4,608 |
| B8-F292 coskewness with ES returns | R3 | commodities 30, H.10 14, DM bonds 11 | 6,912 |
| B8-F293 short-term reversal (5 rows) | R4 | commodities 30, H.10 14, DM bonds 11 | 6,912 |
| B8-F294 speculators pay for immediacy (Bessembinder 1992; De Roon, Nijman and Veld 2000) | R5 | cross-section on CMDTY16, time series on CMDTY8 | 3,456 |
| B8-F295 leveraged funds' flows reverse | R6 | UST4, G10FX9 | 4,320 |
| B8-F296 heating-season calendar spreads | R7 | NG M1M2 (October end), HO M1M2 (September end) | 4,320 |
| B8-F297 old-crop premium at the crop switch | R7 | corn and soybean M1M2 (August end) | 2,160 |
| **total** | | **18** | **39,600** |

R7 is split into two families because their signs differ: the heating season tightens the spreads, while the
crop switch loosens them.

**Tests:**
- Batch 8 has no duplicate, mirror, NA/1 pair or CF/1 replica.
- R4's `ret5` stays strictly below CF/1's 21-session threshold, and a `ret21` is flagged as trend.
- R3 reads ES returns.
- Each new characteristic matches its definition on random data.
- Every batch-8 bundle runs on the synthetic post-re-export panel.

**Census:** 297 families, 386 hypotheses, 20,473 variants, **1,176,624 executables**.

**Coverage:** 54.2% today (637,152) and 78.1% after the re-export (919,152).

**Servable ceiling:** 1,176,624 − 178,464 (never servable) − 6,912 (long-history engine) = **991,248
HTE-servable** once the temporary blocks clear. That is 980,304 if the partial-calendar judgements stay blocked.

## 12. After chat 04's batch-7 review and census dry run

- **B7-F265 and B7-F266 convert on rule anchors.** These are the same fixed months as chat 03's window calendars;
  see the README for why the window edges are not used. B7-F266 is now two hypotheses (Brazil and Argentina).
- **B7-F287 drops TY** (N1).
- **Registered:** 297 families, 387 hypotheses, 20,518 variants, **1,178,784** executables.
- **Screened by HTE:** 296 families, 384 hypotheses, 20,374 variants, **1,171,872** executables.
- **Coverage:** 54.8% today and 78.7% after the re-export, of the registered total.
- **HTE-servable ceiling:** **993,408**.

## 13. After chat 04's batch-8 review

- **B8-1:** R4's look-backs are cut to 1, 5, 10 and 16 rows (−2,304 executables).
- **B8-2:** the post-2019 citation is replaced. R5 and R6 now cite Bessembinder (1992, RFS) and De Roon, Nijman and
  Veld (2000, JF); the 2020 citation in §10 is withdrawn.
- **Registered:** 297 families, 387 hypotheses, 20,470 variants, **1,176,480** executables.
- **Screened:** 296 families, 384 hypotheses, 20,326 variants, **1,169,568** executables.
- **Coverage:** 54.8% today and 78.9% after the re-export.
- **HTE-servable ceiling:** **991,104**.
