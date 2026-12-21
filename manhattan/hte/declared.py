"""Declared (non-price) series and events on an HTE vendor panel, point in time.

Chat 02's families read about 30% of their executables from declared series: release-dated values and dated events
captured through ``manhattan.ops.vintages`` (``Vintages.pit_store()``, ``EventTable``). This module aligns them to
a vendor panel's rows, as known at each row's decision, and attaches them to the panel, inside its data hash:

    store = vintages(ledger, sources, events).pit_store()
    dec = declared.build(panel, store, declared.DeclaredSpec(series=("ust_2y",), events=(("treasury_ops",
                         "auction", None),)), events=event_table)
    panel = panel.with_declared(dec)          # a new panel: data hash and identity cover the declared arrays
    panel.declared("ust_2y")["value"]         # (fence,) float, NaN before the first known value

**Point in time.** Row ``t``'s decision is at the research clock's time (17:00 New York) on the panel's date ``t``.
A release-dated value is known at row ``t`` when its availability day (``ops.vintages``: the first ``us_fed_fx``
session at whose 17:00 close it is usable) is on or before date ``t``. Series are read only through the sealed,
fence-checked ``engine.pit.Reader`` (exploration dates only), one ``as_of`` per row, so a later revision never
reaches an earlier row. An event is known from its ``EventTable`` known day (announcement or first sight).

**Arrays per name** (all ``(n,)``; ``declared()`` cuts them at the panel's fence):
- a series ``<name>``: ``value`` is the latest period's value known at the row. ``age_days`` is the number of
  calendar days since that value became available. ``period`` is that period as a datetime64 day ordinal.
  Templates apply their ``max_age_days`` to ``age_days``.
- an event ``event:<source>:<type>`` (or ``...:<attribute>``):
  - ``value`` is the attribute of the latest event dated on or before the row and known at it (1.0 without an
    attribute);
  - ``age_days`` is the number of days since that event's date;
  - ``rows_since`` is the number of panel rows since that event;
  - ``rows_to_next`` is the number of panel rows to the next event dated after the row and **already known** at it
    (a scheduled auction, a WASDE date). NaN when none is known.

Nothing here reads prices. Synthetic stores in tests only.
"""
from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass
from datetime import date, timedelta

import numpy as np

LOOKBACK_DAYS = 3 * 366          # periods read before the panel's first date (annual series such as the IIP)


@dataclass(frozen=True)
class DeclaredSpec:
    series: tuple = ()           # PitStore series names
    events: tuple = ()           # (source, event_type, attribute or None)
    domain: str = "declared"     # the fence domain the Reader is asked for

    def __post_init__(self):
        object.__setattr__(self, "series", tuple(self.series))
        object.__setattr__(self, "events", tuple(tuple(x) for x in self.events))
        names = list(self.series) + [event_name(*e) for e in self.events]
        if len(set(names)) != len(names):
            raise ValueError("declared names are unique")

    def as_dict(self) -> dict:
        return {"series": list(self.series), "events": [list(e) for e in self.events], "domain": self.domain}


def event_name(source: str, event_type: str, attribute: str | None = None) -> str:
    return f"event:{source}:{event_type}" + (f":{attribute}" if attribute else "")


@dataclass(frozen=True)
class Declared:
    arrays: dict                 # name -> {"value", "age_days", ...}: (n,) arrays
    identity: dict
    data_hash: str


def _days(dates) -> list:
    return [np.datetime64(d, "D").astype(object) for d in np.asarray(dates)]


def build(panel, store, spec: DeclaredSpec, *, events=None, caller: str = "session", fence=None) -> Declared:
    """Declared arrays aligned to ``panel``'s rows (see the module docstring)."""
    from manhattan.engine.pit import Reader
    from manhattan.marketdata.fence import default_fence
    fence = fence or default_fence()
    days = _days(panel.dates)
    n = len(days)
    out: dict = {}
    reads = 0
    if spec.series:
        w = Reader(store, caller=caller, domain=spec.domain, fence=fence).window(
            days[0] - timedelta(days=LOOKBACK_DAYS), days[-1])
        for name in spec.series:
            val, age, per = np.full(n, np.nan), np.full(n, np.nan), np.full(n, np.nan)
            for t, d in enumerate(days):
                p, v, a = w.as_of_with_availability(name, d)
                if p.size:
                    val[t], per[t] = float(v[-1]), float(p[-1].astype("datetime64[D]").astype(np.int64))
                    age[t] = float((np.datetime64(d, "D") - a[-1].astype("datetime64[D]")).astype(np.int64))
            out[name] = {"value": val, "age_days": age, "period": per}
        reads = int(w.reads)
        store_hash = w.data_hash()
    else:
        store_hash = None
    ev_used = []
    if spec.events:
        if events is None:
            raise ValueError("declared events need the EventTable (ops.vintages.event_table)")
        rows_of = np.array(days, dtype="datetime64[D]")
        for src, typ, attr in spec.events:
            val, age = np.full(n, np.nan), np.full(n, np.nan)
            since, to_next = np.full(n, np.nan), np.full(n, np.nan)
            for t, d in enumerate(days):
                known = events.as_of(d, typ, src)
                past = sorted((e for e in known if e.event_date <= d), key=lambda e: (e.event_date, e.event_id))
                fut = sorted(e.event_date for e in known if e.event_date > d)
                if past:
                    e = past[-1]
                    a = dict(e.attributes).get(attr) if attr else 1.0
                    val[t] = float(a) if a is not None and _number(a) else math.nan
                    age[t] = float((d - e.event_date).days)
                    since[t] = float(t - int(np.searchsorted(rows_of, np.datetime64(e.event_date, "D"), "left")))
                if fut:
                    to_next[t] = float(int(np.searchsorted(rows_of, np.datetime64(fut[0], "D"), "left")) - t)
            out[event_name(src, typ, attr)] = {"value": val, "age_days": age, "rows_since": since,
                                               "rows_to_next": to_next}
            ev_used.append([src, typ, attr, sorted((k[2], str(v[0][0])) for k, v in events.versions.items()
                                                   if k[0] == src and k[1] == typ)])
    identity = {"spec": spec.as_dict(), "panel": panel.data_hash, "pit_store_sha256": store_hash,
                "events_known": hashlib.sha256(json.dumps(ev_used, sort_keys=True).encode()).hexdigest(),
                "reconstructed": bool(getattr(store, "_reconstructed", False)), "reads": reads}
    h = hashlib.sha256(json.dumps(identity, sort_keys=True).encode())
    for name in sorted(out):
        for k in sorted(out[name]):
            h.update(f"{name}\0{k}\0".encode())
            h.update(np.ascontiguousarray(out[name][k]).tobytes())
    for arrs in out.values():
        for a in arrs.values():
            a.setflags(write=False)
    return Declared(out, identity, h.hexdigest())


def _number(x) -> bool:
    try:
        float(x)
        return True
    except (TypeError, ValueError):
        return False
