# Chat 04: review of chat 03's BLOCKER_LEDGER.md and the TH current-account guard

Reviewer: chat 04, 23 December 2026, at claude/m03-data-fills @ 1cdda9bc. The review checks:
- `docs/manhattan/hte/BLOCKER_LEDGER.md`;
- the method of the TH guard (REAL_DATA.md, current account, 53a97361).

The question put to it: is anything labelled structural (bucket S) that a free point-in-time source could actually
clear?

These are classification and method findings, decisions for master. They have no strict xfail: none is a code
defect that a test could pin down.

| # | severity | ref(s) | finding |
|---|---|---|---|
| L1 | medium | current_account:TH (and its 2,880-executable family share) | the guard compares first releases with the *current* series against the largest *single-step* revision. That fails correct data, so the source is likely clearable |
| L2 | medium | fx_reserves (11) | in S as "no automated free point-in-time source", but the IMF's free API serves them, and reserves are low-revision. CTOT, which is also latest-only and low-revision, was served with a flag |
| L3 | low | cb_balance_sheets: snb_rel (and probably riks_rel, boe_rel) | "manual downloads", but the SNB data portal serves the balance sheet as free CSV (checked), in the existing `snb_csv` layout |
| L4 | low | rate_diff_2y: CO, ZA | in S with "sources unverified". Unverified is not structural: they belong in a "search pending" line, not S |
| — | ok | foreign_equity_netbuy TW; others in "manual capture" | TWSE's foreign net-buy endpoint answers scripted requests with "FOR SECURITY REASONS, THIS PAGE CAN NOT BE ACCESSED" (checked), so manual is right for TW |

## L1 (medium): the TH guard tests revisions, not parsing

From REAL_DATA.md: the BOT quarter-end tables (55 quarters, 2006–2019) parse cleanly. In every release, exports −
imports equals the trade balance, and unrevised months are identical across releases. The guard then compares each
quarter's **first-release** three-month sum with **BOT's current series** (IMF API, quarterly). It fails the source
when more than 5% of quarters differ by more than the **largest revision between two consecutive releases** (1,069m
USD a month): 4 of 55 do, clustered in 2011–2014 and 2017–2019.

The threshold has the wrong scale. The gap between a first release and today's value is the sum of every revision
since, including benchmark revisions. That sum can exceed the largest single step without any parse error. Under
correct data the outliers are therefore expected, and in the benchmark-revision years, which is where they are.
REAL_DATA.md itself says the gaps are "consistent with BOT's benchmark revisions, not parse errors".

A guard that tests what it means to test (parse errors):
- the internal identities, which already pass;
- **the last archived release** (December 2019) against the current series, quarter by quarter, with the threshold
  set from revisions after 2019, or as a relative tolerance;
- or each first release against the **next** release only (single step), against the single-step threshold.

If these pass, current_account:TH is served as true vintages from 2006 (March 2006 missing), the same as the OECD
vintages for the other economies. Decision for master: the guard was master's rule.

## L2 (medium): fx_reserves can be served latest-only with a flag

The 11 economies' reserves are in the IMF's IRFCL and IFS data, both on the free IMF API that chat 03 already uses
for current account. Official reserve assets are rarely revised. Chat 03 served the IMF CTOT on the same footing
(latest-only, low-revision, a conservative month-end lag, flagged), and REAL_DATA records the same kind of rule
for other latest-only series. Bucket S says "no automated free point-in-time source". Consistent with CTOT, they
could be served latest-only with a conservative lag (for example month end + 2 months), flagged, and excluded from
first-release hypotheses. Truly as-issued data would need the central banks' dated SDDS releases (manual), which
stays the later pass. Decision for master: whether latest-only and low-revision is acceptable for these, as it
was for CTOT.

## L3 (low): SNB balance sheet is automatable

`https://data.snb.ch/api/cube/snbbipo/data/csv/en` returns the SNB balance sheet monthly from 1996-12 (checked; it
carries a `PublishingDate` header). It is free and scripted, in the `snb_csv` layout that vintages.py already
parses. It is latest-only, and balance-sheet positions are rarely revised. Treated as in L2, `cb_balance_sheets:
snb_rel` leaves S. The Riksbank (weekly report, API) and the BoE (IADB bank-return series) are worth the same check;
I did not probe them.

## L4 (low): "unverified" is not structural

`rate_diff_2y: CO, ZA` are in S with "CO and ZA sources unverified". A ref whose source was not yet searched should
not count as structural. Put it in a separate "search pending" line so the S total stays a true floor.

## Confirm of f6e06f0c .. 0b7d10e0 (H2b, L1–L4)

Checked at 0b7d10e0. Test: `tests/test_manhattan_confirm_03_l1l4.py`. On 0b7d10e0: 9 passed and 2 strict xfails
(M1, CO and PE). 03's own tests pass (BOT CA, L3 balance sheets, reserves, DANE, b80f: 18).
`tests/test_manhattan_confirm_03_b80f.py` now follows 03's copy (H2b test unmarked, and it passes).

| # | at 0b7d10e0 |
|---|---|
| H2b | **fixed**: each pace is a version known from its deciding decision; the DANE driver skips undated releases |
| L1 | **done**: current_account:TH served from BOT first-release vintages. The revised guard checks three things: the identities, release-to-release steps within 1,069m, and the December 2019 release against the current series |
| L2 | served, but see **M1** |
| L3 | **done**: snb_bs at one month after the month end + 1 session, which matches the live PublishingDate; riksbank_bs at a 7-day lag (published 2 days after). BoE probed: no free total after 2014 |
| L4 | **done**: the CO/ZA search pass is recorded |

### M1 (medium; strict xfail): the IMF reserves lag fails for Colombia and Peru

`imf_il_reserves` declares every economy known at the month end + 2 months + 1 session. I checked the API live on 23
December 2026 (`IMF.STA:IL`, `<ISO3>.TRGMV_REVS.USD.M`). The newest month per economy:

| newest month | economies |
|---|---|
| November 2026 | BR, MX, TH |
| October 2026 | ID, IN, PH |
| September 2026 | CL, KR, TW (exactly at the rule's edge) |
| **January 2026** | **CO, PE** |

The rule declares February to September 2026 known for CO and PE, months the IMF has not published: about 8 months
of look-ahead. The forward plan's own comment ("CO and PE lag (newest Jan 2026)") already saw it. This is the same
pattern as CTOT. Today's reporting delay may not be the delay in 2010–2019, but nothing shows the historical lag was
shorter, so a declared rule must cover what is observed.

Fix, either:
- per-economy lags at least as long as the live observation (CO and PE ≥ 12 months), with CL, KR and TW given a
  margin; or
- source CO and PE from BanRep and BCRP.

Test: `test_m1_no_reserves_month_is_known_before_the_imf_publishes_it` (CO and PE strict xfail; the other nine
pass).
