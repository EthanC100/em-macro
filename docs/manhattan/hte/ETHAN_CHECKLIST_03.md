# Checklist for Ethan: exchange facts agents could not read (03-D13)

**Status:** DRAFT, 21 December 2026. Decided by master under Ethan's delegation (2026-12-21): Ethan reads these
because agents could not fetch the pages (cmegroup.com refuses agent fetches; LME and some JPX/ASX files did not
load). **Time:** about 60–90 minutes.

**How to fill it in.** Write each answer into this file (or reply to the master chat with the line numbers). For
each answer, add the page's date or version and the date you read it. A worker then copies the answers into
`reference/instruments_draft.json` and `reference/cost_sources_draft.json` and sets `verified` to true. Leave a
field blank if the page doesn't say. A blank is better than a guess.

## A. CME Group exchange fees (non-member, CME Globex, outright, per contract per side), USD

Pages:
- CBOT: https://www.cmegroup.com/company/files/cbot-fee-schedule-2026-10-01.pdf
- NYMEX and COMEX: https://www.cmegroup.com/content/dam/cmegroup/notices/ser/2026/09/ser-9799r.pdf
- CME: https://www.cmegroup.com/company/files/cme-fee-schedule-2026-10-19.xls
- If a file has moved, the index is https://www.cmegroup.com/company/clearing-fees/index

| root | product | exchange | fee (USD) | page and row | notes |
|---|---|---|---|---|---|
| ZT ZF ZN ZB | 2y/5y/10y/30y Treasury | CBOT | | | one row if all four are the same |
| ZQ | 30-Day Fed Funds | CBOT | | | |
| ZC ZW ZS ZM ZL ZO | corn, wheat, soybeans, meal, oil, oats | CBOT | | | |
| KE | KC HRW wheat | CBOT | | | |
| CL HO RB NG | crude, heating oil, RBOB, natural gas | NYMEX | | | |
| PL PA | platinum, palladium | NYMEX | | | |
| GC SI HG ALI | gold, silver, copper, aluminium | COMEX | | | |
| ES | E-mini S&P 500 | CME | | | IBKR example implies 1.38; please confirm |
| LE HE GF | live cattle, lean hogs, feeder cattle | CME | | | draft says 2.10 (read from search text); please confirm |
| DC | Class III milk | CME | | | |
| LBR | lumber | CME | | | |

Also from the same pages:
- the "CME Globex non-member" column name you used;
- whether any of these products has a holiday or promotional rate that is in force now.

## B. LME aluminium (root AH): every field is unverified

Pages:
- https://www.lme.com/metals/non-ferrous/lme-aluminium/contract-specifications
- https://www.lme.com/trading/trading-venues/trading-times
- https://www.lme.com/-/media/files/trading/access-the-market/fees-and-charges/lme-group-fees-and-charges-1-march-2026.pdf

| field | answer |
|---|---|
| lot size (tonnes) | |
| tick (USD per tonne) | |
| prompt structure: dailies to 3 months, weeklies, monthlies to how far? | |
| which prompt is the "3-month" benchmark, and how it rolls each day | |
| official price time and closing price time (UK time); which one is the daily settlement | |
| electronic (LMEselect) trading hours | |
| exchange fee per lot, per side (LMEselect, non-member/client) and the clearing fee | |
| any daily price limit (yes/no) | |

## C. Settlement times and ASX bond details

| root | field | page | answer |
|---|---|---|---|
| JB (JGB 10y, Osaka) | daily settlement price time (JST) and method; day-session close time | https://www.jpx.co.jp/english/derivatives/products/jgb/jgb-futures/01.html and https://www.jpx.co.jp/english/derivatives/rules/outline/dreu250000001ove-att/dreu250000001oy9.pdf | |
| XT (ASX 10y) | daily settlement time (Sydney) and method; day-session close | https://www.asx.com.au/documents/products/asx24-contract-specifications.pdf | |
| XT, YT | contract value formula (price is 100 − yield), coupon and face value, so a worker can compute the value of one tick | same PDF | |
| YT (ASX 3y) | daily settlement time and session close | same PDF | |
| XT, YT | is the fee schedule dated October 2024 still in force? (fee per side, AUD) | https://asxonline.com/content/dam/asxonline/public/notices/2024/october/axs-24-and-asx-clear(futures)-schedule-of-fees.pdf | |

## D. Small checks (5 minutes each)

| item | page | question |
|---|---|---|
| Eurex fee (FGBL, FGBS, FOAT, FBTP) | https://www.eurex.com/ex-en/markets/int/long-term-interest-rates/fix/government-bonds/Euro-Bund-Futures-137298 (price list link at the foot) | Is EUR 0.27 per contract charged per side? |
| CGB settlement window | https://www.m-x.ca/f_publications_en/daily_settlement_en.pdf | Does the "last minute before 15:00" rule (2018 document) still apply, or is there a newer procedure? |
| PL last trading day | https://www.cmegroup.com/rulebook/NYMEX/1a/105.pdf (rule 105101) | Does the last trading day fall in the contract month or in the month before? |
| first notice (CL, HO, RB, NG) | https://www.cmegroup.com/markets/energy/crude-oil/light-sweet-crude/specs (and the HO/RB/NG spec pages) | Confirm there is no first notice day before expiry. |
| RB months and hours | https://www.cmegroup.com/markets/energy/refined-products/rbob-gasoline.contractSpecs.html | Listed months, and whether Globex hours are the same as CL. |
| ES daily limit | https://www.cmegroup.com/markets/equities/sp/e-mini-sandp500.contractSpecs.html | Are the limits 7/13/20% down during regular hours, and 7% up/down overnight? |
| ZQ hours and limit | https://www.cmegroup.com/markets/interest-rates/stirs/30-day-federal-fund/specs | Globex hours; is there a daily price limit? |

## E. Cleveland Fed inflation nowcast launch date (03-D25, 2 minutes)

| item | page | question |
|---|---|---|
| public launch of the daily nowcasts | https://doi.org/10.26509/frbc-inflationnowcast (and the "Revisions and special notices" link on https://www.clevelandfed.org/indicators-and-data/inflation-nowcasting) | On what date did the Cleveland Fed first publish the daily inflation nowcasts on its website? Until this is answered, the catalogue uses 2015-01-01 as a conservative placeholder (`public_from` of `cleveland_nowcast`), decided by master under delegation on 2026-12-21. |

Nothing here is licensed data, and every answer can go into the public repository.
