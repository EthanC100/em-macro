"""Execution of the screen: the lag, the per-domain row offsets, contract-derived costs and roll legs.

Replaces the same-close convention (S10 F8, LIMITATIONS A10) for every stage that computes a return (stages 1-3
and the stage-4 M_eff recomputation). One function, ``inputs``, gives a candidate's windowed positions, returns,
cost coefficients and roll mask, so every stage sees the same execution.

**Timing.** ``Policy.execution_lag`` (default 1, the next available settlement). A position computed from data
through session ``t`` is filled at the close of row ``t + offset`` and earns from the session after:

=====================  =========================================================================================
panel                  ``offset``
=====================  =========================================================================================
synthetic              ``lag``: data through close ``t`` is known at that close (HTE's synthetic convention), the
                       decision is taken then, and the fill is the ``lag``-th close after it (PR #85's rule)
vendor (real layout)   ``a + lag - 1 + e`` from ``vendor_panel.DomainTiming``: ``a`` rows until session ``t``'s
                       values are known at a decision time, then the ``lag``-th close strictly after that decision
                       (``e = 1`` when a close of the decision row precedes the decision time)
=====================  =========================================================================================

``lag = 0`` (the old same-close fill) is allowed only on synthetic panels with ``Policy.benchmark_only``; its runs
are labelled ``same_close_fill_next_day_return/v1`` as before.

**Vol scale at decision time** (EXECUTION_REALISM.md I7): period ``i``'s scale uses the candidate's own net
returns realised (and, on vendor data, marked) before its decision: ``kernels.shift_scales`` by ``scale_shift``.

**Costs.** Synthetic panels keep the domain constants (``kernels.COSTS`` × the candidate's cost multiplier). A
vendor panel with a ``contract_costs`` model (``manhattan.execution_realism.costs.CostModel``, per root) gets per
row and asset coefficients from ``hte_equivalent_coefficients`` (spread, slippage and fees per contract; square-root
impact at the run's capital over ADV), evaluated at the price, ADV and volatility **known at the decision** of each
row, times the cost multiplier. Without one, a vendor panel falls back to the domain constants (labelled).

**Rolls.** On a vendor panel, a fill row on which the held month changes charges two legs (close the old month,
open the new): ``|P[t-1]| + |P[t]|`` instead of ``|P[t] - P[t-1]|`` (``kernels._legs``). Synthetic panels have no
contracts and no rolls; the contract-level stage (``contract_stage``) is where whole contracts, ticks and the
participation cap are modelled.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from . import kernels
from . import templates as TP

COST_BASES = ("domain_constants", "contract_model")


def timing_label(lag: int) -> str:
    return kernels.EXECUTION_TIMING if lag == 0 else kernels.EXECUTION_LAGGED


@dataclass(frozen=True)
class DomainExecution:
    offset: int
    scale_shift: int
    cost_basis: str
    lin: object                     # scalar or (n, A), base (multiplier 1), indexed by position row
    imp: object
    rolls: np.ndarray | None        # (n, A) bool by fill row, or None

    def describe(self) -> dict:
        return {"offset": self.offset, "scale_shift": self.scale_shift, "cost_basis": self.cost_basis,
                "rolls": self.rolls is not None}


def _vendor(panel) -> bool:
    from .vendor_panel import VendorPanel
    return isinstance(panel, VendorPanel)


def contract_coefficients(panel, domain: str, costs, capital: float) -> tuple[np.ndarray, np.ndarray]:
    """``(c, k)`` per row and asset from a per-root cost model at the values known at each row's decision. A row
    without a known price, ADV or volatility gets the root's last finite coefficient (known earlier), and rows before
    the first one get the first (the warm-up never trades)."""
    from manhattan.execution_realism.costs import hte_equivalent_coefficients
    from manhattan.execution_realism.instruments import Instrument
    mk = panel.market(domain)
    px, adv, vol = mk["known_level"], mk["adv"], mk["vol_points"]
    n, A = px.shape
    C = np.full((n, A), np.nan)
    K = np.full((n, A), np.nan)
    for j, m in enumerate(panel.meta[domain]):
        # a spread trades both legs: its coefficients are the sum of each leg's, each at that leg's own contract
        # (price, ADV and volatility of the second contract for an M1-M2 short leg, never the front's)
        legs = m.legs or ((m.root, 0, 1, m.currency, m.tick, m.multiplier),)
        for k, (root, _rank, _sign, cur, tick, mult) in enumerate(legs):
            inst = Instrument(root, cur, tick, tick * mult, mult)
            terms = costs.for_root(root)
            sfx = "" if k == 0 else "2"
            lpx, ladv, lvol = mk["known_level" + sfx], mk["adv" + sfx], mk["vol_points" + sfx]
            for t in range(n):
                p, a, v = lpx[t, j], ladv[t, j], lvol[t, j]
                if math.isfinite(p) and p != 0 and math.isfinite(a) and a > 0 and math.isfinite(v):
                    c_, k_ = hte_equivalent_coefficients(inst, terms, price=float(p), adv=float(a),
                                                         vol_points=float(v), capital=capital)
                    if k == 0:
                        C[t, j], K[t, j] = c_, k_
                    elif math.isfinite(C[t, j]):
                        C[t, j], K[t, j] = C[t, j] + c_, K[t, j] + k_
                elif k > 0:
                    C[t, j] = K[t, j] = math.nan                 # a spread row needs both legs' inputs
    for X in (C, K):
        for j in range(A):
            col = X[:, j]
            ok = np.flatnonzero(np.isfinite(col))
            if ok.size == 0:
                raise ValueError(f"{domain}: no row has a known price, ADV and volatility for "
                                 f"{panel.meta[domain][j].root}")
            col[: ok[0]] = col[ok[0]]
            for t in range(ok[0] + 1, n):
                if not math.isfinite(col[t]):
                    col[t] = col[t - 1]
        X.setflags(write=False)
    return C, K


def domain_execution(panel, domain: str, policy, contract_costs=None) -> DomainExecution:
    lag = policy.execution_lag
    if _vendor(panel):
        tm = panel.timing[domain]
        off, sh = tm.execution_offset(lag), tm.scale_shift(lag)
        spot = any(m.asset_class == "fx_spot" for m in panel.meta[domain])
        if contract_costs is not None and not spot:
            c, k = contract_coefficients(panel, domain, contract_costs, policy.capital)
            basis = "contract_model"
        elif spot:                       # spot FX: no contracts; the domain constants until a spot cost source exists
            c, k = kernels.COSTS[domain]
            basis = "domain_constants_spot"
        else:
            c, k = kernels.COSTS[domain]
            basis = "domain_constants"
        return DomainExecution(off, sh, basis, c, k, panel.rolls(domain))
    if contract_costs is not None:
        raise ValueError("a contract cost model needs a vendor panel (contracts, prices, ADV)")
    c, k = kernels.COSTS[domain]
    return DomainExecution(lag, lag, "domain_constants", c, k, None)


class ExecutionContext:
    """Per-process cache of each domain's execution (offsets, cost arrays, roll mask, |returns|)."""

    def __init__(self, panel, policy, contract_costs=None):
        self.panel, self.policy, self.costs = panel, policy, contract_costs
        self._dom: dict = {}
        self._absr: dict = {}

    def domain(self, domain: str) -> DomainExecution:
        if domain not in self._dom:
            self._dom[domain] = domain_execution(self.panel, domain, self.policy, self.costs)
        return self._dom[domain]

    def describe(self) -> dict:
        return {d: self.domain(d).describe() for d in sorted(self.panel.domains())}

    def pnl(self, domain: str) -> np.ndarray:
        return self.panel.pnl_returns(domain) if _vendor(self.panel) else self.panel.returns(domain)

    def abs_returns(self, domain: str, fence: int) -> np.ndarray:
        if domain not in self._absr:
            self._absr[domain] = np.abs(self.pnl(domain))[self.policy.warmup: fence]
        return self._absr[domain]

    def inputs(self, P: np.ndarray, d: dict, fence: int) -> tuple:
        """(Pw, Rw, c, k, rollw, scale_shift) for one candidate: positions ``P`` from ``runner.signed_positions``."""
        ex = self.domain(d["domain"])
        W = self.policy.warmup
        Pw, Rw = kernels.align(P, self.pnl(d["domain"]), W, fence, ex.offset)
        mult = TP.COST_MODELS[d["cost_model"]]
        if np.ndim(ex.lin) == 0:
            c, k = ex.lin * mult, ex.imp * mult
        else:
            c = ex.lin[W - 1 - ex.offset: fence - 1 - ex.offset] * mult
            k = ex.imp[W - 1 - ex.offset: fence - 1 - ex.offset] * mult
        rollw = None if ex.rolls is None else ex.rolls[W - 1: fence - 1]
        return Pw, Rw, c, k, rollw, ex.scale_shift


# -- one candidate at a chosen lag (sensitivity rows, the S16 acceptance driver) ------------------------------------

def _policy_at(policy, lag: int, allow_same_close: bool):
    from dataclasses import replace
    from manhattan.execution_realism.timing import ExecutionTiming
    ExecutionTiming(lag, allow_same_close=allow_same_close)   # lag 0 without the allowance: OptimisticExecutionError
    return replace(policy, execution_lag=lag, benchmark_only=policy.benchmark_only or lag == 0)


def evaluate_candidate(runner, i: int, *, lag: int, cost_multiplier: float = 1.0, allow_same_close: bool = False,
                       returns=None, kernel: str = "reference") -> dict:
    """Candidate ``i`` of a runner's frozen view under execution lag ``lag`` (the run's other settings unchanged):
    its stage-3 net series, scale and label. ``lag = 0`` needs ``allow_same_close`` and is labelled same-close.

    ``returns``: an object with ``returns(domain)`` replacing the realised returns the positions earn (positions
    still come from the run's own panel): a causality probe. ``kernel``: ``reference`` (the per-candidate loops of
    ``kernels.ref_stage3_series``, exact operation order) or ``vectorised`` (the runner's ``stage3_series``; equal
    to rounding). Reads nothing the run could not; writes nothing."""
    from .runner import signed_positions
    if kernel not in ("reference", "vectorised"):
        raise ValueError("kernel is 'reference' or 'vectorised'")
    pol = _policy_at(runner.policy, lag, allow_same_close)
    ctx = ExecutionContext(runner.panel, pol, runner.exec.costs)
    d = runner.view.describe(int(i))
    F = runner.panel.fence
    P = signed_positions(runner.cache, d)
    Pw, Rw, c, k, rollw, shift = ctx.inputs(P, d, F)
    if returns is not None:
        Rw = kernels.align(P, returns.returns(d["domain"]), pol.warmup, F, ctx.domain(d["domain"]).offset)[1]
    c, k = c * cost_multiplier, k * cost_multiplier
    if kernel == "reference":
        net = kernels.ref_stage3_series(Pw, Rw, c, k, pol, rollw=rollw, scale_shift=shift)
    else:
        net = kernels.stage3_series([Pw], [Rw], [c], [k], pol, rolls=[rollw], scale_shift=shift)["net"][0]
    return {"net": net, "lag": lag, "label": timing_label(lag), "offset": ctx.domain(d["domain"]).offset,
            "scale_shift": int(shift), "policy": pol}


def candidate_binding_spec(runner, i: int, *, lag: int, cost_multiplier: float = 1.0,
                           allow_same_close: bool = False) -> dict:
    """HTE's evaluation spec (``adapters.evaluation_spec``) under ``lag`` and a cost multiplier: the same content as
    the run's own when the settings are the run's (then it is the same executable: a PR #86 rerun, not a new
    look), different otherwise."""
    from . import adapters
    pol = _policy_at(runner.policy, lag, allow_same_close)
    spec = adapters.evaluation_spec(runner.view, i, policy=pol, fence=runner.panel.fence)
    if cost_multiplier != 1.0:
        spec["costs"] = {**spec["costs"], "linear": spec["costs"]["linear"] * cost_multiplier,
                         "impact": spec["costs"]["impact"] * cost_multiplier, "multiplier": cost_multiplier}
    if runner.exec.costs is not None:
        spec["contract_cost_model"] = runner.exec.costs.model_id()
    return spec


def candidate_identity(runner, i: int, *, lag: int, cost_multiplier: float = 1.0, allow_same_close: bool = False,
                       code: dict | None = None, window: dict | None = None) -> dict:
    """The PR #86 schema-2 identity of that evaluation (``adapters.to_pr86_identity`` with this binding's
    executable), plus ``binding`` and ``lag``."""
    from . import adapters, ids
    code = code or runner.code
    binding = ids.full_hash(candidate_binding_spec(runner, i, lag=lag, cost_multiplier=cost_multiplier,
                                                   allow_same_close=allow_same_close))
    exe = ids.full_hash(adapters.executable_spec(binding, code))
    if window is None:
        dts = runner.panel.dates
        window = {"id": f"{runner.run_id}:eval", "start": str(dts[runner.policy.warmup]),
                  "end": str(dts[runner.panel.fence - 1]), "frequency": "daily"}
    base = adapters.to_pr86_identity(runner.view, i, run_id=runner.run_id, data_hash=runner.data_hash, code=code,
                                     window=window, policy=_policy_at(runner.policy, lag, allow_same_close),
                                     fence=runner.panel.fence)
    return {**base, "executable": exe, "spec_hash": exe, "binding": binding, "lag": lag}
