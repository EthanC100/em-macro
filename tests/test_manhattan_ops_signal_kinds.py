"""Signal kinds ``scheduled_window`` and ``event_window`` (manhattan/ops/signal_kinds.py): timing convention,
calendars, point-in-time rules, per-variant horizons, look-ahead and determinism.

Synthetic prices and synthetic or fixture calendars only. Nothing here computes or prints a performance value: the
tests read targets (decisions) and exposures, never a return.

How the tests read a run. ``held(res, name)`` maps every decision with a non-zero target to the session it applies
to: the decision at the close of ``t`` is for ``next(t)``, so ``held`` lists the held sessions with their weights.
"""
from datetime import date, datetime, timedelta, timezone

import numpy as np
import pytest

from manhattan import roles
from manhattan import spec as S
from manhattan.engine import backtest, lookahead
from manhattan.engine.pit import PitStore, Reader
from manhattan.ops import compiler as CP
from manhattan.ops import mockgen
from manhattan.ops import mx_calendar as MX
from manhattan.ops import records as R
from manhattan.ops import runner as RN
from manhattan.ops import signal_kinds as SK
from manhattan.ops import timing as TM

FENCE = roles.Fence(exploration_end=date(2019, 12, 31), reserve={})
CAL = TM.calendar("us_fed_fx")
SES = SK.Sessions(CAL)
FX = ("BRL", "MXN", "ZAR")
START, END = date(2018, 1, 2), date(2019, 12, 31)
CODE = "c" * 40
D = date


def fam(sign="+"):
    return S.family(mechanism="SYNTHETIC test mechanism; not a research hypothesis", mechanism_class="flow", sign=sign,
                    counterparty="synthetic", kill_condition="synthetic", tail_exposure="none declared")


def fx_sources(*record_sources):
    return [{"name": s, "publication_lag_days": 1, "frequency": "daily", "period_label": "observation_date",
             "availability": {"kind": "daily_lag", "reference": "synthetic fixture only",
                              "day_mapping": "fixture calendar day"}} for s in CP.UNIVERSES["U_FX_H10"].sources] \
        + [R.contract(s) for s in record_sources]


def hyp(f, signal, grid, horizon, *, sizing="EW", sources=None, frequency="D", **extra):
    kind = signal["kind"]
    if sources is None:
        point = S.enumerate_grid(grid)[0]
        sources = fx_sources(*SK.required_sources(kind, SK.check_params(
            kind, {k: v for k, v in {**signal, **point}.items() if k not in ("kind", "description")})))
    return S.hypothesis(f, domain="fx_daily", data_sources=sources, signal={"description": "test", **signal},
                        frequency=frequency, grid=grid,
                        primary_binding={"universe_id": "U_FX_H10", "cost_model_id": "C0", "sizing_id": sizing},
                        timing={"calendar": "us_fed_fx", "horizon_sessions": horizon,
                                "execution_lag": {"minutes": 0, "sessions": 0}, "data_cutoff": "2017-12-29"}, **extra)


def month_end(entry=0, exit_=0, reversal=0, instruments="all"):
    return {"kind": "scheduled_window", "anchor": "month_end_last_session", "instruments": instruments,
            "exit_offset": exit_, "reversal_sessions": reversal}, {"entry_sessions": [entry]}, entry + exit_ + 1 + reversal


def tax(entry=0, exit_=0, reversal=0, instruments="MXN"):
    return {"kind": "scheduled_window", "anchor": "mx_tax_deadline", "instruments": instruments,
            "exit_offset": exit_, "reversal_sessions": reversal}, {"entry_sessions": [entry]}, entry + exit_ + 1 + reversal


def events(hold=3, delay=0, mapping=None):
    return {"kind": "event_window", "event_source": "synthetic_events", "anchor_rule": "availability",
            "instruments": mapping or {"MX": "MXN"}, "entry_delay_sessions": delay}, {"hold_sessions": [hold]}, delay + hold


def prices(start=START, end=END, *, seed=None, drop=(), drop_sessions=()):
    """A store of prices on every us_fed_fx session: flat at 1 (``seed=None``) or a seeded random walk.
    ``drop``: {(currency, day)} marks withheld; ``drop_sessions``: days with no mark of any currency."""
    days = [d for d in CAL.sessions(start, end) if d not in set(drop_sessions)]
    st = PitStore()
    for k, c in enumerate(FX):
        keep = [d for d in days if (c, d) not in set(drop)]
        if seed is None:
            v = np.ones(len(keep))
        else:
            path = np.exp(np.cumsum(np.random.default_rng([seed, k]).normal(0, 0.006, len(days))))
            v = np.array([path[days.index(d)] for d in keep])
        st.add(f"fx_{c}", keep, v, lag_days=0)
    return st


def exe_of(h, f, i=0):
    return list(CP.iter_executables(f, h, CODE))[i]


def run(h, f, st, start=START, end=END, i=0):
    w = Reader(st, caller="session", domain="fx_daily", fence=FENCE).window(start, end)
    return backtest.run(w, exe_of(h, f, i).strategy())


def held(res, name="MXN"):
    """{held session: weight} of one instrument."""
    k = res.instruments.index(name)
    out = {}
    for j, w in res.decisions.items():
        if w[k] != 0:
            out[SES.next(res.dates[j].astype(object))] = float(w[k])
    return dict(sorted(out.items()))


def decisions(res):
    return {str(res.dates[j]): tuple(float(x) for x in w) for j, w in sorted(res.decisions.items())}


def lists_2019(published=D(2018, 12, 14)):
    return [MX.HolidayList(2019, published, frozenset({D(2019, 1, 1), D(2019, 2, 4), D(2019, 3, 18), D(2019, 4, 18),
                                                        D(2019, 4, 19), D(2019, 5, 1), D(2019, 9, 16), D(2019, 11, 18),
                                                        D(2019, 12, 12), D(2019, 12, 25)}))]


def with_mx(st, lists=None, rule_published=D(2010, 1, 4)):
    MX.add_to_store(st, lists if lists is not None else lists_2019(), rule_published=rule_published)
    return st


def with_events(st, key="MX", dated=(), outcomes=()):
    """Add event records: ``dated`` and ``outcomes`` are (event date, published, available)."""
    date_table, outcome_table = SK.event_tables("synthetic_events", key)
    R.add_table(st, date_table, [R.Record(p, a, d) for d, p, a in dated])
    R.add_table(st, outcome_table, [R.Record(p, a, d) for d, p, a in outcomes])
    return st


# ---------------------------------------------------------------- scheduled_window: the timing convention

def test_entry_and_exit_of_zero_hold_exactly_the_anchor_session():
    f = fam()
    res = run(hyp(f, *month_end()), f, prices())
    got = held(res)
    month_ends = [SES.on_or_before(D(y, m % 12 + 1, 1) - timedelta(days=1) if m < 12 else D(y, 12, 31))
                  for y in (2018, 2019) for m in range(1, 13)]
    assert list(got) == [d for d in month_ends if START < d <= END] and len(got) == 24
    assert set(got.values()) == {1 / 3}                                  # "all": 1/N on each of the three currencies
    assert D(2019, 3, 29) in got and D(2019, 6, 28) in got               # 31 March and 30 June 2019 are weekends
    assert exe_of(hyp(f, *month_end()), f).horizon_sessions == 1         # 0 + 0 + 1 + 0


def test_first_and_last_held_sessions_and_the_reversal_leg():
    legs = SK.scheduled_legs(SES, D(2019, 3, 31), 3, 2, 2)
    assert legs.anchor_session == D(2019, 3, 29)                         # the last session on or before the anchor date
    assert (legs.entry, legs.exit, legs.first_decision) == (D(2019, 3, 26), D(2019, 4, 2), D(2019, 3, 25))
    assert (legs.reversal_first, legs.reversal_last) == (D(2019, 4, 3), D(2019, 4, 4))
    f = fam()
    h = hyp(f, *month_end(entry=3, exit_=2, reversal=2, instruments="MXN"))
    res = run(h, f, prices(), D(2019, 3, 1), D(2019, 4, 30))
    got = held(res)
    main = [D(2019, 3, 26), D(2019, 3, 27), D(2019, 3, 28), D(2019, 3, 29), D(2019, 4, 1), D(2019, 4, 2)]
    assert [d for d, w in got.items() if w == 1.0 and D(2019, 3, 20) < d < D(2019, 4, 10)] == main
    assert [d for d, w in got.items() if w == -1.0 and D(2019, 3, 20) < d < D(2019, 4, 10)] == [D(2019, 4, 3), D(2019, 4, 4)]
    # the first decision is the close of back(E, 1), and nothing is decided for a session before E
    assert decisions(res)["2019-03-25"] == (0.0, 1.0, 0.0) and decisions(res)["2019-03-22"] == (0.0, 0.0, 0.0)
    assert exe_of(h, f).horizon_sessions == 3 + 2 + 1 + 2


def test_what_held_means_in_the_engine():
    """The decision for a held session s is filled at the close of s (the compiler's lag of 1): the exposure after
    the close of E is the position, and it is gone after the close of next(X)."""
    f = fam()
    res = run(hyp(f, *month_end(entry=1, exit_=0, instruments="MXN")), f, prices(), D(2019, 3, 1), D(2019, 4, 30))
    k = res.instruments.index("MXN")
    exposure = {str(d): float(e[k]) for d, e in zip(res.dates, res.exposure)}
    assert exposure["2019-03-27"] == 0.0 and exposure["2019-03-28"] == 1.0 and exposure["2019-03-29"] == 1.0
    assert exposure["2019-04-01"] == 0.0                                # E = 28 March, X = 29 March


def test_weekends_and_us_federal_holidays_are_not_sessions():
    # 31 December 2018 is a Monday session; 25 December and 1 January are Federal Reserve holidays
    legs = SK.scheduled_legs(SES, D(2018, 12, 31), 4, 2, 1)
    assert legs.entry == D(2018, 12, 24) and legs.first_decision == D(2018, 12, 21)        # back over 25 December
    assert legs.exit == D(2019, 1, 3) and legs.reversal_last == D(2019, 1, 4)              # forward over 1 January
    f = fam("-")
    res = run(hyp(f, *month_end(entry=4, exit_=2, reversal=1, instruments="MXN")), f, prices(),
              D(2018, 12, 3), D(2019, 1, 25))
    got = {d: w for d, w in held(res).items() if D(2018, 12, 10) < d < D(2019, 1, 20)}    # December's window only
    assert [d for d, w in got.items() if w == -1.0] == [D(2018, 12, 24), D(2018, 12, 26), D(2018, 12, 27),
                                                         D(2018, 12, 28), D(2018, 12, 31), D(2019, 1, 2), D(2019, 1, 3)]
    assert [d for d, w in got.items() if w == 1.0] == [D(2019, 1, 4)]   # the window crosses the year; sign '-' applied
    # Thanksgiving (22 November 2018) and Veterans Day observed (12 November 2018) are skipped by the arithmetic
    assert SES.adv(D(2018, 11, 21), 1) == D(2018, 11, 23) and SES.back(D(2018, 11, 13), 1) == D(2018, 11, 9)
    assert SES.on_or_before(D(2019, 2, 18)) == D(2019, 2, 15)           # Presidents' Day, then the weekend


def test_the_sign_is_the_compilers_and_raw_weights_are_unsigned():
    f_plus, f_minus = fam("+"), fam("-")
    a = decisions(run(hyp(f_plus, *month_end(entry=2, reversal=1)), f_plus, prices()))
    b = decisions(run(hyp(f_minus, *month_end(entry=2, reversal=1)), f_minus, prices()))
    assert a.keys() == b.keys() and all(tuple(-x + 0.0 for x in a[k]) == b[k] for k in a)
    # the raw signal knows no sign: the main leg is positive, the reversal negative, whatever the family says
    params = SK.check_params("scheduled_window", {"anchor": "month_end_last_session", "entry_sessions": 0,
                                                  "exit_offset": 0, "reversal_sessions": 1, "instruments": "all"})
    raw = SK.make_raw_signal("scheduled_window", params, CP.UNIVERSES["U_FX_H10"])
    w = Reader(prices(), caller="session", domain="fx_daily", fence=FENCE).window(D(2019, 3, 1), D(2019, 4, 30))
    cal = np.array(CAL.sessions(D(2019, 3, 1), D(2019, 4, 30)), dtype="datetime64[D]")
    at = lambda day: raw(backtest.View(w, cal, int(np.flatnonzero(cal == np.datetime64(day))[0]), FX))
    assert at("2019-03-28") == {"BRL": 1 / 3, "MXN": 1 / 3, "ZAR": 1 / 3}             # decides for 29 March
    assert at("2019-03-29") == {"BRL": -1 / 3, "MXN": -1 / 3, "ZAR": -1 / 3}          # decides for 1 April
    assert at("2019-04-01") == {"BRL": 0.0, "MXN": 0.0, "ZAR": 0.0}


def test_raw_weight_is_one_over_the_number_of_named_instruments():
    f = fam()
    one = run(hyp(f, *month_end(entry=1, instruments="ZAR")), f, prices(), D(2019, 3, 1), D(2019, 4, 30))
    every = run(hyp(f, *month_end(entry=1)), f, prices(), D(2019, 3, 1), D(2019, 4, 30))
    assert decisions(one)["2019-03-28"] == (0.0, 0.0, 1.0) and decisions(every)["2019-03-28"] == (1 / 3, 1 / 3, 1 / 3)


# ---------------------------------------------------------------- scheduled_window: no stacking

def test_overlapping_main_legs_never_stack():
    f = fam()
    res = run(hyp(f, *month_end(entry=15, exit_=10, instruments="MXN")), f, prices())    # 26 sessions a month: overlap
    got = held(res)
    a_jan, a_feb = D(2019, 1, 31), D(2019, 2, 28)
    both = [d for d in got if SES.back(a_feb, 15) <= d <= SES.adv(a_jan, 10)]
    assert len(both) >= 4 and all(got[d] == 1.0 for d in both)           # in two windows at once: still one unit
    assert set(got.values()) == {1.0}
    assert max(abs(w).sum() for w in res.decisions.values()) == 1.0


def test_a_main_leg_beats_an_overlapping_reversal_leg():
    f = fam()
    res = run(hyp(f, *month_end(entry=10, exit_=0, reversal=15, instruments="MXN")), f, prices())
    got = held(res)
    a_jan, a_feb = D(2019, 1, 31), D(2019, 2, 28)
    e_feb, r_last = SES.back(a_feb, 10), SES.adv(a_jan, 15)
    assert e_feb < r_last                                                # the two legs do overlap
    d = SES.adv(a_jan, 1)
    while d < e_feb:
        assert got[d] == -1.0                                            # reversal of January alone
        d = SES.next(d)
    while d <= a_feb:
        assert got[d] == 1.0                                             # February's main leg, also where both are open
        d = SES.next(d)


# ---------------------------------------------------------------- scheduled_window: Mexican deadlines and holidays

def test_deadlines_on_non_business_days_roll_to_the_next_mexican_banking_day():
    days = MX.BankingDays(lists_2019())
    rolled = {n: MX.roll_forward(n, days) for n in MX.nominal_deadlines(2019)}
    assert rolled[D(2019, 1, 17)] == D(2019, 1, 17)                      # a Thursday: no roll
    assert rolled[D(2019, 2, 17)] == D(2019, 2, 18)                      # a Sunday
    assert rolled[D(2019, 3, 17)] == D(2019, 3, 19)                      # a Sunday, then the bank holiday of 18 March
    assert rolled[D(2019, 3, 31)] == D(2019, 4, 1)                       # the annual return: a Sunday
    assert rolled[D(2019, 8, 17)] == D(2019, 8, 19)                      # a Saturday
    assert rolled[D(2019, 11, 17)] == D(2019, 11, 19)                    # a Sunday, then the bank holiday of 18 November
    assert rolled[D(2019, 4, 17)] == D(2019, 4, 17)                      # Wednesday of Holy Week: a banking day here
    assert len(rolled) == 13


def test_tax_deadline_windows_on_the_us_calendar():
    f = fam()
    res = run(hyp(f, *tax()), f, with_mx(prices()))
    got = held(res)
    # the anchor session is the last us_fed_fx session on or before the rolled date: 18 February 2019 is Presidents' Day
    assert list(got) == [D(2019, 1, 17), D(2019, 2, 15), D(2019, 3, 19), D(2019, 4, 1), D(2019, 4, 17), D(2019, 5, 17),
                         D(2019, 6, 17), D(2019, 7, 17), D(2019, 8, 19), D(2019, 9, 17), D(2019, 10, 17),
                         D(2019, 11, 19), D(2019, 12, 17)]
    assert set(got.values()) == {1.0}
    assert all(w[0] == 0 and w[2] == 0 for w in res.decisions.values())  # only the named instrument


def test_windows_cross_month_and_year_boundaries():
    f = fam()
    # 17 January 2019 with 12 entry sessions starts on 31 December 2018; the 2019 list was published on 14 December
    res = run(hyp(f, *tax(entry=12, exit_=11)), f, with_mx(prices()), D(2018, 6, 1), D(2019, 3, 29))
    got = held(res)
    legs = SK.scheduled_legs(SES, D(2019, 1, 17), 12, 11)
    assert legs.entry == D(2018, 12, 31) and legs.first_decision == D(2018, 12, 28) and legs.exit == D(2019, 2, 4)
    assert min(got) == D(2018, 12, 31) and got[D(2019, 1, 2)] == 1.0 and got[D(2019, 2, 1)] == 1.0
    assert D(2018, 12, 28) not in got and D(2018, 12, 31) in got


def test_a_holiday_list_published_late_skips_the_window_and_never_starts_it_late():
    f = fam()
    late = lists_2019(published=D(2019, 1, 10))                          # usable from the close of 11 January
    h5, h0 = hyp(f, *tax(entry=5)), hyp(f, *tax(entry=0))
    legs = SK.scheduled_legs(SES, D(2019, 1, 17), 5, 0)
    assert legs.first_decision == D(2019, 1, 9) and legs.entry == D(2019, 1, 10)
    got = held(run(h5, f, with_mx(prices(), late)))
    assert not [d for d in got if d < D(2019, 2, 1)]                     # not on 10..17 January, though known by the 11th
    assert [d for d in got if d < D(2019, 3, 1)] == CAL.sessions(D(2019, 2, 8), D(2019, 2, 15))     # February is whole
    # the same list, a window whose first decision is after the list became usable: it exists
    assert D(2019, 1, 17) in held(run(h0, f, with_mx(prices(), late)))
    # published on time, the January window is whole
    on_time = held(run(h5, f, with_mx(prices())))
    assert [d for d in on_time if d < D(2019, 2, 1)] == CAL.sessions(D(2019, 1, 10), D(2019, 1, 17))


def test_usable_only_from_the_first_close_after_publication():
    f = fam()
    h = hyp(f, *tax(entry=0))
    # first decision for 17 January is the close of 16 January: a list published on the 15th is usable, on the 16th not
    assert D(2019, 1, 17) in held(run(h, f, with_mx(prices(), lists_2019(D(2019, 1, 15)))))
    assert D(2019, 1, 17) not in held(run(h, f, with_mx(prices(), lists_2019(D(2019, 1, 16)))))


def test_the_rule_and_the_list_must_both_be_available():
    f = fam()
    h = hyp(f, *tax(entry=0))
    got = held(run(h, f, with_mx(prices(), rule_published=D(2019, 6, 3))))    # the rule itself public only in June
    assert min(got) == D(2019, 6, 17) and D(2019, 5, 17) not in got


def test_a_missing_year_has_no_windows():
    f = fam()
    h = hyp(f, *tax(entry=1))
    got = held(run(h, f, with_mx(prices())))                             # only the 2019 list exists
    assert got and min(got).year == 2019                                 # 2018: no list, no window (fail closed)
    assert held(run(h, f, prices())) == {}                               # no table at all: no window anywhere
    # a list that does not cover the year of a deadline gives it no record either
    assert MX.tax_deadline_records(MX.BankingDays([]), rule_published=D(2010, 1, 4)) == []


def test_the_rolling_calendar_is_a_parameter():
    class WithHolyWednesday(MX.BankingDays):
        def is_business_day(self, d):
            return super().is_business_day(d) and d != D(2019, 4, 17)

    base = {r.day for r in MX.tax_deadline_records(MX.BankingDays(lists_2019()), rule_published=D(2010, 1, 4))}
    other = {r.day for r in MX.tax_deadline_records(WithHolyWednesday(lists_2019()), rule_published=D(2010, 1, 4))}
    assert D(2019, 4, 17) in base and D(2019, 4, 17) not in other and D(2019, 4, 22) in other   # over Holy Thursday, Friday
    st = prices()
    MX.add_to_store(st, lists_2019(), rule_published=D(2010, 1, 4), days=WithHolyWednesday(lists_2019()))
    f = fam()
    got = held(run(hyp(f, *tax()), f, st))
    assert D(2019, 4, 22) in got and D(2019, 4, 17) not in got


# ---------------------------------------------------------------- prices never enter a target

def test_targets_do_not_depend_on_prices_or_on_missing_marks():
    f = fam()
    h = hyp(f, *month_end(entry=1, exit_=0, instruments="MXN"))
    win = (D(2019, 3, 1), D(2019, 4, 30))
    flat = run(h, f, prices(), *win)
    moving = run(h, f, prices(seed=3), *win)
    assert decisions(flat) == decisions(moving)                          # a different price path: the same targets
    # E = 28 March, X = 29 March, exit fill on 1 April. A missing MXN mark on each changes no target.
    for day in (D(2019, 3, 28), D(2019, 3, 29), D(2019, 4, 1)):
        gap = run(h, f, prices(seed=3, drop={("MXN", day)}), *win)
        assert decisions(gap) == decisions(flat), day


def test_what_the_engine_does_with_a_missing_mark():
    """Documents the engine's existing rule (manhattan/engine/accounting.py), unchanged by the new kinds: an
    instrument with no price on a trade day is not traded that day, the skipped trade is counted, the exposure
    stays where it was, and the next daily decision trades it."""
    f = fam()
    h = hyp(f, *month_end(entry=1, exit_=0, instruments="MXN"))
    win = (D(2019, 3, 1), D(2019, 4, 30))
    k = 1

    def exposure(res):                                                   # March's window only (April's opens on the 29th)
        return {str(d): float(e[k]) for d, e in zip(res.dates, res.exposure) if str(d) < "2019-04-15"}

    full = run(h, f, prices(), *win)
    assert full.skipped == 0 and [d for d, e in exposure(full).items() if e] == ["2019-03-28", "2019-03-29"]
    # no mark on the entry fill (28 March): the entry is skipped and made at the next close, by the next decision
    late_entry = run(h, f, prices(drop={("MXN", D(2019, 3, 28))}), *win)
    assert late_entry.skipped == 1 and [d for d, e in exposure(late_entry).items() if e] == ["2019-03-29"]
    # no mark on the exit fill (1 April): the exit is skipped and the position is carried to the next close
    late_exit = run(h, f, prices(drop={("MXN", D(2019, 4, 1))}), *win)
    assert late_exit.skipped == 1
    assert [d for d, e in exposure(late_exit).items() if e] == ["2019-03-28", "2019-03-29", "2019-04-01"]
    # a one-session window whose only fill has no mark is never entered: the next decision is already flat
    single = hyp(f, *month_end(entry=0, exit_=0, instruments="MXN"))
    never = run(single, f, prices(drop={("MXN", D(2019, 3, 29))}), *win)
    assert never.skipped == 1 and not any(exposure(never).values())
    # a session with no mark of any instrument is not on the engine's calendar: no decision is taken at its close,
    # every other decision is unchanged, and the decision before it is filled at the next close there is
    hole = run(h, f, prices(drop_sessions={D(2019, 3, 28)}), *win)
    assert "2019-03-28" not in decisions(hole)
    assert {d: w for d, w in decisions(full).items() if d != "2019-03-28"} == decisions(hole)
    assert [d for d, e in exposure(hole).items() if e] == ["2019-03-29"]


# ---------------------------------------------------------------- event_window

def test_event_window_decision_entry_and_horizon():
    f = fam()
    st = with_events(prices(), dated=[(D(2019, 3, 5), D(2019, 2, 1), D(2019, 2, 1))],
                     outcomes=[(D(2019, 3, 5), D(2019, 3, 6), D(2019, 3, 6))])
    assert SK.event_legs(SES, D(2019, 3, 6), 0, 3) == (D(2019, 3, 6), D(2019, 3, 7), D(2019, 3, 11))
    h = hyp(f, *events(hold=3))
    res = run(h, f, st)
    assert held(res) == {D(2019, 3, 7): 1.0, D(2019, 3, 8): 1.0, D(2019, 3, 11): 1.0}      # next(D), three sessions
    assert decisions(res)["2019-03-06"] == (0.0, 1.0, 0.0) and decisions(res)["2019-03-05"] == (0.0, 0.0, 0.0)
    assert exe_of(h, f).horizon_sessions == 3
    h2 = hyp(f, *events(hold=2, delay=2))
    assert held(run(h2, f, st)) == {D(2019, 3, 11): 1.0, D(2019, 3, 12): 1.0}              # adv(next(D), 2)
    assert exe_of(h2, f).horizon_sessions == 2 + 2
    assert SK.check_params("event_window", {"event_source": "synthetic_events", "anchor_rule": "availability",
                                            "hold_sessions": 1, "instruments": {"MX": "MXN"}})["entry_delay_sessions"] == 0


def test_event_decision_session_is_the_first_close_at_or_after_both_are_available():
    f = fam()
    h = hyp(f, *events(hold=1))
    # the outcome becomes usable on a Saturday: D is Monday 11 March, held on the 12th
    st = with_events(prices(), dated=[(D(2019, 3, 5), D(2019, 2, 1), D(2019, 2, 1))],
                     outcomes=[(D(2019, 3, 5), D(2019, 3, 9), D(2019, 3, 9))])
    assert held(run(h, f, st)) == {D(2019, 3, 12): 1.0}
    # the date becomes known after the outcome: the later of the two decides
    st = with_events(prices(), dated=[(D(2019, 3, 5), D(2019, 3, 14), D(2019, 3, 14))],
                     outcomes=[(D(2019, 3, 5), D(2019, 3, 6), D(2019, 3, 6))])
    assert held(run(h, f, st)) == {D(2019, 3, 15): 1.0}
    # usable on Presidents' Day (18 February 2019, no session): D is the 19th, and the window crosses the holiday
    st = with_events(prices(), dated=[(D(2019, 2, 15), D(2019, 2, 15), D(2019, 2, 15))],
                     outcomes=[(D(2019, 2, 15), D(2019, 2, 18), D(2019, 2, 18))])
    assert held(run(h, f, st)) == {D(2019, 2, 20): 1.0}
    # a publication moment maps to its day: exactly at the 17:00 close counts "at or after", one minute later does not
    close = datetime(2019, 3, 6, 22, 0, tzinfo=timezone.utc)                              # 17:00 New York (EST)
    assert R.usable_day(close, CAL, inclusive=True) == D(2019, 3, 6)
    assert R.usable_day(close + timedelta(minutes=1), CAL, inclusive=True) == D(2019, 3, 7)
    assert R.usable_day(close, CAL) == D(2019, 3, 7)                                       # "first close after": strict
    assert R.usable_day(close - timedelta(minutes=1), CAL) == D(2019, 3, 6)


def test_an_event_whose_date_or_outcome_is_unknown_yields_no_position():
    f = fam()
    h = hyp(f, *events(hold=3))
    dated = [(D(2019, 3, 5), D(2019, 2, 1), D(2019, 2, 1))]
    outcome = [(D(2019, 3, 5), D(2019, 3, 6), D(2019, 3, 6))]
    assert held(run(h, f, with_events(prices(), dated=dated))) == {}                       # no outcome record at all
    assert held(run(h, f, with_events(prices(), outcomes=outcome))) == {}                  # no date record at all
    assert held(run(h, f, prices())) == {}                                                 # no tables at all
    # an outcome for a different date than any dated event: still nothing
    other = [(D(2019, 3, 4), D(2019, 3, 6), D(2019, 3, 6))]
    assert held(run(h, f, with_events(prices(), dated=dated, outcomes=other))) == {}
    # the decision at the close of 5 March knows the date but not the outcome: no position for 6 March
    res = run(h, f, with_events(prices(), dated=dated, outcomes=outcome))
    assert decisions(res)["2019-03-05"] == (0.0, 0.0, 0.0) and min(held(res)) == D(2019, 3, 7)


def test_event_windows_on_one_instrument_do_not_stack_and_end_at_the_latest_end():
    f = fam()
    h = hyp(f, *events(hold=4, mapping={"MX": "MXN", "MX2": "MXN", "BR": "BRL"}))
    st = prices()
    with_events(st, "MX", dated=[(D(2019, 3, 5), D(2019, 3, 5), D(2019, 3, 5)), (D(2019, 3, 7), D(2019, 3, 7), D(2019, 3, 7))],
                outcomes=[(D(2019, 3, 5), D(2019, 3, 5), D(2019, 3, 5)), (D(2019, 3, 7), D(2019, 3, 7), D(2019, 3, 7))])
    with_events(st, "MX2", dated=[(D(2019, 3, 8), D(2019, 3, 8), D(2019, 3, 8))],
                outcomes=[(D(2019, 3, 8), D(2019, 3, 8), D(2019, 3, 8))])
    res = run(h, f, st)
    # windows 6-11, 8-13 and 11-14 March on MXN: one unit throughout, to the latest end; BRL has no event
    assert held(res) == {d: 0.5 for d in CAL.sessions(D(2019, 3, 6), D(2019, 3, 14))}      # N = 2 distinct instruments
    assert held(res, "BRL") == {} and held(res, "ZAR") == {}
    assert max(abs(w).max() for w in res.decisions.values()) == 0.5


def test_event_window_works_on_a_universe_with_no_built_in_event_series_and_crosses_the_year():
    assert CP.UNIVERSES["U_FX_H10"].events == {}                         # the old 'event' kind cannot compile here
    f = fam("-")
    h = hyp(f, *events(hold=3, mapping={"ZA": "ZAR"}))
    assert CP.check_hypothesis(h) == []
    st = with_events(prices(), "ZA", dated=[(D(2018, 12, 27), D(2018, 12, 3), D(2018, 12, 3))],
                     outcomes=[(D(2018, 12, 27), D(2018, 12, 28), D(2018, 12, 28))])
    assert held(run(h, f, st), "ZAR") == {D(2018, 12, 31): -1.0, D(2019, 1, 2): -1.0, D(2019, 1, 3): -1.0}


# ---------------------------------------------------------------- per-variant horizons

def test_each_variant_registers_with_its_own_horizon():
    f = fam()
    sig, _, _ = tax(exit_=1)
    h = hyp(f, sig, {"entry_sessions": [0, 2, 5]}, 7)
    exes = list(CP.iter_executables(f, h, CODE))
    assert [x.horizon_sessions for x in exes] == [2, 4, 7]               # entry + exit + 1 + reversal
    assert [x.timing["horizon_sessions"] for x in exes] == [2, 4, 7]
    assert all({k: v for k, v in x.timing.items() if k != "horizon_sessions"} ==
               {k: v for k, v in h["timing"].items() if k != "horizon_sessions"} for x in exes)
    specs = {S.spec_hash(sp): sp for x in exes for sp in (x.executable, x.variant, x.hypothesis, x.family)}
    manifest = {"batch": 9, "channel": "adaptive"}
    merged = datetime(2026, 11, 13, 15, 0, tzinfo=timezone.utc)
    regs = {i.payload["spec_hash"]: i.payload for i in RN.registration_intents(
        manifest, specs, merged=merged, merge_commit=CODE, witness=None, batch_number=9)}
    for x in exes:
        p = regs[x.spec_hash]
        assert p["horizon_sessions"] == x.horizon_sessions and p["channel"] == "adaptive"     # the channel is kept
        assert p["first_window_end"] == CAL.advance(D.fromisoformat(p["first_observation"]), x.horizon_sessions).isoformat()
    assert len({p["first_window_end"] for p in regs.values()}) == 3
    # the declared horizon must be the grid's largest, so the hypothesis does not state a misleading one
    assert any("largest outcome horizon" in e for e in CP.check_hypothesis(hyp(f, sig, {"entry_sessions": [0, 2, 5]}, 4)))
    # an event_window grid: delay + hold
    sig, _, _ = events()
    he = hyp(f, {k: v for k, v in sig.items() if k != "entry_delay_sessions"},
             {"entry_delay_sessions": [0, 1], "hold_sessions": [1, 5]}, 6)
    assert [x.horizon_sessions for x in CP.iter_executables(f, he, CODE)] == [1, 5, 2, 6]


def test_other_kinds_keep_their_declared_horizon():
    req = mockgen.blind_request(n_families=10, max_hypotheses=2, domains=("syn_daily",))
    from manhattan.generate import parse_reply
    fams, hyps = parse_reply(mockgen.mock_reply(req, n=10), "blind")
    for x in CP.iter_batch(fams, hyps, CODE):
        assert x.timing is x.hypothesis["timing"]                        # the very mapping the spec declared
        assert x.horizon_sessions == x.hypothesis["timing"]["horizon_sessions"]


# ---------------------------------------------------------------- look-ahead

def _go(h, f):
    def go(store):
        return run(h, f, store, D(2018, 6, 1), D(2019, 12, 31))
    return go


CUTOFFS = ["2018-12-10", "2018-12-14", "2018-12-17", "2019-01-09", "2019-01-16", "2019-03-06", "2019-03-18", "2019-07-01"]


@pytest.mark.parametrize("sizing", ["EW", "VT10"])
def test_scheduled_window_passes_the_lookahead_check(sizing):
    """Two tampers. ``lookahead.tampered_after`` replaces every value available after the cut-off by a very
    different number (a record then states no date at all, and prices jump, so it is run long-only: a short leg
    would lose more than its capital on the tampered prices). ``records.tampered_after`` moves the dates that
    calendar entries state and nudges prices, and is run with the reversal leg and the '-' sign."""
    f, g = fam("+"), fam("-")
    st = with_mx(prices(seed=1), lists_2019(D(2018, 12, 14)))
    long_only = hyp(f, *tax(entry=3, exit_=1, instruments="all"), sizing=sizing)
    assert any(w.any() for w in _go(long_only, f)(st).decisions.values())
    assert lookahead.violations(_go(long_only, f), st, CUTOFFS) == []
    h = hyp(g, *tax(entry=3, exit_=1, reversal=2), sizing=sizing)
    assert lookahead.violations(_go(h, g), st, CUTOFFS, tamper=R.tampered_after) == []
    hm = hyp(f, *month_end(entry=3, exit_=1), sizing=sizing)
    assert lookahead.violations(_go(hm, f), prices(seed=1), CUTOFFS) == []
    hr = hyp(g, *month_end(entry=3, exit_=1, reversal=2), sizing=sizing)
    assert lookahead.violations(_go(hr, g), prices(seed=1), CUTOFFS, tamper=R.tampered_after) == []


@pytest.mark.parametrize("sizing", ["EW", "VT10"])
def test_event_window_passes_the_lookahead_check(sizing):
    f = fam()
    h = hyp(f, *events(hold=4, delay=1, mapping={"MX": "MXN", "BR": "BRL"}), sizing=sizing)
    st = prices(seed=2)
    rng = np.random.default_rng(5)
    sessions = CAL.sessions(D(2018, 7, 2), D(2019, 11, 29))
    for key in ("MX", "BR"):
        picks = sorted(rng.choice(len(sessions) - 5, 14, replace=False))
        with_events(st, key, dated=[(sessions[i], sessions[max(i - 20, 0)], sessions[max(i - 20, 0)]) for i in picks],
                    outcomes=[(sessions[i], sessions[i + 1], sessions[i + int(rng.integers(1, 4))]) for i in picks])
    assert any(w.any() for w in _go(h, f)(st).decisions.values())
    assert lookahead.violations(_go(h, f), st, CUTOFFS) == []
    assert lookahead.violations(_go(h, f), st, CUTOFFS, tamper=R.tampered_after) == []


def test_the_lookahead_check_catches_a_record_seen_early():
    """The check can fail: when calendar or event records are visible before they were published, a later change to
    them changes an earlier decision."""
    f = fam()
    h = hyp(f, *tax(entry=3))
    st = with_mx(prices(seed=1), lists_2019(D(2019, 3, 1)))              # published too late for January and February
    early = lambda s: R.seen_early(s, MX.DEADLINES, 60)                  # ...but seen two months early
    assert lookahead.violations(_go(h, f), st, ["2019-02-28"], tamper=R.tampered_after) == []
    assert lookahead.violations(_go(h, f), st, ["2019-02-28"], prepare=early, tamper=R.tampered_after) != []
    he = hyp(f, *events(hold=3))
    se = with_events(prices(seed=1), dated=[(D(2019, 3, 5), D(2019, 2, 1), D(2019, 2, 1))],
                     outcomes=[(D(2019, 3, 5), D(2019, 3, 6), D(2019, 3, 6))])
    peek = lambda s: R.seen_early(s, SK.event_tables("synthetic_events", "MX")[1], 5)
    assert lookahead.violations(_go(he, f), se, ["2019-03-04"]) == []
    assert lookahead.violations(_go(he, f), se, ["2019-03-04"], prepare=peek) != []


def test_a_record_added_after_t_changes_nothing_at_or_before_t():
    f = fam()
    h = hyp(f, *tax(entry=2))
    base = run(h, f, with_mx(prices(), lists_2019()))
    more = lists_2019() + [MX.HolidayList(2018, D(2019, 5, 6), frozenset({D(2018, 3, 19)}))]    # 2018 list, known in 2019
    other = run(h, f, with_mx(prices(), more))
    cut = "2019-05-06"
    assert {d: w for d, w in decisions(base).items() if d <= cut} == {d: w for d, w in decisions(other).items() if d <= cut}
    he = hyp(f, *events(hold=3))
    one = [(D(2019, 3, 5), D(2019, 3, 5), D(2019, 3, 5))]
    two = one + [(D(2019, 3, 6), D(2019, 3, 8), D(2019, 3, 8))]
    a = run(he, f, with_events(prices(), dated=one, outcomes=one))
    b = run(he, f, with_events(prices(), dated=two, outcomes=two))
    assert {d: w for d, w in decisions(a).items() if d <= "2019-03-07"} == \
        {d: w for d, w in decisions(b).items() if d <= "2019-03-07"}
    assert decisions(a)["2019-03-08"] != decisions(b)["2019-03-08"]      # and it does count once it is known


# ---------------------------------------------------------------- determinism and refusals

def test_the_same_spec_gives_the_same_hash_and_the_same_strategy():
    f = fam("-")
    for sig, grid, horizon in (tax(entry=2, reversal=1), events(hold=3)):
        h = hyp(f, sig, grid, horizon)
        a, b = exe_of(h, f), exe_of(S.hypothesis(f, **{k: v for k, v in h.items() if k not in ("level", "family")}), f)
        assert a.spec_hash == b.spec_hash and a.id == b.id and a.params == b.params
        again = CP.from_specs(a.executable, a.variant, a.hypothesis, a.family)
        assert again.spec_hash == a.spec_hash and again.horizon_sessions == a.horizon_sessions
        st = with_events(with_mx(prices(seed=4)), dated=[(D(2019, 3, 5), D(2019, 3, 5), D(2019, 3, 5))],
                         outcomes=[(D(2019, 3, 5), D(2019, 3, 5), D(2019, 3, 5))])
        w = lambda: Reader(st, caller="session", domain="fx_daily", fence=FENCE).window(START, END)
        r1, r2, r3 = (backtest.run(w(), x.strategy()) for x in (a, b, again))
        assert r1.result_hash() == r2.result_hash() == r3.result_hash() and any(v.any() for v in r1.decisions.values())


def test_the_window_kinds_are_not_offered_to_the_blind_generator():
    assert set(SK.KINDS) == {"scheduled_window", "event_window"} and not set(SK.KINDS) & set(CP.KINDS)
    assert set(CP.ALL_KINDS) == set(CP.KINDS) | set(SK.KINDS)
    prompt = mockgen.blind_request(n_families=3, max_hypotheses=2, domains=("fx_daily",)).prompt
    assert "scheduled_window" not in prompt and "event_window" not in prompt
    assert set(SK.ANCHORS) == {"month_end_last_session", "mx_tax_deadline"} and SK.CONDITIONS == {}


def test_what_does_not_compile():
    f = fam()
    sig, grid, horizon = tax(entry=1)
    ok = hyp(f, sig, grid, horizon)
    assert CP.check_hypothesis(ok) == []

    def problems(**change):
        return " | ".join(CP.check_hypothesis({**ok, **change}))

    assert "frequency must be 'D'" in problems(frequency="W")
    assert "registered publication contract" in problems(data_sources=fx_sources())
    altered = {**R.contract("mx_tax_deadlines"), "frequency": "irregular"}
    assert "registered publication contract" in problems(data_sources=fx_sources() + [altered])
    assert "largest outcome horizon" in problems(timing={**ok["timing"], "horizon_sessions": 5})
    for bad, msg in [({"anchor": "full_moon"}, "anchor must be one of"), ({"instruments": "TRY"}, "not in universe"),
                     ({"exit_offset": -1}, "whole number"), ({"exit_offset": True}, "whole number"),
                     ({"exit_offset": 1.5}, "whole number"), ({"reversal_sessions": 61}, "whole number"),
                     ({"condition": "month_is_quarter_end"}, "no condition is registered"),
                     ({"colour": 1}, "no parameter"), ({"instruments": ["MXN", "BRL"]}, "one instrument name")]:
        assert msg in problems(signal={**ok["signal"], **bad}), bad
    assert "needs" in problems(signal={k: v for k, v in ok["signal"].items() if k != "exit_offset"})
    assert "fixed and varied" in problems(signal={**ok["signal"], "entry_sessions": 1})
    sig, grid, horizon = events()
    ev = hyp(f, sig, grid, horizon)
    assert CP.check_hypothesis(ev) == []
    for bad, msg in [({"anchor_rule": "event_date"}, "anchor_rule must be one of"),
                     ({"event_source": "rumours"}, "event_source must be one of"),
                     ({"instruments": {"MX": "TRY"}}, "not in universe"), ({"instruments": {}}, "must map"),
                     ({"instruments": {"M X": "MXN"}}, "must map"), ({"instruments": "MXN"}, "must map"),
                     ({"entry_delay_sessions": -1}, "whole number")]:
        assert msg in " | ".join(CP.check_hypothesis({**ev, "signal": {**ev["signal"], **bad}})), bad
    assert "whole number" in " | ".join(CP.check_hypothesis({**ev, "grid": {"hold_sessions": [0]}}))
    with pytest.raises(CP.CompileError):
        next(CP.iter_executables(f, {**ok, "frequency": "M"}, CODE))


def test_defaults_are_filled_at_compile_time_and_never_written_into_the_spec():
    f = fam()
    sig, grid, horizon = tax(entry=1)
    short = hyp(f, {k: v for k, v in sig.items() if k != "reversal_sessions"}, grid, horizon)
    x = exe_of(short, f)
    assert "reversal_sessions" not in short["signal"] and x.params["reversal_sessions"] == 0
    st = with_mx(prices())
    assert decisions(run(short, f, st)) == decisions(run(hyp(f, sig, grid, horizon), f, st))


# ---------------------------------------------------------------- the condition hook (nothing registered)

def test_the_condition_hook_is_called_once_per_window_with_the_first_decision_view(monkeypatch):
    seen = []

    def only_march(view, legs):
        seen.append((str(view.t), legs.anchor_session))
        return legs.anchor_session.month == 3

    monkeypatch.setitem(SK.CONDITIONS, "test_only_march", only_march)    # a test stub; nothing is registered in the code
    f = fam()
    sig, grid, horizon = month_end(entry=2, exit_=1, instruments="MXN")
    h = hyp(f, {**sig, "condition": "test_only_march"}, grid, horizon)
    got = held(run(h, f, prices(), D(2019, 1, 2), D(2019, 5, 31)))
    assert list(got) == [D(2019, 3, 27), D(2019, 3, 28), D(2019, 3, 29), D(2019, 4, 1)]     # the other windows are skipped
    # every call saw the view of the window's first decision session, the close of back(E, 1), and nothing later
    assert seen and all(t == str(SES.back(SES.back(a, 2), 1)) for t, a in seen)


# ---------------------------------------------------------------- record tables

def test_record_tables_hold_future_dates_point_in_time():
    assert R.decode_day(R.encode_day(D(2019, 3, 18))) == D(2019, 3, 18)
    assert R.decode_day(17973.5) is None and R.decode_day(float("nan")) is None and R.decode_day(1e9) is None
    recs = [R.Record(D(2018, 12, 14), D(2018, 12, 15), d) for d in (D(2019, 3, 18), D(2019, 1, 1), D(2019, 4, 19))] \
        + [R.Record(D(2019, 2, 1), D(2019, 2, 4), D(2019, 9, 16))]
    rows = R.table_rows(recs)
    assert list(rows) == ["#00", "#01", "#02"] and [len(v) for v in rows.values()] == [2, 1, 1]
    st = prices()
    assert R.add_table(st, "cal", recs) == 4
    w = Reader(st, caller="session", domain="fx_daily", fence=FENCE).window(D(2018, 12, 3), D(2019, 6, 28))
    cal = np.array(CAL.sessions(D(2018, 12, 3), D(2019, 6, 28)), dtype="datetime64[D]")
    at = lambda day: R.read_table(backtest.View(w, cal, int(np.flatnonzero(cal == np.datetime64(day))[0]), FX), "cal")
    assert at("2018-12-14") == []                                        # published that day, usable from the next
    assert [d for d, _ in at("2018-12-17")] == [D(2019, 1, 1), D(2019, 3, 18), D(2019, 4, 19)]     # dates still ahead
    assert at("2019-02-04")[-1] == (D(2019, 9, 16), D(2019, 2, 4))
    with pytest.raises(R.RecordError):
        R.Record(D(2019, 1, 2), D(2019, 1, 1), D(2019, 3, 1))            # usable before it was published
    # a record published before the window starts is not seen: the reader finds nothing, which fails closed
    late_window = Reader(st, caller="session", domain="fx_daily", fence=FENCE).window(D(2019, 1, 2), D(2019, 6, 28))
    cal2 = np.array(CAL.sessions(D(2019, 1, 2), D(2019, 6, 28)), dtype="datetime64[D]")
    assert [d for d, _ in R.read_table(backtest.View(late_window, cal2, 40, FX), "cal")] == [D(2019, 9, 16)]


def test_the_warm_up_reaches_back_to_the_publication_of_the_records():
    f = fam()
    assert exe_of(hyp(f, *tax()), f).warmup_days >= 550 > exe_of(hyp(f, *month_end()), f).warmup_days
    assert exe_of(hyp(f, *month_end(entry=5, exit_=4)), f).warmup_days == int(10 * 7 / 5) + 30
    assert exe_of(hyp(f, *events(hold=3)), f).warmup_days == int(3 * 7 / 5) + 30 + SK.EVENT_SOURCES["synthetic_events"].lead_days
    assert exe_of(hyp(f, *tax(), sizing="VT10"), f).warmup_days == int(91 * 7 / 5) + 30 + 550     # the vol burn-in too


def test_the_mechanical_critic_reads_a_window_hypothesis_like_any_other():
    from manhattan.ops import critic_rules as CR
    f = fam()
    sig, _, _ = tax(exit_=1)
    reason = "the lead with which the counterparty funds a filing is uncertain within this range of sessions"
    ok = hyp(f, sig, {"entry_sessions": [0, 2, 5]}, 7,
             grid_justification={"entry_sessions": {"reason": reason, "mechanism_range": [0, 5]}})
    rev = CR.review([f], [ok])[0]
    assert rev["blocks"] == [] and rev["raw_variants"] == 3
    unjustified = CR.review([f], [hyp(f, sig, {"entry_sessions": [0, 2, 5]}, 7)])[0]
    assert {b["reason"] for b in unjustified["blocks"]} == {"unjustified_dimension"}       # the same rules apply
    wrong = CR.review([f], [hyp(f, sig, {"entry_sessions": [0]}, 9)])[0]
    assert {b["reason"] for b in wrong["blocks"]} == {"not_compilable"}


def test_a_view_can_look_back_but_never_ahead():
    w = Reader(prices(), caller="session", domain="fx_daily", fence=FENCE).window(D(2019, 3, 1), D(2019, 4, 30))
    cal = np.array(CAL.sessions(D(2019, 3, 1), D(2019, 4, 30)), dtype="datetime64[D]")
    view = backtest.View(w, cal, 10, FX)
    assert str(view.at(D(2019, 3, 5)).t) == "2019-03-05" and view.at(cal[10].astype(object)).index == 10
    assert view.at(D(2019, 3, 9)) is None                                # a Saturday: not a day of the run
    with pytest.raises(ValueError, match="later"):
        view.at(cal[11].astype(object))
    assert view.has("fx_MXN") and not view.has("mx_tax_deadlines#00")
