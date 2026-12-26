"""Benchmark of the lagged screen and the contract-level stage on synthetic vendor-layout fixtures.

    OPENBLAS_NUM_THREADS=1 python -m manhattan.hte.bench_execution --target 100000 --workers 4 \\
        --contract-sample 120 --out results/manhattan_hte/execution_bench.json

Builds a synthetic store in the real vendor layout for 30 fictitious futures roots (12 commodity, 8 rates, 10 FX,
as HTE's synthetic panel), a vendor panel through the PIT windows, and runs the same workload four ways:

    synthetic_same_close   HTE as it was (lag 0, benchmark only): the published BENCHMARKS.md reference
    synthetic_lag1         the lagged screen on the synthetic generator
    vendor_lag1            the lagged screen on the vendor panel, domain-constant costs, roll legs
    vendor_lag1_contract   the same with contract-derived costs per row and asset (the default for real data)

then the contract-level stage (``contract_stage.evaluate``: whole contracts, ticks, rolls, fees, impact, the cap) on
an outcome-blind stride sample of the last run's computed representatives, and projects the wall time of one
million executables on an 8-core machine. Measured numbers and projections are kept apart in the output; a
projection is arithmetic on measured per-candidate CPU and a stated parallel efficiency, nothing more.

Synthetic only: no number here describes a market or a return.
"""
from __future__ import annotations

import argparse
import json
import os
import resource
import shutil
import tempfile
import time
from datetime import date
from pathlib import Path

import numpy as np

REFERENCE_1M = {"candidates": 1_024_272, "computed_simulations": 617_584,
                "source": "docs/manhattan/hte/BENCHMARKS.md section 2 (1M, 4 workers, same-close)"}


def _cpu() -> float:
    s = resource.getrusage(resource.RUSAGE_SELF)
    c = resource.getrusage(resource.RUSAGE_CHILDREN)
    return s.ru_utime + s.ru_stime + c.ru_utime + c.ru_stime


def _run(name, ws_root, bundles, panel, policy, workers, chunk, **kw) -> dict:
    from .runner import Runner, Workspace, reconcile
    if ws_root.exists():
        shutil.rmtree(ws_root)
    ws = Workspace(ws_root)
    reg = ws.registry()
    reg.submit(bundles)
    fr = reg.freeze()
    c0, t0 = _cpu(), time.perf_counter()
    r = Runner(ws, panel, policy, chunk_size=chunk, workers=workers, **kw)
    res = r.run()
    wall, cpu = time.perf_counter() - t0, _cpu() - c0
    rec = reconcile(ws, res["run_id"])
    tm = res.get("timings", r.timings)
    from . import store
    t = store.read_arrays(ws.run_dir(res["run_id"]) / "results.bin", res["results_sha256"])
    from .runner import S3
    computed = int((t["s3"] == S3["computed"]).sum())
    n = fr["n_candidates"]
    return {"name": name, "candidates": n, "computed_simulations": computed, "wall_s": wall, "cpu_s": cpu,
            "cpu_ms_per_candidate": 1000 * cpu / n, "timings": {k: v for k, v in tm.items()},
            "state": rec["state"], "violations": len(rec["violations"]), "run_id": res["run_id"],
            "execution": r.ident["execution"], "execution_detail": r.ident.get("execution_detail"),
            "_runner": r, "_table": t}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--target", type=int, default=10_000)
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--chunk", type=int, default=512)
    ap.add_argument("--contract-sample", type=int, default=60)
    ap.add_argument("--first-year", type=int, default=2009)
    ap.add_argument("--start", default="2010-01-04")
    ap.add_argument("--cores", type=int, default=8, help="cores of the projected machine")
    ap.add_argument("--efficiency", type=float, default=0.85,
                    help="assumed parallel efficiency on that machine (stated in the output)")
    ap.add_argument("--root", default=None)
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)

    from manhattan.execution_realism.fixtures import synthetic_costs
    from manhattan.marketdata import fixture_panels as FP
    from . import contract_stage as CS
    from . import data as D
    from . import vendor_panel as VP
    from . import workload as WL
    from .bench import _hardware
    from .policy import Policy

    root = Path(a.root) if a.root else Path(tempfile.mkdtemp(prefix="hte-exec-bench-"))
    out: dict = {"synthetic": True, "hardware": _hardware(), "target": a.target, "workers": a.workers,
                 "chunk": a.chunk, "use_restriction": "throughput measurement on synthetic vendor-layout fixtures; "
                                                      "no number here describes a market or a return"}
    roots = FP.production_roots()
    allr = [r for rs in roots.values() for r in rs]
    t0 = time.perf_counter()
    fs = FP.fixture_store(root / "store", allr, first_year=a.first_year, last_year=2020)
    t_store = time.perf_counter() - t0
    spec = VP.VendorPanelSpec(fs.source_id, tuple(VP.DomainSpec(d, tuple(f"SYN_{r}" for r in rs))
                                                  for d, rs in roots.items()),
                              date.fromisoformat(a.start), date(2019, 12, 31), fixture_seed=0)
    t0 = time.perf_counter()
    vpanel = VP.build(fs.vintages, spec, contracts=fs.contracts, fence=FP.FENCE)
    t_panel = time.perf_counter() - t0
    out["fixture"] = {"roots": {d: len(rs) for d, rs in roots.items()}, "store_build_s": t_store,
                      "panel_build_s": t_panel, "rows": int(vpanel.dates.size), "fence": vpanel.fence,
                      "evaluated_days": vpanel.fence - Policy().warmup, "reads": vpanel.provenance["reads"],
                      "timing": {d: t.as_dict() for d, t in vpanel.timing.items()},
                      "rolls": {d: int(vpanel.rolls(d).sum()) for d in vpanel.domains()},
                      "data_hash": vpanel.data_hash}
    # the synthetic panel with the same number of evaluated days, for a like-for-like comparison
    n_days = vpanel.fence + 0
    spanel = D.generate(D.PanelParams(n_days=n_days + 252, protected_days=252))
    bundles, scale = WL.build(a.target)
    costs = synthetic_costs(roots=tuple(allr))
    runs = [
        ("synthetic_same_close", spanel, Policy(execution_lag=0, benchmark_only=True), {}),
        ("synthetic_lag1", spanel, Policy(), {}),
        ("vendor_lag1", vpanel, Policy(capital=1e6), {}),
        ("vendor_lag1_contract", vpanel, Policy(capital=1e6), {"contract_costs": costs}),
    ]
    out["runs"] = []
    last = None
    for name, panel, pol, kw in runs:
        r = _run(name, root / f"ws-{name}", bundles, panel, pol, a.workers, a.chunk, **kw)
        last = r
        out["runs"].append({k: v for k, v in r.items() if not k.startswith("_")})
        print(json.dumps({k: out["runs"][-1][k] for k in ("name", "candidates", "computed_simulations",
                                                           "wall_s", "cpu_ms_per_candidate", "state")}), flush=True)
    # contract stage on an outcome-blind stride sample of the computed representatives (single process)
    from .runner import S3
    r, t = last["_runner"], last["_table"]
    comp = np.flatnonzero(t["s3"] == S3["computed"])
    k = min(a.contract_sample, comp.size)
    sample = comp[np.linspace(0, comp.size - 1, k).astype(np.int64)]
    markets = {}
    cb = CS.bench(r, sample, costs, domain_markets=markets)
    out["contract_stage"] = {"sample": int(k), "selection": "outcome-blind stride over the canonical order of "
                             "computed representatives", **cb}
    # projection (arithmetic on the measurements above)
    ref = REFERENCE_1M
    share_run = last["computed_simulations"] / last["candidates"]
    share = ref["computed_simulations"] / ref["candidates"]          # aliases grow with grid density
    screen_ms = last["cpu_ms_per_candidate"]
    same_ms = out["runs"][0]["cpu_ms_per_candidate"]
    cores, eff = a.cores, a.efficiency
    proj = {
        "assumptions": {"executables": ref["candidates"], "cores": cores, "parallel_efficiency": eff,
                        "representative_share": share, "representative_share_this_run": share_run,
                        "reference": ref["source"],
                        "screen_cpu_ms_per_candidate": screen_ms,
                        "contract_stage_s_per_representative": cb["mean_s"]},
        "screen_wall_h": ref["candidates"] * screen_ms / 1000 / (cores * eff) / 3600,
        "screen_same_close_wall_h": ref["candidates"] * same_ms / 1000 / (cores * eff) / 3600,
        "contract_stage_every_representative_wall_h":
            ref["candidates"] * share * cb["mean_s"] / (cores * eff) / 3600,
        "contract_stage_every_representative_wall_h_at_this_runs_share":
            ref["candidates"] * share_run * cb["mean_s"] / (cores * eff) / 3600,
        "contract_stage_cpu_h": ref["candidates"] * share * cb["mean_s"] / 3600,
        "slowdown_contract_vs_same_close_per_candidate": cb["mean_s"] * 1000 / same_ms,
        "slowdown_lagged_screen_vs_same_close": screen_ms / same_ms,
    }
    out["projection_1M"] = proj
    print(json.dumps({"contract_stage": out["contract_stage"], "projection_1M": proj}, indent=1), flush=True)
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps(out, indent=1, default=str) + "\n")
    if not a.root:
        shutil.rmtree(root, ignore_errors=True)
    return 0


if __name__ == "__main__":
    os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
    raise SystemExit(main())
