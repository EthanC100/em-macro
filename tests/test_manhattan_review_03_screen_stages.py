"""Chat 01's adversarial review of ``manhattan/hte/screen_stages.py`` (claude/m01-sim-recovery @ 22cbd20e,
scripts/manhattan_dev/review/review_03_screen_stages.py; docs/manhattan/REVIEW_02_03.md), copied into this suite
unchanged except for this docstring, the F8 marker and the F4 test at the end (chat 03's). Synthetic and seeded
fixture data only."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path.cwd() / "tests"))

import test_manhattan_hte_realdata as RD  # noqa: E402  (chat 03's own vendor fixture)

from manhattan.hte import data as D, fixtures as X  # noqa: E402
from manhattan.hte import screen_stages as SS  # noqa: E402
from manhattan.hte.policy import Policy  # noqa: E402
from manhattan.hte.runner import Runner  # noqa: E402
from manhattan.screen import stages as ST  # noqa: E402


@pytest.fixture(scope="module")
def vrun(tmp_path_factory):
    store = RD._store(tmp_path_factory.mktemp("export") / "store")
    panel = RD._panel(store)
    ws = RD._vendor_ws(tmp_path_factory.mktemp("vws"))
    r = Runner(ws, panel, Policy(capital=1e6), chunk_size=16, contract_costs=RD.COSTS)
    out = r.run()
    return ws, panel, out["run_id"]


@pytest.fixture(scope="module")
def srun(tmp_path_factory):
    """Chat 03's own synthetic stage fixture (both sizings, so every variant has its primary executable)."""
    from manhattan.hte.runner import Workspace
    panel = D.generate(X.SMALL_PANEL)
    ws = Workspace(tmp_path_factory.mktemp("ss"))
    reg = ws.registry()
    reg.submit(X.small_bundles(templates=("trend",), sizings=("equal", "unit_risk")))
    reg.freeze()
    out = Runner(ws, panel, Policy(), chunk_size=64).run()
    return ws, panel, out["run_id"]


@pytest.mark.xfail(reason="F8: chat 01 changes stages.run to retire a variant without its c1/equal primary at stage "
                          "(a); passes once its module is picked up again", strict=False)
def test_a_vendor_run_without_equal_sizing_cannot_be_screened_at_all(vrun):
    """FINDING (availability) if it fails: one variant without its c1/equal binding makes ``screen`` raise for the
    whole run, every family included, instead of retiring that variant's bindings with a reason."""
    ws, panel, rid = vrun
    r = _runner(ws, panel)
    summ = SS.screen(r, rid)
    assert summ["census"]["executables"] == len(r.view)


def _runner(ws, panel):
    return Runner(ws, panel, Policy(capital=1e6), contract_costs=RD.COSTS)


def _primaries(r, rid, k=4):
    """Up to ``k`` candidates, primary ones first (the vendor fixture has unit_risk sizing only, so none is primary;
    the Series construction is the same for every binding). Never empty: a vacuous loop would pass anything."""
    xs = SS.executables(r, SS._pass_a_s1(r, rid))
    out = ([(x, i) for x, i in xs if x.primary] + [(x, i) for x, i in xs if not x.primary])[:k]
    assert out, "no candidates in the run"
    return out


def test_known_is_the_mark_date_of_each_rows_return_and_inside_the_fence(vrun):
    """``known[i]`` must be the date on which row ``i``'s return (``pnl[warmup + i]``) is marked: row + mark shift."""
    ws, panel, rid = vrun
    r = _runner(ws, panel)
    comp = SS._Compute(r)
    dates = np.asarray(panel.dates).astype("datetime64[D]")
    for x, i in _primaries(r, rid):
        d = r.view.describe(i)
        s = SS._Series(comp, [(x.id, i)])[x.id]
        m = panel.timing[d["domain"]].mark_shift
        rows = r.policy.warmup + np.arange(s.known.size)
        assert m >= 1                                                     # the fixture has a real publication delay
        assert np.array_equal(s.known, dates[np.minimum(rows + m, dates.size - 1)])
        assert s.known.max() <= np.datetime64("2019-12-31")


def test_no_series_row_moves_when_returns_marked_after_its_known_date_change(vrun, monkeypatch):
    """Causality probe: change the mark-view returns from row j on. A Series row whose known date is before the
    date row j's return is marked must be unchanged (forward return and the vol-scaled gross return, whose scale
    reads only marked P&L)."""
    ws, panel, rid = vrun
    r = _runner(ws, panel)
    picks = _primaries(r, rid, 3)
    base = {x.id: SS._Series(SS._Compute(r), [(x.id, i)])[x.id] for x, i in picks}
    base = {k: (v.known.copy(), np.array(v.forward_return), v.gross_return.copy()) for k, v in base.items()}
    dates = np.asarray(panel.dates).astype("datetime64[D]")
    j = r.policy.warmup + 400
    orig = r.exec.pnl

    def bumped(domain):
        p = np.array(orig(domain), dtype=float)
        p[j:] += 0.03
        return p

    monkeypatch.setattr(r.exec, "pnl", bumped)
    for x, i in picks:
        d = r.view.describe(i)
        m = panel.timing[d["domain"]].mark_shift
        known, fr, g = base[x.id]
        s = SS._Series(SS._Compute(r), [(x.id, i)])[x.id]
        early = known < dates[min(j + m, dates.size - 1)]
        assert early.any() and (~early).any()
        assert np.array_equal(np.asarray(s.forward_return)[..., early], fr[..., early], equal_nan=True)
        assert np.array_equal(s.gross_return[early], g[early], equal_nan=True)
        assert not np.array_equal(s.gross_return, g, equal_nan=True)          # the probe did reach the series


def test_annual_cost_is_costs_only_on_the_exploration_window(vrun):
    ws, panel, rid = vrun
    r = _runner(ws, panel)
    comp = SS._Compute(r)
    for x, i in _primaries(r, rid):
        d, Pw, Rw, c, k, rollw, shift = comp.arrays(i)
        g, cost = comp.light(i)
        assert g.size == panel.fence - r.policy.warmup                       # window [warmup, fence) only
        zero = SS.kernels.stage3_series([Pw], [Rw], [c * 0], [k * 0], r.policy, rolls=[rollw], scale_shift=shift)
        assert np.allclose(zero["net"][0], g, equal_nan=True)                # g - net is nothing but costs
        assert cost >= 0


def test_a_crash_between_terminal_records_neither_drops_nor_duplicates_a_terminal(srun, tmp_path):
    ws, panel, rid = srun
    for crash_after in (0, 1, 7, 23):
        # a fresh copy of the workspace for each crash point (the fixture's log is shared)
        import shutil
        root = tmp_path / f"ws{crash_after}"
        shutil.copytree(ws.root, root)
        ws2 = type(ws)(root)
        r = Runner(ws2, panel, Policy())
        n_written = {"k": 0}
        orig = r.log.append

        def flaky(kind, payload, _orig=orig, _n=n_written, _c=crash_after):
            if kind == "screen_terminal":
                if _n["k"] == _c:
                    raise KeyboardInterrupt("injected crash")
                _n["k"] += 1
            return _orig(kind, payload)

        r.log.append = flaky
        with pytest.raises(KeyboardInterrupt):
            SS.screen(r, rid)
        r2 = Runner(ws2, panel, Policy())
        summ = SS.screen(r2, rid)
        terms = SS.terminals(r2, rid)
        ids = [t["id"] for t in terms]
        assert len(ids) == len(set(ids)) == len(r2.view) == summ["census"]["executables"]
        types = [x["type"] for x in r2.log.records()]
        assert types.count("screen_stages_interrupted") == 1 and types.count("screen_stages_completed") == 1


def test_the_summary_digest_of_the_terminals_can_be_recomputed_from_the_log(srun, tmp_path):
    """FINDING if it fails: ``terminals_sha256`` is taken over the in-memory records (floats), while the attempt log
    stores them canonically (floats as strings), so nobody can check the digest against the records it covers."""
    import shutil
    ws, panel, rid = srun
    root = tmp_path / "ws_digest"
    shutil.copytree(ws.root, root)
    r = Runner(type(ws)(root), panel, Policy())
    summ = SS.screen(r, rid)
    h = hashlib.sha256()
    for t in SS.terminals(r, rid):
        h.update(json.dumps(t, sort_keys=True).encode())
    assert h.hexdigest() == summ["terminals_sha256"]


def test_a_finished_pass_is_not_reused_under_different_rules(srun, tmp_path):
    """FINDING if it fails: a second call with different Rules returns the old summary (old digest) silently."""
    import shutil
    ws, panel, rid = srun
    root = tmp_path / "ws_rules"
    shutil.copytree(ws.root, root)
    ws2 = type(ws)(root)
    r = Runner(ws2, panel, Policy())
    SS.screen(r, rid)
    other = ST.Rules(alias=0.97)
    try:
        SS.screen(r, rid, rules=other)
    except (ST.StageInputError, ValueError):
        return                                                                 # refusing is a correct answer
    terms = SS.terminals(r, rid)
    assert {t["rules"] for t in terms} == {other.digest()}, "the old pass was returned under new rules"


def test_a_vendor_panel_without_timing_for_the_domain_is_refused_not_given_mark_shift_zero(vrun, monkeypatch):
    """FINDING if it fails: ``_mark_shift`` falls back to 0 when the panel has no timing for the domain, which makes
    every known date earlier than the truth (fail-open)."""
    ws, panel, rid = vrun
    r = _runner(ws, panel)

    class NoTiming:                       # the same panel, with no timing for any domain
        def __init__(self, p):
            self._p = p
            self.timing = {}

        def __getattr__(self, k):
            return getattr(self._p, k)

    monkeypatch.setattr(r, "panel", NoTiming(panel))
    comp = SS._Compute(r)
    x, i = _primaries(r, rid, 1)[0]
    with pytest.raises(Exception):
        SS._Series(comp, [(x.id, i)])[x.id].known


def test_verify_recomputes_the_digest_and_count_from_the_log(srun, tmp_path):
    """F1 (chat 03): ``verify`` checks the stored digest and the count against ``screen_stages_started``."""
    import shutil
    ws, panel, rid = srun
    root = tmp_path / "ws_verify"
    shutil.copytree(ws.root, root)
    r = Runner(type(ws)(root), panel, Policy())
    SS.screen(r, rid)
    v = SS.verify(r, rid)
    assert v["ok"] and v["count"] == v["expected"] == len(r.view)


def test_late_open_interest_is_served_at_the_activity_shift_not_as_nan(monkeypatch, tmp_path):
    """F4 (chat 03): open interest published one row after settlements is served at max(a, a_act), shifted down,
    and the activity shift is recorded in the panel's timing and identity."""
    from manhattan.hte import vendor_panel as VP
    store = RD._store(tmp_path / "store")
    plain = RD._panel(store)

    class LateOI(VP._Known):
        def __init__(self, win, name, days64, lo, hi):
            super().__init__(win, name, days64, lo, hi)
            self._late = 1 if name.endswith("open_interest") else 0
            self._orig_first = self.first.copy()
            if self._late:
                self.first = np.where(self.first >= 0, self.first + 1, self.first)

        def values_at_shift(self, a, rows):
            if not self._late:
                return super().values_at_shift(a, rows)
            late_first, self.first = self.first, self._orig_first     # the original store, one row later
            try:
                return super().values_at_shift(a - 1, rows) if a >= 1 else np.full(rows.size, np.nan)
            finally:
                self.first = late_first

    monkeypatch.setattr(VP, "_Known", LateOI)
    late = RD._panel(store)
    a = plain.timing["commodity"].feature_shift
    assert late.timing["commodity"].activity_shift == a + 1
    assert "activity_shift" in late.timing["commodity"].as_dict() and late.data_hash != plain.data_hash
    oi0, oi1 = plain.activity("commodity")["open_interest"], late.activity("commodity")["open_interest"]
    assert np.isfinite(oi1).mean() > 0.9                                   # not NaN: the families stay testable
    assert np.array_equal(oi1[1:], oi0[:-1], equal_nan=True)                # one row later: known by row t + a
    assert np.array_equal(late.returns("commodity"), plain.returns("commodity"))
    assert "activity_shift" not in plain.timing["commodity"].as_dict()      # unchanged identity when on time
