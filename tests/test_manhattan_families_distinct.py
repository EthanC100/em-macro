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
    assert {(p["a"], p["b"]) for p in D.na1_pairs(doc)} == set(D.NA1_REPORTED)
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
