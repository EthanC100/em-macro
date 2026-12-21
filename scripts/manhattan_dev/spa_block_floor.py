import sys, json, time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
import numpy as np
from manhattan.sim import world, seeds
from manhattan.stats import spa
SIZE = world.SIZES["STD"]
FLOORS = (5, 10, 20)
def one(args):
    sid, i, sha = args
    scn = replace(world.SCENARIOS[sid], id=f"LM-{sid}", pi1=0.0)
    st = seeds.Streams(sha, 0, scn.id, "STD", i)
    cm = world.common(scn, st)
    fam = world.make_family(scn, SIZE, st, cm, 0, 0, 0)
    d = fam.X[:, :, world.EXPLORE:world.HISTORY].reshape(-1, world.RESERVE)
    return [float(spa.spa_test(d, st.rng(seeds.BOOTSTRAP, 0), l_min=f).p_c) for f in FLOORS]
if __name__ == "__main__":
    n = int(sys.argv[1]); sha = seeds.prereg_hash(); t = time.time(); out = {}
    for sid in ("D07a", "D01", "D07b"):
        with ProcessPoolExecutor(4) as ex:
            ps = np.array(list(ex.map(one, [(sid, i, sha) for i in range(n)], chunksize=16)))
        out[sid] = {f"L_min={f}": {a: float((ps[:, j] <= a).mean()) for a in (0.2, 0.05, 0.01)} for j, f in enumerate(FLOORS)}
        out[sid]["n"] = n
        print(sid, json.dumps(out[sid]), round(time.time() - t), flush=True)
    json.dump(out, open(sys.argv[2], "w"), indent=1)
