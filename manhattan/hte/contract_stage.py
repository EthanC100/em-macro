"""Contract-level execution of HTE candidates on a vendor panel, through the execution-realism adapter (PR #93).

The vectorised screen (``execution.py``) charges contract-derived proportional costs and roll legs on continuous
weights. This stage is the heavier one the design asks for (ARCHITECTURE section 7, E3; HTE_EXECUTION_BRIDGE C2,
C4, C11): each candidate's decision-time weights are sized into **whole contracts** at the price known at the
decision, filled at the settlement of the ``lag``-th close strictly after it, on the **real held months** of the
vendor panel (rolls with both legs, tick-adverse fills, fees, square-root impact, the participation cap, FX for
roots not quoted in the base currency), by ``manhattan.execution_realism.adapter.execute``.

    market = settlement_panel(panel, "commodity")                 # once per domain
    out = evaluate(runner, i, market, costs)                      # one candidate (canonical index i)

**Timing.** The weights are those of the screen (same positions, same decision-time vol scale, same offset ``k``):
the weight filled at row ``f`` is placed on adapter decision row ``q = f - lag``, so the adapter's own rule (the
``lag``-th panel day after ``q``) fills it at ``f``. Sizing uses the level **known at the decision** (feature view);
the liquidity estimate the adapter reads at ``q`` is the one known at the true decision (``_shift_known``).

**What it is.** Screening-grade: the cost terms are whatever ``CostModel`` the caller passes (scenario or synthetic
in every test), so results are labelled by ``execution_realism.realism.assess`` (``screening_net`` at best until
cost sources are recorded, C5). It writes nothing and is not wired into the runner's attempt log: a run of it over a
closed HTE run's representatives is the next integration step (REAL_DATA.md section 4), and its cost per candidate is
measured by ``bench`` (``python -m manhattan.hte.contract_stage bench``).
"""
from __future__ import annotations

import math
import time
from dataclasses import dataclass

import numpy as np

from . import kernels
from .vendor_panel import VendorPanel


@dataclass(frozen=True, eq=False)
class ContractResult:
    candidate: str
    window_net: np.ndarray          # daily net / capital over [W, F); entry-day costs in the first element
    summary: dict                   # the adapter's labelled summary (label, cost class, stats, result hash)
    totals: dict
    result_hash: str


def _instrument(m):
    from manhattan.execution_realism.instruments import Instrument
    return Instrument(m.root, m.currency, m.tick, m.tick * m.multiplier, m.multiplier)


def _shift_known(x: np.ndarray, rows: int) -> np.ndarray:
    """Row ``q`` of the result holds row ``q - rows`` of ``x`` (NaN before): an estimate indexed by the row whose
    data produced it, moved to the row at which it is known."""
    if rows <= 0:
        return x[:, :] if rows == 0 else np.vstack([x[-rows:], np.full((-rows, x.shape[1]), np.nan)])
    return np.vstack([np.full((rows, x.shape[1]), np.nan), x[:-rows]])


class SpreadNotExecuted(ValueError):
    """A candidate holds a spread column: the contract stage executes outright roots only, so its costs stay the
    screen's (the sum of its legs' contract coefficients)."""


def settlement_columns(panel: VendorPanel, domain: str) -> list:
    """The panel columns the contract stage executes: the domain's outright futures roots (spreads are left out)."""
    metas = panel.meta[domain]
    if any(m.asset_class == "fx_spot" for m in metas):
        raise ValueError(f"{domain}: the contract stage executes futures roots only (spot FX has no contracts)")
    return [j for j, m in enumerate(metas) if m.asset_class == "future"]


def settlement_panel(panel: VendorPanel, domain: str, *, lag: int = 1, base_currency: str = "USD"):
    """The adapter's ``SettlementPanel`` for one domain of a vendor panel, cut at the panel's fence (outright roots
    only: ``settlement_columns``)."""
    from manhattan.execution_realism.panel import SettlementPanel
    from .realdata import fixture_verified
    cols = settlement_columns(panel, domain)
    mk = {k: v[:, cols] for k, v in panel.market(domain).items()}
    tm = panel.timing[domain]
    insts = tuple(_instrument(panel.meta[domain][j]) for j in cols)
    days = tuple(d.astype(object) for d in panel.dates[: panel.fence])
    # the adapter reads row q as known at decision q; the true decision of a fill at q + lag is at row
    # q + 1 - e, whose known estimates are the feature-view arrays of row q + 1 - e - a
    back = tm.feature_shift + tm.exec_after_decision - 1
    fx = {c: v for c, v in panel.fx().items() if c != base_currency and any(i.currency == c for i in insts)}
    missing = sorted({i.currency for i in insts} - {base_currency} - set(fx))
    if missing:
        raise ValueError(f"{domain}: no FX series for {missing} (VendorPanelSpec.fx)")
    return SettlementPanel(days=days, instruments=insts, level=mk["level"], exit_level=mk["exit_level"],
                           roll=panel.rolls(domain)[:, cols],
                           adv=_shift_known(mk["adv"], back), vol_points=_shift_known(mk["vol_points"], back),
                           base_currency=base_currency, fx=fx,
                           data_kind="synthetic" if fixture_verified(panel) else "historical",
                           held=mk["held"])


def candidate_contracts(runner, i: int, market) -> tuple[np.ndarray, dict]:
    """Whole contracts per adapter decision row for candidate ``i`` (NaN = no decision), from the screen's
    positions, offset and decision-time vol scale, sized at the level known at each decision."""
    from .runner import _candidate_inputs, signed_positions
    pol, panel = runner.policy, runner.panel
    d = runner.view.describe(int(i))
    dom = d["domain"]
    F, W, L = panel.fence, pol.warmup, pol.execution_lag
    Pw, Rw, c, k, rollw, shift = _candidate_inputs(runner.cache, d, pol, F, runner.exec)
    g = (Pw * Rw).sum(axis=1)[None, :]
    act = (Pw != 0.0).any(axis=1)[None, :]
    s = kernels.shift_scales(kernels._scales(g, act, pol.vol_halflife, pol.vol_min_obs,
                                             pol.vol_target_ann / math.sqrt(252.0), pol.leverage_cap), shift)[0]
    w = s[:, None] * Pw                                         # weight filled at row W - 1 + j
    cols = settlement_columns(panel, dom)
    spread_cols = [j for j in range(w.shape[1]) if j not in set(cols)]
    if spread_cols and np.any(w[:, spread_cols] != 0.0):
        raise SpreadNotExecuted(f"candidate {i} holds spread columns {spread_cols}: screen costs only")
    w = w[:, cols]
    ex = runner.exec.domain(dom)
    mk = panel.market(dom)
    px = mk["known_level"][W - 1 - ex.offset: F - 1 - ex.offset][:, cols]   # known at each weight's decision
    n, A = market.shape
    C = np.full((n, A), np.nan)
    rows = np.arange(W - 1, F - 1) - L
    if rows[0] < 0:
        raise ValueError("the warm-up is shorter than the lag")
    fxr = {c_: market.fx[c_] for c_ in market.fx}
    for a, inst in enumerate(market.instruments):
        pv = inst.point_value
        for j, q in enumerate(rows):
            p = px[j, a]
            if not math.isfinite(p) or p == 0:
                continue                                          # no price known: the previous target stands
            rate = 1.0 if inst.currency == market.base_currency else float(fxr[inst.currency][max(q, 0)])
            if not math.isfinite(rate):
                continue
            C[q, a] = float(round(w[j, a] * pol.capital / (abs(p) * pv * rate)))
    return C, {"candidate": runner.view.candidate_hash(int(i)), "domain": dom, "offset": ex.offset,
               "scale_shift": int(shift)}


def evaluate(runner, i: int, market, costs, *, on_missing_price: str = "hold",
             on_liquidity_shortfall: str = "clip") -> ContractResult:
    from manhattan.execution_realism import adapter as AD
    from manhattan.execution_realism.timing import ExecutionTiming
    pol = runner.policy
    C, info = candidate_contracts(runner, i, market)
    ep = AD.ExecutionPolicy(capital=pol.capital, timing=ExecutionTiming(pol.execution_lag),
                            on_missing_price=on_missing_price, on_liquidity_shortfall=on_liquidity_shortfall)
    res = AD.execute(market, costs, ep, contracts=C)
    daily = res.daily_returns()
    W = pol.warmup
    net = daily[W:].copy()
    net[0] += daily[:W].sum()                                     # entry-day costs (no gross before W)
    return ContractResult(info["candidate"], net, res.summary(), res.totals(), res.result_hash())


def bench(runner, indices, costs, *, domain_markets: dict | None = None) -> dict:
    """Seconds per candidate of the contract stage on ``indices`` (one process), with the markets built once."""
    markets = domain_markets or {}
    t0 = time.perf_counter()
    for d in {runner.view.describe(int(i))["domain"] for i in indices}:
        if d not in markets:
            markets[d] = settlement_panel(runner.panel, d, lag=runner.policy.execution_lag)
    t_market = time.perf_counter() - t0
    times, labels = [], {}
    for i in indices:
        t = time.perf_counter()
        out = evaluate(runner, int(i), markets[runner.view.describe(int(i))["domain"]], costs)
        times.append(time.perf_counter() - t)
        labels[out.summary["label"]] = labels.get(out.summary["label"], 0) + 1
    times = np.array(times)
    return {"candidates": int(times.size), "market_build_s": t_market, "mean_s": float(times.mean()),
            "median_s": float(np.median(times)), "max_s": float(times.max()), "labels": labels}
