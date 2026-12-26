"""Declared (non-price) series and events on an HTE vendor panel, end to end on synthetic files: captures in the
ops ledger -> ops.vintages (Vintages.pit_store, EventTable) -> hte.declared -> VendorPanel.with_declared -> a
template that reads them -> the runner. Point in time at every row; nothing licensed, no real values."""
from __future__ import annotations

import subprocess
from datetime import date, datetime, timedelta, timezone

import numpy as np
import pytest

from manhattan import roles
from manhattan.engine.pit import Reader
from manhattan.hte import declared as DC
from manhattan.hte import realdata
from manhattan.hte import registry as R
from manhattan.hte import templates as TP
from manhattan.hte import vendor_panel as VP
from manhattan.hte.policy import Policy
from manhattan.hte.runner import Runner, Workspace, reconcile
from manhattan.marketdata import fixture_panels as FP
from manhattan.ops import store as ST
from manhattan.ops import source_catalogue  # noqa: F401  (registers the declared sources)
from manhattan.ops import vintages as V

UTC = timezone.utc
FENCE = roles.Fence(date(2019, 12, 31), {}, False)
START, END = date(2018, 1, 2), date(2019, 12, 31)


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("declared")
    remote = tmp / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remote)], check=True)
    ledger = ST.Store(workdir=tmp / "w", remote=str(remote), run_id="t", commit="c" * 40).open()
    # a monthly series released on the 15th of the next month; April 2019 is revised on 20 May, before May's release
    vint = {}
    for k in range(30):
        y, m = 2017 + (k + 6) // 12, (k + 6) % 12 + 1
        p = date(y, m, 1)
        rel = date(y + (m == 12), m % 12 + 1, 15)
        vint[(p, rel)] = 100.0 + k
    vint[(date(2019, 4, 1), date(2019, 5, 20))] = 999.0
    cpi = V.SOURCES["alfred_cpi"]
    ledger.write([V.capture_vintage_intent(cpi, V.synthetic_realtime(vint), datetime(2017, 6, 1, tzinfo=UTC))[0]],
                 "capture", V.capture_vintage_intent(cpi, V.synthetic_realtime(vint),
                                                     datetime(2017, 6, 1, tzinfo=UTC))[1])
    ops = V.EVENT_SOURCES["treasury_ops"]
    raw = V.synthetic_events([("auction", f"a{k}", date(2019, 6, 12) + timedelta(weeks=4 * k),
                               date(2019, 6, 5) + timedelta(weeks=4 * k), {"size": 30 + k}) for k in range(4)])
    it, files = V.capture_event_intent(ops, raw, datetime(2018, 1, 1, tzinfo=UTC))
    ledger.write([it], "capture", files)
    ev = V.event_table(ledger, {ops.id: ops})
    vs = V.vintages(ledger, {cpi.id: cpi}, ev)
    fs = FP.fixture_store(tmp / "store", ("XA", "XB"), first_year=2016, last_year=2020)
    spec = VP.VendorPanelSpec(fs.source_id, (VP.DomainSpec("commodity", ("SYN_XA", "SYN_XB")),), START, END,
                              fixture_seed=0)
    panel = VP.build(fs.vintages, spec, contracts=fs.contracts, fence=FP.FENCE)
    store = vs.pit_store()
    dspec = DC.DeclaredSpec(series=("us_cpi",), events=(("treasury_ops", "auction", "size"),))
    dec = DC.build(panel, store, dspec, events=ev, fence=FENCE)
    return panel, store, ev, dec


def _row(panel, d):
    return int(np.searchsorted(panel.dates, np.datetime64(d, "D")))


def test_series_are_served_as_known_at_each_row(world):
    panel, store, _, dec = world
    val, age = dec.arrays["us_cpi"]["value"], dec.arrays["us_cpi"]["age_days"]
    w = Reader(store, caller="session", domain="declared", fence=FENCE).window(date(2015, 1, 1), END)
    for t in range(0, len(panel.dates), 37):                      # every row agrees with the PIT store's as_of
        p, v = w.as_of("us_cpi", panel.dates[t].astype(object))
        assert (np.isnan(val[t]) and p.size == 0) or val[t] == v[-1]
    assert val[_row(panel, date(2019, 5, 17))] == 100.0 + 21      # April's first release (k = 0 is July 2017)
    assert val[_row(panel, date(2019, 5, 21))] == 999.0           # its revision, only from its own release
    assert age[_row(panel, date(2019, 5, 21))] == 1.0
    assert val[_row(panel, date(2019, 6, 17))] == 100.0 + 22      # May, released on 15 June


def test_events_are_known_from_their_announcement(world):
    panel, _, _, dec = world
    a = dec.arrays["event:treasury_ops:auction:size"]
    ann, nxt, day = (_row(panel, d) for d in (date(2019, 6, 5), date(2019, 6, 6), date(2019, 6, 12)))
    assert np.isnan(a["rows_to_next"][ann])        # announced on 5 June at an unknown time: not yet usable
    assert a["rows_to_next"][nxt] == day - nxt     # usable from the next session (ops.vintages.event_table)
    assert a["value"][day] == 30 and a["rows_since"][day] == 0 and np.isnan(a["value"][day - 1])
    # availability anchoring: the latest event to become KNOWN (announced 5 June, usable from 6 June)
    assert a["rows_since_known"][nxt] == 0 and a["value_known"][nxt] == 30 and np.isnan(a["rows_since_known"][ann])
    assert a["rows_since_known"][day] == day - nxt


def test_with_declared_is_a_new_panel_inside_the_hash(world):
    panel, _, _, dec = world
    p2 = panel.with_declared(dec)
    assert p2.data_hash != panel.data_hash and p2.recompute_hash() == p2.data_hash
    assert p2.provenance["identity"]["declared"]["data_hash"] == dec.data_hash
    assert realdata.verify_panel(p2) == p2.data_hash and panel.declared_names() == ()
    assert p2.declared("us_cpi")["value"].shape == (p2.fence,)
    with pytest.raises(KeyError):
        p2.declared("not_declared")
    with pytest.raises(Exception, match="another panel"):
        p2.with_declared(dec)


def _lead(cache, dom, p):
    x = cache.panel.declared(p["name"])["value"]
    T, A = cache.get(dom, "cum").shape
    L = int(p["lookback"])
    s = np.zeros(T)
    s[L:] = np.sign(np.nan_to_num(x[L:T] - x[: T - L]))
    return np.repeat(s[:, None], A, axis=1)


def test_a_template_reading_declared_series_passes_the_pit_probe_and_runs(world, tmp_path):
    panel, _, _, dec = world
    name = "test_declared_lead"
    if name not in TP.TEMPLATES:
        TP.register(TP.Template(name, 1, {"name": "declared lead (test)", "mechanism": "a declared series' change",
                                          "sign": "+", "density": "dense"},
                                {"name": ("choice", ("us_cpi",)), "lookback": ("int", 1, 20)},
                                lambda p: p["lookback"] + 1, _lead, lambda p: [("cum", {})]))
    from manhattan.hte import pit
    assert pit.probe(name)["passed"]                               # the synthetic panel serves declared arrays
    fam = R.family("declared lead (test)", "a declared series' change", "+", "dense")
    hyp = R.hypothesis(fam, "commodity")
    spec = R.strategy_spec(hyp, name, {"name": ["us_cpi"], "lookback": [1, 5]}, cost_models=("c1",),
                           sizings=("equal",))
    ws = Workspace(tmp_path / "ws")
    reg = ws.registry()
    reg.submit([R.Bundle(fam, hyp, spec)])
    reg.freeze()
    out = Runner(ws, panel.with_declared(dec), Policy(capital=1e6), chunk_size=4).run()
    assert reconcile(ws, out["run_id"])["state"] == "closed"


def test_every_captured_key_resolves_to_series_or_events():
    SC = source_catalogue
    caps = [k for k, (st, _) in SC.CATALOGUE.items() if st == "capture"]
    assert len(caps) >= 80
    for k in caps:
        s = SC.serving(k)
        assert s["series"] or s["events"], k
        for src, typ in s["events"]:
            assert typ in V.EVENT_SOURCES[src].event_types
    assert SC.serving("lng_train_starts")["events"] == [("commodity_policy_events", "lng_train_start")]
    assert "ust_2y" in SC.serving("h15_curve")["series"] and SC.serving("first_notice_dates")["status"] != "capture"


def _xs_oi(cache, dom, p):
    t = cache.get(dom, "turnover")
    L = int(p["lookback"])
    T, A = t.shape
    m = np.full((T, A), np.nan)
    for i in range(L - 1, T):
        m[i] = np.nanmean(t[i - L + 1: i + 1], axis=0) if np.isfinite(t[i - L + 1: i + 1]).any() else np.nan
    r = np.nan_to_num(m - np.nanmean(m, axis=1, keepdims=True) if A > 1 else m * 0, nan=0.0)
    return -np.sign(r)


def test_volume_and_open_interest_features_are_served_as_known(world, tmp_path):
    from manhattan.hte import features as F
    from manhattan.hte import pit
    panel = world[0]
    c = F.FeatureCache(panel)
    mk = panel.market("commodity")
    assert np.array_equal(c.get("commodity", "volume"), mk["volume"], equal_nan=True)
    assert np.array_equal(c.get("commodity", "oi"), mk["open_interest"], equal_nan=True)
    tv = c.get("commodity", "turnover")
    ok = mk["open_interest"] > 0
    assert np.allclose(tv[ok], mk["volume"][ok] / mk["open_interest"][ok])
    name = "test_turnover_xs"
    if name not in TP.TEMPLATES:
        TP.register(TP.Template(name, 1, {"name": "turnover xs (test)", "mechanism": "turnover reversal",
                                          "sign": "+", "density": "dense"}, {"lookback": ("int", 2, 30)},
                                lambda p: p["lookback"] + 1, _xs_oi, lambda p: [("cum", {})]))
    assert pit.probe(name)["passed"]                                # synthetic activity, perturbed after tau
    fam = R.family("turnover xs (test)", "turnover reversal", "+", "dense")
    hyp = R.hypothesis(fam, "commodity")
    spec = R.strategy_spec(hyp, name, {"lookback": [5, 21]}, cost_models=("c1",), sizings=("equal",))
    ws = Workspace(tmp_path / "ws")
    reg = ws.registry()
    reg.submit([R.Bundle(fam, hyp, spec)])
    reg.freeze()
    out = Runner(ws, panel, Policy(capital=1e6), chunk_size=4).run()
    assert reconcile(ws, out["run_id"])["state"] == "closed"



def _derived_lead(cache, dom, p):
    x = cache.get(dom, "derived", col=p["col"])
    h = cache.get(dom, "holiday_ret")
    T, A = cache.get(dom, "cum").shape
    s = np.zeros(T)
    s[5:] = np.sign(np.nan_to_num(x[5:T] - x[: T - 5])) + np.sign(np.nan_to_num(h[5:T, 0]))
    return np.repeat(np.clip(s, -1, 1)[:, None], A, axis=1)


def test_runner_derived_and_holiday_views(world, monkeypatch):
    from datetime import date as D
    from manhattan.hte import derived as DV
    from manhattan.hte import features as F
    from manhattan.hte import pit
    panel, store, ev, _ = world
    monkeypatch.setitem(DV.NAMED, "xa_xb", ("log_ratio", ("XA", "XB"), {}))
    hol = {D(2019, 12, 26), D(2018, 12, 26), D(2019, 5, 6)}
    dec = DC.build(panel, store, DC.DeclaredSpec(series=("us_cpi",)), events=ev, fence=FENCE,
                   calendars={F.HOLIDAY_CALENDAR: lambda d: d in hol})
    p2 = panel.with_declared(dec)
    c = F.FeatureCache(p2)
    kl = p2.market("commodity")["known_level"]
    assert np.allclose(c.get("commodity", "derived", col="xa_xb"), np.log(kl[:, 0] / kl[:, 1]), equal_nan=True)
    h = c.get("commodity", "holiday_ret")
    rows = [int(np.searchsorted(p2.dates, np.datetime64(d, "D"))) for d in sorted(hol)]
    r = p2.returns("commodity")
    assert np.array_equal(h[rows], r[rows]) and np.count_nonzero(np.delete(h, rows, axis=0)) == 0
    name = "test_derived_lead"
    if name not in TP.TEMPLATES:
        TP.register(TP.Template(name, 1, {"name": "derived lead (test)", "mechanism": "crack spread change",
                                          "sign": "+", "density": "dense"}, {"col": ("choice", ("crack_321",))},
                                lambda p: 6, _derived_lead, lambda p: [("cum", {})]))
    assert pit.probe(name)["passed"]                      # synthetic levels and holiday flags, perturbed after tau


def test_a_where_filter_can_join_several_attributes(world, tmp_path):
    """Chat 02's B2-F102: one crop's window end, ``@window=kc_frost,edge=end``; every pair must match, and a
    one-pair filter (``@country=PE``) still works on the same events."""
    panel, store, _, _ = world
    remote = tmp_path / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remote)], check=True)
    ledger = ST.Store(workdir=tmp_path / "w", remote=str(remote), run_id="t", commit="c" * 40).open()
    ops = V.EVENT_SOURCES["treasury_ops"]
    rows = [("auction", f"{w}-{e}-{y}", d, date(y, 1, 2), {"window": w, "edge": e, "size": s})
            for y in (2018, 2019)
            for w, e, d, s in (("kc_frost", "start", date(y, 6, 1), 1), ("kc_frost", "end", date(y, 8, 31), 2),
                               ("zc_pollination", "start", date(y, 7, 1), 3),
                               ("zc_pollination", "end", date(y, 7, 31), 4))]
    it, files = V.capture_event_intent(ops, V.synthetic_events(rows), datetime(2017, 6, 1, tzinfo=UTC))
    ledger.write([it], "capture", files)
    ev = V.event_table(ledger, {ops.id: ops})
    spec = DC.DeclaredSpec(events=(("treasury_ops", "auction", "size", "window=kc_frost,edge=end"),
                                   ("treasury_ops", "auction", "size", "window=kc_frost")))
    dec = DC.build(panel, store, spec, events=ev, fence=FENCE)
    end = dec.arrays["event:treasury_ops:auction:size@window=kc_frost,edge=end"]
    both = dec.arrays["event:treasury_ops:auction:size@window=kc_frost"]
    t = _row(panel, date(2019, 7, 15))                  # after the corn start and the frost start, before the end
    assert end["value"][t] == 2 and both["value"][t] == 1   # the end filter never opens on a start or on corn
    assert end["rows_to_next"][t] == _row(panel, date(2019, 8, 31)) - t       # the frost end, not the corn end
    assert DC.where_pairs("window=kc_frost,edge=end") == (("window", "kc_frost"), ("edge", "end"))
    with pytest.raises(ValueError):
        DC.where_pairs("window=kc_frost,end")
