"""The HTE forward evaluator: each night, every enrolled screen executable's new observations, computed by the
backtest's own code on what was known that night (design: docs/manhattan/ops/HTE_FORWARD_EVALUATOR.md, decisions
01-F1 to 01-F4, approved by master on 23 December 2026).

    engine = SyntheticEngine(panel, policy)              # main's HTE path; VendorEngine for the vendor panel
    rec = Recorder(members, engine, served_sources=..., lag_days=1, grace_days=3)
    out = rec.night(asof, failed_sources=set(...))       # new observations, missed ones, health counts
    series = rec.series()                                # {id: (dates, net, seen)} for eprocess_step / freeze_night
    hist = history(engine, members, freeze_day)          # the 756-session start-up series for the freeze night

**01-F1: full recompute from the anchor.** Each night every member is recomputed from its frozen backtest's anchor
(the window's first evaluated row) to the night, through the engine's own kernels. The stage-3 volatility scale is
an EWMA of the member's own net returns, so only a recompute from the same start reproduces the backtest; parity
is then a property of the code path, not of care (the acceptance test replays the last nights against the
backtest, bit for bit).

**01-F2: write once.** A date is recorded the first night its value is known (every input first seen by then).
Its record is never changed. A later recompute that differs (a revised mark) is counted in ``hte_revised`` and
kept in the sealed log; a date already recorded as missed stays missed (a later value is counted in
``hte_late_after_missed``).

**Missing data: fail closed per member.**
- H1b: a member whose sources are not all served is a configuration problem; the night is refused (``NightRefused``),
  naming the members. Never a silent skip.
- A member reading a source that failed tonight gets no new dates tonight (they stay pending); after
  ``date + lag + grace`` days a pending date is **missed** (the e-process receives NaN, never a filled value), as
  route A's ``forward.plan`` rule.
- 01-F3: staleness is the template's own rule, as in the backtest; the evaluator only reports stale sources.
- An exception for one member leaves its dates pending and names it in ``hte_failed``; two nights running is an
  alarm (``hte_degraded``, and the run's status ``partial``). Other members are unaffected.

**Provenance.** ``available`` of a date is the latest first-seen day among the inputs it used (the engine reports
it); it is ``reconstructed`` (recorded, no evidential weight) when that is later than ``date + lag + late_days``.

Health fields are counts and identifiers only: no value leaves through them (blinding rules). Nothing here reads a
file; an engine reads only what it is given (synthetic panels here; the vendor engine reads through a forward-role
``pit.Window``, which is blocked until ``realdata.REAL_DATA_ENABLED``: see ``VendorEngine``).
"""
from __future__ import annotations

import dataclasses
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Iterable, Protocol

import numpy as np

HEDGE_SESSIONS = 756           # C9-A1: the start-up window, in sessions (startup_state.HEDGE_SESSIONS)
LAG_DAYS, GRACE_DAYS, LATE_DAYS = 1, 3, 1     # missed after date + lag + grace; reconstructed after date + lag + late
PANEL_REFS = ("norgate_panel", "h10_fx_spot")  # panel inputs: no ops.vintages source (their first-seen is the engine's)


class NightRefused(RuntimeError):
    """H1b: an enrolled member cannot be computed every night (its sources are not all served)."""


class EngineBlocked(RuntimeError):
    """The engine cannot run here (for the vendor engine: real data is not enabled, or chat 03's modules are absent)."""


@dataclass(frozen=True)
class Member:
    """One enrolled screen executable: its id, family, the frozen view's description (``describe(i)``: template,
    domain, params, cost_model, sizing, sign), and the sources it reads (declared rows' sources plus its panel)."""
    id: str
    family: str
    describe: dict
    sources: tuple = ()


@dataclass
class Evaluation:
    """One member as known on one night: rows ``dates`` with ``net`` and the first-seen day ``available`` of each,
    and the per-day fields ``access.observation_values`` reads (``gross``, ``cost``, ``turnover``, ``exposure``),
    with ``net == gross - cost`` exactly. ``sessions``: every scheduled row from the anchor to the night (rows
    past the panel's fence included), for the missed rule."""
    dates: np.ndarray            # datetime64[D]
    net: np.ndarray
    available: np.ndarray        # datetime64[D]
    gross: np.ndarray = None
    cost: np.ndarray = None
    turnover: np.ndarray = None
    exposure: np.ndarray = None
    sessions: np.ndarray = None
    started_utc: str | None = None   # the instant the engine built the night with (ISO Z, to the second)


def iso_z(t) -> str:
    """An instant as ISO 8601 UTC to the second with ``Z`` (aware datetime or ISO text); a naive time is refused."""
    from datetime import datetime, timezone
    if isinstance(t, str):
        t = datetime.fromisoformat(t.replace("Z", "+00:00"))
    if not isinstance(t, datetime) or t.tzinfo is None:
        raise ValueError("started_utc must be an aware instant (ISO 8601 with Z)")
    return t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class StartMismatch(RuntimeError):
    """The engine built the night at another instant than the attempt recorded (chat 04's V2): nothing is recorded."""

def _stage3(Pw, Rw, c, k, policy, rollw=None, shift=0) -> dict:
    """The kernel's stage-3 net series and its per-day parts: ``kernels.stage3_series`` for the net and the scale,
    then gross, cost, turnover and exposure rebuilt with the kernel's own cost helpers in its order of operations.
    ``net == gross - cost`` is checked bit for bit: a difference means the kernel changed, and the member fails
    closed rather than recording parts that do not add up."""
    from manhattan.hte import kernels
    kw = {} if rollw is None and not shift else {"rolls": [rollw], "scale_shift": [shift]}
    with np.errstate(all="ignore"):
        o = kernels.stage3_series([Pw], [Rw], [c], [k], policy, **kw)
        net, s = o["net"][0], o["scale"][0]
        g = (Pw * Rw).sum(axis=1)
        W = s[:, None] * Pw
        if rollw is None and np.ndim(c) == 0 and np.ndim(k) == 0:
            dW = np.empty_like(W)
            dW[0] = W[0]
            np.subtract(W[1:], W[:-1], out=dW[1:])
            adW = np.abs(dW)
            lin = adW.sum(axis=1)
            cost = c * lin + k * (adW * np.sqrt(adW)).sum(axis=1)
        else:
            legs, ileg = kernels._legs(W, rollw), kernels._impact_legs(W, rollw)
            lin = legs.sum(axis=1) if legs.ndim == 2 else legs
            cost = kernels._cost_rows(c, legs) + kernels._cost_rows(k, ileg)
        gross = s * g
    if not np.array_equal(gross - cost, net, equal_nan=True):
        raise EngineBlocked("the kernel's net is not gross minus cost: its parts cannot be recorded")
    return {"net": net, "gross": gross, "cost": cost, "turnover": lin, "exposure": W}


class Engine(Protocol):
    def evaluate(self, member: Member, night: np.datetime64) -> Evaluation: ...
    def sessions(self) -> np.ndarray: ...


def _d(x) -> np.datetime64:
    return np.datetime64(x, "D")


# ------------------------------------------------------------------ engines

class SyntheticEngine:
    """Main's HTE path on a synthetic ``hte.data.FencedPanel``: ``runner.signed_positions``, ``kernels.align`` and
    ``kernels.stage3_series``, exactly as the screen's stage 3. ``seen`` (optional, one day per panel row) is when
    each row was first seen; by default a row is seen at its own close. The panel as known on night ``n`` is cut
    at its first row not yet seen (a later row is never used before an earlier one: the vendor panel's fence)."""

    def __init__(self, panel, policy=None, seen=None):
        from manhattan.hte.policy import Policy
        self.panel = panel
        self.policy = policy or Policy()
        dates = np.asarray(panel.dates, dtype="datetime64[D]")[: panel.fence]
        self._dates = dates
        self.seen = dates.copy() if seen is None else np.asarray(seen, dtype="datetime64[D]")
        if self.seen.shape != dates.shape or (self.seen < dates).any():
            raise ValueError("seen: one day per row, never before the row's own day")
        self.calls = 0

    def sessions(self) -> np.ndarray:
        return self._dates

    def fence(self, night) -> int:
        """The first row not seen by the night's close."""
        late = np.flatnonzero(self.seen > _d(night))
        return int(late[0]) if late.size else self._dates.size

    def evaluate(self, member: Member, night) -> Evaluation:
        from manhattan.hte import features, kernels, runner as HR, templates as TP
        self.calls += 1
        f = self.fence(night)
        p = self.policy
        if f <= p.warmup:
            return Evaluation(self._dates[:0], np.array([]), self._dates[:0])
        panel = dataclasses.replace(self.panel, fence=f, data_hash=f"{self.panel.data_hash}@{f}")
        cache = features.FeatureCache(panel, enabled=True)
        d = member.describe
        P = HR.signed_positions(cache, d)
        R = panel.returns(d["domain"])
        Pw, Rw = kernels.align(P, R, p.warmup, f)
        c, k = kernels.cost_coefficients(d["domain"], TP.COST_MODELS[d["cost_model"]])
        o = _stage3(Pw, Rw, c, k, p)
        rows = slice(p.warmup, f)
        avail = np.maximum.accumulate(self.seen[:f])[rows]          # every row up to the date was used
        sess = self._dates[p.warmup:][self._dates[p.warmup:] <= _d(night)]
        return Evaluation(self._dates[rows], o["net"], avail, o["gross"], o["cost"], o["turnover"], o["exposure"],
                          sess)


class LaggedEngine(SyntheticEngine):
    """Chat 03's lagged execution model (``hte.execution``, on ``claude/m03-data-fills`` until it merges):
    ``ExecutionContext.inputs`` (the execution offset, cost slices, roll mask and scale shift of the domain) and
    ``kernels.stage3_series`` with ``rolls`` and ``scale_shift``, exactly as that branch's ``runner._series``.
    On a synthetic panel the offset and the scale shift are the policy's execution lag. ``EngineBlocked`` where the
    module is absent (main today)."""

    def __init__(self, panel, policy=None, seen=None):
        try:
            from manhattan.hte import execution  # noqa: F401
        except ImportError:
            raise EngineBlocked("chat 03's hte.execution is not on this branch") from None
        super().__init__(panel, policy, seen)

    def evaluate(self, member: Member, night) -> Evaluation:
        from manhattan.hte import execution as EX, features, kernels, runner as HR
        self.calls += 1
        f = self.fence(night)
        p = self.policy
        if f <= p.warmup:
            return Evaluation(self._dates[:0], np.array([]), self._dates[:0])
        panel = dataclasses.replace(self.panel, fence=f, data_hash=f"{self.panel.data_hash}@{f}")
        cache = features.FeatureCache(panel, enabled=True)
        Pw, Rw, c, k, rollw, shift = EX.ExecutionContext(panel, p).inputs(HR.signed_positions(cache, member.describe),
                                                                          member.describe, f)
        o = _stage3(Pw, Rw, c, k, p, rollw, shift)
        rows = slice(p.warmup, f)
        sess = self._dates[p.warmup:][self._dates[p.warmup:] <= _d(night)]
        return Evaluation(self._dates[rows], o["net"], np.maximum.accumulate(self.seen[:f])[rows], o["gross"],
                          o["cost"], o["turnover"], o["exposure"], sess)


class VendorEngine:
    """The vendor-panel path: chat 03's ``hte.forward_night.build_night`` (the member's panel and declared arrays,
    read through one window over one merged store, with ``first_seen_by_row``), then the lagged execution model
    (``hte.execution.ExecutionContext.inputs``: the domain's execution offset, scale shift, cost arrays and roll
    mask) and ``kernels.stage3_series``, as the screen's runner.

    ``night_panel(night) -> NightPanel``: builds the member's panel as known on ``night``. Its window must **end
    at the night** (the vendor panel's mark view is "latest known at the window's end"), so a mark revised after
    the night is never read. In the runner it is the member's registered forward attempt's window; in tests a
    synthetic fixture's. ``sessions``: the panel calendar (all scheduled rows), for the recorder."""

    def __init__(self, night_panel, sessions, policy=None):
        try:
            from manhattan.hte import execution, forward_night  # noqa: F401
        except ImportError as e:
            raise EngineBlocked(f"chat 03's modules are not on this branch ({e.name})") from None
        from manhattan.hte.policy import Policy
        self.night_panel, self.policy = night_panel, policy or Policy()
        self._dates = np.asarray(sessions, dtype="datetime64[D]")
        self.calls = 0
        self._night = (None, None)          # members sharing a panel share one build per night

    def sessions(self) -> np.ndarray:
        return self._dates

    def evaluate(self, member: Member, night) -> Evaluation:
        from manhattan.hte import execution as EX, features, kernels, runner as HR
        self.calls += 1
        if self._night[0] != _d(night):
            self._night = (_d(night), self.night_panel(_d(night).astype(object)))
        n = self._night[1]
        panel, f, p = n.panel, int(n.fence_row), self.policy
        dates = np.asarray(panel.dates, dtype="datetime64[D]")
        if f <= p.warmup:
            return Evaluation(dates[:0], np.array([]), dates[:0])
        cache = features.FeatureCache(panel, enabled=True)
        Pw, Rw, c, k, rollw, shift = EX.ExecutionContext(panel, p).inputs(HR.signed_positions(cache, member.describe),
                                                                          member.describe, f)
        o = _stage3(Pw, Rw, c, k, p, rollw, shift)
        seen = np.asarray(n.first_seen_by_row, dtype="datetime64[D]")[:f]
        never = np.datetime64("9999-12-31")
        avail = np.maximum.accumulate(np.where(np.isnat(seen), never, seen))[p.warmup:f]   # NaT: not yet known
        sess = dates[p.warmup:][dates[p.warmup:] <= _d(night)]
        return Evaluation(dates[p.warmup:f], o["net"], avail, o["gross"], o["cost"], o["turnover"], o["exposure"],
                          sess)


def default_engine():
    """The production engine: the vendor panel on real captures, through each member's forward attempt window.
    Blocked until Ethan enables real data and the runner stage builds the members' windows (EngineBlocked)."""
    try:
        from manhattan.hte import realdata
    except ImportError:
        raise EngineBlocked("chat 03's hte.realdata is not on this branch") from None
    if not getattr(realdata, "REAL_DATA_ENABLED", False):
        raise EngineBlocked("realdata.REAL_DATA_ENABLED is off (Ethan's switch)")
    raise EngineBlocked("the runner stage's per-member forward windows are not wired yet")


def load_members(batches_dir) -> list[Member]:
    """The enrolled screen members of every batch: ``<batch>/hte_members.json``, a list of ``{id, family, describe,
    sources}`` written by chat 02's converter at the freeze (``bundle_for``; the interface requested in the design,
    §7). No file: no screen members (route A batches only)."""
    import hashlib
    import json
    from pathlib import Path
    out = []
    root = Path(batches_dir)
    for f in sorted(root.glob("*/hte_members.json")) if root.exists() else []:
        doc = json.loads(f.read_text(encoding="utf-8"))
        rows = doc["members"] if isinstance(doc, dict) else doc
        if isinstance(doc, dict):                     # chat 02's checks: the count and the digest of the member ids
            ids = sorted(m["id"] for m in rows)
            if doc.get("n_enrolled", len(ids)) != len(ids) or (
                    "members_sha256" in doc and hashlib.sha256("\n".join(ids).encode()).hexdigest()
                    != doc["members_sha256"]):
                raise NightRefused(f"{f.parent.name}: hte_members.json does not match its count or digest")
        for m in rows:
            out.append(Member(m["id"], m["family"], dict(m["describe"]), _sources_of(m)))
    return out


def _sources_of(entry: dict) -> tuple:
    """The member's sources: as written, or from its ``row_keys`` through ``forward_capture.sources_of`` plus its
    panel inputs. Without either, the member cannot be checked (H1b), so loading fails closed."""
    if "sources" in entry:
        return tuple(entry["sources"])
    keys = entry.get("row_keys")
    if keys is None:
        raise NightRefused(f"{entry.get('id')}: neither sources nor row_keys in hte_members.json")
    try:
        from manhattan.ops.forward_capture import sources_of_ref
    except ImportError:
        raise NightRefused("hte_members.json gives row_keys, but forward_capture.sources_of_ref is not on this "
                           "branch") from None
    out = {k for k in keys if k in PANEL_REFS}
    for k in keys:
        if k in PANEL_REFS:
            continue
        try:
            out |= set(sources_of_ref(k))
        except KeyError:                       # an unknown or unserved ref: the member cannot be checked (H1b)
            raise NightRefused(f"{entry.get('id')}: row key {k!r} is not a served ref") from None
    return tuple(sorted(out))


def prior_payloads(store) -> list[dict]:
    """The HTE payloads earlier nights wrote (the ledger is the memory between nights)."""
    return [r["payload"] for t in ("hte_observation", "hte_missed_observation") for r in store.of_type(t)]


# ------------------------------------------------------------------ configuration (H1b)

def config_problems(members: Iterable[Member], served_sources) -> dict:
    """{member id: reason} for each member that reads a source not served by the run (review H1b)."""
    served = set(served_sources)
    out = {}
    for m in members:
        missing = sorted(set(m.sources) - served)
        if missing:
            out[m.id] = "sources not served: " + ", ".join(missing[:5])
    return out


# ------------------------------------------------------------------ the nightly recorder

@dataclass
class Record:
    date: np.datetime64
    net: float                  # NaN for a missed date
    available: np.datetime64 | None
    reconstructed: bool
    status: str                 # "observed" or "missed"
    night: np.datetime64


@dataclass
class Recorder:
    """Write-once observations of the enrolled members, night by night (01-F2)."""
    members: list
    engine: object
    served_sources: tuple = ()
    lag_days: int = 1
    grace_days: int = 3
    late_days: int = 1
    records: dict = field(default_factory=dict)          # (member id, date) -> Record
    failed_nights: dict = field(default_factory=dict)    # member id -> consecutive nights failed
    sealed_log: list = field(default_factory=list)       # revisions and late values: sealed only, never public
    _noted: set = field(default_factory=set)             # (member, date, kind) already counted

    def __post_init__(self):
        bad = config_problems(self.members, self.served_sources)
        if bad:
            raise NightRefused(f"{len(bad)} enrolled members cannot be computed every night: "
                               + "; ".join(f"{k}: {v}" for k, v in sorted(bad.items())[:5]))
        self.members = list(self.members)
        self._ids = {m.id for m in self.members}

    def _due(self, d: np.datetime64, night: np.datetime64) -> bool:
        return d + np.timedelta64(self.lag_days + self.grace_days, "D") < night

    def night(self, asof, *, failed_sources=(), stale_sources=()) -> dict:
        """Tonight's new observations and missed dates, and the health counts. Nothing already recorded changes."""
        night = _d(asof)
        failed_sources, stale_sources = set(failed_sources), set(stale_sources)
        health = {"hte_members": len(self.members), "hte_new": 0, "hte_reconstructed": 0, "hte_missed": 0,
                  "hte_pending": 0, "hte_revised": 0, "hte_late_after_missed": 0, "hte_failed": [],
                  "hte_blocked_by_source": 0, "hte_stale_inputs": [], "hte_degraded": False}
        new = []
        sessions = self.engine.sessions()
        for m in self.members:
            for src in stale_sources & set(m.sources):
                if src not in health["hte_stale_inputs"]:
                    health["hte_stale_inputs"].append(src)
            blocked = bool(failed_sources & set(m.sources))
            ev = None
            if blocked:
                health["hte_blocked_by_source"] += 1
            else:
                try:
                    ev = self.engine.evaluate(m, night)
                    self.failed_nights[m.id] = 0
                except Exception:                          # one member's failure never stops the others
                    self.failed_nights[m.id] = self.failed_nights.get(m.id, 0) + 1
                    health["hte_failed"].append(m.id)
                    if self.failed_nights[m.id] >= 2:
                        health["hte_degraded"] = True
            known = {}
            if ev is not None:
                ok = (ev.available <= night) & np.isfinite(ev.net)
                known = {d: (float(v), a) for d, v, a, o in zip(ev.dates, ev.net, ev.available, ok) if o}
            for d in sessions[sessions <= night]:
                key = (m.id, d)
                rec = self.records.get(key)
                if rec is not None:
                    if d in known:
                        kind = "late_after_missed" if rec.status == "missed" else (
                            "revised" if known[d][0] != rec.net else None)
                        if kind and (m.id, d, kind) not in self._noted:
                            self._noted.add((m.id, d, kind))
                            health["hte_" + kind] += 1
                            self.sealed_log.append({"member": m.id, "date": str(d), "kind": kind,
                                                    "recorded": rec.net, "recomputed": known[d][0]})
                    continue
                if d in known:
                    v, a = known[d]
                    recon = bool(a > d + np.timedelta64(self.lag_days + self.late_days, "D"))
                    rec = self.records[key] = Record(d, v, a, recon, "observed", night)
                    health["hte_new"] += 1
                    health["hte_reconstructed"] += recon
                    new.append((m.id, rec))
                elif self._first_row(m, d) and self._due(d, night):
                    rec = self.records[key] = Record(d, float("nan"), None, False, "missed", night)
                    health["hte_missed"] += 1
                    new.append((m.id, rec))
                elif self._first_row(m, d):
                    health["hte_pending"] += 1
        health["hte_stale_inputs"].sort()
        return {"new": new, "health": health}

    @classmethod
    def resume(cls, members, engine, prior: Iterable[dict], **kw) -> "Recorder":
        """A recorder that continues from the payloads earlier nights wrote (the runner keeps no state between
        nights: the ledger is the memory). ``prior``: ``observation`` / ``missed_observation`` payloads as
        :meth:`payloads` gives them, each with the ``night`` it was recorded."""
        rec = cls(members, engine, **kw)
        for p in prior:
            d, night = _d(p["date"]), _d(p["night"])
            if p["type"] == "missed_observation":
                r = Record(d, float("nan"), None, False, "missed", night)
            else:
                r = Record(d, float(p["net"]), _d(p["pit_available"]), bool(p["reconstructed"]), "observed", night)
            rec.records[(p["executable"], d)] = r
        return rec

    def _first_row(self, m: Member, d) -> bool:
        """Whether ``d`` is an evaluated row of the member (on or after its anchor: the policy's warm-up row)."""
        anchor = self.engine.sessions()[getattr(self.engine, "policy").warmup]
        return d >= anchor

    def observations(self, member_id: str) -> list:
        return sorted((r for (k, _), r in self.records.items() if k == member_id), key=lambda r: r.date)

    def series(self) -> dict:
        """``{id: (dates, net, seen)}`` for ``eprocess_step.weekly_intents`` and ``freeze_night``: ISO dates, the
        recorded net (NaN for missed) and the first-seen ISO day (``None`` for a missed date: "tonight", G0)."""
        out = {}
        for m in self.members:
            rs = self.observations(m.id)
            out[m.id] = ([str(r.date) for r in rs], [r.net for r in rs],
                         [None if r.available is None else str(r.available) for r in rs])
        return out

    def payloads(self, new: list) -> list[dict]:
        """``observation`` / ``missed_observation`` payloads in ``forward.plan``'s field names, for the runner to
        write (values are sealed by the runner's access layer when sealing is active)."""
        out = []
        for mid, r in new:
            if r.status == "missed":
                out.append({"type": "missed_observation", "executable": mid, "date": str(r.date),
                            "night": str(r.night), "reason": "data_not_available_by_grace"})
            else:
                out.append({"type": "observation", "executable": mid, "date": str(r.date), "net": r.net,
                            "night": str(r.night), "pit_available": str(r.available),
                            "reconstructed": r.reconstructed, "evidential_weight": 0.0 if r.reconstructed else None})
        return out


# ------------------------------------------------------------------ the freeze night (U8)

def history(engine, members: Iterable[Member], freeze_day, sessions: int = HEDGE_SESSIONS) -> dict:
    """The start-up series for ``eprocess_freeze.freeze_night``: for each member, the last ``sessions`` evaluated
    rows strictly before ``freeze_day``, as known on the freeze night, as ``(dates, net, seen)`` with ISO days."""
    f = _d(freeze_day)
    out = {}
    for m in members:
        ev = engine.evaluate(m, f)
        keep = (ev.dates < f) & np.isfinite(ev.net) & (ev.available <= f)
        idx = np.flatnonzero(keep)[-sessions:]
        out[m.id] = ([str(x) for x in ev.dates[idx]], [float(x) for x in ev.net[idx]],
                     [str(x) for x in ev.available[idx]])
    return out


# ------------------------------------------------------------------ the access path (chat 03's hte_forward_observation)

class AccessEngine:
    """``engine(window, member)`` for ``access.run_bound_hte``: the member's night built through the attempt's own
    window (``forward_night.build_night``, which refuses a window ending after the night), then the vendor engine's
    computation. ``member`` is an ``access.HteMember``; its executable is ``view.describe(index)``.
    ``engine_sha256`` must be the lineage's engine digest (access checks it)."""

    def __init__(self, store, night, *, started_utc, vintages, spec, contracts, declared=None, events=None,
                 calendars=None, fence=None, series_cutoffs=None, policy=None, engine_sha256: str = ""):
        """``started_utc``: the attempt's actual start (its subject's ``started_utc``, chat 04's V1). A root whose
        settlement cut-off (``hte.settlement``) is after it withholds the night: ``build_night`` builds the panel as
        if it ended at the previous session, so the night's date is pending, never read early or stale."""
        self.store, self.night, self.policy, self.engine_sha256 = store, _d(night), policy, engine_sha256
        self.kw = dict(started_utc=started_utc, vintages=vintages, spec=spec, contracts=contracts, declared=declared,
                       events=events, calendars=calendars, fence=fence, series_cutoffs=series_cutoffs)

    def __call__(self, window, member) -> Evaluation:
        from manhattan.hte import forward_night as FN
        built = FN.build_night(window, self.store, self.night.astype(object), **self.kw)
        sessions = np.asarray(built.panel.dates, dtype="datetime64[D]")
        eng = VendorEngine(lambda night: built, sessions, self.policy)
        d = dict(member.view.describe(int(member.index)))
        ev = eng.evaluate(Member("bound", "", d, ()), self.night)
        ev.started_utc = iso_z(self.kw["started_utc"])
        return ev


def plan(store, start: dict, res, member) -> list:
    """The results of one HTE forward attempt (``access._check_hte_plan`` recomputes this and requires equality):
    route A's ``forward.plan`` rules, for an HTE member.

    - Dates: the member's sessions after the registration's ``first_observation``, up to the night, not yet recorded
      for the prediction (write once: a date already observed or missed is never written again).
    - Observed: the bound result has a finite value for the date, and its inputs were first seen by the night:
      ``pit_available`` = the later of the Store's ``forward_capture.first_seen_by_date`` over the subject's
      ``ops.vintages`` sources and the engine's first-seen day (the vendor panel's marks are not in the Store).
    - Reconstructed: a Store input was backfilled or late, or ``pit_available`` is after ``date + lag + late``.
      Weight: ``ledger.forward_observation_weight`` with the registration in force.
    - Missed: not observed, and ``date + lag + grace`` is before the night.
    - No registration in force: no results (the reconciler reports the attempt, as for route A).
    - The bound result's ``started_utc`` must equal the subject's (to the second), or ``StartMismatch``: the night
      read must be the night recorded (chat 04's V2)."""
    from datetime import date as _date, timedelta
    from manhattan import access as A
    from manhattan import ledger as L
    from . import forward as FW
    from . import store as ST
    subj = start["subject"]
    pred, night = subj["prediction"], _date.fromisoformat(subj["asof"])
    # chat 04's V2: the instant the engine built the night with must be the attempt's recorded start
    if getattr(res, "started_utc", None) is None or "started_utc" not in subj or \
            iso_z(res.started_utc) != iso_z(subj["started_utc"]):
        raise StartMismatch("the engine's started_utc is not the attempt's: nothing is recorded")
    raw = subj.get("sources", "")
    srcs = tuple(x for x in (raw.split(",") if isinstance(raw, str) else raw) if x and x not in PANEL_REFS)
    reg = FW.registration_in_force(store.of_type, pred)
    if reg is None:
        return []
    first = _date.fromisoformat(reg["first_observation"])
    done = {r["payload"]["date"] for t in ("observation", "missed_observation") for r in store.of_type(t)
            if r["payload"].get("prediction") == pred}
    at = {str(x): i for i, x in enumerate(np.asarray(res.dates, dtype="datetime64[D]"))}
    sessions = np.asarray(getattr(res, "sessions", None) if getattr(res, "sessions", None) is not None
                          else res.dates, dtype="datetime64[D]")
    days = [x.astype(object) for x in sessions if first < x.astype(object) <= night and str(x) not in done]
    seen = {}
    if srcs and days:
        from .forward_capture import first_seen_by_date
        seen = first_seen_by_date(store, srcs, days)
    executable = start["identity"]["executable"]
    out = []
    for dy in days:
        ds = dy.isoformat()
        i = at.get(ds)
        st_day, st_recon = seen.get(dy, (None, False)) if srcs else (dy, False)
        eng_day = None
        if i is not None and np.isfinite(res.net[i]):
            a = np.datetime64(res.available[i], "D") if getattr(res, "available", None) is not None else None
            eng_day = None if a is None or np.isnat(a) or a > np.datetime64("9000-01-01") else a.astype(object)
        avail = None if (st_day is None or eng_day is None) else max(st_day, eng_day)
        if avail is not None and avail <= night:
            recon = bool(st_recon) or avail > dy + timedelta(days=LAG_DAYS + LATE_DAYS)
            weight = L.forward_observation_weight(eligible=bool(reg["eligible"]),
                                                  registration_weight=reg["evidential_weight"],
                                                  reconstructed=recon, channel=reg.get("channel", "blind"))
            payload = {"prediction": pred, "executable": executable, "date": ds,
                       **A.observation_values(res, i, label=f"{pred}|{ds}"),
                       "pit_available": avail.isoformat(), "eligible": bool(reg["eligible"]),
                       "reconstructed": recon, "evidential_weight": weight,
                       "registration_status": reg["registration_status"], "role": "forward"}
            out.append(ST.Intent("observation", ("observation", pred, ds), payload, source=",".join(srcs)))
        elif dy + timedelta(days=LAG_DAYS + GRACE_DAYS) < night:
            out.append(ST.Intent("missed_observation", ("missed_observation", pred, ds),
                                 {"prediction": pred, "date": ds, "reason": "data_not_available_by_grace"}))
    return out


# ------------------------------------------------------------------ the nightly attempts (mirrors route A's runner path)

def registration_intents(batch: str, members, *, lineages: dict, manifest_hash: str, merged, merge_commit: str,
                         witness, timing: dict, channel: str = "blind") -> list:
    """The ``registration`` record of each HTE member at its batch's freeze, as route A's
    ``runner.registration_intents``: ``timing.assess`` (registration time, first observation, eligibility), keyed by
    ``runner.prediction_id(manifest_hash, executable)``. ``executable`` and ``spec_hash`` are the member's
    **lineage** executable (``lineages[member id]``, ``hte.adapters.lineage``): the attempt's identity carries it,
    and the reconciler (``attempts._registration_matches``) compares the two; the census ``XB-`` id is ``member``."""
    from . import runner as R
    from . import store as ST
    from . import timing as TM
    out = []
    for m in members:
        x = lineages[m.id]["executable"]
        pred = R.prediction_id(manifest_hash, x)
        a = TM.assess(prediction_id=pred, spec_hash=x, manifest_hash=manifest_hash,
                      merged=merged, merge_commit=merge_commit, witness=witness, timing=timing)
        a.update(batch=batch, executable=x, member=m.id, family=m.family, channel=channel, kind="hte")
        out.append(ST.Intent("registration", ("registration", pred, a["registration_status"]), a,
                             source="github_api"))
    return out


def hte_attempt(reg: dict, lineage: dict, asof, data_hash: str, version: dict, sources, *, domain: str,
                warmup_days: int, started_utc: str):
    """The declaration of one night's observation of one HTE member (``access`` kind ``hte_forward_observation``):
    the evaluation window from the first observation to the night (never after it: the vendor mark view), and the
    signal warm-up before it, as route A's ``forward_attempt``. The identity is the member's lineage.
    ``started_utc``: the night's actual start, ISO 8601 with ``Z`` (a required subject key of the access kind; the
    engine passes the same instant to ``build_night``, which withholds any root not yet settled)."""
    from datetime import date as _date, timedelta
    from manhattan import access as A, roles
    night = _d(asof).astype(object)
    start = _date.fromisoformat(reg["first_observation"])
    wid = f"forward:{reg['prediction']}:{night.isoformat()}"
    windows = [A.DeclaredWindow(wid, domain, start, night, roles.FORWARD, "evaluation", data_hash)]
    if warmup_days > 0:
        windows.insert(0, A.DeclaredWindow(wid + ":warmup", domain, start - timedelta(days=warmup_days),
                                           start - timedelta(days=1), roles.FORWARD, "signal_warmup", data_hash))
    identity = {"executable": lineage["executable"], "variant": lineage["variant"],
                "hypothesis": lineage["hypothesis"], "family": lineage["family"], "batch": reg["batch"],
                "role": roles.FORWARD, "channel": reg.get("channel", "blind"), "designated": False,
                "spec_hash": lineage["executable"], "data_hash": data_hash,
                "window": {"id": wid, "start": start.isoformat(), "end": night.isoformat(), "frequency": "daily"},
                "code_version": version}
    return A.StoreAttempt("hte_forward_observation", identity, tuple(windows),
                          {"prediction": reg["prediction"], "asof": night.isoformat(),
                           "sources": ",".join(sorted(sources)), "member": lineage["executable"],
                           "started_utc": started_utc},
                          freeze=_date.fromisoformat(reg["registration_utc"][:10]))


def series_from_ledger(ledger, executables: dict) -> dict:
    """``{executable id: (dates, net, seen)}`` for ``eprocess_step.weekly_intents`` from the recorded observations
    (``executables``: {prediction: executable id}); a missed date is NaN with first-seen ``None``. Values are read
    as recorded (in the clear only outside sealing; sealed runs hand the e-process the opened values)."""
    rows: dict = {}
    for t in ("observation", "missed_observation"):
        for r in ledger.of_type(t):
            p = r["payload"]
            x = executables.get(p.get("prediction"))
            if x is None:
                continue
            v = float(p["net"]) if t == "observation" else float("nan")
            rows.setdefault(x, {})[p["date"]] = (v, p.get("pit_available"))
    out = {}
    for x, by in rows.items():
        ds = sorted(by)
        out[x] = (ds, [by[d][0] for d in ds], [by[d][1] for d in ds])
    return out


def night_jobs(cfg, ledger, members, *, started_utc) -> list:
    """The runner stage's jobs for ``run_night``: per member with a registration in force, its frozen registry view
    and index (``access.HteMember``), lineage, ``AccessEngine`` (its vendor panel spec, contracts and declared spec
    from chat 02's bundle, and ``started_utc``, the same instant the attempts record) and sources. These need the
    frozen views and the real captures, so this fails closed
    until real data is enabled (``EngineBlocked``)."""
    default_engine()                       # raises EngineBlocked while real data is off
    raise EngineBlocked("the frozen-view loader for HTE members is not wired yet")  # pragma: no cover


# ------------------------------------------------------------------ the frozen members (chat 02's hte_members.json)

@dataclass(frozen=True)
class FrozenMember:
    """One enrolled member resolved against the frozen registry view it was screened in: its ``Member`` (id,
    family, describe, sources), the view and its index (what ``access.HteMember`` and ``hte.adapters.lineage``
    take)."""
    member: Member
    view: object
    index: int


def load_frozen(members_path, registry, *, census_executables_sha256: str | None = None,
                candidates_sha256: str | None = None) -> list:
    """The members of one batch file (chat 02's ``hte_bundles.write_members``, ``claude/m02-families`` at bc7cd86),
    each resolved in the frozen registry view it names, every check failing closed (``NightRefused``):

    - the file's count and ``members_sha256`` (SHA-256 of the sorted ids joined by newlines); no duplicate id;
    - its ``census_executables_sha256`` and ``candidates_sha256`` equal the census's and the bundles manifest's,
      when given;
    - the view is ``registry.frozen(root=<the file's view>)`` (the registry reproduces its Merkle root);
    - each member's ``describe`` is exactly ``view.describe(index)`` (plus ``view`` and ``index``), so the member
      computed is the one screened."""
    import hashlib
    import json
    from pathlib import Path
    f = Path(members_path)
    doc = json.loads(f.read_text(encoding="utf-8"))
    if not isinstance(doc, dict) or not {"members", "n_enrolled", "members_sha256", "view"} <= set(doc):
        raise NightRefused(f"{f}: not an hte_members file (members, n_enrolled, members_sha256, view)")
    rows = doc["members"]
    ids = [m["id"] for m in rows]
    if len(set(ids)) != len(ids):
        raise NightRefused(f"{f}: a member appears twice")
    if doc["n_enrolled"] != len(ids) or hashlib.sha256("\n".join(sorted(ids)).encode()).hexdigest() != \
            doc["members_sha256"]:
        raise NightRefused(f"{f}: the members do not match their count or digest")
    for key, want in (("census_executables_sha256", census_executables_sha256),
                      ("candidates_sha256", candidates_sha256)):
        if want is not None and doc.get(key) != want:
            raise NightRefused(f"{f}: {key} does not match the census or the bundles manifest")
    try:
        view = registry.frozen(root=doc["view"])
    except Exception as e:                                   # noqa: BLE001 - no frozen view: fail closed
        raise NightRefused(f"{f}: the frozen view {str(doc['view'])[:16]} does not resolve ({type(e).__name__})")
    out = []
    for m in rows:
        d = dict(m["describe"])
        i = d.pop("index", None)
        if d.pop("view", None) != doc["view"] or not isinstance(i, int) or not 0 <= i < len(view):
            raise NightRefused(f"{m['id']}: its view or index is not the file's frozen view")
        if json.dumps(view.describe(i), sort_keys=True) != json.dumps(d, sort_keys=True):
            raise NightRefused(f"{m['id']}: its describe is not the frozen view's at index {i}")
        out.append(FrozenMember(Member(m["id"], m["family"], d, _sources_of(m)), view, i))
    return out
