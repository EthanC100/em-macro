"""Chat 04's review of chat 03's E1-E5 fix of the weekly e-process step (claude/m03-data-fills @ 6d07f1b, fixes in
c31a8ea). Findings G1-G3 and the answers to master's four questions are in docs/manhattan/STARTUP_STATE_REVIEW.md
(section "E1-E5 fix").

Skips where the step is absent (this branch). G1-G3 are strict xfails at 6d07f1b: when one is fixed, its test
passes and the strict mark fails the run, so the fix must remove the mark. The control documents that the E2 test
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


@pytest.mark.xfail(strict=True, reason="G1: a whole week that arrives late is counted twice in its scale: the late "
                                       "days add to mult and the open week adds sqrt(weeks spanned)")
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


@pytest.mark.xfail(strict=True, reason="G2: after a conflict the step keeps writing later weeks and e-LOND steps "
                                       "built on the recomputed week, not on the stored one")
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
    later = [it for it in i2 if it.type in ("eprocess_week", "eprocess_elond")
             and it.payload["week_last_day"] > stored_last]
    assert later == [], f"{len(later)} later records built on the rejected week"


@pytest.mark.xfail(strict=True, reason="G3: one family whose start-up never arrives blocks every e-LOND step, for "
                                       "every freeze, for ever")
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
