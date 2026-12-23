"""Every reference of chat 02's declared_series.json resolves to exactly one typed answer (source_catalogue.panel_name),
and the serving layer computes the derivations point in time (hte.declared.derive) and filters events per instrument.
Synthetic data only."""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import numpy as np

from manhattan import roles
from manhattan.engine.pit import Reader
from manhattan.hte import declared as DC
from manhattan.marketdata import reference as REF
from manhattan.ops import source_catalogue as SC
from manhattan.ops import vintages as V

REFS = json.loads((Path(__file__).parent / "data" / "declared_series_refs_6075adb.json").read_text())["refs"]
KINDS = {"series", "event", "derived", "panel", "runner_derived", "unserved"}
REASONS = {"manual_capture", "licensed", "not_captured", "needs_definition", "no_free_fixing", "no_adapter",
           "no_panel_domain", "not_published", "no_pit_source", "no_complete_free_archive",
           "mechanism_needs_unavailable_mandate_dates"}
FENCE = roles.Fence(date(2019, 12, 31), {}, False)


def test_every_reference_resolves_to_exactly_one_typed_answer():
    served_names = {n for s in V.SOURCES.values() for _, n in s.series_map}
    fx_ids = {r["id"] for r in REF.records("fx_spot")}
    n = 0
    for key, refs in REFS.items():
        for ref in refs:
            n += 1
            x = SC.panel_name(ref)
            assert x["kind"] in KINDS, ref
            if x["kind"] == "series":
                assert x["name"] and x["sources"] and set(x["sources"]) <= set(V.SOURCES), ref
            elif x["kind"] == "event":
                src, typ, attr, where = DC.parse_event_name(x["name"])
                assert typ in V.EVENT_SOURCES[src].event_types and attr, ref
            elif x["kind"] == "derived":
                d = x["derivation"]
                made = {nm for nm, _ in x.get("requires", [])}
                for nm, dd in x.get("requires", []):
                    assert dd["op"] in DC.OPS and all(V.layout_emits(i) or i in made for i in dd["inputs"]), ref
                assert d["op"] in DC.OPS, ref
                assert all(i in served_names or V.layout_emits(i) or i in made for i in d["inputs"]), ref
                if d["op"] == "event_change":
                    assert d["event"][1] in V.EVENT_SOURCES[d["event"][0]].event_types
            elif x["kind"] == "panel":
                assert (x["domain"] == "fx" and x["root"] in fx_ids and x["view"] in ("cum", "holiday_ret", "volbeta",
                                                                          "downbeta", "partners")) or \
                    (x["domain"] == "equity" and x["root"] == "ES" and x["view"] == "cum"), ref
                if x.get("view") == "partners":            # item B: BIS weights a source emits, before and after
                    assert all(V.layout_emits(n) for n in x["declared"] + x["declared_pre_publication"]), ref
            elif x["kind"] == "unserved":
                assert x["reason"] in REASONS and x["detail"], ref
            elif x["kind"] == "runner_derived":
                from manhattan.hte import derived as DV
                assert x["feature"]["name"] == "derived" and x["feature"]["col"] in DV.NAMED, ref
    assert n == 354
    assert SC.panel_name("cb_policy_rate:AU")["name"] == "event:cb_decisions:policy_rate:rate@country=AU"
    assert SC.panel_name("cp_spread")["derivation"] == {"op": "diff", "inputs": ["cp_fin_3m", "tbill_3m"]}


def _vintages(series: dict):
    """An ops.vintages.Vintages from {name: [(period, available, value), ...]} (synthetic)."""
    versions = {}
    for name, rows in series.items():
        for p, a, v in rows:
            versions.setdefault((name, p), []).append((a, v, False))
    return V.Vintages(versions, 0, set(), set(), {}, 0)


def _store():
    d = [date(2019, 1, k) for k in range(2, 12)]
    months = [date(2018, m, 1) for m in range(1, 13)] + [date(2019, 1, 1), date(2019, 2, 1)]
    return _vintages({
        "cp_fin_3m": [(x, x, 2.0 + 0.1 * k) for k, x in enumerate(d)],
        "tbill_3m": [(x, date(2019, 1, x.day + 3), 1.0) for x in d],                       # three days later
        "us_cpi": [(m, date(m.year + (m.month == 12), m.month % 12 + 1, 15), v)
                   for m, v in zip(months, [100.0] * 12 + [102.0, 103.0])]})


def test_derivations_are_known_only_when_all_their_inputs_are():
    st = DC.derive(_store(), {"cp_spread": {"op": "diff", "inputs": ["cp_fin_3m", "tbill_3m"]},
                              "cpi_yoy:US": {"op": "yoy", "inputs": ["us_cpi"]},
                              "pos": {"op": "pos_diff", "inputs": ["tbill_3m", "cp_fin_3m"]}})
    w = Reader(st, caller="session", domain="declared", fence=FENCE).window(date(2017, 1, 1), date(2019, 12, 31))
    p, v, a = w.as_of_with_availability("cp_spread", date(2019, 1, 4))
    assert p.size == 0                                     # cp known, the bill not yet: no spread
    p, v, a = w.as_of_with_availability("cp_spread", date(2019, 1, 5))
    assert p[-1] == np.datetime64("2019-01-02") and np.isclose(v[-1], 1.0) and a[-1] == np.datetime64("2019-01-05")
    p, v, _ = w.as_of_with_availability("cpi_yoy:US", date(2019, 3, 20))
    assert np.allclose(v, [0.02, 0.03])                     # January and February over the year before
    assert w.as_of("pos", date(2019, 1, 20))[1].max() == 0.0


def test_event_names_filter_per_instrument_and_event_change_is_as_published(tmp_path):
    import subprocess
    from datetime import datetime, timezone
    from manhattan.ops import store as ST
    remote = tmp_path / "r.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remote)], check=True)
    led = ST.Store(workdir=tmp_path / "w", remote=str(remote), run_id="t", commit="c" * 40).open()
    cb = V.EVENT_SOURCES["cb_decisions"]
    raw = V.synthetic_events([("policy_rate", "au1", date(2019, 6, 4), date(2019, 6, 4), {"country": "AU", "rate": 1.25}),
                              ("policy_rate", "us1", date(2019, 7, 31), date(2019, 7, 31), {"country": "US", "rate": 2.0})])
    it, files = V.capture_event_intent(cb, raw, datetime(2019, 1, 2, tzinfo=timezone.utc))
    led.write([it], "capture", files)
    cal = V.EVENT_SOURCES["us_release_calendar"]
    raw2 = V.synthetic_events([("fomc", "f1", date(2019, 1, 8), date(2018, 12, 1), {})])
    it2, files2 = V.capture_event_intent(cal, raw2, datetime(2019, 1, 2, tzinfo=timezone.utc))
    led.write([it2], "capture", files2)
    ev = V.event_table(led, {cb.id: cb, cal.id: cal})
    au = [e for e in ev.as_of(date(2019, 12, 31), "policy_rate", "cb_decisions")
          if dict(e.attributes).get("country") == "AU"]
    assert len(au) == 1
    d = [date(2019, 1, k) for k in range(2, 12)]
    st = _vintages({"ust_2y": [(x, date(2019, 1, x.day + 1), 2.0 + 0.01 * k) for k, x in enumerate(d)]})
    out = DC.derive(st, {"fomc_2y_change": {"op": "event_change", "inputs": ["ust_2y"],
                                            "event": ["us_release_calendar", "fomc"]}}, events=ev)
    w = Reader(out, caller="session", domain="declared", fence=FENCE).window(date(2018, 1, 1), date(2019, 12, 31))
    p, v, a = w.as_of_with_availability("fomc_2y_change", date(2019, 1, 31))
    assert p.tolist() == [np.datetime64("2019-01-08")] and np.isclose(v[0], 0.01)
    assert a[0] == np.datetime64("2019-01-09")              # the day's yield is known the next day
    assert DC.parse_event_name("event:cb_decisions:policy_rate:rate@country=AU") == \
        ("cb_decisions", "policy_rate", "rate", "country=AU")


def test_holiday_ret_keeps_holiday_rows_only():
    from manhattan.hte import derived as DV
    r = np.array([[0.01], [0.02], [-0.01]])
    dates = np.array(["2019-12-24", "2019-12-26", "2019-12-27"], dtype="datetime64[D]")
    out = DV.holiday_ret(r, dates, lambda d: d == date(2019, 12, 26))            # Boxing Day (UK)
    assert out[:, 0].tolist() == [0.0, 0.02, 0.0]


def test_every_event_window_entity_has_an_event_name():
    ew = json.loads((Path(__file__).parent / "data" / "event_windows_4f8e243.json").read_text())["event_windows"]
    n = 0
    for es, ents in ew.items():
        for ent in ents:
            n += 1
            x = SC.event_window_name(es, ent)
            assert x["kind"] == "event", (es, ent, x)
            src, typ, attr, where = DC.parse_event_name(x["name"])
            if src in SC.DERIVED_EVENT_SOURCES:
                assert typ == "move"
            else:
                assert typ in V.EVENT_SOURCES[src].event_types, (es, ent)
            assert x["direction"] in (None, "direction")
    assert n >= 30
    assert SC.event_window_name("nope", "x")["kind"] == "unserved"


def test_unscheduled_moves_are_served_as_signed_events(tmp_path):
    import subprocess
    from datetime import datetime, timezone
    from manhattan.marketdata import fixture_panels as FP
    from manhattan.hte import vendor_panel as VP
    from manhattan.ops import store as ST
    remote = tmp_path / "r.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remote)], check=True)
    led = ST.Store(workdir=tmp_path / "w", remote=str(remote), run_id="t", commit="c" * 40).open()
    cb = V.EVENT_SOURCES["cb_decisions"]
    raw = V.synthetic_events([
        ("meeting", "m1", date(2019, 7, 31), date(2018, 12, 1), {"bank": "fed"}),
        ("policy_rate", "r0", date(2019, 7, 31), date(2019, 7, 31), {"bank": "fed", "rate": 2.25}),
        ("policy_rate", "r1", date(2019, 10, 15), date(2019, 10, 15), {"bank": "fed", "rate": 2.0})])   # unscheduled
    it, files = V.capture_event_intent(cb, raw, datetime(2019, 1, 2, tzinfo=timezone.utc))
    led.write([it], "capture", files)
    ev = V.with_unscheduled(V.event_table(led, {cb.id: cb}))
    fs = FP.fixture_store(tmp_path / "store", ("XA", "XB"), first_year=2018, last_year=2020)
    spec = VP.VendorPanelSpec(fs.source_id, (VP.DomainSpec("commodity", ("SYN_XA", "SYN_XB")),), date(2019, 6, 3),
                              date(2019, 12, 31), fixture_seed=0)
    panel = VP.build(fs.vintages, spec, contracts=fs.contracts, fence=FP.FENCE)
    name = SC.event_window_name("unscheduled_cb_moves", "fed")["name"]
    dec = DC.build(panel, None, DC.DeclaredSpec(events=(DC.parse_event_name(name),)), events=ev, fence=FENCE)
    a = dec.arrays[name]
    t = int(np.searchsorted(panel.dates, np.datetime64("2019-10-16")))      # announced 15 Oct: usable the next session
    assert np.isnan(a["value"][t - 1]) and a["value"][t] == -1.0             # a cut, only the unscheduled one
    assert np.isnan(a["value"][int(np.searchsorted(panel.dates, np.datetime64("2019-08-01")))])
