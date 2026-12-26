"""Stages (a) to (c) of the staged million screen (docs/manhattan/drafts/MILLION_SCREEN_PREREG_DRAFT.md §1–§3, as
corrected by CONSISTENCY_AUDIT.md F2–F6 and decision 01-D13).

One call, one batch: :func:`run` takes the batch's **registered executables** and their **exploration-window
arrays**, and returns exactly one :class:`Terminal` record per executable, passed or retired with its stage and
reason. Nothing is ever erased: a retired executable keeps its record, and the caller writes every record to the
attempt ledger (§2 of the draft). The rules are fixed in :class:`Rules`; their hash goes into every record.

**What it reads.** Only arrays the caller built point-in-time on exploration-role dates. Every array carries the date
on which each value became known, and :func:`run` refuses the batch if any date is after the fence
(``Rules.exploration_end``, the ``config/manhattan.yaml`` cap) or if dates go backwards. It reads no return in the
direction of a P&L at stage (a); stage (b) reads the signal against the return it would earn, on the exploration
window only; stage (c) reads gross returns only, so a cost model cannot split or merge a group.

**Stages.**

(a) sign-blind, in this order of reasons: the engine's run failure, point-in-time breach or licence breach (flags
    from the engine); never holds a position; more than 5% of periods missing; fewer than 252 periods; zero signal
    variance; HTE's dominance bound (flag from the engine; an exact bound on ``|r|``, sign-blind); average annual cost
    above 10% of capital at multiplier 1 and the 10% volatility target (01-D13; the caller's cost model, chat 03's
    E11); bit-identical positions to an executable of the same family registered earlier (the earlier one is kept).
(b) ``ρ_e < θ_min / √(periods per year)``, with ``ρ_e = corr(s_t, r_{t+k}) × predicted sign`` pooled over the
    executable's instrument-periods. ``r_{t+k}`` is the return the decision at ``t`` earns with the screen's own
    timing (SCREEN_EXECUTION_PREREG E4–E5); the caller aligns it to ``t``.
(c) within each family, among (b)'s survivors: daily gross-return correlation ``≥ 0.98`` groups near-aliases;
    groups are formed greedily in registration order (the earliest unassigned executable founds a group, a later
    one joins the first founder it correlates with at 0.98 or more) and each keeps its founder. Ties in registration
    time are broken by the executable id in byte order. Never by performance.

**Primary executables and robustness bindings** (02-D2, audit F2). Stages (b) and (c), and the "passed" outcome
that decides enrolment, act on primary executables. A robustness binding gets stage (a)'s engine checks (run, PIT,
licence) for the census; otherwise it **follows its variant's primary executable**: same stage, reason
``"follows its primary executable"``. Its own cost against the cap is recorded in ``detail`` and decides nothing.
A variant that has robustness bindings but **no primary executable** (for example no ``c1`` × ``equal`` binding
registered) cannot be screened: each of its bindings is retired at stage (a) with reason ``"no_primary_binding"``,
and the rest of the batch is screened as usual (version 2; version 1 refused the whole batch).

A family **passed the pre-screen** if at least one of its primary executables passed (:func:`families_passed`);
v4.0 C2 enrols exactly those families at freeze.

Example::

    from manhattan.screen import stages
    recs = stages.run(executables, series, rules=stages.Rules())
    enrol = stages.families_passed(recs)
    stages.census(recs)            # counts per stage and reason
"""
from __future__ import annotations

import hashlib
import json
import math
from collections.abc import Iterable, Mapping
from dataclasses import asdict, dataclass, field
from datetime import date

import numpy as np

VERSION = "m01-stages/2"          # /2: a variant without its primary executable is retired, not refused


class StageInputError(ValueError):
    """The batch cannot be screened as given (a fence breach, misaligned arrays, a missing series). Nothing is
    decided for any executable of the batch."""


@dataclass(frozen=True)
class Rules:
    """Every number of stages (a)–(c). Fixed when the pre-registration is frozen; its hash is in every record."""
    theta_min: float = 0.25
    alias: float = 0.98
    missing_max: float = 0.05
    min_periods: int = 252
    cost_cap: float = 0.10                 # average annual cost / capital, at multiplier 1 and the 10% target (01-D13)
    exploration_end: str = "2019-12-31"
    periods_per_year: tuple = (("daily", 252), ("weekly", 52), ("monthly", 12))

    def rho_min(self, frequency: str) -> float:
        ppy = dict(self.periods_per_year)
        if frequency not in ppy:
            raise StageInputError(f"unknown frequency {frequency!r}; known: {sorted(ppy)}")
        return self.theta_min / math.sqrt(ppy[frequency])

    def digest(self) -> str:
        return hashlib.sha256(json.dumps({"version": VERSION, **asdict(self)}, sort_keys=True).encode()).hexdigest()


@dataclass(frozen=True)
class Executable:
    """A registered executable (chat 02's ``XB-``). ``registered`` orders registration (a sequence number or an ISO
    timestamp, compared as given); ``variant`` links a robustness binding to its primary executable."""
    id: str
    family: str
    hypothesis: str
    variant: str
    registered: int | str
    primary: bool
    frequency: str = "daily"
    predicted_sign: int = 1
    run_ok: bool = True                    # the engine evaluated it without failure
    pit_ok: bool = True                    # it read nothing outside its point-in-time binding
    licence_ok: bool = True                # it read nothing outside its licensed scope
    dominated: bool = False                # HTE's sign-blind dominance bound: its net mean cannot be positive


@dataclass
class Series:
    """One executable's exploration-window arrays, on its own decision periods ``t = 0..n−1``.

    ``known`` holds, for each period, the date by which **every** value of that period (the signal, the position and
    the return ``r_{t+k}`` it earns) was known: the realisation date of the return, which is the latest of them.
    ``signal`` and ``forward_return`` are ``(n,)`` or ``(instruments, n)``; NaN marks a missing value. ``position`` is
    the executable's position series (for "never holds" and exact aliases); ``gross_return`` its gross P&L per
    period (for stage (c)); ``annual_cost`` its average annual cost as a share of capital under the screen's cost
    model at multiplier 1 and the 10% volatility target."""
    known: np.ndarray
    signal: np.ndarray
    forward_return: np.ndarray
    position: np.ndarray
    gross_return: np.ndarray
    annual_cost: float


@dataclass(frozen=True)
class Terminal:
    id: str
    family: str
    variant: str
    primary: bool
    stage: str                             # "a", "b", "c" (retired there) or "passed"
    reason: str
    detail: dict = field(default_factory=dict)
    rules: str = ""
    version: str = VERSION

    @property
    def passed(self) -> bool:
        return self.stage == "passed"


ENGINE_REASONS = (("run_ok", "run failed"), ("pit_ok", "point-in-time breach"), ("licence_ok", "licence breach"))


def _fence(rules: Rules) -> np.datetime64:
    return np.datetime64(date.fromisoformat(rules.exploration_end), "D")


def _check_series(x: Executable, s: Series, fence: np.datetime64) -> None:
    known = np.asarray(s.known).astype("datetime64[D]")
    n = known.shape[0]
    if n and (known > fence).any():
        raise StageInputError(f"{x.id}: a value known on {known.max()} is after the exploration fence {fence}; "
                              "stages (a)-(c) read exploration-role dates only")
    if n > 1 and (np.diff(known.astype("int64")) < 0).any():
        raise StageInputError(f"{x.id}: the known-dates go backwards")
    for name in ("signal", "forward_return"):
        a = np.atleast_2d(np.asarray(getattr(s, name), dtype=float))
        if a.shape[-1] != n:
            raise StageInputError(f"{x.id}: {name} has {a.shape[-1]} periods, known has {n}")
    for name in ("position", "gross_return"):
        if np.asarray(getattr(s, name)).shape[-1] != n:
            raise StageInputError(f"{x.id}: {name} has the wrong number of periods")


def _order_key(x: Executable):
    return (x.registered, x.id.encode())


def _stage_a(x: Executable, s: Series, rules: Rules) -> tuple[str | None, dict]:
    sig = np.atleast_2d(np.asarray(s.signal, dtype=float))
    pos = np.asarray(s.position, dtype=float)
    n = sig.shape[-1]
    detail = {"annual_cost": float(s.annual_cost), "periods": int(n)}
    if not np.nan_to_num(pos).any():
        return "never holds a position", detail
    miss = float(np.isnan(sig).any(axis=0).mean()) if n else 1.0
    detail["missing_share"] = round(miss, 6)
    if miss > rules.missing_max:
        return "more than 5% of periods missing", detail
    if n < rules.min_periods:
        return "fewer than 252 periods", detail
    if not np.nanstd(sig) > 0:
        return "zero signal variance", detail
    if x.dominated:
        return "dominated (sign-blind bound)", detail
    if not s.annual_cost <= rules.cost_cap:
        return "cost above the cap (01-D13)", detail
    return None, detail


def rho(x: Executable, s: Series) -> float:
    """``corr(s_t, r_{t+k}) × predicted sign``, pooled over the executable's instrument-periods (pairs with a missing
    value are left out). 0 when it cannot be computed."""
    a = np.atleast_2d(np.asarray(s.signal, dtype=float)).ravel()
    b = np.atleast_2d(np.asarray(s.forward_return, dtype=float)).ravel()
    ok = ~(np.isnan(a) | np.isnan(b))
    a, b = a[ok], b[ok]
    if a.size < 3 or a.std() == 0 or b.std() == 0:
        return 0.0
    return float(np.corrcoef(a, b)[0, 1]) * (1 if x.predicted_sign >= 0 else -1)


def near_alias_founders(R: np.ndarray, alias: float) -> np.ndarray:
    """Stage (c) on rows already in registration order: index of each row's founder (itself when it founds)."""
    n = R.shape[0]
    founder = np.arange(n)
    if n < 2:
        return founder
    Z = np.nan_to_num(np.asarray(R, dtype=float))
    Z = Z - Z.mean(axis=1, keepdims=True)
    norms = np.linalg.norm(Z, axis=1, keepdims=True)
    Z = np.divide(Z, norms, out=np.zeros_like(Z), where=norms > 0)
    C = Z @ Z.T
    founders: list[int] = []
    for i in range(n):
        hit = [f for f in founders if C[i, f] >= alias] if norms[i, 0] > 0 else []
        if hit:
            founder[i] = hit[0]
        else:
            founders.append(i)
    return founder


def run(executables: Iterable[Executable], series: Mapping[str, Series], rules: Rules = Rules()) -> list[Terminal]:
    """Stages (a)–(c) for one batch. Returns one record per executable, in registration order.

    ``series`` maps an executable's id to its :class:`Series`. A primary executable must have one; a robustness
    binding needs one only for the census detail (its cost), and is decided without it. Raises
    :class:`StageInputError`, deciding nothing, if a series breaches the fence, is misaligned, or is missing for a
    primary executable, or if an id is registered twice or a variant has two primary executables. A robustness
    binding whose variant has no primary executable is not an error: it gets a stage-(a) terminal,
    ``"no_primary_binding"``."""
    xs = sorted(executables, key=_order_key)
    ids = [x.id for x in xs]
    if len(set(ids)) != len(ids):
        raise StageInputError("an executable id is registered twice")
    fence = _fence(rules)
    primary_of: dict[tuple[str, str], Executable] = {}
    for x in xs:
        if x.primary:
            if (x.family, x.variant) in primary_of:
                raise StageInputError(f"variant {x.variant} of {x.family} has two primary executables")
            primary_of[(x.family, x.variant)] = x
            if x.id not in series:
                raise StageInputError(f"{x.id}: a primary executable has no series")
            rules.rho_min(x.frequency)
        if x.id in series:
            _check_series(x, series[x.id], fence)
    digest = rules.digest()
    out: dict[str, Terminal] = {}

    def rec(x, stage, reason, detail):
        out[x.id] = Terminal(x.id, x.family, x.variant, x.primary, stage, reason, detail, digest)

    # stage (a) and (b), primary executables
    alive_b: dict[str, list[Executable]] = {}
    seen_pos: dict[tuple[str, bytes], str] = {}
    for x in xs:
        if not x.primary:
            continue
        s = series[x.id]
        failed = next((why for flag, why in ENGINE_REASONS if not getattr(x, flag)), None)
        if failed:
            rec(x, "a", failed, {})
            continue
        why, detail = _stage_a(x, s, rules)
        if why:
            rec(x, "a", why, detail)
            continue
        key = (x.family, np.ascontiguousarray(np.nan_to_num(np.asarray(s.position, dtype=float))).tobytes())
        if key in seen_pos:
            rec(x, "a", "exact alias of an earlier executable", {**detail, "alias_of": seen_pos[key]})
            continue
        seen_pos[key] = x.id
        r, lim = rho(x, s), rules.rho_min(x.frequency)
        detail.update(rho=round(r, 6), rho_min=round(lim, 6))
        if r < lim:
            rec(x, "b", "correlation below rho_min", detail)
            continue
        alive_b.setdefault(x.family, []).append(x)
        out[x.id] = Terminal(x.id, x.family, x.variant, True, "", "", detail, digest)     # completed at stage (c)
    # stage (c), within each family, in registration order
    for fam, members in alive_b.items():
        R = np.vstack([np.asarray(series[x.id].gross_return, dtype=float).ravel() for x in members]) \
            if len({np.asarray(series[x.id].gross_return).size for x in members}) == 1 else None
        if R is None:
            raise StageInputError(f"family {fam}: gross returns of its executables are not on one period index")
        founder = near_alias_founders(R, rules.alias)
        for i, x in enumerate(members):
            d = dict(out[x.id].detail)
            if founder[i] != i:
                rec(x, "c", "near-alias (correlation >= 0.98) of an earlier executable",
                    {**d, "founder": members[founder[i]].id})
            else:
                rec(x, "passed", "passed the pre-screen", d)
    # robustness bindings
    for x in xs:
        if x.primary:
            continue
        failed = next((why for flag, why in ENGINE_REASONS if not getattr(x, flag)), None)
        detail = {}
        if x.id in series:
            detail["annual_cost"] = float(series[x.id].annual_cost)
            detail["over_cost_cap"] = bool(not series[x.id].annual_cost <= rules.cost_cap)    # recorded, decides nothing
        if (x.family, x.variant) not in primary_of:       # nothing to follow: the variant cannot be screened
            if failed:
                detail["engine"] = failed
            rec(x, "a", "no_primary_binding", detail)
            continue
        if failed:
            rec(x, "a", failed, detail)
            continue
        p = out[primary_of[(x.family, x.variant)].id]
        detail["primary"] = p.id
        rec(x, p.stage, "follows its primary executable" if not p.passed else "passed with its primary executable",
            detail)
    return [out[i] for i in ids]


def families_passed(records: Iterable[Terminal]) -> list[str]:
    """Families with at least one primary executable that passed: those v4.0 C2 enrols at freeze (sorted ids)."""
    return sorted({r.family for r in records if r.primary and r.passed})


def portfolio_members(records: Iterable[Terminal]) -> dict[str, list[str]]:
    """``{family: [ids of its passed primary executables]}``: the inputs of each enrolled family's portfolio ``P_f``,
    fixed at freeze (million screen §4)."""
    out: dict[str, list[str]] = {}
    for r in records:
        if r.primary and r.passed:
            out.setdefault(r.family, []).append(r.id)
    return out


def census(records: Iterable[Terminal]) -> dict:
    """Counts for the census: every executable once, by kind, stage and reason; families registered and passed."""
    recs = list(records)
    out = {"executables": len(recs), "primary": 0, "robustness": 0, "by_stage": {}, "by_reason": {},
           "families": len({r.family for r in recs}), "families_passed": len(families_passed(recs))}
    for r in recs:
        kind = "primary" if r.primary else "robustness"
        out[kind] += 1
        out["by_stage"].setdefault(kind, {}).setdefault(r.stage, 0)
        out["by_stage"][kind][r.stage] += 1
        out["by_reason"].setdefault(kind, {}).setdefault(r.reason, 0)
        out["by_reason"][kind][r.reason] += 1
    return out


def to_ledger(record: Terminal) -> dict:
    """The record as a JSON-ready dict for the attempt ledger."""
    return asdict(record)
