"""Record sources for A01 (Mexican tax deadlines): ``mx_bank_holidays`` and ``mx_tax_deadlines``.

**Everything here is UNVERIFIED** (the four items of ``manhattan.ops.records.UNVERIFIED_MX``): the statute
references, the holiday sources, the CFF art. 12 Friday extension and whether the SAT's dias inhabiles apply instead
of the CNBV list. Items (c) and (d) are **not implemented**. Nothing is fetched: holiday lists come from fixtures or
from synthetic data, and a fixture marked unverified is loaded as ``reconstructed`` (never confirmatory evidence).

``mx_bank_holidays``  one list per year: the days (besides Saturdays and Sundays) on which banks close, and the day
the list was published. A year's list is usable from the first close after its publication date
(``records.usable_day_after_date``). Two lists for one year: the first published is kept, the later one is counted
as a revision and never applied (the repository's rule for revisions).

``mx_tax_deadlines``  rule-generated from the lists: the 17th of each month and 31 March, each rolled forward to
the next business day. A year's deadlines are usable once the rule and that year's list are both available. The
rolling calendar is a parameter (``BusinessDays``): ``BankingDays`` (weekdays that are not on the year's list) is
the only one written, and a different definition can be passed to ``tax_deadline_records`` without touching the
rule. A year the definition does not know has no deadlines (fail closed).
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path
from typing import Protocol

from manhattan.engine.pit import PitStore

from . import records as R

HOLIDAYS, DEADLINES = "mx_bank_holidays", "mx_tax_deadlines"
MAX_ROLL_DAYS = 14


class MxCalendarError(ValueError):
    pass


@dataclass(frozen=True)
class HolidayList:
    """One year's list as published: ``holidays`` are the closing days other than Saturdays and Sundays."""
    year: int
    published: date
    holidays: frozenset

    def __post_init__(self):
        if any(not isinstance(d, date) or d.year != self.year for d in self.holidays):
            raise MxCalendarError(f"the {self.year} list holds a day that is not in {self.year}")

    @property
    def available(self) -> date:
        return R.usable_day_after_date(self.published)


def first_seen(lists) -> tuple[dict[int, HolidayList], int]:
    """(the first published list of each year, how many later lists were ignored as revisions)."""
    out: dict[int, HolidayList] = {}
    revisions = 0
    for h in sorted(lists, key=lambda h: (h.published, h.year, sorted(h.holidays))):
        if h.year in out:
            revisions += 1
        else:
            out[h.year] = h
    return out, revisions


class BusinessDays(Protocol):
    """A business-day definition for rolling deadlines: the rolling calendar is this object, so another definition
    (for example the SAT's dias inhabiles, item d) is swapped in by passing a different one. ``years`` are the years
    it knows; for each, ``published`` is the day the definition was public and ``available`` the day from whose
    close it may be used; ``is_business_day`` is asked only about days of known years."""

    def years(self) -> list[int]: ...

    def published(self, year: int) -> date: ...

    def available(self, year: int) -> date: ...

    def is_business_day(self, d: date) -> bool: ...


class BankingDays:
    """Banking business days per ``mx_bank_holidays``: Monday to Friday, not on the year's (first published) list."""

    def __init__(self, lists):
        self.lists, self.revisions = first_seen(lists)

    def years(self) -> list[int]:
        return sorted(self.lists)

    def published(self, year: int) -> date:
        return self.lists[year].published

    def available(self, year: int) -> date:
        return self.lists[year].available

    def is_business_day(self, d: date) -> bool:
        if d.year not in self.lists:
            raise MxCalendarError(f"no bank-holiday list is known for {d.year}")
        return d.weekday() < 5 and d not in self.lists[d.year].holidays


def nominal_deadlines(year: int) -> list[date]:
    """The filing dates before rolling: the 17th of each month, and 31 March."""
    return sorted([date(year, m, 17) for m in range(1, 13)] + [date(year, 3, 31)])


def roll_forward(d: date, days: BusinessDays) -> date | None:
    """``d`` if it is a business day, else the next one; ``None`` when that cannot be decided within one year's
    definition (the roll would leave the year, or no business day is found)."""
    year = d.year
    for _ in range(MAX_ROLL_DAYS + 1):
        if d.year != year:
            return None
        if days.is_business_day(d):
            return d
        d += timedelta(days=1)
    return None


def tax_deadline_records(days: BusinessDays, *, rule_published: date) -> list[R.Record]:
    """The ``mx_tax_deadlines`` table: one record per rolled deadline of every year the business-day definition
    knows. A year it does not know has no deadlines (fail closed). ``rule_published`` is the day the filing rule
    itself was public (UNVERIFIED, item a). A year's deadlines are usable once the rule and that year's definition
    are both available."""
    rule_available = R.usable_day_after_date(rule_published)
    out = []
    for year in days.years():
        published = max(rule_published, days.published(year))
        available = max(rule_available, days.available(year))
        for nominal in nominal_deadlines(year):
            rolled = roll_forward(nominal, days)
            if rolled is not None:
                out.append(R.Record(published, available, rolled))
    return out


def holiday_records(lists) -> list[R.Record]:
    """The ``mx_bank_holidays`` table: one record per listed closing day."""
    kept, _ = first_seen(lists)
    return [R.Record(h.published, h.available, d) for h in kept.values() for d in sorted(h.holidays)]


def add_to_store(store: PitStore, lists, *, rule_published: date, days: BusinessDays | None = None,
                 reconstructed: bool = True) -> dict:
    """Add both tables to ``store``; ``days`` (default ``BankingDays(lists)``) is the rolling calendar.
    ``reconstructed`` stays ``True`` until the lists and their publication days are verified against a primary
    source."""
    lists = list(lists)
    days = days if days is not None else BankingDays(lists)
    return {HOLIDAYS: R.add_table(store, HOLIDAYS, holiday_records(lists), reconstructed=reconstructed),
            DEADLINES: R.add_table(store, DEADLINES, tax_deadline_records(days, rule_published=rule_published),
                                   reconstructed=reconstructed)}


def load_fixture(path: Path) -> tuple[list[HolidayList], dict]:
    """(holiday lists, the fixture's header) from a fixture file. A fixture must say whether it is verified; one
    that is not must be loaded with ``reconstructed=True``."""
    body = json.loads(Path(path).read_text(encoding="utf-8"))
    if body.get("source") != HOLIDAYS or body.get("verified") is not False and body.get("verified") is not True:
        raise MxCalendarError("not an mx_bank_holidays fixture, or it does not say whether it is verified")
    lists = [HolidayList(int(row["year"]), date.fromisoformat(row["published"]),
                         frozenset(date.fromisoformat(d) for d in row["holidays"])) for row in body["lists"]]
    header = {k: v for k, v in body.items() if k != "lists"}
    header["rule_published"] = date.fromisoformat(body["rule_published"])
    return lists, header
