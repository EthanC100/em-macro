"""The real-data path into HTE: a point-in-time panel built from ``manhattan.marketdata`` (vendor layouts).

**Off by default.** ``realdata.verify_panel`` (the runner's data guard) accepts a ``VendorPanel`` only when every
value it holds reproduces from the synthetic vendor-layout generators (``fixture_verified``), unless the owner
switch ``realdata.REAL_DATA_ENABLED`` is on with a valid authorization. It is off, and this branch does not turn it
on (docs/manhattan/hte/REAL_DATA.md, decision 03-D6).

**Where values come from.** Only through ``manhattan.engine.pit.Window``: the builder opens one exploration window
per instrument with ``VintageSet.reader(caller=, domain=, fence=)``, so ``manhattan.roles.check_read`` decides what
may be read (with main's config nothing after 2019-12-31), every read is metered, and the window's store data hash
enters the panel identity (owner decision A-3 alternative (b): reads through PIT windows before any real data).

**Two views of each value (point in time).** For every session ``s`` and instrument:

* the **feature view**: the value as known at the decision time of row ``s + a``, where ``a`` (the domain's
  *feature shift*) is the smallest whole number of rows such that every session's value is known by then
  (``Window.as_of_with_availability``; publication delay, vendor receipt times, late values). Later revisions are
  not seen by the features: they are staler than reality, never ahead of it;
* the **mark view**: the latest value known at the window's end (``Window.final``), which is what positions are
  marked with. The *mark shift* ``m`` is the rows until the mark is known; the stage-3 vol scale waits for it.

Templates read ``returns()`` and ``carry()`` (feature view); the kernels earn ``pnl_returns()`` (mark view).

**Futures returns** are same-contract settlement changes: the contract held over session ``t`` is the front
contract of ``manhattan.marketdata.continuous.front_contract`` (reference data only: last trade and first notice are
scheduled in advance), and ``r[t] = S_c(t) / S_c(last session with a price) - 1`` with ``c`` that contract. The
calendar gap at a roll is never a return. A roll is at the close of ``t`` when the front for ``t + 1`` differs;
``rolls()`` marks it so that the execution stage charges both legs. A roll whose two prices are not both known on
the roll day stops the build (``MarketDataError``): a missing price is never filled. Elsewhere a missing settlement
(an exchange holiday on the weekday calendar) is a zero return and the next return spans the gap; more than
``max_gap`` consecutive missing sessions stop the build.

**Carry** of a futures root: ``(ln S_front − ln S_next) × 12 / months_apart`` from feature-view settlements of the
front and the next contract, carried forward when a price is missing (what was last known).

**Rows.** One weekday calendar ``[start, end]`` for every domain. ``fence`` is the first row whose mark is not known
at the window's end (the panel never hands out rows it cannot mark).

**Identity.** ``data_hash`` = SHA-256 of the builder version and code, the spec, the loaded dataset ids, each
window's PIT store data hash, the clock, the timing and every array (``_hash``). ``verify_panel`` re-hashes the
arrays before every run, so a panel whose arrays were swapped after building is refused.
"""
from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import numpy as np

from manhattan.marketdata.continuous import front_contract
from manhattan.marketdata.errors import MarketDataError
from manhattan.marketdata.schema import parse_contract, session_dates
from manhattan.marketdata.vintages import series_name
from manhattan.spec import canonical_bytes

BUILDER = "hte.vendor_panel/1"
HTE_DOMAINS = ("commodity", "rates", "fx", "equity")   # equity: vendor panels only (ES; item 15)
_CODE = Path(__file__).resolve()


def builder_code_sha256() -> str:
    """The builder's own code and the market-data modules whose logic shapes the arrays."""
    h = hashlib.sha256()
    root = _CODE.parent.parent
    for p in (_CODE, root / "marketdata" / "continuous.py", root / "marketdata" / "vintages.py",
              root / "marketdata" / "timing.py", root / "engine" / "pit.py"):
        h.update(p.name.encode() + b"\0" + p.read_bytes())
    return h.hexdigest()


@dataclass(frozen=True)
class SpreadSpec:
    """A spread column of a futures domain: ``legs`` are (instrument id, contract rank, sign), rank 0 the held front
    contract and rank 1 the next one (the second contract, rolled with the front). Its return is the equal-notional
    long-short return of its legs (sign +1 long, -1 short); its cost is the sum of its legs' costs."""
    name: str
    legs: tuple

    def __post_init__(self):
        object.__setattr__(self, "legs", tuple(tuple(x) for x in self.legs))
        if len(self.legs) != 2 or sorted(int(x[2]) for x in self.legs) != [-1, 1]:
            raise MarketDataError(f"{self.name}: a spread has one long (+1) and one short (-1) leg")
        if any(int(x[1]) not in (0, 1) for x in self.legs):
            raise MarketDataError(f"{self.name}: a leg's contract rank is 0 (front) or 1 (second)")
        if len({(x[0], int(x[1])) for x in self.legs}) != 2:
            raise MarketDataError(f"{self.name}: the two legs are the same contract")

    def as_list(self) -> list:
        return [self.name, [[x[0], int(x[1]), int(x[2])] for x in self.legs]]


@dataclass(frozen=True)
class DomainSpec:
    name: str                        # HTE domain: commodity | rates | fx
    instruments: tuple               # marketdata instrument ids, column order
    source_id: str | None = None     # this domain's source when it differs from the panel's (spot FX from H.10)
    field: str | None = None         # spot domains: the observation field (default "fixing")
    instrument_sources: tuple = ()   # spot domains: ((instrument id, source id), ...) for pairs from another source
                                     # than the domain's (TRY from the CBRT beside H.10 pairs)
    spreads: tuple = ()              # futures domains: SpreadSpec columns after the roots (M1-M2, inter-commodity)
    fixed_months: tuple = ()         # futures domains: ((name, root id, month, years ahead), ...): the settlement of
                                     # one fixed contract per row (``month`` of the row's year + ``years ahead``),
                                     # feature view, as market array ``fixed_settle:<name>`` in the root's column

    def __post_init__(self):
        if self.name not in HTE_DOMAINS:
            raise MarketDataError(f"HTE domain must be one of {HTE_DOMAINS}")
        if not self.instruments or len(set(self.instruments)) != len(self.instruments):
            raise MarketDataError("a domain lists each instrument once, at least one")
        object.__setattr__(self, "instruments", tuple(self.instruments))
        object.__setattr__(self, "instrument_sources", tuple(tuple(x) for x in self.instrument_sources))
        extra = {i for i, _ in self.instrument_sources} - set(self.instruments)
        if extra:
            raise MarketDataError(f"instrument_sources names instruments outside the domain: {sorted(extra)}")
        object.__setattr__(self, "spreads", tuple(self.spreads))
        names = [x.name for x in self.spreads]
        if len(set(names)) != len(names) or set(names) & set(self.instruments):
            raise MarketDataError("spread names are unique and differ from the domain's instruments")
        outside = {leg[0] for x in self.spreads for leg in x.legs} - set(self.instruments)
        if outside:
            raise MarketDataError(f"a spread leg's instrument must be a root of the domain: {sorted(outside)}")
        object.__setattr__(self, "fixed_months", tuple(tuple(x) for x in self.fixed_months))
        fnames = [x[0] for x in self.fixed_months]
        if len(set(fnames)) != len(fnames):
            raise MarketDataError("fixed-month column names are unique")
        for nm, iid, month, ahead in self.fixed_months:
            if iid not in self.instruments or not 1 <= int(month) <= 12 or not 0 <= int(ahead) <= 5:
                raise MarketDataError(f"fixed-month column {nm}: a root of the domain, month 1-12, 0-5 years ahead")

    def source_of(self, iid: str, default: str) -> str:
        return dict(self.instrument_sources).get(iid) or self.source_id or default


@dataclass(frozen=True)
class VendorPanelSpec:
    source_id: str                   # one source per panel: vendors are never merged (DESIGN.md section 5)
    domains: tuple                   # DomainSpec
    start: date
    end: date
    roll_sessions: int = 5           # hold the front contract until this many weekdays before notice
    max_gap: int = 5                 # consecutive missing sessions of a held contract before the build stops
    max_feature_shift: int = 15      # publication delays above this many rows stop the build
    ewm_halflife: int = 20           # ADV and volatility-in-points estimates (known at the decision)
    fx: tuple = ()                   # ((currency, instrument_id), ...): base units per one unit of currency
    fx_source_id: str | None = None  # source of the FX series (default: source_id)
    fixture_seed: int | None = None  # synthetic vendor-layout fixtures only: the generator seed the guard checks

    def __post_init__(self):
        object.__setattr__(self, "domains", tuple(self.domains))
        object.__setattr__(self, "fx", tuple(tuple(x) for x in self.fx))
        names = [d.name for d in self.domains]
        if not names or len(set(names)) != len(names):
            raise MarketDataError("each HTE domain appears once, at least one")
        if self.end <= self.start:
            raise MarketDataError("end must be after start")
        for k in ("roll_sessions", "max_gap", "max_feature_shift", "ewm_halflife"):
            v = getattr(self, k)
            if isinstance(v, bool) or not isinstance(v, int) or v < 1:
                raise MarketDataError(f"{k} is a positive whole number")

    def as_dict(self) -> dict:
        return {"source_id": self.source_id,
                "domains": [[d.name, list(d.instruments), d.source_id, d.field]
                            + ([[list(x) for x in d.instrument_sources]] if d.instrument_sources else [])
                            + ([[x.as_list() for x in d.spreads]] if d.spreads else [])
                            + ([{"fixed_months": [list(x) for x in d.fixed_months]}] if d.fixed_months else [])
                            for d in self.domains],
                "start": self.start.isoformat(), "end": self.end.isoformat(), "roll_sessions": self.roll_sessions,
                "max_gap": self.max_gap, "max_feature_shift": self.max_feature_shift,
                "ewm_halflife": self.ewm_halflife, "fx": [list(x) for x in self.fx],
                "fx_source_id": self.fx_source_id, "fixture_seed": self.fixture_seed}


@dataclass(frozen=True)
class DomainTiming:
    """Rows between a session and the moments that matter, the worst case over the domain's instruments and rows.

    feature_shift ``a``   rows until every value of a session is known at a decision time
    mark_shift ``m``      rows until its mark (the latest value at the window's end) is known
    exec_after_decision   rows from the decision row to the fill row for lag 1: 1 when every close of the decision
                          row is at or before the decision time (the next close is the first strictly after it),
                          0 when some close comes after it (that close is the first strictly after the decision)
    """
    feature_shift: int
    mark_shift: int
    exec_after_decision: int
    activity_shift: int | None = None   # rows until a session's volume and open interest are known, when later than
                                        # ``a``: the activity arrays are served at max(a, this) (review F4)

    def execution_offset(self, lag: int) -> int:
        """Rows from the session a position was computed from to the row whose settlement fills it: the decision
        is taken ``a`` rows later, and the fill is the ``lag``-th close strictly after that decision."""
        if isinstance(lag, bool) or not isinstance(lag, int) or lag < 1:
            raise ValueError("a vendor panel executes with lag >= 1 (the next available settlement or later)")
        return self.feature_shift + lag - 1 + self.exec_after_decision

    def scale_shift(self, lag: int) -> int:
        """Rows the stage-3 vol scale is moved back: own P&L through a session is usable once its mark is known."""
        return self.execution_offset(lag) - self.feature_shift + self.mark_shift

    def as_dict(self) -> dict:
        d = {"feature_shift": self.feature_shift, "mark_shift": self.mark_shift,
             "exec_after_decision": self.exec_after_decision}
        if self.activity_shift is not None and self.activity_shift > self.feature_shift:
            d["activity_shift"] = self.activity_shift          # recorded (identity) only when it differs
        return d


@dataclass(frozen=True)
class InstrumentMeta:
    instrument_id: str
    root: str
    currency: str
    tick: float
    multiplier: float
    exchange: str
    asset_class: str
    legs: tuple = ()        # spreads: ((root, rank, sign, currency, tick, multiplier), ...), long leg first

    def as_dict(self) -> dict:
        d = {"instrument_id": self.instrument_id, "root": self.root, "currency": self.currency,
             "tick": self.tick, "multiplier": self.multiplier, "exchange": self.exchange,
             "asset_class": self.asset_class}
        if self.legs:
            d["legs"] = [list(x) for x in self.legs]
        return d


@dataclass(frozen=True, eq=False)
class VendorPanel:
    """The HTE panel interface (as ``data.FencedPanel``) on vendor data. Construct only with ``build``."""
    spec: VendorPanelSpec
    data_hash: str
    fence: int
    dates: np.ndarray = field(repr=False)
    _returns: dict = field(repr=False)          # feature view, (n, A)
    _pnl: dict = field(repr=False)              # mark view, (n, A)
    _carry: dict = field(repr=False)
    _rolls: dict = field(repr=False)            # (n, A) bool: the held contract changes at this row's close
    _market: dict = field(repr=False)           # per domain: level, exit_level, held, known_level, adv, vol_points
    _fx: dict = field(repr=False)               # currency -> (n,) mark-view rate
    timing: dict = field(default_factory=dict)  # domain -> DomainTiming
    meta: dict = field(default_factory=dict)    # domain -> tuple of InstrumentMeta
    provenance: dict = field(default_factory=dict)
    _checks: dict = field(default_factory=dict, repr=False)    # values the fixture guard regenerates
    _declared: dict = field(default_factory=dict, repr=False)  # declared series and events (hte.declared)

    def domains(self) -> tuple:
        return tuple(self._returns)

    def returns(self, domain: str) -> np.ndarray:
        """Feature-view daily returns ``(fence, A)``: row ``t`` is session ``t``'s return as known ``a`` rows later."""
        return self._returns[domain][: self.fence]

    def pnl_returns(self, domain: str) -> np.ndarray:
        """Mark-view daily returns ``(fence, A)``: what a position held over session ``t`` earns."""
        return self._pnl[domain][: self.fence]

    def carry(self, domain: str) -> np.ndarray:
        return self._carry[domain][: self.fence]

    def rolls(self, domain: str) -> np.ndarray:
        return self._rolls[domain][: self.fence]

    def market(self, domain: str) -> dict:
        return {k: v[: self.fence] for k, v in self._market[domain].items()}

    def fx(self) -> dict:
        return {c: v[: self.fence] for c, v in self._fx.items()}

    def n_assets(self, domain: str) -> int:
        return self._returns[domain].shape[1]

    def window(self, start: int, end: int) -> tuple[int, int]:
        from .data import ProtectedDataRefused
        if not 0 <= start < end:
            raise ValueError("window must satisfy 0 <= start < end")
        if end > self.fence:
            raise ProtectedDataRefused(f"window end {end} is past the last markable row {self.fence}")
        return start, end

    def protected_tail(self, domain: str):
        from .data import ProtectedDataRefused
        raise ProtectedDataRefused("a vendor panel holds no protected rows: the PIT window's fence decides")

    @property
    def n_days(self) -> int:
        return self.fence

    def activity(self, domain: str) -> dict:
        """Volume and open interest of the held contract, feature view (as known at each row's decision), cut at
        the fence: ``{"volume", "open_interest", "dollar_volume"}`` (n, A); dollar volume is volume x the known
        level x the contract multiplier (in the instrument's currency). NaN where unknown (spot FX has none)."""
        mk = self._market[domain]
        mult = np.array([m.multiplier for m in self.meta[domain]], float)
        with np.errstate(invalid="ignore"):
            dv = mk["volume"] * mk["known_level"] * mult[None, :]        # all feature view: known at the decision
        return {"volume": mk["volume"][: self.fence], "open_interest": mk["open_interest"][: self.fence],
                "dollar_volume": dv[: self.fence]}

    def declared_names(self) -> tuple:
        return tuple(sorted(self._declared))

    def declared(self, name: str) -> dict:
        """A declared series or event (``hte.declared``), point in time, cut at the fence."""
        if name not in self._declared:
            raise KeyError(f"declared {name!r} is not on this panel (VendorPanel.with_declared)")
        return {k: v[: self.fence] for k, v in self._declared[name].items()}

    def with_declared(self, dec) -> "VendorPanel":
        """A new panel with ``dec`` (``hte.declared.build`` on this panel) attached: its identity records the
        declared identity and its data hash covers the declared arrays."""
        import dataclasses
        if dec.identity.get("panel") != self.data_hash:
            raise MarketDataError("the declared arrays were built on another panel")
        if self._declared:
            raise MarketDataError("this panel already carries declared arrays: build them together")
        ident = dict(self.provenance["identity"], declared=dict(dec.identity, data_hash=dec.data_hash))
        prov = dict(self.provenance, identity=ident)
        new = dataclasses.replace(self, provenance=prov, _declared=dict(dec.arrays))
        return dataclasses.replace(new, data_hash=new.recompute_hash())

    def recompute_hash(self) -> str:
        return _hash(self.provenance["identity"], self.dates, self._returns, self._pnl, self._carry, self._rolls,
                     self._market, self._fx, self.fence, self._declared)


def _hash(identity: dict, dates, rets, pnl, carry, rolls, market, fx, fence, declared=None) -> str:
    h = hashlib.sha256(canonical_bytes({"identity": identity, "fence": int(fence)}))
    h.update(np.ascontiguousarray(dates).astype("int64").tobytes())
    for d in sorted(rets):
        h.update(d.encode() + b"\0")
        for arr in (rets[d], pnl[d], carry[d], rolls[d].astype(np.uint8)):
            h.update(np.ascontiguousarray(arr).tobytes())
        for k in sorted(market[d]):
            a = market[d][k]
            h.update(k.encode() + b"\0")
            h.update(np.ascontiguousarray(a).tobytes() if a.dtype != object else canonical_bytes({"v": a.tolist()}))
    for c in sorted(fx):
        h.update(c.encode() + b"\0" + np.ascontiguousarray(fx[c]).tobytes())
    for name in sorted(declared or {}):                  # absent on panels without declared series: same hashes
        for k in sorted(declared[name]):
            h.update(f"declared\0{name}\0{k}\0".encode())
            h.update(np.ascontiguousarray(declared[name][k]).tobytes())
    return h.hexdigest()


# -- reading through the PIT window -------------------------------------------------------------------------------

class _Known:
    """One series read through a sealed ``Window``: the row at which each session's value is first known and the
    value known at any later row (``value_at``). ``rows`` are the panel's rows (weekday sessions)."""

    def __init__(self, win, name: str, days64: np.ndarray, lo: int, hi: int):
        self.n = days64.size
        self.first = np.full(self.n, -1, np.int64)
        self._win, self._name, self._days = win, name, days64
        self.mark = np.full(self.n, np.nan)
        self.mark_row = np.full(self.n, -1, np.int64)
        if not win.has(name):
            return
        for r in range(lo, hi):
            p, _, _ = win.as_of_with_availability(name, self._days[r].astype(object))
            if p.size == 0:
                continue
            idx = np.searchsorted(self._days, p)
            ok = (idx < self.n) & (self._days[np.minimum(idx, self.n - 1)] == p)
            idx = idx[ok]
            new = idx[self.first[idx] < 0]
            self.first[new] = r
        p, v, a = win.as_of_with_availability(name, self._days[-1].astype(object))
        idx = np.searchsorted(self._days, p)
        ok = (idx < self.n) & (self._days[np.minimum(idx, self.n - 1)] == p)
        self.mark[idx[ok]] = v[ok]
        arow = np.searchsorted(self._days, a[ok])            # first row whose day is >= the availability day
        self.mark_row[idx[ok]] = arow

    def values_at_shift(self, a: int, rows: np.ndarray) -> np.ndarray:
        """Value of each session in ``rows`` as known at row ``session + a`` (NaN when not known by then or
        when that row is past the panel)."""
        out = np.full(rows.size, np.nan)
        if not self._win.has(self._name):
            return out
        for j, s in enumerate(rows):
            r = int(s) + a
            if r >= self.n or self.first[s] < 0 or self.first[s] > r:
                continue
            p, v = self._win.as_of(self._name, self._days[r].astype(object))
            k = int(np.searchsorted(p, self._days[s]))
            if k < p.size and p[k] == self._days[s]:
                out[j] = v[k]
        return out


def _months(cid: str) -> int:
    _, y, m = parse_contract(cid)
    return y * 12 + m


def _ewm(x: np.ndarray, hl: int) -> np.ndarray:
    """EWMA over rows through row t (NaN entries skipped; NaN until the first value)."""
    lam = 0.5 ** (1.0 / hl)
    out = np.full_like(x, np.nan)
    acc = np.zeros(x.shape[1])
    w = np.zeros(x.shape[1])
    for t in range(x.shape[0]):
        ok = np.isfinite(x[t])
        acc = np.where(ok, lam * acc + (1 - lam) * np.nan_to_num(x[t]), acc)
        w = np.where(ok, lam * w + (1 - lam), w)
        with np.errstate(invalid="ignore", divide="ignore"):
            out[t] = np.where(w > 0, acc / w, np.nan)
    return out


def _ffill(x: np.ndarray) -> np.ndarray:
    out = x.copy()
    for t in range(1, out.shape[0]):
        m = np.isnan(out[t])
        out[t, m] = out[t - 1, m]
    return out


def _on_tick(x: float, tick: float) -> float:
    q = round(x / tick)
    if abs(q * tick - x) > 1e-6 * tick:
        raise MarketDataError(f"a settlement {x!r} is off its tick grid {tick}: an adjusted series or a unit error")
    return round(q * tick, 12)


def build(vintages, spec: VendorPanelSpec, *, contracts: dict, caller: str = "session", fence=None,
          windows: dict | None = None) -> VendorPanel:
    """Build the panel. ``contracts``: contract_id -> ``marketdata.schema.Contract`` (reference data; public).
    ``fence``: a ``manhattan.roles.Fence`` (default: this checkout's ``config/manhattan.yaml``). ``windows``
    ({domain: pit.Window}): windows a caller already opened (a registered forward attempt's own window,
    ``hte.forward_night``); every read then goes through them and none is opened here."""
    from manhattan.marketdata.fence import default_fence
    fence = fence or default_fence()
    insts = vintages.instruments
    days = session_dates(spec.start, spec.end)
    days64 = np.array(days, dtype="datetime64[D]")
    n = len(days)
    if n < 2:
        raise MarketDataError("the panel needs at least two sessions")
    decision = [vintages.decision_time(d) for d in days]
    by_root: dict = {}
    for c in contracts.values():
        by_root.setdefault(c.instrument_id, []).append(c)
    windows, store_hashes, given = {}, {}, windows

    def window_for(inst):
        key = inst.domain
        if key not in windows:
            if given is not None:
                if key not in given:
                    raise MarketDataError(f"no window was given for domain {key}")
                w = given[key]
            else:
                w = vintages.reader(caller=caller, domain=inst.domain, fence=fence).window(spec.start, spec.end)
            windows[key] = w
            store_hashes[key] = w.data_hash()
        return windows[key]

    rets, pnl, carry, rolls, market, timing, meta, checks = {}, {}, {}, {}, {}, {}, {}, {}
    rows_all = np.arange(n)
    def spot_domain(ds):
        """An ``fx_spot`` domain: the return of holding one unit of the non-USD currency, from its own fixings
        (spot change only: interest carry is not in a spot series). No contracts, no rolls."""
        fld = ds.field or "fixing"
        A = len(ds.instruments)
        R, P = np.zeros((n, A)), np.zeros((n, A))
        LV, KL = np.full((n, A), np.nan), np.full((n, A), np.nan)
        known, a, mshift, chk, metas = [], 0, 0, [], []
        for iid in ds.instruments:
            inst = insts[iid]
            if inst.asset_class != "fx_spot":
                raise MarketDataError(f"{ds.name}: a domain holds futures roots or fx_spot pairs, not both")
            if "USD" not in (inst.base, inst.quote):
                raise MarketDataError(f"{iid}: spot domains hold pairs against USD")
            kn = _Known(window_for(inst), series_name(ds.source_of(iid, spec.source_id), iid, None, fld), days64, 0, n)
            if not np.isfinite(kn.mark).any():
                raise MarketDataError(f"{iid}: no {fld} values in the window")
            f = np.flatnonzero(kn.first >= 0)
            a = max(a, int((kn.first[f] - f).max()))
            ok = np.isfinite(kn.mark)
            mshift = max(mshift, int((kn.mark_row[ok] - np.flatnonzero(ok)).max()))
            known.append((inst, kn))
        if a > spec.max_feature_shift:
            raise MarketDataError(f"{ds.name}: values become known {a} rows after their session, above "
                                  f"max_feature_shift {spec.max_feature_shift}")
        any_before = any(inst.close_utc(days[t]) <= decision[t] for inst, _ in known for t in range(n))
        for j, (inst, kn) in enumerate(known):
            fv = kn.values_at_shift(a, rows_all)
            usd_quote = inst.quote == "USD"            # price = USD per foreign unit; else foreign per USD
            for view, out in ((fv, R), (kn.mark, P)):
                last = math.nan
                for t in range(n):
                    px = view[t]
                    if math.isfinite(px):
                        if px <= 0:
                            raise MarketDataError(f"{inst.instrument_id}: a non-positive fixing")
                        if math.isfinite(last):
                            out[t, j] = px / last - 1.0 if usd_quote else last / px - 1.0
                        last = px
            LV[:, j], KL[:, j] = kn.mark, fv
            ok = np.isfinite(fv)
            chk.append((inst.instrument_id, inst.instrument_id, None, np.flatnonzero(ok), fv[ok]))
            metas.append(InstrumentMeta(inst.instrument_id, inst.instrument_id, inst.currency, 0.0, 1.0,
                                        inst.exchange, inst.asset_class))
        nan = np.full((n, A), np.nan)
        mk = {"level": LV, "exit_level": LV.copy(), "known_level": KL, "adv": nan, "vol_points": nan.copy(),
              "volume": nan.copy(), "open_interest": nan.copy(),
              "held": np.full((n, A), "-", dtype=object)}
        return R, P, nan.copy(), np.zeros((n, A), bool), mk, DomainTiming(a, mshift, 1 if any_before else 0), \
            tuple(metas), chk

    for ds in spec.domains:
        if all(insts.get(i) is not None and insts[i].asset_class == "fx_spot" for i in ds.instruments):
            (rets[ds.name], pnl[ds.name], carry[ds.name], rolls[ds.name], market[ds.name], timing[ds.name],
             meta[ds.name], checks[ds.name]) = spot_domain(ds)
            if timing[ds.name].exec_after_decision == 0 and timing[ds.name].feature_shift == 0:
                raise MarketDataError(f"{ds.name}: a fixing known before its own close: inconsistent clock")
            continue
        cols = []
        for iid in ds.instruments:
            inst = insts.get(iid)
            if inst is None:
                raise MarketDataError(f"unknown instrument {iid}")
            if inst.asset_class != "future":
                raise MarketDataError(f"{iid}: a domain holds futures roots or fx_spot pairs, not both")
            cs = sorted(by_root.get(iid, []), key=lambda c: (c.notice, c.contract_id))
            if not cs:
                raise MarketDataError(f"{iid}: no contract reference data")
            win = window_for(inst)
            held = [front_contract(cs, d, spec.roll_sessions).contract_id for d in days]
            nxt_day = np.busday_offset(days64[-1], 1, roll="forward").astype(object)
            held_after = held[1:] + [front_contract(cs, nxt_day, spec.roll_sessions).contract_id]
            order = [c.contract_id for c in cs]
            nxt = {cid: (order[k + 1] if k + 1 < len(order) else None) for k, cid in enumerate(order)}
            need = sorted(set(held) | set(held_after) | {nxt[c] for c in held + held_after if nxt[c]})
            known = {}
            for cid in need:
                rows = [t for t in range(n) if cid in (held[t], held_after[t], nxt.get(held[t]),
                                                       nxt.get(held_after[t]))]
                lo = rows[0]
                hi = min(n, rows[-1] + spec.max_feature_shift + 2)
                known[cid] = (_Known(win, series_name(spec.source_id, iid, cid, "settle"), days64, lo, hi),
                              _Known(win, series_name(spec.source_id, iid, cid, "volume"), days64, lo, hi),
                              _Known(win, series_name(spec.source_id, iid, cid, "open_interest"), days64, lo, hi))
            cols.append((inst, cs, held, held_after, nxt, known))
        # the domain's feature shift: rows from a session to the row its values are all known
        a = 0
        seconds = {leg[0] for x in ds.spreads for leg in x.legs if int(leg[1]) == 1}
        for inst, cs, held, held_after, nxt, known in cols:
            for t in range(n):
                ids = {held[t], held_after[t]}
                if inst.instrument_id in seconds:
                    ids |= {c for c in (nxt.get(held[t]), nxt.get(held_after[t])) if c}
                for cid in ids:
                    f = known[cid][0].first[t]
                    if f >= 0:
                        a = max(a, int(f) - t)
        if a > spec.max_feature_shift:
            raise MarketDataError(f"{ds.name}: values become known {a} rows after their session, above "
                                  f"max_feature_shift {spec.max_feature_shift}")
        # the activity shift: rows until the held contract's volume and open interest are known (review F4); served
        # at max(a, a_act), so a late volume or open-interest series lags instead of turning NaN
        a_act = a
        for inst, cs, held, held_after, nxt, known in cols:
            for t in range(n):
                for cid in {held[t], held_after[t]}:
                    for k in (1, 2):
                        f = known[cid][k].first[t]
                        if f >= 0:
                            a_act = max(a_act, int(f) - t)
        a_act = min(a_act, spec.max_feature_shift)               # later than that: NaN (not known), as before
        d_act = a_act - a
        # execution: the fill is the lag-th close strictly after the decision. If any instrument's close on a
        # decision row is at or before that row's decision time, the first close after it is the next row's: the
        # whole domain then fills one row later (conservative: never at a close that preceded the decision)
        any_before = any(inst.close_utc(days[t]) <= decision[t] for inst, *_ in cols for t in range(n))
        exec_after = 1 if any_before else 0
        if exec_after == 0 and a == 0:
            raise MarketDataError(f"{ds.name}: a session's values known before its own close: inconsistent clock")
        def leg_series(inst, held, held_after, fv, mk, vv, oo):
            """One contract schedule's series: same-contract returns (feature and mark views), point changes,
            rolls and the market arrays of the contract held."""
            out = {"r": np.zeros(n), "p": np.zeros(n), "dv": np.full(n, np.nan)}
            for view, key, extra in ((fv, "r", True), (mk, "p", False)):
                last_px, last_c, gap = math.nan, None, 0
                for t in range(n):
                    c = held[t]
                    px = view[c][t]
                    if c != last_c:                       # entered at the previous close (a roll): its price then
                        prev = view[c][t - 1] if t > 0 else math.nan
                        if t > 0 and not math.isfinite(prev):
                            raise MarketDataError(f"{inst.instrument_id}: roll to {c} on {days[t - 1]} without "
                                                  "both prices known (never filled)")
                        last_px, last_c, gap = prev, c, 0
                    if math.isfinite(px):
                        if math.isfinite(last_px):
                            if last_px <= 0:
                                raise MarketDataError(f"{inst.instrument_id} {c}: a non-positive settlement cannot "
                                                      "give a percentage return")
                            out[key][t] = px / last_px - 1.0
                            if extra:
                                out["dv"][t] = px - last_px
                        last_px, gap = px, 0
                    else:
                        gap += 1
                        if t > 0 and gap > spec.max_gap and (view is mk or t + a < n):
                            raise MarketDataError(f"{inst.instrument_id} {c}: {gap} consecutive sessions without a "
                                                  f"settlement (max_gap {spec.max_gap})")
            out["rl"] = np.array([held_after[t] != held[t] for t in range(n)])
            out["lv"] = np.array([mk[held_after[t]][t] for t in range(n)], float)
            out["ex"] = np.array([mk[held[t]][t] for t in range(n)], float)
            out["kl"] = np.array([fv[held_after[t]][t] for t in range(n)], float)
            out["vo"] = np.array([vv[held[t]][t] for t in range(n)], float)
            out["oi"] = np.array([oo[held[t]][t] for t in range(n)], float)
            out["hd"] = np.array(list(held_after), dtype=object)
            for k in ("lv", "ex"):
                col = out[k]
                fin = np.isfinite(col)
                col[fin] = [_on_tick(float(x), inst.tick) for x in col[fin]]
            return out

        A0 = len(cols)
        A = A0 + len(ds.spreads)
        R = np.zeros((n, A))
        P = np.zeros((n, A))
        C = np.full((n, A), np.nan)
        RL = np.zeros((n, A), bool)
        LV = np.full((n, A), np.nan)          # mark view: settlement of the month held after the close
        EX = np.full((n, A), np.nan)          # mark view: settlement of the month held before the close
        KL = np.full((n, A), np.nan)          # feature view: level known for sizing (the month held after)
        VO = np.full((n, A), np.nan)          # feature view: volume of the held month
        OI = np.full((n, A), np.nan)          # feature view: open interest of the held month
        DV = np.full((n, A), np.nan)          # feature view: same-contract settlement change, points
        HELD = np.empty((n, A), dtype=object)
        if ds.spreads:                        # a spread's short leg (its long leg uses the arrays above)
            LV2, EX2, KL2, VO2, DV2 = (np.full((n, A), np.nan) for _ in range(5))
            HELD2 = np.full((n, A), "-", dtype=object)
        mshift = 0
        chk = []
        views = []
        for j, (inst, cs, held, held_after, nxt, known) in enumerate(cols):
            fv = {cid: kn[0].values_at_shift(a, rows_all) for cid, kn in known.items()}
            vv = {cid: kn[1].values_at_shift(a_act, rows_all) for cid, kn in known.items()}
            oo = {cid: kn[2].values_at_shift(a_act, rows_all) for cid, kn in known.items()}
            mk = {cid: kn[0].mark for cid, kn in known.items()}
            views.append((fv, vv, oo, mk))
            for cid, kn in known.items():
                ok = np.isfinite(kn[0].mark)
                if ok.any():
                    mshift = max(mshift, int((kn[0].mark_row[ok] - np.flatnonzero(ok)).max()))
                chk.append((inst.instrument_id, inst.root, cid, np.flatnonzero(np.isfinite(fv[cid])),
                            fv[cid][np.isfinite(fv[cid])]))
            lg = leg_series(inst, held, held_after, fv, mk, vv, oo)
            R[:, j], P[:, j], DV[:, j], RL[:, j] = lg["r"], lg["p"], lg["dv"], lg["rl"]
            LV[:, j], EX[:, j], KL[:, j], VO[:, j], OI[:, j], HELD[:, j] = (lg["lv"], lg["ex"], lg["kl"], lg["vo"],
                                                                            lg["oi"], lg["hd"])
            for t in range(n):
                f, b = fv[held[t]][t], fv[nxt[held[t]]][t] if nxt.get(held[t]) else math.nan
                if math.isfinite(f) and math.isfinite(b) and f > 0 and b > 0:
                    C[t, j] = (math.log(f) - math.log(b)) * 12.0 / (_months(nxt[held[t]]) - _months(held[t]))
        col_of = {inst.instrument_id: k for k, (inst, *_) in enumerate(cols)}
        spread_meta = []
        for sk, sp in enumerate(ds.spreads):
            j = A0 + sk
            legs = sorted(sp.legs, key=lambda x: -int(x[2]))            # the long leg first
            series = []
            for iid, rank, _sign in legs:
                inst, cs, held, held_after, nxt, known = cols[col_of[iid]]
                if int(rank) == 1:
                    h, ha = [nxt.get(c) for c in held], [nxt.get(c) for c in held_after]
                    if None in h or None in ha:
                        raise MarketDataError(f"{sp.name}: {iid} has no second contract after its front on some row")
                else:
                    h, ha = held, held_after
                fv, vv, oo, mk = views[col_of[iid]]
                series.append((inst, leg_series(inst, h, ha, fv, mk, vv, oo)))
            (i1, l1), (i2, l2) = series
            R[:, j], P[:, j] = l1["r"] - l2["r"], l1["p"] - l2["p"]     # equal notional, long minus short
            DV[:, j], RL[:, j], C[:, j] = l1["dv"], l1["rl"] | l2["rl"], 0.0   # no carry signal for a spread
            LV[:, j], EX[:, j], KL[:, j], VO[:, j], OI[:, j], HELD[:, j] = (l1["lv"], l1["ex"], l1["kl"], l1["vo"],
                                                                            l1["oi"], l1["hd"])
            LV2[:, j], EX2[:, j], KL2[:, j], VO2[:, j], DV2[:, j], HELD2[:, j] = (l2["lv"], l2["ex"], l2["kl"],
                                                                                  l2["vo"], l2["dv"], l2["hd"])
            spread_meta.append(InstrumentMeta(
                sp.name, sp.name, i1.currency, float(i1.tick), float(i1.multiplier), i1.exchange, "spread",
                legs=tuple((i.root, int(lg_[1]), int(lg_[2]), i.currency, float(i.tick), float(i.multiplier))
                           for (i, _), lg_ in zip(series, legs))))
        if RL[0].any():                       # a roll at the first close: nothing was held before it
            RL[0] = False
            EX[0] = np.where(np.isfinite(LV[0]), LV[0], EX[0])
            if ds.spreads:
                EX2[0] = np.where(np.isfinite(LV2[0]), LV2[0], EX2[0])
        C = _ffill(C)
        vol_pts = np.sqrt(_ewm(DV * DV, spec.ewm_halflife))
        adv = _ewm(VO, spec.ewm_halflife)
        rets[ds.name], pnl[ds.name], carry[ds.name], rolls[ds.name] = R, P, C, RL
        market[ds.name] = {"level": LV, "exit_level": EX, "known_level": KL, "adv": adv, "vol_points": vol_pts,
                           "held": HELD, "volume": VO, "open_interest": OI}
        if ds.spreads:
            market[ds.name].update({"level2": LV2, "exit_level2": EX2, "known_level2": KL2,
                                    "adv2": _ewm(VO2, spec.ewm_halflife),
                                    "vol_points2": np.sqrt(_ewm(DV2 * DV2, spec.ewm_halflife)), "held2": HELD2})
        # first notice days of the root's physically delivered contracts (contract reference data, fixed at listing,
        # so known in advance): trading rows to the next one and since the last one (record:first_notice_dates)
        TN, SN = np.full((n, A), np.nan), np.full((n, A), np.nan)
        rows_t = np.arange(n)
        for j, (inst, cs, *_rest) in enumerate(cols):
            fn = np.array(sorted({np.datetime64(c.first_notice, "D") for c in cs if c.first_notice}))
            fn = fn[(fn >= days64[0]) & (fn <= days64[-1])] if fn.size else fn   # inside the panel's dates
            if fn.size:
                r = np.searchsorted(days64, fn)                 # first panel row on or after each notice day
                nxt = np.searchsorted(r, rows_t, side="left")
                ok = nxt < r.size
                TN[ok, j] = r[nxt[ok]] - rows_t[ok]
                last = np.searchsorted(r, rows_t, side="right") - 1
                ok = last >= 0
                SN[ok, j] = rows_t[ok] - r[last[ok]]
        for sk, sp in enumerate(ds.spreads):                    # a spread: its long leg's root
            long_iid = sorted(sp.legs, key=lambda x: -int(x[2]))[0][0]
            TN[:, A0 + sk], SN[:, A0 + sk] = TN[:, col_of[long_iid]], SN[:, col_of[long_iid]]
        market[ds.name]["rows_to_notice"], market[ds.name]["rows_since_notice"] = TN, SN
        for nm, iid, month, ahead in ds.fixed_months:
            j = col_of[iid]
            inst, cs = cols[j][0], cols[j][1]
            by_ym = {parse_contract(c.contract_id)[1:]: c.contract_id for c in cs}
            want = [by_ym.get((int(str(d)[:4]) + int(ahead), int(month))) for d in days64]
            F = np.full((n, A), np.nan)
            win = window_for(inst)
            for cid in sorted({c for c in want if c}):
                rows = [t for t in range(n) if want[t] == cid]
                kn = _Known(win, series_name(spec.source_id, iid, cid, "settle"), days64, rows[0],
                            min(n, rows[-1] + spec.max_feature_shift + 2))
                fv = kn.values_at_shift(a, np.asarray(rows))
                F[rows, j] = fv
            market[ds.name]["fixed_settle:" + nm] = F
        if d_act > 0:                         # row t holds session t - d_act's activity: known by row t + a
            for arr in (VO, OI):
                arr[d_act:] = arr[:-d_act].copy()
                arr[:d_act] = np.nan
            if ds.spreads:
                VO2[d_act:] = VO2[:-d_act].copy()
                VO2[:d_act] = np.nan
            adv = _ewm(VO, spec.ewm_halflife)
            market[ds.name].update({"adv": adv, "volume": VO, "open_interest": OI})
            if ds.spreads:
                market[ds.name]["adv2"] = _ewm(VO2, spec.ewm_halflife)
        timing[ds.name] = DomainTiming(a, mshift, exec_after, a_act if d_act > 0 else None)
        meta[ds.name] = tuple(InstrumentMeta(i.instrument_id, i.root, i.currency, float(i.tick),
                                             float(i.multiplier), i.exchange, i.asset_class) for i, *_ in cols) \
            + tuple(spread_meta)
        checks[ds.name] = chk
    # the last markable row: every domain's marks known at the window's end
    fence_row = n
    for d in rets:
        ok = np.flatnonzero(np.isfinite(market[d]["exit_level"]).all(axis=1))
        if ok.size == 0:
            raise MarketDataError(f"{d}: no session has every mark")
        fence_row = min(fence_row, int(ok[-1]) + 1)
    fxs = {}
    for ccy, iid in spec.fx:
        inst = insts.get(iid)
        if inst is None:
            raise MarketDataError(f"unknown FX instrument {iid}")
        win = window_for(inst)
        name = series_name(spec.fx_source_id or spec.source_id, iid, None, "mid")
        if not win.has(name):
            raise MarketDataError(f"FX series {name} is not in the window")
        p, v = win.final(name)
        s = np.full(n, np.nan)
        idx = np.searchsorted(days64, p)
        ok = (idx < n) & (days64[np.minimum(idx, n - 1)] == p)
        s[idx[ok]] = v[ok]
        fxs[ccy] = s
    identity = {"builder": BUILDER, "builder_code_sha256": builder_code_sha256(), "spec": spec.as_dict(),
                "datasets": list(vintages.dataset_ids), "pit_store_sha256": dict(sorted(store_hashes.items())),
                "clock": {"tz": vintages.clock.tz, "decision_time": vintages.clock.decision_time.isoformat()},
                "timing": {d: t.as_dict() for d, t in timing.items()},
                "instruments": {d: [m.as_dict() for m in ms] for d, ms in meta.items()},
                "caller": caller, "reconstructed": bool(vintages.reconstructed())}
    dh = _hash(identity, days64, rets, pnl, carry, rolls, market, fxs, fence_row)
    for dct in (rets, pnl, carry, rolls, fxs):
        for arr in dct.values():
            arr.setflags(write=False)
    for m in market.values():
        for arr in m.values():
            arr.setflags(write=False)
    prov = {"synthetic": False, "kind": "vendor", "builder": BUILDER, "identity": identity,
            "reads": {k: int(w.reads) for k, w in windows.items()}, "summary": vintages.summary()}
    return VendorPanel(spec=spec, data_hash=dh, fence=fence_row, dates=days64, _returns=rets, _pnl=pnl,
                       _carry=carry, _rolls=rolls, _market=market, _fx=fxs, timing=timing, meta=meta,
                       provenance=prov, _checks=checks)
