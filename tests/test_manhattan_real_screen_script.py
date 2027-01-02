"""scripts/manhattan_real_screen.py: real mode refuses at preflight while the owner switch is off (no work done).
The full rehearsal is run by hand (REAL_DATA.md section 6.1); it takes minutes and is not part of the suite."""
from __future__ import annotations

import importlib.util
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]


def _mod():
    spec = importlib.util.spec_from_file_location("real_screen", ROOT / "scripts" / "manhattan_real_screen.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_real_mode_refuses_while_the_switch_is_off(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENBLAS_NUM_THREADS", "1")
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    m = _mod()
    with pytest.raises(SystemExit, match="owner switch is off"):
        m.main(["--root", str(tmp_path / "r"), "--target", "100", "--workers", "1"])
    assert not (tmp_path / "r" / "store").exists() and not (tmp_path / "r" / "snapshot").exists()  # nothing done


def test_preflight_refuses_a_root_inside_the_repository_and_github_actions(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENBLAS_NUM_THREADS", "1")
    m = _mod()
    with pytest.raises(SystemExit, match="inside the repository"):
        m.main(["--rehearsal", "--root", str(ROOT / "results" / "x_rehearsal"), "--target", "100"])
    assert not (ROOT / "results" / "x_rehearsal").exists()                 # not even created
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    with pytest.raises(SystemExit, match="GitHub Actions"):
        m.main(["--rehearsal", "--root", str(tmp_path / "r2"), "--target", "100"])


def test_real_mode_plans_from_the_instrument_file_and_reads_both_folders_into_one_panel(tmp_path, monkeypatch):
    """03-D22 on synthetic vendor layouts: roots and domains come from a draft-format instrument file, the two
    export folders and the separate metadata file are ingested into one store and one panel, contracts come from
    the metadata, and only the panel's domains are registered. The owner switch is turned on in this process only
    (monkeypatch), as Ethan's commit would; the whole command still refuses while it is off (test above)."""
    import json
    import types
    from manhattan.hte import realdata
    from manhattan.marketdata import fixture_panels as FP
    from manhattan.marketdata import reference as REF
    monkeypatch.setenv("OPENBLAS_NUM_THREADS", "1")
    # the script refuses inside GitHub Actions (licensed data never reaches public runners), correctly; this test
    # plays Ethan's machine, so it clears the CI marker the checks read (realdata, preflight)
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    m = _mod()
    snaps = FP.split_norgate_snapshots(tmp_path / "norgate", {"futures": ["QA", "QB"], "financials": ["QR"]})
    extra = [{"kind": "future", "root": "QX", "hte_domain": "commodity", "exchange": "SYNX", "currency": "USD",
              "exchange_tz": "America/Chicago", "session_close": "13:30", "tick": 0.01, "multiplier": 1000},
             {"kind": "future", "root": "QE", "hte_domain": "equity (not an HTE domain yet)"},
             {"kind": "future", "root": "QM", "hte_domain": "rates", "tick": None}, *FP.SPOT_RECORDS,
             {"id": "SPR_QA_M1M2", "kind": "spread", "legs": ["FUT_QA:front", "FUT_QA:second"],
              "hte_domain": "commodity"},
             {"id": "SPR_QA_QR", "kind": "spread", "legs": ["FUT_QA:front", "FUT_QR:front"],
              "hte_domain": "commodity"}]
    inst = FP.draft_instrument_file(tmp_path / "reviewed.json", {"QA": "commodity", "QB": "commodity", "QR": "rates"},
                                    extra)
    root = tmp_path / "screen"
    root.mkdir()
    auth = {"approval_ref": "synthetic test", "publication_delay_minutes": 960,
            "publication_delay_reference": "synthetic test", "instrument_file_sha256": REF.sha256(inst),
            "host": "imac", "store_root": str(root / "store"), "workspace_root": str(root / "workspace")}
    (tmp_path / "auth.json").write_text(json.dumps(auth))
    a = types.SimpleNamespace(root=root, rehearsal=False, snapshot=[str(snaps["futures"]), str(snaps["financials"])],
                              retrieved=[FP.RETRIEVED.isoformat()] * 2, metadata=[str(snaps["metadata"])],
                              instruments=str(inst), authorization=str(tmp_path / "auth.json"), delay_minutes=960,
                              delay_reference="synthetic test", owner_approval="synthetic test", target=300,
                              bundles=None, spot=None, h10_delay_minutes=m.H10_DELAY_MINUTES,
                              cbrt_delay_minutes=m.CBRT_DELAY_MINUTES, spot_delay_reference="synthetic test")
    assert any("--bundles" in p for p in m.real_inputs_problems(a))      # real mode needs the frozen families
    bdir = tmp_path / "bundles"
    bdir.mkdir()
    (bdir / "bundles.json").write_text("[]")
    (bdir / "manifest.json").write_text("{}")
    a.bundles = str(bdir)
    assert m.real_inputs_problems(a) == []
    bad = types.SimpleNamespace(**{**vars(a), "retrieved": a.retrieved[:1], "metadata": None})
    probs = m.real_inputs_problems(bad)
    assert any("one --retrieved" in p for p in probs) and any("never guessed" in p for p in probs)
    (tmp_path / "auth_other.json").write_text(json.dumps({**auth, "instrument_file_sha256": "0" * 64}))
    other = types.SimpleNamespace(**{**vars(a), "authorization": str(tmp_path / "auth_other.json")})
    assert any("SHA-256" in p for p in m.real_inputs_problems(other))

    from manhattan import roles
    from manhattan.marketdata import spot_capture as SC
    from datetime import date
    SC.capture(tmp_path / "spot", REF.spot_plan(inst), date(2009, 12, 1), date(2019, 12, 31),
               fetch=FP.synthetic_spot_fetch(absent={date(2015, 1, 1)}), fence=roles.Fence(date(2019, 12, 31), {}, False))
    a.spot = str(tmp_path / "spot")
    rep = m.Report(root, "real")
    ing = m.snapshot_and_ingest(a, rep)
    spot = rep.data["steps"]["3b_spot"]
    assert (spot["pairs"], spot["h10_series"], spot["cbrt_currencies"]) == (3, 2, 1)
    assert list(spot["left_out"]) == ["FX_SYNUSDPLN"] and len(spot["datasets"]) == 2
    plan = rep.data["steps"]["2_plan"]
    assert plan["domains"] == {"commodity": 2, "rates": 1}
    assert set(plan["left_out"]) == {"QX", "QE", "QM", "SPR_QA_QR"} and "in no snapshot" in plan["left_out"]["QX"]
    assert "different panel domains" in plan["left_out"]["SPR_QA_QR"] and plan["spreads"] == {"commodity": ["QA_M1M2"]}
    assert plan["markets_by_snapshot"] == {str(snaps["futures"]): ["QA", "QB"], str(snaps["financials"]): ["QR"]}
    assert len(rep.data["steps"]["3_ingest"]["datasets"]) == 2
    assert {c.instrument_id for c in ing["contracts"].values()} == {"REF_QA", "REF_QB", "REF_QR"}

    monkeypatch.setattr(realdata, "REAL_DATA_ENABLED", True)
    panel = m.build_panel(a, rep, ing)
    assert set(panel.domains()) == {"commodity", "rates", "fx"}
    assert [x.root for x in panel.meta["fx"]] == ["FX_SYNEURUSD", "FX_SYNUSDJPY", "FX_SYNUSDTRY"]
    assert [x.root for x in panel.meta["commodity"]] == ["QA", "QB", "QA_M1M2"]
    assert panel.meta["commodity"][2].asset_class == "spread"
    assert panel.timing["fx"].feature_shift >= 5                # H.10's weekly publication: known days later
    assert rep.data["steps"]["4_panel"]["data_class"] == "vendor_historical_reconstructed"
    assert rep.data["steps"]["4_panel"]["cost_template_roots"] == ["FX_SYNEURUSD", "FX_SYNUSDJPY", "FX_SYNUSDTRY",
                                                                   "QA", "QA_M1M2", "QB", "QR"]
    _write_bundles(bdir, {"commodity": ["QA", "QB", "QA_M1M2"], "rates": ["QR"],
                          "fx": ["FX_SYNEURUSD", "FX_SYNUSDJPY", "FX_SYNUSDTRY"]})
    m.register(a, rep)
    step = rep.data["steps"]["5_register"]
    assert step["domains"] == ["commodity", "fx", "rates"] and step["candidates"] > 0
    assert step["workload"] == "frozen families (--bundles)" and len(step["bundles_sha256"]) == 64


def _write_bundles(d, layout, templates=None, modules=()):
    """Bundles in the converter's format (chat 02's ``hte_bundles.write``) from HTE's own templates."""
    import json
    from manhattan.hte import workload as WL
    bundles, _ = WL.build(300, domains=tuple(layout))
    if templates:
        bundles = [type(b)(b.family, b.hypothesis, {**b.spec, "template": templates}) for b in bundles]
    (d / "bundles.json").write_text(json.dumps([{"family": b.family, "hypothesis": b.hypothesis, "spec": b.spec}
                                                for b in bundles]))
    (d / "manifest.json").write_text(json.dumps({"layout": layout, "template_modules": list(modules)}))


def test_bundles_are_refused_for_another_layout_or_an_unregistered_template(tmp_path):
    import types
    import pytest
    m = _mod()
    panel = types.SimpleNamespace(meta={"commodity": [types.SimpleNamespace(root="QA"), types.SimpleNamespace(root="QB")]})
    _write_bundles(tmp_path, {"commodity": ["QB", "QA"]})
    with pytest.raises(SystemExit, match="converted for layout"):
        m.read_bundles(tmp_path, panel)                       # same roots, other column order: refused
    (tmp_path / "manifest.json").write_text('{"template_modules": []}')
    with pytest.raises(SystemExit, match="no 'layout'"):
        m.read_bundles(tmp_path, panel)
    _write_bundles(tmp_path, {"commodity": ["QA", "QB"]}, templates="fam_window_not_imported")
    with pytest.raises(SystemExit, match="not registered"):
        m.read_bundles(tmp_path, panel)
    _write_bundles(tmp_path, {"commodity": ["QA", "QB"]})
    bundles, h = m.read_bundles(tmp_path, panel)
    assert bundles and set(h) == {"bundles_sha256", "manifest_sha256"}


def test_metadata_files_merge_and_conflicts_are_refused(tmp_path):
    import pytest
    m = _mod()
    h = "market,norgate_symbol,contract,as_of,first_quoted_date,last_quoted_date,first_notice_date\n"
    a = tmp_path / "a.csv"
    b = tmp_path / "b.csv"
    a.write_text(h + "QA,QA,QA-2019H,2026-11-19,2018-01-02,2019-03-15,\n")
    b.write_text(h + "QR,QR,QR-2019H,2026-12-21,2018-01-02,2019-03-08,\nQA,QA,QA-2019H,2026-11-19,2018-01-02,2019-03-15,\n")
    out = m.merged_metadata([a, b], tmp_path / "merged.csv")
    assert out.read_text().count("\n") == 3                      # header + two distinct contracts
    assert m.merged_metadata([a], tmp_path / "x.csv") == a
    b.write_text(h + "QA,QA,QA-2019H,2026-11-19,2018-01-02,2019-03-14,\n")
    with pytest.raises(SystemExit, match="differs"):
        m.merged_metadata([a, b], tmp_path / "merged.csv")


def test_rehearsal_attaches_synthetic_declared_arrays_and_checks_activity(tmp_path):
    import json
    import pickle
    import types
    from manhattan.hte import features as F
    from manhattan.hte import vendor_panel as VP
    from manhattan.marketdata import fixture_panels as FP
    from datetime import date
    m = _mod()
    fs = FP.fixture_store(tmp_path / "store", ("XA", "XB"), first_year=2017, last_year=2020)
    spec = VP.VendorPanelSpec(fs.source_id, (VP.DomainSpec("commodity", ("SYN_XA", "SYN_XB")),), date(2018, 1, 2),
                              date(2019, 12, 31), fixture_seed=0)
    panel = VP.build(fs.vintages, spec, contracts=fs.contracts, fence=FP.FENCE)
    root = tmp_path / "root"
    root.mkdir()
    (root / "panel.pkl").write_bytes(pickle.dumps(panel))
    bdir = tmp_path / "b"
    bdir.mkdir()
    names = ["cot_disagg:mm:CL", "event:cb_decisions:policy_rate:rate@country=AU"]
    (bdir / "manifest.json").write_text(json.dumps({"declared_names": names, "needs_activity": True}))
    a = types.SimpleNamespace(root=root, bundles=str(bdir), rehearsal=True)
    rep = m.Report(root, "rehearsal")
    m.attach_declared(a, rep)
    p2 = m.load_panel(root)                                     # re-hashed and re-verified
    assert set(p2.declared_names()) == set(names) and p2.data_hash != panel.data_hash
    assert set(p2.declared(names[1])) == {"value", "age_days", "rows_since", "rows_to_next", "rows_since_known",
                                          "value_known"}
    assert set(p2.declared(names[0])) == {"value", "age_days", "period"}
    assert rep.data["steps"]["4b_declared"]["activity_domains"] == ["commodity"]
    m.attach_declared(a, rep)                                   # idempotent on a rerun
    c = F.FeatureCache(p2)
    mk = p2.market("commodity")
    want = mk["volume"] * mk["known_level"] * np.array([x.multiplier for x in p2.meta["commodity"]])[None, :]
    assert np.allclose(c.get("commodity", "dollar_volume"), want, equal_nan=True)
    real = types.SimpleNamespace(root=root, bundles=str(bdir), rehearsal=False)
    (root / "panel.pkl").write_bytes(pickle.dumps(panel))
    with pytest.raises(SystemExit, match="real mode"):
        m.attach_declared(real, rep)
