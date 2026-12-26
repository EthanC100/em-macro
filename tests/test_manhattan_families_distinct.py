"""NA/1 and CF/1 (02-D20, 02-D21): structural distinctness checks on the census; no data, no returns."""
from __future__ import annotations

import copy

from manhattan.families import catalogue as C
from manhattan.families import census as N
from manhattan.families import distinct as D
from manhattan.families import hte_bundles as HB


def _doc():
    return C.with_density(N.merged(C.load(HB.LATEST)), "dense")


def test_census_has_no_unreported_near_alias_and_no_core_factor_replica():
    doc = _doc()
    assert {(p["a"], p["b"]) for p in D.na1_pairs(doc) if not p.get("exempt")} == set(D.NA1_REPORTED) == set()
    assert D.cf1_flags(doc) == []
    assert (N.REPO / "docs/manhattan/families/DISTINCTNESS.md").read_text() == D.report(doc)


def test_na1_flags_a_copy_and_a_mirror_but_not_disjoint_instruments():
    doc = copy.deepcopy(_doc())
    fam = next(f for f in doc["families"] if f["key"] == "B4-F232")
    twin = copy.deepcopy(fam)
    twin["key"], twin["title"] = "B9-F999", "a synthetic copy"
    twin["sign"] = {"+": "-", "-": "+"}[fam["sign"]]
    twin["hypotheses"][0]["grid"] = {k: v[:1] for k, v in twin["hypotheses"][0]["grid"].items()}
    doc["families"].append(twin)
    pairs = [p for p in D.na1_pairs(doc) if "B9-F999" in p["b"] or "B9-F999" in p["a"]]
    assert pairs and pairs[0]["relation"] == "mirror"
    a = {"signal": {"kind": "series_ts", "transform": "zscore", "series": {"NG": "eia_gas_storage_level"}}}
    b = {"signal": {"kind": "series_ts", "transform": "level", "series": {"NG": "eia_gas_storage_level"}}}
    c = {"signal": {"kind": "series_ts", "transform": "change", "series": {"NG": "eia_gas_storage_level"}}}
    assert D.driver_key(a) == D.driver_key(b) != D.driver_key(c)        # level and z-score are one class


def test_cf1_catches_core_factor_replicas_in_any_form():
    xs_mom = {"signal": {"kind": "series_xs", "transform": "level", "series": {"CL": "norgate_cumret:mom:CL",
                                                                                "HG": "norgate_cumret:mom:HG"}}}
    own_trend = {"signal": {"kind": "series_ts", "transform": "change", "series": {"EUR": "norgate_cumret:EUR"}},
                 "grid": {"lookback": [5, 63, 126]}}
    carry = {"signal": {"kind": "series_xs", "transform": "level",
                        "series": {"EUR": "cb_policy_rate:EA", "JPY": "cb_policy_rate:JP"}}}
    cycle = {"signal": {"kind": "series_ts", "transform": "change",
                        "series": {"EUR": "cb_policy_rate:EA", "JPY": "cb_policy_rate:JP"}}}
    value = {"signal": {"kind": "series_xs", "transform": "level", "characteristic": "lhr", "series": {}}}
    basis_mom = {"signal": {"kind": "series_xs", "transform": "level",
                            "series": {"CL": "norgate_cumret:basismom:CL", "HG": "norgate_cumret:basismom:HG"}}}
    short = {"signal": {"kind": "series_ts", "transform": "change", "series": {"CL": "norgate_cumret:CL"}},
             "grid": {"lookback": [1, 2, 5]}}
    assert D.cf1_class(xs_mom, "commodities_daily") == "trend"
    assert D.cf1_class(own_trend, "fx_daily") == "trend"
    assert D.cf1_class(carry, "fx_daily") == "carry"
    assert D.cf1_class(value, "dm_rates_daily") == "value"
    assert D.cf1_class(cycle, "fx_daily") is None                       # a policy cycle, not carry
    assert D.cf1_class(basis_mom, "commodities_daily") is None          # basis-momentum is not the slope level
    assert D.cf1_class(short, "commodities_daily") is None              # under a month: not the trend factor
    assert D.cf1_class(xs_mom, "em_rates_daily") is None                # EM rates: carry and buy-and-hold only


def test_retired_hypothesis_is_out_of_census_and_converter_and_recorded():
    """02-D21's decision: B1-F25's U_GOLD1 hypothesis (the NA/1 near-alias of B2-F120) is retired before any freeze.
    It leaves the census and the converter, the batch-1 mapping and the bundle manifest record it, and B1-F25's
    other hypotheses keep their ids."""
    import json
    doc = _doc()
    assert ("B1-F25", "U_GOLD1") in C.RETIRED
    built = {b.key: b for b in C.build(doc)}
    assert all("U_GOLD1" not in h["bindings"]["universe_id"] for h, _ in built["B1-F25"].hypotheses)
    assert any("U_GOLD1" in h["bindings"]["universe_id"] for h, _ in built["B2-F120"].hypotheses)
    mp = json.loads((C.HERE / "batch_01.mapping.json").read_text())["mapping"]["B1-F25"]
    assert mp["retired"][0]["universe"] == "U_GOLD1" and "NA/1" in mp["retired"][0]["reason"]
    assert len(mp["hypotheses"]) == len(built["B1-F25"].hypotheses)
    _, man = HB.convert(density="coarse", keys={"B1-F25"})
    assert all(r["universe"] != "U_GOLD1" for r in man["rows"])
    assert {"key": "B1-F25", "universe": "U_GOLD1", "reason": C.RETIRED[("B1-F25", "U_GOLD1")]} in man["retired"]


def test_cf1_reads_the_effective_horizon_of_an_own_return():
    """Chat 04's B8-1: ret<N> averaged over L rows (level) spans N + L - 1 rows; from 21 rows it is trend."""
    def h(L):
        return {"signal": {"kind": "series_xs", "transform": "level",
                           "series": {"CL": "norgate_cumret:ret5:CL", "HG": "norgate_cumret:ret5:HG"}},
                "grid": {"lookback": L}}
    assert D.cf1_class(h([1, 5, 10, 16]), "commodities_daily") is None          # 20 rows
    assert D.cf1_class(h([1, 17]), "commodities_daily") == "trend"               # 21 rows


def test_no_card_cites_a_post_2019_result():
    """Chat 04's B8-2: every citation on a card predates 2020 (a decision's date stamp, 2026-12-22, is not one)."""
    import re
    cite = re.compile(r"\((?:[^()]*?, )?(20[2-9]\d)(?=[,)])")
    for f in _doc()["families"]:
        for fld in ("mechanism", "near_existing", "data_note", "why_persist", "counterparty", "kill_condition"):
            assert not cite.findall(str(f.get(fld) or "")), (f["key"], fld)


def test_instrument_keyed_namespaces_and_root_aliases_agree_with_chat_03():
    """Chat 04's B8-7, on chat 03's keying (aa0405c): every served entry's ``keying`` agrees with INSTRUMENT_KEYED, the
    root aliases chat 03 applied are ROOT_ALIASES, references go out as written (cb_policy_rate:US stays the US;
    cot_disagg:mm:CO is served as Brent's B by chat 03), and a namespace whose refs always end in the instrument's own
    label is instrument-keyed."""
    from collections import defaultdict
    keyings = defaultdict(set)
    for x in HB.SERVED.values():
        if x.get("key") and x.get("keying"):
            keyings[x["key"]].add(x["keying"])
    assert keyings
    for k, ks in keyings.items():
        assert len(ks) == 1, (k, ks)
        assert (ks == {"instrument"}) == (k in HB.INSTRUMENT_KEYED), k
    aliases = {x["root_alias"]: x["name"].rsplit(":", 1)[1] for x in HB.SERVED.values()
               if x.get("root_alias") and x.get("name")}
    assert aliases and all(HB.ROOT_ALIASES[a] == r for a, r in aliases.items())
    assert HB.SERVED["current_account:CO"]["keying"] == "entity"
    assert HB.panel_ref("cb_policy_rate:US", "US") == "cb_policy_rate:US"
    assert HB.panel_ref("cot_disagg:mm:CO", "CO") == "cot_disagg:mm:CO"
    ends = defaultdict(set)
    for f in _doc()["families"]:
        for h in f["hypotheses"]:
            for lab, r in (h["signal"].get("series") or {}).items():
                p = r.split(":")
                if len(p) > 1:
                    ends[p[0]].add(p[-1] == lab)
    for ns, own in ends.items():
        if own == {True}:
            assert ns in HB.INSTRUMENT_KEYED, ns


def test_instrument_keyed_refs_stay_in_label_space():
    """Chat 04's C1: every instrument-keyed reference sent to chat 03 is a catalogue reference as written, ending in
    the catalogue LABEL it is read for, never in a draft Norgate root. Two labels are also other labels' draft roots
    (G is the gilt label and LGO's gasoil root; CGB is the CGB label and CN's root): a ref ending in one of them must
    come from a hypothesis that reads that label, not from a root translation of the other."""
    import json
    doc = _doc()
    labels = {i for u in doc["universes"].values() for i in u["instruments"]}
    roots = HB.DRAFT_NORGATE_ROOTS
    collide = {r for l, r in roots.items() if r in labels and r != l}
    assert {"G", "CGB"} <= collide
    written = {}                                   # ref as written -> the labels it is read for
    for f in doc["families"]:
        for h in f["hypotheses"]:
            sig = h["signal"]
            for lab, r in (sig.get("series") or {}).items():
                written.setdefault(r, set()).add(lab)
            if sig.get("driver"):
                written.setdefault(sig["driver"], set()).add(None)
    req = json.loads(HB.DECLARED_JSON.read_text())
    sent = sorted({k for v in req.values() for k in v["keys"] if k.split(":")[0] in HB.INSTRUMENT_KEYED})
    assert sent
    non_instrument_tails = {"h10_logfx:usd_broad"}         # a broad index, not an instrument
    for r in sent:
        assert r in written, r                              # as written: never rewritten into root space
        tail = r.split(":")[-1]
        if r in non_instrument_tails:
            continue
        assert tail in labels, r
        if tail in collide:
            assert tail in written[r] or written[r] == {None}, (r, written[r])
            assert all(lab in (None, tail) for lab in written[r]), (r, written[r])
