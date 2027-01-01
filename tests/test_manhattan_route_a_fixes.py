"""Chat 01's fixes of chat 04's route A review (docs/manhattan/ROUTE_A_REVIEW.md): each fix checked for its own reason,
beside chat 04's tests (tests/test_manhattan_route_a_review.py), which check only that a run is refused."""
from __future__ import annotations

import json
import subprocess

import pytest

from manhattan.sim import pipeline_v3, report_heldout, report_v3, run, runlog, seeds, v3_guard, world
from manhattan.sim.metrics import Row


class _Ran(RuntimeError):
    pass


@pytest.fixture
def gate(monkeypatch, tmp_path):
    """After adoption, on a tagged clean checkout; no replication and no held-out draw is ever computed."""
    from manhattan.sim import heldout_params
    monkeypatch.setattr(runlog, "git_state", lambda root=None: {"commit": "0" * 40, "dirty": False,
                                                                "tags": [f"manhattan-sim-confirm-{k}" for k in (1, 2, 3)]})
    monkeypatch.setattr(pipeline_v3, "adopted", lambda root=None: True)
    monkeypatch.setattr(heldout_params, "heldout_set", lambda *a, **k: {s: {} for s in world.HELD_OUT + ("H12",)})
    monkeypatch.setattr(run, "_one", lambda *a, **k: (_ for _ in ()).throw(_Ran("ran")))
    return dict(out=tmp_path / "out", log=tmp_path / "runs.jsonl", quiet=True)


def _why(gate, **kw):
    try:
        run.run_scenario(**gate, **kw)
    except SystemExit as e:
        return str(e)
    except _Ran:
        return "ran"
    return "ran"


# ------------------------------------------------------------------ F1: each set runs its own route only

def test_f1_sets_are_bound_to_their_routes(gate, monkeypatch):
    monkeypatch.setattr(v3_guard, "not_at_head", lambda root=None: [])
    assert run.SET_ROUTES == {1: "v3", 2: "v3b"}
    assert "refused" in _why(gate, scenario="H01", size="STD", reps=2000, confirm=1, prereg_version="v2")  # B1
    assert "runs only pre-registration v3b" in _why(gate, scenario="H01", size="STD", reps=2000, confirm=2,
                                                    prereg_version="v3")
    assert "serves no component" in _why(gate, scenario="H01", size="STD", reps=2000, confirm=3, prereg_version="v3")
    assert _why(gate, scenario="H01", size="STD", reps=2000, confirm=1, prereg_version="v3") == "ran"


def test_f1_the_command_line_needs_an_explicit_prereg_with_confirm():
    with pytest.raises(SystemExit) as e:
        run.main(["--scenario", "H01", "--size", "STD", "--reps", "2000", "--confirm", "1"])
    assert e.value.code == 2


# ------------------------------------------------------------------ F2 and F6: counts, labels, adoption state

def test_f2_no_run_goes_beyond_its_count_but_labelled_tests_may(gate):
    why = _why(gate, scenario="D13null", size="CAMP1", reps=2001, prereg_version="v3")
    assert "more than the pre-registered 2000" in why
    assert _why(gate, scenario="D13null", size="CAMP1", reps=100_001, first=100_000, prereg_version="v3",
                label="test") == "ran"


def test_f2_f6_reports_count_only_adopted_non_test_records_within_the_count(tmp_path, monkeypatch):
    path = run.reps_path("D13null", "CAMP1", seeds.DEVELOPMENT, tmp_path, "v3")
    path.parent.mkdir(parents=True)
    code = run.code_hash("CAMP1", version="v3")
    recs = [{"rep": 0, "code": code, "label": "full", "adopted": True},
            {"rep": 1, "code": code, "label": "test", "adopted": True},
            {"rep": 2, "code": code, "label": "full", "adopted": False},
            {"rep": 2000, "code": code, "label": "full", "adopted": True}]
    path.write_text("".join(json.dumps(r) + "\n" for r in recs))
    dev: list = []
    kept = report_v3.counted(run.load_reps("D13null", "CAMP1", seeds.DEVELOPMENT, tmp_path, code, "v3"), 2000, dev, "x")
    assert [r["rep"] for r in kept] == [0] and dev and "3 records not counted" in dev[0]


# ------------------------------------------------------------------ F3: the adoption record guards the fence and the verdicts

def test_f3_every_v3_code_file_and_the_fence_and_verdict_files_are_guarded():
    g = set(v3_guard.GUARDED)
    for files in (run.CODE_FILES_V3, run.CODE_FILES_V3B, run.CODE_FILES_HELDOUT_A, run.CODE_FILES_HELDOUT_B):
        assert set(files) <= g
    for f in ("manhattan/sim/run.py", "manhattan/sim/runlog.py", "manhattan/sim/seeds.py", "manhattan/sim/criteria.py",
              "manhattan/sim/metrics.py", "manhattan/sim/report_v3.py", "manhattan/sim/report_heldout.py",
              "manhattan/screen/stages.py", "docs/manhattan/SIM_PREREG_v3.md", "docs/manhattan/PROTOCOL_v4.0.md"):
        assert f in g
    assert not v3_guard.adopted()                       # nothing is adopted on this branch


# ------------------------------------------------------------------ F4: "confirmed" is a boolean with a strict rule

def test_f4_confirmed_needs_every_required_row_pass_and_every_run_at_count():
    ok = {"forward test, E-ALL": {"pass": 30}}
    assert report_heldout.confirmed(ok, True, True) == {"forward test, E-ALL": True}
    assert report_heldout.confirmed(ok, False, True)["forward test, E-ALL"] is False           # a run missing
    assert report_heldout.confirmed(ok, True, False)["forward test, E-ALL"] is False           # not adopted
    for other in ("FAIL", "pilot", "not evaluated", "no data"):
        assert report_heldout.confirmed({"c": {"pass": 30, other: 1}}, True, True) == {"c": False}
    assert report_heldout.confirmed({"c": {}}, True, True) == {"c": False}                     # nothing required


# ------------------------------------------------------------------ F5: the pooled re-run

def test_f5_pooled_rerun_is_gated_on_its_condition(monkeypatch, tmp_path):
    fake = [{"rep": r, "label": "confirmation"} for r in range(2000)]
    monkeypatch.setattr(run, "load_reps", lambda *a, **k: fake)

    def rows(est):
        return lambda *a: [Row("M2", "forward FDR, E-ALL, year 10", est, 0.04, 0.07, 2000, "mean", "V2",
                               "upper bound ≤ 0.06", True, "FAIL")]
    monkeypatch.setattr(report_heldout, "_rows", lambda v: rows(0.055))
    assert report_heldout.pooled_rerun_eligible(1, "H01", "STD", "heldout-a", tmp_path)[0] is True
    monkeypatch.setattr(report_heldout, "_rows", lambda v: rows(0.07))                         # above the threshold
    assert report_heldout.pooled_rerun_eligible(1, "H01", "STD", "heldout-a", tmp_path)[0] is False
    monkeypatch.setattr(report_heldout, "_rows", lambda v: rows(0.045))                        # below the nominal level
    assert report_heldout.pooled_rerun_eligible(1, "H01", "STD", "heldout-a", tmp_path)[0] is False
    monkeypatch.setattr(run, "load_reps", lambda *a, **k: fake[:1999])
    ok, why = report_heldout.pooled_rerun_eligible(1, "H01", "STD", "heldout-a", tmp_path)
    assert ok is False and "1999 of its 2000" in why


def test_f5_a_pooled_rerun_that_is_not_eligible_is_refused(gate):
    why = _why(gate, scenario="H01", size="STD", reps=6000, confirm=1, prereg_version="v3", pooled_rerun=True)
    assert "no pooled re-run" in why and "0 of its 2000" in why


def test_f5_the_report_pools_branch_10_plus_k(tmp_path):
    code = run.code_hash("STD", version="heldout-a")
    for branch, reps in ((1, range(2000)), (11, range(6001))):
        p = run.reps_path("H01", "STD", branch, tmp_path, "heldout-a")
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("".join(json.dumps({"rep": r, "code": code, "label": "confirmation"}) + "\n" for r in reps))
    dev: list = []
    found = report_heldout.collect(1, tmp_path, "heldout-a", dev)
    v = found[("H01", "STD")]
    assert sum(1 for r in v if r.get("pooled_rerun")) == 6000 and len(v) == 8000
    assert any("beyond the count 6000" in d for d in dev)                       # rep 6000 of the re-run is not used


# ------------------------------------------------------------------ F7: adopted files tracked and identical at HEAD

def _repo(tmp_path):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    for rel in (v3_guard.RECORD,) + v3_guard.GUARDED:
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_text(f"{rel}\n")
    return tmp_path


def _commit(root):
    subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(root), "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "x"],
                   check=True)


def test_f7_adopted_files_must_be_tracked_and_identical_at_head(tmp_path):
    root = _repo(tmp_path)
    assert any("not tracked" in p for p in v3_guard.not_at_head(root))           # untracked copies do not count
    _commit(root)
    assert v3_guard.not_at_head(root) == []
    (root / v3_guard.TEXTS[0]).write_text("edited\n")
    assert v3_guard.not_at_head(root) == [f"{v3_guard.TEXTS[0]}: differs from HEAD"]


def test_f7_an_untracked_file_makes_the_tree_dirty(tmp_path):
    root = _repo(tmp_path)
    _commit(root)
    assert runlog.git_state(root)["dirty"] is False
    (root / "docs/manhattan/stray_copy.md").write_text("x\n")
    assert runlog.git_state(root)["dirty"] is True
    (root / "docs/manhattan/stray_copy.md").unlink()
    (root / "results/manhattan_sim").mkdir(parents=True)
    (root / "results/manhattan_sim/runs.jsonl").write_text("{}\n")             # the runner's own outputs are not dirt
    assert runlog.git_state(root)["dirty"] is False


def test_f7_a_confirmation_run_refuses_when_the_adopted_files_are_not_at_head(gate, monkeypatch):
    monkeypatch.setattr(v3_guard, "not_at_head", lambda root=None: ["docs/manhattan/SIM_PREREG_v3.md: not tracked"])
    why = _why(gate, scenario="H01", size="STD", reps=2000, confirm=1, prereg_version="v3")
    assert "committed at the tagged commit" in why


# ------------------------------------------------------------------ gate check B1, B2 (chat 04's re-check)

def test_b1_v1_and_v2_held_out_pipelines_never_run_on_any_set(gate, monkeypatch):
    monkeypatch.setattr(pipeline_v3, "adopted", lambda root=None: False)        # even with nothing adopted
    for prereg in ("v1", "v2"):
        for k in (1, 2, 3):
            why = _why(gate, scenario="H01", size="STD", reps=2000, confirm=k, prereg_version=prereg)
            assert "held-out runs under pre-registration" in why and "refused" in why


def test_b1_no_held_out_run_while_a_record_exists_but_does_not_verify(gate, monkeypatch, tmp_path):
    from manhattan import prereg
    root = tmp_path / "repo"
    (root / "docs/manhattan").mkdir(parents=True)
    (root / v3_guard.RECORD).write_text("0" * 64 + "  docs/manhattan/SIM_PREREG_v3.md\n")
    monkeypatch.setattr(prereg, "ROOT", root)
    why = _why(gate, scenario="H01", size="STD", reps=2000, confirm=1, prereg_version="v3")
    assert "exists but does not verify" in why


@pytest.mark.parametrize("label", ["test", "pilot", "full"])
def test_b2_confirmation_runs_take_no_test_or_pilot_label(gate, monkeypatch, label):
    monkeypatch.setattr(v3_guard, "not_at_head", lambda root=None: [])
    why = _why(gate, scenario="H01", size="STD", reps=2000, confirm=1, prereg_version="v3", label=label)
    assert "takes no" in why
    assert _why(gate, scenario="H01", size="STD", reps=2000, confirm=1, prereg_version="v3",
                label="confirmation") == "ran"
    # final gate note 1: a part must be one of the run's fixed pieces; route A's only piece is the whole run
    assert "not a piece" in _why(gate, scenario="H01", size="STD", reps=1000, first=0, confirm=1,
                                 prereg_version="v3", label="part")
    assert _why(gate, scenario="H01", size="STD", reps=2000, first=0, confirm=1, prereg_version="v3",
                label="part") == "ran"


# ------------------------------------------------------------------ final gate notes (chat 04, at f10cfbca)

def _last(gate):
    return json.loads(gate["log"].read_text().splitlines()[-1])


@pytest.mark.parametrize("kw", [dict(reps=10), dict(reps=10, label="part"), dict(reps=10, label="pilot"),
                                dict(reps=10, label="confirmation"), dict(first=5, reps=2000)])
def test_note1_short_confirmation_runs_are_refused_and_logged(gate, monkeypatch, kw):
    """An unlabelled short run (auto-labelled pilot), a part that is not one of the run's fixed pieces, and an
    explicit short 'confirmation' are all refused, after the automatic label, and logged."""
    monkeypatch.setattr(v3_guard, "not_at_head", lambda root=None: [])
    why = _why(gate, scenario="H01", size="STD", confirm=1, prereg_version="v3", **kw)
    assert why != "ran"
    assert _last(gate)["status"] == "refused" and _last(gate)["heldout_set"] == 1


def test_note1_the_fixed_pieces_tile_the_count_and_only_they_run(gate, monkeypatch):
    monkeypatch.setattr(v3_guard, "not_at_head", lambda root=None: [])
    need = run.replications("H01", "STD")
    assert run.confirmation_pieces("H01", "STD", "v3") == [(0, need)]          # route A: the whole run, one piece
    b = run.confirmation_pieces("H01", "STD", "v3b")
    assert b[0][0] == 0 and b[-1][1] == need and all(x[1] == y[0] for x, y in zip(b, b[1:])) and len(b) > 1
    h12 = run.confirmation_pieces("H12", "STD", "v3b")
    assert h12[-1][1] == run.replications("H12", "STD") and h12[0][1] == run.CONFIRM_PIECE_H12
    assert run.confirmation_pieces("H01", "STD", "v2") == []                     # refused routes have no pieces
    assert _why(gate, scenario="H01", size="STD", reps=need, confirm=1, prereg_version="v3", label="part") == "ran"
    a, e = b[1]
    assert _why(gate, scenario="H01", size="STD", first=a, reps=e, confirm=2, prereg_version="v3b") == "ran"
    assert "not a piece" in _why(gate, scenario="H01", size="STD", first=a, reps=e - 1, confirm=2,
                                 prereg_version="v3b")


def test_note1_the_workflow_plan_cuts_a_confirmation_run_into_its_fixed_pieces(tmp_path, monkeypatch):
    from manhattan.sim import collect
    p = collect.plan(tmp_path, "v3b", confirm=2, sizes=("STD",), only=("H01", "H12"))
    got = {(x["scenario"], x["first"], x["reps"]) for x in p["include"]}
    want = {(s, a, b) for s in ("H01", "H12") for a, b in run.confirmation_pieces(s, "STD", "v3b")}
    assert got == want
    pa = collect.plan(tmp_path, "v3", confirm=1, sizes=("STD",), only=("H01",))
    assert [(x["first"], x["reps"]) for x in pa["include"]] == run.confirmation_pieces("H01", "STD", "v3")


@pytest.mark.parametrize("confirm,prereg,adopted,expect", [(2, "v3", True, "runs only pre-registration v3b"),
                                                          (3, "v3", True, "serves no component"),
                                                          (1, "v3", False, "adopted")])
def test_note2_route_mismatch_and_not_adopted_refusals_are_logged(gate, monkeypatch, confirm, prereg, adopted, expect):
    monkeypatch.setattr(pipeline_v3, "adopted", lambda root=None: adopted)
    with pytest.raises(runlog.RunRefused) as e:
        run.run_scenario(**gate, scenario="H01", size="STD", reps=2000, confirm=confirm, prereg_version=prereg)
    assert expect in str(e.value)
    assert _last(gate)["status"] == "refused" and expect in _last(gate)["reason"]


def test_note3_core_factors_states_the_exploration_hedge_before_value_exists():
    from pathlib import Path
    text = (Path(__file__).resolve().parents[1] / "docs/manhattan/drafts/CORE_FACTORS_DRAFT.md").read_text()
    assert "Before a domain's value factor exists" in text
