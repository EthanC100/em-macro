"""Rule calendars (manhattan/ops/rule_calendars.py): TARGET, published holiday lists, gotobi. Synthetic lists only."""
from __future__ import annotations

from datetime import date

import pytest

from manhattan.ops import rule_calendars as RC


def test_target_closing_days_follow_the_rule():
    t = RC.TargetDays()
    h = t.holidays(2019)
    assert h == {date(2019, 1, 1), date(2019, 4, 19), date(2019, 4, 22), date(2019, 5, 1), date(2019, 12, 25),
                 date(2019, 12, 26)}
    assert not t.is_business_day(date(2019, 4, 22)) and t.is_business_day(date(2019, 4, 23))
    assert not t.is_business_day(date(2019, 4, 20))                      # a Saturday
    with pytest.raises(RC.CalendarRuleError):
        RC.TargetDays(first_year=2000)
    with pytest.raises(RC.CalendarRuleError):
        t.is_business_day(date(2101, 1, 3))


def _jp(year, published, days):
    return RC.HolidayList("tokyo", year, published, frozenset(days))


def test_listed_days_keep_the_first_list_and_refuse_unknown_years():
    a = _jp(2019, date(2018, 2, 1), [date(2019, 1, 1), date(2019, 3, 21)])
    b = _jp(2019, date(2018, 6, 1), [date(2019, 1, 1)])
    cal = RC.ListedDays("tokyo", [b, a])
    assert cal.revisions == 1 and not cal.is_business_day(date(2019, 3, 21))
    assert cal.available(2019) == date(2018, 2, 2)
    with pytest.raises(RC.CalendarRuleError, match="no holiday list"):
        cal.is_business_day(date(2020, 1, 6))
    with pytest.raises(RC.CalendarRuleError):
        RC.ListedDays("tokyo", [RC.HolidayList("seoul", 2019, date(2018, 1, 1), frozenset())])
    with pytest.raises(RC.CalendarRuleError):
        _jp(2019, date(2018, 1, 1), [date(2020, 1, 1)])


def test_gotobi_rolls_back_to_the_previous_business_day():
    cal = RC.ListedDays("tokyo", [_jp(2019, date(2018, 2, 1), [date(2019, 1, 1), date(2019, 3, 21), date(2019, 5, 6)])])
    g = dict(RC.gotobi_dates(2019, cal))
    assert date(2019, 1, 4) in g                                          # 5 Jan 2019 is a Saturday
    assert date(2019, 5, 2) not in g and date(2019, 5, 3) in g           # 5 May: Sunday -> Friday 3 May
    assert date(2019, 3, 20) in g                                         # month end 31 Mar (Sun) -> 29 Mar
    assert date(2019, 3, 29) in g
    assert all(u == date(2018, 2, 2) for u in g.values())
    with pytest.raises(RC.CalendarRuleError, match="fail closed"):
        RC.gotobi_dates(2020, cal)
    assert RC.ops_holidays(RC.TargetDays())(2019) == RC.TargetDays().holidays(2019)
