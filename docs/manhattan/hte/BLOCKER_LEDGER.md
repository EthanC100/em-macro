# Blocker ledger: every remaining unserved reference (chat 03 with chat 02; master, 23 December 2026)

Each remaining unserved reference of chat 02's snapshot (`tests/data/chat02_refs_601d746.json`, 1,462 references)
is in exactly one bucket. Regenerate the reference list with `python scripts/manhattan_coverage_table.py`;
executable counts are chat 02's census (column "executables"; *pending* until chat 02 sends them).

Buckets:
- **S, structural:** the data cannot be served point in time from a free source; the reason is the catalogue's
  structural reason (`source_catalogue.STRUCTURAL_REASONS`) or `licensed`. Chat 02's SR/1 handles these.
- **E, Ethan-actionable:** one step by Ethan unblocks it (a free key, a manual download, a terms or licence read);
  the step is written out.
- **R, awaiting the Norgate re-export:** served by the catalogue, blocked only because a root is not in the 2026-11
  export (chat 02's census).

Not counted here: 56 rows of chat 02's own characteristic strings (`coskew252:FX_*`, `idvol63:*`, `resmom:*`,
`ret5:*`), which its converter computes (path "runner characteristic").

## S: structural

| refs | n | reason | why |
|---|---:|---|---|
| cot_tff: SEK, NOK, FX_USDSEK, FX_USDNOK | 4 | not_published | CFTC publishes no TFF report for SEK or NOK futures |
| industrial_production:TH | 1 | no_pit_source | OIE's MPI is latest-only and rebased; proxy rejected (02-D27) |
| current_account:CO | 1 | no_pit_source | BanRep releases archived 2001-2005 and 2014-2019 only; bot challenge |
| record:index_inclusion_dates | 1 | no_complete_free_archive | no free provider archive; a partial table would bias B1-F06 |
| record:syndication_dates | 1 | mechanism_needs_unavailable_mandate_dates | mandate dates only for Ireland |
| norgate_cumret: HG_minus_ALI, TY_vs_world_mtd | 2 | not in subscription (ALI, JB) | no substitution (a reduced universe is a new hypothesis) |
| em_real_5y: 9 EM | 9 | no HTE domain (03-D9) | read only by EM-swap hypotheses; no free daily EM 5-year yield |
| rrr_changes: 9 EM | 9 | no HTE domain (03-D9) | read only by EM-swap hypotheses; the ratio level has no free history |
| rate_diff_2y: BR, PL, CO, ZA | 4 | no free official daily 2-year series (BR, PL); CO and ZA sources unverified | |
| eq_bond_qtd: GB, US | 2 | licensed | index levels |
| levetf_rebalance: CL, GC, NG | 3 | licensed | issuer holdings; licence and history unverified |

## E: Ethan-actionable

| refs | n | step |
|---|---:|---|
| rate_diff_2y:NZ | 1 | In a browser, open rbnz.govt.nz, Statistics, Exchange and interest rates, Wholesale interest rates (table B2); download `hb2-daily.xlsx` (and any historical daily file) unchanged; sheet "Data", group "Secondary market government bond yields", "2 year". Hand the files to the sealed runner's manual capture (latest-only; record the download date). The site refuses scripted access. |
| rate_diff_2y: KR, TH, CL, MX, CZ | 5 | Register free API keys: BOK ECOS (KR), BOT API (TH), BCCh (CL, registration), Banxico SIE token (MX), CNB ARAD (CZ). Keys go in the environment's network secrets, never the repository (ETHAN_FREE_KEYS.md). |
| rate_diff_2y:HU | 1 | AKK's benchmark-yield page has moved; chat 03 can search again if Ethan wants HU. |
| record:dm_auction_dates (GB part) | 0 | Read the UK DMO terms of use before the first GB capture (the page is behind a bot check). Served already. |
| rig_counts: oil, gas | 2 | Baker Hughes refuses automated fetches: a manual download of the weekly archive workbook, captured as canonical_vintage, used from the next trading day after Friday 13:00 ET. |
| tfx_retail_fx: 8 | 8 | Read TFX's terms for the Click 365 open-position history before a capture (03-D12). |
| bcom_weight_change: 17 roots | 17 | Bloomberg's annual "BCOM target weights" press releases are public; read bloomberg.com's terms for collecting about 8 releases (2012-2019), then a manual table. |
| certified_stocks: CC, KC, SB | 3 | ICE certified stocks need a login (paid): a licence decision. |
| exchange_stocks: ALI, GC, HG, SI | 4 | COMEX warehouse stocks: CME daily reports (free for CME products; no adapter yet); ALI is outside the subscription. |
| cb_balance_sheets: boe_rel, riks_rel, snb_rel | 3 | BoE, Riksbank and SNB total-asset files: manual downloads (the Fed, ECB and BoJ shares are served). |
| current_account:TH | 1 | Master's decision pending: build from the BOT monthly press releases (real vintages from 2006) or type no_pit_source. |

*Pending placement (chat 02's census decides whether each is on the servable path):* dividend_calendar (6),
ext_debt_service (4), fiscal_balance (2), foreign_bond_holdings (11), foreign_equity_netbuy (6), fx_reserves (11),
record:em_auction_dates, record:jp_lifer_plan_dates.

## R: awaiting the Norgate re-export

Roots on Norgate's list requested for the re-export: ZT, ZF, ZN, ZB, ZQ, CGB, FGBS, C, W, RC, XT, ZO, DC, OJ, YT.
The catalogue serves every reference on them; chat 02's census counts the executables they block.
