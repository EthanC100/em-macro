# Batch 02: family cards (generated)

Generated from `manhattan/families/batch_02.yaml` by `python -m manhattan.families.census ... --write`. Edit the YAML, never this file.

**Channel: adaptive.** Written by a Claude session outside the isolated blind environment, without access to any outcome. Every family here carries **zero evidential weight on reserve history** (PROTOCOL_v3.1 section 5.3); its forward record after its own freeze carries weight. Nothing is frozen.

## B2-F51 Tokyo gotobi importer dollar demand

`AF-630c904a593e4f8f` · sign **-** · flow

**Mechanism.** Japanese importers settle trade bills on the 5th, 10th, 15th, 20th and 25th and at month end ("gotobi"), buying dollars at the Tokyo 09:55 fix. Concentrated dollar buying weakens the yen into the fix on those days.

**Counterparty.** Japanese corporates who settle on a conventional calendar and buy at the fix whatever the price.

**Why it should persist.** Settlement conventions are embedded in commercial contracts and bank practice.

**Kill condition.** No gotobi weakness in forward observation, or settlement moves away from fixed dates.

**Tail exposure.** Short yen for a session or two on about six days a month; a risk-off yen rally is the loss case.

**Data.** Calendar only (rule anchor gotobi; preceding business day).

**Near existing work.** Same currency as B1-F12 (fiscal year end) with a different calendar and flow.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_JPY1 | scheduled_window | anchor=gotobi, instruments=all | ladder: entry_sessions [0, 1, 2]; exit_offset [0, 1]; reversal_sessions [0, 1, 2] | calendar_only |

## B2-F52 Official intervention signals the direction of policy

`AF-063037a5b35b37a2` · sign **+** · informational

**Mechanism.** When a central bank intervenes, it reveals its preferred direction for the currency and its willingness to use reserves and policy to get there. Markets underweight the signal at first, and the currency keeps moving in the intervention's direction in the following weeks.

**Counterparty.** Investors positioned against the central bank who unwind gradually.

**Why it should persist.** Central banks intervene for policy reasons and repeat; the signalling channel needs only that they persist.

**Kill condition.** Currencies revert after intervention (it fails) in forward observation.

**Tail exposure.** Long currencies defended by intervention; a failed defence (devaluation) is the tail.

**Data.** Published intervention amounts where they exist (licence and lags differ by country).

**Near existing work.** B1-F13 has official reserve accumulation resisting appreciation. That is a different reading of official flows; review the two together.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_EMFX_INTV5 | series_ts | transform=level | ladder: lookback [1, 2, 3, 5, 10]; max_age_days [5, 10, 20, 30, 45, 60]; threshold [0.0, 0.0001, 0.0005, 0.001, 0.002] | fx_intervention |

## B2-F53 Currencies underreact to current-account improvements

`AF-a2759e1008e4cc71` · sign **+** · informational

**Mechanism.** An improving current account reduces a country's need for foreign financing. FX investors update slowly from noisy quarterly releases, so the currency appreciates over the following months after improvements.

**Counterparty.** Investors who discount slow-moving external data.

**Why it should persist.** Quarterly data are noisy and late; attention concentrates on higher-frequency news.

**Kill condition.** No drift after releases in forward observation.

**Tail exposure.** Long currencies with improving balances; improvement through import collapse in a recession is the case where it fails.

**Data.** Current account first releases (quarterly; vintages needed).

**Near existing work.** None.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_EMFX_IT10+U_EMFX_IT5 | series_ts | transform=change | ladder: lookback [1, 2, 4]; max_age_days [30, 60, 95, 130]; threshold [0.0, 0.1, 0.25, 0.5, 1.0] | current_account |
| fx_daily | U_G10FX9+U_G10FX_CORE4 | series_ts | transform=change | ladder: lookback [1, 2, 4]; max_age_days [30, 60, 95, 130]; threshold [0.0, 0.1, 0.25, 0.5, 1.0] | current_account |

## B2-F54 Currencies follow domestic activity news

`AF-9026ace5034f743e` · sign **+** · informational

**Mechanism.** Stronger industrial production raises expected growth and the expected policy rate. FX investors absorb monthly activity data with a lag, so currencies follow activity surprises over the following weeks.

**Counterparty.** Investors with limited attention to monthly activity data across many countries.

**Why it should persist.** Information processing costs across many countries.

**Kill condition.** No drift after releases forward.

**Tail exposure.** Moderate.

**Data.** Industrial production first releases (vintages needed).

**Near existing work.** G12_econ_momentum (trials) used macro momentum on sovereign bonds; this is a currency hypothesis on one release. Flag for review.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_EMFX_IT10+U_EMFX_IT5 | series_ts | transform=change | ladder: lookback [1, 2, 3, 6]; max_age_days [10, 20, 35, 50]; threshold [0.0, 0.5, 1.0, 2.0, 3.0] | industrial_production |

## B2-F55 Remittance peaks support recipient currencies

`AF-feba5562f9038078` · sign **+** · flow

**Mechanism.** Migrant workers send more money home before Mother's Day, Christmas and the school year. Recipients convert it into local currency, so the peso and the Philippine peso get seasonal support before those dates.

**Counterparty.** Households converting remittances regardless of the exchange rate.

**Why it should persist.** Cultural calendars; remittances are large relative to FX turnover in these markets.

**Kill condition.** No seasonal support in forward observation.

**Tail exposure.** Long MXN and PHP for a few weeks a year.

**Data.** Rule calendar of remittance peaks (record source).

**Near existing work.** None.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_EMFX_REMIT2 | scheduled_window | anchor=record:remittance_peak_dates, instruments=all | ladder: entry_sessions [2, 5, 7, 10, 15, 20, 25, 30]; exit_offset [0, 1, 2, 5, 10]; reversal_sessions [0, 5, 10, 15, 20] | remittance_peak_dates |

## B2-F56 Mining tax payments support the Chilean and Peruvian pesos

`AF-899789206d638b3b` · sign **+** · flow

**Mechanism.** Mining companies earn dollars and pay their annual income taxes in local currency on statutory dates. They sell dollars in the days before those dates, which supports the currency.

**Counterparty.** Miners converting for statutory payments regardless of price.

**Why it should persist.** Tax law fixes the dates and the currency of payment.

**Kill condition.** No pre-deadline strength forward.

**Tail exposure.** Long CLP and PEN a few weeks a year.

**Data.** Statutory payment dates (record source, rule-generated).

**Near existing work.** A01 (Mexican tax deadlines, PR #115) uses the same mechanism on MXN. This family is a different country and taxpayer; flag the pair.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_EMFX_MINE2 | scheduled_window | anchor=record:mining_tax_dates, instruments=all | ladder: entry_sessions [2, 5, 7, 10, 15, 20, 25, 30]; exit_offset [0, 1, 2, 5, 10]; reversal_sessions [0, 5, 10, 15, 20] | mining_tax_dates |

## B2-F57 Heavy external amortisations weaken the currency

`AF-31f566ebca8ad80b` · sign **-** · flow

**Mechanism.** In months with large scheduled external-debt repayments, borrowers who cannot roll over must buy foreign currency. The schedule is published but its FX impact is spread over the month and not fully pre-positioned.

**Counterparty.** Domestic borrowers that must buy dollars to repay on contractual dates.

**Why it should persist.** Amortisation schedules are contractual; rollover risk varies with conditions.

**Kill condition.** No weakness in heavy months forward.

**Tail exposure.** Short currencies in heavy months; easy rollover conditions are the loss case.

**Data.** Central bank external-debt-service schedules (availability and licence unknown).

**Near existing work.** None.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_EMFX_EXTD4 | series_ts | transform=level | ladder: lookback [1]; max_age_days [20, 30, 40, 50]; threshold [0.01, 0.02, 0.03, 0.05, 0.08] | ext_debt_service |

## B2-F58 Oil importers' currencies lag oil price rises

`AF-2724fd3a19cf1a22` · sign **-** · flow

**Mechanism.** A rise in crude prices raises the oil import bill of India, Turkey, Korea, Thailand and the Philippines. Importers' dollar demand rises over the following weeks as cargoes are paid, so their currencies weaken after oil rallies.

**Counterparty.** Oil importers who buy dollars when cargoes are paid, not when prices move.

**Why it should persist.** Payment terms create a lag between price moves and dollar demand.

**Kill condition.** No lag forward (currencies move with oil the same day).

**Tail exposure.** Short importer currencies after oil rallies.

**Data.** WTI spot (EIA, public).

**Near existing work.** B1-F05 is the exporter side through terms-of-trade indices. Different universe and driver.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_EMFX_OILM5 | series_ts | transform=change | ladder: lookback [5, 10, 15, 21, 42, 63]; max_age_days [4, 7]; threshold [0.0, 1.0, 2.0, 4.0, 6.0, 8.0] | wti_spot |

## B2-F59 Dollar liquidity drains strengthen the dollar

`AF-ceb63cc924a6f490` · sign **+** · structural

**Mechanism.** When bank reserves at the Fed fall (balance-sheet runoff, a rising Treasury cash balance), dollar liquidity tightens for global borrowers. The dollar strengthens over the following weeks, especially against currencies that depend on dollar funding.

**Counterparty.** Global dollar borrowers who must pay up for scarcer dollars.

**Why it should persist.** Dollar funding dependence of the world economy is structural.

**Kill condition.** Reserve changes have no relation to the dollar forward.

**Tail exposure.** Direction set by liquidity; policy reversals are the loss case.

**Data.** H.4.1 reserve balances (weekly, public). A rise in reserves predicts a weaker dollar (long foreign currencies).

**Near existing work.** B2-F60 (funding stress) is related; it uses price-based stress rather than quantities.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_G10FX9+U_G10FX_CORE4 | series_ts | transform=change | ladder: lookback [1, 2, 4, 8, 13]; max_age_days [8, 15]; threshold [0.0, 0.01, 0.02, 0.04, 0.06] | h41 |
| fx_daily | U_EMFX_DEBT8+U_EMFX_DEBT4 | series_ts | transform=change | ladder: lookback [1, 2, 4, 8, 13]; max_age_days [8, 15]; threshold [0.0, 0.01, 0.02, 0.04, 0.06] | h41 |

## B2-F60 Funding stress strengthens the dollar against EM

`AF-76d791ad5178c1b7` · sign **-** · flow

**Mechanism.** When unsecured dollar funding becomes expensive (commercial paper over bills widens, or central banks draw on Fed swap lines), leveraged holders of EM assets deleverage over days to weeks and buy dollars to repay.

**Counterparty.** Leveraged holders of EM assets who must cut positions when funding costs rise.

**Why it should persist.** Leverage and funding fragility recur across cycles.

**Kill condition.** Stress indicators stop leading EM currency weakness forward.

**Tail exposure.** Short EM currencies when stress rises; a policy rescue (rate cuts, swap lines) is the loss case.

**Data.** Fed CP rates and T-bills (public), H.4.1 liquidity swaps (public).

**Near existing work.** B2-F59 (reserve quantities). B1-F02 (quarter-end funding) is calendar-only.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_EMFX_DEBT8+U_EMFX_DEBT4 | series_ts | transform=change | ladder: lookback [5, 10, 21, 42]; max_age_days [4, 7]; threshold [0.0, 0.05, 0.1, 0.2, 0.3] | cp_spread |
| fx_daily | U_EMFX_DEBT8+U_EMFX_DEBT4 | series_ts | transform=change | ladder: lookback [1, 2, 4, 8]; max_age_days [8, 15]; threshold [0.0, 1.0, 5.0, 10.0, 25.0] | h41 |

## B2-F61 Japanese foreign-bond buying weakens the yen

`AF-d54cf9bf32f7feb7` · sign **-** · flow · parent B1-F08

**Mechanism.** Japanese investors buy foreign bonds with yen, often unhedged at the margin. Their weekly net purchases are persistent and still partly to be executed when published, so the yen weakens after heavy buying weeks.

**Counterparty.** Liquidity providers absorbing persistent outflows.

**Why it should persist.** Allocation decisions of Japanese institutions are made in plans executed over months.

**Kill condition.** Flows follow rather than lead the yen forward.

**Tail exposure.** Short yen after outflows; repatriation in crises is the loss case.

**Data.** MoF weekly portfolio flows (public).

**Near existing work.** B1-F08 has the same mechanism (portfolio flows persist) for flows into EM; parent B1-F08.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_JPY1 | series_ts | transform=level | ladder: lookback [1, 2, 4, 8, 13]; max_age_days [8, 15]; threshold [0.0, 200.0, 500.0, 1000.0, 2000.0] | jp_mof_flows |

## B2-F62 Asian currencies follow the CNY fixing signal

`AF-b4f2bec489f11274` · sign **+** · informational

**Mechanism.** The PBoC's daily central parity, set away from the previous close, signals the authorities' preference for the renminbi. Asian currencies that trade as renminbi proxies follow the signal over the following sessions.

**Counterparty.** Investors who use the regional proxies and update to the signal gradually.

**Why it should persist.** The fixing mechanism and the region's trade linkages to China.

**Kill condition.** No follow-through after fixing surprises forward.

**Tail exposure.** Moderate.

**Data.** PBoC parity and onshore close (licence unknown). A parity stronger than the close predicts stronger regional currencies.

**Near existing work.** None.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_EMFX_CNY4 | series_ts | transform=level | ladder: lookback [1, 2, 3, 5, 10]; max_age_days [3, 5]; threshold [0.0, 0.05, 0.1, 0.2, 0.3] | cny_fix_gap |

## B2-F63 Norges Bank's pre-announced krone purchases

`AF-d5c721a0270c0b81` · sign **+** · flow

**Mechanism.** Norges Bank announces each month how many krone it will buy or sell every day on behalf of the government (petroleum revenue transfers). The announced daily amount is a predictable flow that moves the krone in its direction over the month.

**Counterparty.** The central bank acting for the government, with no price objective.

**Why it should persist.** The fiscal rule and the transfer mechanism are institutional.

**Kill condition.** The announced amount does not predict the month's NOK move forward.

**Tail exposure.** Long or short NOK for a month; oil shocks dominate.

**Data.** Monthly announcements by Norges Bank (public).

**Near existing work.** None.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_NOK1 | series_ts | transform=level | ladder: lookback [1, 2, 3]; max_age_days [25, 35]; threshold [0.0, 100.0, 300.0, 600.0, 1000.0, 1500.0] | norges_fx |

## B2-F64 SNB franc sales show up in sight deposits

`AF-4f9ba6201333724b` · sign **-** · structural · parent B1-F13

**Mechanism.** When the SNB sells francs to cap appreciation, sight deposits at the SNB rise. The intervention is persistent, so the franc underperforms after weeks of rising sight deposits.

**Counterparty.** The SNB, which pursues a policy objective regardless of trading profit.

**Why it should persist.** The SNB's exchange-rate policy changes slowly.

**Kill condition.** No relation forward, or the SNB abandons intervention.

**Tail exposure.** Short CHF; abandonment of a floor (January 2015) is the extreme tail. Declare it as the stress loss.

**Data.** SNB weekly sight deposits (public).

**Near existing work.** Same mechanism as B1-F13 (official resistance through reserves) in a G10 currency; parent B1-F13.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_CHF1 | series_ts | transform=change | ladder: lookback [1, 2, 4, 8, 13]; max_age_days [8, 15]; threshold [0.0, 0.5, 1.0, 2.0, 4.0] | snb_sight_deposits |

## B2-F65 Australian fiscal-year-end repatriation

`AF-f6dabc0c4591ba34` · sign **+** · flow · parent B1-F12

**Mechanism.** Australian companies and funds repatriate foreign income and realise positions before the 30 June fiscal year end. The Australian dollar is supported in the weeks before and the flow reverses after.

**Counterparty.** Australian institutions with fiscal-year accounting objectives.

**Why it should persist.** Accounting calendars.

**Kill condition.** No June pattern forward.

**Tail exposure.** One window a year.

**Data.** Calendar only (rule anchor june_end_last_session).

**Near existing work.** Same mechanism as B1-F12 (Japan, March); parent B1-F12.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_AUD1 | scheduled_window | anchor=june_end_last_session, instruments=all | ladder: entry_sessions [2, 5, 7, 10, 15, 20, 25, 30]; exit_offset [0, 1, 2, 5, 10]; reversal_sessions [0, 5, 10, 15, 20] | calendar_only |

## B2-F66 Chilean pensions' hedge changes move the peso

`AF-0a1b0443fe03b111` · sign **+** · flow

**Mechanism.** Chilean pension funds hold large foreign assets and hedge part of them by selling dollars forward. Changes in their published forward position are large, executed over weeks, and move the peso in their direction.

**Counterparty.** Liquidity providers absorbing pension-fund hedging flows.

**Why it should persist.** Pension regulation and fund sizes are structural.

**Kill condition.** Hedge changes do not lead CLP forward.

**Tail exposure.** Moderate.

**Data.** Superintendencia de Pensiones weekly forward positions (public). An increase in net USD sales predicts a stronger peso.

**Near existing work.** B1-F08 (flows persist) is in other markets. This is a single, identified counterparty.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_CLP1 | series_ts | transform=change | ladder: lookback [1, 2, 4, 8, 13]; max_age_days [8, 15]; threshold [0.0, 100.0, 300.0, 600.0, 1000.0] | afp_forwards |

## B2-F67 Tourist season inflows

`AF-5157dae2eca94f6d` · sign **+** · flow

**Mechanism.** Thailand and Turkey earn large services receipts in their peak tourist seasons. Hotels and operators sell foreign currency as visitors arrive, which supports the currency in the weeks after the season starts.

**Counterparty.** Tourism businesses converting receipts on arrival.

**Why it should persist.** Seasons are climatic and cultural.

**Kill condition.** No seasonal support forward.

**Tail exposure.** Long THB and TRY in season; TRY's policy shocks dominate.

**Data.** Season start dates (record source, rule calendar).

**Near existing work.** B2-F55 (remittance peaks) is another seasonal transfer flow, in different currencies.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_EMFX_TOUR2 | scheduled_window | anchor=record:tourism_season_dates, instruments=all | ladder: entry_sessions [0, 2, 5, 10]; exit_offset [5, 10, 20, 30, 40, 60]; reversal_sessions [0, 10, 20] | tourism_season_dates |

## B2-F68 Equity-index weight increases bring currency inflows

`AF-747e4e60b07de3bf` · sign **+** · flow · parent B1-F06

**Mechanism.** When a country's weight in the MSCI Emerging Markets index rises at a review, passive equity funds buy its stocks, and its currency, around the effective date.

**Counterparty.** Passive equity funds that must hold index weights at the effective date.

**Why it should persist.** Index rules; the share of passive EM equity assets.

**Kill condition.** No pre-effective support forward.

**Tail exposure.** Long the currency into the date.

**Data.** MSCI review effective dates and weight changes (record source; licence unknown).

**Near existing work.** Same mechanism as B1-F06 (bond-index inclusion) for equity indices; parent B1-F06.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| fx_daily | U_EMFX_EQIX6 | scheduled_window | anchor=record:equity_index_review_dates, instruments=all | ladder: entry_sessions [0, 1, 2, 3, 4, 5, 7, 10]; exit_offset [0, 1, 2, 3, 5]; reversal_sessions [0, 1, 2, 3, 5, 8] | equity_index_review_dates |

## B2-F69 Bill supply cheapens the front end

`AF-c3abad588a57f7e8` · sign **-** · structural

**Mechanism.** Large net bill issuance absorbs money-fund and bank cash that would otherwise buy short coupons. Two-year yields rise relative to longer maturities in weeks of heavy bill supply.

**Counterparty.** Cash investors with limited capacity who must be paid to absorb supply.

**Why it should persist.** Treasury financing needs and money-fund capacity.

**Kill condition.** No relation between announced bill supply and 2-year futures forward.

**Tail exposure.** Short TU in heavy-supply weeks; a rally on policy news is the loss case.

**Data.** Weekly auction announcements (public).

**Near existing work.** B1-F20 (coupon supply steepens) is about coupons and the curve; this is bills and the front end.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_TU1 | series_ts | transform=level | ladder: lookback [1, 2, 4, 8]; max_age_days [5, 8]; threshold [0.0, 10.0, 25.0, 50.0, 75.0, 100.0] | bill_supply |

## B2-F70 Treasury buybacks richen bought sectors

`AF-c2ba2e4728f61639` · sign **+** · flow · parent B1-F24

**Mechanism.** Scheduled Treasury buybacks retire off-the-run bonds in announced sectors on announced dates. Dealers pre-position, and the bought sectors richen into the operations.

**Counterparty.** The issuer, buying to a schedule.

**Why it should persist.** The programme is policy. History is short (since 2024): evidence will be slow.

**Kill condition.** No pre-operation richening forward.

**Tail exposure.** Long duration a few sessions around operations.

**Data.** Treasury buyback schedules (record source).

**Near existing work.** B1-F24 (official purchase operations) has the same flow from a central bank; parent B1-F24.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_UST_LONG2 | scheduled_window | anchor=record:buyback_dates, instruments=all | ladder: entry_sessions [0, 1, 2, 3, 5]; exit_offset [0, 1]; reversal_sessions [0, 1, 2, 3] | buyback_dates |

## B2-F71 Foreign official demand for Treasuries

`AF-c85ef3fb58e2ab0d` · sign **+** · flow

**Mechanism.** Foreign central banks' reserve managers buy and sell Treasuries for policy reasons (defending or managing their currencies). Their purchases, visible in custody holdings and TIC data, persist and support long Treasuries.

**Counterparty.** Official holders with non-price objectives.

**Why it should persist.** Reserve-management policies change slowly.

**Kill condition.** Custody and TIC changes do not lead Treasury futures forward.

**Tail exposure.** Long duration when officials buy.

**Data.** H.4.1 custody holdings (weekly) and TIC official flows (monthly), public.

**Near existing work.** None.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_UST_LONG2 | series_ts | transform=change | ladder: lookback [1, 2, 4, 8, 13]; max_age_days [8, 15]; threshold [0.0, 5.0, 10.0, 20.0, 40.0] | h41 |
| dm_rates_daily | U_UST_LONG2 | series_ts | transform=level | ladder: lookback [1, 2, 3, 6]; max_age_days [35, 50, 65]; threshold [0.0, 5.0, 10.0, 20.0, 40.0] | tic_official |

## B2-F72 Corporate issuance rate locks cheapen Treasuries

`AF-35470dd023f0a38c` · sign **-** · flow

**Mechanism.** Corporate issuers and the dealers underwriting them hedge pending fixed-rate deals by selling Treasuries (rate locks). In heavy issuance weeks this selling cheapens intermediate Treasuries, which recover when the hedges are lifted at pricing.

**Counterparty.** Issuers and underwriters hedging pipeline rate risk, insensitive to the cost.

**Why it should persist.** Issuance hedging is standard practice.

**Kill condition.** No relation between issuance and Treasuries forward.

**Tail exposure.** Short duration in heavy weeks.

**Data.** Weekly IG issuance volumes (licensed).

**Near existing work.** None.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_UST2 | series_ts | transform=zscore | ladder: lookback [13, 26, 39, 52, 78, 104, 156, 208]; max_age_days [4, 7, 10, 14]; threshold [0.0, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0] | ig_issuance |

## B2-F73 Japanese lifers' investment plans and super-long JGBs

`AF-cc371f9afdf8adfe` · sign **+** · flow

**Mechanism.** Japanese life insurers announce semi-annual investment plans. Plans to add super-long JGBs to match liabilities are executed over the following months, but buying starts around the announcements and the long end richens.

**Counterparty.** Liability-driven insurers with regulatory duration needs.

**Why it should persist.** Solvency regulation (ESR) drives their duration demand.

**Kill condition.** No richening after plan announcements forward.

**Tail exposure.** Long JGBs; BoJ policy shifts are the loss case.

**Data.** Plan announcement dates (record source; press, licence unknown).

**Near existing work.** None.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_JGBSL1 | scheduled_window | anchor=record:jp_lifer_plan_dates, instruments=all | ladder: entry_sessions [0, 1, 2, 3, 5]; exit_offset [0, 2, 5, 10, 15, 20]; reversal_sessions [0, 5] | jp_lifer_plan_dates |

## B2-F74 Collateral demand at balance-sheet dates richens short government paper

`AF-ced4b42f013fa5a2` · sign **+** · structural

**Mechanism.** At quarter and year ends, banks and money funds want high-quality collateral and short government paper to window-dress and meet liquidity ratios. Schatz and 2-year Treasury futures richen into those dates.

**Counterparty.** Banks constrained by snapshot ratios.

**Why it should persist.** Snapshot regulation.

**Kill condition.** No richening into balance-sheet dates forward.

**Tail exposure.** Long short-dated futures a few sessions a quarter.

**Data.** Calendar only.

**Near existing work.** B1-F31 (EM front ends cheapen) and B1-F02 (dollar squeeze) share the anchor; different markets and sign.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_DU1 | scheduled_window | anchor=quarter_end_last_session, instruments=all | ladder: entry_sessions [0, 1, 2, 3, 4, 5, 7, 10]; exit_offset [0, 1, 2, 3, 5]; reversal_sessions [0, 1, 2, 3, 5, 8] | calendar_only |
| dm_rates_daily | U_TU1 | scheduled_window | anchor=year_end_last_session, instruments=all | ladder: entry_sessions [0, 1, 2, 3, 4, 5, 7, 10]; exit_offset [0, 1, 2, 3, 5]; reversal_sessions [0, 1, 2, 3, 5, 8] | calendar_only |

## B2-F75 Syndication concession in euro-area bonds

`AF-3e6a5d9b2bde2e60` · sign **-** · structural · parent B1-F15

**Mechanism.** Euro-area sovereigns announce syndicated deals a few days ahead. Investors and dealers sell existing bonds to make room and the issuer pays a concession; futures cheapen into the syndication and recover after.

**Counterparty.** Issuers who accept a concession for size and certainty.

**Why it should persist.** Syndication practice.

**Kill condition.** Bund, OAT and BTP futures do not cheapen in the sessions between mandate and pricing in forward observation, or sovereigns move most issuance to auctions.

**Tail exposure.** Short duration a few sessions.

**Data.** Mandate announcements (record source).

**Near existing work.** Same mechanism as B1-F15 (auction concession) for syndications; parent B1-F15.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_EGB3 | scheduled_window | anchor=record:syndication_dates, instruments=all | ladder: entry_sessions [0, 1, 2, 3, 4]; exit_offset [0]; reversal_sessions [0, 1, 2, 3, 5] | syndication_dates |

## B2-F76 Oil shocks reprice the front end

`AF-c65a84bd4102d64d` · sign **-** · informational

**Mechanism.** A rise in crude prices raises near-term inflation and the expected policy path. Two-year yields adjust over days as inflation expectations and policy pricing catch up.

**Counterparty.** Investors who update policy expectations slowly.

**Why it should persist.** Gradual learning; energy pass-through takes months.

**Kill condition.** Two-year futures absorb oil moves on the same day, with nothing left in the following sessions, or energy's weight in inflation expectations collapses.

**Tail exposure.** Short TU after oil rallies; growth scares are the loss case.

**Data.** WTI spot (EIA, public).

**Near existing work.** B2-F58 uses the same driver for importers' currencies.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_TU1 | series_ts | transform=change | ladder: lookback [5, 10, 15, 21, 42, 63]; max_age_days [4, 7]; threshold [0.0, 1.0, 2.0, 4.0, 6.0, 8.0] | wti_spot |
| em_rates_daily | U_EMR2Y_OILM5 | series_ts | transform=change | ladder: lookback [5, 10, 15, 21, 42, 63]; max_age_days [4, 7]; threshold [0.0, 1.0, 2.0, 4.0, 6.0, 8.0] | wti_spot |

## B2-F77 Bonds underreact to jobless claims

`AF-f3b6820e903592e8` · sign **+** · informational

**Mechanism.** Rising initial claims are the earliest hard signal of a weakening labour market and of policy easing. Treasuries rally over the following weeks as the signal is confirmed by later data.

**Counterparty.** Investors who wait for the monthly employment report.

**Why it should persist.** Attention concentrates on the monthly report.

**Kill condition.** No drift after claims changes forward.

**Tail exposure.** Long duration when claims rise.

**Data.** DOL weekly claims, four-week average (public).

**Near existing work.** G12_econ_momentum (trials). Flag.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_UST4+U_UST2 | series_ts | transform=zscore | ladder: lookback [13, 26, 39, 52, 78, 104, 156, 208]; max_age_days [4, 7, 10, 14]; threshold [0.0, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0] | jobless_claims |

## B2-F78 Holiday-eve de-risking lifts bonds

`AF-1086a68a1f94b07f` · sign **+** · behavioural

**Mechanism.** Before market holidays, risk managers cut exposure to avoid holding risk through closed sessions. Safe assets are bought and bond futures richen into the holiday eve.

**Counterparty.** Risk-averse holders who pay to reduce exposure before illiquid periods.

**Why it should persist.** Risk limits are applied to calendar exposure.

**Kill condition.** No pre-holiday richening forward.

**Tail exposure.** Long duration a session or two before holidays.

**Data.** Calendar only (rule anchor holiday_eve on the universe's calendar).

**Near existing work.** None.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_UST4+U_UST2 | scheduled_window | anchor=holiday_eve, instruments=all | ladder: entry_sessions [0, 1, 2, 3]; exit_offset [0, 1]; reversal_sessions [0, 1, 2] | calendar_only |

## B2-F79 Fed balance-sheet runoff lifts term premia

`AF-42d6d02df4380514` · sign **+** · risk_premium

**Mechanism.** When the Fed's securities holdings shrink, private investors must absorb more duration and are paid a higher term premium. Long Treasury futures cheapen in periods of runoff and richen in periods of purchases.

**Counterparty.** Private duration holders with limited risk capacity.

**Why it should persist.** Preferred-habitat limits to arbitrage.

**Kill condition.** SOMA changes do not lead long futures forward.

**Tail exposure.** Long duration during purchases; policy reversal is the loss case.

**Data.** H.4.1 SOMA holdings (public).

**Near existing work.** B1-F20 (coupon supply) is the issuer side of the same duration-supply channel; flag.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_UST_LONG2 | series_ts | transform=change | ladder: lookback [1, 2, 4, 8, 13, 26]; max_age_days [8, 15]; threshold [0.0, 10.0, 25.0, 50.0, 100.0] | h41 |

## B2-F80 US-Bund spread converges

`AF-cca7efe55409c083` · sign **+** · structural

**Mechanism.** Global bond investors arbitrage the 10-year spread between Treasuries and Bunds, after hedging, when it moves far from its recent range. The spread therefore mean-reverts over weeks.

**Counterparty.** Domestic investors in each market whose demand is home-biased and temporary dislocations' sources.

**Why it should persist.** Home bias and hedging costs limit arbitrage to slow-moving global investors.

**Kill condition.** The spread trends (policy divergence) without reverting forward.

**Tail exposure.** Long TY / short RX when the US spread is wide; diverging policy cycles are the loss case.

**Data.** The driver is the z-score of the 10-year US minus German government yield spread (H.15 and Bundesbank, public). Legs are approximate duration weights.

**Near existing work.** B1-F22 (asynchronous closes) uses the same pair for a different effect.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_USDE2 | spread_ts | driver=us_de_10y, transform=zscore, legs TY:1.0, RX:-1.0 | ladder: lookback [21, 42, 63, 126, 189, 252, 378, 504]; max_age_days [3, 4, 6]; threshold [0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 2.5] | us_de_10y |

## B2-F81 The belly of the curve mean-reverts

`AF-708a3348e182b791` · sign **+** · structural

**Mechanism.** Dealers and relative-value funds supply liquidity in the 5-year sector against the 2- and 10-year sectors. When supply or flows cheapen the belly relative to the wings, their capital brings the butterfly back.

**Counterparty.** Flows that dislocate one sector (supply, hedging) and pay relative-value capital to absorb them.

**Why it should persist.** Segmented demand by maturity; arbitrage capital is limited.

**Kill condition.** The butterfly trends forward.

**Tail exposure.** Long FV against TU and TY; policy repricing of the belly is the loss case.

**Data.** The driver is the z-score of 2 x 5y - 2y - 10y yields (H.15, public). Legs are approximate duration weights.

**Near existing work.** None.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_FLY3 | spread_ts | driver=ust_fly_h15, transform=zscore, legs FV:2.0, TU:-2.0, TY:-0.6 | ladder: lookback [21, 42, 63, 126, 189, 252, 378, 504]; max_age_days [3, 4, 6]; threshold [0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 2.5] | ust_fly_h15 |

## B2-F82 US fiscal slippage steepens the curve

`AF-55dd0b21c6cc0938` · sign **-** · risk_premium · parent B1-F29

**Mechanism.** A widening 12-month federal deficit raises expected issuance and fiscal risk premia, which load on long maturities. The curve steepens over the following weeks.

**Counterparty.** Long-bond holders who reprice fiscal risk slowly.

**Why it should persist.** Fiscal data are noisy and monthly.

**Kill condition.** No steepening after deteriorations forward.

**Tail exposure.** Steepener; flight to quality flattens.

**Data.** Monthly Treasury Statement (public). The series is the balance as a share of GDP; a fall (deterioration), with sign minus, gives the steepener.

**Near existing work.** Same mechanism as B1-F29 (EM fiscal slippage) in the US; parent B1-F29. B1-F20 (coupon supply) is related through issuance.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_UST4 | spread_ts | driver=us_fiscal, transform=change, legs TU:4.0, TY:-1.0 | ladder: lookback [1, 2, 3, 6]; max_age_days [35, 50, 70]; threshold [0.0, 0.1, 0.2, 0.4] | us_fiscal |

## B2-F83 Tax-date liquidity drains cheapen the front end

`AF-04235dffecea0fc2` · sign **-** · structural

**Mechanism.** On US tax dates, payments move cash from banks and money funds into the Treasury's account at the Fed, draining reserves and money-market liquidity. Two-year futures cheapen into the dates and recover after.

**Counterparty.** Cash investors who lose liquidity on tax dates.

**Why it should persist.** Tax dates are statutory.

**Kill condition.** Two-year futures show no cheapening into tax dates forward, or the Treasury's account stops absorbing tax receipts from reserves (for example under ample-reserve regimes where drains do not move rates).

**Tail exposure.** Short TU a few sessions five times a year.

**Data.** Calendar only (rule anchor us_tax_15).

**Near existing work.** B1-F17 uses the 15th for coupon reinvestment with the opposite sign on a wider universe; the windows overlap in five months. Flag the pair.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_TU1 | scheduled_window | anchor=us_tax_15, instruments=all | ladder: entry_sessions [0, 1, 2, 3, 4, 5, 7, 10]; exit_offset [0, 1, 2, 3, 5]; reversal_sessions [0, 1, 2, 3, 5, 8] | calendar_only |

## B2-F84 Reserve requirement cuts lift local bonds

`AF-e7c691e968feebcd` · sign **-** · flow

**Mechanism.** A cut in required reserves frees bank liquidity, much of which buys local government bonds. The demand arrives over weeks after the decision.

**Counterparty.** Banks redeploying freed liquidity mechanically.

**Why it should persist.** Banks' balance-sheet composition rules.

**Kill condition.** No rally after cuts forward.

**Tail exposure.** Long local duration after cuts.

**Data.** Reserve requirement ratios (public). A cut (negative change) predicts a rally, so the sign is minus.

**Near existing work.** B1-F26 (easing cycles) is about policy rates.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| em_rates_daily | U_EMR5Y9+U_EMR5Y4 | series_ts | transform=change | ladder: lookback [1, 2]; max_age_days [20, 40, 60, 90, 120]; threshold [0.0, 0.25, 0.5, 1.0] | rrr_changes |

## B2-F85 Real-yield value across EM local markets

`AF-3cf9097d52d85da3` · sign **+** · risk_premium

**Mechanism.** High real yields compensate investors for inflation and policy risk that, on average, does not materialise in full. Receiving the markets with the highest real yields against the lowest earns the premium.

**Counterparty.** Domestic savers in high-inflation-risk markets who demand a premium.

**Why it should persist.** Inflation risk premia are compensation for risk.

**Kill condition.** No premium forward after the core hedge.

**Tail exposure.** Long the highest-real-yield markets; inflation crises are the tail.

**Data.** Constructed real yields (licence unknown). Close to the value and carry core factors, which the protocol hedges.

**Near existing work.** G05_sovereign_fair_value (trials) modelled fair value in sovereigns. Flag.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| em_rates_daily | U_EMR5Y9+U_EMR5Y4 | series_xs | transform=level | ladder: lookback [1, 5, 10, 21, 42, 63]; max_age_days [4, 7]; n_long [1, 2, 3, 4] | em_real_5y |

## B2-F86 Currency weakness feeds into front-end rates

`AF-ee882952a84b7818` · sign **+** · informational

**Mechanism.** A falling currency raises import prices and expected inflation, so the central bank is expected to tighten. Front-end rates rise over the following weeks as pass-through becomes visible.

**Counterparty.** Investors who wait for inflation data to confirm pass-through.

**Why it should persist.** Pass-through takes months; policy reacts with a lag.

**Kill condition.** No lagged front-end move forward.

**Tail exposure.** Paying 2-year rates after depreciation; a dovish central bank is the loss case.

**Data.** EM spot (public), in USD per local unit; a fall predicts paying, so with sign plus the position is long duration after appreciation.

**Near existing work.** B1-F30 (inflation news) acts through released inflation; this through the currency.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| em_rates_daily | U_EMR2Y9+U_EMR2Y4 | series_ts | transform=change | ladder: lookback [5, 10, 21, 42, 63]; max_age_days [4, 7]; threshold [0.0, 0.01, 0.02, 0.03, 0.05] | em_fx_spot |

## B2-F87 Eurobond issuance relieves local supply

`AF-7e877afe65c04122` · sign **+** · structural

**Mechanism.** When a sovereign raises money in hard currency, it needs to issue less local debt. Local bonds richen in the weeks after a Eurobond is priced.

**Counterparty.** Local investors who face less supply.

**Why it should persist.** Financing mixes are decided by debt managers.

**Kill condition.** No local richening after issues forward.

**Tail exposure.** Long local duration after issues.

**Data.** Eurobond pricing dates (record source; licence unknown).

**Near existing work.** None.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| em_rates_daily | U_EMR5Y_EB5 | event_window | anchor_rule=availability, event_source=em_eurobond_dates, instruments={'MXN5Y': 'MXN5Y', 'COP5Y': 'COP5Y', 'ZAR5Y': 'ZAR5Y', 'PLN5Y': 'PLN5Y', 'HUF5Y': 'HUF5Y'} | ladder: entry_delay_sessions [0, 1, 2, 3, 5, 7, 10]; hold_sessions [2, 3, 5, 7, 10, 15, 20, 30, 40, 60] | em_eurobond_dates |

## B2-F88 Investment-grade upgrades bring index-eligible inflows

`AF-3487d001af2e5a90` · sign **+** · flow

**Mechanism.** An upgrade into investment grade makes a sovereign's bonds eligible for mandates that require it. New buyers arrive over weeks after the upgrade, richening local bonds and supporting the currency.

**Counterparty.** Mandate-constrained investors who can buy only after the upgrade.

**Why it should persist.** Rating-based mandates.

**Kill condition.** No post-upgrade drift forward.

**Tail exposure.** Long after upgrades; rare events mean slow evidence.

**Data.** Upgrades into investment grade with timestamps (record source).

**Near existing work.** B1-F03 is the mirror-image event (forced selling after downgrades) with the same sign of position; not a mirror pair under S13 (different events).

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| em_rates_daily | U_EMR5Y9+U_EMR5Y4 | event_window | anchor_rule=availability, event_source=rating_upgrades_ig, instruments={'BRL5Y': 'BRL5Y', 'MXN5Y': 'MXN5Y', 'CLP5Y': 'CLP5Y', 'COP5Y': 'COP5Y', 'ZAR5Y': 'ZAR5Y', 'PLN5Y': 'PLN5Y', 'HUF5Y': 'HUF5Y', 'CZK5Y': 'CZK5Y', 'KRW5Y': 'KRW5Y'} | ladder: entry_delay_sessions [0, 1, 2, 3, 5, 7, 10]; hold_sessions [2, 3, 5, 7, 10, 15, 20, 30, 40, 60] | rating_upgrades_ig |
| fx_daily | U_EMFX_DEBT8+U_EMFX_DEBT4 | event_window | anchor_rule=availability, event_source=rating_upgrades_ig, instruments={'BRL': 'BRL', 'MXN': 'MXN', 'COP': 'COP', 'IDR': 'IDR', 'ZAR': 'ZAR', 'PLN': 'PLN', 'HUF': 'HUF', 'THB': 'THB'} | ladder: entry_delay_sessions [0, 1, 2, 3, 5, 7, 10]; hold_sessions [2, 3, 5, 7, 10, 15, 20, 30, 40, 60] | rating_upgrades_ig |

## B2-F89 Mexican tax dates drain peso liquidity

`AF-19b9d2057cf1af11` · sign **-** · structural

**Mechanism.** On monthly tax deadlines, payments move pesos from banks to the government's account, tightening interbank liquidity. Short-dated peso rates cheapen into the deadline and recover after.

**Counterparty.** Banks losing liquidity on tax dates.

**Why it should persist.** Statutory dates.

**Kill condition.** MXN 2-year rates show no cheapening into tax deadlines forward, or Banxico offsets tax-day drains fully with liquidity operations.

**Tail exposure.** Paying MXN 2-year a few sessions a month.

**Data.** PR #115's mx_tax_deadlines record source (UNVERIFIED contract).

**Near existing work.** A01 (PR #115) uses the same calendar on MXN spot with a different mechanism (corporate peso demand). Same input; flag the pair. B2-F83 is the US analogue.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| em_rates_daily | U_MX2Y1 | scheduled_window | anchor=record:mx_tax_deadlines, instruments=all | ladder: entry_sessions [0, 1, 2, 3, 4, 5, 7, 10]; exit_offset [0, 1, 2, 3, 5]; reversal_sessions [0, 1, 2, 3, 5, 8] | mx_tax_deadlines |

## B2-F90 Argentine farmers sell soybeans when the peso weakens

`AF-ed54490d430c774d` · sign **+** · structural · parent B1-F47

**Mechanism.** Argentine farmers hoard soybeans as a store of value and sell when the peso they receive buys more, after devaluations or export-tax changes. Their sales weigh on soybean and meal futures.

**Counterparty.** Argentine farmers whose selling depends on the local-currency price and policy.

**Why it should persist.** Argentina's share of meal exports and its recurring currency regimes.

**Kill condition.** Soybean and meal prices do not fall after peso strength reverses (a weaker peso) in forward observation, or Argentina removes export taxes and currency controls so farmers stop hoarding.

**Tail exposure.** Short soy complex after devaluations; US weather dominates.

**Data.** BCRA official rate (public), inverted to USD per ARS; a stronger peso (rise) predicts higher prices.

**Near existing work.** Same mechanism as B1-F47 (Brazilian producers and the real) in another country and crop; parent B1-F47.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_SOY2 | series_ts | transform=change | ladder: lookback [5, 10, 21, 42, 63]; max_age_days [4, 7]; threshold [0.0, 0.01, 0.03, 0.05, 0.1] | ars_official |

## B2-F91 Export demand news is underreacted

`AF-dfe9f2ff627225a7` · sign **+** · informational

**Mechanism.** Weekly export inspections and sales above the seasonal norm reveal foreign demand for US crops. Prices adjust over days because traders wait for confirmation in later reports.

**Counterparty.** Traders slow to update balance sheets from weekly data.

**Why it should persist.** Noisy weekly data; attention.

**Kill condition.** Full adjustment on release day forward.

**Tail exposure.** Moderate.

**Data.** USDA weekly export inspections and sales, and daily flash sales (public).

**Near existing work.** None.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_GRAINEXP4 | series_ts | transform=zscore | ladder: lookback [13, 26, 39, 52, 78, 104, 156, 208]; max_age_days [4, 7, 10, 14]; threshold [0.0, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0] | usda_exports |
| commodities_daily | U_GRAINEXP4 | series_ts | transform=level | ladder: lookback [1, 2, 3, 5, 10]; max_age_days [2, 4, 7, 10]; threshold [100000.0, 200000.0, 300000.0, 500000.0] | usda_flash_sales |

## B2-F92 Cattle placements predict deferred supply

`AF-55e58a63ff2da60f` · sign **-** · informational

**Mechanism.** More cattle placed on feed means more finished cattle five to six months later. Deferred live cattle futures underreact to the placements report and fall over the following weeks.

**Counterparty.** Traders anchored on current cash prices.

**Why it should persist.** Biological lags are fixed.

**Kill condition.** No drift after reports forward.

**Tail exposure.** Short cattle after high placements; demand shocks.

**Data.** USDA Cattle on Feed (public).

**Near existing work.** None.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_LE1 | series_ts | transform=level | ladder: lookback [1, 2, 3]; max_age_days [10, 20, 30, 40]; threshold [0.0, 1.0, 2.0, 4.0, 6.0] | cattle_on_feed |

## B2-F93 Hog inventories predict lean hog supply

`AF-569e71cdfa75b3b9` · sign **-** · informational

**Mechanism.** A larger hog inventory in the quarterly report means more slaughter in coming months. Lean hog futures adjust to the report over weeks rather than at once.

**Counterparty.** Traders anchored on current cash prices.

**Why it should persist.** Biological lags.

**Kill condition.** No drift after reports forward.

**Tail exposure.** Short hogs after large inventories; disease outbreaks abroad are the loss case.

**Data.** USDA Quarterly Hogs and Pigs (public).

**Near existing work.** B2-F92 in cattle; different species and report.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_HE1 | series_ts | transform=level | ladder: lookback [1, 2]; max_age_days [20, 40, 60, 90]; threshold [0.0, 0.5, 1.0, 2.0, 3.0] | hogs_pigs |

## B2-F94 Crop condition ratings lead prices

`AF-730212d52e971ccc` · sign **-** · informational

**Mechanism.** Weekly crop condition ratings anticipate yields. Improving conditions mean larger crops; prices fall over the following week as private yield models are updated.

**Counterparty.** Participants slow to update yield expectations.

**Why it should persist.** Weekly updates and noisy ratings.

**Kill condition.** Full adjustment on release forward.

**Tail exposure.** Short grains after improvements; weather reversals.

**Data.** USDA Crop Progress conditions (public).

**Near existing work.** B1-F36 (harvest pressure) uses the same report for timing, not condition.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_ROWCROP3 | series_ts | transform=level | ladder: lookback [1, 2, 3, 4]; max_age_days [4, 7, 10]; threshold [0.0, 1.0, 2.0, 3.0, 5.0] | crop_condition |

## B2-F95 Southern-hemisphere harvest pressure on soybeans

`AF-6355e674d6b9fb9f` · sign **-** · flow · parent B1-F36

**Mechanism.** During the Brazilian and Argentine harvest, farmers sell and hedge new crop, concentrating short hedging in a few months. Soybean and meal futures are depressed while that harvest is active.

**Counterparty.** South American farmers and exporters who must sell or hedge at harvest.

**Why it should persist.** Harvest timing and storage constraints.

**Kill condition.** No harvest-period weakness forward.

**Tail exposure.** Short soy complex during the southern harvest.

**Data.** CONAB and Buenos Aires Grain Exchange progress (licence unknown).

**Near existing work.** Same mechanism as B1-F36 (US harvest) in the southern hemisphere; parent B1-F36.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_SOY2 | series_ts | transform=level | ladder: lookback [1, 2, 3]; max_age_days [8, 11, 15, 22, 30]; threshold [0.5] | south_harvest |

## B2-F96 Planting delays raise acreage risk

`AF-86dc1008df7c7d1e` · sign **-** · informational

**Mechanism.** When corn planting runs behind its average pace, the risk of lower acreage and yield rises. Prices rise in the following weeks as the delay is confirmed and switching to soybeans is priced.

**Counterparty.** Participants waiting for the June acreage report.

**Why it should persist.** Planting progress is the first hard data; the acreage report comes later.

**Kill condition.** No drift after delays forward.

**Tail exposure.** Long corn when planting is late; a fast catch-up is the loss case.

**Data.** USDA Crop Progress planting pace minus the 5-year average (public). Behind pace is negative, so the sign is minus.

**Near existing work.** B2-F94 (conditions) uses the same report later in the season.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_ZC1 | series_ts | transform=level | ladder: lookback [1, 2, 3]; max_age_days [4, 7, 10, 14]; threshold [0.0, 3.0, 5.0, 10.0, 15.0] | planting_progress |

## B2-F97 Refinery runs lead crude demand

`AF-254dcfaebc380e77` · sign **+** · informational

**Mechanism.** Refinery utilisation above its seasonal norm means refiners are buying crude. Crude prices underreact to the weekly utilisation data and rise over the following days.

**Counterparty.** Traders focused on headline inventories.

**Why it should persist.** Attention to headline numbers.

**Kill condition.** No drift after utilisation changes forward.

**Tail exposure.** Moderate.

**Data.** EIA weekly refinery utilisation minus its seasonal norm (public).

**Near existing work.** B1-F34 (inventory surprises) uses headline stocks from the same report.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_CL1 | series_ts | transform=zscore | ladder: lookback [13, 26, 39, 52, 78, 104, 156, 208]; max_age_days [4, 7, 10, 14]; threshold [0.0, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0] | eia_weekly |

## B2-F98 Hurricane shut-ins support Gulf energy

`AF-49e654cf2fbb8a72` · sign **+** · informational

**Mechanism.** When storms shut in Gulf of Mexico production, supply is lost for days to weeks. Prices underreact to the reported shut-in share while it persists.

**Counterparty.** Participants waiting for damage assessments.

**Why it should persist.** Weather is exogenous; reports arrive daily.

**Kill condition.** Gulf energy prices do not rise while shut-ins are reported, or Gulf of Mexico output falls below a few per cent of US supply.

**Tail exposure.** Long energy during storms; demand destruction (refinery outages) can dominate for crude.

**Data.** BSEE shut-in reports (public).

**Near existing work.** None.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_GULF2 | series_ts | transform=level | ladder: lookback [1, 2, 3]; max_age_days [2, 4, 7, 10]; threshold [0.01, 0.05, 0.1, 0.2, 0.3] | gulf_shutins |

## B2-F99 China's official PMI leads base metals

`AF-d28c94bc95b916fd` · sign **+** · informational

**Mechanism.** China consumes about half of world base metals. Its official manufacturing PMI signals near-term demand. Metals adjust over weeks as physical demand confirms it.

**Counterparty.** Participants waiting for import and production data.

**Why it should persist.** China's share of demand.

**Kill condition.** No drift after PMI releases forward.

**Tail exposure.** Moderate.

**Data.** NBS official PMI (public).

**Near existing work.** B2-F118 (China imports) is the later, harder confirmation.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_METAL_CN2 | series_ts | transform=change | ladder: lookback [1, 2, 3, 6]; max_age_days [10, 20, 30, 35]; threshold [0.0, 0.2, 0.5, 1.0, 1.5] | nbs_pmi |

## B2-F100 South African power cuts curb platinum supply

`AF-af6ea2fc1f4e9e02` · sign **+** · structural

**Mechanism.** South Africa mines most of the world's platinum. Load-shedding stages force smelters and mines to cut output, and platinum prices rise while severe stages persist.

**Counterparty.** Users of platinum facing lost supply.

**Why it should persist.** Supply concentration; power-grid problems are persistent.

**Kill condition.** No relation forward, or the grid stabilises.

**Tail exposure.** Long platinum during load-shedding; demand weakness dominates.

**Data.** Eskom load-shedding stages (history reconstructed from press, licence unknown).

**Near existing work.** None.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_PL1 | series_ts | transform=level | ladder: lookback [1, 5, 10, 21, 42]; max_age_days [4, 7]; threshold [0.5, 1.5, 2.5, 3.5, 4.5] | loadshedding |

## B2-F101 Cocoa port arrivals reveal the crop

`AF-c933e7d933019601` · sign **-** · informational

**Mechanism.** Ivory Coast port arrivals running above last season reveal a larger crop than expected. Prices adjust over weeks because official crop estimates come late.

**Counterparty.** Participants waiting for official estimates.

**Why it should persist.** Official estimates are infrequent.

**Kill condition.** No drift after arrivals data forward.

**Tail exposure.** Short cocoa after high arrivals; weather later in the season.

**Data.** Weekly arrivals estimates (licence unknown).

**Near existing work.** None.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_CC1 | series_ts | transform=level | ladder: lookback [1, 2, 4]; max_age_days [8, 15, 22]; threshold [0.0, 2.0, 5.0, 10.0, 15.0] | cocoa_arrivals |

## B2-F102 Weather premia decay after critical windows

`AF-e6cb0aedb2428edf` · sign **-** · risk_premium

**Mechanism.** Before a critical weather window (Brazilian frost season for coffee, US pollination for corn), hedgers buy protection and prices carry a weather premium. When the window passes without damage the premium decays.

**Counterparty.** Hedgers who buy weather protection through futures.

**Why it should persist.** Compensation for bearing weather risk.

**Kill condition.** No post-window decline forward.

**Tail exposure.** Short coffee or corn through the end of the window; a frost or heat wave is the stress loss.

**Data.** Window end dates (record source, fixed agronomic rules).

**Near existing work.** None.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_WXPREM2 | scheduled_window | anchor=record:weather_windows, instruments=all | ladder: entry_sessions [2, 5, 7, 10, 15, 20, 25, 30]; exit_offset [0, 1, 2, 5, 10]; reversal_sessions [0, 5, 10, 15, 20] | weather_windows |

## B2-F103 Brazil's sugar mix moves sugar

`AF-f6b2abb81a9b42b7` · sign **-** · informational

**Mechanism.** Brazilian mills choose how much cane to turn into sugar versus ethanol. A higher sugar mix in the fortnightly UNICA reports means more sugar supply, and prices fall over the following weeks.

**Counterparty.** Participants slow to translate mill data into supply.

**Why it should persist.** Brazil's dominance; fortnightly data.

**Kill condition.** No drift after reports forward.

**Tail exposure.** Short sugar after high mixes.

**Data.** UNICA reports (licence unknown).

**Near existing work.** B1-F47 (BRL and softs).

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_SB1 | series_ts | transform=level | ladder: lookback [1, 2, 3, 4]; max_age_days [8, 15, 22]; threshold [0.0, 0.5, 1.0, 2.0, 3.0] | unica_mix |

## B2-F104 Cushing stocks set WTI against Brent

`AF-3971a58504637ac5` · sign **-** · structural

**Mechanism.** WTI is delivered at Cushing. When Cushing stocks are high relative to their norm, WTI is weak against waterborne Brent; low stocks strengthen it. The spread adjusts to stock data over days.

**Counterparty.** Participants trading the flat price rather than the location spread.

**Why it should persist.** Physical storage and pipeline constraints.

**Kill condition.** The WTI-Brent spread does not respond to Cushing stock deviations forward, or new pipeline capacity removes Cushing as a bottleneck.

**Tail exposure.** Spread trade; pipeline changes.

**Data.** EIA Cushing stocks (public).

**Near existing work.** B1-F34 (inventory surprises) uses total US stocks on the flat price.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_CRUDE2 | spread_ts | driver=eia_weekly:cushing, transform=zscore, legs CL:1.0, CO:-1.0 | ladder: lookback [13, 26, 39, 52, 78, 104, 156, 208]; max_age_days [4, 7, 10, 14]; threshold [0.0, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0] | eia_weekly |

## B2-F105 Gasoline demand surprises

`AF-db677888ad0fbff1` · sign **+** · informational

**Mechanism.** Product supplied (implied demand) of gasoline above its seasonal norm reveals strong demand. RBOB futures adjust over the following days.

**Counterparty.** Participants slow to update demand estimates.

**Why it should persist.** Noisy weekly data.

**Kill condition.** Full adjustment on release forward.

**Tail exposure.** Moderate.

**Data.** EIA weekly product supplied (public).

**Near existing work.** B1-F34 and B2-F97 use the same report.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_RB1 | series_ts | transform=zscore | ladder: lookback [13, 26, 39, 52, 78, 104, 156, 208]; max_age_days [4, 7, 10, 14]; threshold [0.0, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0] | eia_weekly |

## B2-F106 Distillates underreact to realised cold

`AF-bc63511022b7aaa5` · sign **+** · informational · parent B1-F44

**Mechanism.** Cold weeks raise heating-oil demand in the US Northeast and draw distillate stocks. Heating-oil futures adjust over the following week.

**Counterparty.** Participants slow to translate weather into balances.

**Why it should persist.** Weather is exogenous.

**Kill condition.** Heating-oil futures absorb degree-day anomalies on publication day forward, or heating oil's share of Northeast heating falls to a level that no longer moves the market.

**Tail exposure.** Moderate.

**Data.** NOAA degree days minus normal (public).

**Near existing work.** Same mechanism as B1-F44 (natural gas and weather) in distillates; parent B1-F44.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_HO1 | series_ts | transform=level | ladder: lookback [1, 2, 4]; max_age_days [5, 8, 12]; threshold [0.0, 10.0, 20.0, 30.0, 40.0] | hdd_anomaly |

## B2-F107 Rig counts foreshadow supply

`AF-dd25e71b510a7163` · sign **-** · informational

**Mechanism.** More drilling rigs mean more oil and gas production months later. Deferred prices underreact to the weekly rig count and drift lower after increases.

**Counterparty.** Participants focused on current balances.

**Why it should persist.** Supply lags of six to nine months.

**Kill condition.** Deferred energy prices do not drift lower after rig additions forward, or the rig-to-production link breaks (efficiency gains make rig counts uninformative).

**Tail exposure.** Short energy after rig additions.

**Data.** Baker Hughes weekly counts (licence of history unknown).

**Near existing work.** None.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_CL1 | series_ts | transform=change | ladder: lookback [1, 2, 4, 8, 13, 26]; max_age_days [8, 15]; threshold [0.0, 5.0, 10.0, 20.0, 40.0] | rig_counts |
| commodities_daily | U_NG1 | series_ts | transform=change | ladder: lookback [1, 2, 4, 8, 13, 26]; max_age_days [8, 15]; threshold [0.0, 2.0, 5.0, 10.0, 20.0] | rig_counts |

## B2-F108 The Shanghai gold premium signals Chinese demand

`AF-682de34a0056deb5` · sign **+** · informational

**Mechanism.** When gold in Shanghai trades at a premium to London, Chinese buyers are bidding for metal and imports follow. The premium leads global prices over the following weeks.

**Counterparty.** Western participants who do not watch the Chinese physical market.

**Why it should persist.** Capital controls and import quotas keep the premium informative.

**Kill condition.** Gold does not rise after high Shanghai premia forward, or China removes the import quotas that keep the premium informative.

**Tail exposure.** Long gold when the premium is high.

**Data.** SGE and LBMA prices (LBMA licensed).

**Near existing work.** B1-F39 (festival demand) is calendar-based.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| gold_daily | U_GOLD1 | series_ts | transform=level | ladder: lookback [1, 5, 10, 21, 42]; max_age_days [4, 7]; threshold [0.0, 0.2, 0.5, 1.0, 2.0] | sge_premium |

## B2-F109 Geopolitical risk lifts gold with a lag

`AF-77c26952cb1f746d` · sign **+** · behavioural

**Mechanism.** Spikes in geopolitical risk raise demand for gold as an asset without counterparty risk. Official and household buying follows over weeks, so gold keeps rising after spikes.

**Counterparty.** Slow allocators reacting to geopolitical news.

**Why it should persist.** Governance lags.

**Kill condition.** No drift after spikes forward.

**Tail exposure.** Long gold after spikes; resolution of the crisis is the loss case.

**Data.** Caldara-Iacoviello daily GPR (public; method revisions need vintages).

**Near existing work.** B1-F25 (flight to quality) uses equity falls.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| gold_daily | U_GOLD1 | series_ts | transform=zscore | ladder: lookback [21, 42, 63, 126, 189, 252, 378, 504]; max_age_days [3, 4, 6]; threshold [0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 2.5] | gpr_index |

## B2-F110 Palladium-platinum substitution

`AF-c01ec908effe07c9` · sign **-** · structural

**Mechanism.** Autocatalyst makers substitute platinum for palladium when palladium is expensive relative to platinum, and back. The ratio reverts over months as substitution changes demand.

**Counterparty.** Manufacturers whose substitution responds with a lag.

**Why it should persist.** Engineering substitution is physical.

**Kill condition.** The ratio trends forward (structural change such as electric vehicles).

**Tail exposure.** Short palladium / long platinum when the ratio is high; supply shocks (sanctions on Russia) are the loss case.

**Data.** Settlements (licensed). Legs value-weighted 1:1.

**Near existing work.** Same reversion shape as B1-F40 and B1-F49.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_PGM2 | spread_ts | driver=pgm_ratio, transform=zscore, legs PA:1.0, PL:-1.0 | ladder: lookback [21, 42, 63, 126, 189, 252, 378, 504]; max_age_days [3, 4, 6]; threshold [0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 2.5] | pgm_ratio |

## B2-F111 Announcement premium on gas storage reports

`AF-5c23498dcc446ec1` · sign **+** · risk_premium · parent B1-F18

**Mechanism.** Natural gas jumps on the weekly storage report. Holders through the release demand compensation, so gas earns a premium concentrated on report days.

**Counterparty.** Hedgers who reduce exposure before the report.

**Why it should persist.** Compensation for jump risk.

**Kill condition.** No report-day premium forward.

**Tail exposure.** Long gas through the release; declare the stress loss.

**Data.** EIA report schedule (record source).

**Near existing work.** Same mechanism as B1-F18 (announcement premium) in natural gas; parent B1-F18.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_NG1 | scheduled_window | anchor=record:eia_gas_report_dates, instruments=all | ladder: entry_sessions [0, 1, 2]; exit_offset [0, 1]; reversal_sessions [0, 1] | eia_gas_report_dates |

## B2-F112 Index reweighting flows in commodities

`AF-69f1589253bc9923` · sign **+** · flow

**Mechanism.** The Bloomberg Commodity Index announces new target weights each autumn and implements them over the January roll. Index funds buy commodities whose weights rise; those futures are bid until implementation.

**Counterparty.** Index funds that must reach new weights on set dates.

**Why it should persist.** Index rules.

**Kill condition.** Commodities with announced weight increases do not rise between announcement and implementation forward, or index assets fall below a level where the reweighting flow is material.

**Tail exposure.** Long commodities with weight increases for two to three months.

**Data.** Announced weight changes (licence unknown).

**Near existing work.** B1-F32 (monthly roll) is the same counterparty on a different flow.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_CMDTY16+U_CMDTY8 | series_ts | transform=level | ladder: lookback [1]; max_age_days [60, 75, 90, 105, 120]; threshold [0.0, 0.1, 0.25, 0.5, 1.0] | bcom_weight_change |

## B2-F113 Scheduled SPR sales weigh on crude

`AF-c5ae50b9fae29905` · sign **-** · flow

**Mechanism.** When the Strategic Petroleum Reserve sells barrels on a schedule, the extra supply arrives over weeks. Prices underreact to the announced schedule.

**Counterparty.** The government selling for policy reasons.

**Why it should persist.** Policy-driven; the schedule is public.

**Kill condition.** Crude does not weaken during scheduled SPR sales forward, or sales are offset one-for-one by OPEC cuts announced with them.

**Tail exposure.** Short crude during sales; OPEC offsets are the loss case.

**Data.** DOE notices (public).

**Near existing work.** None.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_CL1 | series_ts | transform=level | ladder: lookback [1]; max_age_days [20, 35, 50, 65]; threshold [0.0, 50000.0, 100000.0, 200000.0, 400000.0] | spr_sales |

## B2-F114 Retail coin demand supports gold

`AF-58585007a8612c72` · sign **+** · flow

**Mechanism.** Retail bullion-coin buying is persistent once it starts (fear of inflation, crises) and draws on refined supply. Rising year-on-year coin sales lead gold over the following month.

**Counterparty.** Physical suppliers absorbing retail demand.

**Why it should persist.** Retail demand waves are persistent.

**Kill condition.** Gold does not rise after high coin-sales months forward, or retail coin demand becomes negligible relative to ETF flows.

**Tail exposure.** Long gold when retail demand is high.

**Data.** US Mint monthly sales (public).

**Near existing work.** B1-F41 (ETF flows) is the investment-vehicle analogue.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| gold_daily | U_GOLD1 | series_ts | transform=level | ladder: lookback [1, 2, 3, 6]; max_age_days [20, 35, 50]; threshold [0.0, 10.0, 25.0, 50.0, 100.0] | us_mint_sales |

## B2-F115 China's imports confirm demand

`AF-ffeb1fa2dc2a99c1` · sign **+** · informational

**Mechanism.** Monthly customs data on copper and soybean imports confirm Chinese demand. Rising imports lead prices over the following weeks as physical tightness is recognised.

**Counterparty.** Participants waiting for inventory data.

**Why it should persist.** China's share of demand; monthly data.

**Kill condition.** Copper and soybeans absorb China's import data on release day forward, or China's share of imports falls sharply.

**Tail exposure.** Moderate.

**Data.** GACC customs releases (public).

**Near existing work.** B2-F99 (PMI) is the earlier, softer signal.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_CHINAIMP2 | series_ts | transform=level | ladder: lookback [1, 2, 3]; max_age_days [10, 20, 30, 40]; threshold [0.0, 5.0, 10.0, 20.0, 30.0] | china_imports |

## B2-F116 Ethanol grind drives domestic corn demand

`AF-285683249cf85594` · sign **+** · informational

**Mechanism.** Ethanol plants consume about a third of US corn. Weekly ethanol production above its seasonal norm reveals stronger grind demand, and corn adjusts over days.

**Counterparty.** Participants slow to update demand from weekly energy data.

**Why it should persist.** Cross-market attention limits (the data are in an energy report).

**Kill condition.** Corn absorbs ethanol-production data on release day forward, or ethanol's share of corn use falls (mandate changes, electric vehicles).

**Tail exposure.** Moderate.

**Data.** EIA weekly fuel-ethanol production (public).

**Near existing work.** B2-F91 (export demand) is the foreign-demand analogue.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_ZC1 | series_ts | transform=zscore | ladder: lookback [13, 26, 39, 52, 78, 104, 156, 208]; max_age_days [4, 7, 10, 14]; threshold [0.0, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0] | eia_weekly |

## B2-F117 Refining margins pull crude

`AF-1993f417827b7aab` · sign **+** · structural

**Mechanism.** High refining margins make refiners bid for crude to raise runs. Crude prices rise over the following weeks when cracks are high relative to their history.

**Counterparty.** Crude sellers who adjust offers slowly to refiners' demand.

**Why it should persist.** Refiners' run decisions respond to margins.

**Kill condition.** Crude does not rise after high crack spreads forward, or refinery capacity is so constrained that margins cannot raise runs.

**Tail exposure.** Long crude when cracks are high; product-demand collapses are the loss case.

**Data.** 3-2-1 crack from settlements (licensed).

**Near existing work.** B1-F35 uses the same driver for the crack spread itself (mean reversion). Same input, different instrument; the two are consistent (high cracks: crude up, products down) and should be reviewed together.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_CL1 | series_ts | transform=zscore | ladder: lookback [21, 42, 63, 126, 189, 252, 378, 504]; max_age_days [3, 4, 6]; threshold [0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 2.5] | crack_margin |

## B2-F118 Certified stocks in softs

`AF-52cfb297db26648f` · sign **-** · informational · parent B1-F43

**Mechanism.** Falling exchange-certified stocks of coffee, cocoa and sugar reveal scarce deliverable supply; prices rise after drawdowns and fall after builds.

**Counterparty.** Participants who track prices but not deliverable stocks.

**Why it should persist.** Attention.

**Kill condition.** Soft prices do not move against certified-stock changes forward, or exchanges change grading rules so certified stocks stop tracking deliverable supply.

**Tail exposure.** Moderate.

**Data.** ICE certified stocks (licence unknown). A build predicts a fall.

**Near existing work.** Same mechanism as B1-F43 (metal exchange stocks) in softs; parent B1-F43.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_SOFTSCERT3 | series_ts | transform=zscore | ladder: lookback [21, 42, 63, 126, 189, 252, 378, 504]; max_age_days [3, 4, 6]; threshold [0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 2.5] | certified_stocks |

## B2-F119 Chinese reserve auctions weigh on cotton

`AF-38afcaca2e3ddcf0` · sign **-** · flow

**Mechanism.** When China auctions state cotton reserves, domestic mills buy reserve cotton instead of imports. World cotton prices weaken while auctions run.

**Counterparty.** The Chinese state selling for policy reasons.

**Why it should persist.** Reserve policy.

**Kill condition.** Cotton does not weaken during reserve auctions forward, or China ends its state reserve system.

**Tail exposure.** Short cotton during auctions.

**Data.** Auction notices (licence unknown).

**Near existing work.** B2-F113 (SPR sales) is the same official-supply logic in crude.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_CT1 | series_ts | transform=level | ladder: lookback [1, 5, 10, 21]; max_age_days [4, 7, 14, 21]; threshold [0.0, 10000.0, 30000.0, 60000.0] | cn_cotton_auctions |

## B2-F120 Equity drawdowns and gold's safe-haven bid

`AF-8ec73a0aeacdcf97` · sign **-** · behavioural

**Mechanism.** In equity drawdowns lasting weeks, multi-asset funds raise gold allocations gradually through committee decisions, so gold outperforms in the weeks after a drawdown deepens.

**Counterparty.** Allocators whose de-risking is slowed by governance.

**Why it should persist.** Governance lags.

**Kill condition.** Gold does not outperform in the weeks after deepening equity drawdowns forward, or allocators systematically sell gold to meet margin calls in drawdowns (as in 2008).

**Tail exposure.** Long gold after drawdowns; forced liquidation of gold in crashes (2008) is the loss case.

**Data.** US equity index (licence unknown). The driver is the change over weeks (longer than B1-F25's days).

**Near existing work.** B1-F25 (flight to quality, gold hypothesis) uses the same driver over 1-10 days. Overlap in lookbacks is avoided (21-126 here); the critic should decide whether this is one class.

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| gold_daily | U_GOLD1 | series_ts | transform=change | ladder: lookback [21, 42, 63, 84, 126]; max_age_days [4, 7]; threshold [0.0, 0.03, 0.05, 0.08, 0.12] | eq_index_ret |

## Data sources

| id | what | frequency | availability | licence | engine reads it today |
|---|---|---|---|---|---|
| afp_forwards | Chilean pension funds' net forward USD sales (hedge position), weekly, Superintendencia de Pensiones | weekly | release_dates | public | no |
| ars_official | Argentine peso official wholesale rate (BCRA Com. A 3500), inverted to USD per ARS | daily | daily_lag | public | no |
| bcom_weight_change | announced target-weight change per commodity at the Bloomberg Commodity Index annual reweighting (percentage points), held until its January effective dates | annual | release_dates | unknown | no |
| bill_supply | announced net Treasury bill issuance for the coming week (offering amounts minus maturities) | weekly | release_dates | public | no |
| buyback_dates | US Treasury buyback operation dates and sectors (since 2024) | irregular | release_dates | public | no |
| cattle_on_feed | USDA Cattle on Feed placements, year-on-year, first release | monthly | release_dates | public | no |
| certified_stocks | ICE certified stocks of arabica coffee, cocoa and sugar No. 11 deliverable warehouses | daily | daily_lag | unknown | no |
| china_imports | China customs imports of unwrought copper and of soybeans, year-on-year, first release | monthly | release_dates | public | no |
| cn_cotton_auctions | scheduled daily volume of China state cotton reserve auctions (tonnes offered), zero outside auction periods | irregular | release_dates | unknown | no |
| cny_fix_gap | value of the CNY implied by the PBoC central parity minus its value at the previous day's 16:30 onshore close, in per cent (positive: the parity is stronger) | daily | daily_lag | unknown | no |
| cocoa_arrivals | Ivory Coast cumulative cocoa port arrivals, season-to-date, versus the previous season (per cent) | weekly | release_dates | unknown | no |
| cp_spread | 3-month AA financial commercial paper rate minus the 3-month Treasury bill rate (Federal Reserve) | daily | daily_lag | public | no |
| crop_condition | USDA Crop Progress share of the crop rated good or excellent, change on the week | weekly | release_dates | public | no |
| current_account | rolling four-quarter current account balance as a share of GDP, first release | quarterly | release_dates | public | no |
| eia_gas_report_dates | release dates of the EIA Weekly Natural Gas Storage Report | irregular | release_dates | public | no |
| eia_weekly | EIA Weekly Petroleum Status Report items: refinery utilisation, Cushing stocks, gasoline and distillate product supplied, fuel ethanol production (columns), each minus its 5-year same-week average | weekly | release_dates | public | no |
| em_eurobond_dates | pricing dates of hard-currency sovereign bond issues by countries in the universe | irregular | release_dates | unknown | no |
| em_fx_spot | EM spot rates as USD per unit of local currency (public fixings) | daily | daily_lag | public | no |
| em_real_5y | 5-year local government yield minus headline CPI year-on-year (latest first release), per country | daily | daily_lag | unknown | no |
| equity_index_review_dates | effective dates of MSCI Emerging Markets index reviews with announced weight changes per country | irregular | release_dates | unknown | no |
| ext_debt_service | scheduled external debt amortisation of the private and public sector in the next month as a share of reserves | monthly | release_dates | unknown | no |
| fx_intervention | official net FX intervention amounts (purchases of local currency positive) where published (BCB, BanRep, BI, RBI, CBRT) | irregular | release_dates | unknown | no |
| gpr_index | Caldara-Iacoviello daily geopolitical risk index | daily | daily_lag | public | no |
| gulf_shutins | BSEE share of Gulf of Mexico oil and gas production shut in, during tropical-storm events (0 otherwise) | daily | daily_lag | public | no |
| h41 | Federal Reserve H.4.1 weekly items: reserve balances, central bank liquidity swaps, securities held in custody for foreign official accounts, SOMA holdings (columns) | weekly | release_dates | public | no |
| hogs_pigs | USDA Quarterly Hogs and Pigs, total inventory year-on-year, first release | quarterly | release_dates | public | no |
| ig_issuance | weekly US investment-grade corporate bond issuance (USD) | weekly | release_dates | licensed | no |
| industrial_production | industrial production, year-on-year, first release per country | monthly | release_dates | public | no |
| jobless_claims | US initial jobless claims, four-week average, first release | weekly | release_dates | public | no |
| jp_lifer_plan_dates | dates of Japanese life insurers' semi-annual investment-plan announcements (April and October) | irregular | release_dates | unknown | no |
| jp_mof_flows | Japan MoF weekly international transactions in securities, residents' net purchases of foreign bonds (JPY) | weekly | release_dates | public | no |
| loadshedding | Eskom load-shedding stage in force (0 to 8), daily | daily | daily_lag | unknown | no |
| mining_tax_dates | statutory annual and provisional income-tax payment dates of mining companies (Chile April, Peru March) as a rule calendar | irregular | release_dates | public | no |
| mx_tax_deadlines | Mexican monthly tax deadlines; the record source of PR | irregular | release_dates | public | no |
| nbs_pmi | China NBS official manufacturing PMI, first release | monthly | release_dates | public | no |
| norges_fx | Norges Bank's announced daily NOK purchase (+) or sale (-) amount for the coming month on behalf of the government (NOK millions) | monthly | release_dates | public | no |
| pgm_ratio | log ratio of palladium to platinum settlement prices | daily | daily_lag | licensed | no |
| planting_progress | USDA Crop Progress share of corn planted minus its 5-year average for the week | weekly | release_dates | public | no |
| rating_upgrades_ig | sovereign rating upgrades that cross into investment grade at an agency, with announcement time | irregular | release_dates | unknown | no |
| remittance_peak_dates | dates of remittance peaks (Mexican and Philippine Mother's Day, Christmas, school-year start) as a rule calendar. Served (chat 03, 7184fdc) without the school-year starts; accepted by chat 02 (2026-12-22): each peak is the same remittance mechanism | irregular | release_dates | public | no |
| rig_counts | Baker Hughes US oil and gas rotary rig counts (columns), weekly | weekly | release_dates | unknown | no |
| rrr_changes | required reserve ratio of commercial banks per country (level after each decision) | irregular | release_dates | public | no |
| sge_premium | Shanghai Gold Exchange Au9999 price minus London PM fix converted at USD/CNY, per cent | daily | daily_lag | licensed | no |
| snb_sight_deposits | SNB weekly total sight deposits (CHF) | weekly | release_dates | public | no |
| south_harvest | indicator, +1 while 10% to 90% of the Brazilian or Argentine soybean crop is harvested (CONAB, Buenos Aires Grain Exchange) | weekly | release_dates | unknown | no |
| spr_sales | DOE Strategic Petroleum Reserve scheduled sales minus purchases for the coming month (barrels per day) | irregular | release_dates | public | no |
| syndication_dates | announced euro-area sovereign syndication dates (mandate announcements) | irregular | release_dates | unknown | no |
| tic_official | TIC monthly net foreign official purchases of long-term Treasuries | monthly | release_dates | public | no |
| tourism_season_dates | start dates of the peak foreign-tourist seasons (Thailand November, Turkey June) as a rule calendar | irregular | release_dates | public | no |
| unica_mix | UNICA centre-south Brazil sugar mix (share of cane to sugar), change versus the same fortnight a year earlier | irregular | release_dates | unknown | no |
| us_de_10y | 10-year US Treasury yield (H.15) minus 10-year German Bund yield (Bundesbank), daily | daily | daily_lag | public | no |
| us_fiscal | US federal deficit, 12-month rolling, as a share of GDP (Monthly Treasury Statement), first release | monthly | release_dates | public | no |
| us_mint_sales | US Mint American Eagle gold bullion coin sales, ounces, year-on-year | monthly | release_dates | public | no |
| usda_exports | USDA weekly export inspections (grains) and export sales (cotton), minus the 5-year same-week average | weekly | release_dates | public | no |
| usda_flash_sales | USDA daily flash export sales (at least 100,000 t), tonnes per commodity per day | daily | daily_lag | public | no |
| ust_fly_h15 | 2 x 5-year minus 2-year minus 10-year constant-maturity Treasury yields (H.15), daily | daily | daily_lag | public | no |
| weather_windows | critical weather windows by crop (Brazil coffee frost season 1 June to 31 August; US corn pollination 1 to 31 July) | irregular | release_dates | public | no |
| wti_spot | WTI Cushing spot price (EIA) | daily | daily_lag | public | no |
