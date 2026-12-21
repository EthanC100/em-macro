"""One replication of a held-out world at STD or LONG (SIM_PREREG §3.2; SIM_PREREG_v2 §3.2 for H12).

The method under test is the development pipeline, unchanged: ``pipeline.evaluate_family``,
``pipeline.decide_batch``, ``pipeline.forward_test`` and ``pipeline.summarise``, called on the families of
``world_heldout.batches``. Only what a held-out world needs is added here:

- **H12**: the hedge-aware SPA test (Protocol 3.1 §5.1) is the test of record, with the v3.0 test on the
  estimated hedge and the oracle beside it, exactly as ``pipeline_v2.run_replication`` does for D11, but on
  ``K`` factors.
- **H08m, H08x**: M10, the share of rare-event null families that are formally supported (an e-LOND rejection)
  by the end, for every enrolment.
- **H10, H11 (missing days and revisions)**: what the protocol sees (§6.6). On the forward window, the process uses
  the values stored at the 7-day lag, so a revision made after the lag does not enter (``X − revision``). A day
  missing at its due time contributes nothing, and the return over the gap enters on the first day the data are
  back. The reserve window is evaluated at freeze, when every revision and gap of the history has been settled, so
  it sees the final values. **Reading (owner decision 01-D8):** §6.6 makes a gap that crosses the end of a test
  week one period "covering k weeks with scale s_t √k". Here the gap's return enters the week in which the data
  return, at the ordinary scale. A faithful version would be a new weekly-input builder used only for gapped
  records (no development world has gaps, so no development record would change).

Held-out runs at HB are not built here (``docs/manhattan/CONFIRMATION_RUN_1.md`` §3). Nothing in this module may be
run on a held-out set outside a tagged confirmation run: the runner and ``runlog.check_heldout`` refuse it.
"""
from __future__ import annotations

import time
from dataclasses import replace

import numpy as np

from manhattan.stats import screening, spa, spa_hedged, spa_prewhiten

from . import pipeline, pipeline_v2, pipeline_v3, seeds, world
from . import world_heldout as wh

SIZES = ("STD", "LONG")
READY = tuple((s, z) for s in wh.ALL for z in wh.SIZES_OF[s] if z in SIZES)       # (scenario, size) this module runs
WITH_DATA_GAPS = ("H10", "H11")
RARE = ("H08m", "H08x")
CRITERIA = ("V1", "V2", "V3", "V4", "V5", "V6", "V7", "V8", "V9", "V12")


def plan() -> list[tuple[str, str]]:
    """Every (scenario, size) of confirmation run k: SIM_PREREG §3.2 and SIM_PREREG_v2 §3.2, STD, LONG, then HB."""
    order = {"STD": 0, "LONG": 1, "HB": 2}
    return sorted(((s, z) for s in wh.ALL for z in wh.SIZES_OF[s]), key=lambda p: order[p[1]])


def required_criteria(scenario: str, size: str) -> list[str]:
    """The criteria SIM_PREREG §5 and SIM_PREREG_v2 §5 require in this held-out run, from their tables in code
    (``criteria.required``; V3 from ``criteria_v2.V3_REQUIRED``, which adds H12; V12 at every HB run). In H09
    V7 also has the late-starting bound (``criteria.V7_LATE_MAX``). V9 is V2 on the practical truth in H08m;
    in H08x it is M10, reported without a threshold."""
    from . import criteria, criteria_v2
    out = []
    for c in CRITERIA:
        if c == "V3":
            ok = scenario in criteria_v2.V3_REQUIRED
        elif c == "V12":
            ok = size == "HB"
        else:
            ok = criteria.required(c, scenario, size)
        if ok:
            out.append(c)
    return out


def as_seen(fam: world.Family) -> world.Family:
    """The family as the protocol's ledger shows it (module docstring): final values on history; on forward days
    the values stored at the lag, with each gap's return entering on the day the data return."""
    if "missing" not in fam.extra:
        return fam
    X = fam.X.copy()
    fwd = slice(world.HISTORY, None)
    Xf = X[:, :, fwd] - fam.extra["revision"][:, :, fwd]
    seen = ~fam.extra["missing"][:, :, fwd]
    seen[:, :, -1] = True                                    # the programme's end closes any open gap
    cum = np.cumsum(Xf, axis=2)
    days = np.arange(Xf.shape[2])
    last = np.maximum.accumulate(np.where(seen, days, -1), axis=2)          # last day seen up to each day
    prev = np.concatenate([np.full(last.shape[:2] + (1,), -1), last[:, :, :-1]], axis=2)
    before = np.where(prev >= 0, np.take_along_axis(cum, np.maximum(prev, 0), axis=2), 0.0)
    X[:, :, fwd] = np.where(seen, cum - before, 0.0)
    return replace(fam, X=X)


def _h12_tests(fam: world.Family, streams: seeds.Streams, v30: spa.SpaResult) -> dict:
    """The three tests of ``pipeline_v2.three_tests`` with the H12 world's own unhedged returns and K factors."""
    H, m, _ = fam.X.shape
    w0, n = pipeline_v2.WINDOW
    boot = lambda: streams.rng(seeds.BOOTSTRAP, fam.idx)
    out = {"v31": spa_hedged.spa_test(fam.extra["unhedged"], boot(), factors=fam.extra["factors"],
                                      window=pipeline_v2.WINDOW)}
    out["v30"] = v30
    out["oracle"] = spa.spa_test(fam.extra["true_X"][:, :, w0 : w0 + n].reshape(H * m, n), boot())
    return out


def _evaluate_route_b(fam: world.Family, seen: world.Family, streams: seeds.Streams, scenario_id: str):
    """Route B's designated evaluation of a held-out family: route A's (e-value, forward record) on the ledger view,
    plus the prewhitened SPA test of record on the reserve window. In H12 the hedge-aware form runs on the world's
    own unhedged returns and K factors, and the 3.0 test on the true hedged returns is kept beside it."""
    ev = pipeline_v3.evaluate_family(seen)
    w0, n = pipeline_v2.WINDOW
    boot = lambda: streams.rng(seeds.BOOTSTRAP, fam.idx)
    extra = None
    if scenario_id == "H12":
        res = spa_prewhiten.spa_test_hedged(fam.extra["unhedged"], boot(), factors=fam.extra["factors"],
                                            window=pipeline_v2.WINDOW)
        H, m, _ = fam.X.shape
        oracle = spa.spa_test(fam.extra["true_X"][:, :, w0 : w0 + n].reshape(H * m, n), boot())
        extra = {"pw": res, "oracle": oracle}
    else:
        res = spa_prewhiten.spa_test(seen.X[:, :, w0 : w0 + n].reshape(-1, n), boot())
    ev.p_c, ev.p_l, ev.p_u, ev.B, ev.L, ev.spa = res.p_c, res.p_l, res.p_u, res.B, res.L, res
    ev.rw05 = spa.romano_wolf(res.tstat, res.tstar, 0.05)
    ev.extra["phi"] = res.phi
    return ev, extra


def run_replication(scenario_id: str, size_name: str, rep: int, params: dict, *, branch: int, sha: str,
                    size: world.Size | None = None, route_a: bool = False, route_b: bool = False) -> dict:
    """One replication of held-out world ``scenario_id`` with the set's parameters ``params``. ``size`` replaces
    the size's dimensions (tests only). ``route_a``: SIM_PREREG_v3's route A on set 1. No SPA is computed (neither
    candidate (i) nor W, so set 1 reveals nothing about them), candidate (ii) is reported, and the forward test
    enrols every family at freeze with simultaneous enrolments sharing γ equally (``pipeline_v3``). ``route_b``:
    route B on set 2. Everything is computed, with the one-sided prewhitened SPA (``spa_prewhiten``) as the test of
    record: plain everywhere, hedge-aware in H12, the 3.0 test on the true hedged returns beside it there."""
    if route_a and route_b:
        raise ValueError("a held-out run is route A or route B, not both")
    if (scenario_id, size_name) not in READY:
        raise ValueError(f"{scenario_id} at {size_name} is not a held-out run this module makes")
    t0 = time.time()
    scn = wh.base_scenario(scenario_id, params)
    size = size or world.SIZES[size_name]
    streams = seeds.Streams(sha, branch, scenario_id, size_name, rep)
    procs = {"i": screening.BatchBH(size.N), "ii": screening.EbhElond(size.N)}
    evals: list[pipeline.FamilyEval] = []
    rows, rare = [], {}
    for _, _, fams in wh.batches(scenario_id, params, size_name, streams, size):
        batch_evals = []
        for fam in fams:
            seen = as_seen(fam)
            if route_a:
                ev = pipeline_v3.evaluate_family(seen)
                if fam.extra.get("rare_event"):
                    rare[ev.idx] = True
                batch_evals.append(ev)
                continue
            if route_b:
                ev, extra = _evaluate_route_b(fam, seen, streams, scenario_id)
                if extra is not None:
                    rows.append(pipeline_v3._spa_row(fam, extra))
                if fam.extra.get("rare_event"):
                    rare[ev.idx] = True
                batch_evals.append(ev)
                continue
            ev = pipeline.evaluate_family(seen, streams)
            if scenario_id == "H12":
                res = _h12_tests(fam, streams, ev.spa)
                new = res["v31"]
                ev.p_c, ev.p_l, ev.p_u, ev.B, ev.L, ev.spa = new.p_c, new.p_l, new.p_u, new.B, new.L, new
                ev.rw05 = spa.romano_wolf(new.tstat, new.tstar, 0.05)
                rows.append(pipeline_v2._family_row(fam, res))
            if fam.extra.get("rare_event"):
                rare[ev.idx] = True
            batch_evals.append(ev)
        if route_a:
            dec = procs["ii"].step(np.array([e.E for e in batch_evals]))
            for e, rej in zip(batch_evals, dec.rejected):
                e.passed, e.admission = {"i": False, "ii": bool(rej)}, {"i": 0.0, "ii": dec.admission if rej else 0.0}
                e.rw_adm_null, e.rw_adm_any = {"i": False, "ii": False}, {"i": False, "ii": False}
        else:
            pipeline.decide_batch(batch_evals, procs)
        evals.extend(batch_evals)
    if route_a:
        forward = {"ii": pipeline_v3.forward_test(evals, "ii", size.N_F),
                   "all": pipeline_v3.forward_test(evals, None, size.N_F_all)}
    else:
        forward = {c: pipeline.forward_test(evals, c, size.N_F) for c in pipeline.CANDIDATES}
        if size_name in scn.e_all:
            forward["all"] = pipeline.forward_test(evals, None, size.N_F_all)
    out = pipeline.summarise(evals, scn, size, forward)
    if route_a:
        out = {k: v for k, v in out.items() if not k.startswith(pipeline_v3.DROP_PREFIXES)}
    if scenario_id == "H12" and route_b:
        out.update({k: v for k, v in pipeline_v3._spa_counts(rows).items() if k not in out})
    if route_b:                                # the family-level AR(1) coefficient the prewhitened test used
        out["mean_phi"] = float(np.mean([e.extra.get("phi", 0.0) for e in evals])) if evals else 0.0
    elif scenario_id == "H12" and not route_a:
        extra = pipeline_v2._spa_counts(rows)
        out.update({k: v for k, v in extra.items() if k not in out})
    if scenario_id in RARE:
        out["m10_den"] = len(rare)
        for key, fw in forward.items():
            out[f"m10_num_{key}"] = sum(1 for e, d in zip(fw["families"], fw["reject_day"]) if d >= 0 and e.idx in rare)
    out.update(scenario=scenario_id, size=size_name, rep=rep, branch=branch,
               kind="heldout-a" if route_a else ("heldout-b" if route_b else "heldout"),
               heldout_params=params, seconds=round(time.time() - t0, 2))
    return out
