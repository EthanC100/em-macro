"""Worker chat 04's review of chat 03's weekly e-process step (``manhattan/ops/eprocess_step.py`` and the runner patch,
``claude/m03-data-fills`` at e8c4f27; findings in ``docs/manhattan/EPROCESS_STEP_REVIEW.md``).

Skips where the step is absent (this branch). Each test is a **strict xfail** encoding a fix; it fails at e8c4f27
and turns into a failure once fixed. Synthetic returns only; records are built in a rehearsal (unsealed) so the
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


@pytest.mark.xfail(strict=True, reason="E1: the step puts every executable on one union calendar; another "
                                       "executable's extra trading days become NaN days in this one's 252-day "
                                       "variance-ratio window, which then never holds 252 recorded days, so it never bets")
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


@pytest.mark.xfail(strict=True, reason="E2: a value first captured after its week was due is recomputed into "
                                       "that week, so the state later e-LOND steps build on differs from the week "
                                       "written (3.1 §6.6: revisions after the lag never rewrite the process); "
                                       "have() skips the key, so no conflict is ever recorded")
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
        i2, _ = ES.weekly_intents([fa], {"XA": ([d.isoformat() for d in DAYS[:n2]], A[:n2])},
                                  asof1 + timedelta(days=7))
    w1, w2 = _bets(i1, "F-XA"), _bets(i2, "F-XA")
    assert {k: v for k, v in w2.items() if k in w1} == w1


@pytest.mark.xfail(strict=True, reason="E3: a member with no series tonight raises KeyError inside the nightly "
                                       "job, after the observations were written; it should be a missing week")
def test_a_member_without_a_series_tonight_is_missing_not_a_crash():
    fa = _freeze(["XA", "XB"])
    with ER.rehearsal():
        its, _ = ES.weekly_intents([fa], {"XA": ([d.isoformat() for d in DAYS], A)}, ASOF)
    assert isinstance(its, list)


@pytest.mark.xfail(strict=True, reason="E4: with only the forward window (the patch's state today: no sealed "
                                       "start-up window yet), records are written anyway: a year of no-bet weeks, "
                                       "fixed in the append-only ledger before C9's start-up state exists")
def test_no_records_are_written_without_the_start_up_window():
    fa = _freeze(["XA"])
    fwd = [d.isoformat() for d in DAYS[FREEZE:]]
    with ER.rehearsal():
        try:
            its, _ = ES.weekly_intents([fa], {"XA": (fwd, A[FREEZE:])}, ASOF)
        except ValueError:
            return                                                       # refused: the fix
    assert its == []
