"""The weekly e-process step (ops.eprocess_step), rehearsed end to end through the ops Store with sealing on:
- a freeze record is written;
- nightly runs write only the due weeks (7 days after each week ends), sealed;
- a replayed night appends nothing;
- the custodian opens every record and verify_weeks recomputes them from the opened daily values.
Synthetic returns only."""
from __future__ import annotations

import subprocess
from datetime import date, timedelta

import numpy as np
import pytest

from manhattan.ops import eprocess_record as ER
from manhattan.ops import eprocess_step as ES
from manhattan.ops import seal
from manhattan.ops import store as ST


def _weekdays(n, start=date(2026, 1, 5)):
    out, d = [], start
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d)
        d += timedelta(days=1)
    return out


@pytest.fixture()
def keys():
    pytest.importorskip("cryptography")                # the runner lock's sealing dependency (R06); CI installs requirements.txt only
    priv, pub = seal.generate_keypair()
    pepper = "cGVwcGVyLXBlcHBlci1wZXBwZXItcGVwcGVyLXBlcHA="
    seal.configure(pub, pepper)
    yield priv, pepper
    seal.disable()


def test_nightly_weekly_records_are_due_only_sealed_idempotent_and_verifiable(tmp_path, keys):
    priv, pepper = keys
    remote = tmp_path / "r.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remote)], check=True)
    led = ST.Store(workdir=tmp_path / "w", remote=str(remote), run_id="1", commit="c" * 40).open()
    days = _weekdays(260 + 5 * 30)
    rng = np.random.default_rng(4)
    full = {"XB-1": rng.normal(0.003, 0.006, len(days)), "XB-2": rng.normal(0.0, 0.006, len(days))}
    fams = [{"family": "F1", "members": [{"executable": "XB-1", "hypothesis": "h1"}]},
            {"family": "F2", "members": [{"executable": "XB-2", "hypothesis": "h2"}]}]
    startup = {x: {"dates": [d.isoformat() for d in days[:260]], "net": v[:260].round(10).tolist()}
               for x, v in full.items()}
    fac = {"dates": [d.isoformat() for d in days[:260]], "returns": {"carry": [0.001] * 260}}
    fr = ER.freeze_record("AB-0001", days[259].isoformat() + "T21:00:00Z", fams, 0, startup, fac,
                          core_factors=ER.core_factor_record([{"id": "carry"}]))
    led.write([ES.freeze_intent(fr)], "freeze AB-0001")
    assert "values" not in led.of_type("eprocess_freeze")[0]["payload"]          # sealed

    def night(asof):
        n = sum(1 for d in days if d <= asof - timedelta(days=1))            # captures up to the night before
        series = {x: ([d.isoformat() for d in days[:n]], v[:n]) for x, v in full.items()}
        its, counts = ES.weekly_intents(ES.freezes_from(led.of_type), series, asof, have=led.get)
        res = led.write(its, f"eprocess {asof}") if its else {"appended": 0}
        return res, counts

    first = days[260 + 5 * 10]                                                   # 10 forward weeks in
    r1, c1 = night(first)
    assert r1["appended"] == 2 * (c1["weeks_due"] // 2) + c1["elond_due"] + c1["coverage_decided"] > 0
    assert c1["weeks_pending"] > 0 and set(c1) == {"weeks_due", "weeks_pending", "elond_due", "families",
                                                   "families_waiting", "families_stopped", "conflicts",
                                                   "startup_mismatch", "coverage_decided", "series_missing",
                                                   "elond_skipped", "elond_stopped"}
    assert c1["families_waiting"] == 0 and c1["conflicts"] == 0 and c1["coverage_decided"] == 2
    r2, c2 = night(first)                                                        # a replayed night
    assert r2["appended"] == 0
    later = days[-1] + timedelta(days=8)
    r3, c3 = night(later)
    assert r3["appended"] > 0 and c3["weeks_due"] > c1["weeks_due"]
    recs = led.of_type("eprocess_week")
    assert all("sealed" in r["payload"] and "values" not in r["payload"] for r in recs)
    # the custodian opens everything and recomputes it from the opened daily values
    opened_weeks: dict = {}
    for r in recs:
        o = seal.open_values(r["payload"], priv, pepper)
        opened_weeks.setdefault(o["family"], []).append(o["components"])
    opened_elond = [seal.open_values(r["payload"], priv, pepper) for r in led.of_type("eprocess_elond")]
    for fam in opened_weeks:
        opened_weeks[fam].sort(key=lambda s: next(iter(s.values()))["week"])
    n = sum(1 for d in days if d <= later - timedelta(days=1))
    dd, net, _, _ = ES._days_and_net({x: ([d.isoformat() for d in days[:n]], v[:n]) for x, v in full.items()})
    again = {}
    again.update(ER.week_records(fr, dd, net))
    due_weeks = {f: [s for s in w if ES.due(next(iter(s.values()))["last_day"], later)] for f, w in again.items()}
    assert ER._same(due_weeks, opened_weeks)
    path = [p for p in ER.elond_path([fr], again)]
    assert ER._same([p for p in path if p["week_index"] < len(opened_elond)], opened_elond)


def test_unsealed_writes_are_refused_outside_a_rehearsal():
    seal.disable()
    days = _weekdays(300)
    fams = [{"family": "F", "members": [{"executable": "X", "hypothesis": "h"}]}]
    st = {"X": {"dates": [d.isoformat() for d in days[:260]], "net": [0.0] * 260}}
    with ER.rehearsal():
        fr = ER.freeze_record("AB-1", days[259].isoformat() + "T21:00:00Z", fams, 0, st, {}, unhedged_for_life=True)
    series = {"X": ([d.isoformat() for d in days], np.zeros(len(days)))}
    with pytest.raises(seal.SealError):
        ES.weekly_intents([fr], series, days[-1] + timedelta(days=30))


def test_the_runner_hook_patch_still_applies_cleanly(tmp_path):
    """docs/manhattan/ops/drafts/runner-eprocess-step.patch is kept unapplied (runner.py is shared with N1, 03-D27).
    It applies after access-startup-state.patch, so both must keep applying in that order to the current files, or
    reverse in the reverse order once N1's merge has applied them (review U9)."""
    from test_manhattan_ops_startup_state import patches_apply_in_order
    patches_apply_in_order(tmp_path)


# ------------------------------------------------------------------ chat 04's review E1-E5 (accepted by master)

def _fr(batch, fams, days_start, enrol_day, prior=0, n=260):
    st = {m["executable"]: {"dates": [d.isoformat() for d in days_start[:n]], "net": [0.0] * n}
          for f in fams for m in f["members"]}
    with ER.rehearsal():
        return ER.freeze_record(batch, enrol_day.isoformat() + "T21:00:00Z", fams, prior, st, {},
                                unhedged_for_life=True)


def _night(freezes, series, asof, have=None):
    with ER.rehearsal():
        return ES.weekly_intents(freezes, series, asof, have=have)


def test_e1_each_family_runs_on_its_own_calendar_and_a_later_batch_changes_nothing():
    rng = np.random.default_rng(11)
    days = _weekdays(260 + 5 * 60)
    foreign = [d for k, d in enumerate(days) if k % 9 != 4]                 # another market's holidays
    x1 = rng.normal(0.002, 0.006, len(days))
    x2 = rng.normal(0.002, 0.006, len(foreign))
    f1 = [{"family": "F1", "members": [{"executable": "X1", "hypothesis": "h"}]}]
    f2 = [{"family": "F2", "members": [{"executable": "X2", "hypothesis": "h"}]}]
    b1 = _fr("B1", f1, days, days[259])
    b2 = _fr("B2", f2, foreign, days[259 + 5 * 5], prior=1)
    asof = days[-1] + timedelta(days=8)
    s1 = {"X1": ([d.isoformat() for d in days], x1)}
    s12 = {**s1, "X2": ([d.isoformat() for d in foreign], x2)}
    alone, _ = _night([b1], s1, asof)
    both, c = _night([b1, b2], s12, asof)
    week = lambda its, fam: {i.key: i.payload["payload_sha256"] for i in its if i.type == "eprocess_week"  # noqa
                             and i.key[1] == fam}
    assert week(alone, "F1") == week(both, "F1") and week(both, "F2")     # B2 never rewrites F1's records
    assert c["families_waiting"] == 0
    dd, net, cal, _ = ES._days_and_net(s12)
    recs = ER.week_records(b2, dd, net, calendars=cal)["F2"]
    assert all(r["h"]["vr_window_recorded"] == 252 for r in recs if not r["h"]["open"])   # holidays are no gaps
    assert any(r["h"]["bet"] for r in recs) and not any(r["h"]["open"] for r in recs)


def test_e1_members_on_different_calendars_average_over_those_trading():
    days = [d.isoformat() for d in _weekdays(20)]
    fam = {"family": "F", "members": [{"executable": "A", "hypothesis": "h"},
                                      {"executable": "B", "hypothesis": "h"}]}
    net = {"A": np.full(20, 0.01), "B": np.full(20, 0.03)}
    tr = {"A": np.ones(20, bool), "B": np.array([k % 2 == 0 for k in range(20)])}
    comp = ER.family_components(days, fam["members"], net, trading=tr)["h"]
    assert np.allclose(comp[0::2], 0.02) and np.allclose(comp[1::2], 0.01)   # B not trading: A alone
    net["A"][3] = np.nan
    assert np.isnan(ER.family_components(days, fam["members"], net, trading=tr)["h"][3])   # nobody recorded


def test_e2_a_late_value_never_rewrites_a_due_week_and_a_changed_record_is_a_conflict(tmp_path):
    rng = np.random.default_rng(5)
    days = _weekdays(260 + 5 * 20)
    x = rng.normal(0.002, 0.006, len(days))
    b = _fr("B1", [{"family": "F", "members": [{"executable": "X", "hypothesis": "h"}]}], days, days[259])
    ds = [d.isoformat() for d in days]
    seen = [d.isoformat() for d in days]                       # on time: seen the evening of the day
    late_i = 260 + 5 * 3 + 2                                  # forward week 3, Wednesday
    seen_late = list(seen)
    seen_late[late_i] = (days[late_i] + timedelta(days=20)).isoformat()    # seen after week 3 was due
    asof = days[-1] + timedelta(days=8)
    on, _ = _night([b], {"X": (ds, x, seen)}, asof)
    lt, _ = _night([b], {"X": (ds, x, seen_late)}, asof)
    with ER.rehearsal():
        dd, net, cal, sn = ES._days_and_net({"X": (ds, x, seen_late)})
        w_late = ER.week_records(b, dd, net, calendars=cal, seen=sn)["F"]
        w_on = ER.week_records(b, dd, net, calendars=cal)["F"]
    i3 = next(k for k, w in enumerate(w_on) if w["h"]["first_day"] == days[260 + 15].isoformat())
    assert w_late[i3]["h"]["recorded_days"] == 4 and w_on[i3]["h"]["recorded_days"] == 5
    tgt = next(k for k, w in enumerate(w_late) if ER._due_day(w["h"]["last_day"]) >= seen_late[late_i])
    assert tgt > i3 and np.isclose(w_late[tgt]["h"]["P_w"], w_on[tgt]["h"]["P_w"] + x[late_i])
    assert all(np.isclose(w_late[k]["h"]["P_w"], w_on[k]["h"]["P_w"]) for k in range(len(w_on)) if k not in (i3, tgt))
    # a week written on a night before the late value arrived is never rewritten by it
    night1 = days[late_i] + timedelta(days=10)                 # week 3 due, the value not yet seen
    n1 = sum(1 for d in days if d < night1)
    early, _ = _night([b], {"X": (ds[:n1], np.where(np.arange(n1) == late_i, np.nan, x[:n1]), seen[:n1])}, night1)
    k3 = ("eprocess_week", "F", w_on[i3]["h"]["last_day"])
    assert {i.key: i.payload["payload_sha256"] for i in early}[k3] == \
        {i.key: i.payload["payload_sha256"] for i in lt}[k3]
    # a stored record whose recomputation differs is written again (a conflict), never skipped
    remote = tmp_path / "r.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remote)], check=True)
    led = ST.Store(workdir=tmp_path / "w", remote=str(remote), run_id="1", commit="c" * 40).open()
    with ER.rehearsal():
        led.write(on, "night")
        again, c = ES.weekly_intents([b], {"X": (ds, x, seen)}, asof, have=led.get)
        assert again == [] and c["conflicts"] == 0                           # same digests: nothing to write
        bent = x.copy()
        bent[260 + 2] += 0.01                                               # a stored week's input changed
        diff, c = ES.weekly_intents([b], {"X": (ds, bent, seen)}, asof, have=led.get)
        assert c["conflicts"] >= 1 and diff
        res = led.write(diff, "night again")
    assert res["conflict"] >= 1 and led.of_type("conflict")


def test_e3_e4_g3_coverage_is_decided_once_at_the_first_test_weeks_due_day():
    """E3: a missing member never raises. G3 (decided by master): coverage is decided once, by the values first
    seen by the first test week's due day; a member still short then gets the burn-in fallback on a public
    eprocess_coverage record, and its family never waits again. A family whose member has no series tonight
    writes nothing (waiting) and enters e-LOND idle."""
    rng = np.random.default_rng(6)
    days = _weekdays(260 + 5 * 20)
    ds = [d.isoformat() for d in days]
    fams = [{"family": "F", "members": [{"executable": "A", "hypothesis": "h"},
                                        {"executable": "B", "hypothesis": "h"}]}]
    b = _fr("B1", fams, days, days[259])
    a = rng.normal(0.002, 0.006, len(days))
    short = {"A": (ds, a), "B": (ds[200:], a[200:])}                         # 60 start-up days only
    before = days[260 + 4]                                                    # the first test week is not due yet
    its, c = _night([b], short, before)
    assert its == [] and c["families_waiting"] == 1 and c["coverage_decided"] == 0
    asof = days[-1] + timedelta(days=8)
    two = _fr("B3", fams + [{"family": "G", "members": [{"executable": "C", "hypothesis": "g"}]}], days, days[259])
    its, c = _night([two], {"A": (ds, a), "C": (ds, a)}, asof)              # B is missing: no KeyError
    assert c["families_waiting"] == 1 and not any(i.type == "eprocess_week" and i.key[1] == "F" for i in its)
    assert any(i.type == "eprocess_elond" for i in its)                       # F idle in e-LOND, not blocking
    with ER.rehearsal():
        step = [i for i in its if i.type == "eprocess_elond"][-1].payload["values"]
    assert step["wealth"]["F"] == 1.0 and step["guard"]["F"] is False
    its, c = _night([b], short, asof)                                         # decided short: burn-in fallback
    cov = [i for i in its if i.type == "eprocess_coverage"]
    assert c["families_waiting"] == 0 and cov[0].payload["burn_in"] == ["h", "portfolio"]
    weeks = [i for i in its if i.type == "eprocess_week"]
    assert weeks and not any(w.payload["values"]["components"]["h"]["bet"] for w in weeks)
    its, c = _night([b], {"A": (ds, a), "B": (ds, a)}, asof)
    cov = [i for i in its if i.type == "eprocess_coverage"]
    assert cov[0].payload["burn_in"] == [] and c["elond_due"] > 0
    with ER.rehearsal():                                                      # a burn-in declared at the freeze
        burn = ER.freeze_record("B2", ds[259] + "T21:00:00Z", fams, 0,
                                {"A": {"dates": ds[:260], "net": [0.0] * 260}, "B": {"dates": ds[:60], "net": [0.0] * 60}},
                                {}, unhedged_for_life=True)
    assert burn["families"][0]["burn_in"]["h"] is True
    its, c = _night([burn], short, asof)
    assert c["families_waiting"] == 0 and its


def test_e5_freezes_are_ordered_by_enrolment_not_by_id_string():
    days = _weekdays(300)
    mk = lambda b, fam, day, prior: _fr(b, [{"family": fam, "members": [{"executable": fam, "hypothesis": "h"}]}],  # noqa
                                         days, day, prior)
    b2, b10, b3 = mk("B2", "F2", days[10], 0), mk("B10", "F10", days[50], 1), mk("B3", "F3", days[50], 2)
    recs = [{"payload": x} for x in (b10, b3, b2)]
    assert [f["batch"] for f in ES.freezes_from(lambda t: recs)] == ["B2", "B10", "B3"]   # time, then j_first


def test_h1b_a_configuration_missing_an_enrolled_members_needs_is_named():
    """Review H1b (decided by master): an enrolled member whose executable is not in tonight's manifests, or whose
    sources the configuration omits, is named, so that the runner refuses the night instead of skipping it."""
    from types import SimpleNamespace as NS
    days = _weekdays(300)
    fams = [{"family": "F", "members": [{"executable": "XB-1", "hypothesis": "h"},
                                        {"executable": "XB-2", "hypothesis": "h"},
                                        {"executable": "XB-3", "hypothesis": "h"}]}]
    fr = _fr("B1", fams, days, days[259])
    exes = {"XB-1": NS(universe=NS(sources=("fred_h10",))), "XB-2": NS(universe=NS(sources=("fred_h10", "synthetic")))}
    assert ES.config_problems([fr], exes, ("fred_h10",)) == {"XB-2": "sources not configured: synthetic",
                                                             "XB-3": "not in the batch manifests"}
    exes["XB-3"] = exes["XB-1"]
    assert ES.config_problems([fr], exes, ("fred_h10", "synthetic")) == {}
