# Batch 06: family cards (generated)

Generated from `manhattan/families/batch_06.yaml` by `python -m manhattan.families.census ... --write`. Edit the YAML, never this file.

**Channel: adaptive.** Written by a Claude session outside the isolated blind environment, without access to any outcome. Every family here carries **zero evidential weight on reserve history** (PROTOCOL_v3.1 section 5.3); its forward record after its own freeze carries weight. Nothing is frozen.

## B6-F250 Debtor currencies pay a premium for external imbalance risk

`AF-06fd64466f8c0bd5` · sign **-** · risk_premium

**Mechanism.** Countries with large net foreign liabilities need continuous foreign financing; their currencies depreciate when global risk appetite falls. Investors demand a premium to hold them, so long the biggest debtors and short the biggest creditors earns it.

**Counterparty.** Global investors who shed the currencies of external debtors in downturns and pay to avoid that risk.

**Why it should persist.** Compensation for a priced risk; external positions change slowly.

**Kill condition.** No premium for net foreign liabilities after the core (carry) hedge forward.

**Tail exposure.** Long debtors in global downturns, the stress loss to declare.

**Data.** IMF IIP net foreign assets over GDP, first releases (public). A low (negative) position predicts higher returns, so the sign is minus.

**Near existing work.** Correlated with carry (debtors pay higher rates) and with B4-F200 (crash risk). The critic should ask what is left after both.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_H10_14+U_H10_9 | series_xs | transform=level | ladder: lookback [1, 2, 4, 8]; max_age_days [100, 200, 400]; n_long [2, 3, 4, 5] | nfa_gdp |

## B6-F251 The real-time Sahm rule lifts Treasuries

`AF-a9f304b84859b03f` · sign **+** · informational

**Mechanism.** When the three-month average unemployment rate rises half a point above its twelve-month low, a recession has usually begun. Markets price easing gradually as later data confirm it, so Treasuries rally over the following months after the indicator crosses.

**Counterparty.** Investors who wait for official recession dating or Fed confirmation.

**Why it should persist.** Recessions are declared late; the indicator is simple but easy to dismiss.

**Kill condition.** Treasuries do not rally after crossings forward, or the labour-force dynamics that make the rule work change (for example, immigration-driven rises in unemployment).

**Tail exposure.** Long duration after crossings; false signals in stagflation are the loss case.

**Data.** FRED SAHMREALTIME (public, real-time by construction).

**Near existing work.** B2-F77 (jobless claims) is the weekly version of labour-market news.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_UST4+U_UST2 | series_ts | transform=level | ladder: lookback [1, 2, 3]; max_age_days [35, 45]; threshold [0.3, 0.4, 0.5, 0.6, 0.8] | sahm_realtime |

## B6-F252 Gulf hurricane landfalls lift gasoline

`AF-8d372c320d11d997` · sign **+** · informational

**Mechanism.** A hurricane landfall on the Gulf coast shuts refineries for days to weeks, cutting gasoline output while crude production restarts sooner. Gasoline futures keep rising after landfall as outage estimates grow.

**Counterparty.** Participants who underestimate refinery outage durations.

**Why it should persist.** Damage assessments arrive slowly.

**Kill condition.** No post-landfall strength forward, or Gulf refining's share of US capacity falls sharply.

**Tail exposure.** Long gasoline after landfalls; demand destruction can dominate.

**Data.** NHC landfall advisories (record source, public).

**Near existing work.** B2-F98 (shut-ins) trades crude and gas on production data.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_RB1B | event_window | anchor_rule=availability, event_source=hurricane_landfalls, instruments={'gulf': 'RB'} | ladder: entry_delay_sessions [0, 1, 2, 3, 5, 7, 10]; hold_sessions [2, 3, 5, 7, 10, 15, 20, 30, 40, 60] | hurricane_landfalls |

## B6-F253 Leveraged ETF rebalancing reverses overnight

`AF-c4d515c573b2a9ce` · sign **-** · flow

**Mechanism.** Leveraged and inverse ETFs must trade in the direction of the day's move near the close to keep their leverage. Large rebalancing demand pushes the settlement too far, and the move partly reverses the next day.

**Counterparty.** Leveraged ETFs that rebalance mechanically at the close.

**Why it should persist.** Fund mechanics; demand is known in advance from AUM and the day's move.

**Kill condition.** No next-day reversal of large rebalancing days forward, or leveraged commodity ETF assets shrink below a level that moves settlements.

**Tail exposure.** Fading large moves; news that continues is the loss case.

**Data.** Estimated rebalancing demand from ETF holdings and settlements (derived runner-side; history unverified).

**Near existing work.** B3-F185 (abnormal-volume moves) is the unconditional reversal; this conditions on a named flow.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_LEVETF3 | series_ts | transform=level | ladder: lookback [1]; max_age_days [2, 3, 4]; threshold [0.001, 0.002, 0.005, 0.01, 0.02] | levetf_rebalance |

## B6-F254 India's gold import duty moves world demand

`AF-3ad8cefa62780245` · sign **-** · structural · parent B4-F212

**Mechanism.** India's import duty sets the local premium on gold. A duty cut lowers the local price and lifts imports; a hike curbs them. World prices adjust over the following weeks as import data confirm the change.

**Counterparty.** Indian importers and households whose demand responds to the local price.

**Why it should persist.** India's share of physical demand; duty changes recur.

**Kill condition.** No post-change drift forward, or smuggling makes the official duty irrelevant to demand.

**Tail exposure.** Long gold after cuts, short after hikes.

**Data.** Budget and CBIC notifications (public). A hike (positive change) predicts lower prices, so the sign is minus.

**Near existing work.** B4-F212 (rupee gold price) is the currency channel of the same demand.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| gold_daily | U_GOLDONLY1 | series_ts | transform=level | ladder: lookback [1]; max_age_days [10, 20, 30, 45, 60]; threshold [0.0, 0.5, 1.0, 2.0] | india_gold_duty |

## B6-F255 Ivory Coast farmgate prices steer cocoa supply

`AF-372ea4f1bf1e84e9` · sign **-** · structural

**Mechanism.** A higher official farmgate price raises farmers' incentive to sell through official channels and to tend trees, and reduces smuggling, so supply rises and world prices fall over the season. A lower price does the opposite.

**Counterparty.** Market participants who price the announcement as news about demand rather than supply.

**Why it should persist.** Ivory Coast's share of world supply.

**Kill condition.** Cocoa does not move against farmgate changes forward, or the farmgate system is abolished.

**Tail exposure.** Short cocoa after increases; weather shocks dominate.

**Data.** Conseil du Cafe-Cacao announcements (public).

**Near existing work.** B2-F101 (port arrivals) measures the supply outcome.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_CC1 | series_ts | transform=level | ladder: lookback [1]; max_age_days [20, 40, 60, 90, 120]; threshold [0.0, 5.0, 10.0, 20.0] | ci_farmgate |

## B6-F256 Markets underreact to OPEC quota changes

`AF-661a12a70b96340e` · sign **-** · informational

**Mechanism.** A cut in the OPEC+ production target removes supply over the following months. Markets discount announced cuts because compliance is uncertain, and prices drift as compliance data confirm them.

**Counterparty.** Participants who discount OPEC announcements until production data arrive.

**Why it should persist.** Compliance uncertainty recurs.

**Kill condition.** No post-decision drift forward, or OPEC+ loses control of marginal supply.

**Tail exposure.** Long crude after cuts; demand shocks are the loss case.

**Data.** OPEC press releases (public). A cut (negative change) predicts higher prices, so the sign is minus.

**Near existing work.** B1-F18 (announcement premium) holds through OPEC meetings whatever the outcome; this reads the decision.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_CRUDE2 | series_ts | transform=level | ladder: lookback [1]; max_age_days [10, 20, 40, 60, 90]; threshold [0.0, 100.0, 300.0, 500.0, 1000.0] | opec_quota_change |

## B6-F257 Futures converge towards the FOMC dots

`AF-9cc53aec33aea072` · sign **-** · informational

**Mechanism.** When the FOMC's median projection for next year's rate is above what fed funds futures price, the committee is signalling a path the market doubts. Over the following months futures move part of the way towards the dots as the committee follows through.

**Counterparty.** Investors who discount the committee's projections.

**Why it should persist.** Credibility disputes between markets and the Fed recur.

**Kill condition.** Futures do not move towards the dots forward, or the Fed stops publishing them.

**Tail exposure.** Short fed funds futures when dots are above; policy U-turns are the loss case.

**Data.** SEP medians (public) and fed funds futures on SEP days (Norgate, runner-side). A positive gap (dots above futures) predicts falling futures prices, so the sign is minus.

**Near existing work.** B4-F207 (the fed funds futures premium) trades the same contract on payrolls; B3-F141 uses ZQ as a driver.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_ZQ1 | series_ts | transform=level | ladder: lookback [1]; max_age_days [20, 40, 60, 90]; threshold [0.0, 0.1, 0.25, 0.5] | sep_dots_gap |

## B6-F258 Grains underreact to WASDE ending-stocks revisions

`AF-451c3c1a6966aa94` · sign **-** · informational

**Mechanism.** A downward revision of US ending stocks tightens the balance sheet. Grain prices adjust over the weeks after the report rather than at once, because traders wait for private estimates and export data to confirm it.

**Counterparty.** Traders who discount USDA revisions until confirmed.

**Why it should persist.** USDA estimates are revised often, which teaches traders to wait.

**Kill condition.** Full adjustment on report day forward.

**Tail exposure.** Long grains after downward revisions.

**Data.** WASDE reports (public). A downward revision (negative) predicts higher prices, so the sign is minus.

**Near existing work.** B1-F18 (WASDE announcement premium) holds through the report whatever it says; this reads the report.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_WASDE3 | series_ts | transform=level | ladder: lookback [1]; max_age_days [5, 10, 15, 20, 30]; threshold [0.0, 0.5, 1.0, 2.0, 3.0] | wasde_stocks_revision |

## B6-F259 Tariffs on US soybeans keep weighing on prices

`AF-ff4175d6a3796a66` · sign **-** · structural

**Mechanism.** A tariff on US soybeans by a major importer shifts its purchases to Brazil and Argentina, and US exporters must discount to clear the surplus. Prices keep falling for weeks after the announcement as cancellations show up.

**Counterparty.** US holders of unsold soybeans who must discount.

**Why it should persist.** Trade disputes recur; export sales data lag.

**Kill condition.** No post-announcement drift forward, or tariffs are reversed within days (the loss case).

**Tail exposure.** Short soybeans after tariff announcements; a quick trade deal is the stress loss.

**Data.** USTR and MOFCOM announcements (record source; collection rule to be documented).

**Near existing work.** B4-F227 (export bans) is the exporter-side analogue with the opposite sign.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_ZS_ONLY | event_window | anchor_rule=availability, event_source=tariff_events, instruments={'soybeans': 'ZS'} | ladder: entry_delay_sessions [0, 1, 2, 3, 5, 7, 10]; hold_sessions [2, 3, 5, 7, 10, 15, 20, 30, 40, 60] | tariff_events |

## Data sources

| id | what | frequency | availability | licence | engine reads it today |
|---|---|---|---|---|---|
| ci_farmgate | change in Ivory Coast's official cocoa farmgate price for the coming season (per cent), dated on the announcement | irregular | release_dates | public | no |
| hurricane_landfalls | dates of hurricane landfalls on the US Gulf coast between Corpus Christi and Mobile (category 1 or above) | irregular | release_dates | public | no |
| india_gold_duty | change in India's effective gold import duty (percentage points), dated on the announcement, zero otherwise | irregular | release_dates | public | no |
| levetf_rebalance | estimated end-of-day rebalancing demand of leveraged and inverse commodity ETFs per future (gamma times AUM times the day's return), as a share of open interest; derived from published ETF holdings and Norgate settlements (runner-side) | daily | daily_lag | unknown | no |
| nfa_gdp | net foreign asset position as a share of GDP per country (IMF IIP or Lane-Milesi-Ferretti), as published before each observation (first release, annual or quarterly) | quarterly | release_dates | public | no |
| opec_quota_change | change in the OPEC+ aggregate production target (thousand barrels per day), dated on the decision | irregular | release_dates | public | no |
| sahm_realtime | real-time Sahm-rule recession indicator (FRED SAHMREALTIME), percentage points | monthly | release_dates | public | no |
| sep_dots_gap | median FOMC dot for the end of next year minus the fed funds futures rate for the same date, on each SEP release day | irregular | release_dates | licensed | no |
| tariff_events | announcements of tariffs or retaliatory tariffs that cover US soybeans, with dates | irregular | release_dates | public | no |
| wasde_stocks_revision | revision of the US ending-stocks estimate in each WASDE versus the previous report, as a share of use, for corn, soybeans and wheat | monthly | release_dates | public | no |
