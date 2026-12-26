"""03-D21: exact point-in-time formulas of chat 02's derived columns (manhattan/families/columns.py). Synthetic
arrays only; no return statistic is read or asserted."""
from __future__ import annotations

import numpy as np

from manhattan import spec as S
from manhattan.families import catalogue as C
from manhattan.families import census as N
from manhattan.families import columns as DC
from manhattan.families import hte_bundles as HB


def _doc():
    return C.with_density(N.merged(C.load(HB.LATEST)), "dense")


def test_every_listed_column_has_a_formula_and_is_used():
    doc = _doc()
    used = set()
    for f in doc["families"]:
        for h in f["hypotheses"]:
            used |= set(DC.used_by(h, doc["universes"][h["universe"]]["instruments"]))
    assert used == set(DC.COLUMNS)
    for n, e in DC.COLUMNS.items():
        assert e["formula"] and e["inputs"] and e["decision"] in ("keep", "drop"), n


def test_the_formula_is_part_of_the_hypothesis_identity():
    doc = _doc()
    f = next(x for x in doc["families"] if x["key"] == "B3-F158")
    fam = C.family_spec(f, f["_batch"], doc.get("_parents"))
    hyp = C.hypothesis_spec(fam, f["hypotheses"][0], doc)
    assert hyp["derived_columns"] == [{"name": "oilshare", "version": DC.VERSION,
                                       "sha256": DC.entry_sha256("oilshare")}]
    before = S.spec_id(hyp)
    saved = DC.COLUMNS["oilshare"]["params"]
    try:
        DC.COLUMNS["oilshare"]["params"] = {"legs": {"ZL": 1.0, "ZM": -0.9}}
        assert S.spec_id(C.hypothesis_spec(fam, f["hypotheses"][0], doc)) != before
    finally:
        DC.COLUMNS["oilshare"]["params"] = saved
    g = next(x for x in doc["families"] if x["key"] == "B1-F01")             # batch 1 identities unchanged
    assert "derived_columns" not in C.hypothesis_spec(C.family_spec(g, g["_batch"]), g["hypotheses"][0], doc)


def _causal(fn, x, t):
    """fn(x) on rows <= t is unchanged when every row after t is replaced."""
    y = x.copy()
    y[t + 1:] = np.random.default_rng(99).normal(0, 0.02, y[t + 1:].shape)
    a, b = fn(x), fn(y)
    return np.array_equal(a[: t + 1], b[: t + 1], equal_nan=True)


def test_reference_formulas_are_point_in_time():
    rng = np.random.default_rng(5)
    dh = rng.normal(0, 0.006, (420, 9))
    dh[50, 3] = np.nan
    for t in (230, 300, 400):
        assert _causal(lambda z: DC.volbeta(z, 0), dh, t)
        assert _causal(lambda z: DC.partners(z, np.full(z.shape, 1 / 9)), dh, t)
        assert _causal(lambda z: DC.holiday_ret(z, np.arange(len(z)) % 7 == 0), dh, t)
    beta = DC.volbeta(dh, 0)
    assert np.isnan(beta[:200]).all() and np.isfinite(beta[-1])
    c = np.cumsum(rng.normal(0, 0.01, 300))
    months = np.repeat(np.arange(15), 20)
    mtd = DC.period_to_date(c, months)
    assert np.isnan(mtd[:20]).all() and mtd[20] == c[20] - c[19] and mtd[39] == c[39] - c[19]
    assert _causal(lambda z: DC.period_to_date(z, months), c, 150)
    li = DC.log_index({"LE": c, "GF": 2 * c, "ZC": c}, DC.COLUMNS["cattle_feeding_margin"]["params"]["legs"])
    assert np.allclose(li, c - 1.2 * c - 0.4 * c)


def test_equity_catalogues_are_mapped_with_the_equities_tracks_own_identity():
    from manhattan.equities import catalogue as EC
    from manhattan.families import equities_map as EM
    import json
    m = EM.mapping()
    assert m["entries"] == 44 and m["evidence_units"] == 26 and m["executables"] == 0
    r = next(x for x in m["rows"] if x["catalogue_id"] == "NT-V01")
    f = next(x for x in EM.yaml.safe_load(EM.SOURCES[1][1].read_text())["families"] if x["id"] == "NT-V01")
    assert r["family"] == S.spec_id(EC.family_draft(f, programme="non_technology_equities"))
    assert json.loads(EM.OUT_JSON.read_text()) == json.loads(json.dumps(m))
    assert EM.OUT_MD.read_text() == EM.markdown(m)


def test_declared_series_request_is_current():
    import json
    req = HB.declared_request()
    assert json.loads(HB.DECLARED_JSON.read_text()) == json.loads(json.dumps(req))
    assert HB.declared_markdown(req) in HB.DECLARED_MD.read_text()
    assert all(k.split(":")[0] == src for src, v in req.items() for k in v["keys"])


def test_served_snapshot_covers_every_declared_reference():
    import json
    req = json.loads(HB.DECLARED_JSON.read_text())
    refs = {k for v in req.values() for k in v["keys"]}
    served = json.loads(HB.SERVED_PATH.read_text())
    assert set(served["refs"]) == refs and served["commit"]
    assert all(x["kind"] in ("series", "event", "derived", "panel", "runner_derived", "unserved")
               for x in served["refs"].values())


def test_batch_1_identities_carry_no_derived_columns_and_its_formulas_are_listed():
    doc = _doc()
    for f in doc["families"]:
        if f.get("_batch", 1) != 1:
            continue
        fam = C.family_spec(f, 1, doc.get("_parents"))
        for h in f["hypotheses"]:
            assert "derived_columns" not in C.hypothesis_spec(fam, h, doc)
    for name, keys in DC.BATCH1_FORMULAS.items():
        assert name in DC.COLUMNS and all(k.startswith("B1-") for k in keys)


def test_batch_1_formulas_are_pinned_in_the_committed_mapping():
    import json
    m = json.loads((C.HERE / "batch_01.mapping.json").read_text())["mapping"]
    for name, keys in DC.BATCH1_FORMULAS.items():
        for k in keys:
            pinned = [h.get("formulas", {}) for h in m[k]["hypotheses"]]
            assert any(f.get(name) == DC.entry_sha256(name) for f in pinned), (k, name)


def test_declared_measures_are_pinned_and_match_the_catalogue():
    """The bare declared names chat 03 maps (2026-12-23): cleveland_nowcast is headline CPI current-quarter q/q
    annualised; jp_mof_flows is residents' medium/long-term foreign bonds. Each pin names readers that read it."""
    from manhattan.families import catalogue as C, census as N, hte_bundles as HB
    doc = N.merged(C.load(HB.LATEST))
    for name, pin in DC.DECLARED_MEASURES.items():
        assert name in doc["data"], name
        readers = {f["key"] for f in doc["families"] for h in f["hypotheses"]
                   if name in (h.get("data") or [])}
        assert set(pin["read_by"]) == readers, (name, readers)
    assert "headline CPI" in DC.DECLARED_MEASURES["cleveland_nowcast"]["measure"]
    assert "current quarter" in doc["data"]["cleveland_nowcast"]["description"]
    assert "foreign bonds" in doc["data"]["jp_mof_flows"]["description"]
    assert "change on the week" in doc["data"]["drought_monitor"]["description"]
    assert "WEEK-ON-WEEK CHANGE" in DC.DECLARED_MEASURES["drought_monitor"]["measure"]
    assert "share of use" in doc["data"]["wasde_stocks_revision"]["description"]
    assert "minus 100" in doc["data"]["snowpack"]["description"]



def test_declared_caveats_are_recorded_on_the_census_hypotheses_that_read_them():
    """Master (2026-12-23): drought_monitor's revised crop weights and snowpack's QC-revised history are
    non-blocking caveats, recorded in the census on exactly the hypotheses that read them."""
    doc = C.with_density(N.merged(C.load(HB.LATEST)), "dense")
    got = {}
    for key, fam in N.census(doc)["mapping"].items():
        for h in fam["hypotheses"]:
            for name in (h.get("caveats") or {}):
                got.setdefault(name, set()).add(key)
    assert got == {"drought_monitor": {"B3-F184", "B7-F276"}, "snowpack": {"B5-F248"}}
