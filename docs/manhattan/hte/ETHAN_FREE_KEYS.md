# Free API keys that would unlock more 2-year yields (optional; no action needed now)

**Status:** for Ethan's optional list (master, 22 December 2026). Each key below is free. It would serve one more
economy of `rate_diff_2y` (chat 02's B1-F11), with the same next-day treatment as the eight already served
(REAL_DATA sections 19 and 27). No key is needed for anything built so far.

Under the network rules a key is stored as an environment network secret (never in the repository, a commit or a
chat). Then the adapter is built and tested on a synthetic file first.

| economy | who issues the key | where to sign up | what it unlocks |
|---|---|---|---|
| KR | Bank of Korea, ECOS Open API | ecos.bok.or.kr → Open API → apply for an authentication key | Korea Treasury Bond 2-year yield, daily (`rate_diff_2y:KR`) |
| TH | Bank of Thailand, API portal | apiportal.bot.or.th → register, then subscribe to the statistics APIs | Thai government bond 2-year yield, daily (`rate_diff_2y:TH`) |
| CL | Banco Central de Chile, statistics API (BDE) | si3.bcentral.cl → "Estadísticas" → web services registration (user and password) | Central Bank bond (BCP) 2-year yields, daily (`rate_diff_2y:CL`) |
| MX | Banco de México, SIE API | banxico.org.mx → SIE API → "token" request page | Bono M / CETES yields from SIE, daily; the exact 2-year series id still to be checked (`rate_diff_2y:MX`) |
| CZ | Czech National Bank, ARAD | cnb.cz → ARAD data API → request an API key | Czech government bond 2-year yield, daily (`rate_diff_2y:CZ`) |

**Not a key:** NZ. The Reserve Bank of New Zealand publishes table B2 (`hb2-daily.xlsx`, wholesale interest rates,
2-year government bond) free, but its site refuses automated downloads. Possible routes: a person downloads the
file now and then (a manual capture, with the date it was downloaded), or RBNZ's terms allow a scripted fetch with
a stated user agent (to check).

Still unserved with no free route found: HU (the AKK page has moved), and BR, CO, PL and ZA (no free official daily
2-year series).

## Keys that would make more forward capture automatic (master, 23 December 2026)

Each key is free and goes in the environment's network secrets, never the repository. "Executables" is chat 02's
count of screened executables that read the source (dense, after the re-export; FORWARD_CAPTURE_AUDIT.md). Until a
key exists, these sources have no forward capture, so their families starve after freeze.

| key | who issues it | where to sign up | what it makes automatic | executables |
|---|---|---|---|---:|
| EIA Open Data API key | US Energy Information Administration | eia.gov/opendata → register (email) | `eia_wpsr` (weekly petroleum: refinery utilisation, Cushing, commercial stocks) and `eia_storage` (weekly gas storage) | 17,280 + 7,488 |
| NASS Quick Stats API key | USDA National Agricultural Statistics Service | quickstats.nass.usda.gov/api → request a key (email) | `nass_crop_progress`, `nass_cattle_on_feed`, `nass_hogs_pigs` | 6,336 + 2,880 + 1,920 |
| FAS Open Data API key | USDA Foreign Agricultural Service | apps.fas.usda.gov/opendatawebv2 → API key | `usda_esr` (weekly export sales) | 8,160 |
| MyMarketNews API key | USDA Agricultural Marketing Service | mymarketnews.ams.usda.gov → My Account → API key | `usda_ams` (boxed beef and pork cutout, grain cash bids) | 5,568 |
| FRED API key | Federal Reserve Bank of St. Louis | fredaccount.stlouisfed.org → API keys | CPI and employment release dates in `us_release_calendar` (today a yearly manual entry, HUMAN_QUEUE.md) | part of 3,744 |

| Banco Central de Chile statistics API (user + password) | Banco Central de Chile | si3.bcentral.cl/Siete/es/Siete/API → register | `cpi_yoy:CL` forward (the OECD CPI vintages stop at 2023-12) and `rate_diff_2y:CL` | part of `cpi_vintages` 2,880 + part of 2,880 |
| INEGI indicators API token | INEGI (Mexico) | inegi.org.mx/servicios/api_indicadores.html → request a token (email) | `cpi_yoy:MX` forward (the OECD CPI vintages stop at 2026-01) | part of `cpi_vintages` 2,880 |
| Banxico SIE API token | Banco de México | banxico.org.mx/SieAPIRest → token request page | `rate_diff_2y:MX`, and `cpi_yoy:MX` as an alternative to INEGI | part of 2,880 |

Each still needs its converter after the key arrives (chat 03 builds it against a synthetic file, then checks it live).
The CL and MX CPI series would then be spliced on to the OECD history under master's rule (the last 60 overlap
months within 0.1pp; `scripts/manhattan_cpi_splice.py`).

## Checking the keys: one command

```
python scripts/manhattan_check_keys.py
```

For each key it reads the environment variable below, makes one tiny live call, and prints OK, MISSING or REJECTED,
plus the executable-reads the key unlocks. It never prints a key. Missing keys are fine: every key is optional.

| key | environment variable(s) |
|---|---|
| FRED | `FRED_API_KEY` |
| EIA | `EIA_API_KEY` |
| NASS | `NASS_API_KEY` |
| FAS/ESR | `FAS_API_KEY` |
| AMS | `AMS_API_KEY` |
| Banco Central de Chile | `BCCH_USER` and `BCCH_PASS` |
| INEGI | `INEGI_TOKEN` |
| Banxico | `BANXICO_TOKEN` |
