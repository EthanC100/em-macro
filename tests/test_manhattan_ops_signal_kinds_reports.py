"""Two report-only analyses for the signal-kinds work. Neither changes anything, and neither holds a performance
value (no return, Sharpe ratio, drawdown, hit rate or P&L is computed, asserted or printed).

1. **G02 expressibility.** Whether the original G02 as described (kind ``calendar``, sign '-', day-of-month start
   24, 26 or 28 to month end) can be written as a ``scheduled_window`` on ``month_end_last_session``. The original
   G02 spec is not in the repository; these tests work from that description and the ``calendar`` kind's code.
2. **VT10 on a mostly-flat window strategy** (``manhattan.ops.vt10_windows``), on synthetic prices: the scale only.
"""
from datetime import date, timedelta

import numpy as np
import pytest

from manhattan import roles
from manhattan import spec as S
from manhattan.engine import backtest
from manhattan.engine.pit import PitStore, Reader
from manhattan.ops import compiler as CP
from manhattan.ops import signal_kinds as SK
from manhattan.ops import timing as TM
from manhattan.ops import vt10_windows as VT

FENCE = roles.Fence(exploration_end=date(2019, 12, 31), reserve={})
CAL = TM.calendar("us_fed_fx")
SES = SK.Sessions(CAL)
D = date
STARTS = (24, 26, 28)


def month_sessions(year, month):
    last = D(year + (month == 12), month % 12 + 1, 1) - timedelta(days=1)
    return CAL.sessions(D(year, month, 1), last)


def calendar_kind_held(year, month, start_day):
    """Sessions held by the ``calendar`` kind with (start_day, end_day=31) for one month: the decision of every
    session whose day of month is at least ``start_day`` applies to the next session."""
    return [SES.next(t) for t in month_sessions(year, month) if t.day >= start_day]


def scheduled_held(anchor, entry_sessions, exit_offset):
    legs = SK.scheduled_legs(SES, anchor, entry_sessions, exit_offset)
    return CAL.sessions(legs.entry, legs.exit)


MONTHS = [(y, m) for y in range(1990, 2061) for m in range(1, 13)]


def test_g02_needs_a_different_entry_sessions_in_different_months():
    """Not expressible: the calendar kind's window is last-held = adv(A, 1) (so exit_offset = 1) and starts the
    session after the first session on or after the start day; counted back from the month end that is a number of
    sessions that changes from month to month, and ``entry_sessions`` is one number."""
    for start in STARTS:
        needed = set()
        for y, m in MONTHS:
            held = calendar_kind_held(y, m, start)
            a = month_sessions(y, m)[-1]
            if not held:
                needed.add(None)                                         # no session on or after the start day: no window
                continue
            assert held[-1] == SES.adv(a, 1)                             # the last held session: exit_offset = 1
            needed.add(len(held) - 2)                                    # E = back(A, entry_sessions)
            if len(held) >= 2:
                assert scheduled_held(a, len(held) - 2, 1) == held
        assert len(needed) > 1, start
    summary = {}
    for start in STARTS:
        counts = [len(calendar_kind_held(y, m, start)) - 2 for y, m in MONTHS if calendar_kind_held(y, m, start)]
        empty = sum(1 for y, m in MONTHS if not calendar_kind_held(y, m, start))
        summary[start] = (min(counts), max(counts), empty)
    # entry_sessions that would be needed, lowest to highest, and months with no window at all (1990-2060)
    assert summary == {24: (1, 4, 0), 26: (-1, 3, 0), 28: (-1, 2, 18)}
    # start days 26 and 28 can even need entry_sessions = -1: the only decision is on the month's last session, so
    # the window is the single session after the month end, which no scheduled_window on this anchor holds; and in
    # 18 months no session falls on or after the 28th at all (February 2021 ends on Friday the 26th)
    assert calendar_kind_held(2022, 2, 28) == [D(2022, 3, 1)] and month_sessions(2021, 2)[-1] == D(2021, 2, 26)
    assert calendar_kind_held(2021, 2, 28) == []


def test_one_entry_calendar_day_parameter_would_express_it_only_if_it_names_the_first_decision():
    """A hypothetical, NOT added: ``entry_calendar_day``. If it meant "the first decision is at the close of the
    first session on or after that day of the anchor's month" (E is the session after), with exit_offset = 1, the
    two kinds hold the same sessions in every month from 1990 to 2060. If it meant "the first held session is the
    first session on or after that day", the window would start one session early in every month."""
    for start in STARTS:
        for y, m in MONTHS:
            held = calendar_kind_held(y, m, start)
            sessions = month_sessions(y, m)
            a = sessions[-1]
            first = next((t for t in sessions if t.day >= start), None)
            if first is None:
                assert held == []                                        # the hypothetical rule must then give no window
                continue
            as_first_decision = CAL.sessions(SES.next(first), SES.adv(a, 1))
            as_first_held = CAL.sessions(first, SES.adv(a, 1))
            assert as_first_decision == held and as_first_held != held


def test_the_calendar_kind_itself_does_what_the_reference_above_says():
    """Ties ``calendar_kind_held`` to the compiled ``calendar`` kind on flat synthetic prices (G02's spec shape is
    untouched: kind calendar, sign '-', start_day varied, end_day 31; its hashes are pinned in the step 0 test)."""
    f = S.family(mechanism="SYNTHETIC G02-shaped check; not a research hypothesis", mechanism_class="flow", sign="-",
                 counterparty="synthetic", kill_condition="synthetic", tail_exposure="none declared")
    h = S.hypothesis(f, domain="fx_daily",
                     data_sources=[{"name": s, "publication_lag_days": 1, "frequency": "daily",
                                    "period_label": "observation_date",
                                    "availability": {"kind": "daily_lag", "reference": "synthetic fixture only",
                                                     "day_mapping": "fixture calendar day"}}
                                   for s in CP.UNIVERSES["U_FX_H10"].sources],
                     signal={"kind": "calendar", "end_day": 31, "description": "G02-shaped"}, frequency="D",
                     grid={"start_day": list(STARTS)},
                     primary_binding={"universe_id": "U_FX_H10", "cost_model_id": "C0", "sizing_id": "EW"},
                     timing={"calendar": "us_fed_fx", "horizon_sessions": 8, "execution_lag": {"minutes": 0, "sessions": 1},
                             "data_cutoff": "2017-12-29"})
    days = CAL.sessions(D(2018, 1, 2), D(2019, 12, 31))
    st = PitStore()
    for c in ("BRL", "MXN", "ZAR"):
        st.add(f"fx_{c}", days, np.ones(len(days)), lag_days=0)
    for x, start in zip(CP.iter_executables(f, h, "c" * 40), STARTS):
        w = Reader(st, caller="session", domain="fx_daily", fence=FENCE).window(D(2018, 1, 2), D(2019, 12, 31))
        res = backtest.run(w, x.strategy())
        got = sorted(SES.next(res.dates[j].astype(object)) for j, v in res.decisions.items() if v.any())
        want = sorted(d for y in (2018, 2019) for m in range(1, 13) for d in calendar_kind_held(y, m, start)
                      if d <= D(2019, 12, 31))
        assert got == want and all(abs(v).sum() in (0.0, 1.0) for v in res.decisions.values())


# ---------------------------------------------------------------- VT10 on a mostly-flat window strategy

@pytest.fixture(scope="module")
def rows():
    return VT.report(seed=0)


def test_vt10_report_holds_scales_and_counts_only(rows):
    allowed = {"instruments", "held_sessions_per_month", "instrument_vol", "share_of_decisions_with_a_position",
               "position_decisions", "burn_in_decisions_at_scale_0", "share_at_cap_after_burn_in",
               "median_scale_after_burn_in", "min_scale_after_burn_in", "cap", "vol_target"}
    assert len(rows) == 18 and all(set(r) == allowed for r in rows)
    text = VT.markdown(rows).lower()
    for word in ("return", "sharpe", "drawdown", "hit rate", "p&l", "pnl"):
        assert word not in text
    assert VT.report(seed=0) == rows                                     # deterministic


def test_vt10_scale_on_a_mostly_flat_strategy(rows):
    by = {(r["instruments"], r["held_sessions_per_month"], r["instrument_vol"]): r for r in rows}
    assert all(r["cap"] == 4.0 and r["vol_target"] == 0.10 for r in rows)
    # the strategy is flat most days: one, three or six held sessions in about 21
    assert [by[("MXN", n, 0.10)]["share_of_decisions_with_a_position"] for n in (1, 3, 6)] == pytest.approx(
        [1 / 21, 3 / 21, 6 / 21], abs=0.01)
    # burn-in: no position until 60 days after the first one, so the first three months' windows are at scale 0
    assert all(r["burn_in_decisions_at_scale_0"] == 3 * r["held_sessions_per_month"] for r in rows)
    # the scale never exceeds the cap and falls as the instrument gets more volatile or the window longer
    for scope in VT.SCOPES:
        for n in (1, 3, 6):
            med = [by[(scope, n, v)]["median_scale_after_burn_in"] for v in VT.VOLS]
            cap = [by[(scope, n, v)]["share_at_cap_after_burn_in"] for v in VT.VOLS]
            assert med == sorted(med, reverse=True) and cap == sorted(cap, reverse=True) and max(med) <= 4.0
        for v in VT.VOLS:
            med = [by[(scope, n, v)]["median_scale_after_burn_in"] for n in (1, 3, 6)]
            assert med == sorted(med, reverse=True)
    # where the cap does not bind, the scale is about target / (held vol x sqrt(held share)): flat days count as zero
    r = by[("MXN", 3, 0.20)]
    assert r["share_at_cap_after_burn_in"] == 0 and r["median_scale_after_burn_in"] == pytest.approx(
        0.10 / (0.20 * np.sqrt(3 / 21)), rel=0.12)
    # the cap binds when held vol x sqrt(held share) is under 2.5%: always for a one-session window on a 5% instrument
    assert VT.cap_threshold(1 / 21) == pytest.approx(0.1146, abs=1e-3) and VT.cap_threshold(6 / 21) == pytest.approx(0.0468, abs=1e-3)
    assert by[("MXN", 1, 0.05)]["share_at_cap_after_burn_in"] == 1.0 and by[("MXN", 6, 0.20)]["share_at_cap_after_burn_in"] == 0.0
    # spreading one unit over three independent instruments lowers held vol, so the cap binds more often
    assert all(by[("all", n, v)]["share_at_cap_after_burn_in"] >= by[("MXN", n, v)]["share_at_cap_after_burn_in"]
               for n in (1, 3, 6) for v in VT.VOLS)
