"""Simulation pre-registration v3 (DRAFT until Ethan adopts it): route A's development runs and the campaign
scenarios D12 and D13.

    python -m manhattan.sim.pipeline_v3 verify      # exit 0 only once SIM_PREREG_v3 and Protocol v4.0 are adopted

**Route A** (SIM_PREREG_v3 §4): every STD and LONG development scenario of version 1, on **version 1's worlds and
seeds** (the same streams, so the same returns), with:

- the forward test run with **E-ALL enrolment**: every family enrolled at its freeze, and families enrolled at the
  same time **sharing the γ mass of their positions equally** (Protocol v4.0 C2), passed to ``elond.run`` as
  ``gammas``;
- screening candidate (ii) computed and reported, its enrolment's forward test too;
- **no SPA**: neither candidate (i) nor any within-family test is computed. Set 1 must tell nobody anything about
  them (SIM_PREREG_v3 §3), and route A's development runs follow the same rule. Without the bootstrap a replication
  costs a small fraction of version 1's.

E-ALL's ``N_F`` is version 1's convention for STD and LONG (1.2 × the expected number of families: 576 at STD, 720
at LONG). D13 uses production's ``N_F = 300``, the campaign's schedule.

**The campaign scenarios** (SIM_PREREG_v3 §5), on the defaults of version 1 §2.3:

- **D12**, *campaign batches*: 3 batches of 300 to 400 families (frozen at days 0, 840, 1,680), ``N_S = 4``. It is
  route B's scenario (``plan_b``), run with the one-sided prewhitened SPA (``spa_prewhiten``), both candidates, and
  E-ALL as a comparison arm. It is **not** in route A's plan.

**Route B** (``plan_b``, ``run_replication_b``; runner version ``v3b``): every STD and LONG scenario of version 1 and
D11 with the prewhitened SPA as the test of record, the nine hedged twins (SPA only: the prewhitened hedge-aware
test, with the 3.0 test on the true hedged returns beside it), and D12.
- **D13**, *campaign enrolment*: one batch of 300 families frozen at day 0, all enrolled at freeze, ``N_F = 300``;
  and **D13null**, the same with no family having an edge. Route A.

Records go to ``results/manhattan_sim/v3/reps/``. Every record carries this file's code hash
(``run.CODE_FILES_V3``). Version 1's hashed files are untouched, so version 1's records keep their identity. A run
of this route refuses to start until the version 3 record exists and verifies (``adopted()``). The one exception is
the label ``test``, which tests use.
"""
from __future__ import annotations

import math
import sys
import time
from dataclasses import replace
from pathlib import Path

import numpy as np

from manhattan import prereg
from manhattan.stats import elond, eprocess, screening, spa, spa_prewhiten
from manhattan.stats.schedule import gamma

from . import pipeline, pipeline_v2, seeds, world

RECORD = "docs/manhattan/sim_prereg_v3.sha256"            # written by Ethan on adoption, with the two files below
FILES = ("docs/manhattan/SIM_PREREG_v3.md", "docs/manhattan/PROTOCOL_v4.0.md")
PRODUCTION_N_F = 300
SIZES = {
    "CAMP": world.Size("CAMP", 3, 300, 400, 2, 6, 4, PRODUCTION_N_F),      # D12: N_S = 1.2 × 3, rounded up
    "CAMP1": world.Size("CAMP1", 1, 300, 300, 2, 6, 2, PRODUCTION_N_F),    # D13: one batch; N_S unused (no selection)
}
SCENARIOS = {
    "D12": world.Scenario("D12", "campaign batches", ("CAMP",)),
    "D13": world.Scenario("D13", "campaign enrolment", ("CAMP1",)),
    "D13null": world.Scenario("D13null", "campaign enrolment, no edges", ("CAMP1",), pi1=0.0),
}
ROUTE_A_CAMPAIGN = (("D13", "CAMP1"), ("D13null", "CAMP1"))
ROUTE_B_CAMPAIGN = (("D12", "CAMP"),)
SPA_METHODS_B = ("pw", "oracle")      # route B's SPA-only runs: the prewhitened hedge-aware test, and 3.0 on the truth
DROP_PREFIXES = ("m3_", "m4_", "rw_adm_any_", "m1_i_", "scr_rej_i_", "scr_false_i_", "m6_scr_num_i", "m11_")


def adopted(root: Path = prereg.ROOT) -> bool:
    """True once Ethan has committed SIM_PREREG_v3.md and PROTOCOL_v4.0.md with their hash record, the record also
    lists every fence, verdict and code file of the v3 routes (``v3_guard.GUARDED``), and every hash verifies."""
    from . import v3_guard
    return v3_guard.adopted(root)


def size_of(size_name: str) -> world.Size:
    return SIZES.get(size_name) or world.SIZES[size_name]


def scenario_of(scenario_id: str) -> world.Scenario:
    return SCENARIOS.get(scenario_id) or world.SCENARIOS[scenario_id]


def plan_b() -> list[tuple[str, str]]:
    """Route B's development plan (SIM_PREREG_v3 §4, route B), the model excepted: every STD and LONG scenario of
    version 1 and D11 with the prewhitened SPA (Protocol v4.0 draft C6), the nine hedged twins (SPA only), and D12."""
    v1 = [(s.id, z) for s in world.SCENARIOS.values() for z in s.sizes if z in ("STD", "LONG")]
    order = {"STD": 0, "LONG": 1}
    return sorted(v1, key=lambda p: order[p[1]]) + [(t, "STD") for t in pipeline_v2.TWINS] + list(ROUTE_B_CAMPAIGN)


def plan() -> list[tuple[str, str]]:
    """Route A's development plan: version 1's STD and LONG runs, then D13 and D13null."""
    v1 = [(s.id, z) for s in world.SCENARIOS.values() for z in s.sizes if z in ("STD", "LONG")]
    order = {"STD": 0, "LONG": 1}
    return sorted(v1, key=lambda p: order[p[1]]) + list(ROUTE_A_CAMPAIGN)


def evaluate_family(fam: world.Family) -> pipeline.FamilyEval:
    """``pipeline.evaluate_family`` without the SPA: the reserve e-value, the forward betting record and the
    truth labels. The p-values are NaN and no Romano-Wolf test is made."""
    comps = pipeline.components(fam.X)
    days = fam.X.shape[2]
    n_weeks = (days - world.EXPLORE) // world.WEEK
    wi = eprocess.weekly_inputs(comps, world.EXPLORE, n_weeks, pipeline.SCALE_FLOOR)
    cum = eprocess.cumulative_log(eprocess.log_increments(wi["Y"], wi["bet"]))
    R = pipeline.RESERVE_WEEKS
    E = float(eprocess.family_wealth(eprocess.wealth_paths(cum[:, :, : R + 1]))[-1])
    cum_fwd = cum[:, :, R:] - cum[:, :, R : R + 1]
    track = np.exp(cum_fwd).mean(axis=1)
    nan = math.nan
    ev = pipeline.FamilyEval(
        idx=fam.idx, batch=fam.batch, freeze=fam.freeze, reserve_null=fam.reserve_null,
        forward_null=fam.forward_null, has_edge=fam.has_edge, true_sharpe_f=fam.true_sharpe_f,
        p_c=nan, p_l=nan, p_u=nan, B=0, L=nan, E=E, no_edge=(fam.theta <= 0).ravel(),
        rw05=np.zeros(fam.theta.size, dtype=bool), comp_null=fam.component_edges <= 0, track_max=track.max(axis=1),
        n_trunc=int(np.count_nonzero(wi["Y"][:, R:] > wi["Z"][:, R:])), bet_rate=float(wi["bet"].mean()))
    ev.cum_fwd, ev.Z_fwd = cum_fwd, wi["Z"][:, R:]
    return ev


def equal_split_gammas(start_weeks: np.ndarray, N_F: int) -> np.ndarray:
    """Protocol v4.0 C2: families enrolled in the same week share the γ of their positions equally. ``start_weeks``
    is in enrolment order."""
    n = len(start_weeks)
    g = gamma(np.arange(1, n + 1), N_F) if n else np.zeros(0)
    out = np.empty(n)
    i = 0
    while i < n:
        j = i
        while j < n and start_weeks[j] == start_weeks[i]:
            j += 1
        out[i:j] = g[i:j].mean()
        i = j
    return out


def forward_test(evals: list[pipeline.FamilyEval], cand: str | None, N_F: int) -> dict:
    """``pipeline.forward_test`` with simultaneous enrolments sharing γ equally."""
    enrolled = pipeline.enrolment(evals, cand)
    n = len(enrolled)
    W = pipeline.PROGRAMME_WEEKS
    wealth, guard, start = np.ones((n, W)), np.zeros((n, W), dtype=bool), np.zeros(n, dtype=int)
    for i, (week, e) in enumerate(enrolled):
        j0 = week - e.freeze // world.WEEK
        start[i] = week
        if j0 >= e.Z_fwd.shape[1]:
            start[i] = W
            continue
        cw = eprocess.wealth_paths(e.cum_fwd, start=j0)
        wealth[i, week:] = eprocess.family_wealth(cw)[1:]
        guard[i, week:] = eprocess.family_guard(cw, e.Z_fwd[:, j0:])
    g = equal_split_gammas(np.array([w for w, _ in enrolled]), N_F)
    out = elond.run(wealth, guard, start, N_F, gammas=g) if n else {"reject_at": np.zeros(0, int)}
    day = np.where(out["reject_at"] >= 0, world.WEEK * (out["reject_at"] + 1 + pipeline.LAG_WEEKS), -1)
    day = np.where(day > world.T_END, -1, day)
    return {"families": [e for _, e in enrolled], "reject_day": day, "start_week": start, "gammas": g}


def e_all_n_f(size_name: str, size: world.Size) -> int:
    """E-ALL's forward schedule: production's 300 for the campaign sizes, version 1's 1.2 × expected elsewhere."""
    return PRODUCTION_N_F if size_name in SIZES else size.N_F_all


def run_replication(scenario_id: str, size_name: str, rep: int, *, branch: int = seeds.DEVELOPMENT,
                    sha: str | None = None) -> dict:
    """One replication of route A (any scenario of ``plan()``), or of D12 (route B, with the SPA)."""
    if (scenario_id, size_name) in ROUTE_B_CAMPAIGN:
        return run_replication_b(scenario_id, size_name, rep, branch=branch, sha=sha)
    t0 = time.time()
    scn, size = scenario_of(scenario_id), size_of(size_name)
    # version 1's streams for version 1's scenarios; the campaign sizes use the STD size key (their ids are new)
    streams = seeds.Streams(sha or seeds.prereg_hash(), branch, scenario_id, size_name if size_name in seeds.SIZE_KEY
                            else "STD", rep)
    route_b = (scenario_id, size_name) in ROUTE_B_CAMPAIGN
    procs = {"i": screening.BatchBH(size.N), "ii": screening.EbhElond(size.N)}
    evals: list[pipeline.FamilyEval] = []
    for _, _, fams in world.batches(replace(scn, adaptive=None), size, streams):
        if route_b:
            batch = [pipeline.evaluate_family(f, streams) for f in fams]
            pipeline.decide_batch(batch, procs)
        else:
            batch = [evaluate_family(f) for f in fams]
            dec = procs["ii"].step(np.array([e.E for e in batch]))
            for e, rej in zip(batch, dec.rejected):
                e.passed = {"i": False, "ii": bool(rej)}
                e.admission = {"i": 0.0, "ii": dec.admission if rej else 0.0}
                e.rw_adm_null, e.rw_adm_any = {"i": False, "ii": False}, {"i": False, "ii": False}
        evals.extend(batch)
    forward = {"ii": forward_test(evals, "ii", size.N_F), "all": forward_test(evals, None, e_all_n_f(size_name, size))}
    if route_b:
        forward["i"] = forward_test(evals, "i", size.N_F)
    out = pipeline.summarise(evals, scn, size, forward)
    if not route_b:
        out = {k: v for k, v in out.items() if not k.startswith(DROP_PREFIXES)}
    out.update(scenario=scenario_id, size=size_name, rep=rep, branch=branch, route="B" if route_b else "A",
               enrolment_gamma="equal-split", seconds=round(time.time() - t0, 2))
    return out


def evaluate_family_b(fam: world.Family, streams: seeds.Streams, cm: world.Common | None = None,
                      adaptive_spa: bool = False) -> tuple[pipeline.FamilyEval, dict | None]:
    """Route B's designated evaluation: route A's (e-value, forward record) plus the SPA test of record,
    one-sided prewhitened (``spa_prewhiten``). Where the hedge is estimated (``cm`` given: D11) the prewhitened
    hedge-aware test is the test of record, and the 3.0 test on the true hedged returns is reported beside it."""
    ev = evaluate_family(fam)
    w0, n = pipeline_v2.WINDOW
    boot = lambda: streams.rng(seeds.BOOTSTRAP, fam.idx)
    extra = None
    if cm is not None:
        r, C = pipeline_v2.unhedged(fam, streams, cm)
        res = spa_prewhiten.spa_test_hedged(r, boot(), factors=C, window=pipeline_v2.WINDOW)
        H, m, _ = fam.X.shape
        oracle = spa.spa_test(fam.extra["true_X"][:, :, w0 : w0 + n].reshape(H * m, n), boot())
        extra = {"pw": res, "oracle": oracle}
    else:
        res = spa_prewhiten.spa_test(fam.X[:, :, w0 : w0 + n].reshape(-1, n), boot())
    ev.p_c, ev.p_l, ev.p_u, ev.B, ev.L, ev.spa = res.p_c, res.p_l, res.p_u, res.B, res.L, res
    ev.rw05 = spa.romano_wolf(res.tstat, res.tstar, 0.05)
    ev.extra["phi"] = res.phi
    if adaptive_spa and fam.X_adaptive is not None:
        full = np.concatenate([fam.X, fam.X_adaptive], axis=1)[:, :, w0 : w0 + n]
        ev.p_adaptive = spa_prewhiten.spa_test(full.reshape(-1, n), streams.rng(seeds.ADAPTIVE_BOOT, fam.idx)).p_c
        ev.adaptive_null = bool(fam.reserve_null and np.all(fam.theta_adaptive <= 0))
    return ev, extra


def _spa_row(fam: world.Family, res: dict) -> dict:
    no_edge = (fam.theta <= 0).ravel()
    row = {"null": bool(fam.reserve_null), "has_null_variant": bool(no_edge.any())}
    for k, r in res.items():
        row[k] = (r.p_c, r.p_l, r.p_u, r.B, bool((spa.romano_wolf(r.tstat, r.tstar, 0.05) & no_edge).any()))
    row["phi"] = float(res["pw"].phi)
    return row


def _spa_counts(rows: list[dict]) -> dict:
    """``pipeline_v2._spa_counts`` for route B's two tests."""
    null = np.array([r["null"] for r in rows])
    out = {"n_reserve_null": int(null.sum()), "m3_rw_den": int(sum(r["has_null_variant"] for r in rows)),
           "mean_phi": float(np.mean([r["phi"] for r in rows])) if rows else 0.0}
    for k in SPA_METHODS_B:
        v = np.array([r[k] for r in rows], dtype=float).reshape(-1, 5)
        for a in pipeline.P_LEVELS:
            out[f"{k}_p{a}_num"] = int((v[null, 0] <= a).sum())
        out[f"{k}_pl05_num"] = int((v[null, 1] <= 0.05).sum())
        out[f"{k}_pu05_num"] = int((v[null, 2] <= 0.05).sum())
        out[f"{k}_rw_num"] = int(v[:, 4].sum())
        out[f"{k}_mean_B"] = float(v[:, 3].mean()) if len(v) else 0.0
    return out


def run_replication_b(scenario_id: str, size_name: str, rep: int, *, branch: int = seeds.DEVELOPMENT,
                      sha: str | None = None) -> dict:
    """One replication of route B's plan (``plan_b()``)."""
    t0 = time.time()
    sha = sha or seeds.prereg_hash()
    twin = scenario_id in pipeline_v2.TWINS
    hedged = twin or scenario_id == "D11"
    scn = pipeline_v2.scenario(scenario_id) if hedged else scenario_of(scenario_id)
    size = size_of(size_name)
    stream_id = pipeline_v2.stream_id(scenario_id)
    streams = seeds.Streams(sha, branch, stream_id, size_name if size_name in seeds.SIZE_KEY else "STD", rep)
    cm = world.common(scn, streams) if hedged else None
    if twin:
        rows = []
        for _, _, fams in world.batches(scn, size, streams):
            for fam in fams:
                _, extra = evaluate_family_b(fam, streams, cm)
                rows.append(_spa_row(fam, extra))
        out = {"n_families": len(rows), **_spa_counts(rows)}
        out.update(scenario=scenario_id, size=size_name, rep=rep, branch=branch, kind="spa_only", route="B",
                   seconds=round(time.time() - t0, 2))
        return out
    procs = {"i": screening.BatchBH(size.N), "ii": screening.EbhElond(size.N)}
    evals, rows = [], []
    for _, _, fams in world.batches(scn, size, streams):
        batch = []
        for fam in fams:
            ev, extra = evaluate_family_b(fam, streams, cm, adaptive_spa=scn.adaptive == "reserve")
            if extra is not None:
                rows.append(_spa_row(fam, extra))
            batch.append(ev)
        pipeline.decide_batch(batch, procs)
        evals.extend(batch)
    forward = {c: pipeline.forward_test(evals, c, size.N_F) for c in pipeline.CANDIDATES}
    if size_name in scn.e_all:
        forward["all"] = pipeline.forward_test(evals, None, size.N_F_all)
    if size_name in SIZES:                     # D12: E-ALL as a comparison arm, reported only (equal γ split)
        forward["all"] = forward_test(evals, None, e_all_n_f(size_name, size))
    out = pipeline.summarise(evals, scn, size, forward)
    if rows:
        out.update({k: v for k, v in _spa_counts(rows).items() if k not in out})
    out["mean_phi"] = float(np.mean([e.extra.get("phi", 0.0) for e in evals])) if evals else 0.0
    out.update(scenario=scenario_id, size=size_name, rep=rep, branch=branch, kind="full", route="B",
               seconds=round(time.time() - t0, 2))
    return out


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["verify"]:
        from . import v3_guard
        bad = v3_guard.problems()
        print("simulation pre-registration v3 and Protocol v4.0: " + ("adopted, hashes verify" if not bad else
              "NOT adopted: " + "; ".join(bad[:5]) + (f" (+{len(bad) - 5} more)" if len(bad) > 5 else "")))
        return 0 if not bad else 1
    if argv[:1] == ["record"]:              # Ethan, at adoption: python -m manhattan.sim.pipeline_v3 record > RECORD
        from . import v3_guard
        sys.stdout.write(v3_guard.record_text())
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
