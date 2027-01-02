"""Report only: how ``VT10`` sizing behaves on a mostly-flat window strategy. Nothing is changed by this module.

    python -m manhattan.ops.vt10_windows

``VT10`` (``compiler.SIZING``, ``engine.backtest``) multiplies each decision's targets by ``0.10 / vol``, capped at
4, where ``vol`` is the annualised EWMA standard deviation (half-life 60 sessions) of the unscaled strategy's own
daily returns **over every day since its first position, flat days included**; with fewer than 60 such days the
scale is 0 (burn-in). A window strategy is flat most days, and a flat day counts as a return of zero, so the
estimate is roughly ``held volatility x sqrt(share of days held)``.

This module measures the scale on **synthetic** prices only (independent random walks with a chosen volatility and
no drift) for the ``scheduled_window`` kind at month end, and reports nothing but the scale: how large it is, how
often it is 0 (burn-in) and how often it is at the cap, by window length, by instrument volatility and by the
number of instruments. It reports no return, Sharpe ratio, drawdown or any other performance figure, and holds none.
"""
from __future__ import annotations

from datetime import date

import numpy as np

from manhattan import roles
from manhattan import spec as S
from manhattan.engine import backtest
from manhattan.engine.pit import PitStore, Reader

from . import compiler as CP
from . import timing as TM

START, END = date(2010, 1, 4), date(2017, 12, 29)
UNIVERSE = "U_FX_H10"
WINDOWS = ((0, 0), (1, 1), (3, 2))          # (entry_sessions, exit_offset): 1, 3 and 6 held sessions a month
VOLS = (0.05, 0.10, 0.20)                   # annualised volatility of each synthetic instrument
SCOPES = ("MXN", "all")


def synthetic_store(annual_vol: float, seed: int = 0) -> PitStore:
    """Independent driftless random walks on the universe's sessions. Synthetic: never a market."""
    cal = TM.calendar(CP.UNIVERSES[UNIVERSE].calendar)
    days = cal.sessions(START, END)
    st = PitStore(synthetic=True)
    for k, (_, series) in enumerate(CP.UNIVERSES[UNIVERSE].instruments):
        steps = np.random.default_rng([seed, k]).normal(0.0, annual_vol / np.sqrt(backtest.YEAR), len(days))
        st.add(series, days, np.exp(np.cumsum(steps - steps.mean())), lag_days=0)
    return st


def _executable(entry: int, exit_: int, scope: str, sizing: str) -> CP.Executable:
    f = S.family(mechanism="SYNTHETIC sizing diagnostic; not a research hypothesis", mechanism_class="other", sign="+",
                 counterparty="synthetic", kill_condition="synthetic", tail_exposure="none declared")
    sources = [{"name": s, "publication_lag_days": 1, "frequency": "daily", "period_label": "observation_date",
                "availability": {"kind": "daily_lag", "reference": "synthetic fixture only",
                                 "day_mapping": "fixture calendar day"}} for s in CP.UNIVERSES[UNIVERSE].sources]
    h = S.hypothesis(f, domain="fx_daily", data_sources=sources,
                     signal={"kind": "scheduled_window", "anchor": "month_end_last_session", "instruments": scope,
                             "exit_offset": exit_, "description": "sizing diagnostic"},
                     frequency="D", grid={"entry_sessions": [entry]},
                     primary_binding={"universe_id": UNIVERSE, "cost_model_id": "C0", "sizing_id": sizing},
                     timing={"calendar": "us_fed_fx", "horizon_sessions": entry + exit_ + 1,
                             "execution_lag": {"minutes": 0, "sessions": 0}, "data_cutoff": "2009-12-31"})
    return next(CP.iter_executables(f, h, "0" * 40))


def scale_row(entry: int, exit_: int, scope: str, annual_vol: float, seed: int = 0) -> dict:
    """The volatility-target scale of one configuration: counts and scale values only."""
    x = _executable(entry, exit_, scope, "VT10")
    fence = roles.Fence(exploration_end=END, reserve={})        # the synthetic store ends there; nothing else is read
    w = Reader(synthetic_store(annual_vol, seed), caller="session", domain="fx_daily", fence=fence).window(START, END)
    strategy = x.strategy()
    names = tuple(i.name for i in strategy.instruments)
    res = backtest.run(w, strategy)
    # a decision carries a position when the unscaled signal is not flat (asked of the signal itself)
    raw = {j: any(v != 0 for v in strategy.signal(backtest.View(w, res.dates, j, names)).values()) for j in res.scale}
    scales = np.array([res.scale[j] for j in sorted(res.scale) if raw[j]])
    live = scales[scales > 0]
    cap = strategy.max_scale
    return {"instruments": scope, "held_sessions_per_month": entry + exit_ + 1, "instrument_vol": annual_vol,
            "share_of_decisions_with_a_position": round(float(np.mean(list(raw.values()))), 3),
            "position_decisions": int(scales.size), "burn_in_decisions_at_scale_0": int((scales == 0).sum()),
            "share_at_cap_after_burn_in": round(float((live == cap).mean()), 3) if live.size else None,
            "median_scale_after_burn_in": round(float(np.median(live)), 2) if live.size else None,
            "min_scale_after_burn_in": round(float(live.min()), 2) if live.size else None,
            "cap": cap, "vol_target": strategy.vol_target}


def report(seed: int = 0) -> list[dict]:
    return [scale_row(e, x, scope, vol, seed) for scope in SCOPES for e, x in WINDOWS for vol in VOLS]


def cap_threshold(held_share: float, cap: float = 4.0, target: float = 0.10) -> float:
    """The held-day volatility below which the cap binds on average: the estimate is about ``held vol x
    sqrt(held share)``, and the scale reaches the cap when the estimate is under ``target / cap``."""
    return target / cap / float(np.sqrt(held_share))


def markdown(rows: list[dict]) -> str:
    head = ("| instruments | held sessions a month | instrument vol | decisions with a position | burn-in (scale 0) | "
            "at the cap of 4 | median scale | lowest scale |\n|---|---|---|---|---|---|---|---|\n")
    return head + "\n".join(
        f"| {r['instruments']} | {r['held_sessions_per_month']} | {r['instrument_vol']:.0%} | "
        f"{r['position_decisions']} | {r['burn_in_decisions_at_scale_0']} | {r['share_at_cap_after_burn_in']:.0%} | "
        f"{r['median_scale_after_burn_in']:.2f} | {r['min_scale_after_burn_in']:.2f} |" for r in rows) + "\n"


if __name__ == "__main__":
    print(markdown(report()))
