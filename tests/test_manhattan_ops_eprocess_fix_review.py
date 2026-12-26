"""Chat 04's review of chat 03's E1-E5 fix of the weekly e-process step (claude/m03-data-fills @ 6d07f1b, fixes in
c31a8ea). Findings G1-G3 and the answers to master's four questions are in docs/manhattan/STARTUP_STATE_REVIEW.md
(section "E1-E5 fix").

Skips where the step is absent (this branch). G1-G3 were strict xfails at 6d07f1b, and H1-H2 at 21fd6ae; chat 03
removed the marks at the fixes (G2 and H1 adapted to master's H1/H2 decisions, marked in the tests). The control documents that the E2 test
still catches the original bug. Synthetic returns only; records are built in a rehearsal (unsealed)."""
from __future__ import annotations

import math
from datetime import date, timedelta

import numpy as np
import pytest

ES = pytest.importorskip("manhattan.ops.eprocess_step")
from manhattan.ops import eprocess_record as ER  # noqa: E402

if not hasattr(ER, "late_shift"):
    pytest.skip("the E1-E5 fix (c31a8ea) is not on this branch", allow_module_level=True)


def _weekdays(start: date, end: date) -> list[date]:
    out, d = [], start
    while d <= end:
        if d.weekday() < 5:
            out.append(d)
        d += timedelta(days=1)
    return out


DAYS = _weekdays(date(2026, 1, 5), date(2028, 6, 30))
ISO = [d.isoformat() for d in DAYS]
FREEZE = 300
RNG = np.random.default_rng(5)
A = RNG.normal(0.0015, 0.006, len(DAYS))


def _freeze(execs, batch="AB-0001"):
    fams = [{"family": f"F-{x}", "members": [{"executable": x, "hypothesis": "h"}]} for x in execs]
    startup = {x: {"dates": ISO[:FREEZE], "net": [0.001] * FREEZE} for x in execs}
    with ER.rehearsal():
        return ER.freeze_record(batch, ISO[FREEZE - 1] + "T21:00:00Z", fams, 0, startup, {}, unhedged_for_life=True)


def _due(i: int) -> date:
    return DAYS[i] + timedelta(days=7)


def _week_last(n_weeks_after_freeze: int) -> int:
    wk = ER.weeks_of(ISO)
    return wk[ER.first_test_week(ISO, ISO[FREEZE - 1]) + n_weeks_after_freeze][-1]


class _Store:
    def __init__(self):
        self.rec = {}

    def get(self, key):
        return self.rec.get(tuple(key))

    def write(self, intents):
        for it in intents:
            self.rec.setdefault(tuple(it.key), {"payload": it.payload})


def test_g0_control_the_e2_test_still_catches_the_original_bug():
    """Master's question 1. Without first-seen days (the old interface) a late value is recomputed into its due
    week; with them it is not. So the E2 test, which now passes first-seen days, still fails if the step ignores
    them."""
    fa = _freeze(["XA"])
    late = _week_last(10) - 2                                   # a forward day, missing on night 1
    n1 = _week_last(12) + 1
    asof1 = _due(_week_last(11))                                 # the late day's week is due on night 1
    night1 = A.copy()
    night1[late] = np.nan
    seen = list(ISO)
    seen[late] = (asof1 + timedelta(days=3)).isoformat()
    with ER.rehearsal():
        i1, _ = ES.weekly_intents([fa], {"XA": (ISO[:n1], night1[:n1])}, asof1)
        old, _ = ES.weekly_intents([fa], {"XA": (ISO[:n1 + 5], A[:n1 + 5])}, asof1 + timedelta(days=7))
        new, _ = ES.weekly_intents([fa], {"XA": (ISO[:n1 + 5], A[:n1 + 5], seen[:n1 + 5])}, asof1 + timedelta(days=7))

    def bets(its):
        return {it.payload["week_last_day"]: it.payload["values"]["components"]["portfolio"]["wealth"]
                for it in its if it.type == "eprocess_week"}
    b1, bo, bn = bets(i1), bets(old), bets(new)
    assert {k: v for k, v in bo.items() if k in b1} != b1          # the old interface rewrites a due week
    assert {k: v for k, v in bn.items() if k in b1} == b1          # first-seen days keep it


def test_g1_a_late_whole_week_is_scaled_once():
    """3.1 section 6.6: a gap of k weeks enters as one period with scale s·sqrt(k). Here every day of one forward
    week is first seen after the week was due. late_shift moves the five values into the next week (mult 6 on its
    first day) AND the emptied week is open, so weeks_spanned = 2: s_w = s_d·sqrt(10)·sqrt(2), not s_d·sqrt(10)."""
    fam = {"family": "F", "enrolment_time": ISO[FREEZE - 1], "burn_in": {},
           "members": [{"executable": "X", "hypothesis": "h", "weight": 1.0}]}
    fr = {"families": [fam]}
    wk = ER.weeks_of(ISO)
    W = ER.first_test_week(ISO, ISO[FREEZE - 1]) + 10
    seen = list(ISO)
    for i in wk[W]:
        seen[i] = (DAYS[wk[W][-1]] + timedelta(days=9)).isoformat()   # after W's due day, before W+1's
    late = ER.week_records(fr, ISO, {"X": A}, None, seen={"X": seen})["F"]
    on_time = ER.week_records(fr, ISO, {"X": A}, None)["F"]
    pick = lambda out: next(s["portfolio"] for s in out if s["portfolio"]["first_day"] == ISO[wk[W + 1][0]])  # noqa
    ratio = pick(late)["s_w"] / pick(on_time)["s_w"]
    assert abs(ratio - math.sqrt(2)) < 0.15, f"s_w ratio {ratio:.3f}; ten days of returns need sqrt(2) = 1.414"


def test_g2_no_later_week_is_built_on_a_rejected_week():
    """Master's question 3. The Store keeps the stored week and appends a conflict (store._append_local), but the
    step recomputes every week from tonight's series; it never reads the sealed stored week. Every later week and
    e-LOND step is then built on the rejected version, and verify_weeks cannot reproduce the stored chain. After a
    conflict the family (and e-LOND) should stop until the custodian resolves it."""
    fa = _freeze(["XA"])
    st = _Store()
    n1 = _week_last(12) + 1
    asof1 = _due(_week_last(11))
    with ER.rehearsal():
        i1, _ = ES.weekly_intents([fa], {"XA": (ISO[:n1], A[:n1], ISO[:n1])}, asof1, have=st.get)
    st.write(i1)
    moved = A.copy()
    moved[_week_last(5) - 1] += 0.01                            # an on-time value of a stored week differs tonight
    n2 = _week_last(16) + 1
    with ER.rehearsal():
        i2, c = ES.weekly_intents([fa], {"XA": (ISO[:n2], moved[:n2], ISO[:n2])}, _due(_week_last(15)),
                                  have=st.get)
    assert c["conflicts"] > 0
    stored_last = max(it.payload["week_last_day"] for it in i1 if it.type == "eprocess_week")
    # chat 03, after master's H2 decision: the family is held at its last matching week on a public eprocess_stop
    # record; no later week of it is written, and e-LOND continues on the held state (wealth held, no guard)
    later = [it for it in i2 if it.type == "eprocess_week" and it.payload["week_last_day"] > stored_last]
    assert later == [], f"{len(later)} later records built on the rejected week"
    stops = [it.payload for it in i2 if it.type == "eprocess_stop"]
    assert len(stops) == 1 and stops[0]["family"] == "F-XA" and stops[0]["reason"] == "conflict"
    held = [it.payload["values"] for it in i2 if it.type == "eprocess_elond"
            and it.payload["week_last_day"] > stored_last]
    assert held and all(step["guard"]["F-XA"] is False for step in held)
    assert len({step["wealth"]["F-XA"] for step in held}) == 1                  # wealth held, no new bet
    # the held wealth is the STORED week k-1's family wealth (chat 04's probe: 1.06622), never a reset to 1
    k = stops[0]["week"]
    prev = [it.payload["values"]["components"] for it in i1 if it.type == "eprocess_week"
            and next(iter(it.payload["values"]["components"].values()))["week"] == k - 1]
    assert len(prev) == 1
    stored = float(np.mean([c["wealth"] for c in prev[0].values()]))
    assert stored != 1.0 and all(abs(step["wealth"]["F-XA"] - stored) < 1e-9 for step in held)


def test_g3_one_waiting_family_does_not_block_e_lond_for_ever():
    """Master's question 4. F-XB's member never appears in the series (its predictions failed, say). E4 writes
    nothing for F-XB, and while any family waits no e-LOND step is written, so F-XA's evidence never reaches
    e-LOND. A year after the freeze some e-LOND step should exist (bound: decide coverage once, by the first test
    week's due day, and give a family still short the burn-in fallback)."""
    fr = _freeze(["XA", "XB"])
    with ER.rehearsal():
        its, c = ES.weekly_intents([fr], {"XA": (ISO, A, ISO)}, DAYS[FREEZE] + timedelta(days=365))
    assert any(it.type == "eprocess_week" for it in its)            # F-XA's own weeks are written
    assert c["families_waiting"] == 1
    assert any(it.type == "eprocess_elond" for it in its), "no e-LOND step a year after the freeze"


# ------------------------------------------------- confirm review of 21fd6ae (STARTUP_STATE_REVIEW, section H)

def _two_families_stored(nights):
    """Night 1: F-XA and F-XB written into a store. Then ``nights``: [(days after night 1, series builder)]. Returns
    the store and, per later night, the e-LOND step keys that are new (not stored before that night)."""
    B = np.random.default_rng(9).normal(0.001, 0.006, len(DAYS))
    fr = _freeze(["XA", "XB"])
    st = _Store()
    n1 = _week_last(20) + 1
    a1 = _due(_week_last(19))
    with ER.rehearsal():
        i1, _ = ES.weekly_intents([fr], {"XA": (ISO[:n1], A[:n1], ISO[:n1]), "XB": (ISO[:n1], B[:n1], ISO[:n1])},
                                  a1, have=st.get)
    st.write(i1)
    new = []
    for extra, build in nights:
        n = _week_last(20 + extra // 7) + 1
        with ER.rehearsal():
            its, _ = ES.weekly_intents([fr], build(n, B), a1 + timedelta(days=extra), have=st.get)
        new.append([it.key for it in its if it.type == "eprocess_elond" and st.get(it.key) is None])
        st.write(its)
    return new


def test_h1_a_member_that_drops_out_later_does_not_stall_e_lond():
    """F-XB's member has a series on night 1 (its weeks and the e-LOND steps are stored), then its captures stop
    (its instrument stops trading). Chat 03, after master's H1 decision: the runner computes every enrolled member's
    series every night from the captures, so the member is still in the series, with no new value (missing days,
    3.1 section 6.6). F-XA keeps recording, and new e-LOND steps are written."""
    def dropped(n, B):
        b = B[:n].copy()
        b[_week_last(20) + 1:] = np.nan                                   # no capture after night 1
        return {"XA": (ISO[:n], A[:n], ISO[:n]), "XB": (ISO[:n], b, ISO[:n])}
    new = _two_families_stored([(k, dropped) for k in (30, 60, 90)])
    assert any(new), "no new e-LOND step in 90 days after F-XB's member dropped out"


def test_h1_a_series_that_fails_to_compute_pauses_e_lond_with_an_alarm():
    """A member whose series is absent tonight although its family has stored weeks: the computation failed. That
    night's e-LOND step is skipped with an alarm (series_missing), nothing conflicts, and the next night with the
    series resumes."""
    B = np.random.default_rng(9).normal(0.001, 0.006, len(DAYS))
    fr = _freeze(["XA", "XB"])
    st = _Store()
    n1 = _week_last(20) + 1
    a1 = _due(_week_last(19))
    with ER.rehearsal():
        st.write(ES.weekly_intents([fr], {"XA": (ISO[:n1], A[:n1], ISO[:n1]), "XB": (ISO[:n1], B[:n1], ISO[:n1])},
                                   a1, have=st.get)[0])
        n2 = _week_last(24) + 1
        its, c = ES.weekly_intents([fr], {"XA": (ISO[:n2], A[:n2], ISO[:n2])}, a1 + timedelta(days=28),
                                   have=st.get)
        assert c["series_missing"] == 1 and c["elond_skipped"] == 1 and c["conflicts"] == 0
        assert not any(it.type == "eprocess_elond" for it in its)
        its, c = ES.weekly_intents([fr], {"XA": (ISO[:n2], A[:n2], ISO[:n2]), "XB": (ISO[:n2], B[:n2], ISO[:n2])},
                                   a1 + timedelta(days=28), have=st.get)
    assert c["series_missing"] == 0 and any(it.type == "eprocess_elond" for it in its)


def test_h2_one_familys_conflict_does_not_stop_e_lond_for_the_others():
    """G2's stop, as built, is global. The narrower proposal: the conflicted family is frozen from the conflicting
    week at its previous week's state (certified equal to the stored one, because every earlier week's digest
    matched tonight), on a public stop record, and e-LOND continues for everyone."""
    def moved(n, B):
        a = A.copy()
        a[_week_last(5) - 1] += 0.01                          # an on-time value of a stored F-XA week differs
        return {"XA": (ISO[:n], a[:n], ISO[:n]), "XB": (ISO[:n], B[:n], ISO[:n])}
    new = _two_families_stored([(k, moved) for k in (30, 60, 90)])
    assert any(new), "no new e-LOND step in 90 days after one family's conflict"
