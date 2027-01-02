# Batch 03: family cards (generated)

Generated from `manhattan/families/batch_03.yaml` by `python -m manhattan.families.census ... --write`. Edit the YAML, never this file.

**Channel: adaptive.** Written by a Claude session outside the isolated blind environment, without access to any outcome. Every family here carries **zero evidential weight on reserve history** (PROTOCOL_v3.1 section 5.3); its forward record after its own freeze carries weight. Nothing is frozen.

## B3-F121 Month-start investment inflows bid bonds

`AF-fdd1858039b17101` · sign **+** · flow

**Mechanism.** Salaries, pension contributions and coupon cash reach investors at the turn of the month, and balanced and bond funds invest new money in their first sessions. Bond futures richen in the first sessions of the month.

**Counterparty.** Investors who invest new cash on a calendar regardless of price.

**Why it should persist.** Payroll and contribution calendars are institutional.

**Kill condition.** No turn-of-month richening forward.

**Tail exposure.** Long duration a few sessions a month.

**Data.** Calendar only (rule anchor month_first_session); Norgate settlements.

**Near existing work.** B1-F16 (month-end index extension) is the sessions before the turn; the windows can overlap and should be reviewed together.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_UST4+U_UST2 | scheduled_window | anchor=month_first_session, instruments=all | ladder: entry_sessions [0, 1, 2, 3, 4, 5, 7, 10]; exit_offset [0, 1, 2, 3, 5]; reversal_sessions [0, 1, 2, 3, 5, 8] | calendar_only |
| dm_rates_daily | U_DMXUS3 | scheduled_window | anchor=month_first_session, instruments=all | ladder: entry_sessions [0, 1, 2, 3, 4, 5, 7, 10]; exit_offset [0, 1, 2, 3, 5]; reversal_sessions [0, 1, 2, 3, 5, 8] | calendar_only |

## B3-F122 Quarterly bond-futures roll pressure

`AF-23e2ec1cced7787e` · sign **-** · flow · parent B1-F32

**Mechanism.** Before each delivery month, holders of bond futures roll from the expiring contract to the next one in a short window. Long holders (asset managers, CTAs) dominate, so their selling of the front and buying of the next contract cheapens the front against the next contract during the roll.

**Counterparty.** Rolling longs who must move positions in the roll window and pay the calendar spread.

**Why it should persist.** Delivery mechanics fix the window; long-only holders are structural.

**Kill condition.** No calendar-spread pressure in roll windows forward.

**Tail exposure.** Short front-minus-next spreads a few sessions a quarter; a squeeze in the deliverable is the loss case.

**Data.** Calendar only (rule anchor bond_roll_month_end); front-minus-next spreads from Norgate contract data (chat 03).

**Near existing work.** Same mechanism as B1-F32 (index roll in commodities) for bond futures; parent B1-F32.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_BONDROLL3 | scheduled_window | anchor=bond_roll_month_end, instruments=all | ladder: entry_sessions [0, 1, 2, 3, 4, 5, 7, 10]; exit_offset [0, 1, 2, 3, 5]; reversal_sessions [0, 1, 2, 3, 5, 8] | calendar_only |
| dm_rates_daily | U_BUNDROLL2 | scheduled_window | anchor=bond_roll_month_end, instruments=all | ladder: entry_sessions [0, 1, 2, 3, 4, 5, 7, 10]; exit_offset [0, 1, 2, 3, 5]; reversal_sessions [0, 1, 2, 3, 5, 8] | calendar_only |

## B3-F123 Weekend jump-risk premium in energy

`AF-7d6b22b368d53078` · sign **+** · risk_premium

**Mechanism.** Energy markets are exposed to weekend news (OPEC meetings, attacks on infrastructure, sanctions) while closed. Holders who cannot trade over the weekend demand compensation, so energy futures earn a premium from Friday's close to Monday's.

**Counterparty.** Hedgers and risk managers who flatten before weekends.

**Why it should persist.** A compensation for bearing non-tradable weekend risk.

**Kill condition.** No positive Friday-to-Monday mean forward over a long record.

**Tail exposure.** Long energy over weekends; a weekend supply glut or OPEC price war is the stress loss.

**Data.** Calendar only (rule anchor week_last_session); Norgate settlements.

**Near existing work.** B1-F18 (announcement premium) is about scheduled events; this is calendar exposure.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_ENERGY4 | scheduled_window | anchor=week_last_session, instruments=all | ladder: entry_sessions [0, 1]; exit_offset [0, 1]; reversal_sessions [0] | calendar_only |

## B3-F124 Holiday-eve de-risking weighs on cyclical commodities

`AF-33c30fc2921732c9` · sign **-** · behavioural · parent B2-F78

**Mechanism.** Before market holidays risk managers cut exposure. Cyclical commodities, held as risk positions, are sold into the holiday eve and recover afterwards.

**Counterparty.** Risk-averse holders who pay to reduce exposure before illiquid periods.

**Why it should persist.** Risk limits applied to calendar exposure.

**Kill condition.** No pre-holiday weakness forward.

**Tail exposure.** Short crude and copper a session or two before holidays.

**Data.** Calendar only (rule anchor holiday_eve); Norgate settlements.

**Near existing work.** Same mechanism as B2-F78 (holiday-eve de-risking lifts bonds), seen in risky assets; parent B2-F78.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_RISK2 | scheduled_window | anchor=holiday_eve, instruments=all | ladder: entry_sessions [0, 1, 2]; exit_offset [0, 1, 2]; reversal_sessions [0, 1, 2] | calendar_only |

## B3-F125 Golden Week lull in Chinese metal buying

`AF-c57147aa57288a65` · sign **-** · flow · parent B1-F46

**Mechanism.** During China's May and October Golden Week holidays, Chinese physical buyers of gold and copper are absent and Shanghai is closed. Prices soften during the holiday and recover when buyers return.

**Counterparty.** Chinese physical buyers whose purchases stop for the holiday.

**Why it should persist.** Holiday calendars; China's share of physical demand.

**Kill condition.** No holiday weakness forward.

**Tail exposure.** Short gold and copper for about a week twice a year.

**Data.** Calendar only (rule anchor golden_week_start).

**Near existing work.** B1-F46 (Lunar New Year lull in metals) is the same mechanism on another holiday; B1-F39 (festival gold buying) the opposite flow before festivals.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| gold_daily | U_GOLDWK2 | scheduled_window | anchor=golden_week_start, instruments=all | ladder: entry_sessions [0, 1, 2, 3]; exit_offset [2, 3, 4, 5, 7]; reversal_sessions [0, 3, 5, 10] | calendar_only |

## B3-F126 Grilling-season retail features lift meat

`AF-f82100d4985d35e6` · sign **+** · flow

**Mechanism.** Retailers buy beef and pork weeks ahead of Memorial Day and July 4 features. Cash demand rises into those dates and nearby futures are supported.

**Counterparty.** Retailers buying for promotions on a calendar.

**Why it should persist.** Retail promotion calendars.

**Kill condition.** No pre-holiday strength forward.

**Tail exposure.** Long cattle and hogs a few weeks a year.

**Data.** Calendar only (rule anchors memorial_day_eve and june_end_last_session).

**Near existing work.** None.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_LE1 | scheduled_window | anchor=memorial_day_eve, instruments=all | ladder: entry_sessions [2, 5, 7, 10, 15, 20, 25, 30]; exit_offset [0, 1, 2, 5, 10]; reversal_sessions [0, 5, 10, 15, 20] | calendar_only |
| commodities_daily | U_HE1 | scheduled_window | anchor=june_end_last_session, instruments=all | ladder: entry_sessions [2, 5, 7, 10, 15, 20, 25, 30]; exit_offset [0, 1, 2, 5, 10]; reversal_sessions [0, 5, 10, 15, 20] | calendar_only |

## B3-F127 Weather premia decay in other crops

`AF-b664fee1936fc189` · sign **-** · risk_premium · parent B2-F102

**Mechanism.** Hedgers buy protection before a crop's critical weather period (Florida hurricane season for orange juice, the August pod-fill period for soybeans, winter-kill risk for wheat). When the period passes, the premium decays.

**Counterparty.** Hedgers buying weather protection.

**Why it should persist.** Compensation for weather risk.

**Kill condition.** No post-window decline forward.

**Tail exposure.** Short the crop around the end of its window; late damage is the stress loss.

**Data.** Calendar only (rule anchors november_end, august_end, march_end).

**Near existing work.** Same mechanism as B2-F102 (coffee frost, corn pollination) in other crops; parent B2-F102.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_OJ1 | scheduled_window | anchor=november_end_last_session, instruments=all | ladder: entry_sessions [2, 5, 7, 10, 15, 20, 25, 30]; exit_offset [0, 1, 2, 5, 10]; reversal_sessions [0, 5, 10, 15, 20] | calendar_only |
| commodities_daily | U_ZS1 | scheduled_window | anchor=august_end_last_session, instruments=all | ladder: entry_sessions [2, 5, 7, 10, 15, 20, 25, 30]; exit_offset [0, 1, 2, 5, 10]; reversal_sessions [0, 5, 10, 15, 20] | calendar_only |
| commodities_daily | U_ZW1 | scheduled_window | anchor=march_end_last_session, instruments=all | ladder: entry_sessions [2, 5, 7, 10, 15, 20, 25, 30]; exit_offset [0, 1, 2, 5, 10]; reversal_sessions [0, 5, 10, 15, 20] | calendar_only |

## B3-F128 Japanese bonus-season retail carry buying

`AF-b7ece81d3b36d0cb` · sign **+** · flow

**Mechanism.** Japanese households receive summer and winter bonuses around 10 June and 10 December and buy high-yielding foreign currencies through retail FX and investment trusts, supporting the Australian and New Zealand dollars.

**Counterparty.** Retail investors buying on a calendar.

**Why it should persist.** Bonus calendars.

**Kill condition.** No post-bonus support forward.

**Tail exposure.** Long AUD and NZD for a few weeks twice a year.

**Data.** Calendar only (rule anchor jp_bonus_10); H.10.

**Near existing work.** B1-F12 (Japanese fiscal year end) is a different Japanese calendar flow.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_AUDNZD2 | scheduled_window | anchor=jp_bonus_10, instruments=all | ladder: entry_sessions [0, 1, 2, 5]; exit_offset [5, 10, 15, 20, 30]; reversal_sessions [0, 5, 10] | calendar_only |

## B3-F129 Announcement premium in more markets

`AF-619518442cace05f` · sign **+** · risk_premium · parent B1-F18

**Mechanism.** Holding through a scheduled announcement exposes the holder to a jump that cannot be diversified; holders are paid a premium concentrated on announcement days. The same compensation should appear for the high-beta currencies and gold through FOMC days, Bunds through ECB days, Gilts through BoE days, Treasuries through refunding announcements and crude through the weekly EIA report.

**Counterparty.** Hedgers who reduce exposure before announcements.

**Why it should persist.** Compensation for jump risk.

**Kill condition.** No announcement-day premium forward.

**Tail exposure.** Long through releases; declare the stress loss.

**Data.** Meeting and release calendars (record sources, public).

**Near existing work.** Same mechanism as B1-F18 in other markets; parent B1-F18. B2-F111 covers natural gas.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_HIBETA5 | scheduled_window | anchor=record:ust_announcements, instruments=all | ladder: entry_sessions [0, 1, 2]; exit_offset [0, 1, 2]; reversal_sessions [0, 1, 2] | ust_announcements |
| gold_daily | U_GC1B | scheduled_window | anchor=record:ust_announcements, instruments=all | ladder: entry_sessions [0, 1, 2]; exit_offset [0, 1, 2]; reversal_sessions [0, 1, 2] | ust_announcements |
| dm_rates_daily | U_RX1 | scheduled_window | anchor=record:cb_meeting_dates, instruments=all | ladder: entry_sessions [0, 1, 2]; exit_offset [0, 1, 2]; reversal_sessions [0, 1, 2] | cb_meeting_dates |
| dm_rates_daily | U_GILT1 | scheduled_window | anchor=record:cb_meeting_dates, instruments=all | ladder: entry_sessions [0, 1, 2]; exit_offset [0, 1, 2]; reversal_sessions [0, 1, 2] | cb_meeting_dates |
| dm_rates_daily | U_UST2 | scheduled_window | anchor=record:ust_refunding_dates, instruments=all | ladder: entry_sessions [0, 1, 2]; exit_offset [0, 1, 2]; reversal_sessions [0, 1, 2] | ust_refunding_dates |
| commodities_daily | U_CL1 | scheduled_window | anchor=record:eia_wpsr_dates, instruments=all | ladder: entry_sessions [0, 1, 2]; exit_offset [0, 1, 2]; reversal_sessions [0, 1, 2] | eia_wpsr_dates |

## B3-F130 Copper signals growth before bond yields

`AF-f564e8f80a8f5c19` · sign **-** · informational

**Mechanism.** Copper prices respond quickly to global industrial demand. Bond investors update growth and inflation expectations more slowly, so a copper rally predicts rising yields (falling bond futures) over the following weeks, in the US and in China-exposed Australia.

**Counterparty.** Bond investors who wait for official activity data.

**Why it should persist.** Segmented attention across asset classes.

**Kill condition.** Treasury and ACGB futures absorb copper moves the same day forward, or copper stops reflecting global industrial demand (for example, if supply shocks dominate it).

**Tail exposure.** Short bonds after copper rallies; a flight to quality is the loss case.

**Data.** Norgate settlements (HG as the driver).

**Near existing work.** B2-F99 (China PMI leads metals) is about metals; this uses metals as the signal.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_SAFE_RATES2 | series_ts | transform=change | ladder: lookback [5, 10, 21, 42, 63, 84, 126]; max_age_days [4, 7]; threshold [0.0, 0.01, 0.02, 0.04, 0.06, 0.1] | norgate_cumret |
| dm_rates_daily | U_XM1 | series_ts | transform=change | ladder: lookback [5, 10, 21, 42, 63, 84, 126]; max_age_days [4, 7]; threshold [0.0, 0.01, 0.02, 0.04, 0.06, 0.1] | norgate_cumret |

## B3-F131 Equity risk appetite reaches industrial commodities late

`AF-2f8436b0394262b1` · sign **+** · informational

**Mechanism.** Equity index futures price global growth news first. Commodity participants and the physical market respond more slowly, so equity rallies lead industrial commodities over days.

**Counterparty.** Commodity specialists who weight their own market's information.

**Why it should persist.** Segmentation and limited attention.

**Kill condition.** Industrial commodities absorb equity moves the same day forward, or equity-commodity correlation becomes negative for structural reasons.

**Tail exposure.** Long commodities after equity rallies.

**Data.** Norgate settlements; the driver is the S&P 500 e-mini (ES).

**Near existing work.** B1-F14 (commodity currencies lead commodities) is another cross-market lead.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_INDCMD4 | series_ts | transform=change | ladder: lookback [1, 2, 3, 5, 10, 15, 21, 42]; max_age_days [3, 4, 6]; threshold [0.0, 0.005, 0.01, 0.02, 0.03, 0.05] | norgate_cumret |

## B3-F132 Silver follows gold

`AF-bc3760c2dfe96418` · sign **+** · informational

**Mechanism.** Monetary news moves gold first, the deeper market. Silver, priced partly as a high-beta precious metal by slower participants, follows over the next days.

**Counterparty.** Silver participants who react to gold with a lag.

**Why it should persist.** Liquidity differences between the two markets.

**Kill condition.** Silver moves with gold the same day with nothing left over the next days forward, or the silver market becomes as deep as gold's.

**Tail exposure.** Moderate.

**Data.** Norgate settlements.

**Near existing work.** B1-F40 (gold-silver ratio reverts) uses the pair's level, not the lead.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_SI1 | series_ts | transform=change | ladder: lookback [1, 2, 3, 5, 10, 15, 21, 42]; max_age_days [3, 4, 6]; threshold [0.0, 0.005, 0.01, 0.02, 0.03, 0.05] | norgate_cumret |

## B3-F133 The dollar as numeraire for gold and commodities

`AF-a20005e9af7912c4` · sign **-** · structural

**Mechanism.** Commodities are priced in dollars, so a stronger dollar raises their local-currency price for most consumers and lowers demand. Physical demand adjusts over weeks, so commodities fall after dollar rallies.

**Counterparty.** Non-US consumers whose purchases respond to local-currency prices.

**Why it should persist.** Dollar invoicing of commodities.

**Kill condition.** No lagged relation forward.

**Tail exposure.** Short commodities after dollar rallies; crises where both rise are the loss case.

**Data.** H.10 broad dollar index (public).

**Near existing work.** B1-F14 (exporter currencies lead) is related but uses six currencies and the opposite quote; the critic should decide whether this is one class.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| gold_daily | U_GOLDCMD5 | series_ts | transform=change | ladder: lookback [5, 10, 21, 42, 63, 84, 126]; max_age_days [4, 7]; threshold [0.0, 0.01, 0.02, 0.04, 0.06, 0.1] | h10_logfx |

## B3-F134 Yen strength signals risk-off for commodities

`AF-fa376a41dd19f4d3` · sign **-** · flow

**Mechanism.** The yen strengthens when leveraged carry positions unwind, which happens when global risk appetite falls. Cyclical commodities fall over the following days as the same deleveraging reaches them.

**Counterparty.** Leveraged investors unwinding across assets.

**Why it should persist.** The yen's funding-currency role.

**Kill condition.** Cyclical commodities absorb yen moves the same day forward, or the yen loses its funding-currency role (Japanese rates normalise).

**Tail exposure.** Short commodities after yen rallies.

**Data.** H.10 JPY (public).

**Near existing work.** B1-F25 (flight to quality) uses equities as the driver.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_RISKCMD5 | series_ts | transform=change | ladder: lookback [1, 2, 3, 5, 10, 15, 21, 42]; max_age_days [3, 4, 6]; threshold [0.0, 0.005, 0.01, 0.02, 0.03, 0.05] | h10_logfx |

## B3-F135 US front-end moves lead currencies

`AF-e291b317f263ea7a` · sign **+** · informational · parent B1-F11

**Mechanism.** A rise in US 2-year yields (a fall in the 2-year future) widens the rate differential in the dollar's favour. Currencies adjust to the new differential over weeks.

**Counterparty.** Slow-moving carry and real-money investors.

**Why it should persist.** Rebalancing frequencies of real money.

**Kill condition.** Currencies absorb 2-year futures moves the same day forward, or FX stops responding to rate differentials (for example, under capital controls).

**Tail exposure.** Moderate.

**Data.** Norgate TU settlements as driver; H.10 spot for the instruments.

**Near existing work.** Same mechanism as B1-F11 (differential changes lead FX), from futures instead of government curves; parent B1-F11.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_G10FX9+U_G10FX_CORE4 | series_ts | transform=change | ladder: lookback [1, 2, 3, 5, 10, 21, 42]; max_age_days [4, 6]; threshold [0.0, 0.0005, 0.001, 0.002, 0.004] | norgate_cumret |
| fx_daily | U_H10_ASIA7 | series_ts | transform=change | ladder: lookback [1, 2, 3, 5, 10, 21, 42]; max_age_days [4, 6]; threshold [0.0, 0.0005, 0.001, 0.002, 0.004] | norgate_cumret |

## B3-F136 Risk appetite reaches high-beta currencies late

`AF-6fc397e6d4966a8d` · sign **+** · flow

**Mechanism.** Equity rallies raise global risk appetite. Real-money and retail investors add high-beta currencies over the following days, so they follow equity futures with a lag.

**Counterparty.** Slow allocators to EM and commodity currencies.

**Why it should persist.** Allocation lags.

**Kill condition.** High-beta currencies absorb equity moves the same day forward, or their correlation with global equities breaks.

**Tail exposure.** Long high-beta currencies after equity rallies.

**Data.** Norgate ES settlements; H.10 spot.

**Near existing work.** B1-F25 (flight to quality) is the safe-haven side of the same driver with the opposite sign on different currencies. Not a mirror (different instruments); flag the pair.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_HIBETA5 | series_ts | transform=change | ladder: lookback [1, 2, 3, 5, 10, 15, 21, 42]; max_age_days [3, 4, 6]; threshold [0.0, 0.005, 0.01, 0.02, 0.03, 0.05] | norgate_cumret |

## B3-F137 Futures prices of exports drive commodity currencies

`AF-17e35d998c7989ce` · sign **+** · informational · parent B1-F05

**Mechanism.** A country's main export price (platinum and gold for South Africa, copper for Chile, crude for Norway and Canada, copper and gold for Australia) changes its terms of trade. The currency follows with a lag.

**Counterparty.** FX participants with limited attention to commodity markets.

**Why it should persist.** Limited attention across asset classes.

**Kill condition.** Each currency absorbs its export price the same day forward, or the named export's share of the country's exports falls below a third.

**Tail exposure.** Moderate.

**Data.** Norgate settlements of each country's main export (a declared mapping, not an export-weighted index); H.10 spot.

**Near existing work.** Same mechanism as B1-F05 with single futures in place of a constructed index; parent B1-F05.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_TOTFX5 | series_ts | transform=change | ladder: lookback [5, 10, 21, 42, 63, 84, 126]; max_age_days [4, 7]; threshold [0.0, 0.01, 0.02, 0.04, 0.06, 0.1] | norgate_cumret |

## B3-F138 Oil drives the krone against the krona

`AF-d6927615261efdc7` · sign **+** · informational

**Mechanism.** Norway exports oil and Sweden does not, while both trade mostly with Europe. Oil price changes move NOK against SEK; the cross adjusts over days.

**Counterparty.** FX participants slow to price oil into the Scandinavian cross.

**Why it should persist.** Structural differences in exports.

**Kill condition.** NOK-SEK absorbs Brent moves the same day forward, or Norway's petroleum fund rule decouples NOK from oil revenue.

**Tail exposure.** Spread trade.

**Data.** Norgate CO settlements; H.10 spot.

**Near existing work.** B3-F137 uses oil for NOK against the dollar; this isolates the cross. Flag the pair.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_NOKSEK2 | spread_ts | driver=norgate_cumret:CO, transform=change, legs NOK:1.0, SEK:-1.0 | ladder: lookback [5, 10, 21, 42, 63, 84, 126]; max_age_days [4, 7]; threshold [0.0, 0.01, 0.02, 0.04, 0.06, 0.1] | norgate_cumret |

## B3-F139 Oil against copper drives CAD against AUD

`AF-e2c2efb68cb9da10` · sign **+** · informational

**Mechanism.** Canada exports energy and Australia metals. When oil outperforms copper, Canada's terms of trade improve relative to Australia's and CAD strengthens against AUD over days.

**Counterparty.** FX participants slow to price relative terms of trade.

**Why it should persist.** Export structures.

**Kill condition.** CAD-AUD absorbs the oil-copper differential the same day forward, or the countries' export mixes converge.

**Tail exposure.** Spread trade.

**Data.** Norgate CL and HG settlements (the driver is log CL minus log HG); H.10 spot.

**Near existing work.** B3-F137 and B3-F138 are related; flag together.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_CADAUD2 | spread_ts | driver=norgate_cumret:CL_minus_HG, transform=change, legs CAD:1.0, AUD:-1.0 | ladder: lookback [5, 10, 21, 42, 63, 84, 126]; max_age_days [4, 7]; threshold [0.0, 0.01, 0.02, 0.04, 0.06, 0.1] | norgate_cumret |

## B3-F140 Equity sell-offs steepen the Treasury curve

`AF-ee138d1d7de2b475` · sign **-** · informational

**Mechanism.** After equity sell-offs, markets price policy easing; the front end rallies more than the long end, which also carries rising term premia. The curve steepens over days as easing is priced in steps.

**Counterparty.** Investors who reprice the policy path gradually.

**Why it should persist.** Gradual learning about the reaction function.

**Kill condition.** No steepening after sell-offs forward.

**Tail exposure.** Steepener after sell-offs, flattener after rallies.

**Data.** Norgate ES settlements; TU and TY legs.

**Near existing work.** B1-F25 (flight to quality) is outright duration; B1-F21 (policy surprises) uses FOMC days.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_UST4 | spread_ts | driver=norgate_cumret:ES, transform=change, legs TU:4.0, TY:-1.0 | ladder: lookback [1, 2, 3, 5, 10, 15, 21, 42]; max_age_days [3, 4, 6]; threshold [0.0, 0.005, 0.01, 0.02, 0.03, 0.05] | norgate_cumret |

## B3-F141 Policy-path repricing feeds through the curve

`AF-d90366423abfc5ca` · sign **+** · informational · parent B1-F21

**Mechanism.** When fed funds futures price more cuts, the 2-year sector follows quickly but the 10-year sector lags. The curve steepens over the following days.

**Counterparty.** Long-end investors who wait for confirmation of a new policy path.

**Why it should persist.** Gradual learning.

**Kill condition.** The curve absorbs fed funds futures repricing the same day forward, or the long end stops reacting to the expected policy path.

**Tail exposure.** Steepener after dovish repricing.

**Data.** Norgate fed funds futures (ZQ, second contract) as driver; a price rise means more cuts.

**Near existing work.** Same mechanism as B1-F21 (follow-through after FOMC surprises) on any day; parent B1-F21.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_UST4 | spread_ts | driver=norgate_cumret:ZQ2, transform=change, legs TU:4.0, TY:-1.0 | ladder: lookback [1, 2, 3, 5, 10, 21]; max_age_days [4, 6]; threshold [0.0, 0.0002, 0.0005, 0.001, 0.002] | norgate_cumret |

## B3-F142 Oil prices reprice Canadian bonds

`AF-d403f436141386c3` · sign **-** · informational · parent B2-F76

**Mechanism.** Canada's inflation and terms of trade rise with oil, raising the expected Bank of Canada path. Canadian bond futures fall over days after oil rallies.

**Counterparty.** Investors who reprice the policy path gradually.

**Why it should persist.** Gradual learning; Canada's oil exposure.

**Kill condition.** Canadian bond futures absorb oil moves the same day forward, or the Bank of Canada stops responding to energy-driven inflation.

**Tail exposure.** Short CGB after oil rallies.

**Data.** Norgate CL and CGB settlements.

**Near existing work.** Same mechanism as B2-F76 (oil reprices the US and EM front ends) in Canada; parent B2-F76.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_CGB1 | series_ts | transform=change | ladder: lookback [5, 10, 21, 42, 63, 84, 126]; max_age_days [4, 7]; threshold [0.0, 0.01, 0.02, 0.04, 0.06, 0.1] | norgate_cumret |

## B3-F143 Weak currencies cheapen developed-market bonds

`AF-7f288b2a847c5597` · sign **+** · informational · parent B2-F86

**Mechanism.** A weaker currency raises import prices and inflation in open economies (UK, Australia). Central banks lean against it; bond futures fall over weeks after depreciation.

**Counterparty.** Investors who wait for inflation data to confirm pass-through.

**Why it should persist.** Pass-through takes months.

**Kill condition.** No lagged relation forward.

**Tail exposure.** Short bonds after depreciation.

**Data.** H.10 GBP and AUD; Norgate Gilt and ACGB settlements.

**Near existing work.** Same mechanism as B2-F86 (EM currency weakness feeds front ends) in developed markets; parent B2-F86.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_GILT1 | series_ts | transform=change | ladder: lookback [5, 10, 21, 42, 63, 84, 126]; max_age_days [4, 7]; threshold [0.0, 0.01, 0.02, 0.04, 0.06, 0.1] | h10_logfx |
| dm_rates_daily | U_XM1 | series_ts | transform=change | ladder: lookback [5, 10, 21, 42, 63, 84, 126]; max_age_days [4, 7]; threshold [0.0, 0.01, 0.02, 0.04, 0.06, 0.1] | h10_logfx |

## B3-F144 Euro-area sovereign stress bids the franc and Bunds

`AF-a15f7cf2dbb232e9` · sign **+** · flow

**Mechanism.** When Italian bonds cheapen against Bunds, euro-area investors seek safety in Bunds, Schatz and the Swiss franc. The flight continues over days as mandates rebalance.

**Counterparty.** Euro-area investors whose de-risking is slowed by governance.

**Why it should persist.** Recurring fragmentation episodes.

**Kill condition.** Bunds, Schatz and the franc do not keep rising after BTP-Bund widening forward, or a permanent euro-area safe asset removes the flight to Bunds.

**Tail exposure.** Long Bunds and francs in stress; ECB intervention reverses it.

**Data.** Norgate BTP and RX settlements (driver: log RX minus log BTP; a rise is stress); H.10 CHF.

**Near existing work.** B3-F145 (backstop) trades the BTP-Bund spread itself the other way: long BTP when it is cheap. That is a different horizon and instrument. Flag the pair for mirror review.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_CHF1 | series_ts | transform=change | ladder: lookback [1, 2, 3, 5, 10, 15, 21, 42]; max_age_days [3, 4, 6]; threshold [0.0, 0.005, 0.01, 0.02, 0.03, 0.05] | norgate_cumret |
| dm_rates_daily | U_EUSTRESS2 | series_ts | transform=change | ladder: lookback [1, 2, 3, 5, 10, 15, 21, 42]; max_age_days [3, 4, 6]; threshold [0.0, 0.005, 0.01, 0.02, 0.03, 0.05] | norgate_cumret |

## B3-F145 The official backstop caps BTP-Bund spreads

`AF-28c425b79bed634d` · sign **+** · structural

**Mechanism.** Since 2012 the ECB has signalled that it will act against unwarranted spread widening (OMT, then TPI). Wide BTP-Bund spreads therefore revert as investors anticipate the backstop.

**Counterparty.** Investors who sell periphery bonds in stress and are later outbid by the official sector.

**Why it should persist.** The institutional backstop; it can be withdrawn, which is the kill condition.

**Kill condition.** The backstop is withdrawn or the spread trends wider forward.

**Tail exposure.** Long BTP / short Bund when the spread is wide; a sovereign crisis is the stress loss.

**Data.** Norgate BTP and RX settlements; the driver is the z-score of log RX minus log BTP.

**Near existing work.** B3-F144 (stress bids havens) on the same driver; B2-F80 (US-Bund convergence).

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_BTPRX2 | spread_ts | driver=norgate_cumret:RX_minus_BTP, transform=zscore, legs BTP:1.0, RX:-1.0 | ladder: lookback [21, 42, 63, 126, 189, 252, 378, 504]; max_age_days [3, 4, 6]; threshold [0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 2.5] | norgate_cumret |

## B3-F146 More developed-market 10-year spreads converge

`AF-25c8bf47fa4c57b5` · sign **+** · structural · parent B2-F80

**Mechanism.** Global bond investors arbitrage 10-year spreads between developed markets (Bund-Gilt, Canada-US, Australia-US) when they move far from their range. The spreads revert over weeks.

**Counterparty.** Home-biased domestic investors whose flows dislocate spreads temporarily.

**Why it should persist.** Home bias and hedging costs limit arbitrage.

**Kill condition.** Spreads trend (policy divergence) forward.

**Tail exposure.** Relative-value positions; diverging policy cycles are the loss case.

**Data.** Norgate settlements (drivers: log price ratios of the two futures, z-scored; a high value means the first leg is rich).

**Near existing work.** Same mechanism as B2-F80 (US-Bund convergence) on other pairs; parent B2-F80.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_RXG2 | spread_ts | driver=norgate_cumret:RX_minus_G, transform=zscore, legs RX:-1.0, G:1.0 | ladder: lookback [21, 42, 63, 126, 189, 252, 378, 504]; max_age_days [3, 4, 6]; threshold [0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 2.5] | norgate_cumret |
| dm_rates_daily | U_CGBTY2 | spread_ts | driver=norgate_cumret:CGB_minus_TY, transform=zscore, legs CGB:-1.0, TY:1.0 | ladder: lookback [21, 42, 63, 126, 189, 252, 378, 504]; max_age_days [3, 4, 6]; threshold [0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 2.5] | norgate_cumret |
| dm_rates_daily | U_XMTY2 | spread_ts | driver=norgate_cumret:XM_minus_TY, transform=zscore, legs XM:-1.0, TY:1.0 | ladder: lookback [21, 42, 63, 126, 189, 252, 378, 504]; max_age_days [3, 4, 6]; threshold [0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 2.5] | norgate_cumret |

## B3-F147 Brent-WTI location spread reverts

`AF-d92e39f15edf8844` · sign **-** · structural

**Mechanism.** WTI and Brent are linked by pipelines and tankers. When the spread moves beyond transport costs, exporters and shippers arbitrage it, and the spread reverts over weeks.

**Counterparty.** Flows that dislocate one location (refinery outages, pipeline constraints) and pay arbitrageurs.

**Why it should persist.** Physical arbitrage bounds.

**Kill condition.** The spread trends without reverting forward (new infrastructure).

**Tail exposure.** Spread trade; long-lived infrastructure constraints are the loss case.

**Data.** Norgate CL and CO settlements (driver: log CL minus log CO, z-scored).

**Near existing work.** B2-F104 uses Cushing stocks for the same spread.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_CRUDE2 | spread_ts | driver=norgate_cumret:CL_minus_CO, transform=zscore, legs CL:1.0, CO:-1.0 | ladder: lookback [21, 42, 63, 126, 189, 252, 378, 504]; max_age_days [3, 4, 6]; threshold [0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 2.5] | norgate_cumret |

## B3-F148 Kansas-Chicago wheat quality spread reverts

`AF-c3e11f0b32ae75ba` · sign **-** · structural

**Mechanism.** Hard red winter (Kansas) and soft red winter (Chicago) wheat substitute partly in milling and feeding. When the spread moves far from its norm, mills and feeders switch, and the spread reverts.

**Counterparty.** Users whose substitution responds with a lag.

**Why it should persist.** Substitution economics.

**Kill condition.** The KE-ZW spread trends without reverting forward, or the two contracts' deliverable grades diverge so substitution stops.

**Tail exposure.** Spread trade; regional droughts are the loss case.

**Data.** Norgate KE and ZW settlements.

**Near existing work.** B1-F49 (wheat-corn) is the same substitution logic across grains.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_KEZW2 | spread_ts | driver=norgate_cumret:KE_minus_ZW, transform=zscore, legs KE:1.0, ZW:-1.0 | ladder: lookback [21, 42, 63, 126, 189, 252, 378, 504]; max_age_days [3, 4, 6]; threshold [0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 2.5] | norgate_cumret |

## B3-F149 Cattle feeding margins revert

`AF-629f97d92139216b` · sign **-** · structural · parent B1-F35

**Mechanism.** Feedlots buy feeder cattle and corn and sell fat cattle. When the feeding margin is high, feedlots bid up feeder cattle and place more cattle, compressing the margin; when it is low they place fewer.

**Counterparty.** Feedlots whose placements respond to margins with a lag.

**Why it should persist.** Processing economics, as in B1-F35.

**Kill condition.** Feeding margins trend without reverting forward, or feedlot capacity becomes fixed (for example, through herd-size limits).

**Tail exposure.** Three-leg spread; disease and drought shocks are the loss case.

**Data.** Norgate LE, GF and ZC settlements (margin per head with fixed conversion weights, UNVERIFIED for chat 03).

**Near existing work.** Same mechanism as B1-F35 (processing margins) in cattle; parent B1-F35.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_CATTLEFEED3 | spread_ts | driver=norgate_cumret:cattle_feeding_margin, transform=zscore, legs LE:1.0, GF:-0.6, ZC:-0.4 | ladder: lookback [21, 42, 63, 126, 189, 252, 378, 504]; max_age_days [3, 4, 6]; threshold [0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 2.5] | norgate_cumret |

## B3-F150 Soybean oil and heating oil substitute in biodiesel

`AF-9f6588f2b21a0a7b` · sign **-** · structural

**Mechanism.** Soybean oil is a biodiesel feedstock that substitutes for diesel. When soybean oil is expensive relative to heating oil, blending margins fall and feedstock demand drops, so the ratio reverts.

**Counterparty.** Biodiesel blenders whose demand responds with a lag.

**Why it should persist.** Substitution economics; mandates can change it.

**Kill condition.** No reversion forward, or mandates decouple the pair.

**Tail exposure.** Spread trade; policy changes (RVO, tax credits) are the loss case.

**Data.** Norgate ZL and HO settlements.

**Near existing work.** B3-F160 (crude pulls biofuel feedstocks) uses crude as an outright driver.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_ZLHO2 | spread_ts | driver=norgate_cumret:ZL_minus_HO, transform=zscore, legs ZL:1.0, HO:-1.0 | ladder: lookback [21, 42, 63, 126, 189, 252, 378, 504]; max_age_days [3, 4, 6]; threshold [0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 2.5] | norgate_cumret |

## B3-F151 Natural gas and crude bounded by fuel switching

`AF-efec1b80bfa28a27` · sign **-** · structural

**Mechanism.** Industry and power generation switch between gas and oil products at the margin. When gas is very cheap or dear relative to crude on an energy-equivalent basis, switching moves demand and the ratio reverts over months.

**Counterparty.** Fuel users whose switching capacity responds with a lag.

**Why it should persist.** Physical substitution, though limited in the US.

**Kill condition.** The ratio trends (shale gas, LNG exports) without reverting forward.

**Tail exposure.** Spread trade; structural shifts are the loss case.

**Data.** Norgate NG and CL settlements.

**Near existing work.** None.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_NGCL2 | spread_ts | driver=norgate_cumret:NG_minus_CL, transform=zscore, legs NG:1.0, CL:-1.0 | ladder: lookback [21, 42, 63, 126, 189, 252, 378, 504]; max_age_days [3, 4, 6]; threshold [0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 2.5] | norgate_cumret |

## B3-F152 Copper and aluminium substitute in wiring

`AF-c52fc233e16b3c84` · sign **-** · structural

**Mechanism.** Aluminium replaces copper in cables and heat exchangers when copper is dear relative to aluminium, and back. The ratio reverts over months.

**Counterparty.** Manufacturers whose substitution responds with a lag.

**Why it should persist.** Engineering substitution.

**Kill condition.** The copper-aluminium ratio trends without reverting forward, or engineering standards lock in one metal.

**Tail exposure.** Spread trade; supply shocks in one metal.

**Data.** Norgate HG and ALI settlements.

**Near existing work.** Same reversion shape as B2-F110 (palladium-platinum).

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_HGALI2 | spread_ts | driver=norgate_cumret:HG_minus_ALI, transform=zscore, legs HG:1.0, ALI:-1.0 | ladder: lookback [21, 42, 63, 126, 189, 252, 378, 504]; max_age_days [3, 4, 6]; threshold [0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 2.5] | norgate_cumret |

## B3-F153 The soybean-corn ratio drives acreage

`AF-c51a3539f57bedd9` · sign **-** · structural

**Mechanism.** When soybeans are dear relative to corn before planting, farmers plant more soybeans and less corn, and the ratio falls with the next crop (a cobweb). The ratio reverts over the following season.

**Counterparty.** Farmers whose acreage responds to relative prices.

**Why it should persist.** Acreage decisions are annual and respond to prices.

**Kill condition.** The soybean-corn ratio does not revert across crop years forward, or farmers lose the flexibility to switch acreage.

**Tail exposure.** Spread trade; weather dominates in any one year.

**Data.** Norgate ZS and ZC settlements (new-crop contracts preferred; chat 03).

**Near existing work.** None.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_ZSZC2 | spread_ts | driver=norgate_cumret:ZS_minus_ZC, transform=zscore, legs ZS:1.0, ZC:-1.0 | ladder: lookback [21, 42, 63, 126, 189, 252, 378, 504]; max_age_days [3, 4, 6]; threshold [0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 2.5] | norgate_cumret |

## B3-F154 Arabica and robusta substitute in blends

`AF-af258ae370c481ca` · sign **-** · structural

**Mechanism.** Roasters change the share of robusta in blends when arabica is dear relative to robusta. The arbitrage spread reverts over months.

**Counterparty.** Roasters whose blend changes respond with a lag.

**Why it should persist.** Blending economics.

**Kill condition.** The arabica-robusta spread trends without reverting forward, or roasters fix blend ratios by brand regardless of price.

**Tail exposure.** Spread trade; Brazilian or Vietnamese crop shocks are the loss case.

**Data.** Norgate KC and RC (London robusta) settlements, converted to common units (UNVERIFIED for chat 03).

**Near existing work.** None.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_KCRC2 | spread_ts | driver=norgate_cumret:KC_minus_RC, transform=zscore, legs KC:1.0, RC:-1.0 | ladder: lookback [21, 42, 63, 126, 189, 252, 378, 504]; max_age_days [3, 4, 6]; threshold [0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 2.5] | norgate_cumret |

## B3-F155 London-New York cocoa arbitrage

`AF-3ac972a85a2d29a1` · sign **-** · structural

**Mechanism.** Cocoa trades in London (GBP) and New York (USD) on slightly different deliverable grades. When the USD-adjusted spread moves beyond shipping and grade costs, warehouse arbitrage brings it back.

**Counterparty.** Flows that dislocate one venue.

**Why it should persist.** Physical arbitrage.

**Kill condition.** The USD-adjusted London-New York spread trends beyond shipping costs forward, or the two contracts' grades are decoupled.

**Tail exposure.** Spread trade.

**Data.** Norgate CC and LCC settlements; H.10 GBP for conversion.

**Near existing work.** None.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_CCLCC2 | spread_ts | driver=norgate_cumret:CC_minus_LCC_usd, transform=zscore, legs CC:1.0, LCC:-1.0 | ladder: lookback [21, 42, 63, 126, 189, 252, 378, 504]; max_age_days [3, 4, 6]; threshold [0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 2.5] | h10_logfx, norgate_cumret |

## B3-F156 The white sugar premium reverts

`AF-9f48f0384af8d362` · sign **-** · structural · parent B1-F35

**Mechanism.** The white premium (refined sugar No. 5 minus raw No. 11) is the refining margin. Refiners raise runs when it is high and cut them when it is low, so the premium reverts.

**Counterparty.** Refiners whose runs respond with a lag.

**Why it should persist.** Processing economics.

**Kill condition.** The white premium trends without reverting forward, or refining capacity is fully used so runs cannot respond.

**Tail exposure.** Spread trade.

**Data.** Norgate LSU and SB settlements, in common units (UNVERIFIED for chat 03).

**Near existing work.** Same mechanism as B1-F35 (processing margins) in sugar; parent B1-F35.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_LSUSB2 | spread_ts | driver=norgate_cumret:LSU_minus_SB, transform=zscore, legs LSU:1.0, SB:-1.0 | ladder: lookback [21, 42, 63, 126, 189, 252, 378, 504]; max_age_days [3, 4, 6]; threshold [0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 2.5] | norgate_cumret |

## B3-F157 Transatlantic diesel arbitrage

`AF-cb4d73c10d68e982` · sign **-** · structural

**Mechanism.** US heating oil and ICE gasoil are linked by transatlantic diesel cargoes. When the spread exceeds freight, exports flow and the spread reverts.

**Counterparty.** Flows that dislocate one side.

**Why it should persist.** Physical arbitrage.

**Kill condition.** The HO-gasoil spread stays beyond freight costs without reverting forward, or export restrictions stop transatlantic cargoes.

**Tail exposure.** Spread trade; freight spikes.

**Data.** Norgate HO and LGO settlements, per gallon (UNVERIFIED conversion for chat 03).

**Near existing work.** B3-F147 (Brent-WTI) is the crude analogue.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_HOLGO2 | spread_ts | driver=norgate_cumret:HO_minus_LGO, transform=zscore, legs HO:1.0, LGO:-1.0 | ladder: lookback [21, 42, 63, 126, 189, 252, 378, 504]; max_age_days [3, 4, 6]; threshold [0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 2.5] | norgate_cumret |

## B3-F158 The oilshare reverts

`AF-14efa27542547f73` · sign **-** · structural

**Mechanism.** Crushing a bushel of soybeans yields fixed shares of oil and meal. When oil's share of the crush value is extreme, crushers are pushed to run for one product and flood the other, which brings the share back.

**Counterparty.** Processors and end users of one product.

**Why it should persist.** Fixed product yields.

**Kill condition.** No reversion forward (biofuel policy shifts are the structural risk).

**Tail exposure.** Spread trade.

**Data.** Norgate ZL and ZM settlements.

**Near existing work.** B1-F35 (crush margin) trades beans against products; this trades product against product.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_ZLZM2 | spread_ts | driver=norgate_cumret:oilshare, transform=zscore, legs ZL:1.0, ZM:-1.0 | ladder: lookback [21, 42, 63, 126, 189, 252, 378, 504]; max_age_days [3, 4, 6]; threshold [0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 2.5] | norgate_cumret |

## B3-F159 Oats and corn substitute in feed

`AF-46996f2a642414f9` · sign **-** · structural · parent B1-F49

**Mechanism.** Oats and corn substitute in animal feed. When oats are dear relative to corn, feeders switch and the ratio reverts.

**Counterparty.** Feed buyers whose substitution responds with a lag.

**Why it should persist.** Substitution economics.

**Kill condition.** The oats-corn ratio trends without reverting forward, or oats' feed use becomes too small to substitute.

**Tail exposure.** Spread trade; oats are illiquid (high cost model).

**Data.** Norgate ZO and ZC settlements.

**Near existing work.** Same mechanism as B1-F49 (wheat-corn feed substitution); parent B1-F49.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_ZOZC2 | spread_ts | driver=norgate_cumret:ZO_minus_ZC, transform=zscore, legs ZO:1.0, ZC:-1.0 | ladder: lookback [21, 42, 63, 126, 189, 252, 378, 504]; max_age_days [3, 4, 6]; threshold [0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 2.5] | norgate_cumret |

## B3-F160 Crude prices pull biofuel feedstocks

`AF-6032d2aa23897d8d` · sign **+** · structural

**Mechanism.** Higher crude prices raise the value of ethanol and biodiesel. Brazilian mills shift cane to ethanol (less sugar), and US blenders bid corn and soybean oil. Feedstock prices follow crude over weeks.

**Counterparty.** Feedstock sellers slow to price the energy link.

**Why it should persist.** Biofuel mandates and flex-fuel capacity.

**Kill condition.** Feedstocks do not follow crude over weeks forward, or biofuel mandates are removed or capped so crude prices stop driving feedstock demand.

**Tail exposure.** Long feedstocks after crude rallies.

**Data.** Norgate CL settlements as driver.

**Near existing work.** B3-F150 (soybean oil against heating oil) is the relative-value view; B2-F116 (ethanol grind) uses EIA data.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_BIOFUEL3 | series_ts | transform=change | ladder: lookback [5, 10, 21, 42, 63, 84, 126]; max_age_days [4, 7]; threshold [0.0, 0.01, 0.02, 0.04, 0.06, 0.1] | norgate_cumret |

## B3-F161 Gas prices raise nitrogen costs and deferred corn

`AF-a6b77bc245f517dd` · sign **+** · structural

**Mechanism.** Natural gas is the main input of nitrogen fertiliser. A gas rally raises fertiliser costs, discourages corn planting and raises deferred corn prices over months.

**Counterparty.** Grain participants slow to price input costs.

**Why it should persist.** Production economics.

**Kill condition.** No lagged relation forward.

**Tail exposure.** Long corn after gas rallies; weather dominates.

**Data.** Norgate NG settlements as driver.

**Near existing work.** None.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_ZC1 | series_ts | transform=change | ladder: lookback [5, 10, 21, 42, 63, 84, 126]; max_age_days [4, 7]; threshold [0.0, 0.01, 0.02, 0.04, 0.06, 0.1] | norgate_cumret |

## B3-F162 Crude prices make polyester dear and cotton wanted

`AF-c3accb2fa4ee5a12` · sign **+** · structural

**Mechanism.** Polyester is made from oil. When crude rises, polyester gets dearer and spinners shift towards cotton, so cotton follows crude over weeks.

**Counterparty.** Cotton participants slow to price fibre substitution.

**Why it should persist.** Substitution in textiles.

**Kill condition.** Cotton does not follow crude over weeks forward, or polyester capacity becomes unconstrained so its price decouples from crude.

**Tail exposure.** Long cotton after crude rallies.

**Data.** Norgate CL settlements as driver.

**Near existing work.** B3-F160 uses the same driver for biofuel crops.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_CT1 | series_ts | transform=change | ladder: lookback [5, 10, 21, 42, 63, 84, 126]; max_age_days [4, 7]; threshold [0.0, 0.01, 0.02, 0.04, 0.06, 0.1] | norgate_cumret |

## B3-F163 Feed costs weigh on feeder cattle and hogs

`AF-cc7680a173c6b2e9` · sign **-** · structural

**Mechanism.** Corn is the main cost of finishing cattle and hogs. When corn rises, feedlots bid less for feeder cattle and hog producers cut herds; feeder cattle and hogs fall after corn rallies.

**Counterparty.** Livestock participants slow to price feed costs.

**Why it should persist.** Production economics.

**Kill condition.** No lagged relation forward.

**Tail exposure.** Short livestock after corn rallies.

**Data.** Norgate ZC settlements as driver.

**Near existing work.** B3-F149 (feeding margin) is the relative-value view.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_FEEDERS2 | series_ts | transform=change | ladder: lookback [5, 10, 21, 42, 63, 84, 126]; max_age_days [4, 7]; threshold [0.0, 0.01, 0.02, 0.04, 0.06, 0.1] | norgate_cumret |

## B3-F164 Feed costs pass into milk prices

`AF-919758f2604d535a` · sign **+** · structural

**Mechanism.** Higher feed costs squeeze dairy margins, herds shrink and milk supply falls months later. Class III milk rises after corn rallies with a long lag.

**Counterparty.** Dairy participants slow to price supply responses.

**Why it should persist.** Biological lags.

**Kill condition.** No lagged relation forward.

**Tail exposure.** Long milk after corn rallies.

**Data.** Norgate ZC and DC settlements.

**Near existing work.** B3-F163 is the same input with the opposite near-term sign in livestock.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_DC1 | series_ts | transform=change | ladder: lookback [21, 42, 63, 84, 126, 189, 252]; max_age_days [4, 7]; threshold [0.0, 0.02, 0.05, 0.1, 0.15] | norgate_cumret |

## B3-F165 Housing starts drive lumber

`AF-53a03c81d3881078` · sign **+** · informational

**Mechanism.** Housing starts determine framing-lumber demand months ahead. Lumber futures underreact to the monthly release.

**Counterparty.** Participants slow to translate starts into demand.

**Why it should persist.** Monthly data; thin market.

**Kill condition.** Lumber absorbs housing-start releases on the day forward, or framing technology cuts lumber's share of construction.

**Tail exposure.** Lumber is illiquid; supply shocks (mill closures, wildfires).

**Data.** FRED HOUST (public); Norgate LBS settlements.

**Near existing work.** B3-F166 (mortgage rates) is the financing side.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_LBS1 | series_ts | transform=change | ladder: lookback [1, 2, 3, 6]; max_age_days [20, 35, 50]; threshold [0.0, 25.0, 50.0, 100.0, 150.0] | fred_housing |

## B3-F166 Mortgage rates weigh on lumber

`AF-0ac5e38fbd90626b` · sign **-** · structural

**Mechanism.** Rising mortgage rates reduce affordability, new construction and remodelling. Lumber demand weakens over months.

**Counterparty.** Participants slow to price the financing channel.

**Why it should persist.** Housing finance.

**Kill condition.** No lagged relation forward.

**Tail exposure.** Short lumber after rate rises.

**Data.** FRED MORTGAGE30US (public).

**Near existing work.** B3-F165 (housing starts).

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_LBS1 | series_ts | transform=change | ladder: lookback [1, 4, 8, 13, 26]; max_age_days [8, 15]; threshold [0.0, 0.1, 0.25, 0.5, 0.75] | fred_housing |

## B3-F167 The real and Brazilian soybean sales

`AF-547bb76bbc14a524` · sign **+** · structural · parent B1-F47

**Mechanism.** A weaker real raises Brazilian farmers' local-currency soybean revenue, and they sell more of the crop, pushing dollar soybean and meal prices down.

**Counterparty.** Brazilian farmers responding to local-currency prices.

**Why it should persist.** Brazil's share of soybean exports.

**Kill condition.** Soybeans do not fall after real weakness forward, or Brazilian farmers hedge in dollars so local-currency revenue stops driving sales.

**Tail exposure.** Short soy complex after BRL weakness.

**Data.** H.10 BRL (public), a rise is a stronger real.

**Near existing work.** Same mechanism as B1-F47 (softs) in soybeans; parent B1-F47. B2-F90 is Argentina.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_SOY2 | series_ts | transform=change | ladder: lookback [5, 10, 21, 42, 63, 84, 126]; max_age_days [4, 7]; threshold [0.0, 0.01, 0.02, 0.04, 0.06, 0.1] | h10_logfx |

## B3-F168 The rand and platinum mine supply

`AF-e240d5c61529d1f6` · sign **+** · structural · parent B1-F47

**Mechanism.** A weaker rand raises South African miners' local-currency platinum revenue, keeping marginal shafts open and supply higher. Platinum falls after rand weakness.

**Counterparty.** South African producers responding to local-currency prices.

**Why it should persist.** Supply concentration.

**Kill condition.** Platinum does not fall after rand weakness forward, or South Africa's share of platinum supply falls sharply.

**Tail exposure.** Short platinum after rand weakness.

**Data.** H.10 ZAR (public).

**Near existing work.** Same mechanism as B1-F47 (producer currency); parent B1-F47. B2-F100 (load-shedding) is another South African supply driver.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_PL1 | series_ts | transform=change | ladder: lookback [5, 10, 21, 42, 63, 84, 126]; max_age_days [4, 7]; threshold [0.0, 0.01, 0.02, 0.04, 0.06, 0.1] | h10_logfx |

## B3-F169 A weaker yuan cuts Chinese import demand

`AF-c490db28d229c31d` · sign **+** · structural

**Mechanism.** A weaker renminbi raises the local cost of dollar-priced copper and soybeans for Chinese importers, who delay purchases. Prices fall over weeks after yuan weakness.

**Counterparty.** Chinese importers responding to local-currency prices.

**Why it should persist.** China's share of imports.

**Kill condition.** Copper and soybeans do not fall after yuan weakness forward, or China's import demand becomes price-inelastic (strategic stockpiling dominates).

**Tail exposure.** Short copper and soybeans after yuan weakness.

**Data.** H.10 CNY (public).

**Near existing work.** B3-F133 (broad dollar) is the global version; this is the dominant buyer.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_SOYCN2 | series_ts | transform=change | ladder: lookback [5, 10, 21, 42, 63]; max_age_days [4, 7]; threshold [0.0, 0.002, 0.005, 0.01, 0.02] | h10_logfx |

## B3-F170 Managed currencies revert after large moves

`AF-c921a985e8ae5f59` · sign **-** · structural · parent B1-F13

**Mechanism.** Central banks in managed floats (India, Taiwan, Korea, Thailand, Singapore, Malaysia) smooth large moves by intervening against them over the following days. The currency partly reverts.

**Counterparty.** The central bank, smoothing volatility for policy reasons.

**Why it should persist.** Smoothing mandates.

**Kill condition.** No reversion forward, or a move to a free float.

**Tail exposure.** Fading large moves; a regime break (devaluation) is the stress loss.

**Data.** H.10 spot (public); the driver is each currency's own change.

**Near existing work.** Same mechanism as B1-F13 (official resistance) in daily price terms; parent B1-F13. The sign is opposite to the trend core factor, which the hedge handles.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_MANAGED6 | series_ts | transform=change | ladder: lookback [1, 2, 3, 5]; max_age_days [3, 4, 6]; threshold [0.002, 0.004, 0.006, 0.01, 0.015] | h10_logfx |

## B3-F171 Japanese exporters sell dollars at month end

`AF-4e7ad2a865877260` · sign **+** · flow · parent B1-F10

**Mechanism.** Japanese exporters convert dollar receipts to pay month-end wages and suppliers in yen. Their dollar selling supports the yen into month end.

**Counterparty.** Corporate treasurers converting on a payment calendar.

**Why it should persist.** Payment calendars.

**Kill condition.** No month-end pattern forward.

**Tail exposure.** Long yen a few sessions a month.

**Data.** Calendar only; H.10 JPY.

**Near existing work.** Same mechanism as B1-F10 (Asian exporters) in Japan; parent B1-F10. B2-F51 (gotobi importers) has the opposite sign on overlapping dates (the month end is a gotobi). Flag the pair.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_JPY1 | scheduled_window | anchor=month_end_last_session, instruments=all | ladder: entry_sessions [0, 1, 2, 3, 4, 5, 7, 10]; exit_offset [0, 1, 2, 3, 5]; reversal_sessions [0, 1, 2, 3, 5, 8] | calendar_only |

## B3-F172 New-year allocations leave the dollar

`AF-7f223168802db9f0` · sign **+** · flow

**Mechanism.** At the start of the year, global investors execute new strategic allocations, typically adding foreign assets funded in dollars after year-end balance-sheet constraints lift. The dollar weakens in the first weeks of January.

**Counterparty.** Allocators executing annual plans on a calendar.

**Why it should persist.** Annual planning cycles.

**Kill condition.** No January pattern forward.

**Tail exposure.** Long foreign currencies for a few weeks a year.

**Data.** Calendar only (year_end_last_session with the window after the anchor); H.10.

**Near existing work.** B1-F02 (quarter-end squeeze) includes the December funding squeeze before the anchor; this is the window after it.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_G10FX9+U_G10FX_CORE4 | scheduled_window | anchor=year_end_last_session, instruments=all | ladder: entry_sessions [0]; exit_offset [3, 5, 10, 15, 20, 30]; reversal_sessions [0, 5, 10] | calendar_only |

## B3-F173 Thai gold selling supports the baht

`AF-e703768f4ee78012` · sign **+** · flow

**Mechanism.** Thai households hold large amounts of gold and sell it when prices rise, converting dollar proceeds into baht. The baht strengthens after gold rallies.

**Counterparty.** Thai gold traders converting proceeds.

**Why it should persist.** Household gold holdings and trading habits.

**Kill condition.** The baht does not strengthen after gold rallies forward, or Thai household gold trading becomes small relative to the FX market.

**Tail exposure.** Long THB after gold rallies.

**Data.** Norgate GC settlements; H.10 THB.

**Near existing work.** B3-F174 (gold import bill) has the opposite sign on importers' currencies.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_THB1 | series_ts | transform=change | ladder: lookback [1, 2, 3, 5, 10, 15, 21, 42]; max_age_days [3, 4, 6]; threshold [0.0, 0.005, 0.01, 0.02, 0.03, 0.05] | norgate_cumret |

## B3-F174 The gold import bill weighs on the rupee and lira

`AF-e89c32e5dc38902f` · sign **-** · flow · parent B2-F58

**Mechanism.** India and Turkey import large amounts of gold. Higher gold prices raise their import bills and dollar demand, so their currencies weaken after gold rallies.

**Counterparty.** Gold importers who buy dollars when shipments are paid.

**Why it should persist.** Household gold demand.

**Kill condition.** INR and TRY do not weaken after gold rallies forward, or India and Turkey restrict gold imports enough to cut the import bill.

**Tail exposure.** Short INR and TRY after gold rallies.

**Data.** Norgate GC settlements; H.10 INR (TRY is not in H.10: chat 03 needs another public source).

**Near existing work.** Same mechanism as B2-F58 (oil import bills); parent B2-F58.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_GOLDIMP2 | series_ts | transform=change | ladder: lookback [5, 10, 21, 42, 63, 84, 126]; max_age_days [4, 7]; threshold [0.0, 0.01, 0.02, 0.04, 0.06, 0.1] | norgate_cumret |

## B3-F175 China's PMI moves commodity-exporter currencies

`AF-4f9cf2f51252489d` · sign **+** · informational · parent B2-F99

**Mechanism.** China's official PMI signals demand for Australian, Brazilian and Chilean exports. Their currencies adjust over weeks after the release.

**Counterparty.** FX participants slow to price China's demand.

**Why it should persist.** Export dependence on China.

**Kill condition.** Exporter currencies absorb PMI releases on the day forward, or their exports to China fall below a fifth of the total.

**Tail exposure.** Moderate.

**Data.** NBS PMI (public, inherited); H.10 spot.

**Near existing work.** Same mechanism as B2-F99 (PMI leads metals) in the exporters' currencies; parent B2-F99.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_CHINAFX3 | series_ts | transform=change | ladder: lookback [1, 2, 3, 6]; max_age_days [10, 20, 30, 35]; threshold [0.0, 0.2, 0.5, 1.0, 1.5] | nbs_pmi |

## B3-F176 Policy cycles move G10 currencies

`AF-1637b31c4fa78ce1` · sign **+** · behavioural · parent B1-F26

**Mechanism.** Once a G10 central bank starts hiking or cutting, cycles run longer than priced; the currency follows the direction of the last move over months.

**Counterparty.** Investors who anchor on the current rate.

**Why it should persist.** Interest-rate smoothing.

**Kill condition.** No drift after policy moves forward.

**Tail exposure.** Long currencies of hiking central banks.

**Data.** Policy-rate decisions (public, inherited); H.10 spot.

**Near existing work.** Same mechanism as B1-F26 (cycles longer than priced) in G10 FX; parent B1-F26.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_G10FX9+U_G10FX_CORE4 | series_ts | transform=change | ladder: lookback [1, 2, 3]; max_age_days [45, 90, 135, 180, 240]; threshold [0.0, 0.1, 0.25] | cb_policy_rate |

## B3-F177 Fed cycles are longer than priced in Treasuries

`AF-35f5d3b206fb368c` · sign **-** · behavioural · parent B1-F26

**Mechanism.** Once the Fed starts cutting or hiking, the cycle tends to run longer than the market prices at its start. Treasury futures earn more than priced in the direction of the last move.

**Counterparty.** Investors who anchor on the current rate.

**Why it should persist.** Interest-rate smoothing.

**Kill condition.** Futures fully price cycles forward.

**Tail exposure.** Long duration in easing cycles; inflation surprises are the loss case.

**Data.** US policy rate (inherited cb_policy_rate:US). A cut (negative change) predicts a rally, so the sign is minus.

**Near existing work.** Same mechanism as B1-F26 in US Treasuries; parent B1-F26.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_UST4+U_UST2 | series_ts | transform=change | ladder: lookback [1, 2, 3]; max_age_days [45, 90, 135, 180, 240]; threshold [0.0, 0.1, 0.25] | cb_policy_rate |

## B3-F178 Inflation-hedge buying after inflation rises

`AF-b50d2aeea38c0797` · sign **+** · flow

**Mechanism.** When US inflation rises, real-money investors add inflation hedges (gold, commodity index exposure) through slow allocation processes. Gold and commodities rise over the following months.

**Counterparty.** Liquidity providers absorbing hedging flows.

**Why it should persist.** Allocation lags.

**Kill condition.** No drift after inflation rises forward.

**Tail exposure.** Long gold and commodities after inflation rises; tightening is the loss case.

**Data.** US CPI first releases (inherited cpi_yoy:US).

**Near existing work.** B1-F04 uses the same driver type in EM FX.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| gold_daily | U_GOLDCMD5 | series_ts | transform=change | ladder: lookback [1, 2, 3, 6]; max_age_days [20, 35, 50]; threshold [0.0, 0.1, 0.2, 0.3, 0.5] | cpi_yoy |

## B3-F179 Fed easing lifts gold

`AF-7f2b196b1e4ea442` · sign **-** · flow

**Mechanism.** Fed rate cuts lower the opportunity cost of gold and weaken the dollar. Gold buying by allocators follows over months after cuts.

**Counterparty.** Allocators slow to act on easing.

**Why it should persist.** Allocation lags.

**Kill condition.** No drift after cuts forward.

**Tail exposure.** Long gold in easing cycles.

**Data.** US policy rate (inherited). A cut (negative change) predicts gold up, so the sign is minus.

**Near existing work.** B1-F37 (real yields) is the price-based channel.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| gold_daily | U_GC1B | series_ts | transform=change | ladder: lookback [1, 2, 3]; max_age_days [45, 90, 135, 180]; threshold [0.0, 0.1, 0.25] | cb_policy_rate |

## B3-F180 Financial stress lifts Treasuries with a lag

`AF-01bbdb071ca55b51` · sign **+** · flow

**Mechanism.** When broad financial stress or credit spreads rise, investors de-risk in steps through governance processes and buy Treasuries over the following weeks.

**Counterparty.** Allocators whose de-risking is slow.

**Why it should persist.** Governance lags.

**Kill condition.** Treasuries absorb stress-index rises within the week forward, or stress episodes become inflationary so Treasuries stop being the haven.

**Tail exposure.** Long duration when stress rises; stagflationary stress is the loss case.

**Data.** FRED STLFSI4 and BAA10Y (public).

**Near existing work.** B1-F25 (equity falls) and B2-F60 (funding stress for EM FX). Flag.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_SAFE_RATES2 | series_ts | transform=change | ladder: lookback [5, 10, 21, 42]; max_age_days [8, 15]; threshold [0.0, 0.1, 0.25, 0.5, 1.0] | fred_stress |
| dm_rates_daily | U_SAFE_RATES2 | series_ts | transform=change | ladder: lookback [1, 5, 10, 21, 42]; max_age_days [4, 7]; threshold [0.0, 0.05, 0.1, 0.2, 0.3] | fred_stress |

## B3-F181 Exchange margin hikes force liquidation

`AF-54feea3aa63c5648` · sign **-** · flow

**Mechanism.** When CME raises initial margins sharply, leveraged speculators who cannot post more must cut positions on the effective date. Prices fall in the days after a hike and recover once the liquidation is absorbed.

**Counterparty.** Leveraged speculators forced to sell.

**Why it should persist.** Margin mechanics.

**Kill condition.** No post-hike weakness forward.

**Tail exposure.** Short after hikes; hikes in rallies that continue are the loss case.

**Data.** CME Clearing advisories (public); the series is the margin change in per cent, held while fresh.

**Near existing work.** B1-F09 (crowded positioning unwinds) is the slower form of forced unwinding.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_MARGIN4 | series_ts | transform=level | ladder: lookback [1]; max_age_days [2, 3, 5, 7, 10]; threshold [5.0, 10.0, 15.0, 20.0, 30.0] | cme_margin_changes |

## B3-F182 La Nina and South American soybean supply

`AF-e14efe3d74a5c8e1` · sign **-** · informational · parent B1-F48

**Mechanism.** La Nina conditions bring drought to Argentina and southern Brazil with a lag of months, cutting soybean and meal supply. Markets price the loss gradually as estimates are revised.

**Counterparty.** Participants who wait for crop estimates.

**Why it should persist.** Physical teleconnections.

**Kill condition.** Soybeans do not rise in La Nina conditions forward, or South American production shifts to regions without La Nina drought exposure.

**Tail exposure.** Long soybeans in La Nina years.

**Data.** NOAA ONI (inherited). A negative ONI (La Nina) predicts higher prices, so the sign is minus.

**Near existing work.** Same climate driver as B1-F48 (El Nino in tropical softs) with the opposite exposure in another region; parent B1-F48.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_SOY2 | series_ts | transform=level | ladder: lookback [1, 2, 3]; max_age_days [45, 60, 75]; threshold [0.5, 0.75, 1.0, 1.5] | oni_index |

## B3-F183 A weak monsoon tightens sugar and cotton

`AF-384e6196fd3cca9e` · sign **-** · informational

**Mechanism.** India is a top producer of sugar and cotton. A deficient monsoon cuts yields; markets price it as the season unfolds.

**Counterparty.** Participants who wait for crop estimates.

**Why it should persist.** Physical weather impact.

**Kill condition.** Sugar and cotton do not rise in deficient monsoons forward, or India's irrigation share makes yields independent of rainfall.

**Tail exposure.** Long sugar and cotton in weak monsoons.

**Data.** IMD rainfall departures (public). A deficit (negative) predicts higher prices, so the sign is minus.

**Near existing work.** None.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_SBCT2 | series_ts | transform=level | ladder: lookback [1, 2, 4]; max_age_days [8, 15, 22]; threshold [0.0, 5.0, 10.0, 15.0, 20.0] | imd_monsoon |

## B3-F184 Spreading drought lifts grains

`AF-5ccc1d8d1ff25772` · sign **+** · informational

**Mechanism.** The weekly Drought Monitor shows drought expanding over crop areas before it shows in yields. Prices rise over the following weeks as yield models are cut.

**Counterparty.** Participants waiting for condition ratings and yield estimates.

**Why it should persist.** Attention; models update slowly.

**Kill condition.** Grains absorb Drought Monitor changes on release day forward, or crop insurance and irrigation decouple yields from drought.

**Tail exposure.** Long grains as drought spreads; rain is the loss case.

**Data.** US Drought Monitor (public).

**Near existing work.** B2-F94 (condition ratings) is the USDA view of the same crops.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_GRAINS3B | series_ts | transform=level | ladder: lookback [1, 2, 4]; max_age_days [8, 15, 22]; threshold [0.0, 2.0, 5.0, 10.0] | drought_monitor |

## B3-F185 Abnormal-volume moves reverse

`AF-ff02f70c57728812` · sign **-** · flow

**Mechanism.** A large price move on abnormally high volume, without news, is usually a liquidity demand (forced selling, index or hedge flows). Liquidity providers who absorb it are paid by a partial reversal over the next days.

**Counterparty.** Liquidity demanders who trade immediately whatever the price.

**Why it should persist.** Compensation for providing liquidity.

**Kill condition.** Abnormal-volume moves continue rather than revert forward, or most such moves carry news (as measured by announcement calendars).

**Tail exposure.** Fading large moves; informed moves that continue are the loss case.

**Data.** Norgate settlements and volume (the driver is the day's return times its volume z-score, runner-side).

**Near existing work.** B3-F170 (managed FX) fades moves for a different counterparty.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_CMDTY16+U_CMDTY8 | series_ts | transform=level | ladder: lookback [1, 2, 3]; max_age_days [3, 4, 6]; threshold [0.01, 0.02, 0.03, 0.05, 0.08] | norgate_cumret |
| dm_rates_daily | U_UST4+U_UST2 | series_ts | transform=level | ladder: lookback [1, 2, 3]; max_age_days [3, 4, 6]; threshold [0.001, 0.002, 0.003, 0.005, 0.008] | norgate_cumret |

## B3-F186 Limit moves continue

`AF-a2e536a2f9e4c3e7` · sign **+** · structural

**Mechanism.** A daily price limit stops trading before the price fully adjusts to news. The adjustment completes in the next sessions, so limit-up and limit-down days continue.

**Counterparty.** Traders locked out by the limit and the exchange rule itself.

**Why it should persist.** Exchange limit rules.

**Kill condition.** No continuation forward (limits widened enough to bind rarely).

**Tail exposure.** Following limit moves; reversals after overreaction are the loss case.

**Data.** Norgate settlements and the exchanges' limit schedules (the indicator is +1 limit up, -1 limit down; limit history UNVERIFIED, chat 03).

**Near existing work.** None.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_LIMIT5 | series_ts | transform=level | ladder: lookback [1, 2]; max_age_days [2, 3, 4, 5, 7]; threshold [0.5] | norgate_cumret |

## B3-F187 Volatility targeting forces selling after volatility jumps

`AF-56f0cd03dabb5979` · sign **-** · flow

**Mechanism.** Volatility-targeting and risk-parity funds cut exposure when realised volatility rises. Their selling continues for days after a volatility jump, so the asset underperforms; it recovers as volatility settles.

**Counterparty.** Rule-based deleveragers who sell whatever the price.

**Why it should persist.** Assets managed with volatility targets are large.

**Kill condition.** No post-jump underperformance forward.

**Tail exposure.** Short after volatility jumps; a sharp rebound is the loss case.

**Data.** Norgate settlements (the driver is the change in 20-day realised volatility, runner-side); H.10 for FX.

**Near existing work.** B1-F09 (crowded positioning) and B3-F181 (margin hikes) are other forced-selling channels.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_SAFE_RATES2 | series_ts | transform=change | ladder: lookback [1, 3, 5, 10, 21]; max_age_days [4, 6]; threshold [0.0, 0.01, 0.02, 0.04, 0.06] | norgate_cumret |
| commodities_daily | U_CMDTY8 | series_ts | transform=change | ladder: lookback [1, 3, 5, 10, 21]; max_age_days [4, 6]; threshold [0.0, 0.02, 0.05, 0.1, 0.15] | norgate_cumret |

## B3-F188 Open-interest growth signals demand

`AF-80afa04345cc1e1c` · sign **+** · informational

**Mechanism.** Growth in a commodity's futures open interest reflects rising hedging and investment demand tied to economic activity. Prices rise over the following weeks after open interest grows.

**Counterparty.** Participants who track prices but not positions.

**Why it should persist.** Open interest aggregates information slowly.

**Kill condition.** Open-interest growth does not lead commodity returns forward, or open interest becomes dominated by passive index products that carry no information.

**Tail exposure.** Long commodities with growing interest.

**Data.** Norgate open interest (runner-side).

**Near existing work.** B1-F09 and B1-F33 use positioning by trader type from CFTC; this is total open interest.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_CMDTY16+U_CMDTY8 | series_xs | transform=change | ladder: lookback [5, 10, 21, 42, 63, 126]; max_age_days [4, 7]; n_long [2, 3, 4, 5] | norgate_cumret |

## B3-F189 ETF roll windows in oil and gas

`AF-bc904a0663b364fa` · sign **-** · flow · parent B1-F32

**Mechanism.** The largest oil and gas ETFs roll front contracts on published schedules, about two weeks before expiry. Their selling of the front contract cheapens front spreads during their roll windows.

**Counterparty.** ETFs that must roll on fixed days.

**Why it should persist.** Fund prospectus rules.

**Kill condition.** No pattern forward, or ETFs randomise rolls.

**Tail exposure.** Short front spreads a few sessions a month.

**Data.** Calendar only (rule anchor month_session_10, an approximation of the published schedules); front-minus-second spreads from Norgate.

**Near existing work.** Same mechanism as B1-F32 (index roll) on ETF schedules; parent B1-F32.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_ETFROLL2 | scheduled_window | anchor=month_session_10, instruments=all | ladder: entry_sessions [0, 1, 2, 3, 4, 5, 7, 10]; exit_offset [0, 1, 2, 3, 5]; reversal_sessions [0, 1, 2, 3, 5, 8] | calendar_only |

## B3-F190 Gold futures roll pressure

`AF-800914d454b16819` · sign **-** · flow · parent B1-F45

**Mechanism.** Gold futures holders roll from the expiring active month (February, April, June, August, October, December) in the last sessions of the prior month. Rolling longs cheapen the front against the next contract.

**Counterparty.** Rolling longs who must move before first notice.

**Why it should persist.** Delivery mechanics.

**Kill condition.** Gold front-minus-next spreads show no pressure before roll dates forward, or most gold positions move to cash-settled or spot products.

**Tail exposure.** Short front-minus-next spread around rolls.

**Data.** Calendar only (rule anchor month_end_last_session; only months before active months bind, others are flat by the spread's construction, chat 03); Norgate contracts.

**Near existing work.** B1-F45 (first-notice liquidation) covers other physically delivered contracts; parent B1-F45.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| gold_daily | U_GROLL1 | scheduled_window | anchor=month_end_last_session, instruments=all | ladder: entry_sessions [0, 1, 2, 3, 4, 5, 7, 10]; exit_offset [0, 1, 2, 3, 5]; reversal_sessions [0, 1, 2, 3, 5, 8] | calendar_only |

## B3-F191 Distillate winter stocking

`AF-aacc1c2b9457cd6d` · sign **+** · flow

**Mechanism.** Distributors and households fill heating-oil tanks in the autumn. Distillate demand rises relative to gasoline from September to November, and the heating oil-gasoline spread widens into late autumn.

**Counterparty.** Distributors buying for winter on a seasonal calendar.

**Why it should persist.** Seasonal demand.

**Kill condition.** No autumn widening forward.

**Tail exposure.** Long HO-RB for a few weeks a year; mild winters are the loss case.

**Data.** Calendar only (rule anchor october_end_last_session); HO-RB spread from Norgate.

**Near existing work.** B1-F42 (summer gasoline) is the spring counterpart with the opposite legs; they are different windows, not a mirror.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_HORB_SPR1 | scheduled_window | anchor=october_end_last_session, instruments=all | ladder: entry_sessions [2, 5, 7, 10, 15, 20, 25, 30]; exit_offset [0, 1, 2, 5, 10]; reversal_sessions [0, 5, 10, 15, 20] | calendar_only |

## B3-F192 Driving-season gasoline cracks

`AF-ad437d563a43d34e` · sign **+** · flow

**Mechanism.** Refiners build gasoline stocks for the summer driving season, and gasoline margins over crude rise into late spring as demand picks up.

**Counterparty.** Marketers buying for summer demand.

**Why it should persist.** Seasonal demand.

**Kill condition.** No spring widening forward.

**Tail exposure.** Long RB-CL crack for a few weeks a year.

**Data.** Calendar only (rule anchor april_end_last_session); RB-CL spread from Norgate.

**Near existing work.** B1-F42 (summer specification against heating oil) and B1-F35 (crack reverts). Flag.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_RBCL_SPR1 | scheduled_window | anchor=april_end_last_session, instruments=all | ladder: entry_sessions [2, 5, 7, 10, 15, 20, 25, 30]; exit_offset [0, 1, 2, 5, 10]; reversal_sessions [0, 5, 10, 15, 20] | calendar_only |

## B3-F193 Refineries restart after spring maintenance

`AF-25f398dbb5ec48b3` · sign **+** · flow

**Mechanism.** US refineries schedule maintenance in March and April. As they restart, crude demand rises and crude strengthens into May.

**Counterparty.** Crude sellers facing a seasonal demand rise.

**Why it should persist.** Maintenance calendars.

**Kill condition.** No seasonal pattern forward.

**Tail exposure.** Long crude for a few weeks a year.

**Data.** Calendar only (rule anchor april_end_last_session).

**Near existing work.** B2-F97 (refinery runs from EIA data) is the data-driven version.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_CL1 | scheduled_window | anchor=april_end_last_session, instruments=all | ladder: entry_sessions [0, 2, 5, 10]; exit_offset [5, 10, 15, 20, 30]; reversal_sessions [0, 5, 10] | calendar_only |

## B3-F194 Natural gas weakens in the spring shoulder season

`AF-24feccaf8311063e` · sign **-** · structural

**Mechanism.** When heating demand ends in late March and cooling demand has not started, gas demand falls while production continues. Prices soften in April as injections begin.

**Counterparty.** Producers who cannot cut flows quickly.

**Why it should persist.** Seasonal demand.

**Kill condition.** No April weakness forward.

**Tail exposure.** Short gas for a few weeks a year; late cold is the loss case.

**Data.** Calendar only (rule anchor march_end_last_session).

**Near existing work.** B1-F44 (weather) uses realised degree days.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_NG1 | scheduled_window | anchor=march_end_last_session, instruments=all | ladder: entry_sessions [0, 2, 5]; exit_offset [5, 10, 15, 20, 30]; reversal_sessions [0, 5, 10] | calendar_only |

## B3-F195 Calendar harvest pressure in softs and cotton

`AF-a81de27c631e839d` · sign **-** · flow · parent B1-F36

**Mechanism.** Brazilian coffee is harvested from May to August, Brazilian cane from April to November and US cotton from September to November. Producers' selling and hedging concentrate in harvest, depressing prices.

**Counterparty.** Producers who must sell or hedge at harvest.

**Why it should persist.** Harvest timing.

**Kill condition.** No harvest weakness forward.

**Tail exposure.** Short softs and cotton in harvest.

**Data.** Calendar only (rule anchors at the harvest peaks).

**Near existing work.** Same mechanism as B1-F36 (harvest pressure from USDA progress), on rule calendars and other crops; parent B1-F36.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_KC1 | scheduled_window | anchor=june_end_last_session, instruments=all | ladder: entry_sessions [2, 5, 7, 10, 15, 20, 25, 30]; exit_offset [0, 1, 2, 5, 10]; reversal_sessions [0, 5, 10, 15, 20] | calendar_only |
| commodities_daily | U_SB1 | scheduled_window | anchor=august_end_last_session, instruments=all | ladder: entry_sessions [2, 5, 7, 10, 15, 20, 25, 30]; exit_offset [0, 1, 2, 5, 10]; reversal_sessions [0, 5, 10, 15, 20] | calendar_only |
| commodities_daily | U_CT1 | scheduled_window | anchor=october_end_last_session, instruments=all | ladder: entry_sessions [2, 5, 7, 10, 15, 20, 25, 30]; exit_offset [0, 1, 2, 5, 10]; reversal_sessions [0, 5, 10, 15, 20] | calendar_only |

## B3-F196 Japanese half-year-end selling of foreign bonds

`AF-35ac15a7133236eb` · sign **-** · flow

**Mechanism.** Japanese banks and insurers close their interim books at the end of September and reduce foreign bond holdings (realising gains or cutting risk) before it. Treasuries cheapen in the weeks before.

**Counterparty.** Japanese institutions with accounting objectives.

**Why it should persist.** Accounting calendars.

**Kill condition.** No September pattern forward.

**Tail exposure.** Short duration for a few weeks a year.

**Data.** Calendar only (rule anchor september_end_last_session).

**Near existing work.** B1-F12 (fiscal year end, March) is the same institutions in FX.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_SAFE_RATES2 | scheduled_window | anchor=september_end_last_session, instruments=all | ladder: entry_sessions [2, 5, 7, 10, 15, 20, 25, 30]; exit_offset [0, 1, 2, 5, 10]; reversal_sessions [0, 5, 10, 15, 20] | calendar_only |

## B3-F197 Eurosystem purchase calendars bid Bunds

`AF-687e395410f49675` · sign **+** · flow · parent B1-F24

**Mechanism.** During Eurosystem asset-purchase periods, the central bank buys government bonds to a monthly quantity. Bund futures are supported in purchase periods, and the support fades when they end.

**Counterparty.** The central bank buying to a quantity target.

**Why it should persist.** Policy; inactive outside purchase periods.

**Kill condition.** No support in purchase periods forward.

**Tail exposure.** Long Bunds; tapering announcements.

**Data.** Eurosystem purchase calendars (record source; daily timing is not public, so monthly windows are used).

**Near existing work.** Same mechanism as B1-F24 (pre-announced operations) for the Eurosystem; parent B1-F24.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_RX1 | scheduled_window | anchor=record:ecb_purchase_dates, instruments=all | ladder: entry_sessions [0, 1, 2, 3, 4, 5, 7, 10]; exit_offset [0, 1, 2, 3, 5]; reversal_sessions [0, 1, 2, 3, 5, 8] | ecb_purchase_dates |

## B3-F198 Official custody holdings signal Asian currency defence

`AF-25b20e36e48a58d9` · sign **+** · informational

**Mechanism.** When foreign official holdings in custody at the Fed fall, Asian central banks are selling Treasuries to defend their currencies. The defence signals pressure that continues; their currencies weaken in the following weeks.

**Counterparty.** Investors who see the intervention only in later reserve data.

**Why it should persist.** Custody data are weekly and early.

**Kill condition.** Asian currencies absorb custody changes on release day forward, or Asian central banks stop holding reserves in Fed custody.

**Tail exposure.** Moderate.

**Data.** H.4.1 custody holdings (inherited); H.10 spot.

**Near existing work.** B2-F71 (official demand) uses the same data for Treasuries; B2-F52 (intervention signals) is the direct series.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_H10_ASIA7 | series_ts | transform=change | ladder: lookback [1, 2, 4, 8, 13]; max_age_days [8, 15]; threshold [0.0, 5.0, 10.0, 20.0, 40.0] | h41 |

## B3-F199 Gold-oil ratio and producer hedging

`AF-e5d181d795959864` · sign **-** · structural

**Mechanism.** Oil is a large share of gold miners' costs. When gold is dear relative to oil, miners' margins are wide and they hedge forward production more, selling gold futures; the ratio then reverts.

**Counterparty.** Gold miners hedging when margins are wide.

**Why it should persist.** Miners' hedging responds to margins.

**Kill condition.** The gold-oil ratio trends without reverting forward; the named counterparty (hedging miners) is already small, which is why this family is in the self-review.

**Tail exposure.** Short gold / long crude when the ratio is high; crises lift gold alone.

**Data.** Norgate GC and CL settlements.

**Near existing work.** B1-F40 (gold-silver) and B2-F110 (palladium-platinum) are other ratio families with different counterparties.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| gold_daily | U_GOLDOIL2 | spread_ts | driver=norgate_cumret:GC_minus_CL, transform=zscore, legs GC:1.0, CL:-1.0 | ladder: lookback [21, 42, 63, 126, 189, 252, 378, 504]; max_age_days [3, 4, 6]; threshold [0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 2.5] | norgate_cumret |

## Data sources

| id | what | frequency | availability | licence | engine reads it today |
|---|---|---|---|---|---|
| cb_meeting_dates | decision dates of the ECB Governing Council and the Bank of England MPC, columns ecb and boe | irregular | release_dates | public | no |
| cme_margin_changes | percentage change of CME initial margin per contract, dated at the effective date (zero otherwise) | irregular | release_dates | public | no |
| drought_monitor | US Drought Monitor share of corn, soybean and wheat area in drought (columns), change on the week | weekly | release_dates | public | no |
| ecb_purchase_dates | Eurosystem public-sector purchase calendars (APP/PSPP and PEPP periods with purchases), as published | irregular | release_dates | public | no |
| eia_wpsr_dates | release dates of the EIA Weekly Petroleum Status Report | irregular | release_dates | public | no |
| fred_housing | US housing starts (HOUST, first release) and the 30-year mortgage rate (MORTGAGE30US, weekly), columns houst and mortgage30 | monthly | release_dates | public | no |
| fred_stress | St. Louis Fed Financial Stress Index (STLFSI4, weekly) and Moody's Baa minus 10-year Treasury spread (BAA10Y, daily), columns stlfsi and baa10y | daily | daily_lag | public | no |
| h10_logfx | log of the USD value of one unit of each currency, Federal Reserve H.10 noon buying rates (FRED DEX*), plus the broad trade-weighted dollar index (DTWEXBGS) as column usd_broad | daily | daily_lag | public | no |
| imd_monsoon | India Meteorological Department cumulative all-India monsoon rainfall departure from normal, per cent (June to September; zero outside) | weekly | release_dates | public | no |
| norgate_cumret | cumulative same-contract log return of each futures root, as known at each decision: each session adds the held contract's own settlement change, a roll adds nothing, and nothing is ever recomputed over the full sample (03-D18). Served from chat 03's vendor panel (REAL_DATA.md section 2). Columns per root, plus derived columns (named log spreads, realised volatility, abnormal-volume return, open-interest growth, limit-move indicator, rolling skewness, betas and correlations), each a trailing-window statistic of values known at the decision (02-D13, 03-D19). Norgate is licensed: computed runner-side, never committed | daily | daily_lag | licensed | no |
| ust_refunding_dates | dates of the US Treasury quarterly refunding announcements | irregular | release_dates | public | no |
