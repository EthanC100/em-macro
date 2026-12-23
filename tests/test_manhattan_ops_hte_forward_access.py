"""``hte_forward.plan`` against chat 03's access attempt kind (``hte_forward_observation``,
docs/manhattan/ops/drafts/access-hte-observation.patch): ``access.completion`` accepts exactly the plan, and the plan
follows route A's rules (write once, missed after lag + grace, reconstructed, the registration's weight). Skipped
until that patch is applied (it adds ``access.run_bound_hte``)."""
from __future__ import annotations

import subprocess
import types
from datetime import date

import numpy as np
import pytest

from manhattan import access as A

if not hasattr(A, "run_bound_hte"):
    pytest.skip("access-hte-observation.patch is not applied", allow_module_level=True)

from manhattan import roles  # noqa: E402
from manhattan.engine import pit  # noqa: E402
from manhattan.ops import forward as FW  # noqa: E402
from manhattan.ops import hte_forward as HF  # noqa: E402
from manhattan.ops import runner as R  # noqa: E402
from manhattan.ops import store as ST  # noqa: E402
import manhattan_attempt_fixtures as F  # noqa: E402

H = lambda c: c * 64                                                          # noqa: E731
LIN = {"executable": H("a"), "variant": H("b"), "hypothesis": H("c"), "family": H("d"), "engine_sha256": H("e")}
START, ASOF = date(2026, 11, 9), date(2026, 11, 18)
STARTED = "2026-11-19T06:00:00Z"
REG = {"prediction": "P1", "first_observation": "2026-11-09", "eligible": True, "evidential_weight": 1,
       "registration_status": "witnessed", "channel": "blind"}


def _pit():
    st = pit.PitStore()
    st.add("x", [date(2026, 11, 9), date(2026, 11, 10)], [1.0, 2.0], lag_days=0)
    return st


def _attempt(store):
    wid = f"forward:P1:{ASOF}"
    ident = {"executable": LIN["executable"], "variant": LIN["variant"], "hypothesis": LIN["hypothesis"],
             "family": LIN["family"], "batch": "AB-0001", "role": roles.FORWARD, "channel": "blind",
             "designated": False, "spec_hash": LIN["executable"], "data_hash": store.data_hash(),
             "window": {"id": wid, "start": START.isoformat(), "end": ASOF.isoformat(), "frequency": "daily"},
             "code_version": R.code_identity(F.HEAD)}
    windows = (A.DeclaredWindow(wid, "syn_daily", START, ASOF, roles.FORWARD, "evaluation", store.data_hash()),)
    return A.StoreAttempt("hte_forward_observation", ident, windows,
                          {"prediction": "P1", "asof": ASOF.isoformat(), "sources": "norgate_panel",
                           "member": LIN["executable"], "started_utc": STARTED},
                          freeze=date(2026, 11, 6), caller=roles.RUNNER)


@pytest.fixture
def led(tmp_path, monkeypatch):
    from manhattan.hte import adapters
    monkeypatch.setattr(adapters, "lineage", lambda *a, **k: dict(LIN))
    monkeypatch.setattr(FW, "registration_in_force", lambda of_type, pred: dict(REG) if pred == "P1" else None)
    remote = tmp_path / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remote)], check=True)
    return ST.Store(workdir=tmp_path / "w", remote=str(remote), run_id="t", commit="c" * 40).open()


class Engine:
    """A bound computation: values for 10-17 November (the 12th is first seen late, on the 17th), none for the
    18th (its mark is not in yet); sessions run 10-18 November (weekdays)."""
    engine_sha256 = LIN["engine_sha256"]

    def __call__(self, window, member):
        window.as_of("x", date(2026, 11, 10))
        d = np.array(["2026-11-10", "2026-11-11", "2026-11-12", "2026-11-13", "2026-11-16", "2026-11-17"],
                     dtype="datetime64[D]")
        z = np.array([0.001, -0.002, 0.003, 0.0, 0.002, -0.001])
        avail = d.copy()
        avail[2] = np.datetime64("2026-11-17")
        return HF.Evaluation(d, z, avail, z + 0.0001, np.full(6, 0.0001), np.full(6, 0.1),
                             np.ones((6, 1)), np.append(d, np.datetime64("2026-11-18")),
                             started_utc=getattr(self, "started", STARTED))


def _member():
    return A.HteMember(view=object(), index=7, code={}, policy=object(), fence=1)


def _run(led):
    store = _pit()
    (ctx,) = A.register_store_attempts(led, [_attempt(store)], fence=A.verified_fence(F.HEAD))
    res = A.run_bound_hte(ctx, ctx.forward_window(store), _member(), Engine())
    start = led.get((A.STORE_START, ctx.attempt_id))["payload"] if hasattr(A, "STORE_START") else None
    return ctx, res, start


def test_completion_accepts_exactly_the_plan(led):
    ctx, res, start = _run(led)
    start = start or {"subject": {"prediction": "P1", "asof": ASOF.isoformat(), "sources": "norgate_panel"},
                      "identity": {"executable": LIN["executable"]}}
    its = HF.plan(led, start, res, _member())
    obs = {i.key[2]: i for i in its if i.type == "observation"}
    assert sorted(obs) == ["2026-11-10", "2026-11-11", "2026-11-12", "2026-11-13", "2026-11-16", "2026-11-17"]
    assert obs["2026-11-12"].payload["reconstructed"] and obs["2026-11-12"].payload["evidential_weight"] == 0
    assert not obs["2026-11-10"].payload["reconstructed"] and obs["2026-11-10"].payload["evidential_weight"] > 0
    assert not any(i.type == "missed_observation" for i in its)             # the 18th is within its grace
    done = A.completion(ctx, led, its)
    with pytest.raises(pit.AccessError):
        A.completion(ctx, led, its[:-1])                                     # an omitted observation is refused
    A.commit_results(led, its, [done], "hte observations")
    assert led.get(("observation", "P1", "2026-11-17")) is not None
    assert HF.plan(led, start, res, _member()) == []                         # write once: nothing again


def test_a_date_without_a_value_is_missed_only_after_lag_and_grace(led):
    ctx, res, start = _run(led)
    start = start or {"subject": {"prediction": "P1", "asof": ASOF.isoformat(), "sources": "norgate_panel"},
                      "identity": {"executable": LIN["executable"]}}
    res.net = res.net.copy()
    res.net[1] = np.nan                                                      # 11 November: no value
    its = HF.plan(led, start, res, _member())
    missed = [i.key[2] for i in its if i.type == "missed_observation"]
    assert missed == ["2026-11-11"]                                          # 11 + 1 + 3 < 18; the 18th is not


def test_no_registration_in_force_gives_no_results(led, monkeypatch):
    ctx, res, start = _run(led)
    monkeypatch.setattr(FW, "registration_in_force", lambda of_type, pred: None)
    start = start or {"subject": {"prediction": "P1", "asof": ASOF.isoformat(), "sources": "norgate_panel"},
                      "identity": {"executable": LIN["executable"]}}
    assert HF.plan(led, start, res, _member()) == []


def test_an_engine_built_at_another_instant_records_nothing(led):
    """Chat 04's V2: the night the engine read must be the night the attempt recorded (its subject's started_utc)."""
    store = _pit()
    (ctx,) = A.register_store_attempts(led, [_attempt(store)], fence=A.verified_fence(F.HEAD))
    eng = Engine()
    eng.started = "2026-11-19T05:59:59Z"                                  # one second off
    res = A.run_bound_hte(ctx, ctx.forward_window(store), _member(), eng)
    start = led.get((A.STORE_START, ctx.attempt_id))["payload"]
    with pytest.raises(HF.StartMismatch):
        HF.plan(led, start, res, _member())
    res.started_utc = None                                                # an engine that does not say
    with pytest.raises(HF.StartMismatch):
        HF.plan(led, start, res, _member())
