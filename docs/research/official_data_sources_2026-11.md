# Official documentation for nine data sources (checked 30 November 2026)

For each source this note gives the publisher, release schedule and time zone, lag after the reference period,
revisions and first-release vintages, licence or redistribution terms, and how far back the history goes. It cites
only official pages, official PDFs and official APIs. It reports no trading or investment performance.

Labels:
- **Official** means the point is stated on an official page.
- **Observed** means it was read off an official API or archive on 30 November 2026.
- **Inference** means it is our reading and no official page states it.
- "Not stated" means no official page we read says it.

## Binding notes for any data contract

1. **SARB data stays out of the public repository.** The SARB's terms say its content "may not be copied,
   reproduced, adapted, published or distributed in any form whatsoever without the prior written consent of the
   South African Reserve Bank". So no SARB series (including the rand per US dollar series, EXCX135D) may be captured
   into this public repository or published from it. That covers raw values, derived rows and cached API responses.
   The rand stays on the Federal Reserve H.10 series (DEXSFUS on FRED) unless Ethan obtains the SARB's written consent
   or a licensed source.
2. **Inferred release time zones mean next-session availability.** The publishers do not state a release time zone
   for the MSPD, H.4.1 or H.10. This note infers it from FRED's and Fiscal Data's calendars. Until the publisher
   confirms the release time and zone, any data contract must treat each of these series as usable only from the next
   session after its release date, not from the release time on the release date.

## Summary

| Source | Publisher | Release (local time) | Lag | Revisions / vintages | Licence | History from |
|---|---|---|---|---|---|---|
| PTAX | Banco Central do Brasil (Depin) | 4 windows, 10:00–13:10 Brasília; closing rate with the last window | Same day, about 13:00–13:15 Brasília | No policy stated; no vintages | ODbL (dataset); reproduction allowed with source cited | 28 Nov 1984 |
| Banxico FIX | Banco de México | From 12:00 Mexico City time; in the DOF the next banking day | Same day | No FIX policy; DOF value is binding; no vintages | Use and reproduction allowed with source and URL | 12 Nov 1991 (SF43718) |
| SARB rand per US dollar | South African Reserve Bank | Rate measured about 10:30 SAST; release time not stated | Same day (observed) | No policy; no vintages | **Prior written consent needed; not for this repo** | 2 Jan 1970 (EXCX135D) |
| CFTC COT (BRL, MXN, ZAR) | CFTC Division of Market Oversight | Fri 3:30 p.m. ET, Tuesday data; twice weekly from end-2026 | 3 days (2 days after the change) | "Not updated once published", but corrections are on record; no vintages | Public domain, acknowledgement requested | Legacy 1986; codes from 1995/1995/1998 |
| Treasury auctions | Bureau of the Fiscal Service | Announced days ahead, embargoed 11:00 ET; bills close 11:30 ET, coupons 1:00 p.m. ET | Minutes after close (observed) | No policy; Fiscal Data rows overwritten; per-auction PDFs act as vintages | Fiscal Data: commercial reuse allowed | 1979 (Fiscal Data); PDFs from 1997 |
| MSPD | Bureau of the Fiscal Service | 4th business day of the month; time not stated | About 4 business days | No policy; one PDF per month | Fiscal Data: commercial reuse allowed | Tables 2001; PDFs 1869 |
| H.4.1 | Federal Reserve Board | Thursday, generally 4:30 p.m. (ET) | 1 day after the Wednesday | Archived releases kept as published; ALFRED from 2011 | Public domain, citation requested | Archive 1996; FRED 2002 |
| FOMC calendar | FOMC / Federal Reserve Board | Statement 2:00 p.m. ET; minutes 3 weeks later | n/a | Dates tentative until the previous meeting | Public domain, citation requested | Calendar 2021–2027; minutes 1936–1967, 1993– |
| H.10 / FRED | Federal Reserve Board (rates certified by FRBNY) | Monday 4:15 p.m. ET for the previous week | 3–7 days | "Past releases are not revised"; ALFRED from 2014 | Board: public domain. FRED: terms apply | ZAR 1980, MXN 1993, BRL 1995 |

---

## 1. BCB PTAX (USD/BRL)

- **Publisher.** Banco Central do Brasil, Departamento das Reservas Internacionais (Depin), as named on the open-data
  dataset page.
  - Rules: Resolução BCB nº 45 of 24 November 2020, in force since 1 January 2021. It replaced Circulars 3.506/2010,
    3.537/2011 and 3.706/2014.
- **Schedule (Res. 45, arts. 2–4).**
  - There are "quatro consultas por dia, com duração de dois minutos cada", starting at random times within
    10h00–10h10, 11h00–11h10, 12h00–12h10 and 13h00–13h10.
  - Dealers quote bid and offer for spot USD/BRL settling D+2.
  - Each window's rate is the mean of the quotes after dropping the two highest and the two lowest. It is released
    straight after it is validated.
  - The daily PTAX is the mean of the four windows. It is published together with the last window's result.
  - On days with different market hours, a Comunicado announced in advance sets the windows.
  - The resolution gives no time zone. *Inference:* the times are Brasília time, UTC−3, with no daylight saving time.
- **Lag.** Same day. *Observed* on 25–26 November 2026: the closing ("Fechamento") bulletin was timestamped about
  13:02–13:11 in the Olinda API.
- **Revisions and vintages.**
  - No revision or correction policy is stated, and BCB offers no first-release vintages.
  - The dataset disclaimer takes no responsibility for errors "salvo a paridade relativa ao dólar dos Estados Unidos
    da América em relação ao real".
- **Licence.**
  - The open-data dataset is published under the Open Data Commons Open Database License (ODbL).
  - The site terms say "É permitida a reprodução total ou parcial … preservada a integridade das informações e citada
    a fonte."
- **History.**
  - Daily bulletins exist "desde 28 de novembro de 1984".
  - The rate was administered until March 1990.
  - It was a volume-weighted average of interbank trades until 30 June 2011, and has used dealer windows since
    1 July 2011.
  - SGS series 1 (sell) and 10813 (buy) start 28/11/1984. Early values are in old currency units, for example
    2828.0000.
  - *Observed:* Olinda `CotacaoDolarPeriodo` starts 1984-12-03, and its early dates do not line up with SGS. Check
    early-history alignment before use.
- **Sources:**
  - [Resolução BCB 45](https://www.bcb.gov.br/api/conteudo/app/normativos/exibenormativo?p1=Resolu%C3%A7%C3%A3o%20BCB&p2=45)
  - [Open-data dataset](https://dadosabertos.bcb.gov.br/dataset/taxas-de-cambio-todos-os-boletins-diarios)
  - [Olinda PTAX API](https://olinda.bcb.gov.br/olinda/servico/PTAX/versao/v1/odata/)
  - [SGS series 1](https://api.bcb.gov.br/dados/serie/bcdata.sgs.1/dados?formato=json)
  - [BCB site terms](https://www.bcb.gov.br/acessoinformacao/politicaprivacidade)

## 2. Banxico FIX (USD/MXN)

- **Publisher.** Banco de México. Rules: Circular 3/2012, arts. 164–173, as amended (including Circular 1/2020).
- **Schedule.**
  - Art. 165 sets three sampling periods: 9:00:00–9:59:00, 10:00:00–10:59:00 and 11:00:00–12:00:00. At a random
    moment in each, Banxico takes the best bid and offer from FX trading platforms and averages them.
  - Art. 166: the FIX is the mean of the three, rounded to four decimals. Arts. 167–170 set a fallback that uses
    quotes requested from banks.
  - Art. 5: times are in the Mexico City time zone. *Inference:* that is UTC−6 all year, with no daylight saving time
    since 2022.
  - "Banco de México informs the FIX from 12 o'clock onwards each banking day."
  - It is published in the Diario Oficial (DOF) "on the next banking day of its determination". Obligations in USD
    payable in Mexico use the rate published in the DOF on the previous banking day. So a FIX set on day T appears in
    the DOF at T+1 and applies to payments at T+2.
- **Lag.** Same day, from 12:00 Mexico City time.
  - Art. 173: the names and quotes of participants become public from the third banking day.
- **Revisions and vintages.**
  - No FIX-specific policy is stated. The value published in the DOF is the legally binding one.
  - Banxico's general disclaimer says "discrepancies could eventually arise as information is revised".
  - No vintages are offered.
- **Licence.** "Banco de México hereby authorizes the general public to use and reproduce the information contained
  herein", with the source and Banxico's URL stated.
- **History.** SIE series SF43718 (FIX by determination date) gives "Fecha inicial: 12/11/1991". SF60653 (by payment
  date) starts 14/11/1991.
- **Sources:**
  - [FIX page](https://www.banxico.org.mx/tipcamb/tipCamMIAction.do?idioma=en)
  - [Circular 3/2012](https://www.banxico.org.mx/marco-normativo/normativa-emitida-por-el-banco-de-mexico/circular-3-2012/operaciones-instituciones-cre.html)
  - [SIE table CF102](https://www.banxico.org.mx/SieInternet/consultarDirectorioInternetAction.do?sector=6&accion=consultarCuadro&idCuadro=CF102&locale=es)
  - [Usage policy](https://www.banxico.org.mx/footer-en/disclaimer-usage-policies-ban.html)

## 3. South African Reserve Bank: rand per US dollar

**Caveat.** We found no SARB FX benchmark called the "rand reference rate", meaning one with a published
window-based methodology like PTAX or FIX. The benchmarks SARB has administered since 2022–23 are interest rates,
such as ZARONIA. The SARB's official daily bilateral rate is the "Rand per US Dollar" series, and the facts below are
about that series. If "rand reference rate" means a specific document, a link to it would let this section be checked
again.

- **Publisher.** South African Reserve Bank, through its statistics and key-statistics pages.
- **Method and schedule.**
  - The series description reads: "Weighted average of the banks' daily rates at approximately 10:30 am. Weights are
    based on the banks' foreign exchange transactions." The series code is EXCX135D.
  - The September 2026 Quarterly Bulletin says the rates are "as measured at 10:30 South African time". *Inference:*
    that is SAST, UTC+2, with no daylight saving time.
  - The banks are not named and no release time is stated.
- **Lag.** *Observed:* the 30 November 2026 value (17.4035) was already in the SARB web API by 14:46 UTC that day.
- **Revisions and vintages.**
  - No correction policy is stated.
  - The disclaimer says SARB does not guarantee "the availability or the accuracy of information".
  - No vintages are offered.
- **Licence (restrictive).** Content "may not be copied, reproduced, adapted, published or distributed in any form
  whatsoever without the prior written consent of the South African Reserve Bank".
  - **Repository rule:** no SARB data may be captured into or published from this public repository. The rand
    stays on H.10 (DEXSFUS) unless Ethan obtains the SARB's written consent or a licensed source (binding note 1).
- **History.**
  - *Observed:* the SARB web API returns daily values from 1970-01-02 (0.7152).
  - It does not say whether the method was the same that far back.
  - The trade-weighted NEER/REER indices are separate series, reweighted in September 2026 (2022=100).
- **Sources:**
  - [Current market rates](https://www.resbank.co.za/en/home/what-we-do/statistics/key-statistics/current-market-rates)
  - [QB Sept 2026 exchange-rate note](https://www.resbank.co.za/content/dam/sarb/publications/quarterly-bulletins/quarterly-bulletin-publications/2026/september/2-exchange-rate-revision.pdf)
  - [Disclaimer](https://www.resbank.co.za/en/home/quick-links/disclaimer)
  - [SARB web API, EXCX135D](https://custom.resbank.co.za/SarbWebApi/WebIndicators/Shared/GetTimeseriesObservations/EXCX135D/1900-01-01/2026-12-31)
    (undocumented endpoint behind the website)

## 4. CFTC Commitments of Traders: CME BRL, MXN and ZAR futures

- **Publisher.** CFTC Division of Market Oversight. The Division of Data leads the move to twice-weekly reports.
- **Schedule.**
  - "The Commitments of Traders reports are released at 3:30 p.m. Eastern time", "usually … on Friday". The data are
    "as of the close of business of Tuesday".
  - "Federal holidays may delay release by one or two days." The 2026 schedule has Monday releases on 5 Jan,
    22 Jun, 6 Jul, 16 Nov, 30 Nov and 28 Dec.
  - *Upcoming change:* press release 9316-26 (27 October 2026) says publication goes twice weekly "by the end of
    2026". Monday data will come out on Wednesday and Wednesday data on Friday, both "at 3:30 p.m. ET". Latency drops
    "from three days to two days".
  - *Disruptions:* publication stopped from 1 October to 12 November 2025 during the lapse in appropriations. The
    backlog was published in date order and caught up by 29 December 2025. Reports were also not published during
    the shutdown of December 2018 to January 2019.
- **Lag.** 3 days, Tuesday to Friday.
- **Revisions and vintages.**
  - FAQ: "No, historical data is not updated once published."
  - The Special Announcements page nevertheless records corrected and reissued reports, for example 2017, 2018 and
    2014.
  - The TFF history before 2010 was backcast using later trader classifications. The CFTC says this "diminishes the
    data's accuracy as it goes further back in time".
  - Only the current history files and the API are available. First-release vintages are not stated as available.
- **Licence.** "Government information at the CFTC website is in the public domain … may be freely distributed and
  copied". The CFTC asks for "appropriate acknowledgement".
- **History.**
  - Legacy reports from 15 January 1986. Disaggregated and TFF from 13 June 2006; TFF was launched on
    22 July 2010.
  - These contracts are in Legacy and TFF, both Futures Only and Combined. They are not in Disaggregated.
  - *Observed* in the public reporting API:

  | Contract | CFTC code | Legacy futures-only first date | TFF futures-only first date |
  |---|---|---|---|
  | Brazilian real | 102741 | 1995-11-21 | 2011-04-05 |
  | Mexican peso | 095741 | 1995-05-23 | 2006-06-13 |
  | South African rand | 122741 | 1998-06-02 | 2010-03-09 |

  - BRL has no rows from 1999 to 2011, and ZAR has none from 2000 to 2014 apart from one 2010 row. Both are
    intermittent afterwards. *Inference:* these are weeks below the reporting thresholds.
- **Sources:**
  - [COT FAQ](https://www.cftc.gov/MarketReports/CommitmentsofTraders/index.htm)
  - [Release schedule](https://www.cftc.gov/MarketReports/CommitmentsofTraders/ReleaseSchedule/index.htm)
  - [Special announcements](https://www.cftc.gov/MarketReports/CommitmentsofTraders/HistoricalSpecialAnnouncements/index.htm)
  - [History files](https://www.cftc.gov/MarketReports/CommitmentsofTraders/HistoricalCompressed/index.htm)
  - [TFF notes](https://www.cftc.gov/MarketReports/CommitmentsofTraders/ssLINK/tfmexplanatorynotes)
  - [PR 9316-26](https://www.cftc.gov/PressRoom/PressReleases/9316-26)
  - [PR 9138-25](https://www.cftc.gov/PressRoom/PressReleases/9138-25)
  - [Web policy](https://www.cftc.gov/WebPolicy/index.htm)
  - [Legacy API](https://publicreporting.cftc.gov/resource/6dca-aqww.json)
  - [TFF API](https://publicreporting.cftc.gov/resource/gpe5-46if.json)

## 5. US Treasury auction announcements and results

- **Publisher.**
  - The announcement and results PDFs are headed "Department of the Treasury | Bureau of the Fiscal Service".
  - Quarterly refunding statements come from the Assistant Secretary for Financial Markets.
- **Schedule.**
  - The tentative auction schedule covers "the next six months" and is "released at each Quarterly Refunding".
    Refundings are "usually on the first Wednesday of February, May, August, and November".
  - The November 2026 refunding was released at 8:30 a.m. on 4 November 2026. The next is on 3 February 2027.
  - Typical announcement patterns:
    - 4- and 8-week bills are announced Tuesday and auctioned Thursday.
    - 13- and 26-week bills are announced Thursday and auctioned the following Monday.
    - Coupon securities are auctioned "a few business days later".
  - Announcements are embargoed until 11:00 a.m. ET, for example "Embargoed Until: 11/19/2026 - 11:00 AM".
  - Auction close times:
    - Bills: noncompetitive 11:00 a.m. ET, competitive 11:30 a.m. ET.
    - Notes, bonds and FRNs: noncompetitive 12:00 p.m. ET, competitive 1:00 p.m. ET.
    - Close times are earlier on early-close days.
- **Lag.** No official release time for results is stated; the results PDFs carry only "For Immediate Release" and a
  date.
  - *Observed:* the TreasuryDirect web service shows `updatedTimestamp` about 3–5 minutes after the close.
  - The Fiscal Data auctions dataset is "Released As Needed".
- **Revisions and vintages.**
  - No correction policy is stated.
  - Fiscal Data rows are created at announcement and filled in with results later. They are overwritten, not
    versioned.
  - A new table, "Treasury Securities Auctions Data (Updated)", has run since 2026-01-02. TreasuryDirect says
    additional fields were added in "April 2008 & October 2026".
  - The per-auction PDF and XML archive is the nearest thing to first-release vintages.
- **Licence.**
  - Fiscal Data: "available to copy, adapt, redistribute, or otherwise use for non-commercial and commercial purposes".
  - TreasuryDirect's own terms are narrower ("non-commercial personal use only"). Fiscal Data is the cleaner source to
    take the data from.
- **History.**
  - The Fiscal Data auctions dataset runs from 11/15/1979.
  - TreasuryDirect Auction Query covers TIPS from 1997 and all other types from 27 July 1998.
  - Announcement PDFs start 1997-01-21 and results PDFs 1997-01-29. XML files start in April 2008.
- **Sources:**
  - [Fiscal Data auctions](https://fiscaldata.treasury.gov/datasets/treasury-securities-auctions-data/)
  - [Auction timing](https://www.treasurydirect.gov/auctions/general-auction-timing/)
  - [Auction FAQs](https://www.treasurydirect.gov/help-center/faqs/auction-faqs/)
  - [Auction Query](https://www.treasurydirect.gov/auctions/auction-query/)
  - [Announcement and results archive](https://www.treasurydirect.gov/auctions/auction-previous-announcements-results/)
  - [Example announcement PDF](https://www.treasurydirect.gov/instit/annceresult/press/preanre/2026/A_20261119_7.pdf)
  - [Quarterly refunding documents](https://home.treasury.gov/policy-issues/financing-the-government/quarterly-refunding/most-recent-quarterly-refunding-documents)
  - [Fiscal Data licence](https://fiscaldata.treasury.gov/about-us/)
  - [TreasuryDirect terms](https://www.treasurydirect.gov/legal-information/terms/)

## 6. Monthly Statement of the Public Debt (MSPD)

- **Publisher.** The Bureau of the Fiscal Service ("compiled and published by"). The dataset moved from TreasuryDirect
  to Fiscal Data on 5 May 2022.
- **Schedule.** "Data is published on the fourth business day of each month, detailing the debt as of the end of the
  previous month."
  - The next release is 12/04/2026.
  - The time of day is not stated. *Observed:* the Fiscal Data release-calendar API lists 20:00 with no time zone.
  - **Data contract:** the release time zone is inferred, so the MSPD is usable only from the next session after
    its release date until Fiscal Data confirms the time (binding note 2).
- **Lag.** About 4 business days after month end. "Gifts to Reduce the Public Debt" are reported one month later.
- **Revisions and vintages.**
  - No policy is stated.
  - All API tables are re-stamped `last_updated` at each release, so the API cannot show whether past values changed.
  - The archive keeps one PDF per month. These serve as as-published copies, although we cannot confirm that none was
    replaced.
- **Licence.** Fiscal Data open-data statement (as in section 5).
- **History.**
  - Machine-readable tables run from 01/31/2001. Before 2007, redemptions and inflation adjustments are combined.
  - The PDF archive runs from January 1869.
  - Excel files start in April 1997.
- **Sources:**
  - [Fiscal Data MSPD](https://fiscaldata.treasury.gov/datasets/monthly-statement-public-debt/)
  - [Published files API](https://api.fiscaldata.treasury.gov/services/dtg/publishedfiles?dataset_id=015-BFS-2014Q1-11)
  - [TreasuryDirect move notice](https://treasurydirect.gov/government/public-debt-reports/)

## 7. Federal Reserve H.4.1 (Factors Affecting Reserve Balances)

- **Publisher.** Board of Governors of the Federal Reserve System.
- **Schedule.** "These data are released each Thursday, generally at 4:30 p.m." The release moves to the next business
  day when Thursday is a federal holiday; the latest was Friday 27 November 2026.
  - The Board's pages give no time zone. FRED lists the release at 3:30 p.m. US Central, which is 4:30 p.m. ET.
  - **Data contract:** the release time zone is inferred, so H.4.1 is usable only from the next session after its
    release date until the Board confirms the time zone (binding note 2).
- **Lag.** One day. The release shows Wednesday levels and averages for the week ended that Wednesday.
- **Revisions and vintages.**
  - No policy is stated.
  - The technical Q&A says "All releases prior to the April 18, 2013, release will remain in their original form".
    The archived releases are therefore as published.
  - ALFRED vintages for WALCL run from 2011-07-07.
- **Licence.** "Unless otherwise indicated, information on Board's website is in the public domain and may be copied
  and distributed without permission." The Board asks to be cited as the source. FRED tags WALCL "Public Domain:
  Citation Requested".
- **History.**
  - The archive of releases starts on 27 June 1996.
  - Most FRED series start 2002-12-18.
  - The Board's Data Download Program is being wound down: preformatted packages end on 31 March 2027 and the page is
    removed on 1 July 2027.
- **Sources:**
  - [H.4.1 release page](https://www.federalreserve.gov/releases/h41/)
  - [Technical Q&A](https://www.federalreserve.gov/releases/h41/h41_technical_qa.htm)
  - [FRED release](https://fred.stlouisfed.org/release?rid=20)
  - [ALFRED WALCL](https://alfred.stlouisfed.org/series?seid=WALCL)
  - [Board disclaimer](https://www.federalreserve.gov/disclaimer.htm)

## 8. FOMC meeting calendar

- **Publisher.** Federal Open Market Committee, published on the Board's site.
- **Schedule.**
  - 2026 meetings: Jan 27–28, Mar 17–18\*, Apr 28–29, Jun 16–17\*, Jul 28–29, Sep 15–16\*, Oct 27–28, Dec 8–9\*.
  - 2027 meetings: Jan 26–27, Mar 16–17, Apr 27–28, Jun 8–9, Jul 27–28, Sep 14–15, Oct 26–27 ("Monetary Policy
    Strategy Meeting"), Nov 16–17.
  - \* marks a meeting associated with a Summary of Economic Projections.
  - "Each meeting date is tentative until confirmed at the meeting immediately preceding it." The page lists unscheduled
    actions too, for example a 2025 notation vote.
  - Statements are released at 2:00 p.m. ET; the 28 October 2026 statement was "For release at 2:00 p.m. EDT". This is
    shown on the statements, not on the calendar page.
  - Minutes "are released three weeks after the date of the policy decision", also at 2:00 p.m.
- **Revisions.** None stated. Calendar dates can change until they are confirmed.
- **Licence.** Board public-domain statement (as in section 7).
- **History.**
  - The calendar page covers 2021–2027.
  - The historical materials page has minutes for 1936–1967 and from 1993 onward.
  - Transcripts and staff documents are released with about a five-year lag.
- **Sources:**
  - [FOMC calendars](https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm)
  - [Historical materials](https://www.federalreserve.gov/monetarypolicy/fomc_historical.htm)
  - [Statement of 28 Oct 2026](https://www.federalreserve.gov/newsevents/pressreleases/monetary20261028a.htm)

## 9. Federal Reserve H.10 (Foreign Exchange Rates) and its posting on FRED

- **Publisher.** Federal Reserve Board. "The data are noon buying rates in New York for cable transfers payable in the
  listed currencies. The rates have been certified by the Federal Reserve Bank of New York for customs purposes as
  required by section 522 of the amended Tariff Act of 1930."
  - FRED (Federal Reserve Bank of St. Louis) reposts the series.
- **Schedule.** "On Mondays at 4:15 p.m. the Federal Reserve Board releases daily bilateral exchange rates … for the
  previous business week." If Monday is a federal holiday, the release is on the next business day.
  - FRED lists the release at 3:15 p.m. US Central, which is 4:15 p.m. ET. FRED showed the three series updated
    "Nov 23, 2026 3:16 PM CST".
  - **Data contract:** the release time zone is inferred, so H.10 series (including DEXSFUS for the rand) are usable
    only from the next session after their release date until the Board confirms the time zone (binding note 2).
  - G.5 (monthly averages) is a separate release.
- **Lag.** 3–7 calendar days. For example, the 23 November release covered 16–20 November.
- **Revisions and vintages.**
  - "Be advised that past releases are not revised and may not reflect subsequent revisions to the data." So the data
    can be revised, but archived releases keep their first-print values.
  - The release archive starts 5 July 1996.
  - ALFRED vintages for DEXMXUS and DEXSFUS start 2014-03-18.
- **Licence.**
  - The Board's public-domain statement applies.
  - The FRED series carry "Public Domain: Citation Requested".
  - FRED terms allow internal commercial use and display with attribution to FRED and the source. They prohibit
    storing, caching or archiving data through the FRED API, and using FRED data to train machine learning.
- **History on FRED.** DEXSFUS from 1980-01-02, DEXMXUS from 1993-11-08, DEXBZUS from 1995-01-02. The Board's
  historical South Africa table starts in January 1971, quoted in US dollars per rand.
- **Sources:**
  - [H.10 about](https://www.federalreserve.gov/releases/h10/about.htm)
  - [H.10 release](https://www.federalreserve.gov/releases/h10/)
  - [FRED H.10](https://fred.stlouisfed.org/release?rid=17)
  - [FRED calendar](https://fred.stlouisfed.org/releases/calendar?rid=17&y=2026)
  - [DEXBZUS](https://fred.stlouisfed.org/series/DEXBZUS)
  - [DEXMXUS](https://fred.stlouisfed.org/series/DEXMXUS)
  - [DEXSFUS](https://fred.stlouisfed.org/series/DEXSFUS)
  - [ALFRED DEXSFUS](https://alfred.stlouisfed.org/series?seid=DEXSFUS)
  - [FRED legal](https://fred.stlouisfed.org/legal/)
