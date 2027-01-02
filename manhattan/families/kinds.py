"""Generic signal kinds that read declared series, and rule anchors for calendar windows (chat 02, batch 1).

These are building blocks, like ``tsmom`` or PR #115's ``scheduled_window``. They are not hypotheses: the
hypothesis is the mechanism a family states. Every kind returns **unsigned raw weights**; the caller multiplies by
the family's predicted sign, as ``manhattan.ops.compiler`` does for every kind.

    series_ts      per instrument: the sign of a transform of that instrument's declared series, beyond a threshold
    series_xs      across instruments: long the top ``n_long`` and short the bottom ``n_long`` of a transform
    spread_ts      one fixed-ratio package of legs, its direction the sign of a transform of one driver series
    signed_window  a window around a rule anchor (as PR #115's ``scheduled_window``), its direction the sign of a
                   transform of one driver series read at the window's first decision

Transforms of a series ``v`` (observations as known at the decision, oldest first; ``L`` = ``lookback``):

    level    mean of the last ``L`` observations
    change   ``v[-1] - v[-1-L]``
    zscore   ``(v[-1] - mean(last L)) / std(last L)`` (``L >= 3``; a zero spread gives no position)

**Point in time.** A signal reads only what ``View`` returns (``manhattan.engine.backtest``): values available at
the close of the decision day. ``signed_window`` reads its driver as of the window's *first* decision, which is a
subset of what is known at any later decision of the same window (``View.known`` with availability filtered to
that day). **Staleness fails closed:** if the newest known observation describes a period more than
``max_age_days`` calendar days before the decision, the instrument (or the whole package) is flat.

**No defaults.** Every parameter must be stated: a default would make a spec that states it and a spec that omits it
compile alike under different hashes (PR #115 decision 7). **Synthetic fixtures only** are used to test this module;
nothing here reads market data.

Rule anchors are calendar rules known without data (``manhattan.ops.timing.Calendar``). They extend PR #115's
``month_end_last_session`` and are written so that they can be registered there once it merges.
"""
from __future__ import annotations

import math
from datetime import date, timedelta

import numpy as np

from manhattan.ops.timing import Calendar

TRANSFORMS = ("level", "change", "zscore")


class KindError(ValueError):
    pass


# ---------------------------------------------------------------- rule anchors

def _last_session_on_or_before(cal: Calendar, d: date) -> date:
    while not cal.is_session(d):
        d -= timedelta(days=1)
    return d


def _first_session_on_or_after(cal: Calendar, d: date) -> date:
    while not cal.is_session(d):
        d += timedelta(days=1)
    return d


def _month_end(y: int, m: int) -> date:
    return date(y + (m == 12), m % 12 + 1, 1) - timedelta(days=1)


def _third_friday(y: int, m: int) -> date:
    d = date(y, m, 1)
    d += timedelta(days=(4 - d.weekday()) % 7)
    return d + timedelta(weeks=2)


def _nth_session(cal: Calendar, y: int, m: int, n: int) -> date | None:
    d, k = date(y, m, 1), 0
    while d.month == m:
        if cal.is_session(d):
            k += 1
            if k == n:
                return d
        d += timedelta(days=1)
    return None


# name -> (months it fires in, rule(cal, y, m) -> date or None). All are "last session on or before" a rule date
# unless the rule names a session count.
ANCHORS = {
    "month_end_last_session": (tuple(range(1, 13)), lambda c, y, m: _last_session_on_or_before(c, _month_end(y, m))),
    "quarter_end_last_session": ((3, 6, 9, 12), lambda c, y, m: _last_session_on_or_before(c, _month_end(y, m))),
    "year_end_last_session": ((12,), lambda c, y, m: _last_session_on_or_before(c, _month_end(y, m))),
    "january_end_last_session": ((1,), lambda c, y, m: _last_session_on_or_before(c, _month_end(y, m))),
    "march_end_last_session": ((3,), lambda c, y, m: _last_session_on_or_before(c, _month_end(y, m))),
    "june_end_last_session": ((6,), lambda c, y, m: _last_session_on_or_before(c, _month_end(y, m))),
    "april_end_last_session": ((4,), lambda c, y, m: _last_session_on_or_before(c, _month_end(y, m))),
    "august_end_last_session": ((8,), lambda c, y, m: _last_session_on_or_before(c, _month_end(y, m))),
    "september_end_last_session": ((9,), lambda c, y, m: _last_session_on_or_before(c, _month_end(y, m))),
    "october_end_last_session": ((10,), lambda c, y, m: _last_session_on_or_before(c, _month_end(y, m))),
    "november_end_last_session": ((11,), lambda c, y, m: _last_session_on_or_before(c, _month_end(y, m))),
    # month-ends before the quarterly bond-futures delivery months (rolls happen in late Feb, May, Aug, Nov)
    "bond_roll_month_end": ((2, 5, 8, 11), lambda c, y, m: _last_session_on_or_before(c, _month_end(y, m))),
    "month_first_session": (tuple(range(1, 13)), lambda c, y, m: _first_session_on_or_after(c, date(y, m, 1))),
    "month_session_10": (tuple(range(1, 13)), lambda c, y, m: _nth_session(c, y, m, 10)),
    # the last session of every calendar week (Monday to Sunday)
    "week_last_session": (tuple(range(1, 13)), lambda c, y, m: sorted(
        {_last_session_on_or_before(c, min(d + timedelta(days=6 - d.weekday()), _month_end(y, m)))
         for d in (date(y, m, 1) + timedelta(days=i) for i in range(_month_end(y, m).day))
         if _last_session_on_or_before(c, min(d + timedelta(days=6 - d.weekday()), _month_end(y, m))).month == m
         and (d + timedelta(days=6 - d.weekday())).month == m})),
    # China's Golden Week holidays start on 1 May and 1 October
    "golden_week_start": ((5, 10), lambda c, y, m: _first_session_on_or_after(c, date(y, m, 1))),
    # Japanese summer and winter bonuses, paid around 10 June and 10 December
    "jp_bonus_10": ((6, 12), lambda c, y, m: _first_session_on_or_after(c, date(y, m, 10))),
    # the last session before Memorial Day (last Monday of May)
    "memorial_day_eve": ((5,), lambda c, y, m: c.prev_session(
        _month_end(y, 5) - timedelta(days=_month_end(y, 5).weekday()))),
    # Tokyo "gotobi": the 5th, 10th, 15th, 20th, 25th and the month end, on or before (preceding business day)
    "gotobi": (tuple(range(1, 13)), lambda c, y, m: sorted({_last_session_on_or_before(c, d) for d in
                                                            [date(y, m, x) for x in (5, 10, 15, 20, 25)]
                                                            + [_month_end(y, m)]})),
    # US estimated-tax and filing dates (15 January, April, June, September, December), on or after
    "us_tax_15": ((1, 4, 6, 9, 12), lambda c, y, m: _first_session_on_or_after(c, date(y, m, 15))),
    # the last session before each holiday of the universe's rule calendar that falls on a weekday
    "holiday_eve": (tuple(range(1, 13)), lambda c, y, m: sorted(
        c.prev_session(h) for h in c.holidays(y) if h.month == m and h.weekday() < 5)),
    "month_session_05": (tuple(range(1, 13)), lambda c, y, m: _nth_session(c, y, m, 5)),
    "month_mid_15": (tuple(range(1, 13)), lambda c, y, m: _first_session_on_or_after(c, date(y, m, 15))),
    "third_friday_month": (tuple(range(1, 13)), lambda c, y, m: _last_session_on_or_before(c, _third_friday(y, m))),
    "third_friday_quarter": ((3, 6, 9, 12), lambda c, y, m: _last_session_on_or_before(c, _third_friday(y, m))),
}


def anchors(name: str, cal: Calendar, start: date, end: date) -> list[date]:
    """Every anchor date of rule ``name`` in months touching ``start..end``, sorted. Pure calendar arithmetic."""
    if name not in ANCHORS:
        raise KindError(f"unknown anchor {name!r}; known: {sorted(ANCHORS)}")
    months, rule = ANCHORS[name]
    out, y, m = [], start.year, start.month
    while (y, m) <= (end.year, end.month):
        if m in months:
            a = rule(cal, y, m)
            if isinstance(a, list):
                out.extend(a)
            elif a is not None:
                out.append(a)
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return sorted(set(out))


def back(cal: Calendar, d: date, n: int) -> date:
    for _ in range(n):
        d = cal.prev_session(d)
    return d


# ---------------------------------------------------------------- schemas

def _int(lo, hi):
    return ("int", lo, hi)


def _num(lo, hi):
    return ("num", lo, hi)


def _choice(*xs):
    return ("choice", xs)


_SERIES = {"transform": _choice(*TRANSFORMS), "lookback": _int(1, 520), "threshold": _num(0, 1e6),
           "max_age_days": _int(1, 800)}
SCHEMAS = {
    "series_ts": dict(_SERIES),
    "series_xs": {"transform": _choice(*TRANSFORMS), "lookback": _int(1, 520), "n_long": _int(1, 5),
                  "max_age_days": _int(1, 800)},
    "spread_ts": dict(_SERIES),
    "signed_window": {**_SERIES, "anchor": _choice(*ANCHORS), "entry_sessions": _int(0, 60),
                      "exit_offset": _int(0, 60)},
}
# what each kind needs from the hypothesis besides its parameters
NEEDS = {
    "series_ts": "series: a mapping from every instrument to its declared series",
    "series_xs": "series: a mapping from every instrument to its declared series",
    "spread_ts": "legs: a mapping from instrument to a non-zero ratio; driver: one declared series",
    "signed_window": "driver: one declared series",
}
KINDS = tuple(SCHEMAS)


def check_params(kind: str, params: dict) -> list[str]:
    """Problems with one full parameter set (empty when valid). Every parameter must be stated."""
    if kind not in SCHEMAS:
        return [f"unknown kind {kind!r}"]
    sch = SCHEMAS[kind]
    errs = []
    missing, extra = sorted(set(sch) - set(params)), sorted(set(params) - set(sch))
    if missing:
        errs.append(f"{kind}: missing {missing} (no defaults: state every parameter)")
    if extra:
        errs.append(f"{kind}: unknown parameters {extra}")
    for k, v in params.items():
        if k not in sch:
            continue
        t, *r = sch[k]
        if t == "choice":
            if v not in r[0]:
                errs.append(f"{kind}.{k}: {v!r} not one of {r[0]}")
        elif isinstance(v, bool) or not isinstance(v, (int, float)):
            errs.append(f"{kind}.{k}: a number is required")
        elif t == "int" and (not isinstance(v, int) or not r[0] <= v <= r[1]):
            errs.append(f"{kind}.{k}: a whole number from {r[0]} to {r[1]} is required")
        elif t == "num" and not (math.isfinite(float(v)) and r[0] <= float(v) <= r[1]):
            errs.append(f"{kind}.{k}: a number from {r[0]} to {r[1]} is required")
    if not errs and params.get("transform") == "zscore" and params["lookback"] < 3:
        errs.append(f"{kind}: zscore needs lookback >= 3")
    return errs


def horizon_sessions(kind: str, params: dict) -> int | None:
    """Sessions one prediction spans for a window kind; None for the continuous kinds (declared by the hypothesis)."""
    if kind == "signed_window":
        return params["entry_sessions"] + params["exit_offset"] + 1
    return None


# ---------------------------------------------------------------- transforms

def _day(x) -> date:
    return np.datetime64(x, "D").astype(object)


def transform(values: np.ndarray, how: str, lookback: int) -> float:
    """The transform of the known observations (oldest first); NaN when there are too few."""
    v = np.asarray(values, dtype=float)
    if how == "level":
        return float(v[-lookback:].mean()) if v.size >= lookback else float("nan")
    if how == "change":
        return float(v[-1] - v[-1 - lookback]) if v.size >= lookback + 1 else float("nan")
    if how == "zscore":
        if v.size < lookback:
            return float("nan")
        w = v[-lookback:]
        sd = float(w.std(ddof=1))
        return float((w[-1] - w.mean()) / sd) if sd > 0 else float("nan")
    raise KindError(f"unknown transform {how!r}")


def _known(view, series: str, as_of: date | None = None, need: int = 1):
    """(periods, values) of ``series`` known at the close of ``as_of`` (default: the view's day)."""
    p, v, a = view.known(series)
    if as_of is not None:
        keep = a <= np.datetime64(as_of, "D")
        p, v = p[keep], v[keep]
    return p, v


def _transformed(view, series: str, p: dict, as_of: date | None = None) -> float:
    """The transform of ``series`` as known at ``as_of``; NaN when it is stale or too short (fail closed)."""
    per, val = _known(view, series, as_of)
    if val.size == 0:
        return float("nan")
    t = np.datetime64(as_of if as_of is not None else _day(view.t), "D")
    if (t - per[-1]).astype(int) > p["max_age_days"]:
        return float("nan")
    return transform(val, p["transform"], p["lookback"])


def _gate(x: float, thr: float) -> float:
    if not math.isfinite(x) or abs(x) <= thr:
        return 0.0
    return 1.0 if x > 0 else -1.0


# ---------------------------------------------------------------- signals

def make(kind: str, params: dict, instruments: tuple, *, series: dict | None = None, legs: dict | None = None,
         driver: str | None = None, calendar: Calendar | None = None):
    """A signal ``view -> {instrument: raw unsigned weight}`` for one parameter set."""
    errs = check_params(kind, params)
    if errs:
        raise KindError("; ".join(errs))
    names = tuple(instruments)
    N = len(names)
    if N == 0:
        raise KindError("no instruments")

    if kind in ("series_ts", "series_xs"):
        if not isinstance(series, dict) or set(series) != set(names):
            raise KindError(f"{kind} needs a declared series for every instrument, and only those")

    if kind == "series_ts":
        thr = float(params["threshold"])

        def sig(view):
            return {k: _gate(_transformed(view, series[k], params), thr) / N for k in names}
        return sig

    if kind == "series_xs":
        n = params["n_long"]
        if 2 * n > N:
            raise KindError(f"series_xs: 2 * n_long = {2 * n} exceeds the {N} instruments")

        def xs(view):
            x = {k: _transformed(view, series[k], params) for k in names}
            if not all(math.isfinite(v) for v in x.values()):
                return {k: 0.0 for k in names}               # fail closed: rank only a complete cross-section
            order = sorted(names, key=lambda k: (x[k], k))
            w = {k: 0.0 for k in names}
            for k in order[:n]:
                w[k] = -0.5 / n
            for k in order[-n:]:
                w[k] = 0.5 / n
            if x[order[n - 1]] == x[order[-n]]:              # no spread between the legs: nothing to rank
                return {k: 0.0 for k in names}
            return w
        return xs

    if kind == "spread_ts":
        if not isinstance(legs, dict) or not legs or set(legs) - set(names):
            raise KindError("spread_ts needs legs: a mapping from instruments of the universe to ratios")
        if any(isinstance(r, bool) or not isinstance(r, (int, float)) or r == 0 or not math.isfinite(r)
               for r in legs.values()):
            raise KindError("spread_ts: every leg ratio is a finite non-zero number")
        if not driver:
            raise KindError("spread_ts needs a driver series")
        gross = sum(abs(float(r)) for r in legs.values())
        unit = {k: float(legs.get(k, 0.0)) / gross for k in names}
        thr = float(params["threshold"])

        def spread(view):
            d = _gate(_transformed(view, driver, params), thr)
            return {k: d * unit[k] + 0.0 for k in names}
        return spread

    if kind == "signed_window":
        if calendar is None or not driver:
            raise KindError("signed_window needs a rule calendar and a driver series")
        cal, thr = calendar, float(params["threshold"])
        ent, ex, anc = params["entry_sessions"], params["exit_offset"], params["anchor"]

        def window(view):
            t = _day(view.t)
            s = cal.next_session(t)                          # the session the target applies to
            for a in reversed(anchors(anc, cal, t - timedelta(days=130), t + timedelta(days=130))):
                e, x = back(cal, a, ent), cal.advance(a, ex)
                if e <= s <= x:
                    first = cal.prev_session(e)              # the close at which the window is decided
                    d = _gate(_transformed(view, driver, params, as_of=first), thr)
                    return {k: d / N + 0.0 for k in names}
            return {k: 0.0 for k in names}
        return window

    raise KindError(f"unknown kind {kind!r}")               # pragma: no cover - check_params refused it
