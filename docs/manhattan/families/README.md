# Manhattan families (chat 02)

Real hypotheses for the million-executable campaign ([FORWARD_RECORDING_CAMPAIGN.md](../FORWARD_RECORDING_CAMPAIGN.md)
sections 2 and 3). Status: drafts for Ethan's review. **Nothing is frozen, pre-registered, registered or run.**
Freezes are Ethan's (hard rule 4).

| file | what |
|---|---|
| [THE_MILLION.md](THE_MILLION.md) | definition of the million, the versioned mapping, the honest census |
| [BATCH_01.md](BATCH_01.md) | 50 family cards (generated from `manhattan/families/batch_01.yaml`) |
| [BATCH_01_CENSUS.md](BATCH_01_CENSUS.md) | counts per family, domain, kind; the campaign plan (generated) |
| [BATCH_02.md](BATCH_02.md) | 70 family cards, B2-F51 to B2-F120 (generated from `manhattan/families/batch_02.yaml`) |
| [BATCH_02_CENSUS.md](BATCH_02_CENSUS.md) | batch-2 counts at both candidate grid densities; duplicates across batches 1 and 2 (generated) |
| [BATCH_03.md](BATCH_03.md) | 79 family cards, B3-F121 to B3-F199 (generated from `manhattan/families/batch_03.yaml`) |
| [BATCH_03_CENSUS.md](BATCH_03_CENSUS.md) | batch-3 counts at both densities; duplicates across batches 1 to 3 (generated) |
| [BATCH_04.md](BATCH_04.md) | 34 family cards, B4-F200 to B4-F233 (generated from `manhattan/families/batch_04.yaml`) |
| [BATCH_04_CENSUS.md](BATCH_04_CENSUS.md) | batch-4 counts at both densities; duplicates across batches 1 to 4 (generated) |
| `manhattan/families/kinds.py` | signal kinds `series_ts`, `series_xs`, `spread_ts`, `signed_window`; rule anchors |
| `manhattan/families/catalogue.py`, `census.py` | schema, identities, mapping, census (`python -m manhattan.families.census`) |

**Blindness.** The author saw no outcome. No family was backtested; no `results/` performance file, exploration
result or return statistic was read; nothing was ranked. Every family is **adaptive channel: zero evidential weight on
reserve history.** Its forward record after its own freeze carries weight.

## 1. Decisions for Ethan

| id | question | recommendation | blocks |
|---|---|---|---|
| 02-D1 | Grid density for batches 2+: about 100 variants per hypothesis (plan: about 410 families reach a million) or batch 1's about 26 (about 2,650 families)? | **About 100, cap 200** (`MAX_GRID`): evidence is counted per family, and family portfolios of dense effects do not lose power with `m`; S13 E1b's cost falls on single sparse variants | grid widths of batch 2 onward |
| 02-D2 | Count non-primary bindings (liquid-core universe, three cost models, two sizings) as campaign executables? | **Yes, as compute only**; they never enter a family portfolio or a denominator | the definition of "the million" |
| 02-D3 | Unit of "unique executable": code-free `XB-` (variant, universe, cost, sizing) rather than `AX-` (which adds the code version)? | **`XB-`**, per S13 section 3; `AX-` stays the attempt-level identity | census and HTE identity mapping |
| 02-D4 | Confirm that every chat-02 family is adaptive (zero reserve weight), and that blind batches come only from the isolated generator | **Confirm.** Reusing these mechanisms in the blind template would leak them; keep the template's content independent | channel tags of all batches |
| 02-D5 | First forward-recording batch (FORWARD_RECORDING_CAMPAIGN section 2) | **These 15**, which need only rule calendars or public data: B1-F02, F09, F10, F12, F14, F16, F17, F26, F28, F31, F33, F34, F37, F44, F47. Instruments still need price capture (chat 03) | the owner freeze of the first forward batch |
| 02-D6 | Near relations that are not exact duplicates: B1-F10 vs G02 (same anchor, opposite sign, different currencies); B1-F01 vs G02 and readiness F04; B1-F04 vs F30 (same driver); B1-F05 vs F14 (reverse lead); B1-F39 vs F46 (same calendar, opposite sign, different metals); B1-F32 vs F45 (same spreads, different days) | **Separate classes, flagged to the critic**; only exact economics or exact mirrors merge (S13 M1, section 4.5) | NT-8 / D-1 counting |
| 02-D7 | Register the new anchors in PR #115's `scheduled_window`, and the four new kinds in `manhattan.ops.compiler` after PR #115 merges; keep all of them out of `compiler.KINDS` (the blind prompt) until you decide, as PR #115 question 9 | **Yes, after #115 merges; blind prompt unchanged** | compiling batch 1: 47 hypotheses use the new kinds, 27 use PR #115's |
| 02-D8 | Count the 40 TE/NT equity catalogue families in the million as authored elsewhere | **Yes**, one plan row, not re-authored by chat 02 | the equities row of the plan |
| 02-D9 | Series derived from licensed settlements (crush and crack margins, gold-silver and wheat-corn ratios, Treasury returns at foreign closes) | **Allowed only as runner-side derived series inside em-macro-data custody, never committed** (hard rule 7) | B1-F22, F35, F40, F49 |
| 02-D10 | Primary sizing of window hypotheses, given `VT10`'s cap on mostly-flat strategies (PR #115 section 8) | **Keep VT10 as primary sizing; EW as the second binding**, so the cap's effect is visible in the robustness set | primary binding of 31 window hypotheses |
| 02-D11 | Families that take a batch-1 mechanism to a new market or data source (`parent`, 12 in batch 2): separate scientific classes? | **Yes, separate classes with `parent_family`** (ARCHITECTURE section 3); the critic sees the link. Merging them would need M2/M3 evidence on data, which is outcome-blind only on positions | class counts of batch 2 |
| 02-D12 | Anchors on non-US calendars: `gotobi` (Tokyo), `holiday_eve` and the tax-date anchors read the universe's rule calendar, which only has US calendars today | **Add Tokyo, TARGET and the EM calendars to `manhattan.ops.timing` before those hypotheses compile** (chat 03 / #115) | B2-F51, F78, F83, F89 |
| 02-D13 | Norgate-derived columns (realised volatility, abnormal-volume return, open-interest growth, limit-move indicator, named log spreads and ratios) are computed runner-side. Where are their definitions fixed? | **In chat 03's loader, as declared, tested derivations whose code hash enters each hypothesis's data contract before freeze** | 22 batch-3 families |
| 02-D14 | The Turkish lira is not on H.10 (B3-F174; B2-F52, F57, F58 and F67 also use TRY) | **Source TRY from the CBRT's public rates, or drop the TRY legs before freeze** | the TRY legs of five families |

**Batch 2 and grid density.** Batch 2's grids are *ladders*: every value an axis may take. `catalogue.with_density`
turns them into grids of about 26 (`coarse`) or about 100 (`dense`) points, so either answer to 02-D1 fills them
without rewriting a family. Family IDs do not depend on the density. Batch 2 inherits batch 1's universes and data
contracts unchanged, and 12 of its families name a batch-1 `parent` (the same mechanism in a new market or on new
data; ARCHITECTURE section 3).

| | families | hypotheses | variants (coarse / dense) | executables (coarse / dense) |
|---|---|---|---|---|
| batch 1 | 50 | 74 | 1,962 | 18,882 |
| batch 2 | 70 | 79 | 1,863 / 5,005 | 13,344 / 34,812 |
| batch 3 | 79 | 100 | 2,319 / 7,250 | 15,030 / 45,972 |
| batch 4 | 34 | 36 | 864 / 1,926 | 7,920 / 17,280 |
| together | 233 (233 classes; no duplicate or mirror across batches) | 289 | | 55,176 / 116,946 |

**Batch 3 follows the data path.** 79 of its 100 hypotheses need only Norgate futures (settlements, volume, open
interest), H.10 FX spot or rule calendars. The other 21 use public series (FRED, CPI, policy rates, USDA, NOAA,
CME margin notices, IMD, Drought Monitor) or public record calendars. None needs EM swaps, and none uses licensed data
beyond Norgate. 27 of its families name a parent in batch 1 or 2.

**Batch 4 fills coverage gaps, and is smaller on purpose.** The coverage table of batches 1 to 3 showed few
risk-premium families (12, one of them in FX), few behavioural ones (8), little gold (15), and almost no
cross-sectional (`series_xs`, 3 hypotheses), conditioned-window (`signed_window`, 4) or event (`event_window`, 5)
hypotheses. Batch 4 is aimed at those gaps. Ideas without a nameable counterparty or a real kill condition were
dropped instead of being written up, so it has 34 families rather than about 80.

| | risk premium | behavioural | gold families | `series_xs` | `signed_window` | `event_window` |
|---|---|---|---|---|---|---|
| batches 1 to 3 | 12 (FX: 1) | 8 | 15 | 3 | 4 | 5 |
| batches 1 to 4 | 20 (FX: 4) | 13 | 20 | 11 | 7 | 8 |

EM rates stay thin (12 families) because no source exists for EM swaps (03-D9).

## Self-review: the ten weakest families (flagged for Ethan to cut)

Judged on the economics and the testability of each mechanism only. No outcome was seen. Cutting a family before
its freeze costs nothing; keeping a weak one costs screening power for every other family in its batch (S13 E4).

| family | why it is weak | suggestion |
|---|---|---|
| B1-F22 Asynchronous-close spillover | No economic counterparty: it is a measurement effect of closing times. The capturable part happens at the foreign open, which daily data cannot see. It needs intraday data (licensed) | cut, or keep only as a control that other families must beat |
| B1-F50 Copper weak into China's quarter-end credit tightening | Depends on commodity-financing deals whose size has been much smaller since about 2014 (UNVERIFIED). The kill condition may already hold | cut |
| B2-F51 Tokyo gotobi importer dollar demand | Real, but intraday: it acts at the 09:55 Tokyo fix and is gone by a daily close. Costs dominate at daily resolution | cut unless intraday fixes become available |
| B2-F67 Tourist season inflows | Tourism receipts are spread over months and small relative to FX turnover; TRY policy shocks swamp them. Seasonality is public and is likely priced | cut |
| B3-F123 Weekend jump-risk premium in energy | One-day windows, 52 a year: the premium per window is small and costs are large. The tail is heavy (weekend OPEC decisions) | keep only if 02-D10 sizing is VT10 with a declared stress loss; otherwise cut |
| B3-F125 Golden Week lull in Chinese metal buying | Gold and copper are global markets and Chinese buyers pre-position; the counterparty's size is unclear | cut |
| B3-F128 Japanese bonus-season retail carry buying | Anecdotal flow, small relative to AUD and NZD turnover, and timing varies by employer | cut |
| B3-F164 Feed costs pass into milk prices | Class III milk is illiquid, the lag is long and uncertain, and policy (dairy margin programmes) interferes | cut |
| B3-F199 Gold-oil ratio and producer hedging | Gold miners have hedged little since the 2000s, so the named counterparty barely exists | cut |
| B4-F209 Anchoring on the 52-week high | Its positions are likely close to time-series trend (a core factor) and to T26. The core hedge may leave nothing, and the critic may block it as a near-duplicate of T26 | cut unless S13 M3 on positions shows it is distinct |

**Kill conditions sharpened.** 72 families in batches 2 to 4 had one-line kill conditions such as "No lead
forward." Each now names the observable failure and a structural change that would end the mechanism, and a test
requires every counterparty and kill condition to say something specific. Kill conditions are part of a family's
identity, so the IDs of 19 batch-2 and 39 batch-3 families changed (including batch-3 families whose batch-2
parent changed). Nothing had been frozen. Batch 1 is unchanged.

Runners-up: B3-F172 (new-year allocation outflows: no sized counterparty), B3-F186 (limit moves: limits now rarely
bind), B4-F206 (model term premium: close to the bond value and carry core factors).

## 2. Relation to earlier drafts

- **G01-G12** (genesis): the draft never reached the repository ([N3 handoff](https://github.com/EthanC100/em-macro/tree/claude/manhattan-genesis-n3-1xkz4i/docs/manhattan/genesis)).
  Only G02 (records) and G03 (skeleton) exist; batch 1 does not restate them.
- **Readiness inventory F01-F10** (`docs/manhattan/ops/genesis_data_readiness.json`, all `specification: missing`):
  batch 1 supplies specifications for F01 (B1-F09), F02 (B1-F32), F03 (B1-F15), F05 (B1-F20, US only), F06 (B1-F05,
  the change form; the level-model question stays open), F08 (B1-F28, F29), F09 (B1-F35), F10 (B1-F18), and an
  exposure-proxy form of F04 (B1-F01). F07 (options) is not covered: there is no options asset class.
- **A01-A05**: their texts are not in the repository. A01 (Mexican tax deadlines) is known from PR #115 and is not
  restated; B1-F27 uses a different statutory calendar (pension contributions). A03 needs a rates universe, which
  `U_UST4` and `U_EMR*` declare.
- **trials.csv and T25-T26**: no family restates basis momentum (T25), diversified futures trend (T26), commodity carry
  (G19) or the carry-crash filter (G15). Near relations are named on each card.

## 3. For chat 03 (data the engine cannot read yet)

1. **Universes** (82 instruments): G10 FX spot (9); EM FX spot (BRL MXN CLP COP PEN KRW TWD INR IDR PHP THB ZAR TRY
   PLN HUF CZK); Treasury futures TU FV TY US; Bund, Gilt, JGB, ACGB and CGB futures; EM swaps 2y/5y (BRL MXN CLP COP
   ZAR PLN HUF CZK KRW) and 10y (MXN ZAR); commodity futures CL CO HO RB NG ZC ZW KE ZS ZM ZL KC SB CC CT HG SI GC LE
   HE and aluminium; front-minus-second spread instruments for CL CO NG HO ZC ZS ZW HG. Batch 2 adds Schatz (DU), OAT
   and BTP futures, MXN 2y on its own, and platinum and palladium futures.
2. **Declared series** (daily): equity index levels and month/quarter-to-date differentials, 2-year yield
   differentials, H.15 10-year nominal and TIPS yields, exporter FX basket, PTAX, foreign equity net buying, ETF gold
   holdings, exchange stocks, settlement-derived margins and ratios (02-D9), Treasury returns at foreign closes.
3. **Declared series** (weekly or slower, per-vintage `release_dates`): CFTC TFF and Disaggregated, EIA storage, MBA
   refinancing, USDA Crop Progress, NOAA degree days, foreign bond holdings, FX reserves, CPI, policy rates, fiscal
   balances, coupon sizes, IMF gold holdings, ONI, dividend calendars. Capture of non-daily sources does not exist
   (`manhattan.ops.data` captures daily-lag sources only).
4. **Batch 2 adds**: H.4.1 (reserves, swap lines, custody, SOMA), CP rates, H.15 2y/5y/10y, Bundesbank 10y,
   EIA daily WTI spot and the weekly petroleum report's items, MoF weekly flows, SNB sight deposits, Norges Bank FX
   announcements, published intervention, current accounts, industrial production, external debt service, PBoC
   parity, Chilean AFP forwards, BCRA rate, Treasury bill announcements, TIC, IG issuance (licensed), jobless claims,
   MTS, reserve requirements, EM real yields and spot, USDA exports, flash sales, cattle on feed, hogs and pigs, crop
   condition, planting progress, southern-hemisphere harvest, BSEE shut-ins, NBS PMI, load-shedding stages, cocoa
   arrivals, UNICA, rig counts, SGE premium (LBMA licensed), the GPR index, PGM settlements, BCOM weights, SPR
   notices, US Mint sales, China customs, ICE certified stocks, China cotton auctions. New record sources: buybacks,
   syndications, lifer plans, Eurobond pricings, IG upgrades, `mx_tax_deadlines` (PR #115's), remittance peaks, mining
   tax dates, tourism seasons, MSCI reviews, weather windows, EIA gas report dates.
5. **Batch 3 adds** Norgate roots ES, ZQ, BTP, CGB, GF, ZO, DC, LBS, OJ, RC (London robusta), LCC (London cocoa),
   LSU (white sugar), LGO (gasoil) and ALI. It also adds front-minus-next spreads for TY, FV, US, RX, DU and GC, the
   HO-RB and RB-CL spreads, and the derived columns of 02-D13. From H.10 it uses SGD, MYR, CNY and the broad dollar
   index. Public series: STLFSI4, BAA10Y, HOUST, MORTGAGE30US, CME margin advisories, IMD monsoon, US Drought
   Monitor. Record sources: ECB and BoE meeting dates, refunding dates, EIA petroleum report dates, Eurosystem
   purchase calendars.
6. **Batch 4 adds** Norgate-derived columns (skewness, Amihud illiquidity, inflation betas, 52-week-high ratio,
   capital-gains overhang, low-volume returns, ES-TY correlation, month- and quarter-to-date differentials;
   02-D13), H.10-derived columns (skewness, FX-volatility and downside betas, partner baskets, holiday returns), the
   ACM term premium, T10YIE, SOFR and IORB, payrolls, the Philadelphia and Empire surveys, SLOOS, central bank
   balance sheets (Fed, ECB, BoJ, BoE, SNB and Riksbank), PBoC gold, China TSF, USDA cutouts and cash bids, and the
   EIA storage level. New record sources: unscheduled policy moves, grain export bans, copper mine disruptions. The
   last two need a documented collection rule.
7. **Record sources** (date lists for anchors and events): Treasury, DMO and EM auction dates; US release calendars;
   WASDE; OPEC; purchase-operation schedules; pension-contribution dates; index-inclusion dates; rating actions;
   festival and Lunar New Year dates; RVP transition dates; first notice days.

Every contract in `batch_01.yaml` is a declaration. References marked UNVERIFIED were not checked against a primary
source.
