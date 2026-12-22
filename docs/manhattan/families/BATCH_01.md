# Batch 01: family cards (generated)

Generated from `manhattan/families/batch_01.yaml` by `python -m manhattan.families.census ... --write`. Edit the YAML, never this file.

**Channel: adaptive.** Written by a Claude session outside the isolated blind environment, without access to any outcome. Every family here carries **zero evidential weight on reserve history** (PROTOCOL_v3.1 section 5.3); its forward record after its own freeze carries weight. Nothing is frozen.

## B1-F01 Month-end hedge rebalancing by foreign holders of US equities

`AF-af18fb984e5ee40f` · sign **+** · flow

**Mechanism.** Foreign investors who hold US equities with a fixed currency hedge ratio re-size their USD forward hedges at month end. When US equities outperformed their home markets in the month, their hedges are too small and they sell USD forward in the last sessions of the month; when US equities underperformed they buy USD back. The order flow moves spot in the direction of the rebalancing trade before the month-end fixing.

**Counterparty.** Hedged foreign equity holders (pension funds, insurers) who rebalance on a calendar rather than on price, and accept the execution cost of trading into a known fixing.

**Why it should persist.** Hedge-ratio policies and fixing-based execution are set by investment committees and benchmarks, not by traders; the flow is large relative to month-end liquidity and its timing is public.

**Kill condition.** Hedges move to continuous or randomised execution, or the month-end equity-return differential stops predicting the sign of the move in forward observation.

**Tail exposure.** A month-end window that coincides with a macro shock; positions are held at most a few sessions.

**Data.** Needs daily US and non-US equity index levels (licence unknown) and FX at the 16:00 London fixing time.

**Near existing work.** Same calendar as G02 (month-end FX, unconditional) and F04 of the readiness inventory (month-end hedging with an exposure proxy). Here the direction comes from the equity-return differential; G02 has none. Not a mirror of G02 (a different conditional). Flag for NT-8/D-1.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_G10FX9+U_G10FX_CORE4 | signed_window | anchor=month_end_last_session, driver=eq_us_vs_world_mtd, transform=level | entry_sessions [1, 2, 3, 5]; exit_offset [0, 1]; lookback [1]; max_age_days [5]; threshold [0.0, 0.01, 0.02, 0.03] | eq_us_vs_world_mtd |
| fx_daily | U_EMFX_DEBT8+U_EMFX_DEBT4 | signed_window | anchor=month_end_last_session, driver=eq_us_vs_world_mtd, transform=level | entry_sessions [1, 2, 3, 5]; exit_offset [0, 1]; lookback [1]; max_age_days [5]; threshold [0.0, 0.01, 0.02, 0.03] | eq_us_vs_world_mtd |

## B1-F02 Quarter-end dollar balance-sheet squeeze

`AF-e39721605da93f21` · sign **-** · structural

**Mechanism.** Non-US banks shrink their reported balance sheets at quarter ends (leverage-ratio and G-SIB snapshots). Dollar funding and FX-swap intermediation become scarce in the last sessions of the quarter, so investors short of dollars buy them spot. EM currencies weaken into the quarter-end and recover once balance sheets reopen.

**Counterparty.** Dollar borrowers who must roll or source USD over the quarter-end date and pay the premium rather than pre-fund.

**Why it should persist.** The constraint is regulatory and reported at fixed snapshot dates; arbitrage needs the same balance sheet that is constrained.

**Kill condition.** Regulators move to averaged (not snapshot) reporting in the relevant jurisdictions, or forward observations show no quarter-end pattern.

**Tail exposure.** Short EM currency for a few sessions; a large EM rally on a quarter-end (policy surprise) is the loss case.

**Data.** Calendar only (rule anchor quarter_end_last_session); the universe's own spot prices.

**Near existing work.** Same anchor family as B1-F31 (EM front-end liquidity) but different instrument and counterparty.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_EMFX_DEBT8+U_EMFX_DEBT4 | scheduled_window | anchor=quarter_end_last_session, instruments=all | entry_sessions [1, 2, 3, 4, 5]; exit_offset [0, 1, 2]; reversal_sessions [0, 2, 5] | calendar_only |
| fx_daily | U_G10FX9+U_G10FX_CORE4 | scheduled_window | anchor=quarter_end_last_session, instruments=all | entry_sessions [1, 2, 3, 4, 5]; exit_offset [0, 1, 2]; reversal_sessions [0, 2, 5] | calendar_only |

## B1-F03 Forced selling after sovereign downgrades reverses

`AF-193742c48fceaf3c` · sign **+** · flow

**Mechanism.** A sovereign downgrade or outlook cut forces rating-constrained holders (index-tracking and mandate-limited funds) to sell local bonds and currency within a short period whatever the price. The price impact of that non-informational selling overshoots and is recovered over the following weeks as unconstrained buyers absorb it.

**Counterparty.** Rating-constrained investors who must sell on a rating trigger regardless of value.

**Why it should persist.** Mandate rules are written in ratings and change slowly; liquidity providers need time and balance sheet to absorb the block.

**Kill condition.** Forward observations show continued weakness after downgrades (information, not pressure) or mandates drop rating triggers.

**Tail exposure.** Long a currency or bond of a sovereign just downgraded; a downgrade that starts a crisis is the tail.

**Data.** Rating actions with announcement timestamps (record source). Agency data licence unknown; press-release archives may suffice.

**Near existing work.** None in trials.csv. Uses event_window from PR #115 (availability-anchored).

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_EMFX_DEBT8+U_EMFX_DEBT4 | event_window | anchor_rule=availability, event_source=rating_actions, instruments={'BRL': 'BRL', 'MXN': 'MXN', 'COP': 'COP', 'IDR': 'IDR', 'ZAR': 'ZAR', 'PLN': 'PLN', 'HUF': 'HUF', 'THB': 'THB'} | entry_delay_sessions [0, 1, 2, 3, 5]; hold_sessions [5, 10, 15, 20, 30, 40] | rating_actions |
| em_rates_daily | U_EMR5Y9+U_EMR5Y4 | event_window | anchor_rule=availability, event_source=rating_actions, instruments={'BRL5Y': 'BRL5Y', 'MXN5Y': 'MXN5Y', 'CLP5Y': 'CLP5Y', 'COP5Y': 'COP5Y', 'ZAR5Y': 'ZAR5Y', 'PLN5Y': 'PLN5Y', 'HUF5Y': 'HUF5Y', 'CZK5Y': 'CZK5Y', 'KRW5Y': 'KRW5Y'} | entry_delay_sessions [0, 1, 2, 3, 5]; hold_sessions [5, 10, 15, 20, 30, 40] | rating_actions |

## B1-F04 Inflation news strengthens credible inflation targeters' currencies

`AF-49b40757f372b523` · sign **+** · informational

**Mechanism.** In inflation-targeting regimes with credible central banks, a rise in reported inflation raises the expected path of the policy rate more than it raises expected inflation, so the currency appreciates. Investors adjust gradually over the weeks after the release as rate expectations are repriced meeting by meeting.

**Counterparty.** Investors who anchor on the previous policy path and update slowly (underreaction to macro releases).

**Why it should persist.** Gradual repricing of policy paths is documented across inflation-targeting regimes; slow-moving real-money allocations take weeks.

**Kill condition.** The central bank loses credibility (inflation news then weakens the currency), or forward observations show no drift after releases.

**Tail exposure.** Long high-inflation currencies after bad prints; regime breaks (fiscal dominance) are the tail.

**Data.** Headline CPI year-on-year, first releases with release dates (public; vintages needed). The signal is the change in year-on-year inflation, held while the latest print is fresh.

**Near existing work.** G12_econ_momentum (trials) used macro momentum across sovereigns; this is a release-driven FX signal in IT regimes. Linked to B1-F30 (same driver, EM front-end rates, opposite exposure); different instruments, not a mirror.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_EMFX_IT10+U_EMFX_IT5 | series_ts | transform=change | lookback [1, 3]; max_age_days [10, 20, 35]; threshold [0.0, 0.1, 0.2, 0.3, 0.5] | cpi_yoy |

## B1-F05 Commodity-currency underreaction to terms-of-trade shocks

`AF-d58d956af83c2030` · sign **+** · informational

**Mechanism.** A move in the prices of a country's commodity exports changes its terms of trade, national income and expected current account. FX investors who do not follow commodity markets incorporate the change slowly, so the currency follows its export-price index with a lag of days to weeks.

**Counterparty.** FX participants with limited attention to commodity markets.

**Why it should persist.** Limited attention across asset classes; the export basket of each country is specific and its weights change slowly.

**Kill condition.** The currency leads or moves with the index the same day in forward observation (no lag left).

**Tail exposure.** Commodity crashes that are already priced in FX; moderate.

**Data.** Export-weighted commodity price indices built from public commodity prices and one-year-lagged export weights; no revisions by construction.

**Near existing work.** F06 of the readiness inventory (terms of trade and the real exchange rate) is a level model; this is a change signal. The F06 change/level question is not decided here.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_FXCOMMOD7+U_FXCOMMOD4 | series_ts | transform=change | lookback [5, 10, 21, 42, 63]; max_age_days [5]; threshold [0.0, 0.01, 0.02, 0.04] | tot_index |

## B1-F06 Bond-index inclusion flows into effective dates

`AF-14de07b1267581b9` · sign **+** · flow

**Mechanism.** When a government bond market is added to a major index or its weight steps up, passive and benchmarked investors buy the bonds and the currency around the effective date. Much of the buying is executed in the sessions just before the effective date, then the pressure fades.

**Counterparty.** Index-tracking investors who must hold the index weights at the effective date.

**Why it should persist.** Tracking-error rules force execution near the date; the size is known but liquidity is limited in local markets.

**Kill condition.** Pre-positioning by fast money removes the move before the window, visible as no pattern inside the window forward.

**Tail exposure.** Long the local market into the date; a deferral of inclusion is the loss case.

**Data.** Effective dates of inclusions and weight steps (record source; provider announcements, licence unknown).

**Near existing work.** None. B1-F32 (commodity index roll) is the same kind of index-rule flow in another market.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_EMFX_DEBT8+U_EMFX_DEBT4 | scheduled_window | anchor=record:index_inclusion_dates, instruments=all | entry_sessions [2, 5, 10, 15]; exit_offset [0, 1, 2]; reversal_sessions [0, 5, 10] | index_inclusion_dates |
| em_rates_daily | U_EMR5Y9+U_EMR5Y4 | scheduled_window | anchor=record:index_inclusion_dates, instruments=all | entry_sessions [2, 5, 10, 15]; exit_offset [0, 1, 2]; reversal_sessions [0, 5, 10] | index_inclusion_dates |

## B1-F07 Dividend repatriation season weakens payout-heavy currencies

`AF-dd39bf22e75119d1` · sign **-** · flow

**Mechanism.** Foreign shareholders convert large declared dividend payments into foreign currency soon after payment. In markets with concentrated payout seasons and high foreign ownership (Korea, Taiwan, Indonesia, the Philippines, Thailand) this creates predictable currency selling in the payout weeks.

**Counterparty.** Foreign holders who repatriate dividends instead of reinvesting them, without regard to the exchange rate.

**Why it should persist.** Payout seasons are fixed by corporate calendars and tax years; the amounts are declared in advance.

**Kill condition.** Foreign ownership falls or dividends are reinvested locally; no payout-week weakness forward.

**Tail exposure.** Short Asian currencies a few weeks a year; moderate.

**Data.** Declared dividend amounts and payment dates by market, scaled by market cap and foreign ownership (exchange data; licence unknown). The series is the scheduled payout to foreigners in the next weeks.

**Near existing work.** None.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_EMFX_ASIA6+U_EMFX_ASIA3 | series_ts | transform=level | lookback [1]; max_age_days [5, 10, 20]; threshold [0.0005, 0.001, 0.002, 0.004] | dividend_calendar |

## B1-F08 Foreign portfolio flows persist and move prices

`AF-84836b9bb6123cfa` · sign **+** · flow

**Mechanism.** Foreign portfolio allocations to local markets are made in tranches over weeks, by investors following slow allocation processes. Published foreign holdings and net purchases therefore show positive autocorrelation, and the not-yet-executed part of the flow pushes the currency and local bonds in the same direction.

**Counterparty.** Liquidity providers and domestic investors who absorb the flow at a concession.

**Why it should persist.** Allocation committees act slowly and in tranches; the publication lag means much of the flow is not yet in prices.

**Kill condition.** Published flows stop leading prices (they follow them) in forward observation.

**Tail exposure.** Long markets with inflows at the moment flows reverse in a sudden stop.

**Data.** Published foreign holdings of local government bonds (weekly) and daily foreign equity net purchases from Asian exchanges (public).

**Near existing work.** Related to F08 of the readiness inventory (EM rates confounding) in that both use EM rates.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_EMFX_DEBT8+U_EMFX_DEBT4 | series_ts | transform=change | lookback [1, 2, 4, 8]; max_age_days [10, 20]; threshold [0.0, 0.002, 0.005] | foreign_bond_holdings |
| fx_daily | U_EMFX_ASIA6+U_EMFX_ASIA3 | series_ts | transform=level | lookback [1, 3, 5, 10, 20]; max_age_days [4, 7]; threshold [0.0, 0.0001, 0.0003] | foreign_equity_netbuy |
| em_rates_daily | U_EMR5Y9+U_EMR5Y4 | series_ts | transform=change | lookback [1, 2, 4, 8]; max_age_days [10, 20]; threshold [0.0, 0.002, 0.005] | foreign_bond_holdings |

## B1-F09 Crowded speculative positioning unwinds

`AF-52c2a0f953d0b998` · sign **-** · flow

**Mechanism.** When leveraged speculators hold an extreme net position relative to their own history, the marginal speculative buyer (or seller) is exhausted and the position is exposed to forced unwinding on losses or redemptions. Prices then drift against the crowded side over the following weeks.

**Counterparty.** Leveraged speculators who must cut positions on drawdowns and risk limits.

**Why it should persist.** Risk-limit and redemption mechanics are procyclical by design; positioning is published with a lag, so the crowd cannot see itself in real time.

**Kill condition.** Positioning extremes predict continuation (positioning as information) in forward observation.

**Tail exposure.** Fading a crowded trend that keeps running (short a squeeze); losses can be large in trends.

**Data.** CFTC TFF (financial futures) and Disaggregated (commodities) reports, first-release history with publication timestamps (public).

**Near existing work.** F01 of the readiness inventory (CFTC positioning). Here one family with three domains; the sign (fade) is fixed. Overlaps the time-series trend core factor; the protocol's core hedge removes the trend component.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_G10FX9+U_G10FX_CORE4 | series_ts | transform=zscore | lookback [26, 52, 104, 156]; max_age_days [10, 17]; threshold [1.0, 1.5, 2.0] | cot_tff |
| commodities_daily | U_CMDTY16+U_CMDTY8 | series_ts | transform=zscore | lookback [26, 52, 104, 156]; max_age_days [10, 17]; threshold [1.0, 1.5, 2.0] | cot_disagg |
| dm_rates_daily | U_UST4+U_UST2 | series_ts | transform=zscore | lookback [26, 52, 104, 156]; max_age_days [10, 17]; threshold [1.0, 1.5, 2.0] | cot_tff |

## B1-F10 Asian exporters sell dollars into month end

`AF-c7d3b1e8feb27c52` · sign **+** · flow

**Mechanism.** Exporters in Korea, Taiwan and other Asian manufacturing economies convert export receipts to pay month-end wages, suppliers and taxes in local currency. The concentrated dollar selling strengthens their currencies in the last sessions of the month.

**Counterparty.** Corporate treasurers who convert on a payment calendar rather than on price.

**Why it should persist.** Payment calendars are institutional; the counterparty does not optimise a few basis points of timing.

**Kill condition.** Exporters move to hedging programmes that smooth conversions; no month-end pattern forward.

**Tail exposure.** Long Asian currencies a few sessions a month; moderate.

**Data.** Calendar only (month_end_last_session on the universe's calendar).

**Near existing work.** G02 (month-end FX, sign -, BRL/MXN/ZAR) has the same anchor and the opposite sign on a different universe. Not an exact mirror (different instruments), but the critic should flag the pair (S13 section 4.5).

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_EMFX_ASIA6+U_EMFX_ASIA3 | scheduled_window | anchor=month_end_last_session, instruments=all | entry_sessions [1, 2, 3, 4, 5, 7]; exit_offset [0, 1, 2]; reversal_sessions [0, 2, 4] | calendar_only |

## B1-F11 Currencies underreact to changes in rate differentials

`AF-60dba332db4e8e93` · sign **+** · informational

**Mechanism.** A widening of a country's 2-year yield over the US 2-year yield signals a relative tightening of expected policy. Currency investors, who rebalance carry exposure slowly, move the exchange rate toward the new differential over weeks rather than at once.

**Counterparty.** Slow-moving carry and real-money investors who rebalance on a monthly or quarterly cycle.

**Why it should persist.** Rebalancing frequency of real money is institutional; information in the front end is not fully priced into spot within days.

**Kill condition.** The differential change stops leading spot in forward observation.

**Tail exposure.** Long currencies whose rates just rose, which includes crisis defences (rates up because of capital flight).

**Data.** 2-year government yields by country and the US (central bank curves; licence unknown).

**Near existing work.** Not carry (a level); the change of a differential. The carry core factor is hedged out by the protocol.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_G10FX9+U_G10FX_CORE4 | series_ts | transform=change | lookback [5, 10, 21, 42, 63]; max_age_days [5]; threshold [0.0, 0.05, 0.1, 0.2] | rate_diff_2y |
| fx_daily | U_EMFX_IT10+U_EMFX_IT5 | series_ts | transform=change | lookback [5, 10, 21, 42, 63]; max_age_days [5]; threshold [0.0, 0.1, 0.25, 0.5] | rate_diff_2y |

## B1-F12 Japanese fiscal-year-end repatriation

`AF-342cba3ac6c53ffb` · sign **+** · flow

**Mechanism.** Japanese corporates and financial institutions repatriate foreign earnings and close foreign positions before the 31 March fiscal year end to window-dress balance sheets and realise gains. The yen strengthens in the weeks before the year end; the flow reverses in April as new-year allocations go abroad.

**Counterparty.** Japanese institutions with fiscal-year accounting objectives that dominate price considerations.

**Why it should persist.** Accounting calendars and book-closing practices are institutional.

**Kill condition.** No March pattern in forward observation.

**Tail exposure.** One window a year; low frequency means slow evidence. Long yen into a risk-on rally is the loss case.

**Data.** Calendar only (rule anchor march_end_last_session).

**Near existing work.** None.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_JPY1 | scheduled_window | anchor=march_end_last_session, instruments=all | entry_sessions [5, 10, 15, 20]; exit_offset [0, 1]; reversal_sessions [0, 5, 10, 15] | calendar_only |

## B1-F13 Reserve accumulation caps appreciation

`AF-f9d17465d55025e7` · sign **-** · structural

**Mechanism.** A central bank that is buying dollars (rising valuation-adjusted reserves) is leaning against appreciation. The intervention is persistent, so the currency underperforms in the following month relative to what the pressure alone would imply.

**Counterparty.** The central bank itself, which pursues a policy objective and is indifferent to trading profits.

**Why it should persist.** Policy objectives (competitiveness, reserve adequacy) are stable for years.

**Kill condition.** Reserve growth predicts appreciation forward, or the central bank adopts a pure float.

**Tail exposure.** Short currencies of countries with strong inflows; sudden policy shifts are the tail.

**Data.** Monthly FX reserves with currency-composition valuation adjustment (public; first releases needed).

**Near existing work.** None. Opposite in spirit to B1-F08 (flows push prices): here the official sector resists them.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_EMFX_ASIA6+U_EMFX_ASIA3 | series_ts | transform=change | lookback [1, 3]; max_age_days [45, 75]; threshold [0.0, 0.005, 0.01, 0.02] | fx_reserves |
| fx_daily | U_EMFX_LATAM5+U_EMFX_LATAM3 | series_ts | transform=change | lookback [1, 3]; max_age_days [45, 75]; threshold [0.0, 0.005, 0.01, 0.02] | fx_reserves |

## B1-F14 Commodity currencies lead commodity futures

`AF-a3545870f03b5e97` · sign **+** · informational

**Mechanism.** Exchange rates of commodity exporters aggregate forward-looking information about export demand from FX participants with broad macro coverage, and incorporate it before the less liquid parts of commodity futures curves do. A move in the exporter currency basket predicts the next weeks' commodity returns.

**Counterparty.** Commodity-specialist participants who respond to their own market's information first.

**Why it should persist.** Segmentation between FX and commodity participants and the present-value nature of exchange rates.

**Kill condition.** The lead disappears or reverses in forward observation.

**Tail exposure.** Long commodities after FX rallies; moderate.

**Data.** Daily fixings of six commodity currencies (public).

**Near existing work.** Reverse direction of B1-F05 (commodities lead FX). Both may hold (different horizons) but the pair should be reviewed together.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_CMDTY16+U_CMDTY8 | series_ts | transform=change | lookback [5, 10, 21, 42]; max_age_days [5]; threshold [0.0, 0.005, 0.01, 0.02] | fx_exporter_basket |

## B1-F15 Auction concession in government bond futures

`AF-df212e3d2e322f80` · sign **-** · structural

**Mechanism.** Dealers who must underwrite a scheduled government bond auction make room on their balance sheets by selling duration in the sessions before it, and buyers demand a concession for absorbing supply on a fixed date. Bond futures cheapen into the auction and recover after it.

**Counterparty.** Primary dealers obliged to bid, and issuers who auction on a fixed calendar regardless of conditions.

**Why it should persist.** Dealer balance-sheet constraints and fixed issuance calendars are institutional; arbitrage requires the same constrained balance sheet.

**Kill condition.** No pre-auction cheapening in forward observation, or issuers move to on-demand syndications.

**Tail exposure.** Short duration a few sessions around each auction; a flight-to-quality rally on an auction week is the tail.

**Data.** Auction calendars from Treasury and DMOs (record sources, public).

**Near existing work.** F03 of the readiness inventory (auction cycle). This draft fixes its sign and window shape; the deliverable-basket mapping stays with chat 03.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_UST4+U_UST2 | scheduled_window | anchor=record:ust_auction_dates, instruments=all | entry_sessions [1, 2, 3, 4, 5]; exit_offset [0]; reversal_sessions [0, 1, 2, 3] | ust_auction_dates |
| dm_rates_daily | U_DMXUS3 | scheduled_window | anchor=record:dm_auction_dates, instruments=all | entry_sessions [1, 2, 3, 4, 5]; exit_offset [0]; reversal_sessions [0, 1, 2, 3] | dm_auction_dates |
| em_rates_daily | U_EMR5Y4 | scheduled_window | anchor=record:em_auction_dates, instruments=all | entry_sessions [1, 2, 3, 4, 5]; exit_offset [0]; reversal_sessions [0, 1, 2, 3] | em_auction_dates |

## B1-F16 Month-end index duration extension

`AF-8328eb17c0929cac` · sign **+** · flow

**Mechanism.** At each month end the major bond indices add newly issued long bonds and drop bonds that roll under one year, lengthening index duration. Benchmarked managers buy duration in the last sessions of the month to match it, so bond futures richen into month end.

**Counterparty.** Index-benchmarked bond managers who match duration at the rebalance date.

**Why it should persist.** Benchmark rules are fixed; tracking-error budgets force timing.

**Kill condition.** No month-end richening forward.

**Tail exposure.** Long duration a few sessions a month.

**Data.** Calendar only (month_end_last_session).

**Near existing work.** None in trials. Same anchor as B1-F01 and B1-F10 in other domains.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_UST4+U_UST2 | scheduled_window | anchor=month_end_last_session, instruments=all | entry_sessions [1, 2, 3, 4, 5, 7]; exit_offset [0, 1]; reversal_sessions [0, 1, 3] | calendar_only |
| dm_rates_daily | U_DMXUS3 | scheduled_window | anchor=month_end_last_session, instruments=all | entry_sessions [1, 2, 3, 4, 5, 7]; exit_offset [0, 1]; reversal_sessions [0, 1, 3] | calendar_only |

## B1-F17 Mid-month coupon and principal reinvestment

`AF-d4eaa39b2cc72278` · sign **+** · flow

**Mechanism.** Treasury coupons and maturing principal are paid on the 15th and at month end. Index holders reinvest the cash in the same securities shortly after receiving it, so duration demand rises around the mid-month payment date.

**Counterparty.** Index funds and liability-matching investors who reinvest cash flows mechanically.

**Why it should persist.** Payment dates are fixed by the securities; reinvestment rules are mechanical.

**Kill condition.** No mid-month pattern forward.

**Tail exposure.** Long duration a few sessions a month.

**Data.** Calendar only (month_mid_15).

**Near existing work.** The month-end payment overlaps B1-F16; this family uses only the mid-month date to stay distinct.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_UST4+U_UST2 | scheduled_window | anchor=month_mid_15, instruments=all | entry_sessions [0, 1, 2, 3]; exit_offset [0, 1, 2, 3]; reversal_sessions [0, 2] | calendar_only |

## B1-F18 Announcement risk premium on scheduled releases

`AF-e47d810be75534a5` · sign **+** · risk_premium

**Mechanism.** Holding an asset through a scheduled release (CPI, the employment report, an FOMC statement, a USDA WASDE report, an OPEC meeting) exposes the holder to a jump that cannot be diversified across the market. Risk-averse holders demand compensation, so the asset earns a premium concentrated on announcement days.

**Counterparty.** Hedgers who reduce exposure before announcements and pay for the insurance.

**Why it should persist.** A compensation for bearing a real, non-diversifiable risk; it does not need anyone to be wrong.

**Kill condition.** The announcement-day mean is not positive in forward observation over a long record.

**Tail exposure.** Long through the release; a large adverse surprise is the loss. The stress loss must be declared at freeze (section 6.11).

**Data.** Release calendars (BLS, Federal Reserve, USDA, OPEC), published ahead; record sources.

**Near existing work.** F10 of the readiness inventory (announcement premium in bonds) and G03_fed_decision_model in trials (a decision model, not a premium). The F10 covariance question is answered here by the sign (+, long duration through releases).

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_UST4+U_UST2 | scheduled_window | anchor=record:ust_announcements, instruments=all | entry_sessions [0, 1, 2]; exit_offset [0, 1]; reversal_sessions [0, 1] | ust_announcements |
| commodities_daily | U_WASDE4 | scheduled_window | anchor=record:wasde_dates, instruments=all | entry_sessions [0, 1, 2]; exit_offset [0, 1]; reversal_sessions [0, 1] | wasde_dates |
| commodities_daily | U_CRUDE2 | scheduled_window | anchor=record:opec_dates, instruments=all | entry_sessions [0, 1, 2]; exit_offset [0, 1]; reversal_sessions [0, 1] | opec_dates |

## B1-F19 Refinancing waves force convexity receiving

`AF-042f3a4352c87bee` · sign **+** · flow

**Mechanism.** When mortgage refinancing activity surges, the duration of mortgage-backed securities shortens and their holders and servicers buy duration (receive fixed, buy futures) to rebalance. The hedging flow extends a rally in long Treasuries for days to weeks after refinancing applications jump.

**Counterparty.** MBS holders and servicers who hedge negative convexity mechanically.

**Why it should persist.** Negative convexity of US mortgages is structural; hedging rules are risk-management mandates.

**Kill condition.** The Fed or GSEs hold most of the convexity unhedged (as in QE periods), or no follow-through forward.

**Tail exposure.** Long duration after rallies; sharp reversals are the loss case.

**Data.** MBA weekly refinance index (licence of history unknown).

**Near existing work.** None.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_UST4+U_UST2 | series_ts | transform=zscore | lookback [13, 26, 52, 104]; max_age_days [8, 15]; threshold [0.5, 1.0, 1.5, 2.0] | mba_refi |

## B1-F20 Larger coupon supply steepens the curve

`AF-6e154a0843db1af7` · sign **+** · risk_premium

**Mechanism.** An increase in announced coupon issuance raises the supply of duration the private sector must absorb, raising term premia. The long end cheapens relative to the front over the following weeks as the new supply is auctioned.

**Counterparty.** Investors with limited risk-bearing capacity for duration, who must be paid to absorb supply (preferred-habitat investors).

**Why it should persist.** Supply effects in preferred-habitat models need limited arbitrage capital, which is persistent.

**Kill condition.** Supply increases do not steepen the curve forward.

**Tail exposure.** Steepener (long 2-year, short 10-year, duration-weighted); bull flattening in a crisis is the loss case.

**Data.** Announced coupon sizes per refunding (public). Leg ratios are approximate duration weights; exact DV01 neutrality is chat 03's.

**Near existing work.** F05 of the readiness inventory (duration supply). This draft keeps the US only and drops a cross-country variant, as the F05 note asked.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_UST4 | spread_ts | driver=ust_coupon_sizes, transform=change, legs TU:4.0, TY:-1.0 | lookback [1, 2]; max_age_days [30, 60, 95]; threshold [0.0, 0.02, 0.05] | ust_coupon_sizes |

## B1-F21 Curve follow-through after policy surprises

`AF-60b76ae9bf49f5a9` · sign **+** · informational

**Mechanism.** A hawkish policy surprise moves the 2-year yield on the statement day; the curve keeps flattening over the following days as investors revise the whole policy path and slow-moving investors extend duration.

**Counterparty.** Investors who underreact to central bank communication and reposition over days.

**Why it should persist.** Gradual learning about the policy reaction function.

**Kill condition.** No follow-through after FOMC days forward.

**Tail exposure.** Flattener (short 2-year, long 10-year) after hawkish days, steepener after dovish; moderate.

**Data.** FOMC-day change in the 2-year yield (constructed from public yields and the FOMC calendar). Held while fresh (max_age_days).

**Near existing work.** G03_fed_decision_model in trials predicts the decision; this trades the reaction. Flag for review.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_UST4 | spread_ts | driver=fomc_2y_change, transform=level, legs TU:-4.0, TY:1.0 | lookback [1]; max_age_days [2, 4, 7, 10, 14]; threshold [0.0, 0.03, 0.05, 0.08, 0.12] | fomc_2y_change |

## B1-F22 Asynchronous-close spillover from US Treasuries

`AF-67726f3d721c1138` · sign **+** · structural

**Mechanism.** US Treasuries trade after the European and Asian bond futures close. Global rate news priced in Treasuries after those closes is reflected in foreign bond futures only at their next session, so the Treasury move since the foreign close predicts the next foreign session's move.

**Counterparty.** None in the economic sense; a measurement effect of asynchronous closes. Included because it must be modelled so other families are not credited with it.

**Why it should persist.** Time zones; it persists as long as markets close at different times, but its capturable size depends on the next open, which the daily data cannot see.

**Kill condition.** The effect is fully absorbed at the foreign open (no close-to-close information after costs) in forward observation.

**Tail exposure.** Small; moderate turnover.

**Data.** Treasury futures intraday at foreign close times (licensed; chat 03).

**Near existing work.** None.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_DMXUS5+U_DMXUS3 | series_ts | transform=level | lookback [1, 2, 3]; max_age_days [4]; threshold [0.0, 0.001, 0.002, 0.004] | ust_ret_since_foreign_close |

## B1-F23 Pension rebalancing into bonds after equity outperformance

`AF-764cf02e8726287c` · sign **+** · flow

**Mechanism.** Defined-benefit pensions and balanced funds with fixed strategic weights rebalance at quarter end. After equities outperformed bonds in the quarter they sell equities and buy long bonds in the last sessions of the quarter, and the reverse after equities underperformed.

**Counterparty.** Rule-based rebalancers who trade on a calendar into a known window.

**Why it should persist.** Strategic allocations and rebalancing policies are written into investment mandates.

**Kill condition.** The quarter-to-date equity-bond return no longer predicts the sign of the window's bond move forward.

**Tail exposure.** Direction set by the quarter's returns; a quarter-end shock is the loss case.

**Data.** Quarter-to-date equity minus bond index returns (US and UK; licence unknown).

**Near existing work.** Same calendar as B1-F02 and B1-F31; different market and counterparty.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_UST4+U_UST2 | signed_window | anchor=quarter_end_last_session, driver=eq_bond_qtd:US, transform=level | entry_sessions [1, 2, 3, 5, 7]; exit_offset [0, 1]; lookback [1]; max_age_days [5]; threshold [0.0, 0.02, 0.04, 0.06] | eq_bond_qtd |
| dm_rates_daily | U_GILT1 | signed_window | anchor=quarter_end_last_session, driver=eq_bond_qtd:GB, transform=level | entry_sessions [1, 2, 3, 5, 7]; exit_offset [0, 1]; lookback [1]; max_age_days [5]; threshold [0.0, 0.02, 0.04, 0.06] | eq_bond_qtd |

## B1-F24 Pre-announced official purchase operations

`AF-6506ae9b2f528670` · sign **+** · flow

**Mechanism.** When a central bank announces the dates of its bond purchase operations in advance, dealers pre-position and the purchased maturities richen into the operation dates, because the central bank buys regardless of price.

**Counterparty.** The central bank, which buys to a quantity target.

**Why it should persist.** Quantity targets are policy; the schedule is public by design.

**Kill condition.** Purchases end (no operations) or no pre-operation richening forward. Inactive in periods without operations (flat by construction).

**Tail exposure.** Long duration around operations; tapering announcements are the tail.

**Data.** BoJ monthly purchase schedules and Fed operation schedules where they existed (record source).

**Near existing work.** None.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_JGB1 | scheduled_window | anchor=record:purchase_ops_dates, instruments=all | entry_sessions [0, 1, 2, 3]; exit_offset [0, 1]; reversal_sessions [0, 1, 2] | purchase_ops_dates |
| dm_rates_daily | U_UST4+U_UST2 | scheduled_window | anchor=record:purchase_ops_dates, instruments=all | entry_sessions [0, 1, 2, 3]; exit_offset [0, 1]; reversal_sessions [0, 1, 2] | purchase_ops_dates |

## B1-F25 Flight-to-quality underreaction

`AF-f7de00e80530d8ea` · sign **-** · flow

**Mechanism.** After a sharp fall in equities, investors reallocate to safe assets in steps over several days as risk committees meet and mandates rebalance. Safe havens (Treasuries, the yen and the Swiss franc, gold) keep rising in the days after the equity fall.

**Counterparty.** Investors whose de-risking is slowed by governance (committees, monthly rebalancing).

**Why it should persist.** Governance lags are institutional.

**Kill condition.** Safe havens mean-revert after equity falls in forward observation.

**Tail exposure.** Short safe havens after equity rallies (the sign is minus on the equity return); a crash that starts during a calm rally is the loss case.

**Data.** A broad US equity index close (licence unknown).

**Near existing work.** None in trials. Close to time-series momentum across assets, which the core hedge removes.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_UST4+U_UST2 | series_ts | transform=change | lookback [1, 2, 3, 5, 10]; max_age_days [4]; threshold [0.0, 0.01, 0.02, 0.03] | eq_index_ret |
| fx_daily | U_FXSAFE2 | series_ts | transform=change | lookback [1, 2, 3, 5, 10]; max_age_days [4]; threshold [0.0, 0.01, 0.02, 0.03] | eq_index_ret |
| gold_daily | U_GOLD1 | series_ts | transform=change | lookback [1, 2, 3, 5, 10]; max_age_days [4]; threshold [0.0, 0.01, 0.02, 0.03] | eq_index_ret |

## B1-F26 Easing cycles are longer than priced

`AF-ac18ecdeb983eb45` · sign **-** · behavioural

**Mechanism.** Once an inflation-targeting central bank starts cutting, cycles tend to run longer than the market prices at the start, because markets extrapolate the recent policy level rather than the new direction. Receivers in the belly earn more than priced while the latest move was a cut, and lose while the latest move was a hike.

**Counterparty.** Investors who anchor on the current rate and underprice cycle persistence.

**Why it should persist.** Policy inertia (interest-rate smoothing) is a deliberate central bank practice.

**Kill condition.** Forward rates fully price the cycle (no excess return after first moves) in forward observation.

**Tail exposure.** Receivers during easing cycles that end abruptly (inflation shock).

**Data.** Policy-rate decisions (public). The series is the last policy change (negative = cut); the sign is minus that.

**Near existing work.** None in trials.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| em_rates_daily | U_EMR5Y9+U_EMR5Y4 | series_ts | transform=change | lookback [1, 2, 3]; max_age_days [60, 120, 240]; threshold [0.0, 0.1, 0.25] | cb_policy_rate |
| em_rates_daily | U_EMR2Y9+U_EMR2Y4 | series_ts | transform=change | lookback [1, 2, 3]; max_age_days [60, 120, 240]; threshold [0.0, 0.1, 0.25] | cb_policy_rate |

## B1-F27 Mandatory pension contributions bid local bonds

`AF-804f836e214d5091` · sign **+** · flow

**Mechanism.** In Chile, Mexico and Colombia, mandatory pension contributions reach fund managers on statutory dates each month. The managers invest the inflow within days, a large share in local bonds, which richen around those dates.

**Counterparty.** Pension fund managers with mandatory, price-insensitive inflows.

**Why it should persist.** Statutory contribution calendars; investment rules limit how long cash may be held.

**Kill condition.** Pension reforms end the mandatory system or move allocations abroad; no pattern forward.

**Tail exposure.** Long local duration a few sessions a month.

**Data.** Statutory contribution dates by country (record source, rule-generated, public rules UNVERIFIED).

**Near existing work.** A01 (Mexican tax deadlines, PR #115) uses a statutory Mexican calendar too, on MXN spot. Different flow.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| em_rates_daily | U_EMR_PENSION3 | scheduled_window | anchor=record:pension_contribution_dates, instruments=all | entry_sessions [0, 1, 2, 3]; exit_offset [0, 1, 2, 3, 5]; reversal_sessions [0, 2] | pension_contribution_dates |

## B1-F28 EM local yields underreact to US yields

`AF-275e52c451a5c788` · sign **-** · informational

**Mechanism.** A rise in US long yields raises the global discount rate and the required return on EM local bonds, but local investors and slow foreign allocators reprice over days to weeks. EM 5-year yields follow the US 10-year yield with a lag.

**Counterparty.** Local investors who reprice slowly and foreign holders who rebalance monthly.

**Why it should persist.** Market segmentation and the dominance of domestic holders in many local markets.

**Kill condition.** The lag disappears (same-day pass-through) forward.

**Tail exposure.** Paying EM rates after US sell-offs; a local easing surprise is the loss case.

**Data.** US 10-year yield (H.15, public).

**Near existing work.** F08 of the readiness inventory asks how to treat common EM and US-rate confounding; this family makes the US rate the signal itself.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| em_rates_daily | U_EMR5Y9+U_EMR5Y4 | series_ts | transform=change | lookback [1, 3, 5, 10, 21]; max_age_days [5]; threshold [0.0, 0.05, 0.1, 0.2] | ust10_yield |

## B1-F29 Fiscal slippage steepens local curves

`AF-a644c105e9d27670` · sign **-** · risk_premium

**Mechanism.** A deterioration in the rolling fiscal balance raises expected issuance and fiscal risk, which is priced mostly in long local yields. Investors update slowly from monthly fiscal releases, so the curve steepens over the following weeks.

**Counterparty.** Domestic banks and pension funds that hold long bonds and reprice fiscal risk slowly.

**Why it should persist.** Fiscal data are noisy and released monthly; investors wait for confirmation.

**Kill condition.** No steepening after deteriorations forward.

**Tail exposure.** Steepener (receive 2-year, pay 10-year) after deteriorations; a policy-rate hike is the loss case.

**Data.** Central-government fiscal balance first releases (MX, ZA; public). Sign is minus on the balance change (deterioration means steepen).

**Near existing work.** F08 of the readiness inventory (fiscal news and EM rates).

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| em_rates_daily | U_MXCURVE | spread_ts | driver=fiscal_balance:MX, transform=change, legs MXN2Y:3.0, MXN10Y:-1.0 | lookback [1, 3]; max_age_days [35, 50, 70]; threshold [0.0, 0.1, 0.25] | fiscal_balance |
| em_rates_daily | U_ZACURVE | spread_ts | driver=fiscal_balance:ZA, transform=change, legs ZAR2Y:3.0, ZAR10Y:-1.0 | lookback [1, 3]; max_age_days [35, 50, 70]; threshold [0.0, 0.1, 0.25] | fiscal_balance |

## B1-F30 Inflation news cheapens the EM front end over weeks

`AF-bb035793986c2ebd` · sign **-** · informational

**Mechanism.** A rise in reported inflation raises the expected policy path; front-end rates reprice gradually as meetings approach. Receiving 2-year rates after falls in inflation and paying after rises earns the slow repricing.

**Counterparty.** Investors who underreact to macro releases.

**Why it should persist.** Gradual learning about the policy path.

**Kill condition.** Front ends reprice fully on the release day in forward observation.

**Tail exposure.** Paying front-end rates after inflation rises; a dovish central bank is the loss case.

**Data.** Headline CPI first releases (public). Same driver as B1-F04, front-end rates instead of FX.

**Near existing work.** B1-F04 (same driver, FX). The two are not mirrors (different instruments) but share inputs and should be reviewed together.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| em_rates_daily | U_EMR2Y9+U_EMR2Y4 | series_ts | transform=change | lookback [1, 3]; max_age_days [10, 20, 35]; threshold [0.0, 0.1, 0.2, 0.3, 0.5] | cpi_yoy |

## B1-F31 Quarter-end liquidity cheapens EM front ends

`AF-d30a35a3ad525722` · sign **-** · structural

**Mechanism.** Local banks hoard liquidity before quarter-end reserve and capital snapshots; interbank rates rise and front-end swaps cheapen (pay) in the last sessions of the quarter, then richen after.

**Counterparty.** Banks constrained by snapshot regulation that pay to hold liquidity on the date.

**Why it should persist.** Snapshot regulation is institutional.

**Kill condition.** No quarter-end pattern forward.

**Tail exposure.** Paying 2-year rates a few sessions a quarter.

**Data.** Calendar only (quarter_end_last_session).

**Near existing work.** B1-F02 (same anchor, FX).

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| em_rates_daily | U_EMR2Y9+U_EMR2Y4 | scheduled_window | anchor=quarter_end_last_session, instruments=all | entry_sessions [1, 2, 3, 4, 5]; exit_offset [0, 1, 2]; reversal_sessions [0, 2, 5] | calendar_only |

## B1-F32 Index roll pressure on front calendar spreads

`AF-b23e014cb4f359d6` · sign **-** · flow

**Mechanism.** Commodity index funds roll their front contracts into the next contract on published business days each month. The predictable selling of the front and buying of the next contract cheapens the front spread during and just before the roll window; it recovers afterwards.

**Counterparty.** Index funds that must roll on fixed days and accept the cost.

**Why it should persist.** Index methodologies fix the roll days; index assets are large relative to front-spread liquidity.

**Kill condition.** Index assets shrink or methodologies randomise roll days; no pattern forward.

**Tail exposure.** Short front spreads (long deferred) a few sessions a month; a front squeeze is the loss case.

**Data.** Roll-window rules per index and version (public methodology documents); front-minus-second spread instruments (chat 03 builds them from licensed settlements).

**Near existing work.** F02 of the readiness inventory (index roll). Not basis momentum (T25), which ranks basis; this is a calendar window on spreads.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_M1M2_8+U_M1M2_4 | scheduled_window | anchor=month_session_05, instruments=all | entry_sessions [0, 1, 2, 3, 5]; exit_offset [0, 2, 4, 5]; reversal_sessions [0, 3, 5] | commodity_spread_calendar |

## B1-F33 Producer hedging pressure earns a premium

`AF-93675f316386c0d6` · sign **-** · risk_premium

**Mechanism.** When commercial producers hold large net short hedges relative to history, speculators must be paid a larger premium to take the long side. Futures then rise in expectation over the following weeks (hedging-pressure theory of normal backwardation).

**Counterparty.** Producers and merchants who hedge to reduce cash-flow risk and pay for it.

**Why it should persist.** A risk-transfer premium needed while hedgers exist and speculative capital is limited.

**Kill condition.** Producer positioning has no relation to subsequent returns forward.

**Tail exposure.** Long commodities when producers hedge heavily, which happens near price peaks; drawdowns can be large.

**Data.** CFTC Disaggregated producer/merchant net positions as a share of open interest (public). Producer net position is negative when they are short, so the sign is minus.

**Near existing work.** G19_commodity_carry (trials) and the carry core factor are related through backwardation; this signal is positioning, not the curve.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_CMDTY16+U_CMDTY8 | series_ts | transform=zscore | lookback [26, 52, 104, 156]; max_age_days [10, 17]; threshold [0.5, 1.0, 1.5] | cot_disagg |
| commodities_daily | U_CMDTY16+U_CMDTY8 | series_xs | transform=zscore | lookback [26, 52, 104, 156]; max_age_days [10, 17]; n_long [2, 3, 4] | cot_disagg |

## B1-F34 Markets underreact to weekly inventory surprises

`AF-1b58a12171dd8be0` · sign **-** · informational

**Mechanism.** Weekly storage reports for crude oil and natural gas reveal supply-demand balance. A draw larger than the seasonal norm tightens the balance; the price adjusts over several days because physical participants update forecasts gradually.

**Counterparty.** Participants slow to update balance forecasts.

**Why it should persist.** Limited attention and the noise in weekly data; confirmation-seeking.

**Kill condition.** Full adjustment on report day forward.

**Tail exposure.** Moderate; weekly turnover.

**Data.** EIA weekly storage changes minus their 5-year same-week average (public). A build (positive) predicts a fall, so the sign is minus.

**Near existing work.** None.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_EIA2 | series_ts | transform=zscore | lookback [26, 52, 104, 156]; max_age_days [3, 5, 8]; threshold [0.0, 0.5, 1.0, 1.5] | eia_storage |

## B1-F35 Processing margins mean-revert

`AF-e6c17c411d418e6b` · sign **-** · structural

**Mechanism.** When the margin from processing a raw commodity (crushing soybeans, refining crude) is high, processors raise throughput, adding product supply and input demand, and the margin falls; when it is low they cut runs. The spread between product and input futures therefore mean-reverts over weeks.

**Counterparty.** Processors whose capacity decisions respond to margins with a lag, and hedgers locking in margins.

**Why it should persist.** Physical capacity responses are slow and bounded; the economics of processing anchor the spread.

**Kill condition.** Margins trend without reverting forward, e.g. after permanent capacity changes.

**Tail exposure.** Selling high margins during supply shocks (refinery outages, export bans) is the loss case.

**Data.** Crush and crack margins from settlements (licensed; unit conversion UNVERIFIED and for chat 03). Legs are product-weighted ratios (crush 1 bean : 1 meal-unit : 1 oil-unit; crack 3:2:1).

**Near existing work.** F09 of the readiness inventory (crush). This draft fixes sign and ratios as declarations for review.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_CRUSH3 | spread_ts | driver=crush_margin, transform=zscore, legs ZS:-1.0, ZM:1.0, ZL:1.0 | lookback [21, 63, 126, 252]; max_age_days [4]; threshold [0.5, 1.0, 1.5, 2.0] | crush_margin |
| commodities_daily | U_CRACK3 | spread_ts | driver=crack_margin, transform=zscore, legs CL:-3.0, RB:2.0, HO:1.0 | lookback [21, 63, 126, 252]; max_age_days [4]; threshold [0.5, 1.0, 1.5, 2.0] | crack_margin |

## B1-F36 Harvest hedging pressure

`AF-4a047710e9b6ec7b` · sign **-** · flow

**Mechanism.** During harvest, farmers sell newly harvested crop and hedge unsold inventory, concentrating short hedging in a few weeks. Prices are depressed while harvest is active and recover as hedging pressure fades.

**Counterparty.** Farmers and elevators who must sell or hedge at harvest for storage and cash-flow reasons.

**Why it should persist.** Harvest timing is biological; storage capacity and credit constraints are structural.

**Kill condition.** No harvest-period weakness forward.

**Tail exposure.** Short grains in harvest; a weather shock at harvest is the loss case.

**Data.** USDA Crop Progress (public) turned into an indicator of active harvest per crop.

**Near existing work.** None. Seasonal; a calendar factor not in the core set.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_GRAINS5+U_GRAINS3 | series_ts | transform=level | lookback [1, 2]; max_age_days [8, 15, 22]; threshold [0.5] | harvest_active |

## B1-F37 Gold underreacts to real-yield changes

`AF-ff72004e3ec10538` · sign **-** · informational

**Mechanism.** Gold has no yield, so its opportunity cost is the real interest rate. Real-yield changes feed into gold prices over days to weeks because physical and central-bank demand adjust slowly.

**Counterparty.** Physical buyers and official holders who respond to prices with a lag.

**Why it should persist.** Heterogeneous gold holders with slow decision cycles.

**Kill condition.** Gold-real-yield link breaks (as in 2022-2024 official buying) or no lag forward.

**Tail exposure.** Short gold after real-yield rises; a crisis bid is the loss case.

**Data.** 10-year TIPS yield (H.15, public).

**Near existing work.** G02_gold_event_trades (trials) trades events, not real yields.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| gold_daily | U_PM2+U_GOLD1 | series_ts | transform=change | lookback [1, 3, 5, 10, 21, 42]; max_age_days [5]; threshold [0.0, 0.05, 0.1, 0.2] | tips10_yield |

## B1-F38 Official-sector gold buying supports prices

`AF-01a4240c073a5ec8` · sign **+** · flow

**Mechanism.** Central-bank gold purchases are strategic, persistent and price-insensitive. Rising official holdings signal continued buying in the following months, absorbing supply.

**Counterparty.** Price-insensitive official buyers pursuing reserve diversification.

**Why it should persist.** Reserve-diversification policies change over years.

**Kill condition.** Official buying stops predicting prices forward.

**Tail exposure.** Long gold; monthly data with a two-month lag make the signal slow.

**Data.** IMF IFS official gold holdings (public; vintages needed).

**Near existing work.** None.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| gold_daily | U_GOLD1 | series_ts | transform=change | lookback [1, 3, 6, 12]; max_age_days [75, 105]; threshold [0.0, 10.0, 30.0] | cb_gold_holdings |

## B1-F39 Festival-season physical gold demand

`AF-68ad64cc26e9c67a` · sign **+** · flow

**Mechanism.** Indian and Chinese households buy gold before Akshaya Tritiya, Dhanteras and Lunar New Year. Importers and jewellers stock up in the weeks before, which lifts global prices into the festival dates.

**Counterparty.** Households buying for cultural reasons, insensitive to short-term price.

**Why it should persist.** Cultural calendars are stable.

**Kill condition.** No pre-festival strength forward.

**Tail exposure.** Long gold a few weeks a year.

**Data.** Festival dates (record source; public calendars).

**Near existing work.** None.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| gold_daily | U_GOLD1 | scheduled_window | anchor=record:gold_festival_dates, instruments=all | entry_sessions [5, 10, 15, 20]; exit_offset [0, 1, 2]; reversal_sessions [0, 5, 10] | gold_festival_dates |

## B1-F40 Gold-silver ratio reverts

`AF-0f37cd651b3b80e3` · sign **-** · behavioural

**Mechanism.** Silver is both a monetary and an industrial metal. In stress, monetary demand lifts gold far more than silver; as stress fades, industrial demand and investors' substitution bring the ratio back. Extreme ratios revert over months.

**Counterparty.** Crisis hedgers who pay for gold's liquidity and unwind later.

**Why it should persist.** Recurrent stress cycles and the dual role of silver.

**Kill condition.** The ratio trends permanently (industrial demand shift) in forward observation.

**Tail exposure.** Short gold / long silver when the ratio is high, i.e. in crises; large drawdowns possible.

**Data.** Gold and silver settlements (licensed). Legs are value-weighted 1:1.

**Near existing work.** None.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| gold_daily | U_PM2 | spread_ts | driver=gold_silver_ratio, transform=zscore, legs GC:1.0, SI:-1.0 | lookback [63, 126, 252, 504]; max_age_days [4]; threshold [1.0, 1.5, 2.0, 2.5] | gold_silver_ratio |

## B1-F41 Gold ETF flows persist

`AF-19a80b4d4c160cb4` · sign **+** · flow

**Mechanism.** Inflows into physically backed gold ETFs are driven by allocation decisions executed over weeks. Holdings changes are autocorrelated, and the ETFs' purchases of physical metal push prices in the direction of the flow.

**Counterparty.** Physical market makers who supply metal to authorised participants at a concession.

**Why it should persist.** Allocation processes are slow.

**Kill condition.** ETF flows follow rather than lead prices forward.

**Tail exposure.** Long gold during inflows; a sudden reversal is the loss case.

**Data.** Published ETF gold holdings (history availability and licence unverified).

**Near existing work.** Same mechanism as B1-F08 in another asset; kept as its own family because the counterparty differs.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| gold_daily | U_GOLD1 | series_ts | transform=change | lookback [1, 3, 5, 10, 21]; max_age_days [4, 7]; threshold [0.0, 2.0, 5.0, 10.0] | gold_etf_holdings |

## B1-F42 Summer gasoline specification transition

`AF-5b298e67f5af0ac1` · sign **+** · structural

**Mechanism.** RBOB futures switch to the costlier summer-grade (low vapour pressure) specification in spring. Refiners and blenders building summer-grade inventory bid gasoline relative to distillates into the transition.

**Counterparty.** Blenders and marketers who must hold compliant product by regulatory dates.

**Why it should persist.** Environmental regulation fixes the dates.

**Kill condition.** No pre-transition strength forward.

**Tail exposure.** Long gasoline / short heating oil a few weeks a year.

**Data.** Contract specification dates (record source).

**Near existing work.** None.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_RBHO2 | scheduled_window | anchor=record:rvp_transition_dates, instruments=all | entry_sessions [5, 10, 15, 20, 30]; exit_offset [0, 5]; reversal_sessions [0, 10] | rvp_transition_dates |

## B1-F43 Exchange stock depletion tightens metals

`AF-560e9b454700cc32` · sign **-** · informational

**Mechanism.** Falling registered warehouse stocks reveal physical tightness that is not yet in futures prices; consumers drawing metal will bid for more. Prices rise after stock drawdowns and fall after builds.

**Counterparty.** Participants who track prices but not physical inventories.

**Why it should persist.** Limited attention to inventory data.

**Kill condition.** Stocks stop leading prices forward.

**Tail exposure.** Moderate; stocks can be moved between warehouses for reasons unrelated to demand.

**Data.** COMEX registered stocks (public) and LME aluminium stocks (licensed). A build (positive change) predicts a fall.

**Near existing work.** None.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_COMEX3 | series_ts | transform=zscore | lookback [21, 63, 126, 252]; max_age_days [4, 7]; threshold [0.5, 1.0, 1.5] | exchange_stocks |
| commodities_daily | U_BASEMET2 | series_ts | transform=change | lookback [5, 10, 21, 63]; max_age_days [4, 7]; threshold [0.0, 0.02, 0.05] | exchange_stocks |

## B1-F44 Natural gas underreacts to realised weather

`AF-1af5d950de384886` · sign **+** · informational

**Mechanism.** Realised heating and cooling degree days above normal raise gas burn and draw storage. The next storage reports confirm it, and prices adjust over the week as balance forecasts are revised.

**Counterparty.** Participants slow to translate weather into storage balances.

**Why it should persist.** Weather is exogenous; balance models update weekly.

**Kill condition.** Full adjustment by the time degree-day data are published.

**Tail exposure.** Moderate; weather forecasts (not used here) may already be priced.

**Data.** NOAA CPC weekly degree days minus normal (public).

**Near existing work.** B1-F34 (storage surprises) shares the gas instrument.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_NG1 | series_ts | transform=level | lookback [1, 2, 4]; max_age_days [5, 8, 12]; threshold [0.0, 10.0, 20.0, 40.0] | hdd_anomaly |

## B1-F45 Long liquidation before first notice day

`AF-b72bfb7726a3ebdd` · sign **-** · flow

**Mechanism.** Speculative longs in physically delivered contracts must exit before first notice day to avoid delivery. Their selling cheapens the front contract against the next one in the sessions before notice, and the spread recovers once they are out.

**Counterparty.** Speculative longs who cannot take delivery.

**Why it should persist.** Delivery mechanics are contractual.

**Kill condition.** No pre-notice cheapening forward.

**Tail exposure.** Short front spreads before notice; a delivery squeeze is the loss case.

**Data.** First notice days by contract (record source); front-minus-second spreads (chat 03).

**Near existing work.** B1-F32 (index roll) acts on the same spreads on different days; their windows may overlap in some contracts, which the critic should review.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_M1M2_8+U_M1M2_4 | scheduled_window | anchor=record:first_notice_dates, instruments=all | entry_sessions [1, 2, 3, 5, 7]; exit_offset [0, 1]; reversal_sessions [0, 2, 4] | first_notice_dates |

## B1-F46 Lunar New Year lull in industrial metals

`AF-983b28b5231f3b46` · sign **-** · flow

**Mechanism.** Chinese fabricators shut for the Lunar New Year and destock before it, so metal demand falls in the weeks before the holiday; restocking afterwards lifts prices.

**Counterparty.** Fabricators whose purchases follow the production calendar.

**Why it should persist.** The holiday is fixed by the calendar; China's share of metal demand is large.

**Kill condition.** No pre-holiday weakness forward.

**Tail exposure.** Short copper a few weeks a year, then long through the reversal leg.

**Data.** Lunar New Year dates (record source).

**Near existing work.** B1-F39 uses the same calendar for gold with the opposite sign (festival buying). Different instruments; flag the pair.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_BASEMET2 | scheduled_window | anchor=record:lunar_new_year_dates, instruments=all | entry_sessions [5, 10, 15, 20]; exit_offset [0, 5]; reversal_sessions [0, 5, 10, 15] | lunar_new_year_dates |

## B1-F47 A weaker real makes Brazilian producers sell softs

`AF-f203207fe3e3b703` · sign **+** · structural

**Mechanism.** Brazil dominates coffee and sugar exports. When the real weakens, producers' local-currency revenue per dollar rises, so they sell and hedge more forward production, pushing dollar futures prices down over the following weeks.

**Counterparty.** Brazilian producers who hedge in response to local-currency prices.

**Why it should persist.** Producers' decisions are in local currency; Brazil's market share is structural.

**Kill condition.** The BRL-softs link breaks forward.

**Tail exposure.** Short softs after BRL weakness; a weather shock is the loss case.

**Data.** PTAX fixing (public), inverted so that a rise is a stronger real; a stronger real predicts higher softs, so the sign is plus.

**Near existing work.** None.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_SOFTSBR2 | series_ts | transform=change | lookback [5, 10, 21, 42, 63]; max_age_days [4]; threshold [0.0, 0.01, 0.02, 0.04] | brl_usd |

## B1-F48 El Nino supply shocks in tropical softs

`AF-39c2433281d219bd` · sign **+** · informational

**Mechanism.** El Nino conditions reduce yields of sugar, cocoa, coffee, palm and Australian wheat with a lag of months. Markets price the supply loss gradually as crop estimates are revised.

**Counterparty.** Participants who wait for crop estimates rather than climate indices.

**Why it should persist.** Climate teleconnections are physical; crop estimates lag.

**Kill condition.** No relation between ONI and subsequent soft prices forward.

**Tail exposure.** Long softs in El Nino years; demand shocks are the loss case.

**Data.** NOAA ONI first releases (public; revisions need vintages).

**Near existing work.** None.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_ENSO5 | series_ts | transform=level | lookback [1, 2, 3]; max_age_days [45, 75]; threshold [0.5, 1.0, 1.5] | oni_index |

## B1-F49 Feed substitution keeps wheat and corn together

`AF-a0fa809a3176c046` · sign **-** · structural

**Mechanism.** Wheat and corn substitute in animal feed. When wheat is unusually expensive relative to corn, feeders switch to corn, lowering wheat demand and raising corn demand, so the ratio reverts over months.

**Counterparty.** Feed buyers whose substitution responds with a lag.

**Why it should persist.** Substitution economics are physical.

**Kill condition.** The ratio trends without reverting forward (quality or policy shifts).

**Tail exposure.** Short wheat / long corn when wheat is dear (often supply shocks such as export bans).

**Data.** Wheat and corn settlements (licensed). Legs value-weighted 1:1.

**Near existing work.** Same reversion shape as B1-F40 in another market; different mechanism.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_WHEATCORN2 | spread_ts | driver=wheat_corn_ratio, transform=zscore, legs ZW:1.0, ZC:-1.0 | lookback [63, 126, 252, 504]; max_age_days [4]; threshold [1.0, 1.5, 2.0, 2.5] | wheat_corn_ratio |

## B1-F50 Copper weak into China's quarter-end credit tightening

`AF-89a0d24ec465064d` · sign **-** · structural

**Mechanism.** Chinese banks face quarter-end loan-to-deposit and liquidity checks; trade-finance credit used to fund copper imports and inventory tightens in the last weeks of each quarter, forcing financing-driven copper sales. Prices weaken into the quarter end and recover after.

**Counterparty.** Importers who use copper as collateral for financing and must sell when credit is withdrawn.

**Why it should persist.** Regulatory snapshot dates; the size of commodity financing is uncertain (UNVERIFIED: the channel's size today).

**Kill condition.** No quarter-end weakness forward, or commodity financing is curtailed.

**Tail exposure.** Short copper a few sessions a quarter.

**Data.** Calendar only (quarter_end_last_session).

**Near existing work.** Same anchor as B1-F02 and B1-F31 in another market.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_BASEMET2 | scheduled_window | anchor=quarter_end_last_session, instruments=all | entry_sessions [2, 5, 10, 15]; exit_offset [0, 1, 2]; reversal_sessions [0, 5, 10] | calendar_only |

## Data sources

| id | what | frequency | availability | licence | engine reads it today |
|---|---|---|---|---|---|
| brl_usd | BRL per USD fixing (PTAX), inverted to USD per BRL | daily | daily_lag | public | no |
| calendar_only | none (rule anchor only); placeholder so a calendar-only hypothesis names its price data | daily | daily_lag | unknown | no |
| cb_gold_holdings | sum of official gold holdings reported to the IMF (IFS), tonnes | monthly | release_dates | public | no |
| cb_policy_rate | central bank policy-rate decisions per country (rate and decision time) | irregular | release_dates | public | no |
| commodity_spread_calendar | index-roll windows (S&P GSCI 5th-9th business days, BCOM 6th-10th) by version, from methodology documents | irregular | release_dates | public | no |
| cot_disagg | CFTC Disaggregated COT, managed-money and producer/merchant net positions by contract as a share of open interest (first release) | weekly | release_dates | public | no |
| cot_tff | CFTC Traders in Financial Futures, leveraged-fund net position by contract as a share of open interest (first release) | weekly | release_dates | public | no |
| cpi_yoy | headline CPI, year-on-year, first release per country, with release dates | monthly | release_dates | public | no |
| crack_margin | 3-2-1 crack spread (2 RB + 1 HO - 3 CL, per barrel) from settlements | daily | daily_lag | licensed | no |
| crush_margin | board crush margin (meal and oil value minus beans, per bushel) from settlements | daily | daily_lag | licensed | no |
| dividend_calendar | scheduled aggregate dividend payments to foreign holders per market (declared amounts and payment dates), scaled by market cap | irregular | release_dates | unknown | no |
| dm_auction_dates | Bund, Gilt and JGB auction dates from the DMOs' published calendars (Finanzagentur, UK DMO, MoF Japan) | irregular | release_dates | public | no |
| eia_storage | EIA weekly crude oil (WPSR) and natural gas (WNGSR) storage change minus its 5-year same-week average | weekly | release_dates | public | no |
| em_auction_dates | local-currency government bond auction dates (MX, ZA, PL, KR) from DMO calendars | irregular | release_dates | public | no |
| eq_bond_qtd | quarter-to-date return of a domestic equity index minus a domestic long-bond index (US, UK) | daily | daily_lag | unknown | no |
| eq_index_ret | daily close of a broad US equity index (for its own past returns). Declared substitution, approved in principle by the master (2026-12-22), applied only once chat 03's panel has an equity domain: the S&P 500 e-mini (ES) front-contract same-contract cumulative return, a futures excess return in place of the cash index (the right quantity for a futures strategy; the mechanism is unchanged) | daily | daily_lag | unknown | no |
| eq_us_vs_world_mtd | month-to-date total return of a US equity index minus a non-US developed index, in USD (index levels) | daily | daily_lag | unknown | no |
| exchange_stocks | COMEX registered warehouse stocks (copper, silver, gold) and LME on-warrant aluminium stocks | daily | daily_lag | unknown | no |
| first_notice_dates | first notice days of physically delivered front contracts (CL, NG, HO, ZC, ZS, ZW, HG, CO cash-settled excluded) | irregular | release_dates | public | no |
| fiscal_balance | central-government 12-month rolling primary balance as a share of GDP, first release (MX, ZA) | monthly | release_dates | public | no |
| fomc_2y_change | change of the 2-year Treasury yield from the close before to the close of each FOMC statement day, dated on the statement day | irregular | release_dates | public | no |
| foreign_bond_holdings | foreign holdings of local-currency government bonds, published by finance ministries or central banks (BR, MX, CO, ID, ZA, PL, HU, TH) | weekly | release_dates | public | no |
| foreign_equity_netbuy | daily net purchases of listed equities by foreign investors (KRX, TWSE, NSDL/India, IDX, PSE, SET) | daily | daily_lag | public | no |
| fx_exporter_basket | equal-weight USD value of AUD, CAD, NOK, NZD, CLP, ZAR (daily fixings) | daily | daily_lag | public | no |
| fx_reserves | official FX reserves per country, valuation-adjusted point-in-time with the currency shares as published (IMF COFER or the central bank) before each observation, never shares estimated over the full sample | monthly | release_dates | public | no |
| gold_etf_holdings | tonnes of gold held by the largest physically backed gold ETFs, as published by their sponsors | daily | daily_lag | unknown | no |
| gold_festival_dates | dates of Akshaya Tritiya, Dhanteras (Diwali) and Lunar New Year | irregular | release_dates | public | no |
| gold_silver_ratio | log ratio of gold to silver settlement prices | daily | daily_lag | licensed | no |
| harvest_active | indicator built from USDA Crop Progress, +1 while 10% to 90% of a crop is harvested, else 0 | weekly | release_dates | public | no |
| hdd_anomaly | US population-weighted heating plus cooling degree days of the past week minus their 30-year normal | weekly | release_dates | public | no |
| index_inclusion_dates | announced effective dates of government-bond index inclusion or weight-step changes (JPM GBI-EM, FTSE WGBI, Bloomberg) per country | irregular | release_dates | unknown | no |
| lunar_new_year_dates | dates of the Chinese Lunar New Year holiday start | irregular | release_dates | public | no |
| mba_refi | MBA weekly refinance application index (first release) | weekly | release_dates | unknown | no |
| oni_index | NOAA Oceanic Nino Index (3-month running SST anomaly), first release | monthly | release_dates | public | no |
| opec_dates | scheduled OPEC and OPEC+ ministerial meeting dates | irregular | release_dates | public | no |
| pension_contribution_dates | statutory dates on which mandatory pension contributions reach fund managers (CL AFP, MX Afores, CO AFP) | irregular | release_dates | public | no |
| purchase_ops_dates | pre-announced central bank bond purchase operation dates (BoJ monthly schedule; Fed POMO schedules where they existed) | irregular | release_dates | public | no |
| rate_diff_2y | 2-year government yield of each country minus the 2-year US Treasury yield (daily closes) | daily | daily_lag | unknown | no |
| rating_actions | sovereign foreign-currency rating actions (downgrades, outlook cuts) by the three main agencies, with announcement time. Event rule (master, 2026-12-22; pinned by hash in columns.EVENT_RULES): chat 03 serves all rating actions with a signed direction, and B1-F03 uses only those with direction -1, entered with a constant +1 | irregular | release_dates | unknown | no |
| rvp_transition_dates | dates on which the RBOB futures contract switches to summer-grade (low RVP) specification | irregular | release_dates | public | no |
| tips10_yield | 10-year TIPS real yield (H.15) | daily | daily_lag | public | no |
| tot_index | country export-weighted commodity price index built from public commodity prices and fixed lagged export weights (no revisions; weights from the year before) | daily | daily_lag | unknown | no |
| ust10_yield | 10-year US Treasury constant-maturity yield (H.15) | daily | daily_lag | public | no |
| ust_announcements | release dates of US CPI, employment report and FOMC statements | irregular | release_dates | public | no |
| ust_auction_dates | US Treasury coupon auction dates (2y-30y), from the tentative and announced schedules | irregular | release_dates | public | no |
| ust_coupon_sizes | total announced nominal coupon issuance per refunding quarter (2y-30y), as announced | quarterly | release_dates | public | no |
| ust_ret_since_foreign_close | return of the 10-year Treasury future from the previous foreign session close to the current US close | daily | daily_lag | licensed | no |
| wasde_dates | USDA WASDE release dates | irregular | release_dates | public | no |
| wheat_corn_ratio | log ratio of wheat to corn front settlement prices | daily | daily_lag | licensed | no |
