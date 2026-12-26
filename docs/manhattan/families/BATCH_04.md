# Batch 04: family cards (generated)

Generated from `manhattan/families/batch_04.yaml` by `python -m manhattan.families.census ... --write`. Edit the YAML, never this file.

**Channel: adaptive.** Written by a Claude session outside the isolated blind environment, without access to any outcome. Every family here carries **zero evidential weight on reserve history** (PROTOCOL_v3.1 section 5.3); its forward record after its own freeze carries weight. Nothing is frozen.

## B4-F200 Crash-risk premium in currencies

`AF-5f20cf10e6b44f2f` · sign **-** · risk_premium

**Mechanism.** Currencies whose returns are most negatively skewed crash when funding dries up. Investors who hold them bear risk that cannot be diversified, and are paid for it. Long the most negatively skewed currencies and short the least negatively skewed earns that premium.

**Counterparty.** Investors who avoid crash exposure (hedgers, mandate-constrained funds) and pay to shed it.

**Why it should persist.** Compensation for a priced, non-diversifiable risk.

**Kill condition.** No premium for skewness after the core (carry) hedge in forward observation; the core hedge removes the part that is carry.

**Tail exposure.** Long crash-prone currencies; a global funding crisis is the stress loss (declare it, 6.11).

**Data.** H.10 daily returns; skewness over a rolling window (derived, public inputs).

**Near existing work.** Correlated with carry (a core factor). B1-F09 (crowded positioning) is a related crash channel.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_H10_14+U_H10_9 | series_xs | transform=level | ladder: lookback [1, 5, 10, 21, 42, 63]; max_age_days [4, 7]; n_long [1, 2, 3, 4] | h10_logfx |

## B4-F201 Downside-beta premium in currencies

`AF-77f0b4bfca2ff689` · sign **+** · risk_premium

**Mechanism.** Currencies that fall most when equities fall deliver losses in bad times and must offer higher expected returns. Long the currencies with the highest downside beta to equities against those with the lowest earns the premium.

**Counterparty.** Investors who hedge equity drawdowns by avoiding or shorting high-downside-beta currencies.

**Why it should persist.** Compensation for downside risk.

**Kill condition.** No downside-beta premium forward after the core hedge.

**Tail exposure.** Long high-beta currencies; equity crashes are the stress loss.

**Data.** H.10 returns and Norgate ES (runner-side derivation).

**Near existing work.** B4-F200 (skewness) and B4-F202 (volatility beta) are other risk measures; the critic should check whether the three are one class (S13 M3 on positions).

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_H10_14+U_H10_9 | series_xs | transform=level | ladder: lookback [1, 5, 10, 21, 42, 63]; max_age_days [4, 7]; n_long [1, 2, 3, 4] | fx_risk_betas |

## B4-F202 Currencies that hedge FX volatility earn less

`AF-246f8747689d652c` · sign **-** · risk_premium

**Mechanism.** Currencies that appreciate when global FX volatility jumps are insurance against volatility shocks; investors accept lower returns for holding them. Short the best hedges and long the worst earns the volatility premium.

**Counterparty.** Investors paying for volatility insurance through safe-haven currencies.

**Why it should persist.** Compensation for volatility risk.

**Kill condition.** No premium forward after the core hedge.

**Tail exposure.** Short safe havens in volatility shocks.

**Data.** H.10 returns only (derived volatility innovations).

**Near existing work.** B4-F201 and B4-F200; B1-F25 (flight to quality) trades the shock itself.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_H10_14+U_H10_9 | series_xs | transform=level | ladder: lookback [1, 5, 10, 21, 42, 63]; max_age_days [4, 7]; n_long [1, 2, 3, 4] | fx_risk_betas |

## B4-F203 Illiquidity premium across commodity futures

`AF-9ed369cb7967a831` · sign **+** · risk_premium

**Mechanism.** Thinly traded commodity futures cost more to trade and to exit in stress. Holders demand compensation, so the least liquid contracts earn more than the most liquid ones.

**Counterparty.** Investors who need liquidity and pay for it by concentrating in liquid contracts.

**Why it should persist.** Compensation for illiquidity.

**Kill condition.** No premium after costs forward: the cost model must use each contract's own spread, so this family must be run under C10BP at least.

**Tail exposure.** Long illiquid contracts; liquidity crises.

**Data.** Norgate settlements and volume; Amihud illiquidity (derived runner-side).

**Near existing work.** None.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_CMDTY16+U_CMDTY8 | series_xs | transform=level | ladder: lookback [1, 5, 10, 21, 42, 63]; max_age_days [4, 7]; n_long [1, 2, 3, 4] | norgate_cumret |

## B4-F204 Inflation hedges are expensive

`AF-3d2985a84196e73b` · sign **-** · risk_premium

**Mechanism.** Commodities that move most with inflation are bought as inflation insurance by real-money investors, who accept lower expected returns for the hedge. Short the highest inflation betas and long the lowest.

**Counterparty.** Inflation hedgers paying for insurance.

**Why it should persist.** Persistent demand for inflation hedges.

**Kill condition.** No negative premium for inflation beta forward.

**Tail exposure.** Short the best inflation hedges in inflation shocks (the stress loss).

**Data.** Norgate settlements and US CPI first releases (inherited); betas derived runner-side over five years.

**Near existing work.** B3-F178 (inflation-hedge buying) trades the flow after inflation rises; this is the long-run price of the hedge. They should be reviewed together.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_CMDTY16+U_CMDTY8 | series_xs | transform=level | ladder: lookback [1, 21, 63]; max_age_days [4, 7, 35]; n_long [2, 3, 4, 5] | cpi_yoy, norgate_cumret |

## B4-F205 Bonds pay more when they stop hedging equities

`AF-ebf693a78de54518` · sign **+** · risk_premium

**Mechanism.** When the stock-bond correlation is negative, Treasuries hedge equity losses and investors accept a low term premium. When it turns positive (inflation regimes), bonds lose their hedging value and must pay more, so long duration earns more after the correlation turns positive.

**Counterparty.** Investors who hold bonds as equity hedges and demand compensation when the hedge fails.

**Why it should persist.** Compensation for risk that depends on the regime.

**Kill condition.** No difference in duration returns between correlation regimes forward.

**Tail exposure.** Long duration in positive-correlation regimes, which are inflationary; an inflation shock is the stress loss.

**Data.** Norgate ES and TY settlements (rolling correlation, derived).

**Near existing work.** B1-F25 (flight to quality) and B3-F140 (equity sell-offs steepen) use equity moves; this uses the correlation regime.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_UST4+U_UST2 | series_ts | transform=level | ladder: lookback [1, 5, 10, 21, 42]; max_age_days [4, 7]; threshold [0.0, 0.1, 0.2, 0.3] | norgate_cumret |

## B4-F206 A high model term premium predicts duration returns

`AF-9fc3cdf1dd71a0a3` · sign **+** · risk_premium

**Mechanism.** When the estimated term premium is high, investors demand more compensation for duration risk, and long Treasury futures earn more over the following months.

**Counterparty.** Duration-averse investors who pay others to hold duration.

**Why it should persist.** Compensation for duration risk.

**Kill condition.** No relation forward. The estimate is a model (re-estimated by the NY Fed), and only first-release vintages may be used.

**Tail exposure.** Long duration when the term premium is high, which happens in sell-offs.

**Data.** NY Fed ACM term premium (public; vintages needed).

**Near existing work.** Close to the value and carry core factors for bonds, which the hedge removes. The critic should ask whether anything is left.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_UST4+U_UST2 | series_ts | transform=zscore | ladder: lookback [63, 126, 189, 252, 378, 504]; max_age_days [10, 15]; threshold [0.0, 0.5, 1.0, 1.5] | acm_term_premium |

## B4-F207 The fed funds futures premium is countercyclical

`AF-6a23cec6ad078f87` · sign **-** · risk_premium

**Mechanism.** Fed funds futures embed a risk premium: their implied rates exceed the realised average rate on average, more so when the economy is weak, because cuts come in bad states. Long fed funds futures when payroll growth is weak earns the larger premium.

**Counterparty.** Hedgers of rising short rates (borrowers, banks) who pay for protection.

**Why it should persist.** Compensation for business-cycle risk.

**Kill condition.** No premium after weak payrolls forward.

**Tail exposure.** Long rate-cut exposure; surprise hikes are the loss case.

**Data.** BLS payrolls (public, vintages); Norgate ZQ (second contract). Weak payroll growth (low change) predicts a high premium, so the sign is minus.

**Near existing work.** B3-F141 uses ZQ as a driver; this family trades ZQ itself.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_ZQ1 | series_ts | transform=zscore | ladder: lookback [6, 12, 24, 36]; max_age_days [35, 45]; threshold [0.0, 0.25, 0.5, 1.0] | us_surveys |

## B4-F208 Commodity lottery preference

`AF-4f5ffe3a04fc039c` · sign **-** · behavioural

**Mechanism.** Investors overpay for commodities with positively skewed returns because they like lottery-like payoffs. Positively skewed contracts earn less and negatively skewed ones more.

**Counterparty.** Speculators with a preference for lottery-like payoffs.

**Why it should persist.** A documented preference that limits to arbitrage do not remove.

**Kill condition.** No skewness effect forward.

**Tail exposure.** Long negatively skewed contracts; their crashes are the loss case.

**Data.** Norgate settlements (rolling skewness, derived).

**Near existing work.** B4-F200 is the same statistic in currencies with a risk-premium reading. Same sign, different market.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_CMDTY16+U_CMDTY8 | series_xs | transform=level | ladder: lookback [1, 5, 10, 21, 42, 63]; max_age_days [4, 7]; n_long [1, 2, 3, 4] | norgate_cumret |

## B4-F209 Anchoring on the 52-week high

`AF-e41a0d3bbe7dce2f` · sign **+** · behavioural

**Mechanism.** Traders anchor on the 52-week high and are reluctant to bid prices through it, so good news is absorbed slowly when prices are near the high. Contracts near their high keep rising, and those far below keep falling.

**Counterparty.** Traders who use the 52-week high as a reference point.

**Why it should persist.** A persistent cognitive bias.

**Kill condition.** No effect beyond plain trend forward. The core trend hedge removes most overlap; what is left must be positive.

**Tail exposure.** Long near highs; reversals.

**Data.** Norgate settlements (price over its 52-week high, derived); H.10 for currencies.

**Near existing work.** Strongly correlated with time-series trend (core) and T26. The critic must check it is not a restatement of T26 (it is a different statistic, but the positions may be close). The self-review lists it among the weakest.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_CMDTY16+U_CMDTY8 | series_xs | transform=level | ladder: lookback [1, 5, 10, 21, 42, 63]; max_age_days [4, 7]; n_long [1, 2, 3, 4] | norgate_cumret |

## B4-F210 Disposition effect in futures

`AF-e25eb6f13b02235d` · sign **+** · behavioural

**Mechanism.** Traders sell winners too early and hold losers too long. Contracts with large unrealised gains for their holders (price above the volume-weighted reference price) are held back by selling, then drift up as the overhang clears; contracts with losses drift down.

**Counterparty.** Traders subject to the disposition effect.

**Why it should persist.** A persistent bias.

**Kill condition.** No capital-gains-overhang effect forward.

**Tail exposure.** Moderate.

**Data.** Norgate settlements and volume (capital-gains overhang, derived).

**Near existing work.** Correlated with trend; B4-F209 is another reference-point effect.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_CMDTY16+U_CMDTY8 | series_xs | transform=level | ladder: lookback [1, 5, 10, 21, 42, 63]; max_age_days [4, 7]; n_long [1, 2, 3, 4] | norgate_cumret |

## B4-F211 Moves on thin sessions revert

`AF-73844dc31b9712e8` · sign **-** · behavioural

**Mechanism.** On sessions with unusually low volume (holiday weeks, half days) a few orders move prices more than the information warrants. When normal participation returns, the move partly reverts.

**Counterparty.** Traders who must trade on thin days and pay the impact.

**Why it should persist.** Calendar-driven thin liquidity recurs.

**Kill condition.** No reversal of low-volume moves forward.

**Tail exposure.** Fading moves on thin days; news on holidays is the loss case.

**Data.** Norgate settlements and volume (the day's return times an indicator of volume below a fixed share of normal, derived).

**Near existing work.** B3-F185 (abnormal-volume moves revert) is the high-volume case; the two are different conditions, but the critic should review them together.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_CMDTY8 | series_ts | transform=level | ladder: lookback [1, 2]; max_age_days [3, 4, 6, 8]; threshold [0.005, 0.01, 0.015, 0.02, 0.03] | norgate_cumret |
| dm_rates_daily | U_UST4 | series_ts | transform=level | ladder: lookback [1, 2]; max_age_days [3, 4, 6, 8]; threshold [0.001, 0.002, 0.003, 0.005, 0.008] | norgate_cumret |

## B4-F212 Indian demand responds to the rupee gold price

`AF-db0a6744c6661ac0` · sign **+** · structural

**Mechanism.** India's gold demand is highly sensitive to the local price. When the rupee weakens, the rupee gold price rises, Indian buyers hold back and imports fall, which weighs on the world price over the following weeks.

**Counterparty.** Indian households whose demand responds to the local price.

**Why it should persist.** India's share of physical demand.

**Kill condition.** Gold does not fall after rupee weakness forward, or India's share of physical demand falls below a fifth.

**Tail exposure.** Short gold after rupee weakness.

**Data.** H.10 INR (public).

**Near existing work.** B3-F174 is the reverse channel (gold weighs on the rupee). Both can hold, but the pair should be reviewed for a loop.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| gold_daily | U_GOLDONLY1 | series_ts | transform=change | ladder: lookback [5, 10, 21, 42, 63, 84, 126]; max_age_days [4, 7]; threshold [0.0, 0.01, 0.02, 0.04, 0.06, 0.1] | h10_logfx |

## B4-F213 Euro-area yields set gold's opportunity cost in Europe

`AF-0328ce09a7a5212b` · sign **+** · informational · parent B1-F37

**Mechanism.** For euro-area investors, gold's opportunity cost is the Bund yield. When Bund yields fall (Bund futures rise), European allocation to gold rises over the following weeks.

**Counterparty.** European allocators adjusting gold holdings slowly.

**Why it should persist.** Allocation lags.

**Kill condition.** No lead forward beyond US real yields.

**Tail exposure.** Long gold after Bund rallies.

**Data.** Norgate RX settlements.

**Near existing work.** Same mechanism as B1-F37 (gold and US real yields) for euro investors; parent B1-F37.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| gold_daily | U_GOLDONLY1 | series_ts | transform=change | ladder: lookback [5, 10, 21, 42, 63, 84, 126]; max_age_days [4, 7]; threshold [0.0, 0.01, 0.02, 0.04, 0.06, 0.1] | norgate_cumret |

## B4-F214 Yuan weakness drives Chinese gold buying

`AF-d75c9927e624b613` · sign **-** · flow

**Mechanism.** Chinese households buy gold as a hedge when they expect the renminbi to weaken, and capital controls leave few alternatives. Gold rises over the following weeks after yuan depreciation.

**Counterparty.** Liquidity providers absorbing Chinese hedging demand.

**Why it should persist.** Capital controls.

**Kill condition.** Gold does not rise after yuan weakness forward, or China liberalises capital flows so households have other hedges.

**Tail exposure.** Long gold after yuan weakness.

**Data.** H.10 CNY (public). A fall in the yuan's USD value predicts higher gold, so the sign is minus.

**Near existing work.** B3-F169 (a weak yuan cuts copper and soybean imports) has the opposite consumption effect on other goods; gold is the hedge asset.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| gold_daily | U_GOLDONLY1 | series_ts | transform=change | ladder: lookback [5, 10, 21, 42, 63]; max_age_days [4, 7]; threshold [0.0, 0.002, 0.005, 0.01, 0.02] | h10_logfx |

## B4-F215 PBoC gold purchases signal official demand

`AF-669b56c1b6df8d7d` · sign **+** · flow · parent B1-F38

**Mechanism.** The PBoC reports its gold holdings monthly, earlier than the IMF data. Reported additions signal continued official buying in the following months.

**Counterparty.** Official buyers (the PBoC) who purchase to reserve targets regardless of price.

**Why it should persist.** Reserve-diversification policy.

**Kill condition.** Gold does not rise after reported PBoC additions forward, or the PBoC stops reporting monthly.

**Tail exposure.** Long gold when the PBoC buys.

**Data.** PBoC monthly reserve data (public).

**Near existing work.** Same mechanism as B1-F38 (official buying, IMF data) on a timelier source; parent B1-F38.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| gold_daily | U_GOLDONLY1 | series_ts | transform=change | ladder: lookback [1, 2, 3, 6]; max_age_days [35, 45, 65]; threshold [0.0, 5.0, 10.0, 20.0] | pboc_gold |

## B4-F216 Central-bank balance-sheet expansion lifts gold

`AF-7eba2e6c9426c77e` · sign **+** · flow

**Mechanism.** Rapid growth of the Fed's balance sheet raises investors' fears of currency debasement. Allocations to gold follow over the next months.

**Counterparty.** Allocators acting on debasement concerns with a lag.

**Why it should persist.** Allocation lags; recurring QE episodes.

**Kill condition.** Gold does not rise after Fed balance-sheet growth forward, or quantitative easing stops being used as a policy tool.

**Tail exposure.** Long gold during QE.

**Data.** H.4.1 total assets as a share of GDP (public).

**Near existing work.** B2-F79 (SOMA and term premia) uses the same data for bonds.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| gold_daily | U_GOLDONLY1 | series_ts | transform=change | ladder: lookback [4, 8, 13, 26, 52]; max_age_days [8, 15]; threshold [0.0, 0.5, 1.0, 2.0] | cb_balance_sheets |

## B4-F217 Relative balance-sheet expansion weakens a currency

`AF-08a3f9805f49059a` · sign **-** · structural

**Mechanism.** When a central bank expands its balance sheet faster than the Fed, it adds domestic liquidity and lowers expected returns on its currency's assets. The currency weakens over the following months.

**Counterparty.** Domestic investors pushed abroad by abundant liquidity.

**Why it should persist.** Portfolio-balance effects of central bank asset purchases.

**Kill condition.** Currencies of faster-expanding central banks do not weaken forward, or central banks coordinate balance-sheet policy so relative expansion disappears.

**Tail exposure.** Short currencies of expanding central banks.

**Data.** Central bank balance sheets relative to the Fed (public).

**Near existing work.** B2-F59 (Fed reserves and the dollar) uses the US side only.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_CBBS5 | series_ts | transform=change | ladder: lookback [4, 8, 13, 26, 52]; max_age_days [8, 15, 35]; threshold [0.0, 0.5, 1.0, 2.0] | cb_balance_sheets |

## B4-F218 Currencies follow their trading partners

`AF-3181b8bacbab7b7c` · sign **+** · informational

**Mechanism.** A country's trading partners' currencies carry information about its export demand and competitiveness. FX investors focused on single pairs incorporate moves in the partner basket slowly, so a currency follows its trade-weighted partners with a lag.

**Counterparty.** FX participants with limited attention to linked currencies.

**Why it should persist.** Limited attention; economic links change slowly.

**Kill condition.** Currencies absorb partner-basket moves the same day forward, or trade links weaken so partner currencies carry no information.

**Tail exposure.** Moderate.

**Data.** H.10 returns and fixed, one-year-lagged trade weights (UN Comtrade, public).

**Near existing work.** B1-F14 (commodity currencies lead commodities) and B2-F62 (CNY fixing) are narrower links.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_H10_14+U_H10_9 | series_ts | transform=change | ladder: lookback [1, 2, 3, 5, 10, 21]; max_age_days [4, 6]; threshold [0.0, 0.002, 0.005, 0.01, 0.02] | h10_logfx |

## B4-F219 Month-end hedge rebalancing by foreign holders of US bonds

`AF-3eddf9bb22dfbbc2` · sign **+** · flow · parent B1-F01

**Mechanism.** Foreign holders of Treasuries with fixed hedge ratios re-size their USD hedges at month end. When Treasuries outperformed foreign bonds in the month, their hedges are too small and they sell dollars forward in the last sessions.

**Counterparty.** Hedged foreign bond holders who rebalance on a calendar.

**Why it should persist.** Hedge-ratio policies and fixing-based execution.

**Kill condition.** The month-to-date bond-return differential does not predict the window's FX move forward.

**Tail exposure.** A few sessions a month.

**Data.** Norgate TY, RX, G and JB settlements (month-to-date differential, derived); H.10 spot.

**Near existing work.** Same mechanism as B1-F01 (foreign holders of US equities) for bond holders; parent B1-F01. Both may fire in one month; the critic should check the overlap.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_H10_9+U_G10FX_CORE4 | signed_window | anchor=month_end_last_session, driver=norgate_cumret:TY_vs_world_mtd, transform=level | ladder: entry_sessions [1, 2, 3, 4, 5, 7]; exit_offset [0, 1, 2]; lookback [1]; max_age_days [5]; threshold [0.0, 0.01, 0.02, 0.03, 0.05] | norgate_cumret |

## B4-F220 Risk-parity quarter-end rebalancing out of commodities

`AF-a60cbfe0e21d6f86` · sign **-** · flow

**Mechanism.** Risk-parity and balanced funds with fixed risk budgets rebalance at quarter end. After commodities outperformed bonds in the quarter, they sell commodities in the last sessions; after underperformance they buy.

**Counterparty.** Rule-based rebalancers who trade into a known window.

**Why it should persist.** Rebalancing policies.

**Kill condition.** The quarter-to-date differential does not predict the window's move forward.

**Tail exposure.** A few sessions a quarter.

**Data.** Norgate settlements (quarter-to-date commodity basket minus TY, derived).

**Near existing work.** B1-F23 (pension rebalancing into bonds) is the same rebalancing seen in bonds and equities.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_COMMODQ8 | signed_window | anchor=quarter_end_last_session, driver=norgate_cumret:cmdty_vs_ty_qtd, transform=level | ladder: entry_sessions [1, 2, 3, 5, 7, 10]; exit_offset [0, 1, 2]; lookback [1]; max_age_days [5]; threshold [0.0, 0.02, 0.04, 0.06, 0.08] | norgate_cumret |

## B4-F221 Month-end balanced-fund rebalancing into bonds

`AF-ce93859a8cfaae05` · sign **+** · flow · parent B1-F23

**Mechanism.** Balanced mutual funds rebalance to target weights monthly. After equities outperformed bonds in the month, they buy Treasuries in the last sessions.

**Counterparty.** Balanced funds rebalancing on a calendar.

**Why it should persist.** Fund rebalancing policies.

**Kill condition.** The month-to-date equity-bond differential does not predict the window's Treasury move forward, or balanced funds switch to continuous or threshold rebalancing.

**Tail exposure.** A few sessions a month.

**Data.** Norgate ES and TY (month-to-date differential, derived).

**Near existing work.** Same mechanism as B1-F23 (quarterly pension rebalancing) at monthly frequency; parent B1-F23.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_UST4+U_UST2 | signed_window | anchor=month_end_last_session, driver=norgate_cumret:ES_vs_TY_mtd, transform=level | ladder: entry_sessions [1, 2, 3, 4, 5, 7]; exit_offset [0, 1, 2]; lookback [1]; max_age_days [5]; threshold [0.0, 0.01, 0.02, 0.03, 0.05] | norgate_cumret |

## B4-F222 Breakevens lead nominal yields

`AF-2e4e839fe8ee6ccf` · sign **-** · informational

**Mechanism.** Inflation compensation (breakevens) responds first to inflation news. Nominal futures underreact, so rising breakevens predict falling Treasury futures over the following days.

**Counterparty.** Nominal-bond investors who wait for confirmation.

**Why it should persist.** Segmentation between TIPS and nominal investors.

**Kill condition.** Nominal futures absorb breakeven moves the same day forward, or TIPS and nominal investors become the same marginal holders.

**Tail exposure.** Short duration after breakevens rise.

**Data.** FRED T10YIE (public).

**Near existing work.** B2-F76 (oil reprices the front end) is an upstream driver.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_UST4+U_UST2 | series_ts | transform=change | ladder: lookback [1, 2, 3, 5, 10, 21]; max_age_days [4, 6]; threshold [0.0, 0.02, 0.05, 0.1, 0.15] | fred_macro_daily |

## B4-F223 Regional Fed surveys lead yields

`AF-bd79ab7b64201289` · sign **-** · informational

**Mechanism.** The Philadelphia and New York Fed manufacturing surveys are the earliest monthly reads of activity. Bond futures adjust to them over the following weeks as later data confirm them.

**Counterparty.** Investors who wait for the ISM and payrolls.

**Why it should persist.** Attention concentrates on headline releases.

**Kill condition.** No drift after surveys forward.

**Tail exposure.** Short duration after strong surveys.

**Data.** Philadelphia and New York Fed surveys (public, vintages).

**Near existing work.** B2-F77 (jobless claims) is another early indicator with the opposite sign convention (claims up means weaker).

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_UST4+U_UST2 | series_ts | transform=change | ladder: lookback [1, 2, 3]; max_age_days [10, 20, 35]; threshold [0.0, 3.0, 5.0, 10.0, 15.0] | us_surveys |
| dm_rates_daily | U_UST4+U_UST2 | series_ts | transform=change | ladder: lookback [1, 2, 3]; max_age_days [10, 20, 35]; threshold [0.0, 3.0, 5.0, 10.0, 15.0] | us_surveys |

## B4-F224 Tighter lending standards lift bonds

`AF-067b1677eabf0965` · sign **+** · informational

**Mechanism.** When banks tighten lending standards (Senior Loan Officer Survey), credit supply contracts and growth slows months later. Treasuries rally over the following quarter as the slowdown is priced.

**Counterparty.** Investors who discount slow-moving credit data.

**Why it should persist.** Quarterly data; long transmission lags.

**Kill condition.** No drift after tightening forward.

**Tail exposure.** Long duration when standards tighten.

**Data.** SLOOS (public, quarterly).

**Near existing work.** None.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_UST4+U_UST2 | series_ts | transform=change | ladder: lookback [1, 2]; max_age_days [45, 70, 95]; threshold [0.0, 5.0, 10.0, 20.0] | us_surveys |

## B4-F225 Repo stress forces basis-trade unwinds

`AF-4162d9299248bfb9` · sign **-** · structural

**Mechanism.** Leveraged funds hold Treasuries financed in repo against short futures (the basis trade). When repo rates spike above the rate on reserves, the trade is squeezed and funds unwind by buying back futures and selling cash. Futures cheapen relative to cash, and outright futures fall with the selling pressure.

**Counterparty.** Leveraged basis traders forced to unwind.

**Why it should persist.** The basis trade is large and repo-dependent.

**Kill condition.** No futures weakness after repo spikes forward.

**Tail exposure.** Short futures in repo stress; Fed liquidity injections reverse it.

**Data.** FRED SOFR and IORB (public; SOFR exists from 2018, so history is short). The series is floored at zero, so the family is only ever short or flat.

**Near existing work.** B2-F60 (funding stress and EM FX) and B2-F83 (tax-date liquidity) are related funding channels.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_UST4+U_UST2 | series_ts | transform=level | ladder: lookback [1, 2, 3, 5]; max_age_days [3, 5, 8]; threshold [0.05, 0.1, 0.15, 0.25] | fred_macro_daily |

## B4-F226 Drift after unscheduled policy moves

`AF-21c7de32d2c38767` · sign **+** · informational

**Mechanism.** An intermeeting rate change signals that the central bank sees a serious shock and will act further. Markets underreact to the signal, and bond futures keep rallying in the weeks after an unscheduled move (nearly all are cuts).

**Counterparty.** Investors who underestimate the follow-through of emergency policy.

**Why it should persist.** Emergency moves come in crises, when attention and balance sheets are stretched.

**Kill condition.** No post-event drift forward. Unscheduled hikes, which are rare, would need the sign reversed; their direction is not read (PR #115 question 7), so they are recorded and flagged.

**Tail exposure.** Long duration after emergency moves; rare events mean slow evidence.

**Data.** Unscheduled decisions (record source, public).

**Near existing work.** B1-F21 (follow-through after FOMC surprises) is for scheduled meetings.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_DM4_EVT | event_window | anchor_rule=availability, event_source=unscheduled_cb_moves, instruments={'fed': 'TY', 'ecb': 'RX', 'boe': 'G', 'boc': 'CGB'}, quote_convention={'TY': 'price', 'RX': 'price', 'G': 'price', 'CGB': 'price'} | ladder: entry_delay_sessions [0, 1, 2, 3, 5, 7, 10]; hold_sessions [2, 3, 5, 7, 10, 15, 20, 30, 40, 60] | unscheduled_cb_moves |

## B4-F227 Grain export bans keep prices up

`AF-9607ffbcdcaf24ac` · sign **+** · flow

**Mechanism.** When a major exporter bans or restricts grain exports, importers scramble for other origins and buyers stock up. Prices keep rising for weeks after the announcement as the trade reroutes.

**Counterparty.** Importers forced to buy elsewhere at any price.

**Why it should persist.** Recurring food-security policies.

**Kill condition.** No post-ban drift forward.

**Tail exposure.** Long grains after bans; a quick reversal of the ban is the loss case.

**Data.** Export-ban announcements (record source; collection rule to be documented, licence unknown).

**Near existing work.** B2-F91 (export demand news) uses US export data.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_GRAINS3 | event_window | anchor_rule=availability, event_source=export_bans, instruments={'wheat': 'ZW', 'corn': 'ZC', 'soybeans': 'ZS'} | ladder: entry_delay_sessions [0, 1, 2, 3, 5, 7, 10]; hold_sessions [2, 3, 5, 7, 10, 15, 20, 30, 40, 60] | export_bans |

## B4-F228 Mine disruptions are underpriced at onset

`AF-3e642d56dda25a43` · sign **+** · informational

**Mechanism.** When a major copper mine stops (strike, force majeure), markets first expect a quick resolution. Disruptions usually last longer than first priced, and copper drifts up in the weeks after the announcement.

**Counterparty.** Traders who underestimate disruption length.

**Why it should persist.** Optimism about resolution; a recurring pattern in labour disputes.

**Kill condition.** No post-announcement drift forward.

**Tail exposure.** Long copper after disruptions; quick settlements are the loss case.

**Data.** Mine disruption announcements (record source; collection rule to be documented, licence unknown).

**Near existing work.** None.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_HG1 | event_window | anchor_rule=availability, event_source=mine_disruptions, instruments={'copper': 'HG'} | ladder: entry_delay_sessions [0, 1, 2, 3, 5, 7, 10]; hold_sessions [2, 3, 5, 7, 10, 15, 20, 30, 40, 60] | mine_disruptions |

## B4-F229 Chinese credit growth leads copper

`AF-ea7f27df63dfda39` · sign **+** · informational

**Mechanism.** Chinese credit growth finances construction and manufacturing, which consume copper months later. Copper adjusts to credit data over months.

**Counterparty.** Participants who wait for activity data.

**Why it should persist.** China's share of demand; long lags.

**Kill condition.** Copper absorbs credit data on release day forward, or Chinese credit stops financing metal-intensive activity.

**Tail exposure.** Long copper when credit accelerates.

**Data.** PBoC total social financing (public, vintages).

**Near existing work.** B2-F99 (PMI) and B2-F115 (imports) are other China signals for the same metal.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_HG1 | series_ts | transform=change | ladder: lookback [1, 2, 3, 6]; max_age_days [20, 35, 50]; threshold [0.0, 0.2, 0.5, 1.0] | china_tsf |

## B4-F230 Wholesale meat prices lead livestock futures

`AF-259a8a2266529b73` · sign **+** · informational

**Mechanism.** Boxed beef and pork cutout values are what packers earn. Rising cutouts let packers bid more for cattle and hogs, and futures follow over days.

**Counterparty.** Futures traders slow to translate wholesale prices into packer demand.

**Why it should persist.** Daily data in a thin market.

**Kill condition.** Livestock futures absorb cutout moves the same day forward, or packer capacity limits break the link between cutouts and bids.

**Tail exposure.** Moderate.

**Data.** USDA AMS cutouts (public).

**Near existing work.** B2-F92 and B2-F93 (supply reports) are the supply side.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_LIVE2 | series_ts | transform=change | ladder: lookback [5, 10, 21, 42, 63, 84, 126]; max_age_days [4, 7]; threshold [0.0, 0.01, 0.02, 0.04, 0.06, 0.1] | usda_meat_cutout |

## B4-F231 Strong cash basis signals demand

`AF-04d72bba6b96e13c` · sign **+** · informational

**Mechanism.** When interior cash bids strengthen relative to futures, elevators and processors are short grain and bidding for it. Futures follow the cash market over the following weeks.

**Counterparty.** Futures traders who watch the board rather than cash bids.

**Why it should persist.** Cash data are dispersed and harder to follow.

**Kill condition.** Futures absorb cash-basis moves the same day forward, or cash bids become as widely followed as the board.

**Tail exposure.** Moderate.

**Data.** USDA AMS cash bids minus nearby futures (public).

**Near existing work.** Not basis momentum (T25), which uses the futures term structure; this is the cash-futures basis. The critic should confirm the positions are not close to T25's.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_GRAINS3 | series_ts | transform=change | ladder: lookback [5, 10, 21, 42]; max_age_days [4, 7]; threshold [0.0, 0.02, 0.05, 0.1] | usda_cash_basis |

## B4-F232 Storage deficits support natural gas

`AF-1b71cdb476e9bd83` · sign **-** · structural

**Mechanism.** When working gas in storage is below its seasonal norm, the market must price enough to attract injections and ration winter demand. Prices rise while the deficit persists; they fall in a surplus.

**Counterparty.** Consumers and utilities who must secure winter supply.

**Why it should persist.** Storage economics.

**Kill condition.** No relation forward beyond the curve's carry, which the core hedge removes.

**Tail exposure.** Long gas in deficits; a warm winter is the loss case.

**Data.** EIA storage level relative to the 5-year average (public). A surplus (positive) predicts lower prices, so the sign is minus.

**Near existing work.** B1-F34 uses the weekly change; this uses the level. Close to carry (backwardation in deficits).

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_NG1 | series_ts | transform=level | ladder: lookback [1, 2, 4]; max_age_days [8, 15]; threshold [0.0, 3.0, 5.0, 10.0, 15.0] | eia_gas_storage_level |

## B4-F233 Low-liquidity holiday sessions in FX revert

`AF-faa5611c66299e13` · sign **-** · behavioural

**Mechanism.** On days when a major centre is closed (US, UK or Japanese holidays), FX liquidity is thin and moves overshoot. They partly revert when the closed centre reopens.

**Counterparty.** Traders who must trade on thin days.

**Why it should persist.** Holiday calendars.

**Kill condition.** Thin-day FX moves continue rather than revert forward, or electronic liquidity removes the holiday thinning.

**Tail exposure.** Fading thin-day moves.

**Data.** H.10 spot and a holiday indicator from the rule calendars (derived, public).

**Near existing work.** Same reversal as B4-F211 in futures; separate family because the counterparty and data differ. Review together.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_H10_9+U_G10FX_CORE4 | series_ts | transform=level | ladder: lookback [1, 2]; max_age_days [3, 4, 6, 8]; threshold [0.002, 0.004, 0.006, 0.01] | h10_logfx |

## Data sources

| id | what | frequency | availability | licence | engine reads it today |
|---|---|---|---|---|---|
| acm_term_premium | New York Fed Adrian-Crump-Moench 10-year term premium estimate, daily | daily | daily_lag | public | no |
| cb_balance_sheets | total assets of the Fed, ECB, BoJ, BoE and SNB, each as a share of its GDP as first released before the observation (point-in-time, never revised GDP); columns per central bank and relative to the Fed | weekly | release_dates | public | no |
| china_tsf | China total social financing stock, year-on-year growth, first release | monthly | release_dates | public | no |
| eia_gas_storage_level | working gas in storage minus its 5-year same-week average, per cent | weekly | release_dates | public | no |
| export_bans | announcements of grain export bans or quotas by major exporters (Russia, Ukraine, India, Argentina), with dates | irregular | release_dates | unknown | no |
| fred_macro_daily | FRED daily series: 10-year breakeven inflation (T10YIE), and SOFR minus the interest rate on reserve balances floored at zero, max(SOFR - IORB, 0), so that only repo spikes register (columns t10yie and sofr_iorb_pos) | daily | daily_lag | public | no |
| fx_risk_betas | per currency, rolling statistics of daily H.10 returns: downside beta to the S&P 500 e-mini on days it falls (needs Norgate ES, so computed runner-side) and beta to innovations in global FX volatility (H.10 only), columns downbeta:<ccy> and volbeta:<ccy> | daily | daily_lag | licensed | no |
| mine_disruptions | announced strikes, force majeure and unplanned stoppages at copper mines above 1% of world supply, with dates | irregular | release_dates | unknown | no |
| pboc_gold | PBoC official gold holdings (tonnes), monthly | monthly | release_dates | public | no |
| unscheduled_cb_moves | intermeeting (unscheduled) policy-rate changes by the Fed, ECB, BoE and BoC, with announcement time | irregular | release_dates | public | no |
| us_surveys | US monthly and quarterly releases, first release: nonfarm payrolls change (PAYEMS), the Philadelphia and New York Fed manufacturing indices, and the SLOOS net share of banks tightening C&I standards (columns payrolls, philly, empire, sloos) | monthly | release_dates | public | no |
| usda_cash_basis | average interior cash bid minus nearby futures for corn, soybeans and wheat (USDA AMS daily grain reports) | daily | daily_lag | public | no |
| usda_meat_cutout | USDA AMS boxed beef (Choice) and pork cutout values, daily, columns beef and pork, log | daily | daily_lag | public | no |
