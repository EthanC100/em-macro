"""Synthetic end-to-end dry run of the staged million screen (MILLION_SCREEN_PREREG_DRAFT, stages (a) to (d)) and the
E-ALL forward test of Protocol v4.0 C2, at the scale of chat 02's catalogue.

**Synthetic data only.** No market data is read. The structure, and nothing else, comes from chat 02's census
(``results/manhattan_sim/million_dryrun/structure.json``: batches 1 to 6, dense grids, ``m02-bind/1``):
259 families, 316 hypotheses, 17,205 variants (= primary executables) and 1,000,080 executables. Every number below
is an assumption of this dry run, stated so it can be argued with:

- one daily instrument return per hypothesis (sd 1%), 2,516 exploration days (2010-2019), 1,260 reserve days and
  2,520 forward days (ten years);
- each variant's signal is an AR(1) in time with the hypothesis's persistence ``φ_h``, and neighbouring grid points
  are correlated ``a_h`` (drawn from 0.90 to 0.995). 8% of variants copy the previous one exactly (a threshold never
  reached); 0.5% never hold a position; 1% miss 8% of their periods;
- no skill anywhere except the planted families, whose hypothesis returns load ``c`` on the hypothesis's average
  signal of the previous day, with ``c = S / √(252 H)`` for a target family Sharpe ratio ``S``;
- costs: one-way rates per unit of notional by domain at multiplier 1 (FX 2 bp, DM rates 1 bp, EM rates 8 bp,
  commodities 5 bp, gold 2 bp); positions scaled to a 10% volatility target.

Stage (d) is computed **as if the families were blind**. For the real catalogue it does not run: every chat 02 family
is adaptive and ``reserve.evaluate_adaptive`` is false (CONSISTENCY_AUDIT F8). Its counts are reported to show what
the candidates would do.

    python -m manhattan.sim.million_dryrun --reps 20 --full-rep        # writes results/manhattan_sim/million_dryrun/
"""
from __future__ import annotations

import argparse
import json
import math
import time
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from scipy.signal import lfilter

from manhattan.stats import elond, eprocess, screening, spa_prewhiten

from manhattan.screen import stages

from . import pipeline_v3

HERE = Path(__file__).resolve().parents[2] / "results" / "manhattan_sim" / "million_dryrun"
STRUCTURE = HERE / "structure.json"

YEAR = 252
T_X, T_R, T_F = 2516, 1260, 2520          # exploration (2010-2019), reserve, forward (ten years)
SIGMA = 0.01
THETA_MIN = 0.25
RHO_MIN = THETA_MIN / math.sqrt(YEAR)     # 0.0157: every hypothesis in the catalogue is daily
ALIAS = 0.98
COST_CAP = 0.10                           # 01-D13: average annual cost above 10% of capital
VOL_TARGET = 0.10
MISSING_MAX = 0.05
MIN_PERIODS = 252
RATE = {"fx_daily": 2e-4, "dm_rates_daily": 1e-4, "em_rates_daily": 8e-4, "commodities_daily": 5e-4,
        "gold_daily": 2e-4}
P_EXACT_ALIAS, P_NEVER, P_MISSING = 0.08, 0.005, 0.01
GRID_CORR = (0.90, 0.995)                 # neighbouring grid points' signal correlation, drawn per hypothesis
N_F = 300
ALPHA_F = 0.05
SCALE_FLOOR = 0.5                         # the simulation's floor; portfolios are scaled to unit sd first
RULES = stages.Rules()                    # the production stages (a)-(c): manhattan/screen/stages.py
KNOWN = np.arange(np.datetime64("2019-12-31", "D") - np.timedelta64(T_X - 1, "D"),
                  np.datetime64("2019-12-31", "D") + np.timedelta64(1, "D"))      # exploration dates, ending at the fence
FIRST_FORWARD_BATCH = ("B1-F02", "B1-F09", "B1-F10", "B1-F12", "B1-F14", "B1-F16", "B1-F17", "B1-F26", "B1-F28",
                       "B1-F31", "B1-F33", "B1-F34", "B1-F37", "B1-F44", "B1-F47")      # 02-D5
PLANTED = ((0.5, 3), (1.0, 3), (2.0, 2))  # (target family Sharpe ratio, number of families)
# robustness bindings of m02-bind/1: costs C2, C5, C10, C20 (bp), sizings EW, VT10, VT5, VT20, lags 1 to 3
B_COSTS, B_SIZES, B_LAGS = (2e-4, 5e-4, 10e-4, 20e-4), ("EW", 0.10, 0.05, 0.20), (1, 2, 3)


def load_structure(path: Path = STRUCTURE) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))["families"]


def planted_sharpe(families: list[dict]) -> np.ndarray:
    """Target family Sharpe ratio per family: 0 except a fixed, evenly spread set (no data involved)."""
    S = np.zeros(len(families))
    n = sum(k for _, k in PLANTED)
    picks = np.linspace(7, len(families) - 8, n).astype(int)
    i = 0
    for s, k in PLANTED:
        for _ in range(k):
            S[picks[i]] = s
            i += 1
    return S


@dataclass
class Hyp:
    x: np.ndarray            # (m, T) gross variant returns at lag 1, NaN where missing
    s: np.ndarray            # (m, T) signals (position before scaling)
    r: np.ndarray            # (T,) instrument return
    rho: np.ndarray          # (m,) exploration correlation of s_{t-1} with r_t
    status: np.ndarray       # (m,) 0 alive, else the stage-(a) reason code
    annual_cost: np.ndarray  # (m,) at multiplier 1 and the 10% target
    domain: str
    bpv: int                 # bindings per variant
    phi: float




def make_hypothesis(rng: np.random.Generator, m: int, domain: str, c: float, T: int, bpv: int,
                    grid_corr: tuple[float, float] = GRID_CORR, hetero: bool = False, ar: float = 0.0) -> Hyp:
    phi = float(rng.uniform(0.9, 0.995) if rng.random() < 0.6 else rng.uniform(0.0, 0.9))
    a = float(rng.uniform(*grid_corr))
    z = lfilter([math.sqrt(1 - phi * phi)], [1.0, -phi], rng.standard_normal((m, T)), axis=1)
    s = np.empty((m, T))
    s[0] = z[0]
    exact = rng.random(m) < P_EXACT_ALIAS
    exact[0] = False
    for v in range(1, m):
        s[v] = s[v - 1] if exact[v] else a * s[v - 1] + math.sqrt(1 - a * a) * z[v]
    never = rng.random(m) < P_NEVER
    s[never] = 0.0
    driver = s.mean(axis=0)
    driver = driver / (driver[:T_X].std() + 1e-12)
    eps = rng.standard_normal(T)
    r = np.empty(T)
    r[0] = SIGMA * eps[0]
    r[1:] = SIGMA * (c * driver[:-1] + math.sqrt(1 - c * c) * eps[1:])
    if hetero:     # research only: slowly varying volatility (log-vol AR(1), about x0.4 to x2.5) and t(4) shocks
        lv = lfilter([math.sqrt(1 - 0.995**2)], [1.0, -0.995], rng.standard_normal(T)) * 0.45
        shock = rng.standard_t(4, T) / math.sqrt(2.0)
        r = np.exp(lv - 0.5 * 0.45**2) * (r - SIGMA * math.sqrt(1 - c * c) * eps + SIGMA * math.sqrt(1 - c * c) * shock)
    x = np.zeros((m, T))
    x[:, 1:] = s[:, :-1] * r[1:]
    if ar:         # research only, as D07a: AR(1) on the strategy returns' noise (the part with no edge), unit variance
        edge = np.zeros_like(x)
        edge[:, 1:] = s[:, :-1] * (SIGMA * c * driver[:-1])
        noise = x - edge
        b = math.sqrt(1 - ar * ar)
        x = edge + lfilter([b], [1.0, -ar], noise, axis=1, zi=noise[:, :1] * (1 - b))[0]
    missing = (rng.random(m) < P_MISSING) & ~never
    for v in np.flatnonzero(missing):
        idx = rng.choice(T_X, size=int(0.08 * T_X), replace=False)
        x[v, idx] = np.nan
    status = np.zeros(m, dtype=np.int8)
    status[never] = 1
    status[missing] = 2
    # exact aliases: bit-identical positions to an earlier variant; the earlier-registered one is kept
    seen: dict[bytes, int] = {}
    for v in range(m):
        if status[v]:
            continue
        key = s[v, :T_X].tobytes()
        if key in seen:
            status[v] = 3
        else:
            seen[key] = v
    sx = s[:, :T_X]
    sd_x = SIGMA * np.maximum(sx.std(axis=1), 1e-12)
    k = VOL_TARGET / math.sqrt(YEAR) / sd_x
    annual_cost = YEAR * k * np.abs(np.diff(sx, axis=1)).mean(axis=1) * RATE[domain]
    status[(status == 0) & (annual_cost > COST_CAP)] = 4
    sm, rm = sx[:, :-1], r[1:T_X]
    sm = sm - sm.mean(axis=1, keepdims=True)
    rc = rm - rm.mean()
    with np.errstate(invalid="ignore", divide="ignore"):
        rho = (sm @ rc) / (np.sqrt((sm * sm).sum(axis=1)) * math.sqrt(rc @ rc))
    rho = np.nan_to_num(rho)
    return Hyp(x=x, s=s, r=r, rho=rho, status=status, annual_cost=annual_cost, domain=domain, bpv=bpv, phi=phi)


def robustness_pass(h: Hyp) -> dict:
    """Every non-primary binding of the hypothesis's variants on the exploration window (stage (a)'s run checks and
    cost cap, for the census; the bindings then take their variant's (b)/(c) outcome). Returns counts."""
    m = h.s.shape[0]
    sx = h.s[:, :T_X]
    sd_s = np.maximum(sx.std(axis=1), 1e-12)
    dpos = np.abs(np.diff(sx, axis=1)).mean(axis=1)
    universes = max(1, h.bpv // 48)
    n = over_cap = 0
    for _u in range(universes):
        for lag in B_LAGS:
            g = np.zeros_like(sx)
            g[:, lag:] = sx[:, :-lag] * h.r[lag:T_X]            # gross return at this lag (a real pass recomputes it)
            vol = np.nanstd(g, axis=1)
            for size in B_SIZES:
                k = (0.63 / sd_s) if size == "EW" else size / math.sqrt(YEAR) / np.maximum(vol, 1e-12)
                turn = YEAR * k * dpos
                for rate in B_COSTS:
                    net = g * k[:, None] - (rate * k * dpos)[:, None]
                    _ = np.nanmean(net, axis=1)               # the net series is formed, as a real pass would
                    over_cap += int((turn * rate > COST_CAP).sum())
                    n += m
    n_primary_like = universes * len(B_LAGS) * len(B_SIZES) * len(B_COSTS) * m
    return {"bindings_computed": n, "over_cost_cap": over_cap, "expected": n_primary_like}


def portfolio(xs: list[np.ndarray]) -> np.ndarray:
    """Components of a family: hypothesis portfolios (mean of surviving primary executables, each scaled to unit
    exploration sd) and the family portfolio (mean of hypotheses), each scaled to unit exploration sd."""
    comps = []
    for X in xs:
        Xs = X / np.maximum(np.nanstd(X[:, :T_X], axis=1, keepdims=True), 1e-12)
        p = np.nan_to_num(Xs).mean(axis=0)
        comps.append(p / max(p[:T_X].std(), 1e-12))
    ph = np.vstack(comps)
    fam = ph.mean(axis=0)
    fam = fam / max(fam[:T_X].std(), 1e-12)
    return np.vstack([ph, fam])


@dataclass
class FamOut:
    key: str
    batch: int
    S: float
    n_variants: int
    n_exec: int
    stage: dict = field(default_factory=dict)
    survivors: int = 0
    enrolled: bool = False
    E_reserve: float = math.nan
    p_spa: float = math.nan
    cum_fwd: np.ndarray | None = None
    Z_fwd: np.ndarray | None = None
    realised_sharpe_fwd: float = math.nan
    comps: np.ndarray | None = None           # kept only with keep=True (forward-power research)
    rho_mean: float = math.nan                 # mean stage-(b) ρ of the family's surviving primary executables


def run_family(i: int, fam: dict, S: float, seed: int, *, robustness: bool, spa: bool, timers: dict,
               grid_corr: tuple[float, float] = GRID_CORR, keep: bool = False, skill_first_only: bool = False,
               hetero: bool = False, ar: float = 0.0, ar_range: tuple[float, float] | None = None) -> FamOut:
    rng = np.random.default_rng([seed, i])
    T = T_X + T_R + T_F
    H = len(fam["hypotheses"])
    c = S / math.sqrt(YEAR * H) if S else 0.0
    out = FamOut(key=fam["key"], batch=fam["batch"], S=S, n_variants=sum(h["variants"] for h in fam["hypotheses"]),
                 n_exec=sum(h["variants"] * h["bindings_per_variant"] for h in fam["hypotheses"]))
    counts = {"a": 0, "b": 0, "c": 0, "a_reasons": {}}
    rob = {"bindings_computed": 0, "over_cost_cap": 0}
    t0 = time.process_time()
    cs = [c] * H
    if skill_first_only and S:                 # research only: the whole edge sits in the first hypothesis
        cs = [S / math.sqrt(YEAR)] + [0.0] * (H - 1)
    ars = [ar] * H
    if ar_range is not None:                   # research only: serial correlation drawn per hypothesis, own stream
        ars = list(np.random.default_rng([seed, i, 7_007]).uniform(*ar_range, H))
    hyps = [make_hypothesis(rng, h["variants"], h["domain"], cs[k], T, h["bindings_per_variant"], grid_corr, hetero,
                            ars[k]) for k, h in enumerate(fam["hypotheses"])]
    timers["generate"] += time.process_time() - t0
    t0 = time.process_time()
    execs, series, where = [], {}, {}
    known = KNOWN[1:]
    for hi, h in enumerate(hyps):
        for v in range(h.s.shape[0]):
            xid = f"{fam['key']}-H{hi}-V{v}"
            sig = h.s[v, : T_X - 1].copy()
            g = h.x[v, 1:T_X]
            sig[np.isnan(g)] = np.nan
            execs.append(stages.Executable(id=xid, family=fam["key"], hypothesis=f"H{hi}", variant=f"H{hi}-V{v}",
                                           registered=len(execs), primary=True, frequency="daily", predicted_sign=1))
            series[xid] = stages.Series(known=known, signal=sig, forward_return=h.r[1:T_X], position=h.s[v, : T_X - 1],
                                        gross_return=g, annual_cost=float(h.annual_cost[v]))
            where[xid] = (hi, v)
    recs = stages.run(execs, series, RULES)
    timers["stage_abc"] += time.process_time() - t0
    for r in recs:
        if r.stage in ("a", "b", "c"):
            counts[r.stage] += 1
        if r.stage == "a":
            counts["a_reasons"][r.reason] = counts["a_reasons"].get(r.reason, 0) + 1
    kept = [where[r.id] for r in recs if r.passed]
    passed_rho = [r.detail["rho"] for r in recs if r.passed]
    out.rho_mean = float(np.mean(passed_rho)) if passed_rho else math.nan
    if robustness:
        t0 = time.process_time()
        for h in hyps:
            rr = robustness_pass(h)
            rob["bindings_computed"] += rr["bindings_computed"]
            rob["over_cost_cap"] += rr["over_cost_cap"]
        timers["robustness"] += time.process_time() - t0
    out.stage = {**counts, "robustness": rob}
    out.survivors = len(kept)
    if not kept:
        return out
    out.enrolled = True
    by_h: dict[int, list[int]] = {}
    for hi, v in kept:
        by_h.setdefault(hi, []).append(v)
    xs = [hyps[hi].x[vs] for hi, vs in sorted(by_h.items())]
    comps = portfolio(xs)
    if keep:
        out.comps = comps
    t0 = time.process_time()
    n_w_r = T_R // eprocess.DAYS
    wi = eprocess.weekly_inputs(comps, T_X, (T_R + T_F) // eprocess.DAYS, SCALE_FLOOR)
    cum = eprocess.cumulative_log(eprocess.log_increments(wi["Y"], wi["bet"]))
    out.E_reserve = float(eprocess.family_wealth(eprocess.wealth_paths(cum[:, :, : n_w_r + 1]))[-1])
    out.cum_fwd = cum[:, :, n_w_r:] - cum[:, :, n_w_r : n_w_r + 1]
    out.Z_fwd = wi["Z"][:, n_w_r:]
    f = comps[-1, T_X + T_R:]
    out.realised_sharpe_fwd = float(f.mean() / f.std() * math.sqrt(YEAR))
    timers["eprocess"] += time.process_time() - t0
    if spa:
        t0 = time.process_time()
        d = np.vstack([np.nan_to_num(x[:, T_X : T_X + T_R]) for x in xs])
        out.p_spa = float(spa_prewhiten.spa_test(d, np.random.default_rng([seed, i, 7])).p_c)
        timers["spa"] += time.process_time() - t0
    return out


def forward(fams: list[FamOut], start_weeks: dict[str, int]) -> dict:
    """E-ALL forward e-LOND over ten years, ``N_F = 300``, equal split within an enrolment week (v4.0 C2)."""
    enrolled = sorted([f for f in fams if f.enrolled], key=lambda f: (start_weeks.get(f.key, 0), f.key))
    W = T_F // eprocess.DAYS
    n = len(enrolled)
    wealth, guard, start = np.ones((n, W)), np.zeros((n, W), dtype=bool), np.zeros(n, dtype=int)
    for j, f in enumerate(enrolled):
        w0 = start_weeks.get(f.key, 0)
        start[j] = w0
        cw = eprocess.wealth_paths(f.cum_fwd[:, :, : W + 1], start=w0)
        wealth[j, w0:] = eprocess.family_wealth(cw)[1:]
        guard[j, w0:] = eprocess.family_guard(cw, f.Z_fwd[:, w0:W])
    g = pipeline_v3.equal_split_gammas(start, N_F)
    res = elond.run(wealth, guard, start, N_F, ALPHA_F, gammas=g)
    years = np.where(res["reject_at"] >= 0, (res["reject_at"] + 1) * eprocess.DAYS / YEAR, np.nan)
    return {"keys": [f.key for f in enrolled], "S": np.array([f.S for f in enrolled]), "years": years,
            "bars": 1.0 / (ALPHA_F * g), "n": n, "gamma_sum": float(g.sum())}


def screen_candidates(fams: list[FamOut], n_s: int) -> dict:
    """Stage (d) as if blind: candidates (i) and (ii) over the catalogue batches in order, ``N_S = n_s``.
    ``n_b`` counts every frozen family; a family with no survivor enters with E = 0 and p = 1."""
    out = {"i": {"rejected": 0, "false": 0}, "ii": {"rejected": 0, "false": 0}, "flag_p01": 0, "flag_false": 0}
    bh, eb = screening.BatchBH(n_s), screening.EbhElond(n_s)
    for b in sorted({f.batch for f in fams}):
        group = [f for f in fams if f.batch == b]
        p = np.array([f.p_spa if f.enrolled and not math.isnan(f.p_spa) else 1.0 for f in group])
        e = np.array([f.E_reserve if f.enrolled else 0.0 for f in group])
        null = np.array([f.S == 0 for f in group])
        di, dii = bh.step(p), eb.step(e)
        out["i"]["rejected"] += int(di.rejected.sum())
        out["i"]["false"] += int((di.rejected & null).sum())
        out["ii"]["rejected"] += int(dii.rejected.sum())
        out["ii"]["false"] += int((dii.rejected & null).sum())
        out["flag_p01"] += int((p <= 0.01).sum())
        out["flag_false"] += int(((p <= 0.01) & null).sum())
    return out


def replication(families: list[dict], seed: int, *, robustness: bool = False, spa: bool = True,
                n_s: int = 8, grid_corr: tuple[float, float] = GRID_CORR) -> dict:
    S = planted_sharpe(families)
    timers = {k: 0.0 for k in ("generate", "stage_abc", "robustness", "eprocess", "spa", "forward")}
    wall = time.time()
    fams = [run_family(i, f, S[i], seed, robustness=robustness, spa=spa, timers=timers, grid_corr=grid_corr)
            for i, f in enumerate(families)]
    t0 = time.process_time()
    fw_one = forward(fams, {})
    staged = {f.key: (0 if f.key in FIRST_FORWARD_BATCH else 26) for f in fams}
    fw_staged = forward(fams, staged)
    timers["forward"] = time.process_time() - t0
    cand = screen_candidates(fams, n_s) if spa else None
    n_exec = sum(f.n_exec for f in fams)
    n_var = sum(f.n_variants for f in fams)
    a = sum(f.stage["a"] for f in fams)
    b = sum(f.stage["b"] for f in fams)
    c = sum(f.stage["c"] for f in fams)
    reasons: dict[str, int] = {}
    for f in fams:
        for k, v in f.stage["a_reasons"].items():
            reasons[k] = reasons.get(k, 0) + v
    surv = sum(f.survivors for f in fams)
    assert a + b + c + surv == n_var               # every primary executable has exactly one terminal record

    def fw_summary(fw):
        out = {"enrolled": fw["n"], "gamma_spent": round(fw["gamma_sum"], 4),
               "bar_min": round(float(fw["bars"].min()), 1) if fw["n"] else None,
               "bar_max": round(float(fw["bars"].max()), 1) if fw["n"] else None,
               "false_rejections_10y": int(np.sum((fw["S"] == 0) & ~np.isnan(fw["years"]))), "planted": {}}
        for s, _ in PLANTED:
            sel = fw["S"] == s
            yrs = fw["years"][sel]
            out["planted"][str(s)] = {"families": int(sel.sum()), "rejected_10y": int(np.sum(~np.isnan(yrs))),
                                      "years": [None if math.isnan(y) else round(float(y), 2) for y in yrs]}
        return out

    rec = {
        "seed": seed, "grid_corr": list(grid_corr), "families": len(fams), "variants": n_var, "executables": n_exec,
        "stage_a": a, "stage_a_reasons": reasons, "stage_b": b, "stage_c": c, "survivors": surv,
        "families_with_survivor": sum(f.enrolled for f in fams),
        "survivors_per_family_median": float(np.median([f.survivors for f in fams])),
        "survivors_per_family_min": int(min(f.survivors for f in fams)),
        "planted_survivors": {f.key: f.survivors for f in fams if f.S},
        "planted_realised_sharpe_fwd": {f.key: round(f.realised_sharpe_fwd, 2) for f in fams if f.S},
        "forward_one_enrolment": fw_summary(fw_one), "forward_staged_15_then_rest": fw_summary(fw_staged),
        "candidates_as_if_blind": cand, "cpu_seconds": {k: round(v, 1) for k, v in timers.items()},
        "wall_seconds": round(time.time() - wall, 1),
    }
    if robustness:
        rb = sum(f.stage["robustness"]["bindings_computed"] for f in fams)
        rec["robustness"] = {"executables_computed": rb,         # every binding, the primary one included
                             "over_cost_cap": sum(f.stage["robustness"]["over_cost_cap"] for f in fams),
                             "equals_census": rb == n_exec}
    return rec


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m manhattan.sim.million_dryrun", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--reps", type=int, default=20, help="replications on primary executables")
    ap.add_argument("--full-rep", action="store_true", help="also one replication with every robustness binding")
    ap.add_argument("--first-seed", type=int, default=20261221)
    ap.add_argument("--out", type=Path, default=HERE / "dryrun.json")
    ap.add_argument("--no-spa", action="store_true")
    ap.add_argument("--grid-corr", default=f"{GRID_CORR[0]},{GRID_CORR[1]}", help="range of neighbouring grid correlation")
    a = ap.parse_args(argv)
    families = load_structure()
    gc = tuple(float(x) for x in a.grid_corr.split(","))
    out = {"note": "synthetic data only; structure from chat 02's census; see the module docstring for every assumption",
           "reps": []}
    if a.full_rep:
        out["full"] = replication(families, a.first_seed - 1, robustness=True, spa=not a.no_spa, grid_corr=gc)
        print(json.dumps({k: out["full"][k] for k in ("survivors", "families_with_survivor", "cpu_seconds", "robustness")}))
    for r in range(a.reps):
        rec = replication(families, a.first_seed + r, spa=not a.no_spa, grid_corr=gc)
        out["reps"].append(rec)
        print(r, rec["survivors"], rec["families_with_survivor"], rec["forward_one_enrolment"]["false_rejections_10y"],
              rec["cpu_seconds"], flush=True)
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    a.out.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
