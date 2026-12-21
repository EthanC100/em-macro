"""scripts/manhattan_real_screen.py: real mode refuses at preflight while the owner switch is off (no work done).
The full rehearsal is run by hand (REAL_DATA.md section 6.1); it takes minutes and is not part of the suite."""
from __future__ import annotations

import importlib.util
from pathlib import Path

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
    m = _mod()
    snaps = FP.split_norgate_snapshots(tmp_path / "norgate", {"futures": ["QA", "QB"], "financials": ["QR"]})
    extra = [{"kind": "future", "root": "QX", "hte_domain": "commodity", "exchange": "SYNX", "currency": "USD",
              "exchange_tz": "America/Chicago", "session_close": "13:30", "tick": 0.01, "multiplier": 1000},
             {"kind": "future", "root": "QE", "hte_domain": "equity (not an HTE domain yet)"},
             {"kind": "future", "root": "QM", "hte_domain": "rates", "tick": None}]
    inst = FP.draft_instrument_file(tmp_path / "reviewed.json", {"QA": "commodity", "QB": "commodity", "QR": "rates"},
                                    extra)
    root = tmp_path / "screen"
    root.mkdir()
    auth = {"approval_ref": "synthetic test", "publication_delay_minutes": 960,
            "publication_delay_reference": "synthetic test", "instrument_file_sha256": REF.sha256(inst),
            "host": "imac", "store_root": str(root / "store"), "workspace_root": str(root / "workspace")}
    (tmp_path / "auth.json").write_text(json.dumps(auth))
    a = types.SimpleNamespace(root=root, rehearsal=False, snapshot=[str(snaps["futures"]), str(snaps["financials"])],
                              retrieved=[FP.RETRIEVED.isoformat()] * 2, metadata=str(snaps["metadata"]),
                              instruments=str(inst), authorization=str(tmp_path / "auth.json"), delay_minutes=960,
                              delay_reference="synthetic test", owner_approval="synthetic test", target=300)
    assert m.real_inputs_problems(a) == []
    bad = types.SimpleNamespace(**{**vars(a), "retrieved": a.retrieved[:1], "metadata": None})
    probs = m.real_inputs_problems(bad)
    assert any("one --retrieved" in p for p in probs) and any("never guessed" in p for p in probs)
    (tmp_path / "auth_other.json").write_text(json.dumps({**auth, "instrument_file_sha256": "0" * 64}))
    other = types.SimpleNamespace(**{**vars(a), "authorization": str(tmp_path / "auth_other.json")})
    assert any("SHA-256" in p for p in m.real_inputs_problems(other))

    rep = m.Report(root, "real")
    ing = m.snapshot_and_ingest(a, rep)
    plan = rep.data["steps"]["2_plan"]
    assert plan["domains"] == {"commodity": 2, "rates": 1}
    assert set(plan["left_out"]) == {"QX", "QE", "QM"} and "in no snapshot" in plan["left_out"]["QX"]
    assert plan["markets_by_snapshot"] == {str(snaps["futures"]): ["QA", "QB"], str(snaps["financials"]): ["QR"]}
    assert len(rep.data["steps"]["3_ingest"]["datasets"]) == 2
    assert {c.instrument_id for c in ing["contracts"].values()} == {"REF_QA", "REF_QB", "REF_QR"}

    monkeypatch.setattr(realdata, "REAL_DATA_ENABLED", True)
    panel = m.build_panel(a, rep, ing)
    assert set(panel.domains()) == {"commodity", "rates"}
    assert rep.data["steps"]["4_panel"]["data_class"] == "vendor_historical_reconstructed"
    assert rep.data["steps"]["4_panel"]["cost_template_roots"] == ["QA", "QB", "QR"]
    m.register(a, rep)
    assert rep.data["steps"]["5_register"]["domains"] == ["commodity", "rates"]
    assert rep.data["steps"]["5_register"]["candidates"] > 0
