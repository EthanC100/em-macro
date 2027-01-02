"""Signal kinds ``scheduled_window`` and ``event_window``: positions held around dates that are known point in time.

Both are generic building blocks, not hypotheses. They emit **unsigned raw weights**; ``manhattan.ops.compiler``
multiplies by the family's predicted sign, as for every other kind. Their targets depend on calendars and on
point-in-time records only, never on a price. Full description: docs/manhattan/ops/SIGNAL_KINDS.md.

**Timing convention (both kinds).** Sessions are those of the universe's calendar (``manhattan.ops.timing``).
``next(t)`` is the first session after ``t``; ``back(s, n)`` and ``adv(s, n)`` move ``n`` sessions. The target
decided at the close of session ``t`` applies to ``next(t)``: a session ``s`` is **held** when the decision at the
close of ``back(s, 1)`` carries the position. (In the engine, with the compiler's lag of 1, that decision is filled
at the close of ``s`` and earns the close-to-close return from ``s`` to ``next(s)``.) The signal is a function of
the view alone: it keeps no state, so the same data always give the same targets.

``scheduled_window``  parameters ``anchor``, ``entry_sessions``, ``exit_offset``, ``reversal_sessions`` (default 0),
``instruments`` (one instrument name, or ``"all"``).

    A  = the last session on or before the anchor date
    E  = back(A, entry_sessions)                 first held session of the main leg
    X  = adv(A, exit_offset)                     last held session of the main leg
    main leg      held on E..X, raw weight +1/N; the first decision is at the close of back(E, 1)
    reversal leg  held on adv(X, 1)..adv(X, reversal_sessions), raw weight -1/N (only if reversal_sessions > 0)
    horizon       entry_sessions + exit_offset + 1 + reversal_sessions

    N is the number of instruments named by ``instruments`` (the universe size for "all"), so a weight never changes
    because another window opened or closed. Windows never stack: one unit while any main leg is open, and where a
    main leg and a reversal leg overlap the main leg wins. A window exists only if its anchor date was usable at
    the close of back(E, 1); otherwise the whole window is skipped, never started late. An anchor calendar with no
    known record for a period has no window there (fail closed).

``event_window``  parameters ``event_source``, ``anchor_rule`` (only ``"availability"``), ``entry_delay_sessions``
(default 0), ``hold_sessions``, ``instruments`` (a mapping from event key to instrument name).

    D  = the first session at whose close both the event's date and its determining outcome are available
    F  = adv(next(D), entry_delay_sessions)      first held session
    held on F..adv(F, hold_sessions - 1), raw weight +1/N on the event's instrument
    horizon       entry_delay_sessions + hold_sessions

    N is the number of distinct instruments in the mapping. An event with no date record or no outcome record
    known at the decision yields no position. Windows on one instrument never stack: one unit, to the latest end.

**Condition hook (designed, nothing registered).** ``scheduled_window`` accepts an optional ``condition``: the name
of a function in ``CONDITIONS``, called once per window as ``condition(view_at_first_decision, legs) -> bool`` with
the view of the window's first decision session (the close of back(E, 1)); ``False`` skips the whole window.
``CONDITIONS`` is empty, so any spec naming a condition is refused.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Callable

from manhattan.engine.backtest import View

from . import records as R
from . import timing as TM

MAX_SESSIONS = 60            # bound on every session-count parameter (the grid must stay finite and small)
MAX_HOLD = 250
ANCHOR_RULES = ("availability",)
_KEY = re.compile(r"^[A-Za-z0-9_]{1,32}$")


class KindError(ValueError):
    pass


# ---------------------------------------------------------------- session arithmetic

class Sessions:
    """Session arithmetic on one rule calendar, with the answers kept (they depend on the calendar alone)."""

    def __init__(self, cal: TM.Calendar):
        self.cal = cal
        self._next: dict[date, date] = {}
        self._prev: dict[date, date] = {}

    def next(self, d: date) -> date:
        """The first session after ``d``."""
        if d not in self._next:
            self._next[d] = self.cal.next_session(d)
        return self._next[d]

    def prev(self, d: date) -> date:
        if d not in self._prev:
            self._prev[d] = self.cal.prev_session(d)
        return self._prev[d]

    def on_or_before(self, d: date) -> date:
        return d if self.cal.is_session(d) else self.prev(d)

    def on_or_after(self, d: date) -> date:
        return d if self.cal.is_session(d) else self.next(d)

    def adv(self, s: date, n: int) -> date:
        for _ in range(n):
            s = self.next(s)
        return s

    def back(self, s: date, n: int) -> date:
        for _ in range(n):
            s = self.prev(s)
        return s


def _reach(n: int) -> timedelta:
    """Calendar days that surely cover ``n`` sessions (weekends and holidays included)."""
    return timedelta(days=2 * n + 12)


# ---------------------------------------------------------------- anchors (scheduled_window)

@dataclass(frozen=True)
class Anchor:
    """A named anchor calendar. ``source`` is the record table it reads (``None``: a rule of the universe's
    calendar, known without data); ``lead_days``: how long before its use a record may have been published, which
    the executable's warm-up must reach back to."""
    name: str
    source: str | None
    lead_days: int
    description: str


ANCHORS = {
    "month_end_last_session": Anchor("month_end_last_session", None, 0,
                                     "the last session of each month on the universe's calendar"),
    "mx_tax_deadline": Anchor("mx_tax_deadline", "mx_tax_deadlines", 550,
                              "Mexican tax filing deadlines (UNVERIFIED rule; see the mx_tax_deadlines contract)"),
}


def _month_ends(ses: Sessions, lo: date, hi: date) -> list[tuple[date, None]]:
    out, y, m = [], lo.year, lo.month
    while (y, m) <= (hi.year, hi.month):
        last = date(y + (m == 12), m % 12 + 1, 1) - timedelta(days=1)
        d = ses.on_or_before(last)
        if d.month == m and lo <= d <= hi:                  # a month with no session has no month end
            out.append((d, None))
        y, m = y + (m == 12), m % 12 + 1
    return out


def anchor_dates(anchor: Anchor, view: View, ses: Sessions, lo: date, hi: date) -> list[tuple[date, date | None]]:
    """``(anchor date, day it became usable)`` of every anchor date in ``lo..hi`` known at the view's decision.
    A rule anchor is always usable (``None``)."""
    if anchor.source is None:
        return _month_ends(ses, lo, hi)
    first: dict[date, date] = {}
    for day, available in R.read_table(view, anchor.source):
        if lo <= day <= hi and (day not in first or available < first[day]):
            first[day] = available
    return sorted(first.items())


# ---------------------------------------------------------------- the condition hook (nothing registered)

# name -> condition(view_at_first_decision, legs) -> bool. Deliberately empty: no condition is implemented.
CONDITIONS: dict[str, Callable] = {}


# ---------------------------------------------------------------- parameters

@dataclass(frozen=True)
class Legs:
    """The sessions of one scheduled window."""
    anchor_date: date
    anchor_session: date        # A
    first_decision: date        # back(E, 1)
    entry: date                 # E, first held session of the main leg
    exit: date                  # X, last held session of the main leg
    reversal_first: date | None
    reversal_last: date | None


def scheduled_legs(ses: Sessions, anchor_date: date, entry_sessions: int, exit_offset: int,
                   reversal_sessions: int = 0) -> Legs:
    a = ses.on_or_before(anchor_date)
    e, x = ses.back(a, entry_sessions), ses.adv(a, exit_offset)
    r1 = ses.adv(x, 1) if reversal_sessions else None
    r2 = ses.adv(x, reversal_sessions) if reversal_sessions else None
    return Legs(anchor_date, a, ses.back(e, 1), e, x, r1, r2)


def event_legs(ses: Sessions, available: date, entry_delay_sessions: int, hold_sessions: int) -> tuple[date, date, date]:
    """(D, first held session, last held session) of an event whose date and outcome were both usable from
    ``available``."""
    d = ses.on_or_after(available)
    f = ses.adv(ses.next(d), entry_delay_sessions)
    return d, f, ses.adv(f, hold_sessions - 1)


def _whole(kind: str, name: str, value, lo: int, hi: int) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or not lo <= value <= hi:
        raise KindError(f"{kind}.{name} must be a whole number from {lo} to {hi}")


DEFAULTS = {"scheduled_window": {"reversal_sessions": 0}, "event_window": {"entry_delay_sessions": 0}}
REQUIRED = {"scheduled_window": ("anchor", "entry_sessions", "exit_offset", "reversal_sessions", "instruments"),
            "event_window": ("event_source", "anchor_rule", "entry_delay_sessions", "hold_sessions", "instruments")}
OPTIONAL = {"scheduled_window": ("condition",), "event_window": ()}
KINDS = tuple(REQUIRED)

@dataclass(frozen=True)
class EventSource:
    """A registered event source: the record source it reads and, as for an anchor, how long before its use a
    record (an event's date, typically) may have been published. Its tables are ``<source>:<key>:date`` and
    ``<source>:<key>:outcome`` (``event_tables``), one pair per event key."""
    name: str
    source: str
    lead_days: int


# deterministic synthetic events only, so far: no real event source is registered
EVENT_SOURCES = {"synthetic_events": EventSource("synthetic_events", "synthetic_events", 400)}


def event_tables(source: str, key: str) -> tuple[str, str]:
    return f"{source}:{key}:date", f"{source}:{key}:outcome"


def check_params(kind: str, params: dict) -> dict:
    """The full parameter set of a new kind (defaults filled in), or ``KindError``. Universe-dependent checks
    (instrument names) are in ``check_universe``."""
    if kind not in KINDS:
        raise KindError(f"unknown kind {kind}")
    p = {**DEFAULTS[kind], **params}
    allowed = set(REQUIRED[kind]) | set(OPTIONAL[kind])
    for name in p:
        if name not in allowed:
            raise KindError(f"signal kind {kind} has no parameter {name}")
    missing = set(REQUIRED[kind]) - set(p)
    if missing:
        raise KindError(f"signal kind {kind} needs {sorted(missing)}")
    if kind == "scheduled_window":
        if not isinstance(p["anchor"], str) or p["anchor"] not in ANCHORS:
            raise KindError(f"scheduled_window.anchor must be one of {sorted(ANCHORS)}")
        for name in ("entry_sessions", "exit_offset", "reversal_sessions"):
            _whole(kind, name, p[name], 0, MAX_SESSIONS)
        if not isinstance(p["instruments"], str) or not p["instruments"]:
            raise KindError("scheduled_window.instruments must be one instrument name or 'all'")
        cond = p.get("condition")
        if cond is not None and (not isinstance(cond, str) or cond not in CONDITIONS):
            raise KindError(f"scheduled_window.condition must be absent or one of {sorted(CONDITIONS)} "
                            "(no condition is registered)")
    else:
        if not isinstance(p["event_source"], str) or p["event_source"] not in EVENT_SOURCES:
            raise KindError(f"event_window.event_source must be one of {sorted(EVENT_SOURCES)}")
        if p["anchor_rule"] not in ANCHOR_RULES:
            raise KindError(f"event_window.anchor_rule must be one of {list(ANCHOR_RULES)}")
        _whole(kind, "entry_delay_sessions", p["entry_delay_sessions"], 0, MAX_SESSIONS)
        _whole(kind, "hold_sessions", p["hold_sessions"], 1, MAX_HOLD)
        m = p["instruments"]
        if not isinstance(m, dict) or not m or any(not isinstance(k, str) or not _KEY.match(k) or
                                                   not isinstance(v, str) or not v for k, v in m.items()):
            raise KindError("event_window.instruments must map each event key (letters, digits, _) to an instrument")
    return p


def check_universe(kind: str, params: dict, universe) -> None:
    names = {n for n, _ in universe.instruments}
    if kind == "scheduled_window":
        if params["instruments"] != "all" and params["instruments"] not in names:
            raise KindError(f"scheduled_window.instruments: {params['instruments']} is not in universe {universe.id}")
    else:
        unknown = sorted(set(params["instruments"].values()) - names)
        if unknown:
            raise KindError(f"event_window.instruments: {unknown} are not in universe {universe.id}")


def required_sources(kind: str, params: dict) -> tuple[str, ...]:
    """The record sources a hypothesis of this kind must declare in ``data_sources``, with the registered contract."""
    if kind == "scheduled_window":
        src = ANCHORS[params["anchor"]].source
        return (src,) if src else ()
    return (EVENT_SOURCES[params["event_source"]].source,)


def horizon_sessions(kind: str, params: dict) -> int:
    """The outcome horizon of one grid point, in sessions."""
    if kind == "scheduled_window":
        return params["entry_sessions"] + params["exit_offset"] + 1 + params["reversal_sessions"]
    if kind == "event_window":
        return params["entry_delay_sessions"] + params["hold_sessions"]
    raise KindError(f"unknown kind {kind}")


def warmup_extra_days(kind: str, params: dict) -> int:
    """Calendar days of history the kind needs beyond its horizon: the publication lead of the records it reads."""
    if kind == "scheduled_window":
        return ANCHORS[params["anchor"]].lead_days
    return EVENT_SOURCES[params["event_source"]].lead_days


# ---------------------------------------------------------------- the signals (unsigned raw weights)

def scheduled_window_signal(params: dict, universe) -> Callable[[View], dict]:
    names = [n for n, _ in universe.instruments]
    scope = names if params["instruments"] == "all" else [params["instruments"]]
    unit = 1.0 / len(scope)
    anchor = ANCHORS[params["anchor"]]
    ne, nx, nr = params["entry_sessions"], params["exit_offset"], params["reversal_sessions"]
    condition = CONDITIONS[params["condition"]] if params.get("condition") else None
    ses = Sessions(TM.calendar(universe.calendar))
    legs_of: dict[date, Legs] = {}
    before, after = _reach(ne), _reach(nx + nr)

    def signal(view: View) -> dict:
        s = ses.next(view.t.astype("datetime64[D]").astype(object))     # the session this decision applies to
        state = 0
        for day, available in anchor_dates(anchor, view, ses, s - after, s + before):
            legs = legs_of.get(day)
            if legs is None:
                legs = legs_of[day] = scheduled_legs(ses, day, ne, nx, nr)
            main = legs.entry <= s <= legs.exit
            reversal = nr > 0 and legs.reversal_first <= s <= legs.reversal_last
            if not (main or reversal):
                continue
            if available is not None and available > legs.first_decision:
                continue                                    # not usable at the first decision: the window is skipped
            if condition is not None:
                first = view.at(legs.first_decision)        # never later than this decision: s is at or after E
                if first is None or not condition(first, legs):
                    continue
            if main:
                state = 1                                   # one unit while any main leg is open; it beats a reversal
                break
            state = -1
        return {n: (state * unit if n in scope and state else 0.0) for n in names}

    return signal


def event_window_signal(params: dict, universe) -> Callable[[View], dict]:
    names = [n for n, _ in universe.instruments]
    mapping = dict(sorted(params["instruments"].items()))
    unit = 1.0 / len(set(mapping.values()))
    source = EVENT_SOURCES[params["event_source"]].source
    delay, hold = params["entry_delay_sessions"], params["hold_sessions"]
    ses = Sessions(TM.calendar(universe.calendar))
    legs_of: dict[date, tuple] = {}

    def signal(view: View) -> dict:
        t = view.t.astype("datetime64[D]").astype(object)
        s = ses.next(t)
        held = set()
        for key, instrument in mapping.items():
            if instrument in held:
                continue
            date_table, outcome_table = event_tables(source, key)
            dated: dict[date, date] = {}
            for day, available in R.read_table(view, date_table):
                if day not in dated or available < dated[day]:
                    dated[day] = available
            for day, available in R.read_table(view, outcome_table):
                if day not in dated:
                    continue                                # an outcome with no dated event: no position
                usable = max(dated[day], available)         # both the date and the outcome are known from here
                legs = legs_of.get(usable)
                if legs is None:
                    legs = legs_of[usable] = event_legs(ses, usable, delay, hold)
                if legs[1] <= s <= legs[2]:
                    held.add(instrument)
                    break
        return {n: (unit if n in held else 0.0) for n in names}

    return signal


def make_raw_signal(kind: str, params: dict, universe) -> Callable[[View], dict]:
    if kind == "scheduled_window":
        return scheduled_window_signal(params, universe)
    if kind == "event_window":
        return event_window_signal(params, universe)
    raise KindError(f"unknown kind {kind}")
