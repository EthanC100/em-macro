# Batch 07: family cards (generated)

Generated from `manhattan/families/batch_07.yaml` by `python -m manhattan.families.census ... --write`. Edit the YAML, never this file.

**Channel: adaptive.** Written by a Claude session outside the isolated blind environment, without access to any outcome. Every family here carries **zero evidential weight on reserve history** (PROTOCOL_v3.1 section 5.3); its forward record after its own freeze carries weight. Nothing is frozen.

## B7-F260 Falling mortgage rates force convexity receiving

`AF-46ae313d75ccc9f1` · sign **-** · flow · parent B1-F19

**Mechanism.** When the 30-year mortgage rate falls, more of the outstanding mortgage stock becomes worth refinancing, so the duration of mortgage-backed securities shortens. Holders and servicers buy duration to rebalance, which extends a Treasury rally after mortgage rates drop.

**Counterparty.** MBS holders and servicers who hedge negative convexity mechanically.

**Why it should persist.** Negative convexity of US mortgages is structural; hedging rules are risk-management mandates.

**Kill condition.** No Treasury follow-through after mortgage-rate drops forward, or the Fed and GSEs hold most of the convexity unhedged.

**Tail exposure.** Long duration after rallies; sharp reversals are the loss case.

**Data.** FRED MORTGAGE30US, weekly, first release (public; fred_housing column mortgage30). A fall (negative change) predicts Treasury gains, so the sign is minus.

**Near existing work.** B1-F19 states the mechanism on the MBA refinance index (licensed, unserved); this is the served driver. Hanson (2014, JFE); Malkhozov, Mueller, Vedolin and Venter (2016, JFE).

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_UST4+U_UST2 | series_ts | transform=change | ladder: lookback [1, 2, 4, 8, 13]; max_age_days [8, 15]; threshold [0.0, 0.05, 0.1, 0.15, 0.25] | fred_housing |

## B7-F261 Lunar New Year lull in China-driven commodities

`AF-a52c852fb640f92b` · sign **-** · flow · parent B1-F46

**Mechanism.** Chinese physical buying of industrial and farm commodities pauses over the Lunar New Year holiday, after pre-holiday stocking. Prices soften into the holiday and recover as buyers restock after it.

**Counterparty.** Chinese processors and traders whose buying pauses on a fixed calendar.

**Why it should persist.** The holiday is fixed and China's share of demand is large.

**Kill condition.** No pre-holiday weakness or post-holiday recovery forward, or China's share of world demand falls sharply.

**Tail exposure.** Short into the holiday; a supply shock during it is the loss case.

**Data.** Lunar New Year dates (rule calendar, public).

**Near existing work.** B1-F46 states the lull on base metals (aluminium unserved); B3-F125 is Golden Week (another calendar).

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_CNDEM4 | scheduled_window | anchor=record:lunar_new_year_dates, instruments=all | ladder: entry_sessions [5, 10, 15, 20]; exit_offset [0, 5]; reversal_sessions [0, 5, 10, 15] | lunar_new_year_dates |

## B7-F262 China's official PMI leads copper and China-demand commodities

`AF-d26fa2e08cbbf52f` · sign **+** · informational · parent B2-F99

**Mechanism.** China buys about half of the world's base metals and much of its soybeans and cotton. The official PMI is early news about that demand; prices absorb it over the following weeks as import and production data confirm it.

**Counterparty.** Participants who wait for hard Chinese trade and production data.

**Why it should persist.** China's demand share; the PMI is published before the hard data.

**Kill condition.** No drift after PMI changes forward, or China's demand share falls.

**Tail exposure.** Long after PMI rises; policy stimulus reversals are the loss case.

**Data.** NBS manufacturing PMI (public, served).

**Near existing work.** B2-F99 states it on copper and aluminium (aluminium unserved); B3-F175 reads the PMI on FX (no instrument shared).

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_CNDEM4 | series_ts | transform=change | ladder: lookback [1, 2, 3, 6]; max_age_days [10, 20, 30, 35]; threshold [0.0, 0.2, 0.5, 1.0, 1.5] | nbs_pmi |

## B7-F263 Mexican tax dates support the peso

`AF-b45e1e39eed38e70` · sign **+** · structural · parent B2-F89

**Mechanism.** Mexican companies sell dollars to pay taxes before the monthly and annual deadlines. The peso firms into the deadlines and gives part of it back after them.

**Counterparty.** Corporates that must convert dollar revenues to pay pesos on fixed dates.

**Why it should persist.** Tax calendars are fixed by law.

**Kill condition.** No pre-deadline peso strength forward, or tax payment rules change.

**Tail exposure.** Long the peso into deadlines; global risk-off is the loss case.

**Data.** Mexican tax deadlines (rule calendar, public).

**Near existing work.** B2-F89 states the liquidity drain on the peso front-end swap (EM swaps unserved); B2-F56 is the mining-tax calendar in CLP and PEN.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_MXN1 | scheduled_window | anchor=record:mx_tax_deadlines, instruments=all | ladder: entry_sessions [0, 1, 2, 3, 4, 5, 7, 10]; exit_offset [0, 1, 2, 3, 5]; reversal_sessions [0, 1, 2, 3, 5, 8] | mx_tax_deadlines |

## B7-F264 Eurobond proceeds support the issuer's currency

`AF-5a918cd6280b68d5` · sign **+** · structural · parent B2-F87

**Mechanism.** A sovereign that prices a dollar Eurobond converts part of the proceeds into local currency and signals lighter local issuance. The issuer's currency firms over the following weeks.

**Counterparty.** Sovereign treasuries converting foreign-currency proceeds.

**Why it should persist.** Issuance recurs; conversion is a funding need.

**Kill condition.** No post-pricing currency strength forward, or proceeds are kept in dollars.

**Tail exposure.** Long the currency after issuance; the issue may signal stress.

**Data.** Eurobond pricing dates (record source, served for COP, HUF, MXN, PLN, ZAR).

**Near existing work.** B2-F87 states the supply effect on local swaps (EM swaps unserved); B2-F88 is IG upgrades (another event).

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_EMFX_EB5 | event_window | anchor_rule=availability, event_source=em_eurobond_dates, instruments={'COP5Y': 'COP', 'HUF5Y': 'HUF', 'MXN5Y': 'MXN', 'PLN5Y': 'PLN', 'ZAR5Y': 'ZAR'} | ladder: entry_delay_sessions [0, 1, 2, 3, 5, 7, 10]; hold_sessions [2, 3, 5, 7, 10, 15, 20, 30, 40, 60] | em_eurobond_dates |

## B7-F265 Dividend payout seasons weaken the Korean won and Taiwan dollar

`AF-f2b56b36c1b3545f` · sign **-** · flow · parent B1-F07

**Mechanism.** Foreign shareholders of Korean and Taiwanese companies convert large dividend payments into dollars in known seasons (Korea around April, Taiwan July to August). The currency weakens through the season.

**Counterparty.** Foreign shareholders repatriating dividends.

**Why it should persist.** Payout calendars are set by corporate practice and law.

**Kill condition.** No seasonal weakness forward, or payout timing spreads across the year.

**Tail exposure.** Short the currency in the season; exporter inflows are the loss case.

**Data.** Rule calendars of payout-season starts (chat 03; fixed months, no capture).

**Near existing work.** B1-F07 states it on a captured dividend calendar (manual, unserved); B1-F10 is month-end exporter selling (another anchor).

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_KRW1 | scheduled_window | anchor=record:kr_dividend_season, instruments=all | ladder: entry_sessions [0, 5, 10]; exit_offset [10, 20, 30, 40, 50]; reversal_sessions [0, 10, 20] | kr_dividend_season |
| fx_daily | U_TWD1 | scheduled_window | anchor=record:tw_dividend_season, instruments=all | ladder: entry_sessions [0, 5, 10]; exit_offset [10, 20, 30, 40, 50]; reversal_sessions [0, 10, 20] | tw_dividend_season |

## B7-F266 Southern-hemisphere harvest calendar weighs on soybeans

`AF-4f28438751af99ff` · sign **-** · flow · parent B2-F95

**Mechanism.** Brazil harvests soybeans from February to April and Argentina from April to June. Farmer selling adds supply in these fixed months and weighs on soybean and meal prices.

**Counterparty.** South American farmers selling the new crop.

**Why it should persist.** Planting and harvest calendars are fixed by climate.

**Kill condition.** No harvest-season weakness forward, or storage lets farmers spread sales evenly.

**Tail exposure.** Short soybeans in the season; a drought-reduced crop is the loss case.

**Data.** Rule calendar of harvest-season starts (chat 03; fixed months, no capture).

**Near existing work.** B2-F95 states it on harvest progress data (manual, unserved); B3-F195 is the softs and cotton calendar (no instrument shared).

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_SOY2 | scheduled_window | anchor=record:south_harvest_dates, instruments=all | ladder: entry_sessions [0, 5, 10]; exit_offset [10, 20, 30, 40, 50]; reversal_sessions [0, 10, 20] | south_harvest_dates |

## B7-F267 The yuan's moves reach Asian currencies with a lag

`AF-781a135ccf01c1fd` · sign **+** · informational · parent B2-F62

**Mechanism.** Regional central banks and traders treat the yuan as an anchor, and Asian exporters compete with China. A move in the onshore yuan reaches the other Asian currencies over the following days.

**Counterparty.** Participants who react to the yuan only after regional authorities do.

**Why it should persist.** China's weight in regional trade; managed regimes adjust slowly.

**Kill condition.** No lagged follow-through forward, or Asian currencies decouple from the yuan.

**Tail exposure.** Following yuan moves; a reversal of PBoC policy is the loss case.

**Data.** USDCNY spot (served by the fx panel).

**Near existing work.** B2-F62 states it on the CNY fixing gap (manual, unserved); B3-F135 is the US front-end lead (another driver). Fratzscher and Mehl (2014, EJ).

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_EMFX_ASIA6+U_EMFX_CNY4 | series_ts | transform=change | ladder: lookback [1, 2, 3, 5, 10, 21]; max_age_days [4, 6]; threshold [0.0, 0.0005, 0.001, 0.002, 0.004] | h10_logfx |

## B7-F268 US inflation news strengthens the dollar

`AF-ad7cab46615c0da8` · sign **-** · informational · parent B1-F04

**Mechanism.** With a credible Fed, news of higher US inflation raises expected policy rates and strengthens the dollar against other G10 currencies; markets absorb the nowcast's moves over days.

**Counterparty.** Participants who wait for the CPI release itself.

**Why it should persist.** The nowcast is public daily but rarely traded on directly.

**Kill condition.** No dollar drift after nowcast changes forward, or the Fed's credibility is questioned (then inflation news weakens the dollar).

**Tail exposure.** Long dollar after inflation news; a credibility shock reverses it.

**Data.** Cleveland Fed inflation nowcast (first-published daily values, served). A rise predicts a stronger dollar, so foreign currencies fall: sign minus.

**Near existing work.** B1-F04 states it with local CPIs on EM inflation targeters; B5-F234 reads the nowcast on TU (no instrument shared). Clarida and Waldman (2008, NBER).

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_G10FX9+U_G10FX_CORE4 | series_ts | transform=change | ladder: lookback [1, 3, 5, 10, 21, 42]; max_age_days [4, 7]; threshold [0.0, 0.05, 0.1, 0.2, 0.3] | cleveland_nowcast |

## B7-F269 Basis-momentum in commodity futures

`AF-480b582939fe0fb1` · sign **+** · risk_premium

**Mechanism.** The difference between the momentum of the first and second contracts shows where hedging and speculative pressure is building along the curve. Markets with high basis-momentum keep outperforming as the imbalance clears.

**Counterparty.** Hedgers and speculators whose demand for nearby and deferred contracts differs.

**Why it should persist.** Limits to arbitrage between maturities; the imbalance is costly to absorb.

**Kill condition.** No premium for basis-momentum after the core carry and trend hedge forward.

**Tail exposure.** Long markets whose curve is steepening fast; a supply shock reversal is the loss case.

**Data.** Same-contract returns of the first and second contracts (norgate_cumret, runner-side characteristic basismom).

**Near existing work.** Not the slope level (carry, a core factor) and not outright momentum (trend, a core factor): the difference of the two contracts' momenta. B1-F33 is COT hedging pressure. Boons and Prado (2019, JF).

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_CARRY9 | series_xs | transform=level | ladder: lookback [1, 5, 10, 21, 42, 63]; max_age_days [4, 7]; n_long [2, 3, 4, 5] | norgate_cumret |

## B7-F270 Return seasonality across futures and currencies

`AF-6aedf2c98e7d5acc` · sign **+** · risk_premium

**Mechanism.** Recurring calendar demand (harvests, heating, fiscal and reporting dates) makes a market's return in a calendar month resemble its return in the same month of past years. Ranking markets on that history earns the seasonal premium.

**Counterparty.** Investors with calendar-driven demand who pay to trade at the same time each year.

**Why it should persist.** Calendar demand recurs; the premium is small relative to noise, so it is not arbitraged away.

**Kill condition.** No same-month premium forward in any of the three asset classes.

**Tail exposure.** Long markets with strong seasonal history; a regime break in the calendar is the loss case.

**Data.** Same-contract returns and H.10 spot (runner-side characteristic seas: the mean return in the same calendar month over the past N years).

**Near existing work.** Calendar families trade fixed windows, not a ranked same-month history. Heston and Sadka (2008, JFE); Keloharju, Linnainmaa and Nyberg (2016, JF).

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_CMDTY30 | series_xs | transform=level | ladder: lookback [5, 10, 15, 20]; max_age_days [4, 7, 10]; n_long [2, 3, 4, 5] | norgate_cumret |
| dm_rates_daily | U_DMBOND11 | series_xs | transform=level | ladder: lookback [5, 10, 15, 20]; max_age_days [4, 7, 10]; n_long [2, 3, 4, 5] | norgate_cumret |
| fx_daily | U_H10_14 | series_xs | transform=level | ladder: lookback [5, 10, 15, 20]; max_age_days [4, 7, 10]; n_long [2, 3, 4, 5] | h10_logfx |

## B7-F271 US growth news strengthens the dollar

`AF-309812e49d4cdc75` · sign **-** · informational

**Mechanism.** Stronger US activity news (payrolls, the GDPNow nowcast, regional surveys) raises expected US rates against the rest of the world. Currencies absorb the news over the following weeks, so the dollar keeps rising after good news.

**Counterparty.** FX participants who react to US data slowly or only through rates.

**Why it should persist.** US data dominate global rate expectations; FX positioning adjusts gradually.

**Kill condition.** No dollar drift after US growth news forward.

**Tail exposure.** Long dollar after strong data; a global risk-on rally lifting all currencies is the loss case.

**Data.** Payrolls (first release), GDPNow (first-published daily) and the Empire and Philly surveys (public, served). Good news predicts a stronger dollar, so foreign currencies fall: sign minus.

**Near existing work.** B2-F77, B4-F223 and B5-F235 read these series on Treasuries (no instrument shared). Andersen, Bollerslev, Diebold and Vega (2003, AER); Faust, Rogers, Wang and Wright (2007, JME).

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_G10FX9+U_G10FX_CORE4 | series_ts | transform=change | ladder: lookback [1, 2, 3]; max_age_days [10, 20, 35]; threshold [0.0, 0.1, 0.25, 0.5, 1.0] | us_surveys |
| fx_daily | U_EMFX19 | series_ts | transform=change | ladder: lookback [1, 2, 3]; max_age_days [10, 20, 35]; threshold [0.0, 0.1, 0.25, 0.5, 1.0] | us_surveys |
| fx_daily | U_G10FX9+U_G10FX_CORE4 | series_ts | transform=change | ladder: lookback [1, 2, 3]; max_age_days [10, 20, 35]; threshold [0.0, 0.1, 0.25, 0.5, 1.0] | gdpnow |
| fx_daily | U_EMFX19 | series_ts | transform=change | ladder: lookback [1, 2, 3]; max_age_days [10, 20, 35]; threshold [0.0, 0.1, 0.25, 0.5, 1.0] | gdpnow |
| fx_daily | U_G10FX9+U_G10FX_CORE4 | series_ts | transform=change | ladder: lookback [1, 2, 3]; max_age_days [10, 20, 35]; threshold [0.0, 0.1, 0.25, 0.5, 1.0] | us_surveys |
| fx_daily | U_EMFX19 | series_ts | transform=change | ladder: lookback [1, 2, 3]; max_age_days [10, 20, 35]; threshold [0.0, 0.1, 0.25, 0.5, 1.0] | us_surveys |
| fx_daily | U_G10FX9+U_G10FX_CORE4 | series_ts | transform=change | ladder: lookback [1, 2, 3]; max_age_days [10, 20, 35]; threshold [0.0, 0.1, 0.25, 0.5, 1.0] | us_surveys |
| fx_daily | U_EMFX19 | series_ts | transform=change | ladder: lookback [1, 2, 3]; max_age_days [10, 20, 35]; threshold [0.0, 0.1, 0.25, 0.5, 1.0] | us_surveys |

## B7-F272 Rising jobless claims weaken the dollar

`AF-c175bf54bebc8184` · sign **+** · informational

**Mechanism.** A rise in initial jobless claims is the earliest weekly sign of a weaker US labour market. It lowers expected US rates, and the dollar keeps falling against other currencies over the following weeks.

**Counterparty.** FX participants who wait for monthly payrolls.

**Why it should persist.** Claims are weekly and noisy, so they are discounted.

**Kill condition.** No dollar weakness after claims rises forward.

**Tail exposure.** Short dollar after claims rises; a seasonal-adjustment artefact is the loss case.

**Data.** FRED ICSA (first release, served). A rise predicts a weaker dollar, so foreign currencies rise: sign plus.

**Near existing work.** B2-F77 reads claims on Treasuries (no instrument shared). Andersen, Bollerslev, Diebold and Vega (2003, AER).

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_G10FX9+U_G10FX_CORE4 | series_ts | transform=change | ladder: lookback [1, 2, 4, 8]; max_age_days [4, 7, 10]; threshold [0.0, 5.0, 10.0, 20.0, 40.0] | jobless_claims |
| fx_daily | U_EMFX19 | series_ts | transform=change | ladder: lookback [1, 2, 4, 8]; max_age_days [4, 7, 10]; threshold [0.0, 5.0, 10.0, 20.0, 40.0] | jobless_claims |

## B7-F273 The US term premium spills into other developed-market bonds

`AF-48ffd2d693aaf948` · sign **-** · informational

**Mechanism.** Global investors arbitrage term premia across bond markets. When the US term premium rises, other developed markets' long bonds cheapen over the following weeks as the repricing spreads.

**Counterparty.** Domestic investors in other markets who reprice duration after the US moves.

**Why it should persist.** The US market leads global duration pricing.

**Kill condition.** No lagged response of other DM bonds to US term-premium changes forward.

**Tail exposure.** Short non-US duration after US term-premium rises; a local policy easing is the loss case.

**Data.** NY Fed ACM term premium (public, served). A rise predicts lower bond prices: sign minus.

**Near existing work.** B4-F206 reads the same series on Treasuries (no instrument shared); B1-F22 is the daily close spillover (another driver). Jotikasthira, Le and Lundblad (2015, JFE).

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_DMXUS_POST5 | series_ts | transform=change | ladder: lookback [5, 10, 21, 42, 63, 126]; max_age_days [4, 7]; threshold [0.0, 0.05, 0.1, 0.2, 0.3] | acm_term_premium |

## B7-F274 Treasury curve trends persist

`AF-fe21b8df4db30e21` · sign **+** · behavioural

**Mechanism.** Monetary cycles move the yield curve slowly: the curve steepens through easing cycles and flattens through tightening cycles. A 2s10s spread that has been steepening keeps steepening over the following weeks.

**Counterparty.** Investors who treat curve moves as mean-reverting.

**Why it should persist.** Policy cycles are long and markets price them gradually.

**Kill condition.** No curve-trend persistence forward.

**Tail exposure.** Following curve trends; a sharp policy pivot is the loss case.

**Data.** Same-contract returns of TU and TY (norgate_cumret).

**Near existing work.** B1-F21 conditions on policy surprises and B3-F141 on policy-path data; this reads the curve's own trend. Durham (2015, FRBNY Staff Report 657).

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_UST4 | spread_ts | driver=norgate_cumret:TU_minus_TY, transform=change, legs TU:4.0, TY:-1.0 | ladder: lookback [5, 10, 21, 42, 63, 84, 126]; max_age_days [4, 7]; threshold [0.0, 0.002, 0.004, 0.008, 0.012] | norgate_cumret |

## B7-F275 Inventories set the calendar spread

`AF-23ff2ccf6e7d06c4` · sign **-** · structural

**Mechanism.** By the theory of storage, low inventories raise the convenience yield and steepen backwardation; high inventories push the front contract below the next. Calendar spreads follow inventory news.

**Counterparty.** Holders of storage who are paid to carry inventory.

**Why it should persist.** Storage economics are structural.

**Kill condition.** Calendar spreads do not move against inventory news forward.

**Tail exposure.** Short the front-against-next spread after stock builds; a supply disruption is the loss case.

**Data.** EIA weekly crude stocks, EIA gas storage and WASDE ending-stocks revisions (public, served). More stock predicts a weaker front-against-next spread: sign minus.

**Near existing work.** B1-F34, B4-F232 and B6-F258 read these series on outright futures; the instruments here are the spreads. Working (1949, AER); Gorton, Hayashi and Rouwenhorst (2013, RoF).

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_CL_M1M2_1 | series_ts | transform=zscore | ladder: lookback [26, 52, 104, 156]; max_age_days [3, 5, 8]; threshold [0.0, 0.5, 1.0, 1.5] | eia_storage |
| commodities_daily | U_NG_M1M2_1 | series_ts | transform=level | ladder: lookback [1, 2, 4]; max_age_days [8, 15]; threshold [0.0, 3.0, 5.0, 10.0, 15.0] | eia_gas_storage_level |
| commodities_daily | U_GRAIN_M1M2_3 | series_ts | transform=level | ladder: lookback [1]; max_age_days [5, 10, 15, 20, 30]; threshold [0.0, 0.5, 1.0, 2.0, 3.0] | wasde_stocks_revision |

## B7-F276 Drought on wheat pasture forces cattle sales

`AF-993ac5e0fe53baf3` · sign **-** · structural

**Mechanism.** Stocker cattle graze winter wheat on the Southern Plains. Drought there forces ranchers to sell feeder and cow stock early, adding near-term supply and lowering cattle prices.

**Counterparty.** Ranchers forced to sell when pasture fails.

**Why it should persist.** Weather shocks recur; herd decisions follow pasture conditions.

**Kill condition.** No cattle weakness after drought spreads forward.

**Tail exposure.** Short cattle in drought; a later supply shortage after liquidation is the loss case.

**Data.** US Drought Monitor, winter-wheat area in drought (public, served; pasture drought itself is not served).

**Near existing work.** B3-F184 reads drought on grains (no instrument shared); B3-F163 is feed costs on feeder cattle (another driver). No peer-reviewed citation (USDA ERS analyses).

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_CATTLE2 | series_ts | transform=level | ladder: lookback [1, 2, 4]; max_age_days [8, 15, 22]; threshold [0.0, 2.0, 5.0, 10.0] | drought_monitor |

## B7-F277 El Nino warms the US winter and weakens heating fuels

`AF-23af731ff6ed169c` · sign **-** · informational

**Mechanism.** El Nino winters are milder across the northern United States, cutting heating demand for natural gas and heating oil. Futures do not fully price the forecast early in the season.

**Counterparty.** Participants who wait for realised weather.

**Why it should persist.** ENSO forecasts are public but slow to be priced in energy.

**Kill condition.** No heating-fuel weakness in El Nino winters forward.

**Tail exposure.** Short heating fuels in El Nino; a cold outbreak is the loss case.

**Data.** NOAA CPC ONI (public, served). A higher ONI predicts lower heating-fuel prices: sign minus.

**Near existing work.** B1-F48 and B3-F182 read ONI on softs and soybeans (no instrument shared). Brunner (2002, REStat).

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_HEAT2 | series_ts | transform=level | ladder: lookback [1, 2, 3]; max_age_days [45, 75]; threshold [0.5, 1.0, 1.5] | oni_index |

## B7-F278 Anchoring on the 52-week high in currencies and bonds

`AF-f5df7ea9c3f51f94` · sign **+** · behavioural · parent B4-F209

**Mechanism.** Prices near their 52-week high keep rising because traders anchor on the high and underreact to news that would push through it.

**Counterparty.** Traders who anchor on the 52-week high and sell into it.

**Why it should persist.** Anchoring is a stable bias; the high is visible to everyone.

**Kill condition.** No effect forward in the new market, or the kill condition of B4-F209 holds.

**Tail exposure.** Long markets near their high; a failed breakout is the loss case.

**Data.** Served prices of the new market; the characteristic is the parent's, computed runner-side.

**Near existing work.** B4-F209 on its own market (no instrument shared). George and Hwang (2004, JF) for stocks; none for currencies or bonds.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_H10_14 | series_xs | transform=level | ladder: lookback [1, 5, 10, 21, 42, 63]; max_age_days [4, 7]; n_long [2, 3, 4, 5] | h10_logfx |
| dm_rates_daily | U_DMBOND11 | series_xs | transform=level | ladder: lookback [1, 5, 10, 21, 42, 63]; max_age_days [4, 7]; n_long [2, 3, 4, 5] | norgate_cumret |

## B7-F279 Lottery preference in currencies and bonds

`AF-a5660eb3bf2752e7` · sign **-** · behavioural · parent B4-F208

**Mechanism.** Investors overpay for positively skewed payoffs, so the most skewed markets earn less.

**Counterparty.** Investors who pay up for lottery-like upside.

**Why it should persist.** Preference for skewness is persistent and costly to arbitrage.

**Kill condition.** No effect forward in the new market, or the kill condition of B4-F208 holds.

**Tail exposure.** Short the most skewed markets; a squeeze in them is the loss case.

**Data.** Served prices of the new market; the characteristic is the parent's, computed runner-side.

**Near existing work.** B4-F208 on its own market (no instrument shared). Bali, Cakici and Whitelaw (2011, JFE) for stocks.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_H10_14 | series_xs | transform=level | ladder: lookback [1, 5, 10, 21, 42, 63]; max_age_days [4, 7]; n_long [2, 3, 4, 5] | h10_logfx |
| dm_rates_daily | U_DMBOND11 | series_xs | transform=level | ladder: lookback [1, 5, 10, 21, 42, 63]; max_age_days [4, 7]; n_long [2, 3, 4, 5] | norgate_cumret |

## B7-F280 Disposition effect in bond futures

`AF-b770aa5565e72551` · sign **+** · behavioural · parent B4-F210

**Mechanism.** Holders sell winners too early and keep losers, so markets with large unrealised gains underreact and keep drifting.

**Counterparty.** Holders who realise gains early and keep losers.

**Why it should persist.** The disposition effect is a stable bias.

**Kill condition.** No effect forward in the new market, or the kill condition of B4-F210 holds.

**Tail exposure.** Long markets with unrealised gains; a sharp reversal is the loss case.

**Data.** Served prices of the new market; the characteristic is the parent's, computed runner-side.

**Near existing work.** B4-F210 on its own market (no instrument shared). Grinblatt and Han (2005, JFE) for stocks; the capital-gains overhang needs turnover, which bond futures have and spot currencies do not.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_DMBOND11 | series_xs | transform=level | ladder: lookback [1, 5, 10, 21, 42, 63]; max_age_days [4, 7]; n_long [2, 3, 4, 5] | norgate_cumret |

## B7-F281 Betting against beta in bonds and currencies

`AF-8252f3a9a2940644` · sign **-** · risk_premium · parent B5-F243

**Mechanism.** Leverage-constrained investors buy high-beta assets instead of levering low-beta ones, so high-beta markets earn less per unit of risk.

**Counterparty.** Leverage-constrained investors who reach for high-beta markets.

**Why it should persist.** Leverage constraints bind across asset classes.

**Kill condition.** No effect forward in the new market, or the kill condition of B5-F243 holds.

**Tail exposure.** Long low beta, short high beta; a deleveraging shock is the loss case.

**Data.** Served prices of the new market; the characteristic is the parent's, computed runner-side.

**Near existing work.** B5-F243 on its own market (no instrument shared). Frazzini and Pedersen (2014, JFE): Treasuries and currencies.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_DMBOND11 | series_xs | transform=level | ladder: lookback [1, 5, 10, 21, 42, 63]; max_age_days [4, 7]; n_long [2, 3, 4, 5] | norgate_cumret |
| fx_daily | U_H10_14 | series_xs | transform=level | ladder: lookback [1, 5, 10, 21, 42, 63]; max_age_days [4, 7]; n_long [2, 3, 4, 5] | h10_logfx |

## B7-F282 Illiquidity premium across bond futures

`AF-90998f16f314ef2b` · sign **+** · risk_premium · parent B4-F203

**Mechanism.** Less liquid markets pay a premium for the cost and risk of trading them.

**Counterparty.** Investors who demand liquidity and pay for it.

**Why it should persist.** Trading costs are real; the premium compensates them.

**Kill condition.** No effect forward in the new market, or the kill condition of B4-F203 holds.

**Tail exposure.** Long the least liquid markets; liquidity crises are the loss case.

**Data.** Served prices of the new market; the characteristic is the parent's, computed runner-side.

**Near existing work.** B4-F203 on its own market (no instrument shared). Amihud (2002, JFM) for stocks.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_DMBOND11 | series_xs | transform=level | ladder: lookback [1, 5, 10, 21, 42, 63]; max_age_days [4, 7]; n_long [2, 3, 4, 5] | norgate_cumret |

## B7-F283 Speculative turnover predicts reversal in bond futures

`AF-f6d72c805fb3f1fb` · sign **-** · behavioural · parent B5-F245

**Mechanism.** Heavy speculative turnover marks crowded, overextended markets that then underperform.

**Counterparty.** Speculators whose crowded trading overextends prices.

**Why it should persist.** Crowding recurs.

**Kill condition.** No effect forward in the new market, or the kill condition of B5-F245 holds.

**Tail exposure.** Short high-turnover markets; continued momentum is the loss case.

**Data.** Served prices of the new market; the characteristic is the parent's, computed runner-side.

**Near existing work.** B5-F245 on its own market (no instrument shared). None for bond futures.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_DMBOND11 | series_xs | transform=level | ladder: lookback [1, 5, 10, 21, 42, 63]; max_age_days [4, 7]; n_long [2, 3, 4, 5] | norgate_cumret |

## B7-F284 Open-interest growth signals demand in bond futures

`AF-ace47c06db65ef5c` · sign **+** · informational · parent B3-F188

**Mechanism.** Rising open interest shows new hedging or investment demand that prices have not yet absorbed.

**Counterparty.** Participants who infer demand from price only.

**Why it should persist.** Open interest is public but rarely traded on.

**Kill condition.** No effect forward in the new market, or the kill condition of B3-F188 holds.

**Tail exposure.** Long markets with growing open interest; a crowded unwind is the loss case.

**Data.** Served prices of the new market; the characteristic is the parent's, computed runner-side.

**Near existing work.** B3-F188 on its own market (no instrument shared). Hong and Yogo (2012, JFE): bonds and currencies.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_DMBOND11 | series_xs | transform=change | ladder: lookback [5, 10, 21, 42, 63, 126]; max_age_days [4, 7]; n_long [2, 3, 4, 5] | norgate_cumret |

## B7-F285 Extrapolation after long streaks reverses in currencies

`AF-b67a3ee77f2b3c36` · sign **-** · behavioural · parent B5-F247

**Mechanism.** Traders extrapolate long runs of same-direction moves; the run overshoots and reverses.

**Counterparty.** Traders who extrapolate long runs.

**Why it should persist.** Extrapolation is a stable bias.

**Kill condition.** No effect forward in the new market, or the kill condition of B5-F247 holds.

**Tail exposure.** Fading long runs; a trend that continues is the loss case.

**Data.** Served prices of the new market; the characteristic is the parent's, computed runner-side.

**Near existing work.** B5-F247 on its own market (no instrument shared). None for currencies.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_H10_14 | series_ts | transform=level | ladder: lookback [1]; max_age_days [3, 4, 6]; threshold [3.5, 4.5, 5.5, 6.5, 7.5] | h10_logfx |

## B7-F286 Volatility targeting forces currency selling after volatility jumps

`AF-b4677d56590385f9` · sign **-** · flow · parent B3-F187

**Mechanism.** Volatility-targeting funds cut positions when realised volatility jumps, pushing prices further in the short run before they recover.

**Counterparty.** Volatility-targeting funds that cut risk mechanically.

**Why it should persist.** Volatility targeting is widespread and rule-based.

**Kill condition.** No effect forward in the new market, or the kill condition of B3-F187 holds.

**Tail exposure.** Buying after volatility jumps; a crisis that deepens is the loss case.

**Data.** Served prices of the new market; the characteristic is the parent's, computed runner-side.

**Near existing work.** B3-F187 on its own market (no instrument shared). None for currencies.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_G10FX9 | series_ts | transform=change | ladder: lookback [1, 3, 5, 10, 21]; max_age_days [4, 6]; threshold [0.0, 0.01, 0.02, 0.04, 0.06] | h10_logfx |

## B7-F287 Abnormal-volume moves reverse in non-US bond futures

`AF-c204c70401775740` · sign **-** · flow · parent B3-F185

**Mechanism.** Moves on abnormally high volume carry liquidity demand that is later supplied back, so they partly reverse.

**Counterparty.** Liquidity demanders who trade urgently on high volume.

**Why it should persist.** Liquidity provision is compensated.

**Kill condition.** No effect forward in the new market, or the kill condition of B3-F185 holds.

**Tail exposure.** Fading high-volume moves; news-driven continuation is the loss case.

**Data.** Served prices of the new market; the characteristic is the parent's, computed runner-side.

**Near existing work.** B3-F185 on its own market (no instrument shared). Gervais, Kaniel and Mingelgrin (2001, JF) for stocks.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_DM10Y7 | series_ts | transform=level | ladder: lookback [1, 2, 3]; max_age_days [3, 4, 6]; threshold [0.001, 0.002, 0.003, 0.005, 0.008] | norgate_cumret |

## B7-F288 Low-liquidity holiday sessions in emerging currencies revert

`AF-3b809756af515e78` · sign **-** · behavioural · parent B4-F233

**Mechanism.** Moves on thin holiday sessions overshoot because liquidity providers are absent, and revert when they return.

**Counterparty.** Traders who move prices when liquidity providers are absent.

**Why it should persist.** Holiday calendars recur.

**Kill condition.** No effect forward in the new market, or the kill condition of B4-F233 holds.

**Tail exposure.** Fading thin-session moves; news during holidays is the loss case.

**Data.** Served prices of the new market; the characteristic is the parent's, computed runner-side.

**Near existing work.** B4-F233 on its own market (no instrument shared). None.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_H10_EM10 | series_ts | transform=level | ladder: lookback [1]; max_age_days [3, 4, 6]; threshold [0.001, 0.002, 0.003, 0.005, 0.008] | h10_logfx |

## B7-F289 New-year allocations leave the dollar for emerging currencies

`AF-4c7b1c15281ecddf` · sign **+** · flow · parent B3-F172

**Mechanism.** Global investors set new strategic allocations in early January, moving money from dollar cash into foreign assets.

**Counterparty.** Global investors who reallocate on calendar dates.

**Why it should persist.** Allocation calendars recur.

**Kill condition.** No effect forward in the new market, or the kill condition of B3-F172 holds.

**Tail exposure.** Long EM currencies in January; a risk-off start to the year is the loss case.

**Data.** Served prices of the new market; the characteristic is the parent's, computed runner-side.

**Near existing work.** B3-F172 on its own market (no instrument shared). None.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_EMFX19 | scheduled_window | anchor=year_end_last_session, instruments=all | ladder: entry_sessions [0]; exit_offset [3, 5, 10, 15, 20, 30]; reversal_sessions [0, 5, 10] | calendar_only |

## Data sources

| id | what | frequency | availability | licence | engine reads it today |
|---|---|---|---|---|---|
| kr_dividend_season | start dates of Korea's dividend payout season (rule calendar, fixed months; chat 03 publishes it) | irregular | release_dates | public | no |
| south_harvest_dates | start dates of the Brazilian (February) and Argentine (April) soybean harvest seasons (rule calendar, fixed months; chat 03 publishes it) | irregular | release_dates | public | no |
| tw_dividend_season | start dates of Taiwan's dividend payout season (rule calendar, fixed months; chat 03 publishes it) | irregular | release_dates | public | no |
