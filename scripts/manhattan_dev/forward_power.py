"""Forward-power research on the million-screen dry-run harness (docs/manhattan/FORWARD_POWER.md).

Synthetic data only. Each replication draws the whole catalogue once (manhattan.sim.million_dryrun: chat 02's
structure, the production stages (a)-(c), eight planted families at family Sharpe ratios 0.5, 1 and 2), enrols
every family with a surviving primary executable at week 0, and then runs each forward **design** below on the
same families' forward returns: ten years, e-LOND at alpha_F = 0.05 on a weekly clock. It reports per design the
median years to rejection of the planted families, the share rejected within ten years, false rejections among the
no-skill families, and the time to the label once the tail-risk check (Protocol 3.1 section 6.11) is added.

Every design keeps the anytime-valid form: a non-negative wealth process built from predictable bets (each bet is a
function of data before its period), the same guard on the untruncated record, gammas summing to at most 1. The
designs marked "reference" are not proposals: they measure what a constraint costs.

    python scripts/manhattan_dev/forward_power.py --reps 40      # writes results/manhattan_sim/forward_power/
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from manhattan.sim import million_dryrun as M  # noqa: E402
from manhattan.sim import pipeline_v3  # noqa: E402
from manhattan.stats import elond, eprocess, tailrisk  # noqa: E402

OUT = ROOT / "results" / "manhattan_sim" / "forward_power"
YEAR = 252
F0 = M.T_X + M.T_R                       # first forward day
W = M.T_F // 5                           # forward weeks
C = eprocess.C_WEEKLY
LAM6 = eprocess.lambdas()                # 0.15, 0.075, ... 0.0047


def vr_before(z: np.ndarray, first: int, n: int, period: int, window: int) -> np.ndarray:
    """Variance ratio over the ``window`` standardised daily returns before each period (3.1 section 6.7)."""
    out = np.ones((z.shape[0], n))
    starts = first + period * np.arange(n)
    ok = starts >= window
    if not ok.any():
        return out
    win = np.lib.stride_tricks.sliding_window_view(z, window, axis=1)[:, starts[ok] - window, :]
    x = win - win.mean(axis=2, keepdims=True)
    den = np.einsum("kwi,kwi->kw", x, x)
    vr = np.ones(den.shape)
    for j in range(1, 5):
        vr += 2.0 * (1.0 - j / 5.0) * np.einsum("kwi,kwi->kw", x[:, :, j:], x[:, :, :-j]) / np.where(den > 0, den, 1)
    out[:, ok] = np.where(den > 0, vr, 1.0)
    return out


def inputs(P: np.ndarray, period: int, *, fixed_scale: bool = False) -> dict:
    """Standardised forward returns per period of ``period`` days, from day F0 (the 3.1 construction for period 5)."""
    n = M.T_F // period
    last = F0 + period * n
    s_d = eprocess.daily_scale(P, M.SCALE_FLOOR)
    if fixed_scale:                       # one scale per component, fixed at freeze from the days before it
        s_d = np.repeat(np.maximum(P[:, :F0].std(axis=1, keepdims=True), M.SCALE_FLOOR), P.shape[1], axis=1)
    psum = P[:, F0:last].reshape(P.shape[0], n, period).sum(axis=2)
    s_p = math.sqrt(period) * s_d[:, F0:last:period]
    Z = psum / s_p
    vr = vr_before(P / s_d, F0, n, period, 252)
    return {"Z": Z, "Y": np.maximum(Z, -C), "bet": vr <= eprocess.VR_LIMIT}


def wealth_mixture(Y, bet, lams) -> np.ndarray:
    """Equal-weight mixture over fixed fractions: (components, periods + 1)."""
    inc = np.where(bet[:, None, :], np.log1p(np.asarray(lams)[None, :, None] * Y[:, None, :]), 0.0)
    cum = np.concatenate([np.zeros(inc.shape[:2] + (1,)), np.cumsum(inc, axis=2)], axis=2)
    return np.exp(cum).mean(axis=1)


def wealth_plugin(Y, bet, lam_max=0.9 / C, k0=20.0, lam0=0.0) -> np.ndarray:
    """Predictable plug-in fraction (a GRAPA-type bet): before each period, λ = clip(ΣY / (k0 + ΣY²), 0, λ_max)
    over the bet periods so far, starting from λ0. Mixed 50/50 with the 3.1 mixture, so it can never do much worse."""
    k, n = Y.shape
    logw = np.zeros((k, n + 1))
    S = np.zeros(k)
    Q = np.zeros(k)
    for t in range(n):
        lam = np.clip((S + k0 * lam0) / (k0 + Q), 0.0, lam_max)
        inc = np.where(bet[:, t], np.log1p(lam * Y[:, t]), 0.0)
        logw[:, t + 1] = logw[:, t] + inc
        S += np.where(bet[:, t], Y[:, t], 0.0)
        Q += np.where(bet[:, t], Y[:, t] ** 2, 0.0)
    return 0.5 * np.exp(logw) + 0.5 * wealth_mixture(Y, bet, LAM6)


def to_weeks(wealth: np.ndarray, guard: np.ndarray, period: int):
    """Sample a per-period path at week ends (checking less often keeps validity)."""
    if period == 5:
        return wealth[:, 1:], guard
    per_week = 5 // period
    idx = np.arange(1, W + 1) * per_week
    return wealth[:, idx], guard[idx - 1]


DESIGNS = {
    "base": dict(desc="3.1 as it stands: weekly, six-fraction mixture (0.15 down to 0.005), VR rule, guard, components = hypotheses + family"),
    "lam_top3": dict(desc="(a) mixture of the three largest fractions only (0.15, 0.075, 0.0375)", lams=LAM6[:3]),
    "lam_top1": dict(desc="(a) the single largest fraction 0.15 (GROW for weekly Sharpe ratios of 0.15 or more)", lams=LAM6[:1]),
    "plugin": dict(desc="(a) predictable plug-in fraction, mixed 50/50 with the 3.1 mixture", plugin=True),
    "rho_prior": dict(desc="(a) fractions centred on the stage-(b) estimate fixed at freeze: {λ̂/2, λ̂, 2λ̂}, λ̂ = √5·ρ̄ (capped at 0.15)", rho_prior=True),
    "daily": dict(desc="(b) daily periods, the 3.1 mixture, guard over 252 days", period=1),
    "daily_top3": dict(desc="(a)+(b) daily periods, mixture of the three largest fractions", period=1, lams=LAM6[:3]),
    "daily_plugin": dict(desc="(b) daily periods with the plug-in fraction", period=1, plugin=True),
    "fixed_scale": dict(desc="(b) weekly, scale fixed at freeze instead of the EWMA", fixed_scale=True),
    "family_only": dict(desc="(c) one component: the family portfolio only", comps="family"),
    "invcorr": dict(desc="(c) family portfolio with inverse-covariance hypothesis weights fixed at freeze; components = hypotheses + that portfolio", comps="invcorr"),
    "hyps_only": dict(desc="(c) components = the hypothesis portfolios only (no family portfolio)", comps="hyps"),
    "nf200": dict(desc="(d) N_F = 200, fixed in advance", N_F=200),
    "nf_n": dict(desc="(d) reference: N_F = the number enrolled (not allowed: chosen after stage (b))", N_F="n"),
    "id_order": dict(desc="(d) reference: 3.1's order by family id, no equal split", id_order=True),
    "no_guard": dict(desc="reference only, NOT valid: the guard switched off, to show what it costs", no_guard=True),
}


def components(f: M.FamOut, how: str | None) -> np.ndarray:
    P = f.comps
    if how == "family":
        return P[-1:]
    if how == "hyps":
        return P[:-1]
    if how == "invcorr" and P.shape[0] > 2:
        H = P[:-1]
        S = np.cov(H[:, : M.T_X])
        w = np.linalg.solve(S + 1e-6 * np.eye(len(S)), np.ones(len(S)))
        w = np.clip(w, 0, None)
        w = w / w.sum() if w.sum() > 0 else np.full(len(S), 1 / len(S))
        p = w @ H
        p = p / max(p[: M.T_X].std(), 1e-12)
        return np.vstack([H, p])
    return P


def design_paths(f: M.FamOut, d: dict):
    period = d.get("period", 5)
    P = components(f, d.get("comps"))
    inp = inputs(P, period, fixed_scale=d.get("fixed_scale", False))
    Y, Z, bet = inp["Y"], inp["Z"], inp["bet"]
    if d.get("plugin"):
        wc = wealth_plugin(Y, bet)
    elif d.get("rho_prior"):
        lam = float(np.clip(math.sqrt(5) * max(f.rho_mean, 0.0), 0.005, 0.15))
        lams = np.clip([lam / 2, lam, 2 * lam], 0.0, 0.9 / C)
        if period == 1:
            lams = lams / math.sqrt(5)
        wc = wealth_mixture(Y, bet, lams)
    else:
        wc = wealth_mixture(Y, bet, d.get("lams", LAM6))
    m = 52 if period == 5 else 252
    low = eprocess.guard_lower(Z, m=m)
    lead = np.argmax(wc[:, 1:], axis=0)
    guard = low[lead, np.arange(low.shape[1])] > 0.0
    if d.get("no_guard"):
        guard = np.ones_like(guard)
    track_max = wc.max(axis=1)                  # each component's largest tracking wealth (V5 reads it for nulls)
    fam_w = wc.mean(axis=0)[None, :]
    w_week, g_week = to_weeks(fam_w, guard, period)
    # tail record of the leading component on the weekly clock (3.1 section 6.11), with L = the floor 12
    week_inp = inputs(P, 5, fixed_scale=d.get("fixed_scale", False))
    return w_week[0], g_week, week_inp, track_max


def label_week(week_inp: dict, reject: int) -> int:
    """First week at or after the rejection where the leading component's tail-risk check holds (−1 if never)."""
    Y, Z = week_inp["Y"], week_inp["Z"]
    cy, cz = np.cumsum(Y, axis=1), np.cumsum(Z, axis=1)
    ntr = np.cumsum(Y > Z, axis=1)
    worst = np.maximum.accumulate(np.maximum(-Z, 0), axis=1)
    L = np.maximum(tailrisk.STRESS_FLOOR, worst)
    ok = (cy - tailrisk.poisson_upper(ntr) * (L - C) > 0) & (cz > 0)
    lead = np.argmax(cy, axis=0)
    okl = ok[lead, np.arange(ok.shape[1])]
    hit = np.flatnonzero(okl[reject:])
    return int(reject + hit[0]) if hit.size else -1


def run_designs(fams: list[M.FamOut], names) -> dict:
    enrolled = sorted([f for f in fams if f.enrolled], key=lambda f: f.key)
    n = len(enrolled)
    out = {}
    for name in names:
        d = DESIGNS[name]
        wealth = np.ones((n, W))
        guard = np.zeros((n, W), dtype=bool)
        weeks, v5 = [], [0, 0, 0]
        for j, f in enumerate(enrolled):
            w, g, wi, tm = design_paths(f, d)
            wealth[j], guard[j] = w, g
            weeks.append(wi)
            if f.S == 0:
                v5[0] += tm.size
                v5[1] += int((tm >= 20).sum())
                v5[2] += int((tm >= 100).sum())
        NF = d.get("N_F", M.N_F)
        NF = n if NF == "n" else NF
        start = np.zeros(n, dtype=int)
        g = None if d.get("id_order") else pipeline_v3.equal_split_gammas(start, NF)
        res = elond.run(wealth, guard, start, NF, M.ALPHA_F, gammas=g)
        rej = res["reject_at"]
        lab = np.array([label_week(weeks[j], rej[j]) if rej[j] >= 0 else -1 for j in range(n)])
        S = np.array([f.S for f in enrolled])
        out[name] = {"S": S.tolist(), "reject_week": rej.tolist(), "label_week": lab.tolist(), "n": n, "v5": v5}
    return out


def summarise(all_reps: list[dict], names) -> dict:
    summ = {}
    for name in names:
        rows = {"desc": DESIGNS[name]["desc"]}
        S = np.concatenate([np.array(r[name]["S"]) for r in all_reps])
        rej = np.concatenate([np.array(r[name]["reject_week"]) for r in all_reps])
        lab = np.concatenate([np.array(r[name]["label_week"]) for r in all_reps])
        null = S == 0
        rows["null_enrolments"] = int(null.sum())
        rows["false_rejections"] = int((rej[null] >= 0).sum())
        rows["false_rejection_rate"] = float((rej[null] >= 0).mean())
        if "v5" in all_reps[0][name]:
            den = sum(r[name]["v5"][0] for r in all_reps)
            rows["v5_null_components_reaching_20"] = sum(r[name]["v5"][1] for r in all_reps) / max(den, 1)
            rows["v5_null_components_reaching_100"] = sum(r[name]["v5"][2] for r in all_reps) / max(den, 1)
        nrej = sum(int((np.array(r[name]["reject_week"]) >= 0).sum()) for r in all_reps)
        rows["fdr_pooled"] = rows["false_rejections"] / max(nrej, 1)
        for s in sorted({x for x in S if x > 0}):
            sel = S == s
            yrs = np.where(rej[sel] >= 0, (rej[sel] + 1) * 5 / YEAR, np.inf)
            lyr = np.where(lab[sel] >= 0, (lab[sel] + 1) * 5 / YEAR, np.inf)
            rows[f"S{s:g}"] = {"families": int(sel.sum()), "rejected_10y": float(np.isfinite(yrs).mean()),
                               "median_years": float(np.median(yrs)),          # inf when fewer than half are rejected
                               "median_years_label": float(np.median(lyr)),
                               "labelled_10y": float(np.isfinite(lyr).mean())}
        summ[name] = rows
    return summ


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--reps", type=int, default=40)
    ap.add_argument("--first-seed", type=int, default=20261222)
    ap.add_argument("--designs", default=",".join(DESIGNS))
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--experiment", choices=["main", "stress", "pf", "iid", "hetero"], default="main",
                    help="the defaults since 2026-12-21, so no design is judged without serial correlation and "
                         "heteroskedasticity: main = strategy-return noise AR(1) drawn per hypothesis from -0.1 to 0.2, "
                         "varying volatility and t(4) shocks (ranks power); stress = AR(1) +0.2 everywhere, as D07a, "
                         "with the same volatility (judges validity: V5 and false rejections). pf: the main world with "
                         "planted families of 2+ hypotheses. iid and hetero: the earlier worlds, for reference only")
    a = ap.parse_args(argv)
    names = [x for x in a.designs.split(",") if x]
    families = M.load_structure()
    Sx = M.planted_sharpe(families)
    first_only = np.zeros(len(families), dtype=bool)
    if a.experiment == "pf":                  # 12 planted families with two or more hypotheses
        multi = [i for i, f in enumerate(families) if len(f["hypotheses"]) >= 2]
        pick = [multi[j] for j in np.linspace(0, len(multi) - 1, 12).astype(int)]
        Sx = np.zeros(len(families))
        for j, i in enumerate(pick):
            Sx[i] = 2.0 if j < 6 else 1.0
            first_only[i] = j % 2 == 1
    reps = []
    a.out.mkdir(parents=True, exist_ok=True)
    for r in range(a.reps):
        t0 = time.time()
        timers = {k: 0.0 for k in ("generate", "stage_abc", "robustness", "eprocess", "spa", "forward")}
        fams = [M.run_family(i, f, Sx[i], a.first_seed + r, robustness=False, spa=False, timers=timers, keep=True,
                             skill_first_only=bool(first_only[i]),
                             hetero=a.experiment in ("main", "stress", "pf", "hetero"),
                             ar=0.2 if a.experiment == "stress" else 0.0,
                             ar_range=(-0.1, 0.2) if a.experiment in ("main", "pf") else None)
                for i, f in enumerate(families)]
        res = run_designs(fams, names)
        if a.experiment == "pf":              # label the edge's placement in S: 2.0 all, 2.01 first only, etc.
            enrolled = sorted([f for f in fams if f.enrolled], key=lambda f: f.key)
            tag = {f.key: bool(first_only[i]) for i, f in enumerate(fams)}
            for name in res:
                res[name]["S"] = [s + (0.01 if s and tag[f.key] else 0.0) for s, f in zip(res[name]["S"], enrolled)]
        reps.append(res)
        summ = summarise(reps, names)
        (a.out / f"forward_power_{a.experiment}.json").write_text(json.dumps({"reps": len(reps), "summary": summ}, indent=1,
                                                             default=float) + "\n", encoding="utf-8")
        print(r, round(time.time() - t0, 1), {k: (v["false_rejections"], v.get("S2", {}).get("median_years")) for k, v in summ.items()},
              flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
