"""Reference implementation of the G03 meeting-calendar trigger rule (N3 draft). Pure functions, no I/O, no data.

This is the executable form of docs/manhattan/genesis/G03/G03_EVENT_ADAPTER_SPEC.md section 4. An engineer may
port it into ``manhattan/ops`` but must keep the behaviour pinned by ``tests/test_manhattan_genesis_g03_reference.py``.
It reads calendar rows (meeting_calendar.schema.json) and the ``us_fed_fx`` session calendar
(``manhattan.ops.timing``), and returns engine trigger records. A trigger is the decision date ``E`` on whose close
the engine's ``event`` signal enters, so that, with the compiler's fixed one-H.10-date fill lag, the position is
held over the intended H.10 noon-to-noon intervals.

Definitions (all H.10 dates are sessions of the ``us_fed_fx`` calendar):

    noon(d)   12:00 America/New_York on d, the H.10 observation time
    close(d)  17:00 America/New_York on d, the decision time (``timing.CALENDARS['us_fed_fx'].close``)
    A         the first H.10 date with noon(A) strictly after the announcement instant T
    P         the H.10 date before A; (P, A] is the interval that contains the announcement
    offset o  0: hold from noon(P); o < 0: start o sessions before P; o >= 1: start at noon(A + o - 1)
    s         the first H.10 date of the holding: P advanced by o sessions (o may be negative)
    E         the session before s: the decision date (decision at close(E), filled at noon(s))

A trigger exists only when, at close(E), the meeting's schedule in force (the latest row published by then,
following ``supersedes``) is not cancelled and implies the same T. For o >= 1 the actual announcement row must also
have been published by close(E). One trigger per (meeting_key, offset): a change published after a trigger exists
is logged as a revision and never adds a second trigger or edits the first.
"""
from __future__ import annotations

import sys
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from manhattan.ops import timing as TM          # noqa: E402

NY = ZoneInfo("America/New_York")
CAL = TM.calendar("us_fed_fx")
NOON = time(12, 0)


def parse_utc(s: str) -> datetime:
    return TM.parse_time(s)


def local_to_utc(local: str, tz: str) -> datetime:
    """A wall-clock time in an IANA zone, to UTC. A non-existent or ambiguous local time is refused."""
    naive = datetime.fromisoformat(local)
    z = ZoneInfo(tz)
    a, b = naive.replace(tzinfo=z, fold=0), naive.replace(tzinfo=z, fold=1)
    if a.utcoffset() != b.utcoffset():
        raise ValueError(f"{local} {tz} is ambiguous or does not exist (DST change)")
    back = a.astimezone(timezone.utc).astimezone(z).replace(tzinfo=None)
    if back != naive:
        raise ValueError(f"{local} {tz} does not exist (DST gap)")
    return a.astimezone(timezone.utc)


def noon_utc(d: date) -> datetime:
    return datetime.combine(d, NOON, tzinfo=NY).astimezone(timezone.utc)


def close_utc(d: date) -> datetime:
    return CAL.close_utc(d)


def anchor(t: datetime) -> tuple[date, date]:
    """(P, A) of an announcement instant."""
    d = t.astimezone(NY).date() - timedelta(days=1)
    while not (CAL.is_session(d) and noon_utc(d) > t):
        d += timedelta(days=1)
    return CAL.prev_session(d), d


def shift(d: date, n: int) -> date:
    for _ in range(abs(n)):
        d = CAL.next_session(d) if n > 0 else CAL.prev_session(d)
    return d


@dataclass(frozen=True)
class Trigger:
    meeting_key: str
    offset: int
    decision_date: date              # E: the engine event's period and availability day
    first_held_from: date            # s: held from noon(s)
    announcement_utc: datetime
    reconstructed: bool              # a row used rests on a conservative assumption


def _instant(row: dict) -> datetime | None:
    if row["record_type"] == "actual_announcement":
        return parse_utc(row["actual_announcement_utc"])
    if row.get("scheduled_announcement_local") is None:
        return None
    return local_to_utc(row["scheduled_announcement_local"], row["tz"])


def in_force(rows: list[dict], meeting_key: str, at: datetime) -> dict | None:
    """The meeting's schedule row in force at instant ``at``: published by then and not superseded by a row published
    by then. None if nothing is known or the meeting is cancelled."""
    known = [r for r in rows if r["meeting_key"] == meeting_key and parse_utc(r["published_utc"]) <= at
             and r["record_type"] != "actual_announcement"]
    superseded = {r["supersedes"] for r in known if r.get("supersedes")}
    live = [r for r in known if r["record_id"] not in superseded]
    if not live:
        return None
    live.sort(key=lambda r: (parse_utc(r["published_utc"]), r["record_id"]))
    top = live[-1]
    return None if top["record_type"] == "cancellation_notice" else top


def actual_known(rows: list[dict], meeting_key: str, at: datetime) -> dict | None:
    acts = [r for r in rows if r["meeting_key"] == meeting_key and r["record_type"] == "actual_announcement"
            and parse_utc(r["published_utc"]) <= at]
    return min(acts, key=lambda r: parse_utc(r["published_utc"])) if acts else None


def triggers(rows: list[dict], offset: int) -> tuple[list[Trigger], list[dict]]:
    """(triggers, revisions) for every meeting in ``rows`` at one offset."""
    out, revisions = [], []
    for key in sorted({r["meeting_key"] for r in rows}):
        mine = [r for r in rows if r["meeting_key"] == key]
        candidates = []
        if offset >= 1:
            for r in mine:
                if r["record_type"] == "actual_announcement":
                    t = _instant(r)
                    p, a = anchor(t)
                    s = shift(p, offset)
                    e = CAL.prev_session(s)
                    if actual_known(mine, key, close_utc(e)) is not None:
                        candidates.append((e, s, t, [r]))
        else:
            for r in mine:
                t = _instant(r) if r["record_type"] != "cancellation_notice" else None
                if t is None:
                    continue
                p, a = anchor(t)
                s = shift(p, offset)
                e = CAL.prev_session(s)
                force = in_force(mine, key, close_utc(e))
                if force is not None and _instant(force) == t and close_utc(e) < t:
                    candidates.append((e, s, t, [force]))
        if not candidates:
            continue
        candidates.sort(key=lambda c: (c[0], c[2]))
        e, s, t, used = candidates[0]
        out.append(Trigger(key, offset, e, s, t, any(u["published_basis"] == "conservative_assumption" for u in used)))
        for c in candidates[1:]:
            if (c[0], c[2]) != (e, t):
                revisions.append({"meeting_key": key, "offset": offset, "suppressed_decision_date": c[0].isoformat(),
                                  "reason": "a trigger for this meeting and offset already exists (first seen wins)"})
    return out, revisions


def engine_series(trigs: list[Trigger], value: float = 1.0) -> dict:
    """(periods, values, available) for ``PitStore.add`` of one instrument's event series: one value per trigger,
    period = availability = E. The family's sign multiplies the value in the compiler."""
    trigs = sorted(trigs, key=lambda x: x.decision_date)
    return {"periods": [x.decision_date.isoformat() for x in trigs], "values": [value] * len(trigs),
            "available": [x.decision_date.isoformat() for x in trigs],
            "reconstructed": any(x.reconstructed for x in trigs)}
