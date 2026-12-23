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
    (a scheduled auction, a WASDE date). NaN when none is known;
  - ``rows_since_known`` and ``value_known`` anchor on **availability**: the panel rows since the most recently
    known event became known (its ``EventTable`` known day: the session after an announcement without a time), and
    that event's value. Families with ``anchor_rule: availability`` read these. ``rows_since`` (from the event's
    own date) serves windows around scheduled dates.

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
    events: tuple = ()           # (source, event_type, attribute or None[, "key=value" filter])
    domain: str = "declared"     # the fence domain the Reader is asked for

    def __post_init__(self):
        object.__setattr__(self, "series", tuple(self.series))
        object.__setattr__(self, "events", tuple(tuple(x) for x in self.events))
        names = list(self.series) + [event_name(*e) for e in self.events]
        for e in self.events:
            if len(e) not in (3, 4):
                raise ValueError(f"an event is (source, type, attribute[, 'key=value']): {e}")
        if len(set(names)) != len(names):
            raise ValueError("declared names are unique")

    def as_dict(self) -> dict:
        return {"series": list(self.series), "events": [list(e) for e in self.events], "domain": self.domain}


def event_name(source: str, event_type: str, attribute: str | None = None, where: str | None = None) -> str:
    """``event:<source>:<type>[:<attribute>][@<key>=<value>[,<key>=<value>...]]``; ``where`` keeps the events whose
    attributes equal every given value (one country's policy rate, one root's margin change, one window's end)."""
    return f"event:{source}:{event_type}" + (f":{attribute}" if attribute else "") + (f"@{where}" if where else "")


def where_pairs(where: str | None) -> tuple:
    """The (key, value) pairs of a ``where`` filter: ``key=value`` or several joined by commas
    (``window=kc_frost,edge=end``); an event is kept when every pair matches."""
    if not where:
        return ()
    out = []
    for part in where.split(","):
        k, eq, v = part.partition("=")
        if not eq or not k or not v:
            raise ValueError(f"{where!r}: the filter is key=value[,key=value...]")
        out.append((k, v))
    return tuple(out)


def parse_event_name(name: str) -> tuple:
    """(source, type, attribute or None, where or None) of an ``event_name``."""
    if not name.startswith("event:"):
        raise ValueError(f"{name!r} is not an event name")
    body, _, where = name[6:].partition("@")
    parts = body.split(":")
    if len(parts) not in (2, 3):
        raise ValueError(f"{name!r}: event:<source>:<type>[:<attribute>][@key=value]")
    return parts[0], parts[1], parts[2] if len(parts) == 3 else None, where or None


@dataclass(frozen=True)
class Declared:
    arrays: dict                 # name -> {"value", "age_days", ...}: (n,) arrays
    identity: dict
    data_hash: str


def _days(dates) -> list:
    return [np.datetime64(d, "D").astype(object) for d in np.asarray(dates)]


def build(panel, store, spec: DeclaredSpec, *, events=None, caller: str = "session", fence=None,
          calendars: dict | None = None, window=None) -> Declared:
    """Declared arrays aligned to ``panel``'s rows (see the module docstring). ``calendars``: {name: date -> bool}
    from published holiday lists (``ops.rule_calendars``), served as ``{"value": 1.0 on a holiday row, else 0.0}``
    (for example ``calendar:holidays:UK+JP`` for ``holiday_ret``); lists are published ahead, so known at each row."""
    from manhattan.engine.pit import Reader
    from manhattan.marketdata.fence import default_fence
    fence = fence or default_fence()
    days = _days(panel.dates)
    n = len(days)
    out: dict = {}
    reads = 0
    if spec.series:
        # ``window``: a window a caller already opened (a registered forward attempt's, hte.forward_night)
        w = window if window is not None else Reader(store, caller=caller, domain=spec.domain, fence=fence).window(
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
        for ev in spec.events:
            src, typ, attr = ev[:3]
            where = ev[3] if len(ev) > 3 else None
            conds = where_pairs(where)
            val, age = np.full(n, np.nan), np.full(n, np.nan)
            since, to_next = np.full(n, np.nan), np.full(n, np.nan)
            since_known, val_known = np.full(n, np.nan), np.full(n, np.nan)
            for t, d in enumerate(days):
                known = events.as_of(d, typ, src)
                if conds:
                    known = [e for e in known
                             if all(str(dict(e.attributes).get(k)) == v for k, v in conds)]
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
                if known:                                   # availability anchoring: the latest event to become known
                    kd = {e.event_id: events.known_day(src, typ, e.event_id) for e in known}
                    e = max(known, key=lambda x: (kd[x.event_id], x.event_date, x.event_id))
                    a = dict(e.attributes).get(attr) if attr else 1.0
                    val_known[t] = float(a) if a is not None and _number(a) else math.nan
                    since_known[t] = float(t - int(np.searchsorted(rows_of, np.datetime64(kd[e.event_id], "D"),
                                                                   "left")))
            out[event_name(src, typ, attr, where)] = {"value": val, "age_days": age, "rows_since": since,
                                                      "rows_to_next": to_next, "rows_since_known": since_known,
                                                      "value_known": val_known}
            ev_used.append([src, typ, attr, where, sorted((k[2], str(v[0][0])) for k, v in events.versions.items()
                                                          if k[0] == src and k[1] == typ)])
    cal_used = {}
    for cname, fn in sorted((calendars or {}).items()):
        flags = np.array([1.0 if fn(d) else 0.0 for d in days])
        out[cname] = {"value": flags}
        cal_used[cname] = hashlib.sha256(flags.tobytes()).hexdigest()
    identity = {"spec": spec.as_dict(), "panel": panel.data_hash, "pit_store_sha256": store_hash,
                "calendars": cal_used,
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


# ---------------------------------------------------------------- derived series in the serving layer

def _versions_of(vs, name: str) -> list:
    """(period, available, value) of every vintage of a series, from ``ops.vintages.Vintages.versions`` (public),
    in period then availability order. The PIT store's internals are never read here (binding access rules)."""
    out = [(p, d, float(v)) for (s_, p), lst in vs.versions.items() if s_ == name for d, v, _ in lst]
    if not out:
        raise ValueError(f"unknown series {name}")
    return sorted(out, key=lambda x: (x[0], x[1]))


def _shift_months(d: date, k: int) -> date:
    m = d.year * 12 + d.month - 1 + k
    return date(m // 12, m % 12 + 1, min(d.day, 28) if d.day > 28 else d.day)


OPS = ("diff", "pos_diff", "ratio", "log", "yoy", "event_change", "sum", "ratio_asof", "sahm_rule", "sum4q")


def derive(vs, derived: dict, *, events=None):
    """``vs.pit_store()`` (``ops.vintages.Vintages``) plus ``derived``: {name: {"op": ..., "inputs": [...], ...}}.

    Every derived vintage is available on the latest availability of the input vintages it uses, so a derived
    value is never known before its inputs (the serving layer computes it, never a template):
    - ``diff`` a - b, ``pos_diff`` max(a - b, 0), ``ratio`` scale x a / b (``scale`` 1 by default): per period, at
      every vintage change of either;
    - ``sum4q`` a(p) + a(p - 3 months) + a(p - 6 months) + a(p - 9 months), all four as known at the same time (a
      quarterly series' four-quarter sum), available once the last of the four is known;
    - ``log`` log(a);
    - ``yoy`` a(p) / a(p - 12 months) - 1, both as known in the same vintage timeline;
    - ``event_change`` a(E) - a(previous period) for each event E of ``(source, type)`` (``events``), known from
      the event's known day at the earliest: the as-published first values;
    - ``sum`` a + b per period (as ``diff``);
    - ``ratio_asof`` 100 x scale x a(p) / b, with b the latest value of b known when a(p)'s vintage was released
      (mixed frequencies: weekly assets over quarterly GDP), available with that vintage of a;
    - ``sahm_rule`` FRED's real-time Sahm rule computed within each vintage of a (``ops.vintages.sahm_realtime``
      on ``vintage_snapshots``), the first value per month only: what was first published, never a revision.
    An input may be a name derived earlier in the same call (``derived`` is processed in order)."""
    out = vs.pit_store()
    recon = bool(vs.late or vs.backfill)
    made: dict = {}

    def _versions(_vs, nm):
        if nm in made:
            return made[nm]
        return _versions_of(_vs, nm)

    for name, d in derived.items():
        op, ins = d["op"], list(d["inputs"])
        if op not in OPS:
            raise ValueError(f"{name}: unknown derivation {op!r}")
        rows = []                                                   # (period, available, value)
        if op == "sahm_rule":
            from manhattan.ops.vintages import sahm_realtime, vintage_snapshots
            snaps = vintage_snapshots([(p, v, av) for p, av, v in _versions(vs, ins[0])])
            seen = set()
            for vd, p, v in sahm_realtime(snaps):
                if p not in seen:
                    seen.add(p)
                    rows.append((p, vd, v))
        elif op == "ratio_asof":
            a, b = _versions(vs, ins[0]), sorted(_versions(vs, ins[1]), key=lambda x: (x[1], x[0]))
            scale = float(d.get("scale", 1.0))
            for p, av, v in a:
                known = [x for x in b if x[1] <= av]
                if not known:
                    continue
                last_period = max(x[0] for x in known)
                bv = [x[2] for x in known if x[0] == last_period][-1]
                if bv:
                    rows.append((p, av, 100.0 * scale * v / bv))
        elif op == "sum4q":
            a = _versions(vs, ins[0])
            byp: dict = {}
            for p, av, v in a:
                byp.setdefault(p, []).append((av, v))
            for p in sorted(byp):
                qs = [_shift_months(p, -3 * k) for k in range(4)]
                if not all(q in byp for q in qs):
                    continue
                last = None
                for t in sorted({av for q in qs for av, _ in byp[q]}):
                    vals = [[v for av, v in byp[q] if av <= t] for q in qs]
                    if not all(vals):
                        continue
                    val = sum(x[-1] for x in vals)
                    if val != last:
                        rows.append((p, t, val))
                        last = val
        elif op in ("diff", "pos_diff", "ratio", "yoy", "log", "sum"):
            a = _versions(vs, ins[0])
            if op == "log":
                rows = [(p, av, math.log(v)) for p, av, v in a if v > 0]
            else:
                if op == "yoy":
                    b = [(_shift_months(p, 12), av, v) for p, av, v in a]
                else:
                    b = _versions(vs, ins[1])
                bya, byb = {}, {}
                for p, av, v in a:
                    bya.setdefault(p, []).append((av, v))
                for p, av, v in b:
                    byb.setdefault(p, []).append((av, v))
                for p in sorted(set(bya) & set(byb)):
                    times = sorted({t for t, _ in bya[p]} | {t for t, _ in byb[p]})
                    last = None
                    for t in times:
                        va = [v for av, v in bya[p] if av <= t]
                        vb = [v for av, v in byb[p] if av <= t]
                        if not va or not vb:
                            continue
                        x, y = va[-1], vb[-1]
                        if op == "diff":
                            val = x - y
                        elif op == "sum":
                            val = x + y
                        elif op == "pos_diff":
                            val = max(x - y, 0.0)
                        elif op in ("ratio",):
                            if y == 0:
                                continue
                            val = float(d.get("scale", 1.0)) * x / y
                        else:                                       # yoy: this period over the same month before
                            if y == 0:
                                continue
                            val = x / y - 1.0
                        if val != last:
                            rows.append((p, t, val))
                            last = val
        else:                                                       # event_change
            if events is None:
                raise ValueError(f"{name}: event_change needs the EventTable")
            src, typ = d["event"]
            a = _versions(vs, ins[0])
            first = {}
            for p, av, v in a:
                first.setdefault(p, (av, v))                        # the as-published first value per period
            periods = sorted(first)
            for (s_, t_, _), evs in sorted(events.versions.items()):
                if s_ != src or t_ != typ:
                    continue
                known_day, e, _ = evs[-1]
                E = e.event_date
                i = periods.index(E) if E in first else None
                if i is None or i == 0:
                    continue
                prev = periods[i - 1]
                avail = max(first[E][0], first[prev][0], evs[0][0])
                rows.append((E, avail, first[E][1] - first[prev][1]))
        rows.sort()
        made[name] = rows
        if rows:
            out.add(name, [r[0] for r in rows], [r[2] for r in rows], available=[r[1] for r in rows],
                    reconstructed=recon)
    return out


def synthetic(panel, names, seed: int = 0) -> Declared:
    """Deterministic synthetic declared arrays for ``names`` on ``panel`` (a rehearsal on a synthetic vendor-layout
    panel), with exactly the keys real ones have: series get value, age_days and period; ``event:`` names get
    value, age_days, rows_since and rows_to_next. Never data; the identity says so."""
    n = len(panel.dates)
    out = {}
    for name in sorted(set(names)):
        h = int.from_bytes(hashlib.sha256(f"{seed}:{name}".encode()).digest()[:8], "big")
        rng = np.random.default_rng(h)
        idx = np.arange(n)
        if name.startswith("calendar:"):
            out[name] = {"value": (rng.random(n) < 0.03).astype(float)}
            for a in out[name].values():
                a.setflags(write=False)
            continue
        if name.startswith("event:"):
            every = 5 + h % 40
            last = (idx // every) * every
            val = np.where(idx >= every, rng.normal(0.0, 1.0, n)[last], np.nan)
            out[name] = {"value": val, "age_days": np.where(idx >= every, (idx - last) * 1.4, np.nan),
                         "rows_since": np.where(idx >= every, (idx - last).astype(float), np.nan),
                         "rows_to_next": np.where(idx % every >= every // 2, every - idx % every, np.nan).astype(float)}
            out[name]["rows_since_known"] = np.where(idx >= every + 1, (idx - last - 1) % every * 1.0, np.nan)
            out[name]["value_known"] = np.where(idx >= every + 1, val, np.nan)
        else:
            step = 1 + h % 21
            upd = idx % step == 0
            last = np.maximum.accumulate(np.where(upd, idx, 0))
            out[name] = {"value": np.cumsum(np.where(upd, rng.normal(0.0, 1.0, n), 0.0)),
                         "age_days": ((idx - last) * 1.4).astype(float), "period": last.astype(float)}
        for a in out[name].values():
            a.setflags(write=False)
    identity = {"synthetic": True, "seed": seed, "names": sorted(set(names)), "panel": panel.data_hash}
    h = hashlib.sha256(json.dumps(identity, sort_keys=True).encode())
    for nm in sorted(out):
        for k in sorted(out[nm]):
            h.update(f"{nm}\0{k}\0".encode())
            h.update(np.ascontiguousarray(out[nm][k]).tobytes())
    return Declared(out, identity, h.hexdigest())
