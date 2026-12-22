"""HTE outputs into chat 01's stages (a)-(c) (manhattan.hte.screen_stages): one Terminal per candidate in the attempt
log, primary executables and robustness bindings, HTE flags passed on, resume, and the fence. Synthetic data only."""
from __future__ import annotations

import numpy as np
import pytest

from manhattan.hte import data as D, fixtures as X
from manhattan.hte import screen_stages as SS
from manhattan.hte.policy import Policy
from manhattan.hte.runner import S1, Runner, Workspace, reconcile
from manhattan.screen import stages as ST


@pytest.fixture(scope="module")
def run(tmp_path_factory):
    panel = D.generate(X.SMALL_PANEL)
    ws = Workspace(tmp_path_factory.mktemp("ss"))
    reg = ws.registry()
    reg.submit(X.small_bundles(templates=("trend",), sizings=("equal", "unit_risk")))
    reg.freeze()
    out = Runner(ws, panel, Policy(), chunk_size=64).run()
    return ws, panel, out["run_id"]


def _runner(ws, panel):
    return Runner(ws, panel, Policy())


def test_every_candidate_gets_one_terminal_in_the_attempt_log(run):
    ws, panel, rid = run
    r = _runner(ws, panel)
    summ = SS.screen(r, rid)
    terms = SS.terminals(r, rid)
    n = len(r.view)
    assert len(terms) == n == summ["census"]["executables"]
    assert len({t["id"] for t in terms}) == n
    assert {t["rules"] for t in terms} == {ST.Rules().digest()} and {t["version"] for t in terms} == {ST.VERSION}
    prim = [t for t in terms if t["primary"]]
    assert prim and len(prim) == n // 4                     # c1/equal of each variant (2 costs x 2 sizings)
    by_variant = {(t["family"], t["variant"]): t for t in prim}
    for t in terms:
        if not t["primary"]:
            p = by_variant[(t["family"], t["variant"])]
            if t["stage"] != "a" or t["reason"] in ("follows its primary executable",):
                assert t["stage"] == p["stage"] and t["detail"]["primary"] == p["id"]
    assert summ["families_passed"] == sorted({t["family"] for t in prim if t["stage"] == "passed"})
    assert reconcile(ws, rid)["violations"] == []             # the new records leave the run reconciled
    log = r.log.records()
    assert [x["type"] for x in log].count("screen_stages_completed") == 1


def test_hte_flags_are_inputs_and_primary_bindings_follow_the_decisions(run):
    ws, panel, rid = run
    r = _runner(ws, panel)
    s1 = SS._pass_a_s1(r, rid)
    xs = SS.executables(r, s1)
    for x, i in xs:
        d = r.view.describe(i)
        assert x.primary == (d["cost_model"] == "c1" and d["sizing"] == "equal")
        assert x.dominated == (s1[i] == S1["dominated"]) and x.run_ok == (s1[i] != S1["failed"])
        assert x.registered == i and x.predicted_sign == 1
    terms = {t["id"]: t for t in SS.terminals(r, rid)}
    for x, i in xs:
        if x.primary and x.dominated:
            assert terms[x.id]["stage"] == "a"


def test_series_are_the_runs_own_arrays_and_respect_the_fence(run):
    ws, panel, rid = run
    r = _runner(ws, panel)
    comp = SS._Compute(r)
    x, i = next((x, i) for x, i in SS.executables(r, SS._pass_a_s1(r, rid)) if x.primary)
    s = SS._Series(comp, [(x.id, i)])[x.id]
    n = panel.fence - r.policy.warmup
    assert s.known.shape == (n,) and s.signal.shape[-1] == n and s.forward_return.shape == s.signal.shape
    assert s.known[0] == np.datetime64(panel.dates[r.policy.warmup], "D")
    assert np.isfinite(s.annual_cost) and s.annual_cost >= 0
    with pytest.raises(ST.StageInputError, match="exploration fence"):
        ST.run([x], {x.id: s}, ST.Rules(exploration_end="2001-06-29"))


def test_an_interrupted_stage_pass_is_marked_and_redone_and_a_finished_one_is_reused(run, tmp_path):
    ws, panel, rid = run
    r = _runner(ws, panel)
    first = SS.screen(r, rid)
    before = len(r.log.records())
    assert SS.screen(r, rid) == first and len(r.log.records()) == before          # reused, nothing appended
    # an interrupted pass on a copy of the workspace
    import shutil
    ws2 = Workspace(tmp_path / "w")
    shutil.copytree(ws.root, ws2.root, dirs_exist_ok=True)
    r2 = _runner(ws2, panel)
    recs = r2.log.records()
    cut = next(x["seq"] for x in recs if x["type"] == "screen_stages_started")
    lines = ws2.log_path.read_text().splitlines()[: cut + 3]                         # started + two terminals
    ws2.log_path.write_text("\n".join(lines) + "\n")
    r2 = _runner(ws2, panel)
    again = SS.screen(r2, rid)
    types = [x["type"] for x in r2.log.records()]
    assert types.count("screen_stages_interrupted") == 1 and types.count("screen_stages_completed") == 1
    assert again["terminals_sha256"] == first["terminals_sha256"]                   # same decisions
    assert len(SS.terminals(r2, rid)) == len(r2.view)


def test_a_variant_without_its_primary_binding_is_retired_at_stage_a(tmp_path):
    panel = D.generate(X.SMALL_PANEL)
    ws = Workspace(tmp_path)
    reg = ws.registry()
    reg.submit(X.small_bundles(templates=("trend",), domains=("fx",), sizings=("unit_risk",)))
    reg.freeze()
    rid = Runner(ws, panel, Policy(), chunk_size=64).run()["run_id"]
    r = _runner(ws, panel)
    summ = SS.screen(r, rid)                    # stages m01-stages/2: retired with a reason, never a refusal
    terms = SS.terminals(r, rid)
    assert len(terms) == len(r.view) and {(t["stage"], t["reason"]) for t in terms} == {("a", "no_primary_binding")}
    assert summ["families_passed"] == [] and SS.verify(r, rid)["ok"]
