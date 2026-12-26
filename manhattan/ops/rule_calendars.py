"""Non-US rule calendars for record sources: TARGET, published holiday lists (Tokyo, EM centres) and gotobi dates.

Chat 02's decision 02-D12. This module is compatible with PR #115's conventions (``manhattan/ops/mx_calendar.py`` on
that branch, which this module does not import): a business-day definition is an object with ``years()``,
``published(year)``, ``available(year)`` and ``is_business_day(d)``, so a rule (for example gotobi) takes the
calendar as a parameter. A year the definition does not know is refused (fail closed). Two lists for one year keep
the first published one; later ones are counted as revisions and never applied.

* ``TargetDays``: the TARGET (euro RTGS) closing days, which are **rule-based** and published once for all years
  from 2002: 1 January, Good Friday, Easter Monday, 1 May, 25 and 26 December. Source: ECB, "TARGET closing days";
  the rule is fixed in the TARGET Guideline. Before 2002 (and in 2000-2001, when 31 December was also closed) the
  calendar refuses. ``published`` is the rule's publication (2001-01-01 is used as a conservative stand-in, marked
  UNVERIFIED, for the date the 2002 rule became public).
* ``ListedDays``: any centre whose holidays are published as yearly lists (Japan's national holidays, whose
  equinox dates are fixed only by the February gazette of the year before; Lunar New Year centres; EM central
  banks). Each list carries its publication date, and a year is usable from the session after it.
* ``gotobi_dates``: Tokyo's settlement days, the 5th, 10th, 15th, 20th and 25th and the month's last day. One that
  is not a business day moves to the **previous** business day (the market convention; UNVERIFIED against a
  primary source). It is computed for a year only when that year's definition is available.

Nothing is fetched. Lists come from fixtures or from captures (``manhattan.ops.vintages``, ``canonical_event``).
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

from .timing import easter

MAX_ROLL_DAYS = 14
TARGET_FIRST_YEAR = 2002
TARGET_RULE_PUBLISHED = date(2001, 1, 1)     # UNVERIFIED stand-in for the publication of the post-2001 rule


class CalendarRuleError(ValueError):
    pass


def usable_day_after(d: date) -> date:
    """A list published on day ``d`` is usable from the next weekday's close (time of day unknown: conservative)."""
    d += timedelta(days=1)
    while d.weekday() >= 5:
        d += timedelta(days=1)
    return d


class TargetDays:
    """TARGET business days: weekdays that are not TARGET closing days (rule-based from 2002)."""
    name = "target"

    def __init__(self, first_year: int = TARGET_FIRST_YEAR, last_year: int = 2100):
        if first_year < TARGET_FIRST_YEAR:
            raise CalendarRuleError("the TARGET rule here starts in 2002 (2000-2001 also closed 31 December)")
        self._years = range(first_year, last_year + 1)

    def years(self) -> list[int]:
        return list(self._years)

    def published(self, year: int) -> date:
        self._known(year)
        return TARGET_RULE_PUBLISHED

    def available(self, year: int) -> date:
        return usable_day_after(self.published(year))

    def holidays(self, year: int) -> frozenset:
        self._known(year)
        e = easter(year)
        return frozenset({date(year, 1, 1), e - timedelta(days=2), e + timedelta(days=1), date(year, 5, 1),
                          date(year, 12, 25), date(year, 12, 26)})

    def is_business_day(self, d: date) -> bool:
        return d.weekday() < 5 and d not in self.holidays(d.year)

    def _known(self, year: int) -> None:
        if year not in self._years:
            raise CalendarRuleError(f"TARGET: year {year} is outside the rule's range")


@dataclass(frozen=True)
class HolidayList:
    centre: str
    year: int
    published: date
    holidays: frozenset

    def __post_init__(self):
        if any(not isinstance(d, date) or d.year != self.year for d in self.holidays):
            raise CalendarRuleError(f"{self.centre} {self.year}: a listed day is not in {self.year}")


class ListedDays:
    """Business days of one centre from published yearly lists (first published list per year kept)."""

    def __init__(self, centre: str, lists):
        self.name = centre
        self.lists: dict = {}
        self.revisions = 0
        for h in sorted(lists, key=lambda h: (h.published, h.year, sorted(h.holidays))):
            if h.centre != centre:
                raise CalendarRuleError(f"a {h.centre} list given to the {centre} calendar")
            if h.year in self.lists:
                self.revisions += 1
            else:
                self.lists[h.year] = h

    def years(self) -> list[int]:
        return sorted(self.lists)

    def published(self, year: int) -> date:
        return self._list(year).published

    def available(self, year: int) -> date:
        return usable_day_after(self.published(year))

    def is_business_day(self, d: date) -> bool:
        return d.weekday() < 5 and d not in self._list(d.year).holidays

    def _list(self, year: int) -> HolidayList:
        if year not in self.lists:
            raise CalendarRuleError(f"{self.name}: no holiday list is known for {year}")
        return self.lists[year]


def roll_back(d: date, days) -> date | None:
    """``d`` if a business day, else the previous one within the same year (``None`` if that cannot be decided)."""
    year = d.year
    for _ in range(MAX_ROLL_DAYS + 1):
        if d.year != year:
            return None
        if days.is_business_day(d):
            return d
        d -= timedelta(days=1)
    return None


def gotobi_dates(year: int, days) -> list[tuple[date, date]]:
    """[(gotobi date, usable from)] for ``year`` on the business-day definition ``days`` (Tokyo's list)."""
    if year not in days.years():
        raise CalendarRuleError(f"{getattr(days, 'name', 'calendar')}: {year} is not known (fail closed)")
    out = []
    for m in range(1, 13):
        last = (date(year + (m == 12), m % 12 + 1, 1) - timedelta(days=1)).day
        for dd in sorted({5, 10, 15, 20, 25, last}):
            r = roll_back(date(year, m, dd), days)
            if r is None:
                raise CalendarRuleError(f"gotobi {year}-{m:02d}-{dd:02d}: no business day to roll back to")
            out.append((r, days.available(year)))
    return sorted(set(out))


def ops_holidays(days):
    """An ``ops.timing.Calendar`` holidays function (year -> frozenset) built from a definition: lets a TARGET or
    listed calendar be registered as an ops calendar without changing ops/timing.py's convention."""
    def fn(year: int) -> frozenset:
        if isinstance(days, TargetDays):
            return days.holidays(year)
        return frozenset(days._list(year).holidays)
    return fn
