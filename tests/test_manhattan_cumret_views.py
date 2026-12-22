"""Master's queue (c): chat 02's norgate_cumret feature views on the commodity domain: ``limit`` (B3-F186),
``inflbeta`` (B4-F204) and ``downbeta`` (B5-F244). Synthetic and fixture vendor panels only."""
from __future__ import annotations

import json
from datetime import date

import numpy as np

from manhattan.hte import data as D, derived as DV, fixtures as X, vendor_panel as VP
from manhattan.hte.declared import event_name
from manhattan.hte.features import FeatureCache
from manhattan.marketdata import fixture_panels as FP
from manhattan.ops import source_catalogue as SC
from manhattan.ops import vintages as V

LIMIT = ("HE", "LE", "ZC", "ZS", "ZW")
CMDTY16 = ("CC", "CL", "CO", "CT", "HE", "HG", "HO", "KC", "LE", "NG", "RB", "SB", "SI", "ZC", "ZS", "ZW")


def test_limit_sign_is_signed_against_the_limit_in_force_and_unknown_without_one():
    pts = np.array([[10.0, -30.0], [30.0, 5.0], [np.nan, -40.0], [-30.0, 1.0]])
    lim = np.array([[30.0, 30.0], [30.0, 30.0], [30.0, 40.0], [np.nan, 0.0]])
    out = DV.limit_sign(pts, lim)
    assert out[0].tolist() == [0.0, -1.0] and out[1].tolist() == [1.0, 0.0]
    assert np.isnan(out[2, 0]) and out[2, 1] == -1.0 and np.isnan(out[3]).all()      # no limit: unknown, never 0


def test_views_on_a_synthetic_panel_follow_their_definitions():
    syn = D.generate(X.SMALL_PANEL)
    fc = FeatureCache(syn, enabled=False)
    r = np.asarray(syn.returns("commodity"), float)
    be = np.asarray(syn.declared("breakeven_10y")["value"], float)[: r.shape[0]]
    x = np.full(r.shape[0], np.nan)
    x[1:] = be[1:] - be[:-1]
    assert np.array_equal(fc.get("commodity", "inflbeta"), DV.rolling_beta(r, x, 252), equal_nan=True)
    other = np.asarray(syn.returns("rates")[:, 0], float)
    assert np.array_equal(fc.get("commodity", "downbeta"), DV.fx_downbeta(r, other), equal_nan=True)
    lvl = 100.0 * np.exp(np.cumsum(np.nan_to_num(r), axis=0))
    lim = np.column_stack([np.asarray(syn.declared(event_name("cme_price_limits", "limit_reset", "limit_points",
                                                                f"root=R{j}"))["value"], float)[: r.shape[0]]
                           for j in range(r.shape[1])])
    with np.errstate(invalid="ignore", divide="ignore"):
        want = DV.limit_sign(lvl * r / (1.0 + r), lim)
    got = fc.get("commodity", "limit")
    assert np.array_equal(got, want, equal_nan=True) and set(np.unique(got[np.isfinite(got)])) <= {-1.0, 0.0, 1.0}
    assert np.array_equal(fc.get("fx", "downbeta"), FeatureCache(syn, enabled=False).get("fx", "downbeta"),
                          equal_nan=True)                                   # the fx view is unchanged


def test_commodity_downbeta_on_a_vendor_panel_uses_the_equity_domain_with_its_lag(tmp_path):
    fs = FP.fixture_store(tmp_path / "st", ("XA", "XC"), first_year=2016, last_year=2020)
    spec = VP.VendorPanelSpec(fs.source_id, (VP.DomainSpec("commodity", ("SYN_XA",)),
                                              VP.DomainSpec("equity", ("SYN_XC",))),
                              date(2017, 1, 2), date(2019, 12, 31), fixture_seed=0)
    p = VP.build(fs.vintages, spec, contracts=fs.contracts, fence=FP.FENCE)
    got = FeatureCache(p, enabled=False).get("commodity", "downbeta", index_root="XC")
    lag = max(0, int(p.timing["equity"].feature_shift) - int(p.timing["commodity"].feature_shift))
    want = DV.fx_downbeta(np.asarray(p.returns("commodity"), float), np.asarray(p.returns("equity")[:, 0], float),
                          lag)
    assert np.array_equal(got, want, equal_nan=True) and np.isfinite(got).any()


def test_chat_02s_refs_resolve_to_commodity_views_with_their_declared_inputs():
    for root in LIMIT:
        r = SC.panel_name(f"norgate_cumret:limit:{root}")
        assert (r["kind"], r["domain"], r["view"]) == ("panel", "commodity", "limit")
        assert r["declared"] == [f"event:cme_price_limits:limit_reset:limit_points@root={root}"]
    for root in CMDTY16:
        ib, db = SC.panel_name(f"norgate_cumret:inflbeta:{root}"), SC.panel_name(f"norgate_cumret:downbeta:{root}")
        assert (ib["view"], ib["declared"], ib["feature"]["L"]) == ("inflbeta", ["breakeven_10y"], 252)
        assert (db["view"], db["feature"]["index_root"]) == ("downbeta", "ES") and "ES" in db["needs"]
    assert "limit_reset" in V.EVENT_SOURCES["cme_price_limits"].event_types


def test_the_cme_limit_schedule_covers_the_five_roots_and_marks_its_gaps_unknown():
    """Master's queue item 3: the 2010-2019 schedule for B3-F186's roots, sourced per row. A reset whose value was
    not found is an entry with an empty limit, so the view is NaN from it until the next known reset (never the
    previous value)."""
    import math
    from manhattan.hte.declared import _number
    from manhattan.ops import calendar_adapters as CA
    ev = V.parse_events(V.EVENT_SOURCES["cme_price_limits"], CA.canonical(CA.cme_price_limit_events()))
    by = {}
    for e in ev:
        a = dict(e.attributes)
        by.setdefault(a["root"], []).append((e.event_date, e.announced, a))
        assert e.announced <= e.event_date and a["source"] and a["confidence"]
        if _number(a["limit_points"]) and _number(a["expanded_points"]):
            assert float(a["expanded_points"]) >= float(a["limit_points"]) > 0
    assert set(by) == set(LIMIT)

    def in_force(root, d):
        past = [x for x in sorted(by[root], key=lambda x: x[0]) if x[0] <= d and x[1] <= d]
        v = past[-1][2]["limit_points"]
        return float(v) if _number(v) else math.nan
    assert in_force("ZC", date(2012, 6, 1)) == 40.0 and in_force("ZS", date(2014, 6, 2)) == 100.0
    assert math.isnan(in_force("ZW", date(2017, 6, 1)))                     # the 2016-11 .. 2017-11 gap
    assert in_force("ZW", date(2018, 6, 1)) == 35.0 and in_force("LE", date(2016, 1, 4)) == 3.0
    assert all(in_force(r, date(2010, 1, 4)) > 0 for r in LIMIT)             # every root known from 2010


def test_h10_logfx_characteristics_and_currencies_are_typed():
    """Master's item 3: chat 02's h10_logfx:<characteristic>:<pair> refs are characteristics of the pair's cum view
    (computed in hte_bundles), and h10_logfx:<CCY> is the currency's H.10 pair against the dollar; Z3:
    ust_refunding_sizes is catalogued."""
    for char in ("w52", "streak", "skew252", "skew126", "seas", "beta252", "rvol20"):
        r = SC.panel_name(f"h10_logfx:{char}:FX_USDMXN")
        assert (r["kind"], r["domain"], r["root"], r["view"], r["characteristic"]) == ("panel", "fx", "FX_USDMXN",
                                                                                       "cum", char)
    assert SC.panel_name("h10_logfx:CNY")["root"] == "FX_USDCNY" and SC.panel_name("h10_logfx:GBP")["root"] == "FX_GBPUSD"
    assert SC.panel_name("h10_logfx:partners:FX_EURUSD")["view"] == "partners"      # BIS EER weights (item B)
    assert SC.panel_name("h10_logfx:usd_broad")["kind"] == "derived"
    z3 = SC.panel_name("ust_refunding_sizes")
    assert z3["kind"] == "series" and z3["sources"] == ["fiscal_auctions"]


def test_every_panel_root_of_chat_02s_refs_is_a_real_column_or_a_declared_characteristic():
    """Master (via chat 02's misparsed_char at fb4a3ec): every ref that panel_name answers with kind "panel" must name
    an instrument of the reference draft (a futures root or an FX pair id) or carry a declared characteristic, never
    a composite like "skew126:FX_EURUSD". Refs: chat 02's families at claude/m02-families @ 601d746 (snapshot)."""
    import json
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    d = json.loads((root / "docs/manhattan/hte/reference/instruments_draft.json").read_text())
    known = {i.get("root") for i in d["instruments"]} | {i.get("id") for i in d["instruments"]}
    refs = json.loads((root / "tests/data/chat02_refs_601d746.json").read_text())["refs"]
    bad, n = [], 0
    for r in refs:
        p = SC.panel_name(r)
        if p.get("kind") != "panel":
            continue
        n += 1
        roots = [x["root"] for x in p["legs"]] if p.get("legs") else [p.get("root")]
        if p.get("characteristic"):
            assert p["characteristic"] in SC.FX_CHARACTERISTICS or p["characteristic"] in SC.PANEL_CHARACTERISTICS
        bad += [(r, x) for x in roots if x not in known and x not in SC.PANEL_SPREADS or ":" in str(x)]
    assert n > 300 and bad == [], bad[:10]


def test_co_is_brent_only_in_instrument_keyed_namespaces():
    """Master (chat 04's B8-7 rule): CO maps to the draft's ICE Brent root B in instrument-keyed namespaces, and
    stays Colombia in entity-keyed ones; every answer carries its namespace's keying."""
    b = SC.panel_name("norgate_cumret:downbeta:CO")
    assert (b["root"], b["root_alias"], b["keying"]) == ("B", "CO", "instrument")
    for ref in ("current_account:CO", "rate_diff_2y:CO", "cb_policy_rate:CO"):
        e = SC.panel_name(ref)
        assert e["keying"] == "entity" and "root_alias" not in e and "CO" in json.dumps(e)
    assert SC.keying("h10_logfx") == "instrument" and SC.keying("sahm_realtime") == "none"
