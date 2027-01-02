"""When a night's settlement is final, per vendor root and per declared series (chat 04's V1, master, 23 December 2026).

"The night" is a date, and ``forward_night.build_night`` reads rows dated on it. A row may be read only if every
included root's settlement for that date was final before the attempt started (``started_utc``, the runner's clock
when it registers the night's HTE attempts; chat 01). Otherwise the night is withheld (``build_night``: the fence
stops before the night and its first-seen day is NaT), never filled with the previous value.

Cut-off of a root on a date: the instrument's own session close (``marketdata.schema.Instrument.session_close`` in
``exchange_tz``) plus the exchange's settlement delay below, or a per-root override. Declared ``ops.vintages`` series
use their source's ``release_time`` in ``release_tz`` on that date. The runner's schedule starts after
:func:`latest_cutoff` plus a margin (the adoption page states it).
"""
from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

UTC = timezone.utc
# minutes after the session close until the day's settlement is final, by exchange (conservative; CME Group and ICE
# publish final settlements within about an hour of the close, Eurex and ASX sooner). Unknown exchanges: DEFAULT
SETTLEMENT_DELAY_MIN = {"CME": 90, "CBOT": 90, "NYMEX": 90, "COMEX": 90, "ICE US": 90, "ICE Europe": 90,
                        "Eurex": 60, "ASX": 60, "Montreal": 90}
DEFAULT_DELAY_MIN = 120
# per-root overrides: root -> (IANA zone, local time when that date's settlement is final)
ROOT_CUTOFF: dict = {}


def root_cutoff(inst, night: date) -> datetime:
    """The UTC time at which ``inst``'s settlement for ``night`` is final."""
    key = inst.root or inst.instrument_id
    if key in ROOT_CUTOFF:
        tz, t = ROOT_CUTOFF[key]
        return datetime.combine(night, t, tzinfo=ZoneInfo(tz)).astimezone(UTC)
    close = datetime.combine(night, inst.session_close, tzinfo=ZoneInfo(inst.exchange_tz))
    return (close + timedelta(minutes=SETTLEMENT_DELAY_MIN.get(inst.exchange, DEFAULT_DELAY_MIN))).astimezone(UTC)


def series_cutoff(tz: str, at: time, night: date) -> datetime:
    """The UTC release time of a declared series' value dated ``night`` (its source's ``release_tz``/``release_time``)."""
    return datetime.combine(night, at, tzinfo=ZoneInfo(tz)).astimezone(UTC)


def source_cutoffs(sources: dict) -> dict:
    """{series name: (release_tz, release_time)} for ``ops.vintages`` sources (``{source id: ReleaseSource}``), for
    their mapped series names (``series_map``); for ``build_night(series_cutoffs=...)``."""
    out = {}
    for src in sources.values():
        for _, name in src.series_map:
            out[name] = (src.release_tz, src.release_time)
    return out


def latest_cutoff(instruments, night: date, series_cutoffs: dict | None = None) -> datetime:
    """The latest cut-off among ``instruments`` and declared series on ``night``: the earliest a run may start."""
    ts = [root_cutoff(i, night) for i in instruments]
    ts += [series_cutoff(tz, t, night) for tz, t in (series_cutoffs or {}).values()]
    return max(ts)


def as_utc(started) -> datetime:
    """``started_utc`` as an aware UTC datetime (ISO 8601 text with Z, or a datetime); a naive time is refused."""
    if isinstance(started, str):
        started = datetime.fromisoformat(started.replace("Z", "+00:00"))
    if not isinstance(started, datetime) or started.tzinfo is None:
        raise ValueError("started_utc must carry its zone (ISO 8601 with Z)")
    return started.astimezone(UTC)
