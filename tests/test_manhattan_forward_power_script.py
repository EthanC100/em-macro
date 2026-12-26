"""scripts/manhattan_dev/forward_power.py: the forward designs keep a valid form on a small slice of the harness."""
from __future__ import annotations

import importlib.util
from pathlib import Path

import numpy as np

from manhattan.sim import million_dryrun as M

SPEC = importlib.util.spec_from_file_location(
    "forward_power", Path(__file__).resolve().parents[1] / "scripts" / "manhattan_dev" / "forward_power.py")
FP = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(FP)


def test_designs_run_and_keep_wealth_non_negative_and_bets_predictable():
    fams_s = M.load_structure()[:10]
    S = np.zeros(len(fams_s))
    S[3] = 2.0
    timers = {k: 0.0 for k in ("generate", "stage_abc", "robustness", "eprocess", "spa", "forward")}
    fams = [M.run_family(i, f, S[i], 5, robustness=False, spa=False, timers=timers, keep=True)
            for i, f in enumerate(fams_s)]
    f = next(x for x in fams if x.enrolled)
    for name, d in FP.DESIGNS.items():
        w, g, _, _ = FP.design_paths(f, d)
        assert w.shape == (FP.W,) and g.shape == (FP.W,) and np.all(w >= 0), name
    # the plug-in bet before period t uses only periods before t: changing the last period changes no earlier wealth
    inp = FP.inputs(f.comps, 5)
    Y, bet = inp["Y"].copy(), inp["bet"]
    a = FP.wealth_plugin(Y, bet)
    Y[:, -1] += 5.0
    b = FP.wealth_plugin(Y, bet)
    assert np.allclose(a[:, :-1], b[:, :-1])
    out = FP.run_designs(fams, ["base", "daily_top3"])
    assert set(out) == {"base", "daily_top3"} and out["base"]["n"] == sum(x.enrolled for x in fams)
    summ = FP.summarise([out], ["base"])
    assert summ["base"]["null_enrolments"] == sum(1 for x in fams if x.enrolled and x.S == 0)
