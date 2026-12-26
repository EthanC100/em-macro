"""Point-in-time record tables: calendar entries and event records, held in a ``PitStore`` (signal kinds E).

A ``PitStore`` series holds one number per period, and a value can never be available before the period it
describes. A calendar entry breaks both habits: a holiday list published in December states dates of the next year,
and one publication states many dates at once. A **record table** keeps such records inside the store's rules, so
that they come out through the one door (a ``Window``, as of a day) like every other value:

    value      the date the record states, as whole days since 1970-01-01 (``encode_day``)
    period     the day the record was published (``period_label: publication_date``)
    available  the first day at whose close the record may be used (``usable_day`` / ``usable_day_after_date``)
    lanes      a table ``name`` is the series ``name#00``, ``name#01``, ...: the i-th record of each publication day
               (ordered by the date it states) is in lane i, so no lane holds two records of one period

Reading a table as of a day (``read_table``) returns every record available by that day and published inside the
window, with the day each became usable. Rules that follow from the store, not from this module:

- **First seen, never retracted.** A later publication adds records; it never removes or replaces one (the
  repository's rule for revisions: ``manhattan.ops.data``, Protocol v3 section 6.6). An amended list that withdraws a
  date is not modelled (open question in docs/manhattan/ops/SIGNAL_KINDS.md).
- **A record must lie inside the window.** A window that starts after a record's publication day does not see it
  (the reader then finds no record, which fails closed). ``manhattan.ops.signal_kinds`` adds each anchor's
  publication lead to the executable's warm-up for this reason.
- **A value that is not a whole day number is no record.** It is skipped, never rounded.

``SOURCES`` holds the publication contracts (``manhattan.availability``) of the record sources registered so far.
None of them has a capture adapter: ``manhattan.ops.data`` captures daily-lag sources only, so these tables are
filled from synthetic data and fixtures, never fetched.
"""
from __future__ import annotations

import copy
import math
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from manhattan.availability import validate_source
from manhattan.engine import lookahead
from manhattan.engine.pit import PitStore

from . import timing as TM

EPOCH = date(1970, 1, 1)
FIRST_DAY, LAST_DAY = date(1900, 1, 1), date(2200, 1, 1)
MAX_LANES = 64


class RecordError(ValueError):
    pass


@dataclass(frozen=True, order=True)
class Record:
    """One dated record: ``day`` is the date it states; it was published on ``published`` and may be used from
    the close of ``available``."""
    published: date
    available: date
    day: date

    def __post_init__(self):
        for f in (self.published, self.available, self.day):
            if not isinstance(f, date) or isinstance(f, datetime):
                raise RecordError("a record holds calendar dates")
        if self.available < self.published:
            raise RecordError("a record cannot be usable before it was published")
        if not FIRST_DAY <= self.day <= LAST_DAY:
            raise RecordError("a record's date is out of range")


def encode_day(d: date) -> float:
    return float((d - EPOCH).days)


def decode_day(value) -> date | None:
    """The date a stored value states, or ``None`` when it is not a whole day number in range."""
    try:
        v = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(v) or v != math.floor(v):
        return None
    lo, hi = (FIRST_DAY - EPOCH).days, (LAST_DAY - EPOCH).days
    if not lo <= v <= hi:
        return None
    return EPOCH + timedelta(days=int(v))


def usable_day(moment: datetime, cal: TM.Calendar, *, inclusive: bool = False) -> date:
    """The day at whose close something published at ``moment`` may first be used, on ``cal``'s clock.

    ``inclusive=False``: the close must be strictly after the moment ("the first close after", the rule of
    ``manhattan.ops.data`` for captures). ``inclusive=True``: a close exactly at the moment counts ("at or after").
    The day need not be a session: a reader uses the record at the first session on or after it."""
    if not isinstance(moment, datetime) or moment.tzinfo is None or moment.utcoffset() is None:
        raise RecordError("a publication time must carry its zone")
    local = moment.astimezone(ZoneInfo(cal.tz))
    t = local.timetz().replace(tzinfo=None)
    same_day = t <= cal.close if inclusive else t < cal.close
    return local.date() if same_day else local.date() + timedelta(days=1)


def usable_day_after_date(published: date) -> date:
    """For a publication known by its date only: usable from the first close after that date has ended (the
    conservative reading, the day after)."""
    return published + timedelta(days=1)


def lane(name: str, i: int) -> str:
    return f"{name}#{i:02d}"


def table_rows(records) -> dict[str, list[tuple[date, float, date]]]:
    """Lane series -> rows ``(period, value, available)`` of a table, in a fixed order."""
    by_day: dict[date, list[Record]] = {}
    for r in sorted(set(records)):
        if not isinstance(r, Record):
            raise RecordError("a table holds Record objects")
        by_day.setdefault(r.published, []).append(r)
    out: dict[int, list] = {}
    for published in sorted(by_day):
        rows = sorted(by_day[published], key=lambda r: (r.day, r.available))
        if len(rows) > MAX_LANES:
            raise RecordError(f"more than {MAX_LANES} records were published on {published}")
        for i, r in enumerate(rows):
            out.setdefault(i, []).append((r.published, encode_day(r.day), r.available))
    return {f"#{i:02d}": rows for i, rows in sorted(out.items())}


def add_table(store: PitStore, name: str, records, *, reconstructed: bool = False) -> int:
    """Add a record table to ``store``; returns how many records it holds. ``reconstructed`` marks records whose
    publication days are assumed rather than captured (they can never be confirmatory evidence)."""
    if not isinstance(name, str) or not name or "#" in name:
        raise RecordError("a table needs a name without '#'")
    n = 0
    for suffix, rows in table_rows(records).items():
        store.add(name + suffix, [r[0] for r in rows], [r[1] for r in rows], available=[r[2] for r in rows],
                  reconstructed=reconstructed)
        n += len(rows)
    return n


def read_table(view, name: str) -> list[tuple[date, date]]:
    """``(day, available)`` of every record of table ``name`` known at the view's decision, in date order. A table
    that is not in the data at all has no records."""
    out = set()
    for i in range(MAX_LANES):
        series = lane(name, i)
        if not view.has(series):
            break
        _, values, available = view.known(series)
        for v, a in zip(values, available):
            d = decode_day(v)
            if d is not None:
                out.add((d, a.astype("datetime64[D]").astype(object)))
    return sorted(out)


def is_lane(series: str) -> bool:
    head, sep, tail = series.rpartition("#")
    return bool(sep and head and len(tail) == 2 and tail.isdigit())


# ---------------------------------------------------------------- look-ahead tooling for records

def tampered_after(store: PitStore, cutoff, seed: int = 0) -> PitStore:
    """The ``tamper`` step of ``lookahead.violations`` for stores with record tables: every record that became
    available after ``cutoff`` states a different date, and every other late value is slightly different."""
    return lookahead.tampered_dates_after(store, cutoff, seed, is_record=is_lane)


def seen_early(store: PitStore, table: str, days: int) -> PitStore:
    """A copy of ``store`` in which the records of ``table`` are published and usable ``days`` days too early: the
    error the look-ahead test exists to catch (its ``prepare`` step, like ``lookahead.shifted`` for prices)."""
    return lookahead.seen_early(store, lambda name: is_lane(name) and name.rpartition("#")[0] == table, days)


# ---------------------------------------------------------------- registered record sources (contracts only)

UNVERIFIED_MX = (
    "(a) the statute references for the filing dates",
    "(b) the holiday sources (the CNBV list as published in the DOF, and each year's publication date)",
    "(c) whether CFF art. 12 extends a deadline that falls on a Friday when filed through authorised banks",
    "(d) whether tax-deadline business days follow the SAT's dias inhabiles (for example Holy Thursday and Friday, "
    "and the authority's vacation periods) rather than the CNBV bank-holiday list",
)

SOURCES = {
    # deterministic synthetic records for tests; never a market, never a real calendar
    "synthetic_events": {
        "name": "synthetic_events", "frequency": "irregular", "period_label": "publication_date",
        "availability": {"kind": "release_dates", "reference": "deterministic synthetic fixture",
                         "day_mapping": "usable at the close of the availability day given with each record"}},
    # A01 (Mexican tax deadlines). Both contracts are UNVERIFIED: nothing below was checked against a primary source.
    "mx_bank_holidays": {
        "name": "mx_bank_holidays", "frequency": "annual", "period_label": "publication_date",
        "availability": {
            "kind": "release_dates",
            "reference": "UNVERIFIED. Intended source: the annual list of days on which supervised financial "
                         "entities close, issued by the Comision Nacional Bancaria y de Valores (CNBV) and published "
                         "in the Diario Oficial de la Federacion (DOF). The holiday source and each year's "
                         "publication date are unverified (item b); nothing was fetched.",
            "day_mapping": "a year's list is usable from the first close after its DOF publication date: the day "
                           "after that date (a date-only publication is taken to be known once its day has ended)"},
        "unverified": list(UNVERIFIED_MX)},
    "mx_tax_deadlines": {
        "name": "mx_tax_deadlines", "frequency": "annual", "period_label": "publication_date",
        "availability": {
            "kind": "release_dates",
            "reference": "UNVERIFIED. Rule-generated, not published: the 17th of each month (monthly provisional "
                         "ISR and VAT) and 31 March (annual return of legal entities), each rolled forward to the "
                         "next Mexican banking business day per mx_bank_holidays. The statute references (item a), "
                         "the holiday sources (item b), the CFF art. 12 Friday extension (item c) and whether the "
                         "SAT's dias inhabiles apply instead of the CNBV list (item d) are all unverified; items c "
                         "and d are not implemented.",
            "day_mapping": "a year's deadlines are usable once the rule and that year's mx_bank_holidays list are "
                           "both available: the later of the two availability days"},
        "unverified": list(UNVERIFIED_MX)},
}
for _contract in SOURCES.values():
    validate_source(_contract)


def contract(name: str) -> dict:
    """A copy of a record source's publication contract, as a hypothesis declares it in ``data_sources``. The
    contract's text is part of every spec that declares it: to change a contract, register a new source name."""
    try:
        return copy.deepcopy(SOURCES[name])
    except KeyError:
        raise RecordError(f"unknown record source {name}; known: {sorted(SOURCES)}") from None
