"""Master's coverage item (22 December 2026): chat 02's needs_definition references served from what chat 03 already
serves. norgate_cumret views follow chat 02's hte_bundles / columns.py definitions (runner-side on licensed
settlements, no value here); event windows route through ``event_window_name``; the rest carry a typed reason."""
from __future__ import annotations

import json
from pathlib import Path

from manhattan.ops import record_calendars  # noqa: F401  (registers the calendars)
from manhattan.ops import source_catalogue as SC

ROOT = Path(__file__).resolve().parents[1]
REFS = json.loads((ROOT / "tests/data/chat02_refs_601d746.json").read_text())["refs"]
DRAFT = json.loads((ROOT / "docs/manhattan/hte/reference/instruments_draft.json").read_text())["instruments"]
DOMAIN = {**{i["root"]: i["hte_domain"] for i in DRAFT if i.get("root") and i.get("hte_domain")},
          **{i["id"]: i["hte_domain"] for i in DRAFT if i.get("hte_domain")},
          **{k: v[0] for k, v in SC.PANEL_SPREADS.items()}}


def test_every_norgate_cumret_reference_but_one_is_a_panel_view():
    ans = {r: SC.panel_name(r) for r in REFS if r.startswith("norgate_cumret:")}
    left = {r: a for r, a in ans.items() if a["kind"] != "panel"}
    assert left == {}, left                    # corr63_ES_TY: chat 02's columns.py defines it now (63-row ES/ZN)
    c = ans["norgate_cumret:corr63_ES_TY"]
    assert c["view"] == "corr" and c["window"] == 63 and [x["root"] for x in c["legs"]] == ["ES", "ZN"]


def test_each_leg_is_a_draft_root_in_its_own_domain_and_cross_domain_views_say_so():
    for r in REFS:
        a = SC.panel_name(r)
        if a["kind"] != "panel" or not r.startswith(("norgate_cumret:", "em_fx_spot:")):
            continue
        legs = a.get("legs") or [{"root": a["root"], "domain": a["domain"]}]
        for leg in legs:
            assert DOMAIN.get(leg["root"]) == leg["domain"], (r, leg)
        if a.get("legs"):
            # no look-ahead: a multi-leg value is known only when its latest leg is, each leg read at the traded
            # domain's decision (hte_bundles.driver_shift); the answer must say whether legs cross domains
            assert a["cross_domain"] == (len({x["domain"] for x in legs}) > 1), r
            assert "never earlier than any input" in a["availability"]


def test_labels_follow_the_draft_roots():
    root = lambda r: SC.panel_name(r)["root"]  # noqa: E731
    assert root("norgate_cumret:TY") == "ZN" and root("norgate_cumret:CO") == "B"
    assert root("norgate_cumret:amihud:G") == "R"                     # G is the gilt; ICE gasoil is LGO
    legs = SC.panel_name("norgate_cumret:HO_minus_LGO")["legs"]
    assert [(x["root"], x["weight"]) for x in legs] == [("HO", 1.0), ("G", -1.0)]
    assert root("em_fx_spot:BRL") == "FX_USDBRL" and root("norgate_cumret:ZQ2") == "ZQ2"


def test_columns_py_definitions():
    cc = SC.panel_name("norgate_cumret:CC_minus_LCC_usd")
    assert [(x["root"], x["weight"]) for x in cc["legs"]] == [("CC", 1.0), ("C", -1.0), ("FX_GBPUSD", -1.0)]
    assert cc["cross_domain"] is True
    cat = SC.panel_name("norgate_cumret:cattle_feeding_margin")["legs"]
    assert {x["root"]: x["weight"] for x in cat} == {"LE": 1.0, "GF": -0.6, "ZC": -0.4}
    ty = SC.panel_name("norgate_cumret:TY_vs_world_mtd")
    assert ty["period"] == "M" and {x["root"] for x in ty["legs"]} == {"ZN", "FGBL", "R", "JB"}
    assert abs(sum(x["weight"] for x in ty["legs"])) < 1e-12
    cm = SC.panel_name("norgate_cumret:cmdty_vs_ty_qtd")
    assert cm["period"] == "Q" and cm["cross_domain"] is True and len(cm["legs"]) == 9


def test_characteristics():
    cs = SC.panel_name("norgate_cumret:coskew252:TY")
    assert (cs["root"], cs["window"], cs["needs"]) == ("ZN", 252, "ES on the equity domain")
    assert "ES returns" in cs["function"]
    am = SC.panel_name("norgate_cumret:amihud:CL")
    assert am["window"] == 21 and "open interest" in am["needs"]
    assert SC.panel_name("norgate_cumret:seas:CL")["long_history"] is True
    assert SC.panel_name("norgate_cumret:basismom:CO")["root"] == "CO_M1M2"
    assert SC.panel_name("norgate_cumret:basismom:KC")["root"] == "KC_M1M2"      # SPR_KC_M1M2 added (master)


def test_event_windows_and_the_typed_rest():
    rrr = SC.panel_name("rrr_changes:BR")                 # chat 04's C2: a ratio series, never the decision event
    assert rrr["kind"] == "unserved" and rrr["reason"] == "not_captured" and "cb_decisions:rrr_change" in rrr["detail"]
    un = SC.panel_name("unscheduled_cb_moves:boc")
    assert un["name"] == "event:unscheduled_cb_moves:move:direction@bank=boc" and un["sources"] == ["cb_decisions"]
    ra = SC.panel_name("rating_actions:BRL")
    assert ra["kind"] == "event" and ra["capture"].startswith("manual:") and "@country=BR" in ra["name"]
    hu = SC.panel_name("hurricane_landfalls:gulf")       # as-issued NHC advisories (calendar_adapters.nhc_landfalls)
    assert hu["kind"] == "event" and "capture" not in hu
    assert SC.panel_name("em_real_5y:BR")["reason"] == "not_captured"
    assert SC.panel_name("record:dm_auction_dates")["kind"] == "event"          # DE, GB, JP adapters
    assert SC.panel_name("record:em_auction_dates")["reason"] == "manual_capture"
    assert not [r for r in REFS if SC.panel_name(r).get("reason") == "needs_definition"]


def test_c1_c4_ambiguous_labels_and_blocked_legs():
    """Chat 04's C1: G is the gilt label and gasoil's root; refs are read as labels and the answer says so. C4: a
    leg outside the subscription blocks the answer."""
    assert SC.AMBIGUOUS_LABELS == {"G"}
    g = SC.panel_name("norgate_cumret:ret5:G")
    assert g["root"] == "R" and "LGO" in g["ambiguous"]
    assert SC.panel_name("norgate_cumret:ret5:LGO")["root"] == "G" and "ambiguous" not in SC.panel_name(
        "norgate_cumret:ret5:LGO")
    assert SC.panel_name("norgate_cumret:HG_minus_ALI")["blocked"] == "NOT_IN_SUBSCRIPTION:ALI"
    assert SC.panel_name("norgate_cumret:TY_vs_world_mtd")["blocked"] == "NOT_IN_SUBSCRIPTION:JB"
    assert "blocked" not in SC.panel_name("norgate_cumret:RX_minus_G")
