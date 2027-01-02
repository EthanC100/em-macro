"""Family catalogue, identity mapping and census of chat 02 (manhattan/families/). No data is read: every number
here is a count of declared specs."""
from __future__ import annotations

import copy
import json
import re

import pytest

from manhattan import spec as S
from manhattan.families import catalogue as C
from manhattan.families import census as N
from manhattan.families import kinds as K

BATCH = C.HERE / "batch_01.yaml"


@pytest.fixture(scope="module")
def doc():
    return C.load(BATCH)


@pytest.fixture(scope="module")
def cen(doc):
    return N.census(doc)


def test_batch_1_builds_with_no_problem(doc):
    assert C.check(doc) == []
    assert len(doc["families"]) == 50


def test_committed_mapping_and_generated_docs_are_what_the_catalogue_gives():
    for path, text in N.outputs(BATCH).items():
        assert path.exists(), f"{path} missing: run python -m manhattan.families.census --write"
        assert path.read_text(encoding="utf-8") == text, f"{path.name} is stale: regenerate it"


def test_every_family_and_variant_is_adaptive_and_the_channel_cannot_be_changed(doc):
    for b in C.build(doc):
        assert b.family["channel"] == "adaptive"
        for _, variants in b.hypotheses:
            assert all(v["channel"] == "adaptive" for v in variants)
    d = copy.deepcopy(doc)
    d["channel"] = "blind"
    with pytest.raises(C.CatalogueError, match="channel"):
        C.build(d)


def test_ids_do_not_depend_on_family_order_or_file_layout(doc, cen):
    d = copy.deepcopy(doc)
    d["families"] = list(reversed(d["families"]))
    again = N.census(d)
    assert again["mapping"] == cen["mapping"]
    committed = json.loads((C.HERE / "batch_01.mapping.json").read_text())
    assert committed["mapping"] == cen["mapping"] and committed["mapping_version"] == C.MAPPING_VERSION


def test_editing_identity_prose_is_a_new_family_and_every_child_follows(doc, cen):
    d = copy.deepcopy(doc)
    d["families"][0]["counterparty"] += " (edited)"
    m = N.census(d)["mapping"]["B1-F01"]
    old = cen["mapping"]["B1-F01"]
    assert m["family"] != old["family"]
    assert all(a["id"] != b["id"] and a["executables_sha256"] != b["executables_sha256"]
               for a, b in zip(m["hypotheses"], old["hypotheses"]))
    assert N.census(d)["mapping"]["B1-F02"] == cen["mapping"]["B1-F02"]


def test_counts_are_consistent_and_honest(cen):
    t = cen["totals"]
    assert t["families"] == 50 and t["identity_duplicates"] == 0
    assert t["executables"] == t["executables_unique"]
    assert t["primary_executables"] == t["variants"]                 # exactly one primary per variant
    assert t["scientific_classes"] <= t["families"]
    for h in (h for m in cen["mapping"].values() for h in m["hypotheses"]):
        assert 1 <= h["variants"] <= S.MAX_GRID
        assert h["executables"] == h["variants"] * h["bindings_per_variant"]


def test_every_grid_point_is_a_valid_parameter_set(doc):
    for f in doc["families"]:
        for h in f["hypotheses"]:
            sig = h["signal"]
            if sig["kind"] not in K.SCHEMAS:
                continue
            fixed = {k: v for k, v in sig.items() if k not in ("kind", "series", "legs", "driver", "anchor")}
            if sig["kind"] == "signed_window":
                fixed["anchor"] = sig["anchor"]
            for p in S.enumerate_grid(h["grid"]):
                assert K.check_params(sig["kind"], {**fixed, **p}) == [], (f["key"], p)


def test_a_copied_family_is_reported_as_an_economic_duplicate_and_merged(doc):
    d = copy.deepcopy(doc)
    twin = copy.deepcopy(d["families"][4])
    twin["key"] = "B1-X01"
    twin["mechanism"] += " Restated by another author."
    d["families"].append(twin)
    c = N.census(d)
    assert ("B1-F05", "B1-X01") in c["economic_duplicates"]
    assert c["totals"]["families"] == 51 and c["totals"]["scientific_classes"] == 50


def test_an_opposite_sign_copy_is_a_mirror_pair_and_one_class(doc):
    d = copy.deepcopy(doc)
    twin = copy.deepcopy(d["families"][4])
    twin["key"] = "B1-X02"
    twin["sign"] = "-" if twin["sign"] == "+" else "+"
    d["families"].append(twin)
    c = N.census(d)
    assert ("B1-F05", "B1-X02") in c["mirror_pairs"]
    assert c["totals"]["scientific_classes"] == 50


def test_bad_catalogues_are_refused(doc):
    d = copy.deepcopy(doc)
    d["families"][0]["hypotheses"][0]["grid"]["entry_sessions"] = [1, 2, 99]
    assert any("entry_sessions" in e for e in C.check(d))
    d = copy.deepcopy(doc)
    d["families"][4]["hypotheses"][0]["signal"]["series"].pop("AUD")
    assert any("every instrument" in e for e in C.check(d))
    d = copy.deepcopy(doc)
    d["families"][4]["hypotheses"][0]["data"] = ["cpi_yoy"]
    assert any("declared data source" in e for e in C.check(d))
    d = copy.deepcopy(doc)
    d["families"][1]["hypotheses"][0]["signal"]["anchor"] = "record:nowhere"
    assert any("anchor" in e for e in C.check(d))
    d = copy.deepcopy(doc)
    d["families"][0]["sign"] = "?"
    assert any("sign" in e for e in C.check(d))


def test_the_plan_reaches_about_a_million_and_batch_1_is_counted_not_projected(cen):
    p = N.plan(cen)
    assert 950_000 <= p["totals"]["executables"] <= 1_050_000
    assert p["totals"]["batch1_executables"] == cen["totals"]["executables"]
    assert all(r["variants_per_hypothesis"] <= S.MAX_GRID for r in p["rows"])


# ---------------------------------------------------------------- batch 2: ladders, inheritance, parents

BATCH2 = C.HERE / "batch_02.yaml"


@pytest.fixture(scope="module")
def doc2():
    return C.load(BATCH2)


def test_batch_2_builds_at_both_densities_and_family_ids_do_not_depend_on_density(doc2):
    assert len(doc2["families"]) == 70
    assert [f["key"] for f in doc2["families"]] == [f"B2-F{i}" for i in range(51, 121)]
    by = {d: N.census(C.with_density(doc2, d)) for d in C.DENSITIES}
    for d, c in by.items():
        assert C.check(C.with_density(doc2, d)) == []
        assert c["totals"]["identity_duplicates"] == 0
        for m in c["mapping"].values():
            assert all(h["variants"] <= C.DENSITIES[d] for h in m["hypotheses"])
    fam = {d: {k: m["family"] for k, m in c["mapping"].items()} for d, c in by.items()}
    assert fam["coarse"] == fam["dense"]
    assert by["dense"]["totals"]["variants"] > by["coarse"]["totals"]["variants"]


def test_a_ladder_without_a_density_is_refused(doc2):
    assert any("density" in e for e in C.check(doc2))
    with pytest.raises(C.CatalogueError):
        C.build(doc2)


def test_parents_are_the_full_hashes_of_batch_1_families(doc, doc2):
    b1 = {b.key: S.spec_hash(b.family) for b in C.build(doc)}
    built = {b.key: b for b in C.build(C.with_density(doc2, "coarse"))}
    parented = [f for f in doc2["families"] if f.get("parent")]
    assert parented
    for f in parented:
        assert built[f["key"]].family["parent_family"] == b1[f["parent"]]


def test_batch_2_reuses_batch_1_contracts_unchanged_and_adds_no_duplicates_across_batches(doc, doc2):
    for part in ("universes", "data"):
        for k, v in doc[part].items():
            assert doc2[part][k] == v
    for d in C.DENSITIES:
        c = N.census(C.with_density(N.merged(doc2), d))
        assert c["totals"]["families"] == 120
        assert c["economic_duplicates"] == [] and c["mirror_pairs"] == []
        assert c["totals"]["scientific_classes"] == 120


def test_batch_1_ids_are_unchanged_by_the_batch_2_machinery(cen):
    committed = json.loads((C.HERE / "batch_01.mapping.json").read_text())
    assert committed["mapping"] == cen["mapping"]


def test_committed_batch_2_outputs_are_current():
    for path, text in N.outputs(BATCH2).items():
        assert path.exists() and path.read_text(encoding="utf-8") == text, f"{path.name} is stale"


# ---------------------------------------------------------------- batch 3: the data path first

BATCH3 = C.HERE / "batch_03.yaml"


@pytest.fixture(scope="module")
def doc3():
    return C.load(BATCH3)


def test_batch_3_builds_at_both_densities_and_inherits_batches_1_and_2(doc3):
    assert [f["key"] for f in doc3["families"]] == [f"B3-F{i}" for i in range(121, 200)]
    for d in C.DENSITIES:
        assert C.check(C.with_density(doc3, d)) == []
    assert {f["parent"] for f in doc3["families"] if f.get("parent")} <= set(doc3["_parents"])
    assert any(p.startswith("B2-") for p in (f.get("parent") for f in doc3["families"]) if p)


def test_batch_3_needs_no_em_swaps_and_mostly_the_first_data_path(doc3):
    em = {u for u, x in doc3["universes"].items() if x["domain"] == "em_rates_daily"}
    hyps = [h for f in doc3["families"] for h in f["hypotheses"]]
    assert not any(h["universe"] in em for h in hyps)
    first = {"norgate_cumret", "h10_logfx", "calendar_only"}
    assert sum(set(h["data"]) <= first for h in hyps) >= 0.7 * len(hyps)


def test_no_duplicates_or_mirrors_across_batches_1_to_3(doc3):
    for d in C.DENSITIES:
        c = N.census(C.with_density(N.merged(doc3), d))
        assert c["totals"]["families"] == 199
        assert c["economic_duplicates"] == [] and c["mirror_pairs"] == []
        assert c["totals"]["identity_duplicates"] == 0


def test_committed_batch_3_outputs_are_current():
    for path, text in N.outputs(BATCH3).items():
        assert path.exists() and path.read_text(encoding="utf-8") == text, f"{path.name} is stale"


# ---------------------------------------------------------------- batch 4: coverage gaps

BATCH4 = C.HERE / "batch_04.yaml"


def test_batch_4_builds_and_has_no_duplicates_or_mirrors_across_batches_1_to_4():
    doc4 = C.load(BATCH4)
    assert [f["key"] for f in doc4["families"]] == [f"B4-F{i}" for i in range(200, 234)]
    for d in C.DENSITIES:
        assert C.check(C.with_density(doc4, d)) == []
        c = N.census(C.with_density(N.merged(doc4), d))
        assert c["totals"]["families"] == 233 and c["totals"]["scientific_classes"] == 233
        assert c["economic_duplicates"] == [] and c["mirror_pairs"] == []
    for path, text in N.outputs(BATCH4).items():
        assert path.exists() and path.read_text(encoding="utf-8") == text, f"{path.name} is stale"


def test_every_family_names_a_counterparty_and_a_kill_condition_of_substance():
    for b in (C.HERE / "batch_01.yaml", C.HERE / "batch_02.yaml", C.HERE / "batch_03.yaml", BATCH4):
        for f in C.load(b)["families"]:
            assert len(f["counterparty"].split()) >= 4, f["key"]
            assert len(f["kill_condition"].split()) >= 4, f["key"]


def test_the_self_review_names_ten_existing_families():
    import re
    text = (N.REPO / "docs" / "manhattan" / "families" / "README.md").read_text(encoding="utf-8")
    section = text.split("## Self-review")[1].split("\n## ")[0]
    keys = re.findall(r"^\| (B\d-F\d+) ", section, flags=re.M)
    assert len(keys) == 10
    known = {f["key"] for b in (1, 2, 3, 4) for f in C.load(C.HERE / f"batch_0{b}.yaml")["families"]}
    assert set(keys) <= known


# ---------------------------------------------------------------- the path to the million

@pytest.mark.slow_census          # 12 census builds per call, up to 1.49M executables (cap 200)
def test_the_readme_path_table_is_what_the_census_computes_and_names_the_self_reviewed_families():
    import re
    text = (N.REPO / "docs" / "manhattan" / "families" / "README.md").read_text(encoding="utf-8")
    block = text[text.index("<!-- path:begin"):text.index("<!-- path:end -->") + len("<!-- path:end -->")]
    assert block == N.path_markdown(), "README path table is stale: python -m manhattan.families.census --path"
    section = text.split("## Self-review")[1].split("\n## ")[0]
    assert tuple(re.findall(r"^\| (B\d-F\d+) ", section, flags=re.M)) == N.WEAK


@pytest.mark.slow_census          # 12 census builds per call, up to 1.49M executables (cap 200)
def test_path_numbers_are_consistent():
    rows = N.path_numbers()
    total = len(N.merged(C.load(N.LATEST))["families"])
    for (name, drop), r in rows.items():
        assert r["families"] == (total - len(N.WEAK) if drop else total)
        assert r["executables"] > r["variants"] > r["hypotheses"] > r["families"]
    assert rows[("coarse", False)]["variants"] < rows[("dense", False)]["variants"] <= rows[("cap 200", False)]["variants"]


# ---------------------------------------------------------------- 03-D18: no full-sample adjusted series

_FORBIDDEN = re.compile(r"back[- ]adjust|full[- ]sample|whole[- ]sample|continuous (front )?contract|"
                        r"ratio[- ]adjust|panama|detrend", re.I)


def test_no_data_contract_declares_a_full_sample_adjusted_series():
    """A series adjusted once over the whole sample (a back-adjusted continuous futures price, shares or weights
    estimated on all dates, revised GDP) puts later information into earlier values: look-ahead (03-D18). Every
    contract must be point-in-time; an 'adjusted' series must say how it stays point-in-time."""
    for b in (1, 2, 3, 4):
        doc = C.load(C.HERE / f"batch_0{b}.yaml")
        for did in doc["_own_data"]:
            src = doc["data"][did]
            text = " ".join([src.get("description", ""), src["availability"].get("reference", ""),
                             src["availability"].get("day_mapping", "")])
            # a negated mention ("never ... over the full sample", "no full-sample adjustment") is allowed
            bad = _FORBIDDEN.search(re.sub(r"\b(never|no|nothing)\b[^.;]{0,60}?full[- ]sample[^.;,]*", "", text,
                                           flags=re.I))
            assert bad is None, f"batch {b} data {did}: {bad.group(0)!r}"
            if re.search(r"adjust", text, re.I):
                assert re.search(r"point-in-time|as published|first release", text, re.I), f"{did}: adjusted how?"


def test_futures_drivers_use_point_in_time_cumulative_returns():
    for b in (3, 4):
        doc = C.load(C.HERE / f"batch_0{b}.yaml")
        assert "norgate_logpx" not in json.dumps(doc["families"])
    src = C.load(C.HERE / "batch_04.yaml")["data"]["norgate_cumret"]
    assert "point-in-time" in src["availability"]["reference"]


# ---------------------------------------------------------------- batch 5: wider techniques

def test_batch_5_builds_and_has_no_duplicates_or_mirrors_across_batches_1_to_5():
    doc5 = C.load(C.HERE / "batch_05.yaml")
    assert [f["key"] for f in doc5["families"]] == [f"B5-F{i}" for i in range(234, 250)]
    for d in C.DENSITIES:
        assert C.check(C.with_density(doc5, d)) == []
    c = N.census(C.with_density(N.merged(doc5), "dense"), None)
    assert c["totals"]["families"] == 249 and c["totals"]["scientific_classes"] == 249
    assert c["economic_duplicates"] == [] and c["mirror_pairs"] == []
    for path, text in N.outputs(C.HERE / "batch_05.yaml").items():
        assert path.exists() and path.read_text(encoding="utf-8") == text, f"{path.name} is stale"


def test_batch_6_builds_and_has_no_duplicates_or_mirrors_across_batches_1_to_6():
    doc6 = C.load(C.HERE / "batch_06.yaml")
    assert [f["key"] for f in doc6["families"]] == [f"B6-F{i}" for i in range(250, 260)]
    for d in C.DENSITIES:
        assert C.check(C.with_density(doc6, d)) == []
    c = N.census(C.with_density(N.merged(doc6), "dense"), None)
    assert c["totals"]["families"] == 259 and c["totals"]["scientific_classes"] == 259
    assert c["economic_duplicates"] == [] and c["mirror_pairs"] == []
    for path, text in N.outputs(C.HERE / "batch_06.yaml").items():
        assert path.exists() and path.read_text(encoding="utf-8") == text, f"{path.name} is stale"


def test_batch_7_builds_and_has_no_duplicates_or_mirrors_across_batches_1_to_7():
    """The back-fill (02-D20): 30 families; no duplicate, mirror, near-alias (NA/1) or core-factor replica (CF/1)."""
    from manhattan.families import distinct as D
    doc7 = C.load(C.HERE / "batch_07.yaml")
    assert [f["key"] for f in doc7["families"]] == [f"B7-F{i}" for i in range(260, 290)]
    for d in C.DENSITIES:
        assert C.check(C.with_density(doc7, d)) == []
    full = C.with_density(N.merged(doc7), "dense")
    c = N.census(full, None)
    assert c["totals"]["families"] == 289 and c["totals"]["scientific_classes"] == 289
    assert c["economic_duplicates"] == [] and c["mirror_pairs"] == []
    assert D.cf1_flags(full) == []
    assert not [p for p in D.na1_pairs(full) if "B7-" in p["a"] + p["b"] and not p.get("exempt")]
    for path, text in N.outputs(C.HERE / "batch_07.yaml").items():
        assert path.exists() and path.read_text(encoding="utf-8") == text, f"{path.name} is stale"


def test_batch_8_passes_cf1_and_na1_and_reversal_stays_below_the_trend_threshold():
    """02-D25: R1-R7 as batch 8. No duplicate, mirror, NA/1 pair or CF/1 replica; R4's 5-row return is strictly
    below CF/1's 21-session trend threshold, while a 21-row own return would be flagged; R3 reads ES returns."""
    from manhattan.families import distinct as D
    doc8 = C.load(C.HERE / "batch_08.yaml")
    assert [f["key"] for f in doc8["families"]] == [f"B8-F{i}" for i in range(290, 298)]
    for d in C.DENSITIES:
        assert C.check(C.with_density(doc8, d)) == []
    full = C.with_density(N.merged(doc8), "dense")
    c = N.census(full, None)
    assert c["totals"]["families"] == 297 and c["economic_duplicates"] == [] and c["mirror_pairs"] == []
    assert D.cf1_flags(full) == [] and not [p for p in D.na1_pairs(full) if not p.get("exempt")]
    assert not [p for p in D.na1_pairs(full) if "B8-" in p["a"] + p["b"]]
    rev = next(f for f in doc8["families"] if f["key"] == "B8-F293")
    assert all(next(iter(h["signal"]["series"].values())).split(":")[1] == "ret5" for h in rev["hypotheses"])
    assert 5 < D.TREND_MIN_LOOKBACK
    ret21 = {"signal": {"kind": "series_xs", "transform": "level",
                        "series": {"CL": "norgate_cumret:ret21:CL", "HG": "norgate_cumret:ret21:HG"}}}
    assert D.cf1_class(ret21, "commodities_daily") == "trend"
    cos = next(f for f in doc8["families"] if f["key"] == "B8-F292")
    assert all("coskew252" in next(iter(h["signal"]["series"].values())) for h in cos["hypotheses"])
    for path, text in N.outputs(C.HERE / "batch_08.yaml").items():
        assert path.exists() and path.read_text(encoding="utf-8") == text, f"{path.name} is stale"
