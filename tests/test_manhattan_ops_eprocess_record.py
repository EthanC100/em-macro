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


CORE = ER.core_factor_record([{"id": "carry", "definition": "synthetic test factor"}])


def fac(days):
    """A frozen-core-factor hedge window: one factor over ``days``."""
    return {"dates": list(days), "returns": {"carry": [0.001 * ((i % 7) - 3) for i in range(len(days))]}}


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
    with ER.rehearsal():
        return ER.freeze_record("B1", "2026-12-31T21:00:00Z", fams, 0, startup, factors, core_factors=CORE)


def test_the_freeze_record_holds_positions_members_weights_and_sealed_startup():
    fr = _freeze()
    assert [f["family"] for f in fr["families"]] == ["F1", "F2"]                # family-id order
    f1 = fr["families"][0]
    assert f1["gamma_position"] == {"j_first": 1, "n": 2, "r": 1, "gamma": pytest.approx(gamma([1, 2], 300).sum() / 2)}
    w = {m["executable"]: m["weight"] for m in f1["members"]}
    assert w == {"XB-1": 0.25, "XB-2": 0.25, "XB-4": 0.5} and fr["startup_days"]["XB-1"] == 260
    assert "values" in fr                                                         # unsealed in this test only
    assert fr["families"][0]["burn_in"] == {"h1": False, "h2": False, "portfolio": False}
    with pytest.raises(ValueError, match="252"):
        _freeze(100)                                                             # the hedge window is too short


def test_sealed_records_hold_no_value_and_the_custodian_opens_them():
    pytest.importorskip("cryptography")                # the runner lock's sealing dependency (R06); CI installs requirements.txt only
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
    first = None                                                     # derived from the enrolment time (R2)
    assert ER.first_test_week(days, fr["families"][0]["enrolment_time"]) == n_start // 5
    weeks = ER.week_records(fr, days, net, first)
    path = ER.elond_path(fr, weeks)
    fams = ["F1", "F2"]
    W = np.array([[p["wealth"][f] for p in path] for f in fams])
    G = np.array([[p["guard"][f] for p in path] for f in fams])
    ref = EL.run(W, G, np.zeros(2, int), 300, gammas=np.array([f["gamma_position"]["gamma"] for f in fr["families"]]))
    got = np.array([next((p["week_index"] for p in path if f in p["rejected"]), -1) for f in fams])
    assert np.array_equal(got, ref["reject_at"]) and np.array_equal([p["R"] for p in path], ref["R"])
    assert got[0] >= 51 or got[0] == -1                                   # never before the guard can hold
    assert set(weeks["F1"][0]) == {"h1", "h2", "portfolio"}
    assert ER.verify_weeks(fr, days, net, first, weeks, path)
    bad = {k: v.copy() for k, v in net.items()}
    bad["XB-4"][n_start + 7] += 0.01
    assert not ER.verify_weeks(fr, days, bad, first, weeks, path)
    with ER.rehearsal():
        rec = ER.sealed_week("F1", weeks["F1"][3])
    assert set(rec["input_sha256"]) == {"h1", "h2", "portfolio"} and rec["week_last_day"] == days[n_start + 19]
    with pytest.raises(seal.SealError):
        ER.sealed_week("F1", weeks["F1"][3])                         # outside a rehearsal: never in the clear
    with pytest.raises(ValueError, match="never a test week"):
        ER.week_records(fr, days, net, {"F1": n_start // 5 - 1, "F2": n_start // 5 - 1})   # the freeze week


def test_vr_fails_closed_on_a_gap_in_the_captures_and_start_up_days_enter_no_statistic():
    rng = np.random.default_rng(21)
    n_start, n_weeks = 260, 70
    days = _weekdays(n_start + 5 * n_weeks)
    P = rng.normal(0.0004, 0.006, len(days))
    first_week = n_start // 5
    full = ER.component_weeks(days, P, first_week)
    gap = P.copy()
    gap[n_start + 100: n_start + 103] = np.nan                       # three days with no capture
    snaps = ER.component_weeks(days, gap, first_week)
    # review E1: the VR window is the last 252 *recorded* days, so a gap in the captures never stops the bets
    assert all(s["vr_window_recorded"] == 252 and s["vr"] is not None for s in snaps if not s["open"])
    assert all(s["bet"] == f["bet"] for s, f in zip(snaps[:20], full[:20]))
    short = P.copy()
    short[:n_start - 200] = np.nan                                   # only 200 recorded start-up days
    early = ER.component_weeks(days, short, first_week)
    closed = [s for s in early if s["vr_window_recorded"] < 252]
    assert closed and all(not s["bet"] and s["vr"] is None for s in closed)      # fail-closed, never VR = 1
    assert [s["week"] for s in closed] == [s["week"] for s in early[:len(closed)]] and len(closed) == 11
    assert snaps[0]["guard"]["t"] == 1 and snaps[-1]["guard"]["t"] == n_weeks      # forward weeks only
    assert np.isclose(snaps[0]["P_w"], P[n_start:n_start + 5].sum())
    changed = P.copy()
    changed[:n_start] *= 3.0                                         # start-up values change only the state
    again = ER.component_weeks(days, changed, first_week)
    assert [a["P_w"] for a in again] == [s["P_w"] for s in full]
    assert again[0]["s_w"] != full[0]["s_w"]


def test_an_empty_week_stays_open_and_joins_the_next():
    rng = np.random.default_rng(4)
    days = _weekdays(260 + 50)
    P = rng.normal(0, 0.006, len(days))
    P[265:270] = np.nan                                              # forward week 2 has no capture at all
    snaps = ER.component_weeks(days, P, 52)
    assert snaps[1]["open"] and not snaps[1]["bet"] and snaps[2]["weeks_spanned"] == 2
    assert np.isclose(snaps[2]["s_w"] / snaps[3]["s_w"], np.sqrt(2), rtol=0.2)


def test_a_component_without_252_start_up_days_runs_a_burn_in():
    rng = np.random.default_rng(8)
    days = _weekdays(100 + 5 * 80)
    fams = [{"family": "F1", "members": [{"executable": "XB-1", "hypothesis": "h1"}]}]
    startup = {"XB-1": {"dates": days[:100], "net": rng.normal(0, 0.006, 100).tolist(),
                        "reconstructed": [True] * 40 + [False] * 60}}
    with ER.rehearsal():
        fr = ER.freeze_record("B2", "2026-05-22T21:00:00Z", fams, 15, startup, {},    # a Friday: week 20 next
                              unhedged_for_life=True)
    assert fr["families"][0]["burn_in"] == {"h1": True, "portfolio": True}
    assert fr["startup_days"] == {"XB-1": 100} and fr["startup_reconstructed_days"] == {"XB-1": 40}
    assert fr["families"][0]["gamma_position"]["j_first"] == 16
    net = {"XB-1": rng.normal(0.003, 0.006, len(days))}
    weeks = ER.week_records(fr, days, net)
    comp = [w["h1"] for w in weeks["F1"]]
    burn = [c for c in comp if c.get("burn_in")]
    assert len(burn) >= 50 and not any(c["bet"] for c in burn)       # the first 252 forward days
    assert comp[len(burn)]["guard"]["t"] == 1                         # statistics start after the burn-in


def test_one_elond_path_spans_every_freeze_on_a_calendar_clock():
    """R6: batch 2 is enrolled later; R(t−) counts batch 1's rejections, and weeks align by calendar."""
    rng = np.random.default_rng(2)
    days = _weekdays(260 + 5 * 150)
    mk = lambda fam, x: {"family": fam, "members": [{"executable": x, "hypothesis": "h"}]}   # noqa: E731
    st = lambda xs, n: {x: {"dates": days[:n], "net": [0.0] * n} for x in xs}             # noqa: E731
    with ER.rehearsal():
        b1 = ER.freeze_record("B1", days[259] + "T21:00:00Z", [mk("F1", "X1"), mk("F2", "X2")], 0,
                              st(["X1", "X2"], 260), fac(days[:260]), core_factors=CORE)
        b2 = ER.freeze_record("B2", days[259 + 5 * 40] + "T21:00:00Z", [mk("F3", "X3")], 2,
                              st(["X3"], 260), fac(days[:260]), core_factors=CORE)
    net = {"X1": rng.normal(0.01, 0.006, len(days)), "X2": rng.normal(0, 0.006, len(days)),
           "X3": rng.normal(0.01, 0.006, len(days))}
    weeks = {**ER.week_records(b1, days, net), **ER.week_records(b2, days, net)}
    path = ER.elond_path([b1, b2], weeks)
    assert path[0]["week"] == ER.week_id(days[260]) and "F3" not in path[39]["wealth"] and "F3" in path[40]["wealth"]
    r1 = next(p for p in path if "F1" in p["rejected"])
    r3 = next(p for p in path if "F3" in p["rejected"])
    assert r1["week_index"] < r3["week_index"] and r3["R"] >= 2          # F3's bar counts F1's rejection
    with pytest.raises(ValueError, match="twice"):
        ER.elond_path([b1, b1], weeks)


def test_verification_is_exact_on_decisions_and_tolerant_on_floats():
    """R7: last-bit float noise passes; a changed decision does not."""
    import copy
    rng = np.random.default_rng(5)
    fr = _freeze()
    days = _weekdays(260 + 5 * 60)
    net = {x: rng.normal(0.003, 0.006, len(days)) for x in ("XB-1", "XB-2", "XB-3", "XB-4")}
    weeks = ER.week_records(fr, days, net)
    path = ER.elond_path(fr, weeks)
    noisy = copy.deepcopy(weeks)
    for snaps in noisy["F1"]:
        for c in snaps.values():
            if "wealth" in c:
                c["wealth"] *= 1 + 1e-13
    assert ER.verify_weeks(fr, days, net, None, noisy, path)
    flipped = copy.deepcopy(weeks)
    flipped["F1"][5]["h1"]["bet"] = not flipped["F1"][5]["h1"]["bet"]
    assert not ER.verify_weeks(fr, days, net, None, flipped, path)


def test_leading_component_ties_follow_component_order():
    """R14: equal wealth before any bet: the first hypothesis leads, not the alphabetically first key."""
    snaps = {"portfolio": {"wealth": 1.0, "week": 0, "guard": {"low": 1.0}},
             "zh": {"wealth": 1.0, "week": 0, "guard": {"low": -1.0}},
             "ah": {"wealth": 1.0, "week": 0, "guard": {"low": 1.0}}}
    assert ER._component_order(snaps) == ["ah", "zh", "portfolio"]
    fr = {"families": [{"family": "F", "gamma_position": {"gamma": 0.01}}]}
    assert ER.elond_path(fr, {"F": [snaps]})[0]["guard"]["F"] is True


def test_no_batch_is_frozen_before_the_core_factors_without_the_logged_unhedged_flag():
    days = _weekdays(300)
    fams = [{"family": "F", "members": [{"executable": "X", "hypothesis": "h"}]}]
    st = {"X": {"dates": days[:260], "net": [0.0] * 260}}
    with ER.rehearsal():
        with pytest.raises(ValueError, match="core factors"):
            ER.freeze_record("B", "2026-12-31T21:00:00Z", fams, 0, st, {})
        with pytest.raises(ValueError, match="frozen core-factor record"):
            ER.freeze_record("B", "2026-12-31T21:00:00Z", fams, 0, st, {},
                             core_factors={"definitions": ["carry"], "sha256": "0" * 64})
        with pytest.raises(ValueError, match="choose one"):
            ER.freeze_record("B", "2026-12-31T21:00:00Z", fams, 0, st, {}, core_factors=CORE, unhedged_for_life=True)
        with pytest.raises(ValueError, match="at least 252"):         # hedged on nothing: refused (U8-1 addendum)
            ER.freeze_record("B", "2026-12-31T21:00:00Z", fams, 0, st, {}, core_factors=CORE)
        with pytest.raises(ValueError, match="252"):
            ER.freeze_record("B", "2026-12-31T21:00:00Z", fams, 0, st, {"by_family": {"F": fac(days[:100])}},
                             core_factors=CORE)
        with pytest.raises(ValueError, match="at least 252"):          # a window with no factor returns
            ER.freeze_record("B", "2026-12-31T21:00:00Z", fams, 0, st, {"dates": days[:260], "returns": {}},
                             core_factors=CORE)
        ok = ER.freeze_record("B", "2026-12-31T21:00:00Z", fams, 0, st, fac(days[:260]), core_factors=CORE)
        un = ER.freeze_record("B", "2026-12-31T21:00:00Z", fams, 0, st, {}, unhedged_for_life=True)
    assert ok["core_factors_sha256"] == CORE["sha256"] and not ok["unhedged_for_life"]
    assert un["unhedged_for_life"] and un["families"][0]["unhedged_for_life"] and un["core_factors_sha256"] is None
    big = _weekdays(260 + 5 * 20)
    net = {"X": np.random.default_rng(0).normal(0, 0.006, len(big))}
    fr = {**un, "families": [{**un["families"][0], "enrolment_time": big[259]}]}
    wk = ER.week_records(fr, big, net)["F"]
    assert all(c["unhedged_for_life"] for snaps in wk for c in snaps.values())
    with ER.rehearsal():
        assert ER.sealed_week("F", wk[0])["unhedged_for_life"] is True
