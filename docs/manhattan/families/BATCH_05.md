# Batch 05: family cards (generated)

Generated from `manhattan/families/batch_05.yaml` by `python -m manhattan.families.census ... --write`. Edit the YAML, never this file.

**Channel: adaptive.** Written by a Claude session outside the isolated blind environment, without access to any outcome. Every family here carries **zero evidential weight on reserve history** (PROTOCOL_v3.1 section 5.3); its forward record after its own freeze carries weight. Nothing is frozen.

## B5-F234 Inflation nowcasts lead the front end

`AF-7db3eeaefe38c32f` · sign **-** · informational

**Mechanism.** The Cleveland Fed nowcast updates daily from oil and gasoline prices and earlier releases, weeks before the CPI. Two-year futures reprice towards the nowcast only as the official prints confirm it, so a rising nowcast predicts falling 2-year futures.

**Counterparty.** Front-end investors who wait for the official CPI print before repricing the policy path.

**Why it should persist.** Attention concentrates on official releases; nowcasts are model-based and easy to dismiss.

**Kill condition.** Two-year futures move with the nowcast the same day in forward observation, or the nowcast stops forecasting CPI better than the consensus.

**Tail exposure.** Short TU when the nowcast rises; a growth scare is the loss case.

**Data.** Cleveland Fed nowcast, first-published values (public; vintages needed).

**Near existing work.** B4-F222 (breakevens) and B2-F76 (oil) are related inflation inputs; the nowcast combines them. The critic should review the three together.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_TU1 | series_ts | transform=change | ladder: lookback [1, 3, 5, 10, 21, 42]; max_age_days [4, 7]; threshold [0.0, 0.05, 0.1, 0.2, 0.3] | cleveland_nowcast |

## B5-F235 GDPNow leads long yields

`AF-859346db6fcca201` · sign **-** · informational

**Mechanism.** GDPNow translates each release into current-quarter growth. Long Treasury futures adjust to a higher growth estimate over the following weeks, because investors wait for the advance GDP release.

**Counterparty.** Investors who wait for the advance GDP release.

**Why it should persist.** Attention to headline releases.

**Kill condition.** Long futures absorb GDPNow updates the same day forward, or GDPNow stops adding to consensus forecasts.

**Tail exposure.** Short duration after upward revisions.

**Data.** Atlanta Fed GDPNow, first-published values (public).

**Near existing work.** B4-F223 (regional surveys) and B2-F77 (claims) are inputs to the same picture; flag together.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_UST_LONG2 | series_ts | transform=change | ladder: lookback [1, 2, 3, 5]; max_age_days [8, 15, 30]; threshold [0.0, 0.25, 0.5, 1.0, 1.5] | gdpnow |

## B5-F236 Exchange rates overshoot after US policy surprises

`AF-9cc892bc68f8f09f` · sign **+** · structural

**Mechanism.** In Dornbusch's model, a monetary surprise moves the exchange rate beyond its long-run level at once, and the currency then retraces as prices adjust. After a hawkish FOMC surprise the dollar jumps, then weakens over the following months; after a dovish one, the reverse.

**Counterparty.** Investors who extrapolate the initial jump.

**Why it should persist.** Sticky prices and gradual portfolio adjustment.

**Kill condition.** No retracement in the months after surprises in forward observation; the jump is permanent.

**Tail exposure.** Long foreign currencies for months after hawkish surprises; a tightening cycle that keeps surprising is the loss case.

**Data.** FOMC-day change in the 2-year yield (inherited fomc_2y_change), held for months while it is the latest surprise.

**Near existing work.** B1-F21 trades the same surprise in the curve over days (underreaction). The horizons differ, and the two are consistent: the curve keeps moving while the currency retraces. Review them together.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_G10FX9+U_G10FX_CORE4 | series_ts | transform=level | ladder: lookback [1]; max_age_days [30, 45, 60, 90, 120]; threshold [0.03, 0.05, 0.08, 0.12] | fomc_2y_change |

## B5-F237 Higher real rates speed up oil extraction

`AF-458792ee87efa9c3` · sign **-** · structural · parent B1-F37

**Mechanism.** Hotelling's rule: owners of an exhaustible resource compare holding it in the ground with the real interest rate. When real rates rise, extracting and selling now is worth more, supply rises and the oil price falls over the following months.

**Counterparty.** Physical market participants slow to see producers' changed extraction plans.

**Why it should persist.** The economics of exhaustible resources; long investment lags.

**Kill condition.** Crude does not fall after real-rate rises in forward observation, or OPEC quotas fix supply regardless of rates.

**Tail exposure.** Short crude after real-rate rises; supply shocks dominate.

**Data.** 10-year TIPS yield (H.15, public); Norgate CL and CO.

**Near existing work.** Same opportunity-cost mechanism as B1-F37 (gold and real yields) for crude; parent B1-F37.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_CRUDE2 | series_ts | transform=change | ladder: lookback [5, 10, 21, 42, 63, 126]; max_age_days [4, 7]; threshold [0.0, 0.05, 0.1, 0.2, 0.3] | h15_curve |

## B5-F238 The yield-curve slope predicts cyclical commodities

`AF-35fbd379125bd605` · sign **+** · informational

**Mechanism.** A flat or inverted curve predicts slower growth. Demand for cyclical commodities weakens months later, and their prices adjust as the slowdown arrives. A steep curve predicts the reverse.

**Counterparty.** Commodity participants who track current demand rather than the macro outlook.

**Why it should persist.** The slope's growth signal is slow and confirmed only by later activity data.

**Kill condition.** The slope stops leading cyclical commodities in forward observation, for example if term premia distort it.

**Tail exposure.** Long cyclicals with a steep curve; supply shocks dominate.

**Data.** H.15 10-year minus 2-year (public). The level is used, centred by the threshold.

**Near existing work.** B3-F130 (copper leads yields) is the opposite direction of information flow; both may hold at different horizons.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_INDCMD4 | series_ts | transform=level | ladder: lookback [1, 21, 63, 126]; max_age_days [4, 7]; threshold [0.0, 0.25, 0.5, 1.0] | h15_curve |

## B5-F239 Breakevens lead gold

`AF-231dc63f8fc03342` · sign **+** · informational

**Mechanism.** Gold is held as an inflation hedge. When market inflation compensation rises, allocators add gold over the following weeks through slow processes.

**Counterparty.** Allocators who move into inflation hedges with a lag.

**Why it should persist.** Allocation lags.

**Kill condition.** Gold absorbs breakeven moves the same day forward, or gold's link to inflation expectations breaks.

**Tail exposure.** Long gold after breakevens rise.

**Data.** FRED T10YIE (inherited fred_macro_daily).

**Near existing work.** B4-F222 (breakevens lead bonds) uses the same driver; B3-F178 (inflation-hedge buying) uses realised CPI.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| gold_daily | U_GOLDONLY1 | series_ts | transform=change | ladder: lookback [1, 3, 5, 10, 21, 42]; max_age_days [4, 7]; threshold [0.0, 0.02, 0.05, 0.1, 0.15] | fred_macro_daily |

## B5-F240 Dealer inventories weigh on Treasuries

`AF-edd8b9e07af17bae` · sign **-** · structural

**Mechanism.** Primary dealers absorb Treasury supply on their balance sheets. When their net positions are large, they need to distribute them and demand higher yields to do so, especially when balance sheet is costly. Large dealer inventories predict weaker Treasury futures.

**Counterparty.** Dealers with limited balance sheet who must offload inventory.

**Why it should persist.** Post-2008 balance-sheet regulation makes inventory costly.

**Kill condition.** Dealer positions stop leading futures forward, or regulation (exemptions from the leverage ratio) makes inventory cheap.

**Tail exposure.** Short duration when dealers are long; flight to quality is the loss case.

**Data.** NY Fed primary dealer statistics (public).

**Near existing work.** B1-F09 (crowded speculative positioning) uses CFTC data for leveraged funds; these are dealers.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_UST4+U_UST2 | series_ts | transform=zscore | ladder: lookback [13, 26, 52, 104, 156]; max_age_days [8, 15]; threshold [0.0, 0.5, 1.0, 1.5] | primary_dealer_positions |

## B5-F241 Japanese retail FX crowding is contrarian

`AF-c406c4491038eb8c` · sign **-** · behavioural · parent B1-F09

**Mechanism.** Japanese retail traders hold large leveraged long positions in high-yielding currencies against the yen. When their long share is extreme, the trade is crowded and vulnerable to margin-call cascades, so those currencies underperform.

**Counterparty.** Leveraged retail traders forced out by margin calls.

**Why it should persist.** Retail behaviour and leverage rules recur across cycles.

**Kill condition.** Retail positioning predicts continuation forward, or leverage caps shrink the retail book.

**Tail exposure.** Short crowded carry currencies; a smooth carry rally is the loss case.

**Data.** TFX Click 365 positions (history and licence unverified).

**Near existing work.** B1-F09 (CFTC leveraged funds) and B3-F128 (bonus-season buying) involve the same currencies; B3-F128 has the opposite sign on a calendar. Flag.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_JPRETAIL4 | series_ts | transform=zscore | ladder: lookback [13, 26, 52, 104]; max_age_days [8, 15]; threshold [0.5, 1.0, 1.5, 2.0] | tfx_retail_fx |

## B5-F242 Japanese intervention sets a floor under the yen

`AF-5c15e3de3d3c35e2` · sign **+** · informational · parent B2-F52

**Mechanism.** When Japan's Ministry of Finance buys yen, it signals a line it will defend and has the reserves to defend it. The yen keeps strengthening in the weeks after confirmed intervention as speculative shorts are cut.

**Counterparty.** Speculators short the yen who unwind after the signal.

**Why it should persist.** The Ministry intervenes rarely and credibly.

**Kill condition.** The yen weakens again within weeks after intervention forward, or the Ministry stops publishing daily detail.

**Tail exposure.** Long yen after intervention; failed interventions are the loss case.

**Data.** MoF intervention records (public); confirmations usually come at month end, so the signal is late.

**Near existing work.** Same mechanism as B2-F52 (intervention signals) for the yen; parent B2-F52.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_JPYONLY | series_ts | transform=level | ladder: lookback [1, 5, 21]; max_age_days [10, 20, 30, 45, 60]; threshold [0.0, 100.0, 1000.0, 3000.0] | jp_intervention |

## B5-F243 Betting against beta in commodity futures

`AF-e33dda059bdf839e` · sign **-** · risk_premium

**Mechanism.** Investors who cannot or will not use leverage buy high-beta commodities to get exposure, bidding them up. Low-beta commodities are then cheap relative to their risk. Long low-beta and short high-beta (beta to a commodity basket) earns the premium leverage-constrained investors give up.

**Counterparty.** Leverage-constrained investors who overweight high-beta contracts.

**Why it should persist.** Leverage constraints are structural.

**Kill condition.** No low-beta premium after the core hedge forward.

**Tail exposure.** Long low-beta, short high-beta; a broad commodity rally hurts it.

**Data.** Norgate settlements (rolling beta to an equal-weight basket, derived runner-side).

**Near existing work.** The non-technology equities catalogue's NT-L01 (low-risk anomaly in stocks) is the same mechanism in equities, in another track.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_CMDTY16+U_CMDTY8 | series_xs | transform=level | ladder: lookback [1, 5, 10, 21, 42, 63]; max_age_days [4, 7]; n_long [2, 3, 4, 5] | norgate_cumret |

## B5-F244 Downside equity beta earns a premium in commodities

`AF-42db1e0e14127d0c` · sign **+** · risk_premium · parent B4-F201

**Mechanism.** Commodities that fall most when equities fall pay off badly in bad times, so investors demand higher returns to hold them. Long high downside-beta commodities against low downside-beta ones earns the premium.

**Counterparty.** Investors who hedge equity drawdowns by avoiding cyclical commodities.

**Why it should persist.** Compensation for downside risk.

**Kill condition.** No downside-beta premium after the core hedge forward.

**Tail exposure.** Long cyclicals; equity crashes are the stress loss.

**Data.** Norgate settlements, ES included (derived runner-side).

**Near existing work.** Same mechanism as B4-F201 (downside beta in currencies) in commodities; parent B4-F201. B5-F243 uses beta to commodities, not equities. Flag the pair.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_CMDTY16+U_CMDTY8 | series_xs | transform=level | ladder: lookback [1, 5, 10, 21, 42, 63]; max_age_days [4, 7]; n_long [2, 3, 4, 5] | norgate_cumret |

## B5-F245 Speculative turnover predicts reversal

`AF-3e9e3180aff03760` · sign **-** · behavioural

**Mechanism.** When trading volume is high relative to open interest, short-term speculators dominate and prices overshoot on sentiment. Contracts with unusually high turnover underperform those with low turnover over the following weeks.

**Counterparty.** Short-horizon speculators trading on sentiment.

**Why it should persist.** Recurrent speculative episodes; limits to arbitrage in futures sentiment.

**Kill condition.** Turnover predicts continuation forward, or volume becomes dominated by algorithmic market making that carries no sentiment.

**Tail exposure.** Short high-turnover contracts in speculative manias.

**Data.** Norgate volume and open interest (turnover ratio, derived runner-side).

**Near existing work.** B3-F185 (abnormal-volume moves) is a daily reversal; this is a cross-sectional, slower effect.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_CMDTY16+U_CMDTY8 | series_xs | transform=level | ladder: lookback [1, 5, 10, 21, 42, 63]; max_age_days [4, 7]; n_long [2, 3, 4, 5] | norgate_cumret |

## B5-F246 Short-covering rallies fade

`AF-a3ad722352e994cb` · sign **-** · flow

**Mechanism.** A rally on falling open interest is driven by shorts closing positions, not by new buyers. Once the covering ends, nothing supports the price and it gives back part of the rally; a fall on falling open interest (longs liquidating) likewise partly reverses.

**Counterparty.** Shorts or longs forced to close (stops, margin), whose flow is temporary.

**Why it should persist.** Forced position closures recur.

**Kill condition.** Moves on falling open interest continue rather than reverse forward.

**Tail exposure.** Fading moves that turn into trends.

**Data.** Norgate settlements and open interest (the day's return times an indicator that open interest fell, summed over the look-back; derived runner-side).

**Near existing work.** B3-F185 (abnormal volume) and B4-F211 (thin sessions) are other temporary-flow reversals, with different conditioning.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_CMDTY8 | series_ts | transform=level | ladder: lookback [1, 2, 3, 5, 10]; max_age_days [3, 4, 6]; threshold [0.01, 0.02, 0.03, 0.05] | norgate_cumret |

## B5-F247 Extrapolation after long streaks reverses

`AF-3d61a7a225bcbb53` · sign **-** · behavioural

**Mechanism.** Traders who extrapolate recent runs buy after long up-streaks and sell after long down-streaks, pushing prices past what news justifies. The overshoot partly reverses after the streak ends.

**Counterparty.** Extrapolating traders who chase runs.

**Why it should persist.** Representativeness bias is persistent.

**Kill condition.** Long streaks continue rather than reverse forward.

**Tail exposure.** Fading runs that turn into trends; the core trend hedge offsets part of the exposure.

**Data.** Norgate settlements (signed length of the current run of same-sign daily returns, derived runner-side).

**Near existing work.** Opposite in spirit to the trend core factor (hedged) and to B4-F209 (anchoring). The critic should check B4-F209 and this family as a possible mirror on positions (S13 M3).

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_CMDTY8 | series_ts | transform=level | ladder: lookback [1]; max_age_days [3, 4, 6]; threshold [3.5, 4.5, 5.5, 6.5, 7.5] | norgate_cumret |
| dm_rates_daily | U_UST4 | series_ts | transform=level | ladder: lookback [1]; max_age_days [3, 4, 6]; threshold [3.5, 4.5, 5.5, 6.5, 7.5] | norgate_cumret |

## B5-F248 Low snowpack raises summer gas burn

`AF-e5182ab94972de91` · sign **-** · informational

**Mechanism.** Western US hydropower depends on snowmelt. A low snowpack means less hydro generation in spring and summer, and more gas-fired generation to replace it, so natural gas demand and prices rise.

**Counterparty.** Gas participants who price weather but not hydro conditions.

**Why it should persist.** Snowpack data are specialised and the effect arrives months later.

**Kill condition.** No relation between snowpack and summer gas prices forward, or hydro's share in the West falls so far that it no longer moves gas burn.

**Tail exposure.** Long gas in low-snowpack years; a cool summer is the loss case.

**Data.** NRCS SNOTEL basin index (public), centred at the median. Below-median snowpack (negative) predicts higher prices, so the sign is minus.

**Near existing work.** B1-F44 (degree days) and B4-F232 (storage level) are other gas drivers.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_NG1 | series_ts | transform=level | ladder: lookback [1, 2, 4]; max_age_days [8, 15, 30]; threshold [0.0, 5.0, 10.0, 20.0, 30.0] | snowpack |

## B5-F249 New LNG export trains tighten US gas

`AF-aeb692f767814c30` · sign **+** · structural

**Mechanism.** Each new LNG export train adds about 0.5 to 1.5 Bcf a day of demand for US gas. Markets underprice the step until feedgas flows confirm it, so gas strengthens in the weeks after a train starts.

**Counterparty.** Participants who wait for flow data to confirm new demand.

**Why it should persist.** Start dates slip and are announced inconsistently, so markets wait for confirmation.

**Kill condition.** No post-start strength forward, or exports are capped by policy.

**Tail exposure.** Long gas after starts; supply growth can swamp the demand step.

**Data.** LNG train start dates (record source; collection rule to be documented).

**Near existing work.** None.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_NG1 | event_window | anchor_rule=availability, event_source=lng_train_starts, instruments={'lng': 'NG'} | ladder: entry_delay_sessions [0, 2, 5, 10]; hold_sessions [10, 20, 30, 40, 60] | lng_train_starts |

## Data sources

| id | what | frequency | availability | licence | engine reads it today |
|---|---|---|---|---|---|
| cleveland_nowcast | Cleveland Fed inflation nowcast of the current quarter's CPI (annualised), daily, as first published each day | daily | daily_lag | public | no |
| gdpnow | Atlanta Fed GDPNow estimate of current-quarter real GDP growth, as first published on each update day | irregular | release_dates | public | no |
| h15_curve | H.15 constant-maturity yields, columns slope_10y_2y (10-year minus 2-year) and tips10 (10-year TIPS), daily | daily | daily_lag | public | no |
| jp_intervention | Japan MoF foreign-exchange intervention amounts, by day (positive = yen purchases), monthly and quarterly releases | irregular | release_dates | public | no |
| lng_train_starts | dates on which US LNG export trains start commercial operation or first cargo | irregular | release_dates | public | no |
| primary_dealer_positions | NY Fed primary dealer net positions in Treasury coupons (all maturities), weekly, first release | weekly | release_dates | public | no |
| snowpack | western US snow water equivalent as a share of the median on the date, minus 100 (NRCS SNOTEL basin index; negative means below median), weekly | weekly | release_dates | public | no |
| tfx_retail_fx | Tokyo Financial Exchange Click 365 retail open positions per currency against the yen (net long share), weekly | weekly | release_dates | unknown | no |
