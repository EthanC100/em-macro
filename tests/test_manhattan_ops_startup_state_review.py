"""Chat 04's review of chat 03's C9 start-up window proposal (claude/m03-data-fills @ e549a0a,
``manhattan/ops/startup_state.py``). See docs/manhattan/STARTUP_STATE_REVIEW.md.

Each test states the behaviour the proposal should have and is a strict xfail on e549a0a: when a finding is fixed,
its test starts passing and the strict mark fails the run, so the fix must remove the mark. The module is on
chat 03's branch only; on any branch without it, these tests skip. Synthetic data only."""
from __future__ import annotations

from datetime import date, timedelta
from types import SimpleNamespace as NS

import numpy as np
import pytest

SS = pytest.importorskip("manhattan.ops.startup_state")
ER = pytest.importorskip("manhattan.ops.eprocess_record")
TM = pytest.importorskip("manhattan.ops.timing")

FREEZE = date(2026, 11, 13)                  # the registration (enrolment) day, a Friday


def _res(lo=date(2025, 6, 1), hi=date(2027, 1, 31), seed=3):
    d = np.arange(np.datetime64(lo), np.datetime64(hi))
    d = d[np.is_busday(d)]
    return NS(dates=d, net=np.random.default_rng(seed).normal(0.0, 0.01, d.size))


def _iso(res):
    return [str(x)[:10] for x in res.dates.astype("datetime64[D]")]


@pytest.mark.xfail(strict=True, reason="U1: the start-up window is anchored to the first observation, not the "
                                       "freeze; a later first observation puts post-freeze test days in it")
def test_u1_startup_days_are_pre_freeze_and_never_test_days():
    """A prediction may declare its first observation after the registration (``declared_first_observation``, or
    an execution lag of whole sessions). C9 rule 1 and 2: the start-up days are pre-freeze days and never enter
    wealth. The e-process's first test week starts after the enrolment day (``first_test_week``), so any start-up
    day after the freeze would be a test day as well."""
    first = date(2026, 12, 14)                                   # declared, a month after the freeze
    res = _res()
    st = SS.split(res, first)
    days = _iso(res)
    fw = ER.first_test_week(days, FREEZE.isoformat())
    first_test_day = days[ER.weeks_of(days)[fw][0]]
    assert all(d <= FREEZE.isoformat() for d in st["dates"]), "start-up days after the freeze"
    assert max(st["dates"]) < first_test_day, "start-up days inside e-process test weeks"


@pytest.mark.xfail(strict=True, reason="U2: startup_state.series ignores the flag; with it off the series takes "
                                       "the signal warm-up's returns as start-up state")
def test_u2_flag_off_series_takes_no_day_before_the_first_observation():
    """With ``ENABLED = False`` no start-up window is declared: the days before the first observation are the
    signal warm-up, whose returns are computed and discarded. The e-process series must not take them (or the
    series must be refused while the flag is off)."""
    assert SS.ENABLED is False
    first = FREEZE
    try:
        days, _ = SS.series(_res(), first)
    except SS.StartupStateError:
        return
    assert days[0] >= first.isoformat(), f"series starts {days[0]}, before the first observation {first}"


def _two_calendar_family(cal_a: str, cal_b: str):
    a = {d.isoformat() for d in TM.calendar(cal_a).sessions(date(2025, 1, 1), date(2026, 12, 31))}
    b = {d.isoformat() for d in TM.calendar(cal_b).sessions(date(2025, 1, 1), date(2026, 12, 31))}
    days = sorted(a | b)
    rng = np.random.default_rng(1)
    net = {}
    for x, s in (("XA", a), ("XB", b)):
        v = rng.normal(0.0004, 0.006, len(days))
        net[x] = np.array([v[i] if d in s else np.nan for i, d in enumerate(days)])
    members = [{"executable": "XA", "hypothesis": "h1"}, {"executable": "XB", "hypothesis": "h2"}]
    comp = ER.family_components(days, members, net)
    fw = ER.first_test_week(days, "2025-12-31")
    return {k: sum(bool(w.get("bet")) for w in ER.component_weeks(days, P, fw)) for k, P in comp.items()}


def test_u4_control_one_calendar_family_bets():
    """Control for U4: the same family with both members on one calendar bets in most weeks."""
    bets = _two_calendar_family("nyse", "nyse")
    assert all(n > 20 for n in bets.values()), bets


@pytest.mark.xfail(strict=True, reason="U4 (E1 inside a family): members on nyse and us_fed_fx leave holes on "
                                       "each other's sessions, so no VR window is ever full and nothing bets")
def test_u4_a_family_whose_members_use_two_calendars_still_bets():
    """nyse and us_fed_fx differ on 3-4 sessions a year (Columbus Day, Veterans Day, Good Friday, 3 July). On the
    family's day list each member is missing on the other's sessions, so every 252-day VR window holds a missing
    day and fails closed for every component, the family portfolio included."""
    bets = _two_calendar_family("nyse", "us_fed_fx")
    assert all(n > 20 for n in bets.values()), bets


@pytest.mark.xfail(strict=True, reason="U6: assert_not_public misses values below 1e-4, which repr writes in "
                                       "scientific notation and the Store writes in fixed point")
def test_u6_the_public_check_sees_small_values_as_the_store_writes_them():
    from manhattan import spec as S
    import json
    payload = json.loads(S.canonical_bytes({"net": 1.5e-05}))          # how the Store writes a float
    assert payload == {"net": "0.000015"}                              # fixed point, not 1.5e-05
    with pytest.raises(AssertionError):
        SS.assert_not_public({"net": [1.5e-05]}, [payload])


@pytest.mark.xfail(strict=True, reason="U7: matches_freeze digests unrounded floats; a last-bit difference "
                                       "between the freeze and a later night is a mismatch")
def test_u7_a_last_bit_difference_still_matches_the_freeze():
    """Observations are rounded to 12 decimals before they are written or compared. The start-up part should be
    too, or a numpy/BLAS change between the freeze and a later night makes every check fail."""
    res = _res()
    st = SS.split(res, FREEZE)
    frz = {"startup_sha256": {"XB-1": ER.public_digest(st)}}
    nudged = NS(dates=res.dates, net=np.nextafter(res.net, 1.0))
    assert SS.matches_freeze(frz, "XB-1", SS.split(nudged, FREEZE))
