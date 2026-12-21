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
  route B's scenario: candidate (i) and the SPA are computed. Until Protocol v4.0 C6 (the SPA repair) is specified it
  runs with 3.1's test, and its records then name that code. It is **not** in route A's plan.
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
from manhattan.stats import elond, eprocess, screening
from manhattan.stats.schedule import gamma

from . import pipeline, seeds, world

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
DROP_PREFIXES = ("m3_", "m4_", "rw_adm_any_", "m1_i_", "scr_rej_i_", "scr_false_i_", "m6_scr_num_i", "m11_")


def adopted(root: Path = prereg.ROOT) -> bool:
    """True once Ethan has committed SIM_PREREG_v3.md and PROTOCOL_v4.0.md with their hash record, and it verifies."""
    record = root / RECORD
    if not record.exists():
        return False
    names = {rel for _, rel in prereg.read_record(record)}
    return set(FILES) <= names and not prereg.verify(record, root)


def size_of(size_name: str) -> world.Size:
    return SIZES.get(size_name) or world.SIZES[size_name]


def scenario_of(scenario_id: str) -> world.Scenario:
    return SCENARIOS.get(scenario_id) or world.SCENARIOS[scenario_id]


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


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["verify"]:
        ok = adopted()
        print("simulation pre-registration v3 and Protocol v4.0: " + ("adopted, hashes verify" if ok else
              f"NOT adopted (no verifying {RECORD})"))
        return 0 if ok else 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
