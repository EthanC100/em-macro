"""Worker chat 04's review of chat 03's weekly e-process step (``manhattan/ops/eprocess_step.py`` and the runner patch,
``claude/m03-data-fills`` at e8c4f27; findings in ``docs/manhattan/EPROCESS_STEP_REVIEW.md``).

Skips where the step is absent (this branch). Each test was a **strict xfail** encoding a fix; it failed at
e8c4f27. Chat 03 removed the xfails at the fix (all four pass); the E2 test passes each day's first-seen day, the
interface of the fix (marked in the test). Synthetic returns only; records are built in a rehearsal (unsealed) so the
test can read them, which changes no computed number.
"""
from __future__ import annotations

from datetime import date, timedelta

import numpy as np
import pytest

ES = pytest.importorskip("manhattan.ops.eprocess_step")
from manhattan.ops import eprocess_record as ER          # noqa: E402


def _weekdays(start: date, end: date) -> list[date]:
    out, d = [], start
    while d <= end:
        if d.weekday() < 5:
            out.append(d)
        d += timedelta(days=1)
    return out


DAYS = _weekdays(date(2026, 1, 5), date(2029, 6, 29))
FREEZE = 300                                              # index of the freeze day: 300 start-up days before it


def _freeze(execs: list[str], batch="AB-0001", prior=0) -> dict:
    fams = [{"family": f"F-{x}", "members": [{"executable": x, "hypothesis": "h"}]} for x in execs]
    startup = {x: {"dates": [d.isoformat() for d in DAYS[:FREEZE]], "net": [0.001] * FREEZE} for x in execs}
    with ER.rehearsal():
        return ER.freeze_record(batch, DAYS[FREEZE - 1].isoformat() + "T21:00:00Z", fams, prior, startup, {},
                                unhedged_for_life=True)


def _bets(intents, family):
    out = {}
    for it in intents:
        if it.type == "eprocess_week" and it.payload["family"] == family:
            snap = it.payload["values"]["components"]["portfolio"]
            out[snap["last_day"]] = (snap["bet"], round(snap["wealth"], 12))
    return out


RNG = np.random.default_rng(11)
A = RNG.normal(0.0015, 0.006, len(DAYS))
B = RNG.normal(0.0, 0.006, len(DAYS))
ASOF = DAYS[-1] + timedelta(days=10)


def test_another_calendar_does_not_change_a_familys_weeks():
    holiday = {i for i in range(len(DAYS)) if i % 37 == 5}           # days A's exchange is closed, B's open
    a_dates = [d.isoformat() for i, d in enumerate(DAYS) if i not in holiday]
    a_vals = np.array([v for i, v in enumerate(A) if i not in holiday])
    fa, fb = _freeze(["XA"]), _freeze(["XB"], batch="AB-0002", prior=1)
    with ER.rehearsal():
        alone, _ = ES.weekly_intents([fa], {"XA": (a_dates, a_vals)}, ASOF)
        both, _ = ES.weekly_intents([fa, fb], {"XA": (a_dates, a_vals),
                                               "XB": ([d.isoformat() for d in DAYS], B)}, ASOF)
    bets_alone = _bets(alone, "F-XA")
    assert any(b for b, _ in bets_alone.values())                     # alone, the family bets
    assert _bets(both, "F-XA") == bets_alone                          # another family's calendar changes nothing


def test_a_late_value_never_rewrites_a_due_week():
    fa = _freeze(["XA"])
    late = FREEZE + 40                                                  # a forward day, missing on night 1
    night1 = A.copy()
    night1[late] = np.nan
    asof1 = DAYS[late] + timedelta(days=30)                             # its week is due on night 1
    n1 = sum(1 for d in DAYS if d < asof1)
    n2 = n1 + 5
    with ER.rehearsal():
        i1, _ = ES.weekly_intents([fa], {"XA": ([d.isoformat() for d in DAYS[:n1]], night1[:n1])}, asof1)
        # chat 03 (E2 fix): the step learns lateness from each day's first-seen day, which the runner passes
        # (eprocess_step.seen_days, as forward.plan's pit_available); here the late value is first seen after
        # night 1, every other value on its own day
        seen = [d.isoformat() for d in DAYS[:n2]]
        seen[late] = (asof1 + timedelta(days=3)).isoformat()
        i2, _ = ES.weekly_intents([fa], {"XA": ([d.isoformat() for d in DAYS[:n2]], A[:n2], seen)},
                                  asof1 + timedelta(days=7))
    w1, w2 = _bets(i1, "F-XA"), _bets(i2, "F-XA")
    assert {k: v for k, v in w2.items() if k in w1} == w1


def test_a_member_without_a_series_tonight_is_missing_not_a_crash():
    fa = _freeze(["XA", "XB"])
    with ER.rehearsal():
        its, _ = ES.weekly_intents([fa], {"XA": ([d.isoformat() for d in DAYS], A)}, ASOF)
    assert isinstance(its, list)


def test_no_records_are_written_without_the_start_up_window():
    """Chat 03, after master's G3 decision (STARTUP_STATE_REVIEW, last section): E4's "write nothing" became
    "decide coverage once". With only the forward window, the family is decided short at its first test week's due
    day: the burn-in fallback (C9 rule 4) is recorded on a public eprocess_coverage record, and its burn-in weeks
    place no bet. The runner does not run the step at all while the start-up window is off (U2)."""
    from manhattan.ops import startup_state as SS
    fa = _freeze(["XA"])
    fwd = [d.isoformat() for d in DAYS[FREEZE:]]
    with ER.rehearsal():
        its, _ = ES.weekly_intents([fa], {"XA": (fwd, A[FREEZE:])}, ASOF)
    cov = [i for i in its if i.type == "eprocess_coverage"]
    assert len(cov) == 1 and cov[0].payload["burn_in"] == ["h", "portfolio"]
    burn = [i.payload["values"]["components"]["portfolio"] for i in its if i.type == "eprocess_week"]
    burn = [w for w in burn if w.get("burn_in")]
    assert burn and not any(w["bet"] for w in burn)
    with pytest.raises(SS.StartupStateError):
        SS.series(None, DAYS[FREEZE], DAYS[FREEZE + 1])                  # no e-process series while the flag is off
