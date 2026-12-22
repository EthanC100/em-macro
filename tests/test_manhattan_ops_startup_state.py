"""The C9 start-up window proposal (manhattan/ops/startup_state.py), behind a disabled flag.

Plain tests run always: the declaration rules, the split of a bound computation, the public-payload check, the flag
shipped off, and the access/runner patch still applying. The end-to-end tests run only with
``docs/manhattan/ops/drafts/access-startup-state.patch`` applied (they are skipped otherwise): through the real
access rules and the runner, the start-up values reach no public payload, and with the flag off nothing changes.
Synthetic data only."""
from __future__ import annotations

import json
import subprocess
from datetime import date, timedelta
from pathlib import Path
from types import SimpleNamespace as NS

import numpy as np
import pytest

from manhattan import access as A
from manhattan.ops import eprocess_record as ER
from manhattan.ops import startup_state as SS
from test_manhattan_ops_runner import setup  # noqa: F401  (the runner fixture: batch, clock, nights)

ROOT = Path(__file__).resolve().parents[1]
PATCH = ROOT / "docs/manhattan/ops/drafts/access-startup-state.patch"
PATCHED = "startup_state" in A.WINDOW_PURPOSES
H = "d" * 64
FIRST = date(2026, 11, 13)


def W(purpose, start, end, *, id=None, role="forward", domain="syn_daily", data_hash=H):
    return NS(id=id or purpose, purpose=purpose, start=start, end=end, role=role, domain=domain, data_hash=data_hash)


FREEZE = FIRST - timedelta(days=1)                       # the registration day; the first session after it


def _ev():
    return W("evaluation", FIRST, FIRST + timedelta(days=30))


def _ss():
    return W("startup_state", *SS.bounds(FREEZE, FIRST))


def _warm(days=60):
    lo = SS.bounds(FREEZE, FIRST)[0]
    return W("signal_warmup", lo - timedelta(days=days), lo - timedelta(days=1))


def test_the_flag_ships_off_and_off_changes_nothing():
    assert SS.ENABLED is False
    assert SS.signal_start(FREEZE, FIRST) == FIRST
    SS.check_declaration("forward_observation", [_warm(), _ev()], _ev(), freeze=FREEZE)   # no start-up window
    with pytest.raises(SS.StartupStateError, match="disabled flag"):
        SS.check_declaration("forward_observation", [_warm(), _ss(), _ev()], _ev(), freeze=FREEZE)
    with pytest.raises(SS.StartupStateError, match="flag off"):                   # U2: no series while off
        SS.series(_res(), FREEZE, FIRST)


def test_declaration_rules_when_enabled(monkeypatch):
    monkeypatch.setattr(SS, "ENABLED", True)
    ev = _ev()
    SS.check_declaration("forward_observation", [_warm(), _ss(), ev], ev, freeze=FREEZE)
    SS.check_declaration("forward_observation", [_ss(), ev], ev, freeze=FREEZE)      # no warm-up needed
    lo, hi = SS.bounds(FREEZE, FIRST)
    assert SS.signal_start(FREEZE, FIRST) == lo and hi == FIRST - timedelta(days=1)
    assert np.busday_count(lo, FREEZE) == SS.READ_WEEKDAYS                         # weekdays before the freeze
    bad = {
        "only forward": ("screening", [_ss(), ev], FREEZE),
        "at most one": ("forward_observation", [_ss(), W("startup_state", lo, hi, id="b"), ev], FREEZE),
        "forward-role": ("forward_observation", [W("startup_state", lo, hi, role="exploration"), ev], FREEZE),
        "domain and data": ("forward_observation", [W("startup_state", lo, hi, domain="other"), ev], FREEZE),
        "runs from": ("forward_observation", [W("startup_state", lo + timedelta(days=1), hi), ev], FREEZE),
        "warm-up ends": ("forward_observation", [W("signal_warmup", lo - timedelta(days=9), hi), _ss(), ev],
                         FREEZE),
        "freeze day": ("forward_observation", [_ss(), ev], None),
    }
    for match, (kind, ws, fz) in bad.items():
        with pytest.raises(SS.StartupStateError, match=match):
            SS.check_declaration(kind, ws, ev, freeze=fz)
    later = FIRST + timedelta(days=30)                       # a first observation declared a month later (U1)
    assert SS.bounds(FREEZE, later)[0] == lo                 # the read starts where it did: anchored to the freeze


def _res(first=FIRST, days=1300, seed=3):
    d = np.arange(np.datetime64(first - timedelta(days=days)), np.datetime64(first + timedelta(days=20)))
    d = d[np.is_busday(d)]
    return NS(dates=d, net=np.random.default_rng(seed).normal(0, 0.01, d.size))


def test_the_state_is_the_last_756_sessions_before_the_freeze(monkeypatch):
    res = _res()
    st = SS.split(res, FREEZE, reconstructed=lambda d: d < "2025-01-01")
    assert len(st["dates"]) == SS.HEDGE_SESSIONS == 756 and st["dates"][-1] < FREEZE.isoformat()
    assert len(st["net"]) == len(st["reconstructed"]) and any(st["reconstructed"])
    assert ER.startup_recorded(st) == 756
    assert SS.split(_res(days=1800), FREEZE)["dates"] == st["dates"]                # longer history, same state
    short = SS.split(_res(days=500), FREEZE)
    assert len(short["dates"]) < 756                                               # listed on the freeze (C9-A1)
    monkeypatch.setattr(SS, "ENABLED", True)
    days, net = SS.series(res, FREEZE, FIRST)
    assert days[:756] == st["dates"] and days[756] >= FIRST.isoformat() and len(days) == len(net)
    frz = {"startup_sha256": {"XB-1": ER.startup_digest(st)}}
    assert SS.matches_freeze(frz, "XB-1", st)
    assert not SS.matches_freeze(frz, "XB-1", SS.split(_res(seed=4), FREEZE))
    assert not SS.matches_freeze(frz, "XB-2", st)
    with ER.rehearsal():
        fr = ER.freeze_record("B", FREEZE.isoformat() + "T21:00:00Z",
                              [{"family": "F", "members": [{"executable": "XB-1", "hypothesis": "h"},
                                                           {"executable": "XB-2", "hypothesis": "h"}]}],
                              0, {"XB-1": st, "XB-2": short}, {}, unhedged_for_life=True)
    assert SS.matches_freeze(fr, "XB-1", st) and fr["hedge_window_short"] == {"XB-2": len(short["dates"])}


def test_the_public_payload_check_catches_a_leak():
    st = SS.split(_res(), FREEZE)
    SS.assert_not_public(st, [{"date": "2026-11-16", "net": 0.123456789}])
    with pytest.raises(AssertionError, match="start-up value"):
        SS.assert_not_public(st, [{"net": round(st["net"][5], 12)}])


def patches_apply_in_order(tmp_path) -> None:
    """Both drafts on copies of the current files: applied in order (access, then the runner hook) when the tree is
    unpatched; reversed in the reverse order when N1's merge has applied them (review U9)."""
    import shutil
    drafts = ROOT / "docs" / "manhattan" / "ops" / "drafts"
    for f in ("manhattan/access.py", "manhattan/ops/runner.py", "manhattan/ops/blinding.py"):
        (tmp_path / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / f, tmp_path / f)
    order = ["access-startup-state.patch", "runner-eprocess-step.patch"]
    hook = "eprocess_weeks_due" in (ROOT / "manhattan/ops/blinding.py").read_text()
    steps = ([(p, ["-R"]) for p in reversed(order)] if PATCHED and hook else
             [(order[0], ["-R"])] if PATCHED else [(p, []) for p in order])
    for p, args in steps:
        r = subprocess.run(["git", "apply", *args, str(drafts / p)], cwd=tmp_path, capture_output=True, text=True)
        assert r.returncode == 0, (p, args, r.stderr)


def test_the_access_patch_still_applies_cleanly(tmp_path):
    patches_apply_in_order(tmp_path)


# ------------------------------------------------------------------ with the patch applied (N1's review)

needs_patch = pytest.mark.skipif(not PATCHED, reason="docs/manhattan/ops/drafts/access-startup-state.patch "
                                                     "is not applied (proposal)")


@needs_patch
def test_patched_flag_off_declares_and_opens_exactly_what_it_does_today(setup):
    from test_manhattan_ops_attempts import _one_ctx, first_night
    first_night(setup)
    w, ctx, reg, exe, fs, store = _one_ctx(setup)
    assert [x.purpose for x in ctx._windows.values()] in (["signal_warmup", "evaluation"], ["evaluation"])
    win = ctx.forward_window(store)
    assert win.signal_start == date.fromisoformat(reg["first_observation"])


@needs_patch
def test_patched_flag_off_refuses_a_declared_startup_window(setup):
    from manhattan import roles
    from manhattan.ops import runner as R
    from test_manhattan_ops_attempts import _one_ctx, first_night
    first_night(setup)
    w, ctx, reg, exe, fs, store = _one_ctx(setup)
    att = R.forward_attempt(reg, exe, date(2026, 11, 16), store.data_hash(), ctx.identity["code_version"],
                            ("synthetic",))
    start = date.fromisoformat(reg["first_observation"])
    ws = tuple(x for x in att.windows if x.purpose == "evaluation") + (
        A.DeclaredWindow("s", exe.universe.domain, *SS.bounds(date.fromisoformat(reg["registration_utc"][:10]), start),
                         roles.FORWARD, SS.PURPOSE, store.data_hash()),)
    with pytest.raises(A.AccessError, match="disabled flag"):
        A.register_store_attempts(w, [A.StoreAttempt(att.kind, att.identity, ws, att.subject, freeze=att.freeze)],
                                  fence=A.verified_fence(__import__("manhattan_attempt_fixtures").HEAD))


@needs_patch
def test_patched_enabled_startup_values_reach_no_public_payload(setup, monkeypatch):
    from manhattan.ops import runner as R
    from test_manhattan_ops_attempts import _one_ctx, first_night
    from manhattan.ops import data as D
    from manhattan.ops import timing as TM
    first_night(setup)
    cap = setup["ledger"]()                                            # a capture with forward days in it
    it, files = D.capture_intent(D.SOURCES["synthetic"], D.synthetic_csv(date(2026, 11, 16)),
                                 TM.parse_time("2026-11-16T23:30:00Z"))
    cap.write([it], "capture", files=files)
    monkeypatch.setattr(SS, "ENABLED", True)
    w, ctx, reg, exe, fs, store = _one_ctx(setup)
    start = date.fromisoformat(reg["first_observation"])
    purposes = {x.purpose: x for x in ctx._windows.values()}
    fz = date.fromisoformat(reg["registration_utc"][:10])
    assert SS.PURPOSE in purposes and (purposes[SS.PURPOSE].start, purposes[SS.PURPOSE].end) == SS.bounds(fz, start)
    its, _ = R.observation_intents(w, fs, store, reg, exe, date(2026, 11, 16), attempt=ctx)
    res = A._BOUND[ctx.attempt_id][0]
    st = SS.split(res, fz)
    assert ER.startup_recorded(st) >= SS.STATE_SESSIONS                             # the C9 state has its days
    assert all(d < fz.isoformat() for d in st["dates"])                             # U1: all before the freeze
    assert its and all(i.payload["date"] >= start.isoformat() for i in its)    # observations: forward days only
    done = A.completion(ctx, w, its)
    A.commit_results(w, its, [done], "startup-test")
    public = [r["payload"] for r in w.records]
    assert sum(v != 0 for v in st["net"]) > 100                                     # not a vacuous check
    SS.assert_not_public(st, public)
    from manhattan.ops import seal
    if not seal.active():                                     # the check does see values that are public
        fwd = {"net": [float(res.net[i]) for i, d in enumerate(res.dates.astype("datetime64[D]"))
                       if str(d) >= start.isoformat() and str(d) <= "2026-11-16" and res.net[i] != 0]}
        if fwd["net"]:
            with pytest.raises(AssertionError):
                SS.assert_not_public(fwd, public)
    # the window's dates are public (the declaration); its values are not
    starts = [p for p in public if p.get("authorization")]
    assert any(x["purpose"] == SS.PURPOSE for p in starts for x in p["authorization"]["windows"])
    assert json.dumps(public).count('"startup_state"') >= 1


@needs_patch
def test_patched_enabled_startup_overlapping_a_reserve_is_refused(setup, tmp_path, monkeypatch):
    """D-3 holds for the start-up window too: a reserve day inside it fails closed, and nothing is written."""
    from manhattan.engine import pit
    from manhattan.ops import runner as R
    from test_manhattan_ops_attempts import _verified_fence_with, first_night
    first_night(setup)
    monkeypatch.setattr(SS, "ENABLED", True)
    led = setup["ledger"]()
    reg = sorted(R.registrations(led).items())[0][1]
    manifest, specs = R.load_batch(setup["cfg"](date(2026, 11, 16)).batches_dir, 1)
    exe = next(x for x in R.batch_executables(specs) if R.prediction_id(R.S.spec_hash(manifest), x.spec_hash)
               == reg["prediction"])
    mid = (SS.bounds(date.fromisoformat(reg["registration_utc"][:10]), date.fromisoformat(reg["first_observation"]))[0]
           + timedelta(days=200)).isoformat()
    vf, commit = _verified_fence_with(tmp_path, f"""exploration:\n  data_end: "2019-12-31"\nreserve:\n  enabled: false
  windows: {{{exe.universe.domain}: {{start: {mid}, end: {mid}}}}}\n""")
    attempt = R.forward_attempt(reg, exe, date(2026, 11, 16), "d" * 64, R.code_identity(commit), ("synthetic",))
    assert any(w.purpose == SS.PURPOSE for w in attempt.windows)
    before = len(led.records)
    with pytest.raises(pit.AccessError, match="D-3"):
        A.register_store_attempts(led, [attempt], fence=vf)
    assert len(led.records) == before


@needs_patch
def test_patched_runner_passes_first_seen_days_to_the_e_process(setup, monkeypatch):
    """Review G0 (master): with the start-up window on, the runner's observation step hands the e-process step each
    day's first-seen day (eprocess_step.seen_days, as forward.plan's pit_available), one per series day."""
    from manhattan.ops import data as D
    from manhattan.ops import runner as R
    from manhattan.ops import timing as TM
    from test_manhattan_ops_attempts import _one_ctx, first_night
    first_night(setup)
    cap = setup["ledger"]()
    it, files = D.capture_intent(D.SOURCES["synthetic"], D.synthetic_csv(date(2026, 11, 16)),
                                 TM.parse_time("2026-11-16T23:30:00Z"))
    cap.write([it], "capture", files=files)
    monkeypatch.setattr(SS, "ENABLED", True)
    w, ctx, reg, exe, fs, store = _one_ctx(setup)
    _, counts = R.observation_intents(w, fs, store, reg, exe, date(2026, 11, 16), attempt=ctx)
    sid, dts, net, seen = counts["series"]
    assert sid == exe.id and len(dts) == len(net) == len(seen) and len(dts) > SS.STATE_SESSIONS
    assert all(s is None or s >= d for d, s in zip(dts, seen))           # never seen before its own day
    assert sum(s is not None for s in seen) > len(seen) // 2
