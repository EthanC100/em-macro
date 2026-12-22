"""Core-factor return series for Protocol 3.1 §2.2's hedge, as CORE_FACTORS_DRAFT.md defines them (DRAFT).

    series = core.factor_returns(window, spec, start, end)       # one factor, daily, on its union calendar
    specs  = core.domain_specs("commodities", markets)            # carry, trend, value, buy-and-hold (+ ES)
    C, closes = core.hedge_matrix({name: series, ...}, names, days)
    python -m manhattan.factors.core spec                         # the capture spec for chat 03 (JSON)

**Status: code only, not frozen.** The definitions are a draft for Ethan's decision (CORE_FACTORS_DRAFT.md, revised
at f10cfbca, plus pending amendment C9-A1 in PROTOCOL_v4.0_NOTES.md). Freezing them, and running them on real data,
are not done here. Nothing in this module reads a file: every input comes through a ``manhattan.engine.pit.Window``,
so the fence of ``config/manhattan.yaml`` (or a sealed attempt) decides what may be read.

**Inputs (point in time).** A store holds, per market ``m`` (the capture spec, ``capture_spec()``, says how each is
captured):

- ``ret.{m}``: the market's excess return over its session ``d``, from its previous mark to its mark on ``d``
  (same-contract settlement changes, SCREEN_EXECUTION_PREREG E9; for FX, the deposit return: spot plus accrued
  carry, less dollar interest). After a missing mark, the next mark's return covers the whole gap. Period ``d``,
  available when the mark is published.
- ``px.{m}``: the level value is computed on: nearest-contract settlement (futures), spot in US dollars per unit of
  the foreign currency (FX; every FX market is expressed as long the foreign currency).
- ``carry.{m}``: the carry signal: futures ``(ln F1 − ln F2) × 12 / months apart``; FX the short-rate differential
  (foreign minus US), each with its declared publication lag.
- ``y10.{m}``: a daily 10-year yield, for the bond markets that have one in a free source (value by yield).
- ``cpi.{code}``: monthly CPI (period = the month's last day), available per vintage; ``cpi.US`` for the dollar.
- ``roll.{m}`` (optional): any value on a roll session; both legs are charged.

**Each factor** (§1 and §2 of the draft):

- decided at each month end (the last session of the month on the factor's union calendar), from values known at
  that close (``Window.as_of``);
- filled per market at the first session of that market strictly after the decision at which it has a mark
  (E5, lag 1): the fill session's return is earned with the old weight, the new weight from the next session;
- sized by inverse volatility per market (EWMA, centre of mass 60 days, at least 60 returns; T01's monthly EWMA
  for trend), then scaled to 10% annual volatility on the factor's own past net returns known at the decision
  (E7's estimator: half-life 20 days, at least 20 returns, leverage capped at 5). A factor whose own history is
  shorter is **not live**: it has no returns, and the hedge leaves it out (``live_factors``), so ``K`` counts live
  factors only (K = 3 before a domain's value exists, then 4; never a column of zeros);
- charged ``|Δw| × cost`` at each fill and ``2 × |w| × cost`` at each roll.

**Days (K4, K6).** A factor is marked on the union of its markets' scheduled sessions. On a day, a market whose
calendar has no session is **not held** (zero weight): its price change enters with its next mark. A market that
is held and has a session but no mark leaves the factor's day **open**. When every owed mark has arrived, the
factor's return over the whole open span enters as one observation on the day it closes (3.1 §6.6), with
``span`` = the number of union days it covers. A return is never moved to another day and never filled. Within a
span, market contributions ``w × r`` are summed (additive accounting); weights cannot change while a market is
owed, because a fill needs its mark.

**What the hedge reads.** ``FactorSeries.value[i]`` with ``status[i] == "closed"`` is known from
``available[i]``: the latest publication among the marks it used. Nothing else about the day is known earlier.
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass, field
from datetime import date

import numpy as np


from .reproduce import TSMOM_K, ewma_vol

DAY = np.timedelta64(1, "D")
VOL_COM_DAYS = 60.0            # per-market sizing: EWMA centre of mass in sessions (T01's 60/21 months, in days)
VOL_MIN_OBS = 60
TARGET_VOL = 0.10              # E7: each factor at 10% annual volatility on its own past returns
SCALE_HALFLIFE = 20.0          # E7: half-life of the EWMA of the factor's own net returns
SCALE_MIN_OBS = 20
SCALE_CAP = 5.0
VALUE_MONTHS = (54, 66)        # AMP (2013): the average level 4.5 to 5.5 years ago
VALUE_HISTORY_MONTHS = 66      # a market enters value 66 months after its own first date
YIELD_MONTHS = 60              # AMP (2013): the 5-year change in the 10-year yield
CARRY_STALE_DAYS = 92          # a carry signal older than this at the decision is not used (monthly rates + lag)
MIN_MARKETS = 3                # a cross-sectional factor needs a top and a bottom third
ANNUAL = 252.0
HEDGE_WINDOW_SESSIONS = 756    # C9-A1: the start-up window of the hedge, in sessions; at least 252
HEDGE_MIN_SESSIONS = 252
CAPTURE_FROM = date(2020, 1, 1)  # after the exploration fence: computed only by the sealed runner (C9)

KINDS = ("carry", "trend", "value", "bh_risk", "bh_equal")

# The universes of the draft's table 1 (the market ids are the vendor roots and FX pairs; calendars come from the
# caller, ``manhattan.ops.timing`` or the vendor's sessions).
COMMODITIES = ("CL", "B", "HO", "RB", "NG", "G", "HG", "ALI", "GC", "SI", "PL", "ZC", "ZW", "KE", "ZS", "ZM", "ZL",
               "KC", "SB", "CC", "CT", "LE", "HE", "GF")
DM_RATES = ("ZT", "ZF", "ZN", "ZB", "FGBL", "FGBS", "FOAT", "FBTP", "R", "JB", "XT", "YT", "CGB")
FX_G10 = ("EURUSD", "USDJPY", "GBPUSD", "USDCHF", "AUDUSD", "NZDUSD", "USDCAD", "USDSEK", "USDNOK")
FX_EM = ("USDBRL", "USDMXN", "USDKRW", "USDTWD", "USDINR", "USDTHB", "USDZAR")
FX = FX_G10 + FX_EM
FX_COST = {**{p: 1.5e-4 for p in FX_G10}, **{p: 7.5e-4 for p in FX_EM}}     # half-spreads (chat 03's defaults)
YIELD_VALUE = ("ZN",)          # bond futures valued by a free daily 10-year yield (US: FRED DGS10); the rest by price
EQUITY = "ES"                  # the fifth factor, if Ethan accepts the default: ES buy-and-hold
EM_RATES_FACTORS = ("fx.carry", "fx.bh", "dm_rates.carry", "dm_rates.bh")   # K2: EM rates have no factors of their own


@dataclass(frozen=True)
class Market:
    """One market of a factor. ``sessions``: its scheduled sessions (exchange or fixing calendar), known in advance.
    ``value``: how value is computed ("price", "yield", "ppp" or None). ``cpi``: the foreign CPI series (ppp)."""
    id: str
    sessions: np.ndarray
    cost: float = 0.0
    value: str | None = "price"
    cpi: str | None = None

    def __post_init__(self):
        s = np.unique(np.asarray(self.sessions, dtype="datetime64[D]"))
        object.__setattr__(self, "sessions", s)
        if self.value not in ("price", "yield", "ppp", None):
            raise ValueError(f"{self.id}: value must be price, yield, ppp or None")
        if self.value == "ppp" and not self.cpi:
            raise ValueError(f"{self.id}: PPP value needs its foreign CPI series")
        if not (self.cost >= 0):
            raise ValueError(f"{self.id}: cost must be nonnegative")


@dataclass(frozen=True)
class FactorSpec:
    name: str                  # "<domain>.<kind>", e.g. "commodities.carry"
    kind: str
    markets: tuple

    def __post_init__(self):
        if self.kind not in KINDS:
            raise ValueError(f"unknown factor kind {self.kind}")
        if not self.markets:
            raise ValueError(f"{self.name}: no markets")


@dataclass
class FactorSeries:
    name: str
    days: np.ndarray           # the factor's union calendar within [start, end]
    value: np.ndarray          # net return of a closed observation; NaN while open or not live
    available: np.ndarray      # the day from which a closed observation is known (NaT otherwise)
    status: np.ndarray         # "not_live", "open" or "closed"
    span: np.ndarray           # union days a closed observation covers (1 without a gap)
    live_from: np.datetime64 | None
    decisions: list = field(default_factory=list)   # [{"t", "scale", "raw": {m: w}}], for audit


# ------------------------------------------------------------------ small helpers

def _d(x) -> np.datetime64:
    return np.datetime64(x, "D")


def add_months(day, k: int) -> np.datetime64:
    """The same day of the month ``k`` months later (earlier for negative ``k``), clamped to the month's end."""
    d = _d(day).astype(object)
    m = d.year * 12 + d.month - 1 + k
    y, mo = divmod(m, 12)
    nxt = date(y + (mo + 1) // 12, (mo + 1) % 12 + 1, 1)
    last = (np.datetime64(nxt, "D") - DAY).astype(object).day
    return np.datetime64(date(y, mo + 1, min(d.day, last)), "D")


def ewma_std(r: np.ndarray, *, com: float | None = None, halflife: float | None = None) -> float:
    """Exponentially weighted standard deviation about zero of the last values of ``r`` (newest last), daily."""
    alpha = 1.0 / (1.0 + com) if com is not None else 1.0 - 0.5 ** (1.0 / halflife)
    w = (1.0 - alpha) ** np.arange(r.size - 1, -1, -1)
    return float(np.sqrt((w @ (r * r)) / w.sum()))


def union_days(markets, start=None, end=None) -> np.ndarray:
    days = np.unique(np.concatenate([m.sessions for m in markets]))
    if start is not None:
        days = days[days >= _d(start)]
    if end is not None:
        days = days[days <= _d(end)]
    return days


def month_ends(days: np.ndarray) -> np.ndarray:
    """The last day of each calendar month present in ``days`` (a full scheduled calendar)."""
    m = days.astype("datetime64[M]")
    return days[np.r_[m[1:] != m[:-1], True]]


# ------------------------------------------------------------------ signals at a decision (values known at t)

def market_vol(window, m: Market, t) -> float:
    _, r = window.as_of(f"ret.{m.id}", t)
    if r.size < VOL_MIN_OBS:
        return float("nan")
    return ewma_std(r, com=VOL_COM_DAYS) * np.sqrt(ANNUAL)


def monthly_returns(window, m: Market, t) -> np.ndarray:
    """Compounded monthly returns of the complete months known at ``t``: a month counts once the market's last
    scheduled session in it has a known mark."""
    p, r = window.as_of(f"ret.{m.id}", t)
    if p.size == 0:
        return np.array([])
    months = p.astype("datetime64[M]")
    last_session = {mo: d for mo, d in zip(m.sessions.astype("datetime64[M]"), m.sessions)}
    out = []
    for mo in np.unique(months):
        if last_session.get(mo, np.datetime64("NaT", "D")) <= p[-1]:
            out.append(np.prod(1.0 + r[months == mo]) - 1.0)
    return np.asarray(out)


def carry_signal(window, m: Market, t) -> float:
    p, v = window.as_of(f"carry.{m.id}", t)
    if p.size == 0 or (_d(t) - p[-1]) > CARRY_STALE_DAYS * DAY:
        return float("nan")
    return float(v[-1])


def _mean_between(p: np.ndarray, v: np.ndarray, lo, hi) -> float:
    sel = (p >= lo) & (p <= hi)
    return float(v[sel].mean()) if sel.any() else float("nan")


def value_signal(window, m: Market, t) -> float:
    """AMP (2013), checked against the paper (CORE_FACTORS_DRAFT §1). NaN before 66 months of the market's history."""
    if m.value is None:
        return float("nan")
    t = _d(t)
    first_needed = add_months(t, -VALUE_HISTORY_MONTHS)
    lo, hi = add_months(t, -VALUE_MONTHS[1]), add_months(t, -VALUE_MONTHS[0])
    if m.value == "yield":
        p, y = window.as_of(f"y10.{m.id}", t)
        if p.size == 0 or p[0] > first_needed:
            return float("nan")
        then = p <= add_months(t, -YIELD_MONTHS)
        return float(y[-1] - y[then][-1]) if then.any() else float("nan")
    p, x = window.as_of(f"px.{m.id}", t)
    if p.size == 0 or p[0] > first_needed or not (x > 0).all():
        return float("nan")
    old = _mean_between(p, x, lo, hi)
    if not (old > 0):
        return float("nan")
    v = float(np.log(old / x[-1]))
    if m.value == "price":
        return v
    # ppp: minus the log change of foreign CPI relative to US CPI over the same 60 months
    rel = []
    for code in (m.cpi, "cpi.US"):
        cp, cv = window.as_of(code, t)
        if cp.size == 0:
            return float("nan")
        then = cp.astype("datetime64[M]") == (cp[-1].astype("datetime64[M]") - np.timedelta64(YIELD_MONTHS, "M"))
        if not then.any() or not (cv[-1] > 0 and cv[then][-1] > 0):
            return float("nan")
        rel.append(np.log(cv[-1] / cv[then][-1]))
    return v - (rel[0] - rel[1])


def raw_weights(window, spec: FactorSpec, t) -> dict:
    """The factor's weights before its own volatility scaling, from values known at ``t``. Empty: holds nothing."""
    vol = {m.id: market_vol(window, m, t) for m in spec.markets}
    if spec.kind == "bh_equal":
        live = [m.id for m in spec.markets if window.as_of(f"ret.{m.id}", t)[0].size]
        return {k: 1.0 / len(live) for k in live}
    sized = [m for m in spec.markets if vol[m.id] > 0]
    if spec.kind == "bh_risk":
        return {m.id: (1.0 / vol[m.id]) / len(sized) for m in sized}
    if spec.kind == "trend":                     # T01, as manhattan.factors.reproduce.trend_weights
        raw = {}
        for m in spec.markets:
            r = monthly_returns(window, m, t)
            sigma = ewma_vol(r)
            if not (sigma > 0) or r.size < max(TSMOM_K):
                continue
            trend = np.mean([np.clip(r[-k:].sum() / (sigma * np.sqrt(k / 12.0)), -2.0, 2.0) / 2.0 for k in TSMOM_K])
            raw[m.id] = trend * TARGET_VOL / sigma
        return {k: w / len(raw) for k, w in raw.items()}
    fn = carry_signal if spec.kind == "carry" else value_signal
    sig = {m.id: fn(window, m, t) for m in sized}
    sig = {k: s for k, s in sig.items() if np.isfinite(s)}
    if len(sig) < MIN_MARKETS:
        return {}
    order = sorted(sig, key=lambda k: (sig[k], k))
    n = max(1, len(order) // 3)
    out = {k: -(1.0 / vol[k]) / n for k in order[:n]}
    out.update({k: (1.0 / vol[k]) / n for k in order[-n:]})
    return out


def factor_scale(shadow: list, t) -> float | None:
    """E7: 10% / the EWMA volatility of the factor's own unscaled net returns known at ``t`` (cap 5), or None."""
    r = np.array([v for _, v, a in shadow if a <= _d(t)])
    if r.size < SCALE_MIN_OBS:
        return None
    s = ewma_std(r, halflife=SCALE_HALFLIFE) * np.sqrt(ANNUAL)
    return SCALE_CAP if s <= 0 else min(SCALE_CAP, TARGET_VOL / s)


# ------------------------------------------------------------------ the daily marking

def factor_returns(window, spec: FactorSpec, start, end) -> FactorSeries:
    """The factor's daily net returns on its union calendar within ``[start, end]`` (see the module docstring)."""
    start, end = _d(start), _d(end)
    markets = {m.id: m for m in spec.markets}
    full = union_days(spec.markets)
    days = full[(full >= start) & (full <= end)]
    decisions = [t for t in month_ends(full) if start <= t <= end]
    ret, roll = {}, {}
    for k in markets:
        p, v, a = window.as_of_with_availability(f"ret.{k}", end)
        ret[k] = {pp: (vv, aa) for pp, vv, aa in zip(p, v, a)}
        if window.has(f"roll.{k}"):
            roll[k] = set(window.as_of(f"roll.{k}", end)[0])
        else:
            roll[k] = set()
    session = {k: set(m.sessions) for k, m in markets.items()}

    w_raw = dict.fromkeys(markets, 0.0)
    w_sc = dict.fromkeys(markets, 0.0)
    pending: dict[str, tuple] = {}        # market -> (decision day, raw weight, scaled weight)
    shadow: list = []                     # (day, unscaled net return, available) of closed days with a position
    log = []
    live_from = None
    first_live_decision = None
    value = np.full(days.size, np.nan)
    avail = np.full(days.size, np.datetime64("NaT", "D"), dtype="datetime64[D]")
    status = np.full(days.size, "not_live", dtype=object)
    span = np.zeros(days.size, dtype=int)
    owed: set = set()
    acc = dict(raw=0.0, sc=0.0, cost_raw=0.0, cost_sc=0.0, held=False, n=0, a=None)
    di = 0
    for i, d in enumerate(days):
        while di < len(decisions) and decisions[di] < d:          # decisions taken at earlier closes
            t = decisions[di]
            raw = raw_weights(window, spec, t)
            scale = factor_scale(shadow, t)
            if scale is not None and first_live_decision is None and raw:
                first_live_decision = t
            log.append({"t": str(t), "scale": scale, "raw": {k: float(w) for k, w in sorted(raw.items())}})
            for k in markets:
                pending[k] = (t, raw.get(k, 0.0), (scale or 0.0) * raw.get(k, 0.0))
            di += 1
        acc["n"] += 1
        filled_live = False
        for k, m in markets.items():
            if d not in session[k]:
                continue                                           # closed: not held today (K4)
            mark = ret[k].get(d)
            held = w_raw[k] != 0.0 or w_sc[k] != 0.0
            if mark is None:
                if held:
                    owed.add(k)                                    # the day stays open until this mark arrives
                continue
            r, a = mark
            if held:
                acc["raw"] += w_raw[k] * r
                acc["sc"] += w_sc[k] * r
                acc["held"] = True
                acc["a"] = a if acc["a"] is None else max(acc["a"], a)
                if d in roll[k]:
                    acc["cost_raw"] += 2.0 * abs(w_raw[k]) * m.cost
                    acc["cost_sc"] += 2.0 * abs(w_sc[k]) * m.cost
            owed.discard(k)
            if k in pending and pending[k][0] < d:                 # fill at this mark (E5, lag 1)
                _, nr, ns = pending.pop(k)
                acc["cost_raw"] += abs(nr - w_raw[k]) * m.cost
                acc["cost_sc"] += abs(ns - w_sc[k]) * m.cost
                if (nr != w_raw[k] or ns != w_sc[k]) and acc["a"] is None:
                    acc["a"] = a
                w_raw[k], w_sc[k] = nr, ns
                filled_live |= ns != 0.0
        if filled_live and live_from is None and first_live_decision is not None:
            live_from = d                                          # first fill of a scaled decision
        if owed:
            status[i] = "open" if live_from is not None else "not_live"
            continue
        net_raw = acc["raw"] - acc["cost_raw"]
        if acc["held"] and acc["a"] is not None:
            shadow.append((d, net_raw, acc["a"]))
        if live_from is not None:
            value[i] = acc["sc"] - acc["cost_sc"]
            avail[i] = acc["a"] if acc["a"] is not None else d
            status[i] = "closed"
            span[i] = acc["n"]
        acc = dict(raw=0.0, sc=0.0, cost_raw=0.0, cost_sc=0.0, held=False, n=0, a=None)
    return FactorSeries(spec.name, days, value, avail, status, span, live_from, log)


# ------------------------------------------------------------------ domains and the hedge rows

def domain_specs(domain: str, markets: dict, *, equity: Market | None = None) -> list[FactorSpec]:
    """The factors of a domain (draft table 1). ``markets``: {id: Market} of that domain's universe. EM rates have no
    markets of their own: their factors are ``EM_RATES_FACTORS`` (K2), built from the FX and DM-rates specs."""
    ms = tuple(markets[k] for k in sorted(markets))
    if domain == "em_rates":
        raise ValueError("EM rates are hedged on fx.carry, fx.bh, dm_rates.carry and dm_rates.bh (EM_RATES_FACTORS)")
    if domain not in ("commodities", "dm_rates", "fx"):
        raise ValueError(f"unknown domain {domain}")
    bh = "bh_equal" if domain == "fx" else "bh_risk"             # FX: equal weight against the dollar
    out = [FactorSpec(f"{domain}.carry", "carry", ms), FactorSpec(f"{domain}.trend", "trend", ms),
           FactorSpec(f"{domain}.value", "value", tuple(m for m in ms if m.value is not None)),
           FactorSpec(f"{domain}.bh", bh, ms)]
    if equity is not None:
        out.append(FactorSpec("equity.bh", "bh_risk", (equity,)))
    return out


def hedge_names(domain: str, *, equity: bool = False) -> tuple:
    base = EM_RATES_FACTORS if domain == "em_rates" else tuple(f"{domain}.{k}" for k in ("carry", "trend", "value", "bh"))
    return base + (("equity.bh",) if equity else ())


def live_factors(series: dict, names, day) -> tuple:
    """The factors of ``names`` that are live on ``day`` (K: 3 before a domain's value exists, then 4; +1 for ES)."""
    d = _d(day)
    return tuple(n for n in names if series[n].live_from is not None and series[n].live_from <= d)


def hedge_matrix(series: dict, names, days) -> tuple[np.ndarray, np.ndarray]:
    """``C[i, k]``: factor ``k``'s closed observation entered on ``days[i]`` (NaN if it is open, not live or has no
    session that day), and ``closed[i, k]``. Observations are placed on the day they close, never moved (K6); the
    recorder keeps an executable's period open while a factor it is hedged on is open."""
    days = np.asarray(days, dtype="datetime64[D]")
    C = np.full((days.size, len(names)), np.nan)
    for j, n in enumerate(names):
        s = series[n]
        ix = np.searchsorted(s.days, days)
        ok = (ix < s.days.size)
        ok[ok] = s.days[ix[ok]] == days[ok]
        rows = np.flatnonzero(ok)
        closed = s.status[ix[rows]] == "closed"
        C[rows[closed], j] = s.value[ix[rows[closed]]]
    return C, np.isfinite(C)


# ------------------------------------------------------------------ the capture spec (chat 03, C9)

def capture_spec() -> dict:
    """What the sealed forward runner captures so the hedge has its start-up window at a freeze (C9, C9-A1)."""
    return {
        "status": "draft (CORE_FACTORS_DRAFT.md, not frozen)",
        "capture_from": str(CAPTURE_FROM),
        "before_capture_from": "exploration-role store (dates up to the fence); read in the clear",
        "hedge_window": {"sessions": HEDGE_WINDOW_SESSIONS, "minimum": HEDGE_MIN_SESSIONS,
                         "calendar": "the family's calendar (C9-A1 rule 6)",
                         "ends": "the last session strictly before the freeze day"},
        "input_history_before_first_factor_day": {
            "value": f"{VALUE_HISTORY_MONTHS} months of px (or y10, or spot and CPI)",
            "trend": f"{max(TSMOM_K)} complete months of ret plus T01's EWMA",
            "sizing": f"{VOL_MIN_OBS} sessions of ret", "factor_scale": f"{SCALE_MIN_OBS} factor returns"},
        "series": {
            "ret.{m}": "excess return over the market's session d, previous mark to mark on d (E9; a mark after a "
                       "gap covers the gap; FX: spot plus accrued carry less dollar interest); period d, available "
                       "at the mark's publication",
            "px.{m}": "nearest-contract settlement (futures); spot in USD per foreign unit (FX); period d",
            "carry.{m}": "futures (ln F1 - ln F2) * 12 / months apart; FX short-rate differential foreign minus US, "
                         "with its declared publication lag",
            "y10.{m}": "daily 10-year yield where a free source exists (" + ", ".join(YIELD_VALUE) + ")",
            "cpi.{code}": "monthly CPI, period = month end, one availability per vintage; cpi.US for the dollar",
            "roll.{m}": "optional: present on a roll session (both legs charged)",
        },
        "outputs": "per factor: daily net return on its union calendar, its availability, status (not_live, open, "
                   "closed) and span; never displayed for dates after the fence (C9 rule 2)",
        "factors": {"commodities": hedge_names("commodities"), "dm_rates": hedge_names("dm_rates"),
                    "fx": hedge_names("fx"), "em_rates": EM_RATES_FACTORS, "equity (if adopted)": ("equity.bh",)},
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("what", choices=["spec"])
    ap.parse_args(argv)
    json.dump(capture_spec(), sys.stdout, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
