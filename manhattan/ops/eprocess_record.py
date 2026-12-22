"""What the forward recorder stores for the weekly e-process (Protocol v3.1 sections 2.2-2.4 and 6, chat 01's
``manhattan.stats.eprocess`` / ``elond``), and how it is computed without the freeze role seeing outcomes.

Four record kinds, each a JSON-ready payload for the ops ledger (``ops.store``):

1. ``eprocess_freeze``, once per batch. **Public part:**
   - each enrolled family's id, the enrolment time and its γ position ``(j_first, n, r)``. The batch takes the
     global positions ``j_first .. j_first + n − 1`` of ``γ(j; N_F)``, ``N_F = 300`` (fixed, never refitted). Each
     family gets the batch total split equally (R7): ``γ_i = Σ γ(j) / n``;
   - ``P_f``: each family's surviving primary executables (XB- id and hypothesis) and their weights
     ``1 / (m_h · H_f)``;
   - hashes and counts of the start-up history.

   **Sealed part:** the start-up history itself. That is each executable's daily net returns before the freeze
   (at least 252 days, section 2.4 and 6.7) and the core factors' daily returns over the hedge window (756 days,
   at least 252; section 2.2). Those days are after the exploration fence, so they are never read in the clear.
2. ``eprocess_day``, every trading day: the daily observation already holds the net return after costs (sealed),
   the value date, ``eligible``, ``reconstructed`` and ``evidential_weight``. ``ops.forward`` adds
   ``pit_available``, the latest first-seen day of the session's inputs. This record adds the day's core factor
   returns (sealed: they are licensed market data, and with ``P_f`` they would let the hedge be undone).
3. ``eprocess_week``, per family per week (sealed). For each component (one per hypothesis, plus the family
   portfolio):
   - the hedged daily ``P_d`` and the EWMA state (the two running sums);
   - ``P_w``, ``s_w``, ``Z_w``, ``Y_w = max(Z_w, −6)``;
   - the bet decision (``VR̂`` over the prior 252 standardised daily returns) and the six log-wealths;
   - the guard state (``t``, ``ΣZ``, ``ΣZ²``, the variance at ``m = 52``) and the tail state (``ΣY``, ``ΣZ``,
     ``N_trunc``, the worst week).

   Each component carries ``input_sha256``, a hash chain over its input days.
4. ``eprocess_elond``, per week (sealed): every family's wealth and guard, the running ``R``, and every rejection
   with its week. **Public part:** the week and the hashes of the sealed payloads, never a count of rejections.

**How it runs without anyone seeing outcomes.**
- The nightly runner already computes each executable's daily net return in the clear, in memory, from the
  first-seen captures and the frozen executables, before it seals the observation.
- The weekly step runs in the same job: it recomputes every component's daily series from the captures (first-seen
  values only, so a revision never rewrites the process; section 6.6), hedges them, and evaluates the weeks that
  are due (7 days after the week ends).
- It writes only sealed payloads, plus their hashes and the week. Nothing is printed.
- The runner holds only the custodian's public key, so it never needs to open an earlier record. The process is a
  deterministic function of the captures, and it runs on schedule whatever the custody route (custodian,
  time-lock or hybrid).
- At evaluation the custodian opens the records. :func:`verify_weeks` recomputes every snapshot from the opened
  daily values and checks the hash chain and the e-LOND path.

The separation is procedural in one respect: whoever can read the captures and run the frozen executables could
recompute the returns. The ledger itself never holds an outcome in the clear.
"""
from __future__ import annotations

import hashlib
import json
import math
from datetime import date

import numpy as np

from manhattan.stats import eprocess as EP
from manhattan.stats.schedule import gamma
from manhattan.stats.screening import elond_levels

N_F = 300
ALPHA_F = 0.05
L_BETA, L_BETA_MIN, STARTUP_DAYS = 756, 252, 252
TARGET_ANN = 0.10                     # the volatility target every primary executable is sized to (E7)


def _h(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def sealed_payload(vals: dict, label: str) -> dict:
    """``{"sealed": ...}`` (open with ``seal.open_values``) when sealing is on, else ``{"values": vals}`` (tests and
    unsealed rehearsals only: ``MANHATTAN_REQUIRE_SEAL`` refuses the forward run unsealed)."""
    from . import seal
    return seal.seal_values(vals, label) if seal.active() else {"values": vals}


# ------------------------------------------------------------------------------------------------- 1. the freeze

def gamma_positions(prior_enrolled: int, n: int, N: int = N_F) -> list[dict]:
    """The batch's positions ``j_first..j_first+n−1`` and each family's equal share of their γ total (R7)."""
    if n < 1:
        raise ValueError("a batch enrols at least one family")
    j0 = prior_enrolled + 1
    total = float(np.sum(gamma(np.arange(j0, j0 + n), N)))
    return [{"j_first": j0, "n": n, "r": r + 1, "gamma": total / n} for r in range(n)]


def freeze_record(batch: str, enrolment_time: str, families: list[dict], prior_enrolled: int, startup: dict,
                  factors: dict) -> dict:
    """``families``: [{"family", "members": [{"executable", "hypothesis"}]}] (the surviving primary executables);
    ``startup``: {executable: {"dates": [...], "net": [...]}} (at least 252 days before the freeze);
    ``factors``: {"dates": [...], "returns": {factor: [...]}} over the hedge window (at least 252, up to 756 days).
    Families are numbered in id order within the batch (ties broken by family id, section 6.8)."""
    fams = sorted(families, key=lambda f: f["family"])
    pos = gamma_positions(prior_enrolled, len(fams))
    pub = []
    for f, p in zip(fams, pos):
        if not f["members"]:
            raise ValueError(f"{f['family']}: an enrolled family has at least one surviving primary executable")
        hyps = sorted({m["hypothesis"] for m in f["members"]})
        m_h = {h: sum(1 for m in f["members"] if m["hypothesis"] == h) for h in hyps}
        members = [{"executable": m["executable"], "hypothesis": m["hypothesis"],
                    "weight": 1.0 / (m_h[m["hypothesis"]] * len(hyps))}
                   for m in sorted(f["members"], key=lambda m: m["executable"])]
        short = {m["executable"] for m in members if startup_recorded(startup.get(m["executable"])) < STARTUP_DAYS}
        burn = {h: any(m["executable"] in short for m in members if m["hypothesis"] == h) for h in hyps}
        burn["portfolio"] = any(burn.values())
        pub.append({"family": f["family"], "enrolment_time": enrolment_time, "gamma_position": p,
                    "hypotheses": hyps, "members": members, "burn_in": burn})
    nf = len(factors.get("dates", []))
    if factors.get("returns") and not L_BETA_MIN <= nf <= L_BETA:
        raise ValueError(f"the hedge window holds {L_BETA_MIN}-{L_BETA} days of factor returns, not {nf}")
    private = {"startup": startup, "factors": factors}
    return {"batch": batch, "N_F": N_F, "families": pub,
            "startup_sha256": {x: _h(v) for x, v in sorted(startup.items())},
            "factors_sha256": _h(factors),
            "startup_days": {x: startup_recorded(v) for x, v in sorted(startup.items())},
            "startup_reconstructed_days": {x: int(sum(bool(r) for r in v.get("reconstructed", [])))
                                           for x, v in sorted(startup.items())},
            "hedge_window_days": nf, **sealed_payload(private, f"eprocess_freeze|{batch}")}


def startup_recorded(s: dict | None) -> int:
    """Recorded (non-missing) start-up days of one executable."""
    if not s:
        return 0
    return int(np.isfinite(np.asarray(s["net"], dtype=float)).sum())


def day_record(day: str, factor_returns: dict) -> dict:
    """The day's core factor returns (sealed); the executables' own values are in their observations."""
    return {"date": day, "factors_sha256": _h(factor_returns),
            **sealed_payload({"factors": factor_returns}, f"eprocess_day|{day}")}


# ------------------------------------------------------------------------------------- 3. hedge, scale and weeks

def hedged(r: np.ndarray, C: np.ndarray | None, cost: np.ndarray | None = None) -> np.ndarray:
    """Section 2.2: ``X_t = r_t − β'_{t−1} C_t − Σ_k |β_{k,t−1} − β_{k,t−2}| cost_k``, ridge β on the previous
    ``min(t, 756)`` days (at least 252; β = 0 before) with an intercept and ``κ = 0.1 trace(C'C)/K``. ``r`` is
    ``(days,)`` and ``C`` ``(days, K)`` over the start-up and forward days together. With no factors, ``X = r``."""
    r = np.asarray(r, dtype=float)
    if C is None or np.size(C) == 0:
        return r.copy()
    C = np.asarray(C, dtype=float)
    n, K = C.shape
    cost = np.zeros(K) if cost is None else np.asarray(cost, dtype=float)
    beta = np.zeros((n + 1, K))
    ok = np.isfinite(r) & np.isfinite(C).all(axis=1)            # recorded days only enter the regression
    for t in range(n):
        lo = max(0, t - L_BETA)
        if ok[lo:t].sum() >= L_BETA_MIN:
            Cw, rw = C[lo:t][ok[lo:t]], r[lo:t][ok[lo:t]]
            kappa = 0.1 * float(np.trace(Cw.T @ Cw)) / K
            Cc, rc = Cw - Cw.mean(axis=0), rw - rw.mean()
            beta[t + 1] = np.linalg.solve(Cc.T @ Cc + kappa * np.eye(K), Cc.T @ rc)
    X = r - np.einsum("tk,tk->t", beta[1:], C)
    X -= np.abs(beta[1:] - beta[:-1]) @ cost
    return X


def weeks_of(days: list[str]) -> list[list[int]]:
    """Calendar weeks (ISO): the day indices of each week, in order."""
    out, key = [], None
    for i, d in enumerate(days):
        k = date.fromisoformat(d).isocalendar()[:2]
        if k != key:
            out.append([])
            key = k
        out[-1].append(i)
    return out


def component_weeks(days: list[str], P: np.ndarray, first_week: int, c: float = EP.C_WEEKLY,
                    target_ann: float = TARGET_ANN, burn_in: bool = False) -> list[dict]:
    """Every test week of one component from week index ``first_week`` (the first week after enrolment): the
    section 6.1-6.4 quantities and the guard and tail states, each with the hash chain of its input days.

    - **Start-up days** (before ``first_week``) feed only the start-up state: the EWMA scale, the VR window and
      the hedge. They never enter wealth, the guard, the tail record or any statistic (v4.0 C9, option A).
    - **Missing days** (NaN: no capture) are not returns. The EWMA runs over recorded days only. A week with no
      recorded day stays open and joins the next recorded week, with scale ``s·√(weeks)`` (section 6.6).
    - **VR fail-closed**: a week whose VR window (the 252 trading days before it) holds fewer than 252 recorded
      standardised days places no bet. ``stats.eprocess`` would return VR = 1 there.
    - **Burn-in fallback** (``burn_in``: a member had fewer than 252 recorded start-up days): weeks starting within
      the first 252 forward trading days place no bet and enter no statistic (section 2.2)."""
    P = np.asarray(P, dtype=float)
    rec = np.isfinite(P)
    floor = 0.5 * target_ann / math.sqrt(252.0)
    k_before = np.concatenate([[0], np.cumsum(rec)])                 # recorded days before day d
    s_rec = EP.daily_scale(np.append(P[rec], 0.0), floor)            # s_rec[k]: from the first k recorded days
    s_d = s_rec[k_before[:-1]]
    z_d = P / s_d
    a = 0.5 ** (1.0 / EP.HALF_LIFE)
    lam = EP.lambdas(c)
    wk = weeks_of(days)
    first_fwd = wk[first_week][0] if first_week < len(wk) else len(days)
    chain = hashlib.sha256(b"eprocess").hexdigest()
    logw = np.zeros(lam.size)
    Zs, out = [], []
    sumY = sumZ = 0.0
    ntrunc, worst = 0, math.inf
    var_m = None
    pending = 0                                                       # open weeks waiting for a recorded day
    P_rec = P[rec]
    for w, idx in enumerate(wk):
        chain = hashlib.sha256((chain + json.dumps([[days[i], None if not rec[i] else round(float(P[i]), 12)]
                                                    for i in idx])).encode()).hexdigest()
        if w < first_week:
            continue
        d0 = idx[0]
        k0 = int(k_before[d0])
        n_rec = int(rec[idx].sum())
        base = {"week": w, "first_day": days[idx[0]], "last_day": days[idx[-1]], "input_sha256": chain,
                "P_d": [None if not rec[i] else round(float(P[i]), 12) for i in idx], "recorded_days": n_rec}
        if n_rec == 0:
            pending += 1
            out.append({**base, "open": True, "bet": False, "log_wealth": [float(x) for x in logw],
                        "wealth": float(np.exp(logw).mean())})
            continue
        weeks_spanned = 1 + pending
        pending = 0
        u = np.arange(k0)
        num = float(np.sum(a ** (k0 - 1 - u) * P_rec[:k0] ** 2))        # the EWMA's two running sums
        den = float(np.sum(a ** (k0 - 1 - u)))
        s_w = math.sqrt(len(idx)) * float(s_d[d0]) * math.sqrt(weeks_spanned)
        P_w = float(np.nansum(P[idx]))
        Z = P_w / s_w
        Y = max(Z, -c)
        win = z_d[d0 - EP.VR_WINDOW: d0] if d0 >= EP.VR_WINDOW else np.array([])
        full = win.size == EP.VR_WINDOW and bool(np.isfinite(win).all())
        vr = EP.variance_ratio(win) if full else None
        in_burn = burn_in and d0 < first_fwd + STARTUP_DAYS
        bet = bool(full and vr <= EP.VR_LIMIT and not in_burn)
        if bet:
            logw += np.log1p(lam * Y)
        snap = {**base, "open": False, "weeks_spanned": weeks_spanned, "ewma": {"num": num, "den": den},
                "P_w": P_w, "s_w": s_w, "Z_w": Z, "Y_w": Y, "vr": vr,
                "vr_window_recorded": int(np.isfinite(win).sum()), "burn_in": bool(in_burn), "bet": bet,
                "log_wealth": [float(x) for x in logw], "wealth": float(np.exp(logw).mean())}
        if not in_burn:                                                # burn-in weeks enter no statistic
            Zs.append(Z)
            sumY, sumZ = sumY + Y, sumZ + Z
            ntrunc += int(Y > Z)
            worst = min(worst, Z)
        t = len(Zs)
        sumZ2 = float(np.sum(np.square(Zs))) if Zs else 0.0
        if t == EP.GUARD_M and var_m is None:
            var_m = sumZ2 / t - (sumZ / t) ** 2
        low = float(EP.guard_lower(np.array([Zs]))[0, -1]) if Zs else -math.inf
        low = low if math.isfinite(low) else None                       # before 52 weeks: the guard cannot hold
        snap.update({"guard": {"t": t, "sum_Z": sumZ, "sum_Z2": sumZ2, "var_m": var_m, "low": low},
                     "tail": {"sum_Y": sumY, "sum_Z": sumZ, "N_trunc": ntrunc,
                              "worst_week": worst if math.isfinite(worst) else None}})
        out.append(snap)
    return out


def family_components(days: list[str], members: list[dict], net: dict, factors: np.ndarray | None = None,
                      factor_cost: np.ndarray | None = None) -> dict:
    """Section 2.3: ``{hypothesis: P_h, "portfolio": P_f}`` from the members' hedged daily returns."""
    X = {m["executable"]: hedged(np.asarray(net[m["executable"]], float), factors, factor_cost) for m in members}
    hyps = sorted({m["hypothesis"] for m in members})
    comp = {h: np.mean([X[m["executable"]] for m in members if m["hypothesis"] == h], axis=0) for h in hyps}
    comp["portfolio"] = np.mean([comp[h] for h in hyps], axis=0)
    return comp


def week_records(freeze: dict, days: list[str], net: dict, first_week: dict, factors=None, factor_cost=None) -> dict:
    """``{family: [per-week {component: snapshot}]}`` for every enrolled family (section 6.5 components)."""
    out = {}
    for f in freeze["families"]:
        comp = family_components(days, f["members"], net, factors, factor_cost)
        burn = f.get("burn_in", {})
        per = {k: component_weeks(days, v, first_week[f["family"]], burn_in=bool(burn.get(k, False)))
               for k, v in comp.items()}
        n = min(len(v) for v in per.values())
        out[f["family"]] = [{k: per[k][i] for k in sorted(per)} for i in range(n)]
    return out


# ------------------------------------------------------------------------------------------------- 4. e-LOND

def elond_path(freeze: dict, weeks: dict) -> list[dict]:
    """Section 6.8 week by week: family wealth (mean of its components), guard (the leading component's lower end
    above zero), the running R and every rejection with its week. Families in enrolment order."""
    fams = [f["family"] for f in freeze["families"]]
    g = np.array([f["gamma_position"]["gamma"] for f in freeze["families"]])
    nw = max((len(weeks[f]) for f in fams), default=0)
    alive = {f: True for f in fams}
    R, out = 0, []
    for t in range(nw):
        W, G = {}, {}
        for f in fams:
            if t < len(weeks[f]):
                snaps = weeks[f][t]
                W[f] = float(np.mean([s["wealth"] for s in snaps.values()]))
                lead = max(snaps, key=lambda k: snaps[k]["wealth"])
                gs = snaps[lead].get("guard") or {}
                G[f] = gs.get("low") is not None and gs["low"] > 0
        elig = [i for i, f in enumerate(fams) if alive[f] and f in W and G[f]]
        rejected = []
        if elig:
            rej, k = elond_levels(np.array([W[fams[i]] for i in elig]), g[elig], R, ALPHA_F)
            for i, hit in zip(elig, rej):
                if hit:
                    alive[fams[i]] = False
                    rejected.append(fams[i])
            R += k
        out.append({"week_index": t, "wealth": W, "guard": G, "R": R, "rejected": rejected})
    return out


def sealed_week(family: str, snaps: dict) -> dict:
    wk = next(iter(snaps.values()))
    vals = {"family": family, "components": snaps}
    return {"family": family, "week_first_day": wk["first_day"], "week_last_day": wk["last_day"],
            "input_sha256": {k: v["input_sha256"] for k, v in sorted(snaps.items())}, "payload_sha256": _h(vals),
            **sealed_payload(vals, f"eprocess_week|{family}|{wk['last_day']}")}


def sealed_elond(step: dict, week_last_day: str) -> dict:
    return {"week_last_day": week_last_day, "payload_sha256": _h(step),
            **sealed_payload(step, f"eprocess_elond|{week_last_day}")}


def verify_weeks(freeze: dict, days: list[str], net: dict, first_week: dict, opened_weeks: dict,
                 opened_elond: list[dict], factors=None, factor_cost=None) -> bool:
    """At evaluation: recompute every snapshot and the e-LOND path from the opened daily values; equal or not."""
    again = week_records(freeze, days, net, first_week, factors, factor_cost)
    return _h(again) == _h(opened_weeks) and _h(elond_path(freeze, again)) == _h(opened_elond)
