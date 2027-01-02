#!/usr/bin/env python3
"""Chat 02's families through chat 03's real-data screen, in rehearsal (synthetic vendor-layout data only).

    OPENBLAS_NUM_THREADS=1 python scripts/manhattan_families_rehearsal.py --root <dir outside the repo> \\
        [--density dense] [--workers 4] [--contract-limit 200]

It runs the steps of ``scripts/manhattan_real_screen.py --rehearsal`` (chat 03, PR #124) with one change: step 5
registers the bundles of ``manhattan.families.hte_bundles.convert`` (the ``--bundles`` input, 03-D17) instead of
HTE's synthetic workload. The screen runs in a child process of *this* script, so that the child imports the
converter and its templates; it is killed with SIGKILL after a third of pass A and resumed, and ``reconcile`` must
report ``closed`` with no violation. The contract stage then runs on up to ``--contract-limit`` representatives.

Needs chat 03's real-data path (PR #124). Nothing here reads licensed data; every number is synthetic and the report
holds counts, hashes, states and timings only.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def _rs():
    spec = importlib.util.spec_from_file_location("manhattan_real_screen", ROOT / "scripts" / "manhattan_real_screen.py")
    if spec is None or not (ROOT / "scripts" / "manhattan_real_screen.py").exists():
        raise SystemExit("needs chat 03's scripts/manhattan_real_screen.py (PR #124)")
    if "manhattan_real_screen" in sys.modules:
        return sys.modules["manhattan_real_screen"]
    m = importlib.util.module_from_spec(spec)
    sys.modules["manhattan_real_screen"] = m        # so that its pool workers can be pickled by reference
    spec.loader.exec_module(m)
    return m


def _child(a) -> int:
    from manhattan.families import hte_bundles  # noqa: F401  (registers the templates in this process)
    from manhattan.hte.runner import Runner, Workspace
    RS = _rs()
    panel = RS.load_panel(a.root)
    r = Runner(Workspace(a.root / "workspace"), panel, RS._policy(), chunk_size=a.chunk, workers=a.workers,
               contract_costs=RS.cost_model(panel), real_data=None)
    out = r.run()
    print(json.dumps({"run_id": out["run_id"], "closed": out.get("closed")}), flush=True)
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--density", default="dense")
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    ap.add_argument("--chunk", type=int, default=128)
    ap.add_argument("--contract-limit", type=int, default=200)
    ap.add_argument("--_child", action="store_true", help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    a.root = a.root.expanduser().resolve()
    if a._child:
        return _child(a)

    from manhattan.families import hte_bundles as HB
    from manhattan.hte.runner import Workspace, reconcile
    RS = _rs()
    a.rehearsal, a.target, a.no_kill, a.snapshot, a.instruments, a.authorization = True, 0, False, None, None, None
    a.retrieved, a.delay_minutes, a.delay_reference, a.owner_approval = None, None, "", ""
    rep = RS.Report(a.root, "rehearsal (chat 02 families)")
    t0 = time.time()
    RS.preflight(a, rep)
    ing = RS.snapshot_and_ingest(a, rep)
    panel = RS.load_panel(a.root) if (a.root / "panel.pkl").exists() else RS.build_panel(a, rep, ing)

    t = time.time()
    bundles, manifest = HB.convert(layout=HB.layout_of(panel), density=a.density)
    HB.write(bundles, manifest, a.root / "bundles")
    ws = Workspace(a.root / "workspace")
    reg = ws.registry()
    if len(reg) == 0:
        reg.submit(bundles)
        n = reg.freeze()["n_candidates"]
    else:
        n = len(reg.frozen())
    rep.step("5_register_chat02_bundles", time.time() - t, candidates=n, specs=len(bundles),
             families=manifest["families_converted"], not_converted=sum(manifest["not_converted"].values()),
             bundles_sha256=__import__("hashlib").sha256((a.root / "bundles" / "bundles.json").read_bytes()).hexdigest())

    child = [sys.executable, str(Path(__file__).resolve()), "--_child", "--root", str(a.root), "--workers",
             str(a.workers), "--chunk", str(a.chunk)]
    env = dict(os.environ, OPENBLAS_NUM_THREADS="1")
    t = time.time()
    chunks = max(1, n // a.chunk)
    p = subprocess.Popen(child, cwd=ROOT, env=env, start_new_session=True, stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE, text=True)
    while p.poll() is None and RS._completed(ws.log_path) < max(1, chunks // 3):
        time.sleep(0.2)
    killed = None
    if p.poll() is None:
        os.killpg(p.pid, signal.SIGKILL)
        p.wait()
        killed = RS._completed(ws.log_path)
    rep.step("6a_screen_until_killed", time.time() - t, after_completed_attempts=killed)
    t = time.time()
    q = subprocess.run(child, cwd=ROOT, env=env, capture_output=True, text=True)
    if q.returncode:
        raise SystemExit("screen failed:\n" + q.stderr[-4000:])
    out = json.loads(q.stdout.strip().splitlines()[-1])
    rec = reconcile(ws, out["run_id"])
    types = {}
    for ln in ws.log_path.read_text().splitlines():
        if ln.strip():
            k = json.loads(ln)["type"]
            types[k] = types.get(k, 0) + 1
    rep.step("6b_screen_resumed", time.time() - t, run_id=out["run_id"], state=rec["state"],
             violations=len(rec["violations"]), attempts_interrupted=types.get("attempt_interrupted", 0))
    if rec["state"] != "closed" or rec["violations"]:
        raise SystemExit(f"reconcile: {rec['state']} with {len(rec['violations'])} violations")
    RS.contract(a, rep, out)
    rep.data["wall_seconds"] = round(time.time() - t0, 1)
    d = rep.write()
    print(json.dumps({"report": str(d / "report.md"), "wall_seconds": rep.data["wall_seconds"],
                      "state": rec["state"], "candidates": n}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
