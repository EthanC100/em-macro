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
from datetime import date, timedelta

import numpy as np

from manhattan.stats import eprocess as EP
from manhattan.stats.schedule import gamma
from manhattan.stats.screening import elond_levels

N_F = 300
ALPHA_F = 0.05
L_BETA, L_BETA_MIN, STARTUP_DAYS = 756, 252, 252
DUE_LAG_DAYS = 7                      # a week enters 7 days after it ends (section 6.6)
TARGET_ANN = 0.10                     # the volatility target every primary executable is sized to (E7)


def _h(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


PAD_TO = 4096                      # sealed e-process plaintexts are padded to this bucket (review R4)
_REHEARSAL = {"on": False}


class rehearsal:
    """``with eprocess_record.rehearsal(): ...``: the only way to write e-process records unsealed (tests and
    rehearsals). Outside it, an unsealed write is refused whatever the environment says (review R3)."""

    def __enter__(self):
        self._prev = _REHEARSAL["on"]
        _REHEARSAL["on"] = True
        return self

    def __exit__(self, *exc):
        _REHEARSAL["on"] = self._prev
        return False


def sealed_payload(vals: dict, label: str) -> dict:
    """``{"sealed": ...}`` (open with ``seal.open_values``), padded to ``PAD_TO`` bytes. Unsealed (``{"values":
    vals}``) only inside :class:`rehearsal`; otherwise an unsealed write raises ``seal.SealError`` (fail closed)."""
    from . import seal
    if seal.active():
        return seal.seal_values(vals, label, pad_to=PAD_TO)
    if not _REHEARSAL["on"]:
        raise seal.SealError("e-process records are never written in the clear: configure sealing (or use "
                             "eprocess_record.rehearsal() in a test or rehearsal)")
    return {"values": vals}


def canonical(obj):
    """Review G2/U7 (decided by master): floats rounded to 12 significant digits before they are sealed or
    digested, so a last-bit difference (numpy, BLAS) never reads as a changed record."""
    if isinstance(obj, float):
        return obj if not math.isfinite(obj) else float(f"{obj:.12g}")
    if isinstance(obj, dict):
        return {k: canonical(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [canonical(v) for v in obj]
    if isinstance(obj, np.floating):
        return canonical(float(obj))
    return obj


def startup_digest(st: dict) -> str:
    """The public digest of one executable's start-up history: its dates and net returns (rounded, U7). The freeze
    record and the nightly check (``ops.startup_state.matches_freeze``) use this one function."""
    return public_digest(canonical({"dates": [str(d)[:10] for d in st.get("dates", [])],
                                    "net": [float(v) for v in st.get("net", [])]}))


def public_digest(obj) -> str:
    """The public digest of sealed content: HMAC-SHA256 under the pepper when sealing is on (review R5); a plain
    SHA-256 only in a rehearsal."""
    from . import seal
    return seal.digest(obj) if seal.active() else _h(obj)


# ------------------------------------------------------------------------------------------------- 1. the freeze

def gamma_positions(prior_enrolled: int, n: int, N: int = N_F) -> list[dict]:
    """The batch's positions ``j_first..j_first+n−1`` and each family's equal share of their γ total (R7)."""
    if n < 1:
        raise ValueError("a batch enrols at least one family")
    j0 = prior_enrolled + 1
    total = float(np.sum(gamma(np.arange(j0, j0 + n), N)))
    return [{"j_first": j0, "n": n, "r": r + 1, "gamma": total / n} for r in range(n)]


def core_factor_record(definitions) -> dict:
    """A frozen core-factor record: the definitions and their SHA-256 (chat 01's CORE_FACTORS_DRAFT)."""
    return {"definitions": definitions, "sha256": _h(definitions)}


def freeze_record(batch: str, enrolment_time: str, families: list[dict], prior_enrolled: int, startup: dict,
                  factors: dict, *, core_factors: dict | None = None, unhedged_for_life: bool = False) -> dict:
    """``families``: [{"family", "members": [{"executable", "hypothesis"}]}] (the surviving primary executables);
    ``startup``: {executable: {"dates": [...], "net": [...]}} (at least 252 days before the freeze);
    ``factors``: {"dates": [...], "returns": {factor: [...]}} over the hedge window (at least 252, up to 756 days),
    or {"by_family": {family: that}} with one window per family on its own calendar (review U8-2); the public
    ``hedge_window_days`` is then the shortest, with ``hedge_window_days_by_family``.
    Families are numbered in id order within the batch (ties broken by family id, section 6.8).

    **Freeze order (adopted from chat 01's CORE_FACTORS_DRAFT):** no batch is frozen before the core factors. A
    family enrolled with beta = 0 stays unhedged for life and could pass on factor premia alone. ``core_factors``
    must be a frozen record (:func:`core_factor_record`: definitions and their hash). The only override is an
    explicit ``unhedged_for_life=True``, recorded on the freeze record, on each of its families and on every weekly
    snapshot of those families."""
    if core_factors is not None:
        if not isinstance(core_factors, dict) or core_factors.get("sha256") != _h(core_factors.get("definitions")) \
                or not core_factors.get("definitions"):
            raise ValueError("core_factors is not a frozen core-factor record (definitions and their SHA-256)")
        if unhedged_for_life:
            raise ValueError("unhedged_for_life with frozen core factors: choose one")
    elif unhedged_for_life is not True:
        raise ValueError("no batch is frozen before the core factors: pass the frozen core-factor record, or "
                         "unhedged_for_life=True (recorded on every record of these families)")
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
                    "hypotheses": hyps, "members": members, "burn_in": burn,
                    "unhedged_for_life": bool(unhedged_for_life)})
    slots = factors.get("by_family") if "by_family" in factors else {"": factors}
    nfs = {k: len(v.get("dates", [])) for k, v in slots.items()}
    for k, v in slots.items():
        if v.get("returns") and not L_BETA_MIN <= nfs[k] <= L_BETA:
            raise ValueError(f"{k or 'the batch'}: the hedge window holds {L_BETA_MIN}-{L_BETA} days of factor "
                             f"returns, not {nfs[k]}")
    nf = min(nfs.values()) if nfs else 0
    if core_factors is not None:                       # hedged on nothing would fail open (chat 04, U8-1 addendum)
        thin = {k or "the batch": n for k, n in nfs.items() if n < L_BETA_MIN or not slots[k].get("returns")}
        if not nfs or thin:
            raise ValueError("frozen core factors need a hedge window of at least "
                             f"{L_BETA_MIN} days with factor returns: {thin or 'none given'}")
    private = {"startup": startup, "factors": factors}
    return {"batch": batch, "N_F": N_F, "families": pub,
            "core_factors_sha256": core_factors["sha256"] if core_factors else None,
            "unhedged_for_life": bool(unhedged_for_life),
            "startup_sha256": {x: startup_digest(v) for x, v in sorted(startup.items())},
            "hedge_window_short": {x: startup_recorded(v) for x, v in sorted(startup.items())
                                   if startup_recorded(v) < L_BETA},           # C9-A1: listed when below 756
            "factors_sha256": public_digest(factors),
            "startup_days": {x: startup_recorded(v) for x, v in sorted(startup.items())},
            "startup_reconstructed_days": {x: int(sum(bool(r) for r in v.get("reconstructed", [])))
                                           for x, v in sorted(startup.items())},
            "hedge_window_days": nf,
            **({"hedge_window_days_by_family": dict(sorted(nfs.items()))} if "by_family" in factors else {}),
            **sealed_payload(private, f"eprocess_freeze|{batch}")}


def startup_recorded(s: dict | None) -> int:
    """Recorded (non-missing) start-up days of one executable."""
    if not s:
        return 0
    return int(np.isfinite(np.asarray(s["net"], dtype=float)).sum())


def day_record(day: str, factor_returns: dict) -> dict:
    """The day's core factor returns (sealed); the executables' own values are in their observations."""
    return {"date": day, "factors_sha256": public_digest(factor_returns),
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


_W0 = date(2000, 1, 3).toordinal()          # a Monday: calendar week ids count from it


def week_id(day: str) -> int:
    """The calendar (ISO) week of a day as one absolute number, the same for every family and every batch (review
    E1): a family's own calendar never shifts another family's weeks, and a later batch never renumbers them."""
    d = date.fromisoformat(str(day)[:10])
    return (d.toordinal() - d.weekday() - _W0) // 7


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
    - **VR window** (review E1): the last 252 *recorded* standardised days before the week, on the component's own
      calendar. Fail-closed: a week with fewer than 252 recorded days before it places no bet (``stats.eprocess``
      would return VR = 1 there).
    - **Scale** (review G1, decided by master): ``s_w = s_d · √(trading days covered since the last recorded
      week)``: the days of this week and of every open week before it, counted once whether their values arrived
      on time, late (as a gap return, E2) or never. A plain gap week followed by a full one gives ``s_d·√10``
      (3.1 §6.6's ``s·√k``), and so does a whole week that arrived late.
    - ``week`` is the absolute calendar week (:func:`week_id`).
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
    since = None                                                      # first day after the last recorded week
    P_rec = P[rec]
    for w, idx in enumerate(wk):
        chain = hashlib.sha256((chain + json.dumps([[days[i], None if not rec[i] else round(float(P[i]), 12)]
                                                    for i in idx])).encode()).hexdigest()
        if w < first_week:
            continue
        if since is None:
            since = idx[0]
        d0 = idx[0]
        k0 = int(k_before[d0])
        n_rec = int(rec[idx].sum())
        base = {"week": week_id(days[idx[0]]), "first_day": days[idx[0]], "last_day": days[idx[-1]], "input_sha256": chain,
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
        covered = idx[-1] - since + 1                                  # trading days since the last recorded week
        since = idx[-1] + 1
        s_w = math.sqrt(covered) * float(s_d[d0])
        P_w = float(np.nansum(P[idx]))
        Z = P_w / s_w
        Y = max(Z, -c)
        win = z_d[:d0][rec[:d0]][-EP.VR_WINDOW:]                       # the last 252 recorded days (E1)
        full = win.size == EP.VR_WINDOW
        vr = EP.variance_ratio(win) if full else None
        in_burn = burn_in and d0 < first_fwd + STARTUP_DAYS
        bet = bool(full and vr <= EP.VR_LIMIT and not in_burn)
        if bet:
            logw += np.log1p(lam * Y)
        snap = {**base, "open": False, "weeks_spanned": weeks_spanned, "days_covered": covered, "ewma": {"num": num, "den": den},
                "P_w": P_w, "s_w": s_w, "Z_w": Z, "Y_w": Y, "vr": vr,
                "vr_window_recorded": int(win.size), "burn_in": bool(in_burn), "bet": bet,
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


def _nanmean(rows) -> np.ndarray:
    a = np.asarray(rows, dtype=float)
    n = np.isfinite(a).sum(axis=0)
    return np.where(n > 0, np.nansum(a, axis=0) / np.maximum(n, 1), np.nan)


def family_components(days: list[str], members: list[dict], net: dict, factors: np.ndarray | None = None,
                      factor_cost: np.ndarray | None = None, trading: dict | None = None) -> dict:
    """Section 2.3: ``{hypothesis: P_h, "portfolio": P_f}`` from the members' hedged daily returns, on the family's
    own calendar (review E1). A day's component value is the mean over the members **trading** that day that have a
    recorded value; a day with none is missing (section 6.6's gap rule), never a zero. ``trading``: {executable:
    bool mask over ``days``} (all True by default). A member absent from ``net`` is missing on every day (E3)."""
    n = len(days)
    X = {}
    for m in members:
        x = m["executable"]
        r = np.asarray(net[x], float) if x in net else np.full(n, np.nan)
        X[x] = hedged(r, factors, factor_cost)
        if trading is not None and x in trading:
            X[x] = np.where(np.asarray(trading[x], bool), X[x], np.nan)
    hyps = sorted({m["hypothesis"] for m in members})
    comp = {h: _nanmean([X[m["executable"]] for m in members if m["hypothesis"] == h]) for h in hyps}
    comp["portfolio"] = _nanmean([comp[h] for h in hyps])
    return comp


def _due_day(day: str) -> str:
    return (date.fromisoformat(day) + timedelta(days=DUE_LAG_DAYS)).isoformat()


def late_shift(days: list[str], r, seen, first_fwd: int, trading=None, asof=None) -> tuple[np.ndarray, np.ndarray]:
    """Review E2: a forward value first seen after its week was due (the week's last day + 7) never rewrites that
    week. It is missing on its own day and enters the next week that is due on or after the day it was seen, as a
    gap return added to that week's first trading day (``mult`` counts the days a slot holds). A value whose
    receiving week is beyond ``days`` waits for a later night. Start-up days (before ``first_fwd``) are state, not
    test weeks, and are never moved. ``seen``: first-seen days (ISO). Review G0 (decided by master): a value whose
    first-seen day is unknown (None) is taken as seen tonight (``asof``), never as on time. ``mult`` is kept for the
    record only; the scale counts the days covered (G1)."""
    r = np.asarray(r, dtype=float).copy()
    mult = np.ones(r.size)
    if seen is None:
        return r, mult
    wk = weeks_of(days)
    of = np.empty(len(days), dtype=int)
    for w, idx in enumerate(wk):
        of[idx] = w
    due = [_due_day(days[idx[-1]]) for idx in wk]
    tr = np.ones(len(days), bool) if trading is None else np.asarray(trading, bool)
    orig = r.copy()
    moves = []
    for i in range(first_fwd, len(days)):
        s = seen[i] if seen[i] is not None else (None if asof is None else str(asof)[:10])
        if s is None or not np.isfinite(orig[i]) or str(s)[:10] <= due[of[i]]:
            continue
        r[i] = np.nan
        tgt = next((w for w in range(of[i] + 1, len(wk)) if due[w] >= str(s)[:10]), None)
        j = None if tgt is None else next((k for k in wk[tgt] if tr[k]), None)
        if j is not None:
            moves.append((j, orig[i]))
    for j, v in moves:
        if np.isfinite(r[j]):
            r[j] += v
            mult[j] += 1
        else:
            r[j] = v
    return r, mult


def family_days(family: dict, days: list[str], calendars: dict | None = None) -> list[str]:
    """The family's own calendar (review E1): the days any of its members trades (all ``days`` by default)."""
    if calendars is None:
        return list(days)
    cal = set()
    for m in family["members"]:
        cal |= set(calendars.get(m["executable"], ()))
    return [d for d in days if d in cal]


def startup_covered(family: dict, days: list[str], net: dict, calendars: dict | None = None) -> bool:
    """Review E4: a family's weeks are written only when every member has 252 recorded start-up days (before the
    family's first test week, on its own calendar), or its hypothesis component declared a burn-in at the freeze."""
    fdays = family_days(family, days, calendars)
    if not fdays:
        return False
    wk = weeks_of(fdays)
    fw = first_test_week(fdays, family["enrolment_time"]) if family.get("enrolment_time") else 0
    cut = fdays[wk[fw][0]] if fw < len(wk) else "9999-12-31"
    burn = family.get("burn_in", {})
    at = {d: i for i, d in enumerate(days)}
    for m in family["members"]:
        x = m["executable"]
        if burn.get(m["hypothesis"]):
            continue
        if x not in net:
            return False
        cal = (calendars or {}).get(x)
        idx = [at[d] for d in fdays if d < cut and (cal is None or d in cal)]
        if int(np.isfinite(np.asarray(net[x], float)[idx]).sum()) < STARTUP_DAYS:
            return False
    return True


def first_test_week(days: list[str], enrolment_time: str) -> int:
    """The first ISO week whose first trading day is after the freeze day (review R2): a week holding any day up
    to the freeze is never a test week, so no start-up day enters P_w, wealth, the guard or the tail."""
    freeze_day = str(enrolment_time)[:10]
    for w, idx in enumerate(weeks_of(days)):
        if days[idx[0]] > freeze_day:
            return w
    return len(weeks_of(days))


def _component_order(snaps: dict) -> list:
    """Hypotheses in sorted order, then the portfolio (the reference's component order; review R14)."""
    return sorted(k for k in snaps if k != "portfolio") + (["portfolio"] if "portfolio" in snaps else [])


def week_records(freeze: dict, days: list[str], net: dict, first_week: dict | None = None, factors=None,
                 factor_cost=None, *, calendars: dict | None = None, seen: dict | None = None, asof=None,
                 burn_in: dict | None = None) -> dict:
    """``{family: [per-week {component: snapshot}]}`` for every enrolled family (section 6.5 components). A family
    with an ``enrolment_time`` gets its first test week from it (:func:`first_test_week`), and a different
    ``first_week`` is refused. ``first_week`` is needed only for families without one (reference checks).

    Review E1-E3: each family runs on its own members' calendar (``calendars``: {executable: days it trades};
    every day by default), so another family's holidays are not gaps. ``seen``: {executable: first-seen day per
    day of ``days``}, for :func:`late_shift` (``asof``: tonight, for unknown first-seen days, G0). A member missing
    from ``net`` is missing on every day. ``burn_in``: {family: {component: True}}, the coverage decision of review
    G3 (the burn-in fallback decided at the first test week's due day), added to the freeze record's own."""
    out = {}
    at = {d: i for i, d in enumerate(days)}
    for f in freeze["families"]:
        given = (first_week or {}).get(f["family"])
        fdays = family_days(f, days, calendars)
        if not fdays:
            out[f["family"]] = []
            continue
        ix = np.array([at[d] for d in fdays], dtype=int)
        if f.get("enrolment_time"):
            fw = first_test_week(fdays, f["enrolment_time"])
            if given is not None and int(given) != fw:
                raise ValueError(f"{f['family']}: first test week {given} is not the week after the freeze "
                                 f"({fw}); a week holding start-up days is never a test week")
        elif given is None:
            raise ValueError(f"{f['family']}: no enrolment time and no first week")
        else:
            fw = int(given)
        wk = weeks_of(fdays)
        first_fwd = wk[fw][0] if fw < len(wk) else len(fdays)
        trading, fnet = {}, {}
        for m in f["members"]:
            x = m["executable"]
            cal = (calendars or {}).get(x)
            trading[x] = np.ones(len(fdays), bool) if cal is None else np.array([d in cal for d in fdays])
            if x not in net:
                continue
            sx = (seen or {}).get(x)
            fnet[x], _ = late_shift(fdays, np.asarray(net[x], float)[ix],
                                    None if sx is None else [sx[i] for i in ix], first_fwd, trading[x], asof)
        C = None if factors is None or np.size(factors) == 0 else np.asarray(factors, float)[ix]
        comp = family_components(fdays, f["members"], fnet, C, factor_cost, trading)
        burn = {**f.get("burn_in", {}), **((burn_in or {}).get(f["family"]) or {})}
        per = {k: component_weeks(fdays, v, fw, burn_in=bool(burn.get(k, False))) for k, v in comp.items()}
        n = min(len(v) for v in per.values())
        if f.get("unhedged_for_life"):                       # carried on every record of the family
            for v in per.values():
                for snap in v:
                    snap["unhedged_for_life"] = True
        out[f["family"]] = [{k: per[k][i] for k in _component_order(per)} for i in range(n)]
    return out


# ------------------------------------------------------------------------------------------------- 4. e-LOND

def elond_path(freezes, weeks: dict, idle: dict | None = None, frozen: dict | None = None) -> list[dict]:
    """Section 6.8 on one calendar clock over **every** freeze record (review R6). ``freezes``: one freeze record
    or a list in enrolment order; ``weeks``: :func:`week_records` for all their families (one shared day list, so
    a snapshot's ``week`` is the calendar week).

    Families are numbered in enrolment order (batch order, then family id within a batch). At each calendar week
    from the earliest family's first test week, a family is enrolled from its own first test week. ``R(t−)``
    counts the rejections of every enrolled family. Family wealth is the mean of its components. The guard is the
    leading component's lower end above zero, with ties broken by component order (review R14). An open week (no
    capture) has no guard. ``week_index`` counts from the earliest first test week.

    ``idle`` (review G3): {family: first test week id} for enrolled families with no records tonight (a member's
    series is absent, or its start-up check failed). They count at wealth 1 with no guard from that week, which
    places no bet and leaves the e-LOND budget and validity unchanged.

    ``frozen`` (review H2, decided by master): {family: week id k} from public ``eprocess_stop`` records. From week k
    the family keeps its wealth of week k-1 (1 before its first week) and has no guard: no bet, no new claim, while
    e-LOND continues for every other family. Its earlier weeks matched their stored digests, so that state is the
    stored one."""
    frs = freezes if isinstance(freezes, list) else [freezes]
    fam_rows = [f for fr in frs for f in fr["families"]]
    fams = [f["family"] for f in fam_rows]
    if len(set(fams)) != len(fams):
        raise ValueError("a family is enrolled twice")
    g = np.array([f["gamma_position"]["gamma"] for f in fam_rows])
    by_week = {f: {next(iter(s.values()))["week"]: s for s in weeks.get(f, [])} for f in fams}
    idle = idle or {}
    frozen = frozen or {}
    starts = {f: min(by_week[f]) for f in fams if by_week[f]}
    starts.update({f: w for f, w in idle.items() if f in fams and not by_week[f]})
    if not starts:
        return []
    if not any(by_week[f] for f in starts):
        return []
    w0, w1 = min(starts.values()), max(max(by_week[f]) for f in starts if by_week[f])
    alive = {f: True for f in fams}
    R, out = 0, []
    for t, w in enumerate(range(w0, w1 + 1)):
        W, G = {}, {}
        for f in fams:
            if f in frozen and w >= frozen[f] and (by_week[f] or f in idle):
                before = [x for x in by_week[f] if x < frozen[f]]
                W[f] = float(np.mean([s["wealth"] for s in by_week[f][max(before)].values()])) if before else 1.0
                G[f] = False                                             # stopped: wealth held, no claim (H2)
                continue
            snaps = by_week[f].get(w)
            if snaps is None:
                if f in idle and not by_week[f] and w >= idle[f]:
                    W[f], G[f] = 1.0, False                              # idle: wealth 1, no guard (G3)
                continue
            W[f] = float(np.mean([s["wealth"] for s in snaps.values()]))
            order = _component_order(snaps)
            lead = max(order, key=lambda k: snaps[k]["wealth"])          # first in order among equal wealths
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
        out.append({"week_index": t, "week": w, "wealth": W, "guard": G, "R": R, "rejected": rejected})
    return out


def sealed_week(family: str, snaps: dict) -> dict:
    wk = next(iter(snaps.values()))
    vals = canonical({"family": family, "components": snaps})
    return {"family": family, "week_first_day": wk["first_day"], "week_last_day": wk["last_day"],
            "unhedged_for_life": bool(wk.get("unhedged_for_life", False)),
            "input_sha256": {k: public_digest(v["input_sha256"]) for k, v in sorted(snaps.items())},
            "payload_sha256": public_digest(vals),
            **sealed_payload(vals, f"eprocess_week|{family}|{wk['last_day']}")}


def sealed_elond(step: dict, week_last_day: str) -> dict:
    step = canonical(step)
    return {"week_last_day": week_last_day, "payload_sha256": public_digest(step),
            **sealed_payload(step, f"eprocess_elond|{week_last_day}")}


RTOL, ATOL = 1e-9, 1e-12           # float tolerance of verify_weeks (review R7): another machine's BLAS or summation
                                   # order moves the last bits of the hedge, the EWMA sums and the log-wealths
DECISIONS = ("bet", "open", "burn_in", "recorded_days", "weeks_spanned", "week", "first_day", "last_day",
             "input_sha256", "R", "rejected", "guard_holds")


def _same(a, b, key=None) -> bool:
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(_same(a[k], b[k], k) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_same(x, y, key) for x, y in zip(a, b))
    if isinstance(a, bool) or isinstance(b, bool) or key in DECISIONS or not isinstance(a, (int, float)) \
            or not isinstance(b, (int, float)):
        return a == b                                     # decisions, flags, ids and hashes: exact
    return math.isclose(float(a), float(b), rel_tol=RTOL, abs_tol=ATOL)


def verify_weeks(freezes, days: list[str], net: dict, first_week: dict | None, opened_weeks: dict,
                 opened_elond: list[dict], factors=None, factor_cost=None, *, calendars=None, seen=None,
                 asof=None, burn_in=None, idle=None) -> bool:
    """At evaluation: recompute every snapshot and the e-LOND path from the opened daily values. Decisions (bets,
    open and burn-in weeks, the guard's verdict, rejections and their weeks, R) and hash chains must be exactly
    equal. Floats must be equal within ``RTOL``/``ATOL`` (review R7)."""
    frs = freezes if isinstance(freezes, list) else [freezes]
    again: dict = {}
    for fr in frs:
        again.update(week_records(fr, days, net, first_week, factors, factor_cost, calendars=calendars,
                                  seen=seen, asof=asof, burn_in=burn_in))
    path = elond_path(frs, again, idle)
    guard = lambda p: [{**x, "guard_holds": x["guard"]} for x in p]           # noqa: E731
    return _same(again, opened_weeks) and _same(guard(path), guard(opened_elond))
