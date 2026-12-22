"""Simulation pre-registration v3 (draft): route A's development runs and the campaign scenarios D12 and D13
(``manhattan/sim/pipeline_v3.py``), and the runner's version 3 route."""
from __future__ import annotations

import json

import numpy as np
import pytest

from manhattan.sim import collect, pipeline_v3 as p3, run, seeds, world
from manhattan.stats.schedule import gamma


def test_simultaneous_enrolments_share_gamma_equally():
    g = p3.equal_split_gammas(np.array([0, 0, 0, 5, 9, 9]), 300)
    full = gamma(np.arange(1, 7), 300)
    assert g[:3] == pytest.approx([full[:3].mean()] * 3) and g[3] == pytest.approx(full[3])
    assert g[4:] == pytest.approx([full[4:].mean()] * 2)
    assert g.sum() == pytest.approx(full.sum())                        # the same total: validity is unchanged
    assert p3.equal_split_gammas(np.zeros(300, int), 300) == pytest.approx(np.full(300, 0.9 / 300))


def test_route_a_runs_version_1_worlds_without_the_spa():
    sha = seeds.prereg_hash()
    r = p3.run_replication("D01", "STD", 0, sha=sha)
    v1 = run.load_reps("D01", "STD", seeds.DEVELOPMENT, run.OUT, run.code_hash("STD"), "v1")[0]
    assert v1["rep"] == 0
    assert r["n_families"] == v1["n_families"] and r["n_reserve_null"] == v1["n_reserve_null"]      # the same worlds
    assert not [k for k in r if k.startswith(p3.DROP_PREFIXES)]                # nothing derived from the SPA or (i)
    assert "m2_all_y10" in r and "m2_ii_y10" in r and "m1_ii_b40" in r and "m5_20_num" in r
    assert r["fwd_enrolled_all"] == r["n_families"] and r["route"] == "A" and r["enrolment_gamma"] == "equal-split"


def test_d13_enrols_300_at_once_on_production_schedule():
    r = p3.run_replication("D13null", "CAMP1", 0, sha=seeds.prereg_hash())
    assert r["n_families"] == 300 and r["fwd_enrolled_all"] == 300 and r["n_reserve_null"] == 300
    assert p3.e_all_n_f("CAMP1", p3.SIZES["CAMP1"]) == 300 and p3.e_all_n_f("STD", world.SIZES["STD"]) == 576
    assert world.freeze_days(p3.SIZES["CAMP"].B).tolist() == [0, 840, 1680]


def test_d12_is_route_b_and_computes_candidate_i(monkeypatch):
    monkeypatch.setitem(p3.SIZES, "CAMP", world.Size("CAMP", 3, 3, 3, 2, 6, 4, 300))      # 9 families, for speed
    r = p3.run_replication("D12", "CAMP", 0, sha=seeds.prereg_hash())
    assert r["route"] == "B" and r["n_families"] == 9
    assert "m3_p0.05_num" in r and "m1_i_b3" in r and "m2_i_y10" in r and "m2_all_y10" in r


def test_the_plan_and_the_code_identity():
    plan = p3.plan()
    assert len(plan) == 20 and plan[-2:] == [("D13", "CAMP1"), ("D13null", "CAMP1")]
    assert ("D12", "CAMP") not in plan and all(z in ("STD", "LONG", "CAMP1") for _, z in plan)
    assert run.development_plan("v3") == plan and run.route("D01", "STD", "v3") == "v3"
    assert set(run.CODE_FILES) < set(run.CODE_FILES_V3) and "manhattan/sim/pipeline_v3.py" in run.CODE_FILES_V3
    assert run.code_hash("STD", version="v1") == "da641c096d17bbf4"               # version 1's identity is untouched
    assert run.replications("D13", "CAMP1") == 2000 and run.replications("D01", "HB") == 400
    p = collect.plan(run.OUT, "v3", sizes=("STD", "LONG", "CAMP1"))
    assert len(p["include"]) == 20 and p["left_out"] == 0


def test_the_runner_refuses_route_a_until_adopted(tmp_path):
    assert not p3.adopted()                                     # the draft is not adopted in this repository
    with pytest.raises(SystemExit, match="not adopted"):
        run.run_scenario("D13", "CAMP1", 2000, prereg_version="v3", out=tmp_path, quiet=True)
    with pytest.raises(SystemExit, match="not a run"):
        run.run_scenario("D13", "STD", 1, label="test", prereg_version="v3", out=tmp_path, quiet=True)
    recs = run.run_scenario("D13null", "CAMP1", 1, label="test", prereg_version="v3", out=tmp_path, quiet=True)
    assert len(recs) == 1 and recs[0]["code"] == run.code_hash("CAMP1", version="v3")
    assert (tmp_path / "v3/reps/D13null_CAMP1_b0.jsonl").exists()
    assert collect.find_pieces(tmp_path) == [tmp_path]


def test_adoption_needs_every_guarded_file_in_a_verifying_record(tmp_path):
    """Route A review F3: the record covers the two texts and every fence, verdict and code file of the v3 routes."""
    from manhattan.sim import v3_guard
    assert not p3.adopted(tmp_path) and set(p3.FILES) <= set(v3_guard.GUARDED)
    for rel in v3_guard.GUARDED:
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_text(f"content of {rel}\n")
    texts_only = "".join(l for l in v3_guard.record_text(tmp_path).splitlines(True) if l.split()[1] in p3.FILES)
    (tmp_path / p3.RECORD).write_text(texts_only)
    assert not p3.adopted(tmp_path)                                    # the two texts alone no longer adopt
    (tmp_path / p3.RECORD).write_text(v3_guard.record_text(tmp_path))
    assert p3.adopted(tmp_path) and v3_guard.problems(tmp_path) == []
    for rel in (p3.FILES[0], "manhattan/sim/report_heldout.py", "manhattan/sim/runlog.py", "manhattan/sim/criteria.py"):
        old = (tmp_path / rel).read_text()
        (tmp_path / rel).write_text("edited\n")                       # a verdict or fence file edited after adoption
        assert not p3.adopted(tmp_path), rel
        (tmp_path / rel).write_text(old)
    assert p3.adopted(tmp_path)


def test_the_route_a_report_reads_v3_records(tmp_path):
    from manhattan.sim import report_v3
    for sid, z in (("D13null", "CAMP1"), ("D04", "STD")):
        run.run_scenario(sid, z, 2, label="test", prereg_version="v3", out=tmp_path, quiet=True)
    text, summary = report_v3.build(tmp_path)          # route A review F6: test records before adoption never count
    assert summary["runs"] == {} and len(summary["deviations"]) == 2 and "does not verify" in text
    monkeypatch_adopt = pytest.MonkeyPatch()
    monkeypatch_adopt.setattr(p3, "adopted", lambda root=None: True)
    try:
        for sid, z in (("D13null", "CAMP1"), ("D04", "STD")):
            run.run_scenario(sid, z, 2, label="pilot", prereg_version="v3", out=tmp_path / "a", quiet=True)
    finally:
        monkeypatch_adopt.undo()
    text, summary = report_v3.build(tmp_path / "a")
    assert "### D13null at CAMP1 (2 of 2000 replications)" in text and "### D04 at STD (2 of 2000 replications)" in text
    assert "**Incomplete" in text and "does not verify" in text and summary["failures"] == []
    assert summary["all_required_pass"] is False
    rows = {r["what"]: r for r in summary["runs"]["D13null_CAMP1"]["rows"]}
    assert rows["forward FDR, enrolment E-ALL (equal γ split), year 10"]["required"] is True
    assert rows["forward FDR, enrolment E-ALL (equal γ split), year 10"]["verdict"].startswith("pilot")
    assert report_v3.v2_required("D01", "STD") and report_v3.v2_required("D13", "CAMP1")
    assert not any(r["required"] for r in summary["runs"]["D04_STD"]["rows"] if "candidate (ii)" in r["what"])


# ------------------------------------------------------------------ route B

SMALL = world.Size("STD", 4, 2, 2, 2, 6, 6, 12)


def test_route_b_plan_and_identity():
    plan = p3.plan_b()
    assert len(plan) == 28 and ("D11", "STD") in plan and ("D07ah", "STD") in plan and plan[-1] == ("D12", "CAMP")
    assert run.development_plan("v3b") == plan and run.route("D07ah", "STD", "v3b") == "v3b"
    assert "manhattan/stats/spa_prewhiten.py" in run.CODE_FILES_V3B and set(run.CODE_FILES_V2) < set(run.CODE_FILES_V3B)
    assert run.replications("D07ah", "STD") == 400 and run.replications("D12", "CAMP") == 2000
    p = collect.plan(run.OUT, "v3b", sizes=("STD", "LONG", "CAMP"))
    assert len(p["include"]) > 28 and p["left_out"] == 0


def test_route_b_replications(monkeypatch):
    monkeypatch.setitem(world.SIZES, "STD", SMALL)
    monkeypatch.setitem(p3.SIZES, "CAMP", world.Size("CAMP", 3, 3, 3, 2, 6, 4, 300))
    sha = seeds.prereg_hash()
    a = p3.run_replication_b("D07a", "STD", 0, sha=sha)
    assert a["route"] == "B" and "m3_p0.05_num" in a and "m4_i" in a and 0 <= a["mean_phi"] < 0.95
    d11 = p3.run_replication_b("D11", "STD", 0, sha=sha)
    assert "pw_p0.05_num" in d11 and "oracle_p0.05_num" in d11 and d11["pw_p0.05_num"] == d11["m3_p0.05_num"]
    twin = p3.run_replication_b("D07ah", "STD", 0, sha=sha)
    assert twin["kind"] == "spa_only" and "pw_p0.001_num" in twin and twin["mean_phi"] > 0
    d12 = p3.run_replication_b("D12", "CAMP", 0, sha=sha)
    assert "m2_all_y10" in d12 and "m1_i_b3" in d12 and d12["n_families"] == 9


def test_the_route_b_report(tmp_path, monkeypatch):
    from manhattan.sim import report_v3
    monkeypatch.setitem(world.SIZES, "STD", SMALL)
    monkeypatch.setitem(p3.SIZES, "CAMP", world.Size("CAMP", 3, 3, 3, 2, 6, 4, 300))
    monkeypatch.setattr(p3, "adopted", lambda root=None: True)     # records made after adoption, as a pilot
    for sid, z in (("D07ah", "STD"), ("D12", "CAMP")):
        run.run_scenario(sid, z, 2, label="pilot", prereg_version="v3b", out=tmp_path, quiet=True)
    text, summary = report_v3.build_b(tmp_path)
    assert "### D07ah at STD (2 of 400 replications)" in text and "### D12 at CAMP (2 of 2000 replications)" in text
    assert "prewhitened hedge-aware test (v4.0 C6): SPA size at 0.05" in text and summary["failures"] == []
    d12 = {r["what"]: r for r in summary["runs"]["D12_CAMP"]["rows"]}
    assert d12["SPA size at 0.05 (prewhitened)"]["required"] and d12["screening FDR, candidate (i), batch 3"]["required"]
    assert not d12["forward FDR, enrolment by E-ALL (comparison arm), year 10"]["required"]
