"""End to end through the real ops Store and chat 03's access kind (needs access-hte-observation.patch; skipped
otherwise): HTE members registered at freeze, five nights of one attempt per member per night
(``runner.hte_run_night``: register, run_bound_hte, plan, completion, one commit), observations recorded write
once, a missed date after lag + grace, the recorded series consumed by ``eprocess_step.weekly_intents``, and a
night refused on H1b. Synthetic stores only."""
from __future__ import annotations

import subprocess
from datetime import date, datetime, timedelta, timezone

import numpy as np
import pytest

from manhattan import access as A

from manhattan.ops import runner as R  # noqa: E402

if not hasattr(A, "run_bound_hte") or not hasattr(R, "hte_run_night"):
    pytest.skip("access-hte-observation.patch and runner-hte-forward.patch are not applied", allow_module_level=True)

from manhattan.engine import pit  # noqa: E402
from manhattan.ops import eprocess_record as ER  # noqa: E402
from manhattan.ops import eprocess_step as ES  # noqa: E402
from manhattan.ops import hte_forward as HF  # noqa: E402
from manhattan.ops import store as ST  # noqa: E402
import manhattan_attempt_fixtures as F  # noqa: E402

H = lambda c: c * 64                                                          # noqa: E731
LINS = {i: {"executable": H(a), "variant": H(b), "hypothesis": H(c), "family": H(d), "engine_sha256": H("e")}
        for i, (a, b, c, d) in enumerate(["1abc", "2def"])}
TIMING = {"calendar": "us_fed_fx", "horizon_sessions": 1, "execution_lag": {"minutes": 0, "sessions": 1},
          "data_cutoff": "2026-11-13"}
MERGED = datetime(2026, 11, 13, 15, 0, tzinfo=timezone.utc)
MH = H("f")


def weekdays(a, b):
    d, out = a, []
    while d <= b:
        if d.weekday() < 5:
            out.append(d)
        d += timedelta(days=1)
    return out


DAYS = weekdays(date(2026, 11, 2), date(2026, 12, 4))


class Engine:
    """Reads its window, and returns one value per session from the first observation to the night (member 1 has
    no value for ``hole``)."""
    engine_sha256 = H("e")

    def __init__(self, index, hole=None):
        self.index, self.hole = index, hole

    def __call__(self, window, member):
        night = window.end
        p, v = window.as_of("x", night)
        d = np.array([x for x in p if x <= np.datetime64(night)], dtype="datetime64[D]")
        z = 0.001 * (self.index + 1) * np.arange(1, d.size + 1, dtype=float)
        if self.hole is not None:
            z[d == np.datetime64(self.hole)] = np.nan
        sess = np.array([x for x in DAYS if x <= night], dtype="datetime64[D]")
        return HF.Evaluation(d, z, d.copy(), z + 1e-4, np.full(d.size, 1e-4), np.full(d.size, 0.1),
                             np.ones((d.size, 1)), sess, started_utc=HF.iso_z(self.started))


@pytest.fixture
def world(tmp_path, monkeypatch):
    from manhattan.hte import adapters
    monkeypatch.setattr(adapters, "lineage", lambda view, index, **k: dict(LINS[int(index)]))
    remote = tmp_path / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remote)], check=True)
    led = ST.Store(workdir=tmp_path / "w", remote=str(remote), run_id="t", commit="c" * 40).open()
    store = pit.PitStore()
    store.add("x", DAYS, np.arange(len(DAYS), dtype=float), lag_days=0)
    members = [HF.Member(f"XB-{i}", LINS[i]["family"], {"spec_hash": LINS[i]["executable"]}, ("norgate_panel",))
               for i in (0, 1)]                                   # census XB ids differ from the lineage hashes
    regs = HF.registration_intents("AB-0001", members, lineages={f"XB-{i}": LINS[i] for i in (0, 1)},
                                   manifest_hash=MH, merged=MERGED, merge_commit=H("9"), witness=None,
                                   timing=TIMING)
    led.write(regs, "registrations AB-0001")
    jobs = [{"reg": r.payload, "member": A.HteMember(view=object(), index=i, code={}, policy=object(), fence=1),
             "lineage": LINS[i], "engine": Engine(i, hole="2026-11-18" if i == 1 else None),
             "sources": ("norgate_panel",), "domain": "syn_daily", "warmup_days": 0} for i, r in enumerate(regs)]
    return led, store, jobs, members


def test_five_nights_write_once_missed_after_grace_and_the_eprocess_reads_them(world):
    led, store, jobs, members = world
    first = date.fromisoformat(jobs[0]["reg"]["first_observation"])
    assert first == date(2026, 11, 16)                          # the session after the merge, lag one session
    nights = [d for d in DAYS if d > first][:5]                 # 17-23 November
    counts = []
    for n in nights:
        started = datetime.combine(n, datetime.min.time(), timezone.utc) + timedelta(days=1, hours=6)
        for j in jobs:
            j["engine"].started = started                                 # the instant the engine builds with
        counts.append(R.hte_run_night(led, store, n, jobs, fence=A.verified_fence(F.HEAD), commit=F.HEAD,
                                      require_lock=False, started_utc=started))
    obs = lambda p: {r["payload"]["date"]: r["payload"] for r in led.of_type("observation")
                     if r["payload"]["prediction"] == p}
    p0, p1 = (j["reg"]["prediction"] for j in jobs)
    assert sorted(obs(p0)) == [d.isoformat() for d in DAYS if first < d <= nights[-1]]
    # one new date per member a night; on 18 November member 1 has no value (its hole), so one new observation
    assert [c["hte_new"] for c in counts] == [2, 1, 2, 2, 2]
    # member 1 has no value for 18 November: missed only once 18 + 1 + 3 days is before the night (23 November)
    missed = [r["payload"]["date"] for r in led.of_type("missed_observation") if r["payload"]["prediction"] == p1]
    assert missed == ["2026-11-18"] and counts[-1]["hte_missed"] == 1 and sum(c["hte_missed"] for c in counts) == 1
    # write once: every (prediction, date) has exactly one record
    keys = [(r["payload"]["prediction"], r["payload"]["date"]) for t in ("observation", "missed_observation")
            for r in led.of_type(t)]
    assert len(keys) == len(set(keys))
    # every attempt completed
    assert len(led.of_type("attempt_completed")) == 2 * len(nights)
    assert not led.of_type("attempt_failed") and not led.of_type("attempt_aborted")
    # the reconciler finds each attempt's registration in force and every result linked
    from manhattan import attempts
    r = attempts.reconcile(store_chain=led.workdir / ST.CHAIN, store_anchor={"records": len(led.records),
                                                                           "head": led.head})
    codes = sorted({v["code"] for v in r["violations"]})
    assert not {"registration_mismatch", "result_linkage_mismatch", "invalid_identity_or_authorization"} & set(codes), codes
    # the e-process step reads the recorded series: no member missing, the missed date is NaN
    series = HF.series_from_ledger(led, {p0: members[0].id, p1: members[1].id})
    assert np.isnan(series[members[1].id][1][series[members[1].id][0].index("2026-11-18")])
    fams = [{"family": "F", "members": [{"executable": members[0].id, "hypothesis": "h"},
                                        {"executable": members[1].id, "hypothesis": "h"}]}]
    st = {m.id: {"dates": [d.isoformat() for d in weekdays(date(2025, 11, 17), date(2026, 11, 13))][-260:],
                 "net": [0.0] * 260} for m in members}
    with ER.rehearsal():
        fr = ER.freeze_record("AB-0001", "2026-11-13T21:00:00Z", fams, 0, st, {}, unhedged_for_life=True)
        _, c = ES.weekly_intents([fr], series, nights[-1])
    assert c["series_missing"] == 0


def test_a_member_whose_sources_are_not_served_refuses_the_night(world):
    led, store, jobs, members = world
    bad = HF.Member(members[0].id, "F", {}, ("norgate_panel", "agency_ratings"))
    fr = {"families": [{"members": [{"executable": bad.id}]}]}
    if "hte_members" in ES.config_problems.__code__.co_varnames:             # eprocess-step-hte-config.patch
        assert ES.config_problems([fr], {}, ("norgate_panel",), hte_members={bad.id: bad}) == {
            bad.id: "sources not served: agency_ratings"}
    assert HF.config_problems([bad], ("norgate_panel",)) == {bad.id: "sources not served: agency_ratings"}
    with pytest.raises(HF.NightRefused):
        HF.Recorder([bad], HF.SyntheticEngine.__new__(HF.SyntheticEngine), served_sources=("norgate_panel",))
