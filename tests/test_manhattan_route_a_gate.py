"""Worker chat 04's gate re-check of route A at chat 01's fix head 487ff815 (``docs/manhattan/ROUTE_A_GATE_CHECK.md``).

The fixes live on ``claude/m01-sim-recovery``, so this file **skips where ``manhattan.sim.v3_guard`` is absent** (this
branch). Each test is a strict xfail encoding a remaining blocker: it fails at 487ff815 and becomes a failure once
fixed. No held-out world, parameter set or replication is computed: the replication function and the set's
parameters are replaced before any work.
"""
from __future__ import annotations

import pytest

v3_guard = pytest.importorskip("manhattan.sim.v3_guard")

from manhattan.sim import heldout_params, pipeline_v3, run, runlog, world   # noqa: E402


class _Ran(RuntimeError):
    pass


@pytest.fixture
def tagged(monkeypatch, tmp_path):
    monkeypatch.setattr(runlog, "git_state", lambda root=None: {
        "commit": "0" * 40, "dirty": False, "tags": [f"manhattan-sim-confirm-{k}" for k in (1, 2, 3)]})
    monkeypatch.setattr(heldout_params, "heldout_set", lambda *a, **k: {s: {} for s in world.HELD_OUT + ("H12",)})
    monkeypatch.setattr(v3_guard, "not_at_head", lambda root=None: [])

    def ran(*a, **k):
        raise _Ran()

    monkeypatch.setattr(run, "_one", ran)
    return dict(out=tmp_path / "out", log=tmp_path / "runs.jsonl", quiet=True)


def _attempt(gate, **kw):
    try:
        run.run_scenario(**gate, **kw)
    except SystemExit:
        return "refused"
    except _Ran:
        return "ran"
    return "ran"


@pytest.mark.xfail(strict=True, reason="B1: the set-route binding applies only while adoption verifies; at a tagged "
                                       "commit whose record does not verify, v1/v2 held-out pipelines (with the SPA) run "
                                       "on set 1")
@pytest.mark.parametrize("prereg", ["v1", "v2"])
def test_binding_holds_when_the_record_does_not_verify(tagged, monkeypatch, prereg):
    monkeypatch.setattr(pipeline_v3, "adopted", lambda root=None: False)
    assert _attempt(tagged, scenario="H01", size="STD", reps=1, confirm=1, prereg_version=prereg,
                    label="test") == "refused"


@pytest.mark.xfail(strict=True, reason="B2: a confirmation run may be made under a test or pilot label, so set 1 can "
                                       "be looked at, abandoned and re-run after a revision")
@pytest.mark.parametrize("label,reps", [("test", 10), ("pilot", 10), ("test", 2500)])
def test_confirmation_runs_take_no_trial_labels(tagged, monkeypatch, label, reps):
    monkeypatch.setattr(pipeline_v3, "adopted", lambda root=None: True)
    assert _attempt(tagged, scenario="H01", size="STD", reps=reps, confirm=1, prereg_version="v3",
                    label=label) == "refused"
