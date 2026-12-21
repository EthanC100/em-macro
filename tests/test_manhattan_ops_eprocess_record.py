"""Item (13): the forward recorder stores what the weekly e-process needs (manhattan.ops.eprocess_record), and its
weekly snapshots and e-LOND path agree with chat 01's manhattan.stats implementation. Synthetic returns only."""
from __future__ import annotations

import json
from datetime import date, timedelta

import numpy as np
import pytest

from manhattan.ops import eprocess_record as ER
from manhattan.ops import seal
from manhattan.stats import elond as EL
from manhattan.stats import eprocess as EP
from manhattan.stats.schedule import gamma


def _weekdays(n, start=date(2026, 1, 5)):                  # a Monday: ISO weeks are 5-day blocks
    out, d = [], start
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += timedelta(days=1)
    return out


def test_gamma_positions_split_each_enrolment_times_total_equally():
    first = ER.gamma_positions(0, 15)
    assert {p["n"] for p in first} == {15} and [p["r"] for p in first] == list(range(1, 16))
    assert np.isclose(sum(p["gamma"] for p in first), gamma(np.arange(1, 16), 300).sum())
    assert len({round(p["gamma"], 15) for p in first}) == 1
    second = ER.gamma_positions(15, 40)
    assert second[0]["j_first"] == 16 and np.isclose(second[0]["gamma"], gamma(np.arange(16, 56), 300).mean())


def _freeze(n_days=260):
    rng = np.random.default_rng(1)
    days = _weekdays(n_days)
    fams = [{"family": "F2", "members": [{"executable": "XB-3", "hypothesis": "h3"}]},
            {"family": "F1", "members": [{"executable": "XB-1", "hypothesis": "h1"},
                                         {"executable": "XB-2", "hypothesis": "h1"},
                                         {"executable": "XB-4", "hypothesis": "h2"}]}]
    startup = {x: {"dates": days, "net": rng.normal(0, 0.006, n_days).round(8).tolist()}
               for x in ("XB-1", "XB-2", "XB-3", "XB-4")}
    factors = {"dates": days, "returns": {"carry": rng.normal(0, 0.005, n_days).round(8).tolist()}}
    return ER.freeze_record("B1", "2026-12-31T21:00:00Z", fams, 0, startup, factors)


def test_the_freeze_record_holds_positions_members_weights_and_sealed_startup():
    fr = _freeze()
    assert [f["family"] for f in fr["families"]] == ["F1", "F2"]                # family-id order
    f1 = fr["families"][0]
    assert f1["gamma_position"] == {"j_first": 1, "n": 2, "r": 1, "gamma": pytest.approx(gamma([1, 2], 300).sum() / 2)}
    w = {m["executable"]: m["weight"] for m in f1["members"]}
    assert w == {"XB-1": 0.25, "XB-2": 0.25, "XB-4": 0.5} and fr["startup_days"]["XB-1"] == 260
    assert "values" in fr                                                         # unsealed in this test only
    with pytest.raises(ValueError, match="252"):
        _freeze(100)


def test_sealed_records_hold_no_value_and_the_custodian_opens_them():
    priv, pub = seal.generate_keypair()
    pepper = "cGVwcGVyLXBlcHBlci1wZXBwZXItcGVwcGVyLXBlcHA="
    seal.configure(pub, pepper)
    try:
        fr = _freeze()
        assert "values" not in fr and "sealed" in fr
        public = json.dumps({k: v for k, v in fr.items() if k != "sealed"})
        opened0 = seal.open_values(fr, priv, pepper)
        assert not any(repr(x) in public for x in opened0["startup"]["XB-1"]["net"][:20])
        opened = seal.open_values(fr, priv, pepper)
        assert len(opened["startup"]["XB-1"]["net"]) == 260
        d = ER.day_record("2027-01-04", {"carry": 0.001})
        assert seal.open_values(d, priv, pepper) == {"factors": {"carry": 0.001}}
    finally:
        seal.disable()


def test_weekly_snapshots_agree_with_chat_01s_eprocess_on_five_day_weeks():
    rng = np.random.default_rng(7)
    n_start, n_weeks = 260, 70
    days = _weekdays(n_start + 5 * n_weeks)
    P = rng.normal(0.0004, 0.006, len(days))
    first_week = n_start // 5
    snaps = ER.component_weeks(days, P, first_week)
    ref = EP.weekly_inputs(P[None, :], n_start, n_weeks, floor=0.5 * 0.10 / np.sqrt(252))
    assert len(snaps) == n_weeks
    assert np.allclose([s["Z_w"] for s in snaps], ref["Z"][0]) and np.allclose([s["Y_w"] for s in snaps], ref["Y"][0])
    assert [s["bet"] for s in snaps] == ref["bet"][0].tolist()
    cum = EP.cumulative_log(EP.log_increments(ref["Y"], ref["bet"]))
    assert np.allclose([s["wealth"] for s in snaps], EP.wealth_paths(cum)[0, 1:])
    low = EP.guard_lower(ref["Z"])[0]
    got = np.array([np.nan if s["guard"]["low"] is None else s["guard"]["low"] for s in snaps])
    assert np.isnan(got[:51]).all() and np.allclose(got[51:], low[51:])
    nt, D = EP.tail_record(ref["Z"], ref["Y"])
    assert snaps[-1]["tail"]["N_trunc"] == nt[0] and np.isclose(snaps[-1]["tail"]["sum_Y"] - snaps[-1]["tail"]["sum_Z"], D[0])
    assert snaps[51]["guard"]["var_m"] is not None and len(snaps[0]["log_wealth"]) == 6


def test_the_hedge_uses_only_past_days_and_removes_a_constant_exposure():
    rng = np.random.default_rng(3)
    n = 900
    C = rng.normal(0, 0.01, (n, 1))
    r = 0.8 * C[:, 0] + rng.normal(0, 0.002, n)
    X = ER.hedged(r, C)
    assert np.array_equal(X[:252], r[:252]) and X[252] != r[252]        # beta = 0 until 252 days are behind it
    slope = np.polyfit(C[400:, 0], X[400:], 1)[0]
    assert 0.03 < slope < 0.12                     # the ridge keeps about 9% of the 0.8 exposure (section 2.2 (4))
    r2 = r.copy()
    r2[600:] += 1.0                                                      # a change in the future ...
    assert np.array_equal(ER.hedged(r2, C)[:600], X[:600])              # ... never moves an earlier day


def test_elond_path_matches_chat_01s_rule_and_verification_catches_a_changed_day():
    rng = np.random.default_rng(11)
    fr = _freeze()
    n_start, n_weeks = 260, 60
    days = _weekdays(n_start + 5 * n_weeks)
    net = {x: rng.normal(0.004 if x != "XB-3" else 0.0, 0.006, len(days)) for x in ("XB-1", "XB-2", "XB-3", "XB-4")}
    first = {"F1": n_start // 5, "F2": n_start // 5}
    weeks = ER.week_records(fr, days, net, first)
    path = ER.elond_path(fr, weeks)
    fams = ["F1", "F2"]
    W = np.array([[p["wealth"][f] for p in path] for f in fams])
    G = np.array([[p["guard"][f] for p in path] for f in fams])
    ref = EL.run(W, G, np.zeros(2, int), 300, gammas=np.array([f["gamma_position"]["gamma"] for f in fr["families"]]))
    got = np.array([next((p["week_index"] for p in path if f in p["rejected"]), -1) for f in fams])
    assert np.array_equal(got, ref["reject_at"]) and np.array_equal([p["R"] for p in path], ref["R"])
    assert got[0] >= 51                                                  # the strong family, once its guard can hold
    assert set(weeks["F1"][0]) == {"h1", "h2", "portfolio"}
    assert ER.verify_weeks(fr, days, net, first, weeks, path)
    bad = {k: v.copy() for k, v in net.items()}
    bad["XB-4"][n_start + 7] += 0.01
    assert not ER.verify_weeks(fr, days, bad, first, weeks, path)
    rec = ER.sealed_week("F1", weeks["F1"][3])
    assert set(rec["input_sha256"]) == {"h1", "h2", "portfolio"} and rec["week_last_day"] == days[n_start + 19]
