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
