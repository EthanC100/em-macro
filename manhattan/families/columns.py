"""Exact point-in-time formulas for the derived columns chat 03's resolver cannot build from a generic rule (03-D21).

Each entry is part of the data contract of every hypothesis that reads the column: ``catalogue.hypothesis_spec``
records ``derived_columns`` (name, version, SHA-256 of the entry), so a changed formula is a new hypothesis identity.
The resolver (chat 03's ``manhattan.hte.derived``, ``COLUMN_RULES``) implements them; the reference functions below
are the executable statement of each formula, tested here for causality on synthetic arrays only.

Notation (every array is indexed by panel row ``t``; row ``t`` is used only from its decision on):

    c_X(t)    norgate_cumret:X, the PIT cumulative same-contract log return of root X (03-D18, feature view)
    h_k(t)    h10_logfx:k, ln(USD per unit of currency k) for the H.10 observation date of row t
    dh_k(t)   h_k(t) - h_k(t-1) between consecutive H.10 rows (NaN where either is missing; never filled)

Every window ends at row ``t`` and includes it. Missing inputs give NaN (never filled); a NaN signal is flat.
Nothing here reads data: synthetic arrays in tests only.
"""
from __future__ import annotations

import hashlib
import json

import numpy as np

VERSION = "m02-cols/1"
G9 = ("EUR", "JPY", "GBP", "CHF", "AUD", "CAD", "NZD", "SEK", "NOK")

COLUMNS = {
    "volbeta": {
        "used_as": "fx_risk_betas:volbeta:<ccy> (series_xs, level)",
        "formula": [
            "v(t) = mean over k in G9 of |dh_k(t)|; NaN unless all nine are present",
            "u(t) = v(t) - mean(v(t-21) .. v(t-1)); NaN unless all 21 are present (the innovation in global FX vol)",
            "volbeta_k(t) = cov(dh_k, u) / var(u) over rows t-251 .. t where both are present; NaN if fewer than 200",
        ],
        "params": {"basket": list(G9), "innovation_window": 21, "beta_window": 252, "min_pairs": 200},
        "inputs": ["h10_logfx"], "licence": "public (H.10)", "decision": "keep",
        "note": "Menkhoff, Sarno, Schmeling and Schrimpf (2012) use the AR(1) residual of monthly global FX vol; "
                "this is the daily analogue with a 21-row mean as the expectation.",
    },
    "downbeta": {
        "used_as": "fx_risk_betas:downbeta:<pair> (series_xs, level)",
        "formula": [
            "dh_k(t) = H.10 log change of currency k (USD per unit); m(t) = ES's same-contract daily log return, read "
            "with the equity domain's feature shift relative to fx (never ahead of the fx decision)",
            "downbeta_k(t) = OLS slope of dh_k on m over rows t-251 .. t on which m < 0 (Ang, Chen and Xing 2006: "
            "ES-down days); NaN with fewer than 63 such rows",
        ],
        "params": {"window": 252, "down": "m < 0", "min_down_rows": 63, "index_root": "ES"},
        "inputs": ["h10_logfx (fx domain)", "norgate_cumret:ES (equity domain)"], "licence": "runner-side (02-D9)",
        "decision": "keep",
        "note": "Confirms chat 03's derived.fx_downbeta (downside_beta, b60e9c5): 'downside beta to the S&P 500 "
                "e-mini on days it falls' as the hypothesis states.",
    },
    "oilshare": {
        "used_as": "norgate_cumret:oilshare (spread_ts, zscore; legs ZL +1, ZM -1)",
        "formula": [
            "oil's share of the crush value s = 0.11 ZL / (0.11 ZL + 0.022 ZM) (ZL cents/lb, ZM USD/short ton)",
            "the column is logit(s) = ln(0.11 ZL) - ln(0.022 ZM); on the PIT panel oilshare(t) = c_ZL(t) - c_ZM(t)",
            "(the constants and any level offset of c are removed by the z-score)",
        ],
        "params": {"legs": {"ZL": 1.0, "ZM": -1.0}},
        "inputs": ["norgate_cumret:ZL", "norgate_cumret:ZM"], "licence": "runner-side (02-D9)", "decision": "keep",
        "note": "Resolves to chat 03's built rule ZL_minus_ZM.",
    },
    "cattle_feeding_margin": {
        "used_as": "norgate_cumret:cattle_feeding_margin (spread_ts, zscore; legs LE +1, GF -0.6, ZC -0.4)",
        "formula": [
            "cattle_feeding_margin(t) = c_LE(t) - 0.6 c_GF(t) - 0.4 c_ZC(t)",
            "(a log index of output against inputs with fixed value shares, not a dollar margin per head)",
        ],
        "params": {"legs": {"LE": 1.0, "GF": -0.6, "ZC": -0.4}},
        "inputs": ["norgate_cumret:LE", "norgate_cumret:GF", "norgate_cumret:ZC"],
        "licence": "runner-side (02-D9)", "decision": "keep",
        "note": "Shares 0.6/0.4 approximate feeder cattle and corn in a steer's input cost (UNVERIFIED).",
    },
    "CC_minus_LCC_usd": {
        "used_as": "norgate_cumret:CC_minus_LCC_usd (spread_ts, zscore; legs CC +1, LCC -1)",
        "formula": [
            "CC_minus_LCC_usd(t) = c_CC(t) - c_C(t) - h_GBP(g(t))",
            "g(t) = the latest H.10 observation date whose publication (next business day, manhattan.ops.timing "
            "us_fed_fx) is at or before row t's decision time (Vintages.pit_store / EventTable.as_of)",
        ],
        "params": {"legs": {"CC": 1.0, "LCC": -1.0}, "fx": "GBP", "fx_legs": {"LCC": "GBP"},
                   "london_cocoa_root": "C"},
        "inputs": ["norgate_cumret:CC", "norgate_cumret:C", "h10_logfx:GBP"],
        "licence": "runner-side (02-D9); H.10 public", "decision": "keep",
        "note": "The GBP leg converts London cocoa to USD; its value can be a day older than the settlements.",
    },
    "partners": {
        "used_as": "h10_logfx:partners:<ccy> (series_ts, change)",
        "formula": [
            "w_kj(t) = BIS broad effective-exchange-rate weight of area j in area k's basket (declared "
            "eer_weight:<k>:<j>), renormalised over the partner set chat 03's answer lists (its 'partners' field: "
            "every H.10 area the BIS broad matrix holds, 21 with the euro area as XM, plus the US; chat 04's H1), "
            "from the latest weight set BIS had published before row t",
            "dh_j is area j's H.10 log change; DKK and HKD, in the weights but not in the fx_spot panel, enter "
            "through their own H.10 series (DEXDNUS, DEXHKUS), never dropped (dropping them would renormalise "
            "the weights again)",
            "before March 2006 (no BIS broad weight set published yet) the first published set is used, read from "
            "the declared names eer_weight_first:<k>:<j> so that every such row is flagged",
            "partners_k(t) = sum over rows s <= t of sum over j != k of w_kj(s) dh_j(s)  (dh_USD = 0)",
            "a missing dh_j(s) counts as 0 in that row and the row's weights are not renormalised",
        ],
        "params": {"source": "BIS broad EER weights (public)", "areas": "chat 03's partners list (H.10 areas in "
                   "the BIS broad matrix) + US",
                   "first_set_before": "2006-03"},
        "inputs": ["h10_logfx", "eer_weight", "eer_weight_first"], "licence": "public", "decision": "keep",
        "note": "Replaces UN Comtrade y-2 shares (master, 2026-12-22, chat 03's 933bb735). BIS weights are trade "
                "shares with third-market competition, so the basket is still the currency's trade partners. Rows "
                "before March 2006 use weights published later: a structural, slow-moving input, flagged, never "
                "outcome-derived.",
    },
    "holiday_ret": {
        "used_as": "h10_logfx:holiday_ret:<ccy> (series_ts, level)",
        "formula": [
            "H(t) = 1 if row t's H.10 date is a UK (England and Wales) or Japanese public holiday "
            "(manhattan.ops.rule_calendars HolidayList / ops_holidays), else 0",
            "holiday_ret_k(t) = dh_k(t) if H(t) = 1 else 0",
        ],
        "params": {"centres": ["UK", "JP"]},
        "inputs": ["h10_logfx", "rule_calendars"], "licence": "public", "decision": "keep",
        "note": "US holidays are dropped: H.10 publishes no rate on them, so there is no thin-day US move to fade.",
    },
    "ZQ2": {
        "used_as": "instrument ZQ2 (U_ZQ1) and driver norgate_cumret:ZQ2",
        "formula": [
            "ZQ2 on row t = the 30-day fed funds contract for the calendar month after the month of row t's session",
            "c_ZQ2(t) = sum over rows s <= t of [ln P_m(s)(s) - ln P_m(s)(s-1)], m(s) = ZQ2's contract on row s "
            "(same contract in each difference; the month change adds nothing)",
        ],
        "params": {"nth_contract": 2, "roll": "first session of each calendar month"},
        "inputs": ["norgate ZQ per-contract settlements"], "licence": "runner-side (02-D9)", "decision": "keep",
        "note": "Not the panel's front ZQ (a different series: 03 review). Served as chat 03's SpreadSpec with one "
                "rank-2 leg (+1) if its ranks follow listed expiry with rank 1 = the contract of the row's month "
                "(the 30-day contract has no first notice, so the roll is the month change above); needs ZQ in the "
                "re-export.",
    },
    "TY_vs_world_mtd": {
        "used_as": "norgate_cumret:TY_vs_world_mtd (signed_window, level)",
        "formula": [
            "mtd_X(t) = c_X(t) - c_X(t0), t0 = the last row of the calendar month before row t's",
            "TY_vs_world_mtd(t) = mtd_TY(t) - mean(mtd_RX(t), mtd_G(t), mtd_JB(t)); NaN if any leg is NaN",
        ],
        "params": {"world": ["RX", "G", "JB"], "weights": "equal", "period": "M"},
        "inputs": ["norgate_cumret:ZN", "norgate_cumret:FGBL", "norgate_cumret:R", "norgate_cumret:JB"],
        "licence": "runner-side (02-D9)", "decision": "keep",
        "note": "Local-currency bond returns (hedged holders). Traded in the fx domain: read with the rates "
                "domain's feature shift, as fam_lead's driver. Cannot be built today: JB is not in the Norgate "
                "subscription, and a two-leg world (RX, G) would be a new hypothesis, not this one.",
    },
    "cmdty_vs_ty_qtd": {
        "used_as": "norgate_cumret:cmdty_vs_ty_qtd (signed_window, level)",
        "formula": [
            "qtd_X(t) = c_X(t) - c_X(t0), t0 = the last row of the calendar quarter before row t's",
            "cmdty_vs_ty_qtd(t) = mean over X in {CL, CO, NG, ZC, ZW, ZS, HG, SB} of qtd_X(t) - qtd_TY(t); "
            "NaN if any leg is NaN",
        ],
        "params": {"cmdty": ["CL", "CO", "NG", "ZC", "ZW", "ZS", "HG", "SB"], "weights": "equal", "period": "Q"},
        "inputs": ["norgate_cumret (the eight roots)", "norgate_cumret:ZN"],
        "licence": "runner-side (02-D9)", "decision": "keep",
        "note": "The basket is the hypothesis's own universe (U_COMMODQ8), equally weighted.",
    },
    "ES_vs_TY_mtd": {
        "used_as": "norgate_cumret:ES_vs_TY_mtd (signed_window, level)",
        "formula": ["ES_vs_TY_mtd(t) = mtd_ES(t) - mtd_TY(t), mtd as in TY_vs_world_mtd"],
        "params": {"period": "M"},
        "inputs": ["norgate_cumret:ES (runner-side, as downbeta)", "norgate_cumret:ZN"],
        "licence": "runner-side (02-D9)", "decision": "keep",
        "note": "ES is not an HTE domain: the runner reads it as it does for downbeta.",
    },
    "streak": {
        "used_as": "norgate_cumret:streak:<root> (series_ts, level)",
        "formula": [
            "r_X(t) = c_X(t) - c_X(t-1); g(t) = sign(r_X(t)), 0 when r_X(t) is 0 or missing",
            "streak_X(t) = g(t) * k(t), k(t) = k(t-1) + 1 if g(t) = g(t-1) != 0, else 1 (0 when g(t) = 0)",
        ],
        "params": {}, "inputs": ["norgate_cumret:<root>"], "licence": "runner-side (02-D9)", "decision": "keep",
        "note": "Signed length of the current run of same-sign daily returns, ending at row t.",
    },
    "cover_ret": {
        "used_as": "norgate_cumret:cover_ret:<root> (series_ts, level: the mean over the look-back rows)",
        "formula": [
            "r_X(t) = c_X(t) - c_X(t-1); OI_X(t) = open interest at the settlement of session t (all contracts)",
            "cover_ret_X(t) = r_X(t) if OI_X(t) < OI_X(t-1), else 0; NaN if OI_X(t) or OI_X(t-1) is missing",
            "a daily column (L = 1): the look-back is the transform's (level = mean over the last L rows), not the "
            "column's",
            "row t is usable once both its settlement and OI_X(t) are known: OI arrives a day late, so the column "
            "carries max(a_price, a_oi) as its feature shift; r(t) is never paired with an older OI",
        ],
        "params": {"oi": "aggregate open interest over all listed contracts of the root; if only the held "
                         "contract's is served, the row where the held contract changes is NaN (a roll is not a fall)"},
        "inputs": ["norgate_cumret:<root>", "norgate open interest:<root>"], "licence": "runner-side (02-D9)",
        "decision": "keep",
        "note": "Confirms chat 03's draft derived.cover_ret at L = 1 (PR #124 f850be7), with the timing above.",
    },
    "ust_ret_since_foreign_close": {
        "used_as": "ust_ret_since_foreign_close:<root> (series_ts, level), traded in the foreign bond <root>",
        "formula": [
            "r_TY(t) = c_ZN(t) - c_ZN(t-1): the 10-year note's same-contract return between consecutive settlements",
            "ust_ret_since_foreign_close_X(t) = r_TY(t), used from the first close of X after the US settlement of t",
            "(daily data cannot split the US session at X's close; the part of r_TY(t) before X's close on t is "
            "already in X's price, which biases the signal towards zero and never looks ahead)",
        ],
        "params": {"us_root": "ZN"}, "inputs": ["norgate_cumret:ZN"], "licence": "runner-side (02-D9)",
        "decision": "keep",
        "note": "Served as the rates domain's cross-domain lead (fam_lead with driver_shift) once ZN is re-exported.",
    },
    "sep_dots_gap": {
        "used_as": "sep_dots_gap (series_ts, level) on ZQ2",
        "formula": [
            "dot(s) = the median FOMC participant's projection of the fed funds rate at the end of next year, in the "
            "SEP released on day s (Federal Reserve, public)",
            "fut(s) = 100 - settlement of s of the 30-day fed funds contract for December of next year",
            "sep_dots_gap(s) = dot(s) - fut(s), dated and usable at the close of SEP day s; constant until the next SEP",
        ],
        "params": {"horizon": "December of the year after the SEP"},
        "inputs": ["fed_sep (public)", "norgate ZQ per-contract settlements"], "licence": "runner-side (02-D9)",
        "decision": "keep",
        "note": "Needs ZQ in the re-export and the SEP medians captured (chat 03).",
    },
    "bill_supply": {
        "used_as": "bill_supply (series_ts, level) on TU",
        "formula": [
            "for each weekly announcement day a: sum of the offering amounts of the Treasury bill auctions announced on "
            "a, minus the face value of the bills maturing on those auctions' settlement dates",
            "bill_supply(a) = that net amount (USD bn), usable from the first close after the announcement",
        ],
        "params": {"securities": "bills, all tenors incl. CMBs"},
        "inputs": ["treasury_ops auction_announced (offering amount)", "treasury_ops maturities"],
        "licence": "public", "decision": "keep",
        "note": "chat 03's treasury_ops events carry the inputs; this fixes the aggregation.",
    },
    "ust_coupon_sizes": {
        "used_as": "ust_coupon_sizes (spread_ts, change) on TU/TY",
        "formula": [
            "declared substitution (chat 02, 2026-12-22): ust_refunding_sizes(q) = the sum of the 3y, 10y and 30y "
            "auction sizes announced with refunding statement q (USD bn; Fiscal Data auction announcements), dated "
            "and usable from the first close after the statement day",
            "change (the hypothesis's transform) = ust_refunding_sizes(q) - ust_refunding_sizes(q-1): the size "
            "change announced on the refunding day, the supply news the hypothesis tests",
        ],
        "params": {"tenors": ["3y", "10y", "30y"], "served_as": "ust_refunding_sizes"},
        "inputs": ["fiscal_auctions (chat 03, vintages: ust_refunding_sizes)"], "licence": "public",
        "decision": "keep",
        "note": "Replaces the 2y-30y quarterly plan (refunding statements are prose and are not parsed reliably). "
                "The refunding tenors move with the rest of the coupon calendar, and the size is announced on the "
                "statement day, so the refunding-day supply surprise is kept. The rejected proxy (latest sizes x "
                "auctions in the previous three months) is not used.",
    },
    "sahm_realtime": {
        "used_as": "sahm_realtime (series_ts, level)",
        "formula": [
            "FRED SAHMREALTIME as first published (ALFRED vintage of each release), no later revision",
        ],
        "params": {"fred_id": "SAHMREALTIME"}, "inputs": ["fred (ALFRED vintages)"], "licence": "public",
        "decision": "keep",
        "note": "A public FRED series: chat 03 captures it as a FRED release, nothing is derived.",
    },
    "rate_diff_2y": {
        "used_as": "rate_diff_2y:<cc> (series_ts, change) in B1-F11",
        "formula": [
            "rate_diff_2y:<cc>(t) = y2_<cc>(t) - y2_US(t), both point in time on the same date, usable from the "
            "first close after the later-published input",
            "NO (02-D23 as revised, master 2026-12-22): y2_NO(t) = Norges Bank's zero-coupon 2-year yield, "
            "published from 2015 (free API), point in time. Before 2015, and only if chat 03 serves Norges Bank's "
            "Excel history automatically, the stitched 12M/3Y interpolation y12m_NO(t) + (y3_NO(t) - y12m_NO(t)) "
            "* (2 - 1) / (3 - 1) of the same date (the lag is the later-published input's); otherwise NO starts "
            "in 2015. NO is served from whatever start chat 03 delivers",
        ],
        "params": {"tenor_years": 2, "NO_series": "zero-coupon 2Y", "NO_pre_2015": "12M/3Y interpolation if served"},
        "inputs": ["national 2-year government yields (chat 03)", "Norges Bank zero-coupon 2Y (from 2015)",
                   "Norges Bank 12M bill and 3Y (pre-2015 stitch, if served)", "UST 2-year (H.15)"],
        "licence": "public", "decision": "keep",
        "note": "NZ has no automated source (RBNZ refuses fetches): awaiting, not substituted.",
    },
    "corr63_ES_TY": {
        "used_as": "norgate_cumret:corr63_ES_TY (series_ts, level) in B4-F205",
        "formula": [
            "r_ES(t), r_TY(t): the daily same-contract log returns of ES (equity domain) and TY (the 10-year note, root "
            "ZN; rates domain)",
            "each leg is read as known at the traded domain's decision: moved max(0, a_leg - a_traded) rows later "
            "(hte_bundles.driver_shift, chat 03's feature shift), so the pair's availability is its later leg's",
            "corr63_ES_TY(t) = the Pearson correlation of the two shifted return series over rows t-62 .. t; NaN "
            "unless all 63 pairs are present",
        ],
        "params": {"kind": "corr", "window": 63, "pair": ["ES", "TY"]},
        "inputs": ["norgate_cumret (ES, ZN)"], "licence": "runner-side (02-D9)", "decision": "keep",
        "note": "The stock-bond correlation of B4-F205 (bonds pay more when they stop hedging equities); master's "
                "suggestion, 2026-12-22, the one reference chat 03's ba12bd1 left undefined.",
    },
    "cot_disagg": {
        "used_as": "cot_disagg:<category>:<root> (series_ts and series_xs; level, z-score or change)",
        "formula": [
            "value(w) = (long - short) of the category (mm managed money, pm producer/merchant) in the contract's "
            "CFTC Disaggregated report for the Tuesday of week w, divided by the contract's total open interest that "
            "Tuesday: a FRACTION of open interest (0.10 = 10 percentage points), as first released",
            "change (the transform) is the difference of that fraction between reports, so a threshold of 0.05 is a "
            "5-percentage-point shift of open interest",
        ],
        "params": {"unit": "fraction of open interest", "categories": ["mm", "pm"]},
        "inputs": ["CFTC Disaggregated COT (futures only), first release (chat 03: cftc_disagg)"],
        "licence": "public", "decision": "keep",
        "note": "Pins the unit for B8-5 (chat 04's batch-8 review): the 0 to 0.2 thresholds of B8-F294 and the "
                "z-scores of B1-F09 and B1-F33 read this fraction.",
    },
    "cot_tff": {
        "used_as": "cot_tff:<root> (series_ts; z-score or change)",
        "formula": [
            "value(w) = (long - short) of leveraged funds in the contract's CFTC Traders in Financial Futures report "
            "for the Tuesday of week w, divided by the contract's total open interest that Tuesday: a FRACTION of "
            "open interest, as first released",
        ],
        "params": {"unit": "fraction of open interest", "category": "leveraged funds"},
        "inputs": ["CFTC TFF (futures only), first release (chat 03: cftc_tff)"],
        "licence": "public", "decision": "keep",
        "note": "Pins the unit for B8-5: the 0 to 0.2 thresholds of B8-F295 and the z-scores of B1-F09 read it.",
    },
    "beta252": {
        "used_as": "norgate_cumret:beta252:<root> (series_xs, level)",
        "formula": [
            "m(t) = mean of r_X(t) over the hypothesis's universe roots; NaN unless every root has a return",
            "beta252_X(t) = OLS slope of r_X on m over rows t-251 .. t; NaN if any row of the window is missing",
        ],
        "params": {"window": 252, "basket": "the universe's roots, equal weight"},
        "inputs": ["norgate_cumret (the universe's roots)"], "licence": "runner-side (02-D9)", "decision": "keep",
        "note": "Frazzini-Pedersen betting against beta inside the commodity universe.",
    },
}


# The exact published measure behind a declared series whose source offers several (answered to chat 03, 2026-12-23).
# Not derived columns: the catalogue's declared descriptions already state them, so no identity changes; this pins
# the column chat 03 maps each bare name to.
DECLARED_MEASURES = {
    "cleveland_nowcast": {
        "measure": "Cleveland Fed inflation nowcast, headline CPI, current quarter, quarter-over-quarter annualised",
        "not": "core CPI, PCE, core PCE; the month or year horizons",
        "period": "the quarter (first day); each day's value as first released that day",
        "read_by": ("B5-F234", "B7-F268"),
    },
    "jp_mof_flows": {
        "measure": "MoF weekly International Transactions in Securities: portfolio investment assets (residents), "
                   "medium/long-term bonds, net acquisitions, 100 million yen",
        "not": "the subtotal, the total, short-term bonds, equity; non-residents' flows",
        "period": "period_end (the week), usable from MoF's release (Thursday 08:50 JST)",
        "read_by": ("B2-F61",),
    },
    "drought_monitor": {
        "measure": "USDA Ag in Drought (US Drought Monitor): percent of the crop's production area in D1-D4 (in "
                   "drought; D0 excluded), as the WEEK-ON-WEEK CHANGE in percentage points of first-published "
                   "releases; columns corn, soybeans, wheat = WINTER wheat (ZW is SRW; B7-F276's winter-wheat pasture)",
        "not": "D0-D4; CONUS area; spring or durum wheat; the share's level",
        "period": "the valid Tuesday; known from the Thursday 08:30 ET release",
        "read_by": ("B3-F184", "B7-F276"),
    },
    "nfa_gdp": {
        "measure": "IMF IIP net position (NETAL_P.NIIP, USD, quarter end) / sum of the last four quarters' nominal "
                   "GDP in USD (QNEA domestic currency, NSA, at IMF ER period-average XDC per USD) x 100; EA = the "
                   "euro-area aggregate",
        "not": "a level; annual-calendar GDP; GDP in domestic currency; revised (latest-only) history",
        "period": "quarter end; usable from the latest first-seen day of its inputs; first releases only (a "
                  "latest-only history is refused by the vintage guard unless the master exempts it)",
        "read_by": ("B6-F250",),
    },
    "wasde_stocks_revision": {
        "measure": "USDA WASDE US ending stocks: this report minus the previous report for the SAME marketing year, "
                   "over this report's total use for that year, x 100 (pp of use); the newest marketing year in both "
                   "reports (the projected year; in May the April-projected year, May's estimate); wheat = All wheat",
        "not": "raw bushels; world stocks; later revisions",
        "period": "the release date (publication_date), known 12:00 ET; each report's first-published figures",
        "read_by": ("B6-F258", "B7-F275"),
    },
    "snowpack": {
        "measure": "NRCS SNOTEL West-wide 100 x sum(SWE) / sum(1991-2020 daily median SWE) - 100 over the western "
                   "sites reporting with a median > 0 (aggregate ratio, not the mean of site percentages)",
        "not": "a single basin; the mean of site percentages; 0 or -100 out of season",
        "period": "each week's Sunday, known from Monday's report; served 1 November to melt-out (sum of medians "
                  "below 1% of the water year's peak), NaN otherwise; first-published daily values",
        "read_by": ("B5-F248",),
    },
}


# Declared caveats the master ruled non-blocking (2026-12-23): a known departure of the served history from the
# catalogue's first-release ideal, recorded on every census hypothesis that reads the series (no identity change).
DECLARED_CAVEATS = {
    "drought_monitor": "history on today's crop-area weights (chat 03: 'weights as revised, not as issued'); "
                       "slow-moving and structural; non-blocking (master, 2026-12-23)",
    "snowpack": "QC-revised SNOTEL history, not as first published (chat 03); non-blocking (master, 2026-12-23)",
}


# Batch-1 hypotheses whose columns are defined here; their AH ids stay as frozen by 02-D5, so these formulas are
# bound to them by this list (name -> family keys) and its hashes, not by their identity.
BATCH1_FORMULAS = {"ust_coupon_sizes": ("B1-F20",), "ust_ret_since_foreign_close": ("B1-F22",),
                   "rate_diff_2y": ("B1-F11",), "cot_disagg": ("B1-F09", "B1-F33"), "cot_tff": ("B1-F09",)}


# Event rules of batch-1 families whose AH ids are fixed (02-D5): the rule is stated in the family's data description
# and pinned here by hash (census mapping "event_rules", bundle manifest), like BATCH1_FORMULAS.
EVENT_RULES = {
    "B1-F03": {"direction_filter": -1, "constant_value": 1,
               "rule": "downgrades only: events whose direction is -1 (downgrade or outlook cut), entered with a "
                       "constant +1 (buy the forced selling); upgrades are ignored (master, 2026-12-22)"},
}


def event_rule_sha256(key: str) -> str:
    return hashlib.sha256(json.dumps({"version": VERSION, "family": key, **EVENT_RULES[key]}, sort_keys=True,
                                     separators=(",", ":")).encode()).hexdigest()


def entry_sha256(name: str) -> str:
    return hashlib.sha256(json.dumps({"version": VERSION, "name": name, **COLUMNS[name]}, sort_keys=True,
                                     separators=(",", ":")).encode()).hexdigest()


def _tokens(h: dict) -> set:
    sig = h["signal"]
    refs = list((sig.get("series") or {}).values()) + [sig.get("driver") or ""]
    out = set()
    for ref in refs:
        out.update(str(ref).split(":"))
    return out


def used_by(h: dict, instruments=()) -> list[str]:
    """The derived columns a hypothesis reads (its signal references and its universe's instruments)."""
    return sorted(set(COLUMNS) & (_tokens(h) | set(instruments)))


def contract_block(h: dict, instruments=()) -> list[dict]:
    return [{"name": n, "version": VERSION, "sha256": entry_sha256(n)} for n in used_by(h, instruments)]


# ---------------------------------------------------------------- reference implementations (synthetic tests only)

def volbeta(dh: np.ndarray, k: int, innovation_window: int = 21, beta_window: int = 252,
            min_pairs: int = 200) -> np.ndarray:
    """``dh``: (T, 9) H.10 log changes in G9 order; ``k``: the column whose beta is returned."""
    T = dh.shape[0]
    v = np.abs(dh).mean(axis=1)                              # NaN if any of the nine is missing
    u = np.full(T, np.nan)
    for t in range(innovation_window, T):
        w = v[t - innovation_window: t]
        if not np.isnan(w).any() and not np.isnan(v[t]):
            u[t] = v[t] - w.mean()
    out = np.full(T, np.nan)
    y = dh[:, k]
    for t in range(T):
        lo = max(0, t - beta_window + 1)
        a, b = y[lo: t + 1], u[lo: t + 1]
        ok = ~np.isnan(a) & ~np.isnan(b)
        if ok.sum() < min_pairs:
            continue
        a, b = a[ok], b[ok]
        vb = b.var()
        if vb > 0:
            out[t] = ((a - a.mean()) * (b - b.mean())).mean() / vb
    return out


def log_index(c: dict, legs: dict) -> np.ndarray:
    """``sum w_X c_X`` (oilshare, cattle_feeding_margin)."""
    return sum(float(w) * np.asarray(c[x], float) for x, w in legs.items())


def period_to_date(c: np.ndarray, periods: np.ndarray) -> np.ndarray:
    """``c(t) - c(t0)``, ``t0`` the last row of the previous period (``periods``: one label per row)."""
    out = np.full(len(c), np.nan)
    last = None
    for t in range(len(c)):
        if t > 0 and periods[t] != periods[t - 1]:
            last = t - 1
        if last is not None:
            out[t] = c[t] - c[last]
    return out


def partners(dh: np.ndarray, weights_by_row: np.ndarray) -> np.ndarray:
    """``dh``: (T, J) partner log changes; ``weights_by_row``: (T, J) the weights in force on each row."""
    step = np.nansum(np.nan_to_num(dh, nan=0.0) * weights_by_row, axis=1)
    return np.cumsum(step)


def holiday_ret(dh: np.ndarray, holiday: np.ndarray) -> np.ndarray:
    return np.where(np.asarray(holiday, bool)[:, None] if dh.ndim == 2 else np.asarray(holiday, bool), dh, 0.0)
