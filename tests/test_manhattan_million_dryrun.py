"""The synthetic dry run of the staged million screen (manhattan/sim/million_dryrun.py): accounting, the stage rules
and the forward schedule, on a small slice of chat 02's census structure."""
from __future__ import annotations

import math

import numpy as np

from manhattan.sim import million_dryrun as M


def test_the_structure_is_chat_02s_census():
    fams = M.load_structure()
    assert len(fams) == 259
    assert sum(h["variants"] for f in fams for h in f["hypotheses"]) == 17205
    assert sum(h["variants"] * h["bindings_per_variant"] for f in fams for h in f["hypotheses"]) == 1000080
    assert {h["domain"] for f in fams for h in f["hypotheses"]} <= set(M.RATE)
    assert sum(M.planted_sharpe(fams) > 0) == sum(k for _, k in M.PLANTED)


def test_rho_min_and_the_alias_rule():
    assert abs(M.RHO_MIN - 0.25 / math.sqrt(252)) < 1e-12 and round(M.RHO_MIN, 4) == 0.0157
    rng = np.random.default_rng(0)
    base = rng.standard_normal(500)
    X = np.vstack([base, base + 0.01 * rng.standard_normal(500), rng.standard_normal(500),
                   base + 0.01 * rng.standard_normal(500)])
    keep = M.near_alias_groups(X, np.arange(4))
    assert keep.tolist() == [True, False, True, False]            # the earliest-registered founder is kept
    keep_rev = M.near_alias_groups(X, np.array([3, 2, 1, 0]))
    assert keep_rev.tolist() == [False, False, True, True]       # registration order, never performance, decides


def test_a_slice_accounts_for_every_executable_and_respects_the_schedule():
    fams = M.load_structure()[:12]
    rec = M.replication(fams, 3, robustness=True, spa=True)
    assert rec["stage_a"] + rec["stage_b"] + rec["stage_c"] + rec["survivors"] == rec["variants"]
    assert rec["robustness"]["equals_census"] and rec["robustness"]["executables_computed"] == rec["executables"]
    fw = rec["forward_one_enrolment"]
    assert fw["enrolled"] == rec["families_with_survivor"]
    assert fw["bar_min"] == fw["bar_max"]                         # one enrolment time: equal split, one bar
    assert fw["gamma_spent"] <= 0.9 + 1e-9
    st = rec["forward_staged_15_then_rest"]
    assert st["enrolled"] == fw["enrolled"] and st["gamma_spent"] == fw["gamma_spent"]
    assert rec["candidates_as_if_blind"]["i"]["rejected"] >= rec["candidates_as_if_blind"]["i"]["false"] >= 0
    again = M.replication(fams, 3, robustness=False, spa=False)
    assert again["survivors"] == rec["survivors"] and again["stage_b"] == rec["stage_b"]     # deterministic


def test_planted_skill_survives_stage_b_more_often_than_noise():
    rng = np.random.default_rng(1)
    T = M.T_X + M.T_R + M.T_F
    null = [M.make_hypothesis(rng, 40, "fx_daily", 0.0, T, 48) for _ in range(6)]
    skill = [M.make_hypothesis(rng, 40, "fx_daily", 2.0 / math.sqrt(252), T, 48) for _ in range(6)]
    share = lambda hs: np.mean([np.mean(h.rho >= M.RHO_MIN) for h in hs])
    assert share(skill) > 0.9 and share(null) < 0.6
