"""Item (12): chat 02's columns.py definitions (b4254ee) served. bill_supply and ust_coupon_sizes from Fiscal Data
auction announcements, sahm_realtime from UNRATE vintages, sep_dots_gap (a fixed-month contract column and the SEP
dots), and ust_ret_since_foreign_close. Synthetic files and fixture panels only."""
from __future__ import annotations

import json
from datetime import date

import numpy as np
import pytest

from manhattan import roles
from manhattan.engine.pit import Reader
from manhattan.hte import declared as DC, derived as DV, vendor_panel as VP
from manhattan.hte.features import FeatureCache
from manhattan.marketdata import fixture_panels as FP
from manhattan.marketdata.schema import parse_contract
from manhattan.ops import source_catalogue as SC
from manhattan.ops import vintages as V

FENCE = roles.Fence(date(2019, 12, 31), {}, False)


def _auction(typ, term, orig, ann, auc, iss, offer, mat, cmb="No", reopen="No", tips="No", frn="No"):
    return {"security_type": typ, "security_term": term, "original_security_term": orig, "announcemt_date": ann,
            "auction_date": auc, "issue_date": iss, "offering_amt": str(int(offer * 1e9)),
            "est_pub_held_mat_by_type_amt": "null" if mat is None else str(int(mat * 1e9)),
            "cash_management_bill_cmb": cmb, "reopening": reopen, "inflation_index_security": tips,
            "floating_rate": frn}


def test_bill_supply_counts_each_settlement_dates_maturities_once():
    rows = [_auction("Bill", "13-Week", "13-Week", "2019-01-31", "2019-02-04", "2019-02-07", 45, 90),
            _auction("Bill", "26-Week", "26-Week", "2019-01-31", "2019-02-04", "2019-02-07", 39, 90),
            _auction("Bill", "4-Week", "4-Week", "2019-02-04", "2019-02-05", "2019-02-07", 50, 90),   # same Thursday
            _auction("Bill", "8-Week", "8-Week", "2019-02-04", "2019-02-05", "2019-02-12", 35, 70),
            _auction("Bill", "18-Day", "18-Day", "2019-01-31", "2019-02-06", "2019-02-11", 50, None, cmb="Yes")]
    out = {(s, p): (v, r) for s, p, v, r in V.parse_vintage(V.SOURCES["fiscal_auctions"],
                                                            json.dumps({"data": rows}).encode())}
    assert out[("bill_supply", date(2019, 1, 31))] == (45 + 39 + 50 - 90, date(2019, 1, 31))
    assert out[("bill_supply", date(2019, 2, 4))][0] == 50 + 35 - 70        # 7 February's 90 already counted


def test_coupon_sizes_on_refunding_days_reprice_the_last_quarters_auctions():
    rows = []
    for m, ann in ((11, "2018-10-31"), (12, "2018-12-06"), (1, "2019-01-03")):        # the quarter before q
        y = 2018 if m > 1 else 2019
        for ten, size in (("2-Year", 40), ("5-Year", 41)):
            rows.append(_auction("Note", ten, ten, ann, f"{y}-{m:02d}-20", f"{y}-{m:02d}-28", size, 1))
    rows.append(_auction("Note", "10-Year", "10-Year", "2019-01-30", "2019-02-06", "2019-02-15", 27, 54))
    rows.append(_auction("Note", "10-Year", "10-Year", "2018-12-06", "2018-12-11", "2018-12-17", 24, 54,
                         reopen="Yes"))
    rows.append(_auction("Note", "5-Year", "5-Year", "2019-01-24", "2019-01-29", "2019-01-31", 43, 1))  # new size
    rows.append(_auction("Note", "10-Year", "10-Year", "2018-12-06", "2018-12-13", "2018-12-17", 15, 1, tips="Yes"))
    out = {(s, p): v for s, p, v, _ in V.parse_vintage(V.SOURCES["fiscal_auctions"],
                                                       json.dumps({"data": rows}).encode())}
    # 2y: 40 x 3; 5y: latest 43 x 4 auctions in the quarter; 10y: latest 27 x 1 (Dec reopening; TIPS excluded)
    assert out[("ust_coupon_sizes", date(2019, 1, 30))] == 40 * 3 + 43 * 4 + 27 * 1
    assert [k for k in out if k[0] == "ust_coupon_sizes"] == [("ust_coupon_sizes", date(2019, 1, 30))]


def _vintages(series):
    versions = {}
    for name, rows in series.items():
        for p, a, v in rows:
            versions.setdefault((name, p), []).append((a, v, False))
    return V.Vintages(versions, 0, set(), set(), {}, 0)


def test_sahm_rule_is_computed_within_each_vintage_and_never_revised():
    months = [date(2017 + (k // 12), k % 12 + 1, 1) for k in range(20)]
    rows = []
    for i in range(15, 20):                       # vintage i publishes months 0..i-1 (rate 4.0, then rising)
        rel = date(months[i].year, months[i].month, 6)
        for k in range(i):
            rows.append((months[k], rel, 4.0 + (0.2 * (k - 14) if k >= 15 else 0.0)))
    rel_rev = date(2019, 1, 20)                    # a later revision of December 2017's value
    rows.append((months[11], rel_rev, 9.0))
    out = DC.derive(_vintages({"unrate": rows}), {"sahm_realtime": SC.panel_name("sahm_realtime")["derivation"]})
    w = Reader(out, caller="session", domain="declared", fence=FENCE).window(date(2016, 1, 1), date(2019, 12, 31))
    p, v, a = w.as_of_with_availability("sahm_realtime", date(2019, 12, 31))
    assert p.size == 5 and np.isclose(v[0], 0.0)
    assert np.isclose(v[2], (4.0 + 4.2 + 4.4) / 3 - 4.0)                       # month 17 in vintage 18
    assert all(a[k] == np.datetime64(date(months[15 + k].year, months[15 + k].month, 6)) for k in range(5))


@pytest.fixture(scope="module")
def fixed_panel(tmp_path_factory):
    fs = FP.fixture_store(tmp_path_factory.mktemp("st") / "store", ("XA", "XB"), first_year=2016, last_year=2020)
    spec = VP.VendorPanelSpec(fs.source_id, (VP.DomainSpec(
        "commodity", ("SYN_XA", "SYN_XB"), fixed_months=(("XA_dec_next", "SYN_XA", 12, 1),
                                                          ("XA_dec_this", "SYN_XA", 12, 0))),),
        date(2017, 1, 2), date(2019, 12, 31), fixture_seed=0)
    plain = VP.VendorPanelSpec(fs.source_id, (VP.DomainSpec("commodity", ("SYN_XA", "SYN_XB")),),
                               date(2017, 1, 2), date(2019, 12, 31), fixture_seed=0)
    return (VP.build(fs.vintages, spec, contracts=fs.contracts, fence=FP.FENCE),
            VP.build(fs.vintages, plain, contracts=fs.contracts, fence=FP.FENCE))


def test_a_fixed_month_column_holds_that_contracts_known_settlement(fixed_panel):
    p, plain = fixed_panel
    mk = p.market("commodity")
    nxt, this = mk["fixed_settle:XA_dec_next"], mk["fixed_settle:XA_dec_this"]
    assert np.isnan(nxt[:, 1]).all() and np.isfinite(nxt[:, 0]).sum() > 200       # only the root's column
    held, kl = mk["held"][:, 0], mk["known_level"][:, 0]
    rows = [t for t in range(p.fence) if parse_contract(held[t])[1:] == (int(str(p.dates[t])[:4]), 12)]
    assert len(rows) > 50
    assert np.allclose(this[rows, 0], kl[rows], equal_nan=True)                    # same as the held December
    assert p.data_hash != plain.data_hash and "fixed_months" not in json.dumps(plain.spec.as_dict())
    assert np.array_equal(p.returns("commodity"), plain.returns("commodity"))
    with pytest.raises(Exception, match="fixed-month"):
        VP.DomainSpec("commodity", ("SYN_XA",), fixed_months=(("x", "SYN_ZZ", 12, 1),))


def test_ust_ret_since_foreign_close_is_the_us_roots_same_contract_return(fixed_panel, monkeypatch):
    p, _ = fixed_panel
    monkeypatch.setitem(DV.NAMED, "ust_ret_since_foreign_close", ("root_return", ("XA",), {}))
    x = FeatureCache(p, enabled=False).get("commodity", "derived", col="ust_ret_since_foreign_close")
    assert np.array_equal(np.asarray(x).ravel(), p.returns("commodity")[:, 0])


def test_sep_dots_gap_uses_the_sep_days_settlement_once_known():
    dot = np.array([np.nan, 2.0, 2.0, 2.0, 2.5, 2.5])
    row = np.array([-1, 1, 1, 1, 4, 4], float)
    fut = np.array([98.0, 98.2, 98.1, 97.0, 98.4, 99.0])
    g = DV.sep_dots_gap(dot, row, fut, a=1)
    assert np.isnan(g[:2]).all() and np.allclose(g[2:4], 2.0 - (100 - 98.2))        # SEP day 1, known at row 2
    assert np.isnan(g[4]) and np.isclose(g[5], 2.5 - (100 - 98.4))


def test_the_seven_refs_resolve_and_zq_is_in_the_reexport():
    from pathlib import Path
    kinds = {r: SC.panel_name(r)["kind"] for r in ("sahm_realtime", "bill_supply", "ust_coupon_sizes", "sep_dots_gap",
                                                    "ust_ret_since_foreign_close", "ust_ret_since_foreign_close:CN",
                                                    "ust_ret_since_foreign_close:FGBL")}
    assert kinds == {"sahm_realtime": "derived", "bill_supply": "series", "ust_coupon_sizes": "unserved",
                     "sep_dots_gap": "runner_derived", "ust_ret_since_foreign_close": "runner_derived",
                     "ust_ret_since_foreign_close:CN": "runner_derived",
                     "ust_ret_since_foreign_close:FGBL": "runner_derived"}
    assert SC.panel_name("bill_supply")["sources"] == ["fiscal_auctions"]
    root = Path(__file__).resolve().parents[1]
    assert '"ZQ": ["ZQ"]' in (root / "scripts" / "norgate_export.py").read_text()
    assert "ZQ" in (root / "docs" / "manhattan" / "hte" / "ETHAN_NORGATE_REEXPORT.md").read_text()
    assert DV.SEP_FIXED_MONTH == ("ZQ_dec_next", "ZQ", 12, 1)


def test_volbeta_follows_chat_02s_definition():
    rng = np.random.default_rng(5)
    roots = ["FX_EURUSD", "FX_USDJPY", "FX_GBPUSD", "FX_USDCHF", "FX_AUDUSD", "FX_NZDUSD", "FX_USDCAD", "FX_USDSEK",
             "FX_USDNOK", "FX_USDMXN"]
    n = 400
    vol = np.exp(np.cumsum(rng.normal(0, 0.05, n)))
    dh = rng.normal(0, 1, (n, len(roots))) * 0.005 * vol[:, None]
    dh[100, 3] = np.nan                                              # a missing CHF fixing: v(100) is NaN
    out = DV.volbeta(dh, roots)
    assert np.isnan(out[:251]).all()
    g = np.abs(dh[:, :9])
    v = np.where(np.isfinite(g).all(axis=1), g.mean(axis=1), np.nan)
    u = np.array([v[t] - v[t - 21:t].mean() if t >= 21 else np.nan for t in range(n)])
    t, j = 350, 9                                                    # MXN: outside the basket, still gets a beta
    x, uu = dh[t - 251: t + 1, j], u[t - 251: t + 1]
    ok = np.isfinite(x) & np.isfinite(uu)
    assert ok.sum() < 252 and np.isclose(out[t, j], np.cov(x[ok], uu[ok], bias=True)[0, 1] / np.var(uu[ok]))
    assert np.isnan(DV.volbeta(dh[:, 1:], roots[1:])).all()          # EUR missing from the panel: no basket
    assert DV.fx_foreign("FX_USDJPY") == ("JPY", -1) and DV.fx_foreign("FX_AUDUSD") == ("AUD", 1)
    sparse = dh.copy()
    sparse[200:330, 9] = np.nan
    assert np.isnan(DV.volbeta(sparse, roots)[350, 9])               # fewer than 200 pairs


def test_volbeta_is_served_on_the_fx_domain():
    from manhattan.hte import data as D, fixtures as X
    assert SC.panel_name("fx_risk_betas:volbeta:FX_USDJPY")["view"] == "volbeta"
    assert SC.panel_name("fx_risk_betas:downbeta:FX_USDJPY")["view"] == "downbeta"
    p = D.generate(X.SMALL_PANEL)
    b = FeatureCache(p, enabled=False).get("fx", "volbeta")
    assert b.shape == p.returns("fx").shape and np.isfinite(b[300:]).any()


def test_downbeta_uses_index_down_days_and_lags_a_later_known_index():
    rng = np.random.default_rng(9)
    n = 600
    eq = rng.normal(0, 0.01, n)
    dh = np.column_stack([0.5 * np.where(eq < 0, eq, 0) + rng.normal(0, 0.002, n), rng.normal(0, 0.005, n)])
    b = DV.fx_downbeta(dh, eq)
    assert abs(b[-1, 0] - 0.5) < 0.1 and abs(b[-1, 1]) < 0.15
    lagged = DV.fx_downbeta(dh, eq, lag=2)
    assert np.allclose(lagged, DV.downside_beta(dh, np.concatenate([[np.nan, np.nan], eq[:-2]]), 252), equal_nan=True)


def test_equity_is_a_vendor_panel_domain_and_downbeta_eq_index_ret_resolve(tmp_path):
    from manhattan.hte import data as D, fixtures as X, registry as R
    from manhattan.marketdata import reference as REF
    assert "equity" in VP.HTE_DOMAINS and "equity" in REF.PANEL_DOMAINS and "equity" not in D.DOMAINS
    fs = FP.fixture_store(tmp_path / "st", ("XA", "XC"), first_year=2016, last_year=2020)
    spec = VP.VendorPanelSpec(fs.source_id, (VP.DomainSpec("commodity", ("SYN_XA",)),
                                              VP.DomainSpec("equity", ("SYN_XC",))),
                              date(2017, 1, 2), date(2019, 12, 31), fixture_seed=0)
    p = VP.build(fs.vintages, spec, contracts=fs.contracts, fence=FP.FENCE)
    assert set(p.domains()) == {"commodity", "equity"} and p.returns("equity").shape[1] == 1
    fam = R.family("test-equity", "TEST", "+", "dense")
    hyp = R.hypothesis(fam, "equity")
    b = R.Bundle(fam, hyp, R.strategy_spec(hyp, "trend", X.small_grids()["trend"], cost_models=("c1",),
                                           sizings=("equal",)))
    assert not any("domain" in x for x in R.validate_bundle(b))
    assert any("domain" in x for x in R.validate_bundle(R.Bundle(fam, R.hypothesis(fam, "stocks"), b.spec)))
    es = [r for r in REF.records("future") if r["root"] == "ES"][0]
    assert es["hte_domain"] == "equity"
    assert SC.panel_name("eq_index_ret")["domain"] == "equity"
    assert SC.panel_name("fx_risk_betas:downbeta:FX_EURUSD")["view"] == "downbeta"
    syn = D.generate(X.SMALL_PANEL)
    assert np.isfinite(FeatureCache(syn, enabled=False).get("fx", "downbeta")[300:]).any()


def test_refunding_size_change_is_exact_on_the_statement_day():
    """Item (18): ust_coupon_sizes is manual (statements are prose); the refunding auctions' sizes are exact."""
    rows = []
    for q, sizes in (("2018-10-31", (37, 25, 17)), ("2019-01-30", (38, 27, 19)), ("2019-05-01", (38, 27, 19))):
        auc = {"2018-10-31": "2018-11-0", "2019-01-30": "2019-02-0", "2019-05-01": "2019-05-0"}[q]
        for (ten, size), d in zip(zip(("3-Year", "10-Year", "30-Year"), sizes), (6, 7, 8)):
            rows.append(_auction("Note" if ten != "30-Year" else "Bond", ten, ten, q, f"{auc}{d}", f"{auc}{d}", size, 1))
    out = {(s, p): v for s, p, v, _ in V.parse_vintage(V.SOURCES["fiscal_auctions"],
                                                       json.dumps({"data": rows}).encode())}
    assert out[("ust_refunding_sizes", date(2019, 1, 30))] == 84
    assert out[("ust_refunding_size_change", date(2019, 1, 30))] == 84 - 79
    assert out[("ust_refunding_size_change", date(2019, 5, 1))] == 0
    assert ("ust_refunding_size_change", date(2018, 10, 31)) not in out          # no earlier refunding
    assert SC.panel_name("ust_coupon_sizes")["reason"] == "manual_capture"
    assert "refunding_size_change" in SC.panel_name("ust_coupon_sizes")["detail"]
