"""Development experiment: the family-level one-sided prewhitening of manhattan/stats/spa_prewhiten.py (route B,
Protocol v4.0 draft C6), plain and hedge-aware. Synthetic, development worlds only; decides nothing.

    PYTHONPATH=. python scripts/manhattan_dev/spa_prewhiten_family.py 4000 2000 out.json

Plain form: families without an edge from the D07a, D01 and D07b worlds; 3.1 test against the prewhitened test.
Hedge-aware form: families without an edge from the D11 world and the D07ah twin world (D07a's serial correlation
with D11's estimated hedge); 3.1 hedge-aware test against the prewhitened hedge-aware test. Same block draws.
"""
from __future__ import annotations

import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

import numpy as np

from manhattan.sim import pipeline_v2, seeds, world
from manhattan.stats import spa, spa_hedged, spa_prewhiten

SIZE = world.SIZES["STD"]


def one(args):
    sid, i, sha = args
    hedged = sid in ("D11", "D07ah")
    base = pipeline_v2.scenario(sid) if hedged else world.SCENARIOS[sid]
    scn = replace(base, id=f"PF-{sid}", pi1=0.0)
    st = seeds.Streams(sha, 0, scn.id, "STD", i)
    cm = world.common(scn, st)
    fam = world.make_family(scn, SIZE, st, cm, 0, 0, 0)
    rng = lambda: st.rng(seeds.BOOTSTRAP, 0)
    if not hedged:
        d = fam.X[:, :, world.EXPLORE:world.HISTORY].reshape(-1, world.RESERVE)
        return [float(spa.spa_test(d, rng()).p_c), float(spa_prewhiten.spa_test(d, rng()).p_c)]
    r, C = pipeline_v2.unhedged(fam, st, cm)
    w = pipeline_v2.WINDOW
    return [float(spa_hedged.spa_test(r, rng(), factors=C, window=w).p_c),
            float(spa_prewhiten.spa_test_hedged(r, rng(), factors=C, window=w).p_c)]


def main(n_plain: int, n_hedged: int, path: str) -> None:
    sha = seeds.prereg_hash()
    t0 = time.time()
    jobs = [(s, i, sha) for s in ("D07a", "D01", "D07b") for i in range(n_plain)]
    jobs += [(s, i, sha) for s in ("D11", "D07ah") for i in range(n_hedged)]
    with ProcessPoolExecutor(3) as ex:
        res = list(ex.map(one, jobs, chunksize=8))
    by = {}
    for (s, _, _), r in zip(jobs, res):
        by.setdefault(s, []).append(r)
    out = {"n_plain": n_plain, "n_hedged": n_hedged, "size": {}}
    for s, rows in by.items():
        p = np.array(rows)
        out["size"][s] = {m: {str(a): float((p[:, j] <= a).mean()) for a in (0.2, 0.05, 0.01)}
                          for j, m in enumerate(("3.1", "prewhitened (family φ⁺)"))}
    out["seconds"] = round(time.time() - t0)
    json.dump(out, open(path, "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main(int(sys.argv[1]), int(sys.argv[2]), sys.argv[3])
