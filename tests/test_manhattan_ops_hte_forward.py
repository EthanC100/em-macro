"""The HTE forward evaluator (manhattan/ops/hte_forward.py; design docs/manhattan/ops/HTE_FORWARD_EVALUATOR.md).

The acceptance test is parity: replaying the last nights through the forward path, each night seeing only what was
first seen by then, gives bit-identical observations to the backtest. Synthetic panels only."""
from __future__ import annotations

import numpy as np
import pytest

from manhattan.hte import data as HD, features, kernels, runner as HR, templates as TP
from manhattan.hte.policy import Policy
from manhattan.ops import hte_forward as HF

N_DAYS = 420          # warm-up 300, so 120 evaluated rows
REPLAY = 60

DESCRIBE = {
    "trend": {"template": "trend", "domain": "commodity", "params": {"lookback": 60, "shape": "sign",
              "vol_halflife": 20, "rebalance": 5}, "cost_model": "c1", "sizing": "unit_risk", "sign": "+"},
    "xsmom": {"template": "xsmom", "domain": "fx", "params": {"lookback": 120, "skip": 5, "quantile": 0.3,
              "rebalance": 1}, "cost_model": "c1", "sizing": "equal", "sign": "-"},
    "meanrev": {"template": "meanrev", "domain": "rates", "params": {"lookback": 20, "entry": 1.0, "hold": 3},
                "cost_model": "c2", "sizing": "unit_risk", "sign": "+"},
    "breakout": {"template": "breakout", "domain": "commodity", "params": {"lookback": 50, "hold": 5},
                 "cost_model": "c1", "sizing": "equal", "sign": "+"},
    "carry": {"template": "carry", "domain": "fx", "params": {"smooth": 10, "mode": "xs", "quantile": 0.3,
              "rebalance": 21}, "cost_model": "c1", "sizing": "unit_risk", "sign": "+"},
}


@pytest.fixture(scope="module")
def panel():
    return HD.generate(HD.PanelParams(seed=7, n_days=N_DAYS, protected_days=0))


def members(sources=("synthetic",)):
    return [HF.Member(f"XB-{k}", f"F-{k}", d, sources) for k, d in DESCRIBE.items()]


def backtest(panel, d, policy=Policy()):
    """The screen's stage-3 net series on the whole panel (runner.signed_positions, align, stage3_series)."""
    cache = features.FeatureCache(panel)
    P = HR.signed_positions(cache, d)
    Pw, Rw = kernels.align(P, panel.returns(d["domain"]), policy.warmup, panel.fence)
    c, k = kernels.cost_coefficients(d["domain"], TP.COST_MODELS[d["cost_model"]])
    with np.errstate(all="ignore"):
        return kernels.stage3_series([Pw], [Rw], [c], [k], policy)["net"][0]


def replay(engine, ms, nights, **kw):
    rec = HF.Recorder(ms, engine, served_sources=("synthetic",), **kw)
    outs = [rec.night(n) for n in nights]
    return rec, outs


# ------------------------------------------------------------------ parity (acceptance)

def test_replaying_the_last_nights_is_bit_identical_to_the_backtest(panel):
    eng = HF.SyntheticEngine(panel)
    dates = eng.sessions()
    nights = dates[-REPLAY:]
    rec, outs = replay(eng, members(), nights)
    for m in members():
        want = backtest(panel, m.describe)
        got = {r.date: r for r in rec.observations(m.id)}
        for i, d in enumerate(dates[300:]):
            if d < nights[0]:
                continue                                   # dates before the replay: recorded on its first night
            r = got[d]
            assert r.status == "observed" and not r.reconstructed and r.night == d
            assert r.net == want[i], (m.id, str(d))        # bit for bit
    assert all(o["health"]["hte_revised"] == 0 and o["health"]["hte_missed"] == 0 for o in outs)
    assert all(o["health"]["hte_new"] == len(DESCRIBE) for o in outs[1:])   # one new date per member per night


def test_series_feed_the_eprocess_shape(panel):
    eng = HF.SyntheticEngine(panel)
    rec, _ = replay(eng, members(), eng.sessions()[-5:])
    s = rec.series()
    assert set(s) == {m.id for m in members()}
    dates, net, seen = s["XB-trend"]
    assert len(dates) == len(net) == len(seen) == 120 and all(isinstance(x, str) for x in dates + seen)


# ------------------------------------------------------------------ late data and look-ahead

def test_a_late_row_is_recorded_later_as_reconstructed_and_never_used_before_it_is_seen(panel):
    seen = np.asarray(panel.dates, dtype="datetime64[D]")[: panel.fence].copy()
    late = N_DAYS - 30
    seen[late] = seen[late] + np.timedelta64(3, "D")        # this row's mark is first seen 3 days late
    eng = HF.SyntheticEngine(panel, seen=seen)
    dates = eng.sessions()
    rec, _ = replay(eng, members()[:1], dates[-REPLAY:])
    obs = {r.date: r for r in rec.observations("XB-trend")}
    d = dates[late]
    assert obs[d].reconstructed and obs[d].available == seen[late] and obs[d].night >= seen[late]
    assert obs[dates[late + 1]].night >= seen[late]          # later rows wait for it (the panel's fence)
    assert not obs[dates[late - 1]].reconstructed
    want = backtest(panel, DESCRIBE["trend"])
    assert obs[d].net == want[late - 300]                    # late, but the same value once seen


def test_nothing_recorded_by_a_night_depends_on_data_seen_after_it(panel):
    """The look-ahead probe: change every row first seen after night n; every observation recorded by night n is
    unchanged. A positive control (an engine that reads one row ahead) is caught."""
    dates = np.asarray(panel.dates, dtype="datetime64[D]")[: panel.fence]
    cut = len(dates) - 25
    nights = dates[-REPLAY:]
    rets = {k: v.copy() for k, v in panel._returns.items()}
    for k in rets:
        rets[k][cut + 1:] *= 1.7
    tampered = HD.FencedPanel(panel.params, panel.data_hash + "-t", panel.fence, panel.dates, rets, panel._carry)
    a, _ = replay(HF.SyntheticEngine(panel), members(), nights)
    b, _ = replay(HF.SyntheticEngine(tampered), members(), nights)
    known = [(k, d) for (k, d), r in a.records.items() if r.night <= dates[cut]]
    assert len(known) > 100 and all(a.records[x].net == b.records[x].net for x in known)
    assert any(a.records[x].net != b.records[x].net for x in a.records if x not in set(known))

    def peeking(p):
        """An engine that earns tomorrow's return today but claims today's availability: a look-ahead bug."""
        ahead = {k: np.roll(v, -1, axis=0) for k, v in p._returns.items()}
        return HF.SyntheticEngine(HD.FencedPanel(p.params, p.data_hash + "-p", p.fence, p.dates, ahead, p._carry))
    c, _ = replay(peeking(panel), members(), nights)
    d, _ = replay(peeking(tampered), members(), nights)
    known = [x for x, r in c.records.items() if r.night <= dates[cut]]
    assert any(c.records[x].net != d.records[x].net for x in known)


# ------------------------------------------------------------------ write once

def test_a_revision_never_changes_a_recorded_observation(panel):
    eng = HF.SyntheticEngine(panel)
    dates = eng.sessions()
    rec = HF.Recorder(members()[:1], eng, served_sources=("synthetic",))
    rec.night(dates[-10])
    before = {k: r.net for k, r in rec.records.items()}
    rets = {k: v.copy() for k, v in panel._returns.items()}
    rets["commodity"][-12] += 0.01                           # a revised mark of a recorded day
    rec.engine = HF.SyntheticEngine(HD.FencedPanel(panel.params, panel.data_hash + "-r", panel.fence, panel.dates,
                                                   rets, panel._carry))
    out = rec.night(dates[-9])
    assert all(rec.records[k].net == v for k, v in before.items())
    assert out["health"]["hte_revised"] >= 1 and rec.sealed_log
    assert rec.night(dates[-8])["health"]["hte_revised"] == 0         # counted once


# ------------------------------------------------------------------ fail closed

def test_a_failed_source_leaves_dates_pending_then_missed_after_grace_never_filled(panel):
    eng = HF.SyntheticEngine(panel)
    dates = eng.sessions()
    ms = [HF.Member("XB-a", "F", DESCRIBE["trend"], ("synthetic", "fred_dgs10")),
          HF.Member("XB-b", "F", DESCRIBE["carry"], ("synthetic",))]
    rec = HF.Recorder(ms, eng, served_sources=("synthetic", "fred_dgs10"), lag_days=1, grace_days=3)
    rec.night(dates[-20])
    outs = [rec.night(n, failed_sources={"fred_dgs10"}) for n in dates[-19:-9]]
    assert all(o["health"]["hte_blocked_by_source"] == 1 for o in outs)
    a = {r.date: r for r in rec.observations("XB-a")}
    missed = [r for r in a.values() if r.status == "missed"]
    assert missed and all(np.isnan(r.net) and r.available is None for r in missed)
    assert all(r.date + np.timedelta64(4, "D") < r.night for r in missed)          # only after lag + grace
    assert all(rec.records[("XB-b", d)].status == "observed" for d in dates[-19:-9])   # the other member is unaffected
    out = rec.night(dates[-8])                                                     # the source is back
    assert out["health"]["hte_late_after_missed"] == len(missed)
    assert all(rec.records[("XB-a", r.date)].status == "missed" for r in missed)  # still missed: write once
    s = rec.series()["XB-a"]
    assert any(np.isnan(x) for x in s[1]) and any(x is None for x in s[2])


def test_a_member_whose_sources_are_not_served_refuses_the_night(panel):
    eng = HF.SyntheticEngine(panel)
    ms = members() + [HF.Member("XB-x", "F", DESCRIBE["trend"], ("synthetic", "agency_ratings"))]
    assert HF.config_problems(ms, ("synthetic",)) == {"XB-x": "sources not served: agency_ratings"}
    with pytest.raises(HF.NightRefused, match="XB-x"):
        HF.Recorder(ms, eng, served_sources=("synthetic",))


def test_a_member_that_fails_is_named_and_two_nights_degrade_the_run(panel):
    eng = HF.SyntheticEngine(panel)
    bad = HF.Member("XB-bad", "F", {**DESCRIBE["trend"], "template": "nonexistent"}, ("synthetic",))
    rec = HF.Recorder(members()[:1] + [bad], eng, served_sources=("synthetic",))
    dates = eng.sessions()
    h1 = rec.night(dates[-3])["health"]
    h2 = rec.night(dates[-2])["health"]
    assert h1["hte_failed"] == ["XB-bad"] and not h1["hte_degraded"] and h2["hte_degraded"]
    assert h2["hte_new"] == 1                                                      # the other member is recorded
    assert all(isinstance(v, (int, bool, list)) for v in h2.values())               # counts and ids only


# ------------------------------------------------------------------ the freeze night and the vendor engine

def test_history_gives_the_startup_window_before_the_freeze_day(panel):
    eng = HF.SyntheticEngine(panel)
    dates = eng.sessions()
    freeze = dates[-10]
    h = HF.history(eng, members()[:2], freeze, sessions=50)
    d, net, seen = h["XB-trend"]
    assert len(d) == 50 and d[-1] == str(dates[-11]) and all(x < str(freeze) for x in d)
    want = backtest(panel, DESCRIBE["trend"])
    assert net == [float(x) for x in want[-60:-10]]


def test_the_production_engine_is_blocked_until_real_data_is_enabled():
    with pytest.raises(HF.EngineBlocked):
        HF.default_engine()


def test_payloads_use_forward_plan_field_names(panel):
    eng = HF.SyntheticEngine(panel)
    rec = HF.Recorder(members()[:1], eng, served_sources=("synthetic",))
    out = rec.night(eng.sessions()[-1])
    p = rec.payloads(out["new"])
    assert {x["type"] for x in p} == {"observation"}
    assert {"executable", "date", "net", "pit_available", "reconstructed", "evidential_weight"} <= set(p[0])


def test_a_resumed_recorder_continues_exactly_as_a_continuous_one(panel):
    """The runner keeps no state between nights: resuming from the payloads written so far gives the same records
    (write-once holds across runs, and a missed date stays missed)."""
    eng = HF.SyntheticEngine(panel)
    dates = eng.sessions()
    ms = [HF.Member("XB-a", "F", DESCRIBE["trend"], ("synthetic", "src")),
          HF.Member("XB-b", "F", DESCRIBE["carry"], ("synthetic",))]
    kw = dict(served_sources=("synthetic", "src"))
    whole = HF.Recorder(ms, eng, **kw)
    written = []
    for i, n in enumerate(dates[-20:]):
        fail = {"src"} if 3 <= i < 12 else set()
        out = whole.night(n, failed_sources=fail)
        written += whole.payloads(out["new"])
        resumed = HF.Recorder.resume(ms, eng, written, **kw)
        assert {k: (r.status, r.net if r.status == "observed" else None) for k, r in resumed.records.items()} == \
               {k: (r.status, r.net if r.status == "observed" else None) for k, r in whole.records.items()}
    assert any(p["type"] == "missed_observation" for p in written)


def test_health_passes_the_blinding_schema_once_the_patch_adds_its_fields(panel):
    """The patch (docs/manhattan/ops/drafts/runner-hte-forward.patch) adds these keys to blinding.HEALTH_SCHEMA."""
    from manhattan.ops import blinding as B
    eng = HF.SyntheticEngine(panel)
    h = HF.Recorder(members(), eng, served_sources=("synthetic",)).night(eng.sessions()[-1],
                                                                       stale_sources={"synthetic"})["health"]
    kinds = {"hte_members": "int", "hte_new": "int", "hte_reconstructed": "int", "hte_missed": "int",
             "hte_pending": "int", "hte_revised": "int", "hte_late_after_missed": "int", "hte_failed": "words",
             "hte_blocked_by_source": "int", "hte_stale_inputs": "words", "hte_degraded": "bool"}
    assert set(h) == set(kinds)
    assert all(B._check(k, kinds[k], v) is None for k, v in h.items())


# ------------------------------------------------------------------ the runner stage (runs only with the patch applied)

def _cfg(tmp_path, sources):
    from datetime import date
    from manhattan.ops import runner as R
    return R.RunConfig(ledger_dir=tmp_path / "ledger", remote="", batches_dir=tmp_path / "batches",
                       asof=date(2026, 12, 23), sources=sources)


def _write_members(tmp_path, ms):
    import json
    d = tmp_path / "batches" / "AB-1"
    d.mkdir(parents=True)
    (d / "hte_members.json").write_text(json.dumps([{"id": m.id, "family": m.family, "describe": m.describe,
                                                      "sources": list(m.sources)} for m in ms]))


def test_members_load_from_the_batch_manifests(tmp_path):
    _write_members(tmp_path, members()[:2])
    got = HF.load_members(tmp_path / "batches")
    assert [m.id for m in got] == ["XB-trend", "XB-xsmom"] and got[0].describe == DESCRIBE["trend"]
    assert HF.load_members(tmp_path / "none") == []


def test_the_patched_runner_stage_fails_closed(tmp_path):
    from manhattan.ops import runner as R
    if not hasattr(R, "evaluate_hte"):
        pytest.skip("docs/manhattan/ops/drafts/runner-hte-forward.patch is not applied")

    class Store:
        def of_type(self, t):
            return []
    h = {}
    R.evaluate_hte(_cfg(tmp_path, ("synthetic",)), Store(), h)
    assert h == {"hte_members": 0}                                   # route A batches only: nothing changes
    _write_members(tmp_path, [HF.Member("XB-x", "F", DESCRIBE["trend"], ("synthetic", "agency_ratings"))])
    h = {}
    with pytest.raises(HF.NightRefused, match="H1b"):
        R.evaluate_hte(_cfg(tmp_path, ("synthetic",)), Store(), h)
    assert h["hte_config_missing"] == ["XB-x"]
    with pytest.raises(HF.NightRefused, match="registration"):       # a member with no registration in force
        R.evaluate_hte(_cfg(tmp_path, ("synthetic", "agency_ratings")), Store(), {})


def test_the_lagged_engine_is_blocked_where_chat_03s_execution_is_absent(panel):
    try:
        import manhattan.hte.execution  # noqa: F401
        pytest.skip("hte.execution is present: the lagged parity test runs instead")
    except ImportError:
        with pytest.raises(HF.EngineBlocked):
            HF.LaggedEngine(panel)


def test_members_file_checks_its_count_and_digest_and_needs_sources(tmp_path):
    import hashlib
    import json
    d = tmp_path / "b" / "AB-2"
    d.mkdir(parents=True)
    rows = [{"id": "XB-1", "family": "F", "describe": DESCRIBE["trend"], "sources": ["synthetic"]}]
    sha = hashlib.sha256("XB-1".encode()).hexdigest()
    (d / "hte_members.json").write_text(json.dumps({"members": rows, "n_enrolled": 1, "members_sha256": sha}))
    assert [m.id for m in HF.load_members(tmp_path / "b")] == ["XB-1"]
    (d / "hte_members.json").write_text(json.dumps({"members": rows, "n_enrolled": 2, "members_sha256": sha}))
    with pytest.raises(HF.NightRefused, match="count or digest"):
        HF.load_members(tmp_path / "b")
    (d / "hte_members.json").write_text(json.dumps([{"id": "XB-1", "family": "F", "describe": DESCRIBE["trend"]}]))
    with pytest.raises(HF.NightRefused, match="neither sources nor row_keys"):
        HF.load_members(tmp_path / "b")


def test_started_utc_is_required_and_aware():
    """Chat 04's V2: the night's start has no default and no fallback; a naive time is refused."""
    import inspect
    from datetime import datetime, timezone
    p = inspect.signature(HF.night_jobs).parameters["started_utc"]
    assert p.default is inspect.Parameter.empty and p.kind is inspect.Parameter.KEYWORD_ONLY
    assert HF.iso_z("2026-11-19T06:00:00Z") == HF.iso_z(datetime(2026, 11, 19, 6, tzinfo=timezone.utc)) \
        == "2026-11-19T06:00:00Z"
    with pytest.raises(ValueError, match="aware"):
        HF.iso_z(datetime(2026, 11, 19, 6))
    try:
        from manhattan.ops import runner as R
        fn = R.hte_run_night
    except (ImportError, AttributeError):
        return                                                    # the runner patch is not applied in this tree
    p = inspect.signature(fn).parameters["started_utc"]
    assert p.default is inspect.Parameter.empty
