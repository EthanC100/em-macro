# Batch 08: family cards (generated)

Generated from `manhattan/families/batch_08.yaml` by `python -m manhattan.families.census ... --write`. Edit the YAML, never this file.

**Channel: adaptive.** Written by a Claude session outside the isolated blind environment, without access to any outcome. Every family here carries **zero evidential weight on reserve history** (PROTOCOL_v3.1 section 5.3); its forward record after its own freeze carries weight. Nothing is frozen.

## B8-F290 Residual momentum across futures and currencies

`AF-8bf8846a3449afe4` · sign **+** · behavioural

**Mechanism.** Markets keep drifting in the direction of the part of their return that the common factor does not explain. Momentum in that residual is underreaction to market-specific news, without the crash risk that raw momentum carries from the common factor.

**Counterparty.** Investors who underreact to market-specific news.

**Why it should persist.** Underreaction to idiosyncratic news is a stable bias; the residual is not what trend followers trade.

**Kill condition.** No premium for residual momentum after the core-factor hedge forward.

**Tail exposure.** Long markets with strong residual returns; a reversal of market-specific news is the loss case.

**Data.** Same-contract returns and FX spot (runner-side characteristic resmom: the sum of residual returns over the last 126 rows, net of the equal-weight basket with the slope estimated on the 126 rows before).

**Near existing work.** Not the core trend factor (raw own-return momentum): the basket's part is removed by construction. Blitz, Huij and Martens (2011, JEF).

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_CMDTY30 | series_xs | transform=level | ladder: lookback [1, 5, 10, 21, 42, 63]; max_age_days [4, 7]; n_long [2, 3, 4, 5] | norgate_cumret |
| fx_daily | U_H10_14 | series_xs | transform=level | ladder: lookback [1, 5, 10, 21, 42, 63]; max_age_days [4, 7]; n_long [2, 3, 4, 5] | h10_logfx |
| dm_rates_daily | U_DMBOND11 | series_xs | transform=level | ladder: lookback [1, 5, 10, 21, 42, 63]; max_age_days [4, 7]; n_long [2, 3, 4, 5] | norgate_cumret |

## B8-F291 Idiosyncratic volatility in futures and currencies

`AF-0be83eb991d25bcc` · sign **-** · behavioural

**Mechanism.** Investors overpay for volatile, lottery-like markets, so the markets with the highest volatility net of the common factor earn less than those with the lowest.

**Counterparty.** Investors who prefer volatile, lottery-like exposures.

**Why it should persist.** Preference for volatility is persistent and costly to arbitrage with leverage constraints.

**Kill condition.** No negative premium for idiosyncratic volatility forward.

**Tail exposure.** Short the most volatile markets; a squeeze in them is the loss case.

**Data.** Same-contract returns and FX spot (runner-side characteristic idvol63: the residual standard deviation against the equal-weight basket over 63 rows).

**Near existing work.** B4-F208 and B7-F279 rank skewness, not volatility. Fuertes, Miffre and Fernandez-Perez (2015, JFM).

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_CMDTY30 | series_xs | transform=level | ladder: lookback [1, 5, 10, 21, 42, 63]; max_age_days [4, 7]; n_long [2, 3, 4, 5] | norgate_cumret |
| fx_daily | U_H10_14 | series_xs | transform=level | ladder: lookback [1, 5, 10, 21, 42, 63]; max_age_days [4, 7]; n_long [2, 3, 4, 5] | h10_logfx |

## B8-F292 Coskewness with equities earns a premium

`AF-302b15bb711fc661` · sign **-** · risk_premium

**Mechanism.** Assets that fall when equity returns are extreme in either direction, and most in crashes, are unwanted by investors who fear joint losses. They pay a premium; those with positive coskewness pay less.

**Counterparty.** Investors who pay to avoid assets that crash with equities.

**Why it should persist.** Aversion to joint crashes is a priced risk.

**Kill condition.** No premium for negative coskewness with ES forward.

**Tail exposure.** Long negative-coskewness markets; an equity crash is the loss case.

**Data.** Same-contract returns, FX spot and ES returns (runner-side characteristic coskew252: coskewness with ES returns over 252 rows; ES moved by the cross-domain timing rule).

**Near existing work.** B4-F201 and B5-F244 use downside beta (a second moment), and ES beta is the core equity factor; this is the third moment of returns with ES. Harvey and Siddique (2000, JF).

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_CMDTY30 | series_xs | transform=level | ladder: lookback [1, 5, 10, 21, 42, 63]; max_age_days [4, 7]; n_long [2, 3, 4, 5] | norgate_cumret |
| fx_daily | U_H10_14 | series_xs | transform=level | ladder: lookback [1, 5, 10, 21, 42, 63]; max_age_days [4, 7]; n_long [2, 3, 4, 5] | h10_logfx |
| dm_rates_daily | U_DMBOND11 | series_xs | transform=level | ladder: lookback [1, 5, 10, 21, 42, 63]; max_age_days [4, 7]; n_long [2, 3, 4, 5] | norgate_cumret |

## B8-F293 Short-term reversal across futures and currencies

`AF-9c9982142d7258c0` · sign **-** · flow

**Mechanism.** Liquidity providers absorb a week's order imbalance and are paid for it as prices revert: the markets that rose most over the last five sessions underperform over the next weeks.

**Counterparty.** Traders who demand immediacy and pay liquidity providers.

**Why it should persist.** Liquidity provision is compensated; order imbalances recur.

**Kill condition.** No short-term reversal forward.

**Tail exposure.** Fading the week's moves; news-driven continuation is the loss case.

**Data.** Same-contract returns and FX spot (runner-side characteristic ret5: the 5-row log return, averaged over the lookback).

**Near existing work.** The ranked span is 5 + lookback - 1 rows, at most 20 (lookbacks 1 to 16), strictly below CF/1's 21-session trend threshold (the core trend factor is 1 to 12 months; chat 04's B8-1). B4-F211 and B3-F185 are reversals conditioned on thin or heavy volume. Lehmann (1990, QJE); Bianchi, Drew and Fan (2016, JBF).

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_CMDTY30 | series_xs | transform=level | ladder: lookback [1, 5, 10, 16]; max_age_days [4, 7]; n_long [2, 3, 4, 5] | norgate_cumret |
| fx_daily | U_H10_14 | series_xs | transform=level | ladder: lookback [1, 5, 10, 16]; max_age_days [4, 7]; n_long [2, 3, 4, 5] | h10_logfx |
| dm_rates_daily | U_DMBOND11 | series_xs | transform=level | ladder: lookback [1, 5, 10, 16]; max_age_days [4, 7]; n_long [2, 3, 4, 5] | norgate_cumret |

## B8-F294 Speculators pay for immediacy in commodity futures

`AF-23b2ef73065af3e8` · sign **-** · flow

**Mechanism.** When speculators add to their net positions, they demand liquidity from hedgers, who are paid by a price concession that reverses over the following weeks.

**Counterparty.** Hedgers who supply liquidity to speculators' position changes.

**Why it should persist.** Hedgers' risk-bearing capacity is limited; speculative flows recur.

**Kill condition.** No reversal after speculative position changes forward.

**Tail exposure.** Fading speculative buying; a fundamental shock that speculators read correctly is the loss case.

**Data.** CFTC disaggregated managed-money net positions, weekly (public, served). Their change, not their level.

**Near existing work.** B1-F09 reads the level of the same positions (crowding, the level class); this reads the weekly change (NA/1: another transform class). B1-F33 reads producers' positions. Bessembinder (1992, RFS); De Roon, Nijman and Veld (2000, JF).

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_CMDTY16 | series_xs | transform=change | ladder: lookback [1, 2, 4]; max_age_days [8, 11, 15]; n_long [2, 3, 4, 5] | cot_disagg |
| commodities_daily | U_CMDTY8 | series_ts | transform=change | ladder: lookback [1, 2, 4]; max_age_days [8, 11, 15]; threshold [0.0, 0.02, 0.05, 0.1] | cot_disagg |

## B8-F295 Leveraged funds' flows in Treasury and currency futures reverse

`AF-a374bc2205e41c42` · sign **-** · flow

**Mechanism.** When leveraged funds add to their net futures positions, dealers and asset managers take the other side at a price concession that partly reverses over the following weeks.

**Counterparty.** Dealers and asset managers who supply liquidity to leveraged funds.

**Why it should persist.** Dealer balance sheets are constrained; hedge-fund flows recur.

**Kill condition.** No reversal after leveraged-fund position changes forward.

**Tail exposure.** Fading leveraged-fund buying; a macro shock they read correctly is the loss case.

**Data.** CFTC traders in financial futures, leveraged-fund net positions, weekly (public, served). Their change, not their level.

**Near existing work.** B1-F09 reads the TFF level on the same instruments (the level class). De Roon, Nijman and Veld (2000, JF) find hedging-pressure effects in financial as well as commodity futures; Bessembinder (1992, RFS).

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| dm_rates_daily | U_UST4 | series_ts | transform=change | ladder: lookback [1, 2, 4]; max_age_days [8, 11, 15]; threshold [0.0, 0.02, 0.05, 0.1, 0.2] | cot_tff |
| fx_daily | U_G10FX9 | series_ts | transform=change | ladder: lookback [1, 2, 4]; max_age_days [8, 11, 15]; threshold [0.0, 0.02, 0.05, 0.1, 0.2] | cot_tff |

## B8-F296 Heating-season calendar spreads tighten

`AF-c1035552f22755c1` · sign **+** · structural

**Mechanism.** Natural gas and heating oil storage is drawn down from the start of the heating season. Holders of the front contract are paid a convenience yield, and the front-against-next spread strengthens into the season.

**Counterparty.** Hedgers who roll their heating-season exposure.

**Why it should persist.** Storage cycles are fixed by climate.

**Kill condition.** No seasonal strengthening of the spreads forward.

**Tail exposure.** Long the front-against-next spread into winter; a mild winter with full storage is the loss case.

**Data.** Calendar anchors (rule, no data) on the served M1M2 spreads.

**Near existing work.** B3-F191 trades the heating-oil against gasoline spread and B3-F194 outright gas in spring; these are calendar spreads, not the carry factor's ranked slope. Working (1949, AER); Fama and French (1987, JB).

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_NG_M1M2_1 | scheduled_window | anchor=october_end_last_session, instruments=all | ladder: entry_sessions [0, 5, 10, 15, 20]; exit_offset [0, 5, 10]; reversal_sessions [0, 5, 10] | calendar_only |
| commodities_daily | U_HO_M1M2_1 | scheduled_window | anchor=september_end_last_session, instruments=all | ladder: entry_sessions [0, 5, 10, 15, 20]; exit_offset [0, 5, 10]; reversal_sessions [0, 5, 10] | calendar_only |

## B8-F297 The old-crop premium collapses at the crop switch

`AF-dc0a03c71b20569d` · sign **-** · structural

**Mechanism.** Before harvest, old-crop corn and soybeans are scarce and the front contract trades at a premium to the next. New-crop supply arrives around the end of August and the premium collapses.

**Counterparty.** Holders of old-crop inventory and the processors who bid for it.

**Why it should persist.** The crop calendar is fixed.

**Kill condition.** No weakening of the front-against-next spread around the crop switch forward.

**Tail exposure.** Short the front-against-next spread; a short new crop is the loss case.

**Data.** Calendar anchor (rule, no data) on the served corn and soybean M1M2 spreads.

**Near existing work.** B7-F275 trades the same spreads on WASDE stock revisions (a data driver, not a calendar); B1-F36 is harvest hedging pressure on outright grains. Working (1949, AER); Fama and French (1987, JB).

| domain | universe | kind | fixed | grid | data |
|---|---|---|---|---|---|
| commodities_daily | U_CORNSOY_M1M2_2 | scheduled_window | anchor=august_end_last_session, instruments=all | ladder: entry_sessions [0, 5, 10, 15, 20]; exit_offset [0, 5, 10]; reversal_sessions [0, 5, 10] | calendar_only |

## Data sources

| id | what | frequency | availability | licence | engine reads it today |
|---|---|---|---|---|---|
