"""Chat 04: chat 01's synthetic million-screen dry run (manhattan/sim/million_dryrun.py, stages (a)-(c) of
manhattan/screen/stages.py; claude/m01-sim-recovery @ 8f9c602e) on chat 02's current census (claude/m02-families).

Synthetic returns only: the census gives the structure (families, hypotheses, variants, bindings) and nothing else.

    # 1. the structure, from chat 02's branch (its census, dense, m02-bind/1)
    PYTHONPATH=<m02 worktree> python scripts/manhattan_dev/m04_dryrun_census.py structure --out <dir>
    # 2. the dry run, on chat 01's code
    PYTHONPATH=<m01 worktree> python scripts/manhattan_dev/m04_dryrun_census.py run --dir <dir> --reps 10 --full-rep

The screen input is the census minus the families that are not HTE-servable (02-D24: B7-F270, "long-history
engine"). Both counts are written, so the W3 check (the screen sees exactly the executables counted) is explicit.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import resource
import sys
import time
from pathlib import Path

NOT_SCREENED = {"B7-F270": "02-D24: return seasonality needs years of history (long-history engine), not HTE"}


def structure(out: Path) -> dict:
    from manhattan.families import catalogue as C
    from manhattan.families import census as N
    from manhattan.families import hte_bundles as HB
    doc = C.with_density(N.merged(C.load(HB.LATEST)), "dense")
    c = N.census(doc)
    fams, ids_all, ids_screen = [], [], []
    parents = {f["key"]: f.get("parent") for f in doc["families"]}
    for row in c["rows"]:
        k = row["key"]
        m = c["mapping"][k]
        hyps = [{"variants": h["variants"], "bindings_per_variant": h["bindings_per_variant"], "domain": h["domain"],
                 "kind": h["kind"], "universe": h["universe"], "executables": h["executables"],
                 "executables_sha256": h["executables_sha256"]} for h in m["hypotheses"]]
        f = {"key": k, "family": m["family"], "batch": int(k[1:k.index("-")]), "domain": row["domain"],
             "parent": parents.get(k), "hypotheses": hyps}
        ids_all.append((k, [h["executables_sha256"] for h in hyps]))
        if k in NOT_SCREENED:
            continue
        fams.append(f)
        ids_screen.append((k, [h["executables_sha256"] for h in hyps]))
    tot = c["totals"]
    screened = sum(h["executables"] for f in fams for h in f["hypotheses"])
    doc_out = {"source": f"chat 02 census at catalogue sha256 {c['catalogue_sha256']}, dense, {c['mapping_version']}",
               "census_totals": tot, "not_screened": NOT_SCREENED,
               "screen_input": {"families": len(fams), "hypotheses": sum(len(f["hypotheses"]) for f in fams),
                                "variants": sum(h["variants"] for f in fams for h in f["hypotheses"]),
                                "executables": screened,
                                "executables_sha256": hashlib.sha256(json.dumps(ids_screen).encode()).hexdigest()},
               "census_executables_sha256": hashlib.sha256(json.dumps(ids_all).encode()).hexdigest(),
               "families": fams}
    out.mkdir(parents=True, exist_ok=True)
    (out / "structure.json").write_text(json.dumps(doc_out, indent=1), encoding="utf-8")
    return doc_out


def run(d: Path, reps: int, full_rep: bool, first_seed: int) -> dict:
    from manhattan.sim import million_dryrun as MD
    s = json.loads((d / "structure.json").read_text(encoding="utf-8"))
    families = s["families"]
    out = {"note": "synthetic data only; chat 01's million_dryrun at 8f9c602e on chat 02's census structure",
           "screen_input": s["screen_input"], "census_totals": s["census_totals"], "reps": []}
    t0 = time.time()
    for r in range(reps):
        out["reps"].append(MD.replication(families, first_seed + r, robustness=False))
        print(f"rep {r}: {out['reps'][-1]['wall_seconds']} s", file=sys.stderr)
    if full_rep:
        out["full"] = MD.replication(families, first_seed - 1, robustness=True)
    out["wall_seconds_total"] = round(time.time() - t0, 1)
    out["max_rss_mb"] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1)
    (d / "dryrun.json").write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["structure", "run"])
    ap.add_argument("--out", type=Path)
    ap.add_argument("--dir", type=Path)
    ap.add_argument("--reps", type=int, default=10)
    ap.add_argument("--full-rep", action="store_true")
    ap.add_argument("--first-seed", type=int, default=20261222)
    a = ap.parse_args(argv)
    if a.what == "structure":
        s = structure(a.out)
        print(json.dumps({k: s[k] for k in ("census_totals", "screen_input", "not_screened")}, indent=1))
    else:
        r = run(a.dir, a.reps, a.full_rep, a.first_seed)
        print(json.dumps({k: r[k] for k in ("wall_seconds_total", "max_rss_mb")}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
