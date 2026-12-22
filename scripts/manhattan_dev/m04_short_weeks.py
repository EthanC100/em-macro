"""Finding R13 of docs/manhattan/RECORDER_REVIEW.md, checked: does the forward test keep its error control when test
weeks are ISO calendar weeks with holidays (3 to 5 trading days, weekly scale √days · s_d, as the recorder
computes them) instead of the simulation's five-day blocks?

Exploratory, development worlds only, outside the runner. It imports chat 01's forward-power harness
(``scripts/manhattan_dev/forward_power.py``) and its stress world unchanged (AR(1) +0.2 everywhere, varying volatility,
t(4) shocks: the world that judges validity), and on the same families' daily returns runs two arms:

- ``blocks``: the harness's ``base`` design (3.1 as it stands, five-day blocks);
- ``iso``: the same daily returns dated on a trading calendar with US-style market holidays (New Year, MLK,
  Presidents', Good Friday, Memorial, Juneteenth, Independence, Labor, Thanksgiving, Christmas; observed on the
  nearest weekday), grouped by ISO week. Each week's scale is ``√(days) · s_d`` on its first day, the VR rule looks at
  the 252 days before the week, the guard runs on the weekly Z with ``m = 52``, and e-LOND runs on that weekly clock.

Seeds are the harness's per replication, starting at 100,000 (exploratory numbers).

    python scripts/manhattan_dev/m04_short_weeks.py --reps 20
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from datetime import date, timedelta
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "manhattan_dev"))

import forward_power as FP                          # noqa: E402  (chat 01's harness, unchanged)
from manhattan.sim import million_dryrun as M       # noqa: E402
from manhattan.sim import pipeline_v3               # noqa: E402
from manhattan.stats import elond, eprocess         # noqa: E402

OUT = ROOT / "results" / "manhattan_sim" / "v2" / "m04" / "short_weeks.json"
FIRST_SEED = 100_000


def _easter(y: int) -> date:
    a, b, c = y % 19, y // 100, y % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l_ = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l_) // 451
    month = (h + l_ - 7 * m + 114) // 31
    return date(y, month, (h + l_ - 7 * m + 114) % 31 + 1)


def _nth(y, m, weekday, n):
    d = date(y, m, 1)
    d += timedelta(days=(weekday - d.weekday()) % 7)
    return d + timedelta(weeks=n - 1)


def _last(y, m, weekday):
    d = date(y, m + 1, 1) - timedelta(days=1)
    return d - timedelta(days=(d.weekday() - weekday) % 7)


def _observed(d: date) -> date:
    return d - timedelta(days=1) if d.weekday() == 5 else (d + timedelta(days=1) if d.weekday() == 6 else d)


def holidays(y: int) -> set:
    return {_observed(date(y, 1, 1)), _nth(y, 1, 0, 3), _nth(y, 2, 0, 3), _easter(y) - timedelta(days=2),
            _last(y, 5, 0), _observed(date(y, 6, 19)), _observed(date(y, 7, 4)), _nth(y, 9, 0, 1), _nth(y, 11, 3, 4),
            _observed(date(y, 12, 25))}


def trading_days(n: int, start: date = date(2031, 1, 6)) -> list[date]:
    """``n`` trading days from a Monday, weekends and the holidays above skipped."""
    out, d, hol = [], start, {}
    while len(out) < n:
        if d.year not in hol:
            hol[d.year] = holidays(d.year)
        if d.weekday() < 5 and d not in hol[d.year]:
            out.append(d)
        d += timedelta(days=1)
    return out


def iso_week_starts(days: list[date]) -> np.ndarray:
    """Index of the first trading day of each ISO week."""
    keys = [d.isocalendar()[:2] for d in days]
    return np.array([i for i in range(len(days)) if i == 0 or keys[i] != keys[i - 1]])


def iso_paths(f: M.FamOut, starts: np.ndarray):
    """The ``base`` design on ISO weeks of the forward days: family wealth and guard per week, and each component's
    largest tracking wealth (V5)."""
    P = f.comps
    s_d = eprocess.daily_scale(P, M.SCALE_FLOOR)
    b = M.T_X + M.T_R + starts                                   # week starts on the family's own day axis
    e = np.append(b[1:], M.T_X + M.T_R + M.T_F)
    psum = np.stack([P[:, i:j].sum(axis=1) for i, j in zip(b, e)], axis=1)
    s_w = np.sqrt(e - b)[None, :] * s_d[:, b]
    Z = psum / s_w
    Y = np.maximum(Z, -FP.C)
    z = P / s_d
    vr = np.ones(Z.shape)
    for w, d0 in enumerate(b):
        if d0 >= 252:
            vr[:, w] = [eprocess.variance_ratio(z[k, d0 - 252: d0]) for k in range(P.shape[0])]
    bet = vr <= eprocess.VR_LIMIT
    wc = FP.wealth_mixture(Y, bet, FP.LAM6)
    low = eprocess.guard_lower(Z, m=52)
    lead = np.argmax(wc[:, 1:], axis=0)
    guard = low[lead, np.arange(low.shape[1])] > 0.0
    return wc.mean(axis=0)[1:], guard, wc.max(axis=1)


def run_arm(enrolled, paths):
    n = len(enrolled)
    Wn = len(paths[0][0])
    wealth, guard = np.ones((n, Wn)), np.zeros((n, Wn), dtype=bool)
    v5 = [0, 0, 0]
    for j, (w, g, tm) in enumerate(paths):
        wealth[j], guard[j] = w, g
        if enrolled[j].S == 0:
            v5[0] += tm.size
            v5[1] += int((tm >= 20).sum())
            v5[2] += int((tm >= 100).sum())
    start = np.zeros(n, dtype=int)
    res = elond.run(wealth, guard, start, M.N_F, M.ALPHA_F, gammas=pipeline_v3.equal_split_gammas(start, M.N_F))
    return res["reject_at"], v5


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=20)
    a = ap.parse_args(argv)
    families = M.load_structure()
    Sx = M.planted_sharpe(families)
    days = trading_days(M.T_F)
    starts = iso_week_starts(days)
    lengths = np.diff(np.append(starts, len(days)))
    rows = []
    for r in range(a.reps):
        t0 = time.time()
        timers = {k: 0.0 for k in ("generate", "stage_abc", "robustness", "eprocess", "spa", "forward")}
        fams = [M.run_family(i, f, Sx[i], FIRST_SEED + r, robustness=False, spa=False, timers=timers, keep=True,
                             hetero=True, ar=0.2) for i, f in enumerate(families)]
        enrolled = sorted([f for f in fams if f.enrolled], key=lambda f: f.key)
        S = np.array([f.S for f in enrolled])
        out = {"rep": FIRST_SEED + r, "S": S.tolist()}
        for arm, fn in (("blocks", lambda f: FP.design_paths(f, FP.DESIGNS["base"])),
                        ("iso", lambda f: iso_paths(f, starts))):
            paths = []
            for f in enrolled:
                p = fn(f)
                paths.append((p[0], p[1], p[3]) if arm == "blocks" else p)
            rej, v5 = run_arm(enrolled, paths)
            out[arm] = {"reject_week": rej.tolist(), "v5": v5}
        rows.append(out)
        print(r, round(time.time() - t0, 1), {k: int((np.array(out[k]["reject_week"]) >= 0).sum()) for k in ("blocks", "iso")},
              flush=True)
    summ = {"calendar": {"weeks": int(len(starts)), "days": int(len(days)),
                         "week_lengths": {int(k): int(v) for k, v in zip(*np.unique(lengths, return_counts=True))}}}
    for arm in ("blocks", "iso"):
        S = np.concatenate([r["S"] for r in rows])
        rej = np.concatenate([r[arm]["reject_week"] for r in rows])
        null = S == 0
        den = sum(r[arm]["v5"][0] for r in rows)
        per_rep_fdp = []
        for r in rows:
            s, rj = np.array(r["S"]), np.array(r[arm]["reject_week"])
            hit = rj >= 0
            per_rep_fdp.append(float((hit & (s == 0)).sum() / hit.sum()) if hit.any() else 0.0)
        wk = 5 if arm == "blocks" else len(days) / len(starts)
        summ[arm] = {"null_enrolments": int(null.sum()), "false_rejections": int((rej[null] >= 0).sum()),
                     "fdr_mean_per_rep": float(np.mean(per_rep_fdp)),
                     "v5_reach_20": sum(r[arm]["v5"][1] for r in rows) / max(den, 1),
                     "v5_reach_100": sum(r[arm]["v5"][2] for r in rows) / max(den, 1),
                     "rejections": int((rej >= 0).sum())}
        for s in sorted({x for x in S if x > 0}):
            sel = S == s
            yrs = np.where(rej[sel] >= 0, (rej[sel] + 1) * wk / 252, np.inf)
            summ[arm][f"S{s:g}"] = {"families": int(sel.sum()), "rejected_10y": float(np.isfinite(yrs).mean()),
                                    "median_years": float(np.median(yrs))}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"reps": a.reps, "first_seed": FIRST_SEED, "world": "stress (AR +0.2, hetero, t4)",
                               "summary": summ, "rows": rows}, indent=1, default=float) + "\n", encoding="utf-8")
    print(json.dumps(summ, indent=1, default=float))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
