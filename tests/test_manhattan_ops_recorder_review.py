"""Worker chat 04's review of chat 03's forward recorder (``manhattan/ops/eprocess_record.py``, ``seal.py``,
``anchor.py``, ``enrol.py``, ``timelock.py`` on ``claude/m03-data-fills``; findings in
``docs/manhattan/RECORDER_REVIEW.md``).

The recorder lives on chat 03's branch, so this file **skips wherever it is absent** (this branch) and runs on a
checkout of theirs. Checks that pass confirm the recorder against the simulation's reference code. Each finding is
a **strict xfail** that encodes the fix: it fails today and turns into a failure once fixed.
Synthetic data only.
"""
from __future__ import annotations

import base64
import hashlib
import json
import math
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pytest

EPR = pytest.importorskip("manhattan.ops.eprocess_record")
seal = pytest.importorskip("manhattan.ops.seal")
anchor = pytest.importorskip("manhattan.ops.anchor")
timelock = pytest.importorskip("manhattan.ops.timelock")
pytest.importorskip("cryptography")

from manhattan.stats import elond as EL            # noqa: E402
from manhattan.stats import eprocess as EP         # noqa: E402
from manhattan.stats import hedge as HG            # noqa: E402

FLOOR = 0.5 * EPR.TARGET_ANN / math.sqrt(252.0)


def _weekdays(n: int, start: date = date(2021, 1, 4)) -> list[str]:
    """``n`` consecutive weekdays from a Monday: ISO weeks of exactly five days (the reference's 5-day blocks)."""
    out, d = [], start
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += timedelta(days=1)
    return out


@pytest.fixture
def sealed_on():
    priv, pub = seal.generate_keypair()
    pepper = base64.b64encode(b"p" * 32).decode()
    seal.configure(pub, pepper)
    yield priv, pepper
    seal.disable()


# ------------------------------------------------------------------------------------------ checks that pass

@pytest.mark.parametrize("first_week", [52, 60, 75])
def test_component_weeks_equal_the_reference_eprocess(first_week):
    """Scale, Z, Y, the bet rule, the six-fraction wealth, the guard and the tail, week by week, against
    ``manhattan.stats.eprocess`` on Monday-aligned five-day weeks."""
    rng = np.random.default_rng(first_week)
    n_weeks = first_week + 70
    days = _weekdays(5 * n_weeks)
    P = 0.004 * rng.standard_normal(5 * n_weeks) + 0.0008 + 0.002 * np.sin(np.arange(5 * n_weeks) / 7)
    rec = EPR.component_weeks(days, P, first_week)
    nw = n_weeks - first_week
    ref = EP.weekly_inputs(P[None, :], 5 * first_week, nw, FLOOR)
    cum = EP.cumulative_log(EP.log_increments(ref["Y"], ref["bet"]))
    wealth = EP.wealth_paths(cum)[0, 1:]
    low = EP.guard_lower(ref["Z"])[0]
    assert len(rec) == nw
    np.testing.assert_allclose([r["Z_w"] for r in rec], ref["Z"][0], rtol=1e-12)
    np.testing.assert_allclose([r["Y_w"] for r in rec], ref["Y"][0], rtol=1e-12)
    np.testing.assert_array_equal([r["bet"] for r in rec], ref["bet"][0])
    np.testing.assert_allclose([r["wealth"] for r in rec], wealth, rtol=1e-12)
    got_low = np.array([-np.inf if r["guard"]["low"] is None else r["guard"]["low"] for r in rec])
    np.testing.assert_allclose(got_low, low, rtol=1e-10)
    ntr, debt = EP.tail_record(ref["Z"], ref["Y"])
    assert rec[-1]["tail"]["N_trunc"] == int(ntr[0])
    assert rec[-1]["tail"]["sum_Y"] - rec[-1]["tail"]["sum_Z"] == pytest.approx(float(debt[0]), abs=1e-9)


def test_elond_path_equals_the_reference_elond():
    """Several families enrolled together: family wealth, the leading component's guard, R and the rejections."""
    rng = np.random.default_rng(3)
    first, n_weeks, n_fam = 52, 200, 6
    days = _weekdays(5 * n_weeks)
    fams, weeks, W, G = [], {}, [], []
    for i in range(n_fam):
        name = f"FAM-{i}"
        fams.append({"family": name, "members": [{"executable": f"X{i}a", "hypothesis": "h1"},
                                                  {"executable": f"X{i}b", "hypothesis": "h2"}]})
    freeze = {"families": [{"family": f["family"], "gamma_position": p, "members": f["members"]}
                           for f, p in zip(fams, EPR.gamma_positions(0, n_fam, 8))]}
    net = {}
    for i, f in enumerate(fams):
        for m in f["members"]:
            net[m["executable"]] = 0.004 * rng.standard_normal(5 * n_weeks) + 0.002 * (i % 3)
    rec = EPR.week_records(freeze, days, net, {f["family"]: first for f in fams})
    path = EPR.elond_path(freeze, rec)
    for f in freeze["families"]:
        comp = EPR.family_components(days, f["members"], net)
        P = np.stack([comp[k] for k in sorted(comp)])
        wi = EP.weekly_inputs(P, 5 * first, n_weeks - first, FLOOR)
        cw = EP.wealth_paths(EP.cumulative_log(EP.log_increments(wi["Y"], wi["bet"])))
        W.append(EP.family_wealth(cw)[1:])
        G.append(EP.family_guard(cw, wi["Z"]))
    g = np.array([f["gamma_position"]["gamma"] for f in freeze["families"]])
    out = EL.run(np.array(W), np.array(G), np.zeros(n_fam, dtype=int), 8, gammas=g)
    got = {f: next((s["week_index"] for s in path if f in s["rejected"]), -1) for f in (x["family"] for x in fams)}
    want = {fams[i]["family"]: int(out["reject_at"][i]) for i in range(n_fam)}
    assert got == want and path[-1]["R"] == int(out["R"][-1])


def test_gamma_positions_are_the_equal_split():
    from manhattan.stats.schedule import gamma
    pos = EPR.gamma_positions(17, 40)
    assert {p["j_first"] for p in pos} == {18}
    assert all(p["gamma"] == pytest.approx(float(np.mean(gamma(np.arange(18, 58), 300)))) for p in pos)


def test_hedge_equals_the_simulations_hedge():
    rng = np.random.default_rng(1)
    C = 0.01 * rng.standard_normal((1300, 2))
    r = 0.4 * C[:, 0] - 0.2 * C[:, 1] + 0.01 * rng.standard_normal(1300)
    cost = np.array([1e-4, 2e-4])
    X, _ = HG.hedged(r[None, :], C.T, cost=cost)
    np.testing.assert_allclose(EPR.hedged(r, C, cost), X.ravel(), atol=1e-14)


def test_sealed_records_replay_identically_and_open(sealed_on):
    priv, pepper = sealed_on
    step = {"week_index": 4, "wealth": {"F1": 1.2}, "guard": {"F1": False}, "R": 0, "rejected": []}
    a, b = EPR.sealed_elond(step, "2027-02-05"), EPR.sealed_elond(dict(step), "2027-02-05")
    assert a == b and "values" not in a
    assert seal.open_values(a, priv, pepper) == step


def test_anchor_detects_removed_or_rewritten_history():
    recs = [{"hash": hashlib.sha256(str(i).encode()).hexdigest()} for i in range(5)]
    st = anchor.statement(recs[:3], asof_utc=datetime(2027, 1, 1, tzinfo=timezone.utc))
    from manhattan.ops import store
    good = lambda r: []                                          # noqa: E731
    orig = store.verify_chain
    store.verify_chain = good
    try:
        assert anchor.verify(recs, [st]).passed
        assert not anchor.verify(recs[:2], [st]).passed
        assert not anchor.verify(recs[:2] + [{"hash": "x"}] + recs[3:], [st]).passed
    finally:
        store.verify_chain = orig


def test_timelock_round_boundaries():
    g, p = timelock.QUICKNET_GENESIS, timelock.QUICKNET_PERIOD
    t = datetime.fromtimestamp(g + 30 * p, tz=timezone.utc)
    r = timelock.round_at(t)
    assert timelock.round_time(r) == t and timelock.round_time(r - 1) < t
    beacon = timelock.FakeBeacon(b"m" * 32, now=t - timedelta(seconds=1))
    blob = beacon.lock(b"secret", r)
    with pytest.raises(timelock.TimelockError):
        beacon.unlock(blob, r)


# ------------------------------------------------------------------------------------------ findings (strict xfail)

@pytest.mark.xfail(strict=True, reason="R1 (C9): the variance-ratio rule bets when fewer than 252 days are recorded; "
                                       "it must fail closed (no bet)")
def test_vr_fails_closed_before_252_days():
    days = _weekdays(5 * 80)
    P = 0.004 * np.random.default_rng(0).standard_normal(5 * 80)
    rec = EPR.component_weeks(days, P, first_week=30)         # weeks 30-49 start before day 252
    early = [r for r in rec if days.index(r["first_day"]) < EP.VR_WINDOW]
    assert early and not any(r["bet"] for r in early)


@pytest.mark.xfail(strict=True, reason="R2 (C9): nothing ties the first test week to the freeze; a first week that "
                                       "holds pre-freeze start-up days is accepted, so they enter wealth, guard and tail")
def test_a_test_week_holding_start_up_days_is_refused():
    days = _weekdays(5 * 80)
    freeze_day = days[5 * 60 + 2]                              # a Wednesday: its ISO week holds pre-freeze days
    fam = {"family": "F", "members": [{"executable": "X", "hypothesis": "h"}],
           "enrolment_time": freeze_day, "gamma_position": EPR.gamma_positions(0, 1)[0]}
    net = {"X": 0.004 * np.random.default_rng(1).standard_normal(len(days))}
    with pytest.raises(ValueError):
        EPR.week_records({"families": [fam]}, days, net, {"F": 60})


@pytest.mark.xfail(strict=True, reason="R3: with sealing not configured the recorder writes outcomes in the clear "
                                       "unless MANHATTAN_REQUIRE_SEAL happens to be set (fail open)")
def test_recorder_refuses_plaintext_without_an_explicit_rehearsal_flag(monkeypatch):
    seal.disable()
    monkeypatch.delenv("MANHATTAN_REQUIRE_SEAL", raising=False)
    with pytest.raises(Exception):
        EPR.sealed_elond({"week_index": 0, "wealth": {}, "guard": {}, "R": 0, "rejected": []}, "2027-01-08")


@pytest.mark.xfail(strict=True, reason="R4: ciphertext length follows plaintext length, so a sealed e-LOND step "
                                       "leaks whether a rejection happened (and guard and bet counts)")
def test_ciphertext_length_does_not_reveal_rejections(sealed_on):
    w = {f"FAM-{i:03d}": 1.0 + 0.01 * i for i in range(5)}
    g = {k: False for k in w}
    a = EPR.sealed_elond({"week_index": 3, "wealth": w, "guard": g, "R": 0, "rejected": []}, "2027-01-08")
    b = EPR.sealed_elond({"week_index": 3, "wealth": w, "guard": g, "R": 1, "rejected": ["FAM-002"]}, "2027-01-08")
    assert len(a["sealed"]["ct"]) == len(b["sealed"]["ct"])


@pytest.mark.xfail(strict=True, reason="R5: the public payload_sha256 is an unpeppered hash of the sealed plaintext, "
                                       "so a guess is confirmable without the pepper, against seal.py's design")
def test_public_hash_needs_the_pepper(sealed_on):
    step = {"week_index": 1, "wealth": {"F": 1.0}, "guard": {"F": False}, "R": 0, "rejected": []}
    rec = EPR.sealed_elond(step, "2027-01-08")
    plain = hashlib.sha256(json.dumps(step, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    assert rec["payload_sha256"] != plain


@pytest.mark.xfail(strict=True, reason="R6: a naive opening time is read in the machine's local time zone")
def test_round_at_refuses_a_naive_datetime():
    with pytest.raises((ValueError, timelock.TimelockError)):
        timelock.round_at(datetime(2033, 1, 1, 0, 0))


@pytest.mark.xfail(strict=True, reason="R7: TleProvider.lock writes the recording private key to a file on disk")
def test_tle_lock_never_writes_the_secret_to_disk(monkeypatch, tmp_path):
    import shutil
    import subprocess
    writes = []
    real_write = Path.write_bytes

    def spy(self, data):
        writes.append(bytes(data))
        return real_write(self, data)

    def fake_run(cmd, **kw):
        out = next(c for c in cmd if c.startswith("-o=")).split("=", 1)[1]
        real_write(Path(out), b"locked")
        return subprocess.CompletedProcess(cmd, 0, b"", b"")

    monkeypatch.setattr(Path, "write_bytes", spy)
    monkeypatch.setattr(shutil, "which", lambda exe: "/usr/bin/" + exe)
    monkeypatch.setattr(subprocess, "run", fake_run)
    timelock.TleProvider().lock(b"PRIVATE-KEY-BYTES", 123)
    assert not any(b"PRIVATE-KEY-BYTES" in w for w in writes)


@pytest.mark.xfail(strict=True, reason="R8: an anchor with records < 1 indexes records[-1] and passes")
def test_anchor_with_no_length_is_broken():
    from manhattan.ops import store
    recs = [{"hash": "a"}, {"hash": "b"}]
    orig = store.verify_chain
    store.verify_chain = lambda r: []
    try:
        assert not anchor.verify(recs, [{"records": 0, "head": "b"}]).passed
    finally:
        store.verify_chain = orig


@pytest.mark.xfail(strict=True, reason="R9: re-running tonight's anchor calls the stamper again on an existing "
                                       "statement; 'ots stamp' refuses an existing proof, so a replay fails")
def test_anchor_stamp_replay_is_idempotent(tmp_path):
    class OtsLike(anchor.Stamper):
        name = "ots-like"

        def stamp(self, path):
            out = Path(str(path) + ".ots")
            if out.exists():
                raise anchor.AnchorError("proof exists")
            out.write_bytes(b"proof")
            return out

    st = anchor.statement([{"hash": "h" * 64}], asof_utc=datetime(2027, 1, 1, tzinfo=timezone.utc))
    first = anchor.stamp(st, tmp_path, OtsLike())
    assert anchor.stamp(st, tmp_path, OtsLike()) == first
