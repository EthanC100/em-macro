"""The held-out worlds and parameter sets (SIM_PREREG §3.2, §8.2; SIM_PREREG_v2 §3.2).

Every world here is built from **hand-made** parameters. No test builds a world from a held-out set's draws, and no
test runs a method on a held-out world: that belongs to a tagged confirmation run (SIM_PREREG §8.1(4)). The set
draws are tested on made-up hashes only."""
from __future__ import annotations

import dataclasses
import math

import numpy as np
import pytest

from manhattan.sim import heldout_params as hp
from manhattan.sim import run, runlog, seeds, world
from manhattan.sim import world_heldout as wh

FAKE1, FAKE2 = "ab" * 32, "cd" * 32
TINY = world.Size("TINY", 4, 2, 2, 2, 3, 6, 12)

HAND = {
    "H01": {"w_c": 0.45, "mirror_share": 1.0, "mirror_r": 0.8},
    "H02a": {"H": 10}, "H02b": {"H": 5}, "H02c": {"rho": 0.08, "k": hp.staleness_weight(0.08)},
    "H03": {"calm_stay": 300.0, "stress_stay": 100.0, "stress_vol": 2.5},
    "H04": {"episodes_per_decade": 3, "episode_days": 40, "w_c_stress": 0.8, "stress_vol": 3.0, "share_plus": 0.75},
    "H05": {"K": 3, "pi1": 0.05},
    "H06": {"retention_B": 0.3, "half_life_B": 4.0, "half_life_C": 1.5},
    "H07": {},
    "H08m": {"share": 1.0, "J": 25.0, "expected_crashes": 2.0},
    "H08x": {"share": 1.0, "J": 200.0, "expected_crashes": 0.5},
    "H09": {"late_share": 0.4, "late_years": 3.0, "loss_years": 3.0},
    "H10": {"missing": 0.03, "gap_days": 3, "revised": 0.03, "stopped": 0.5, "final_loss": 10.0},
    "H12": {"K": 2, "factor_sharpe": [0.5, 0.2], "factor_corr": 0.3, "beta_annual_sd": 0.2,
            "constant_beta_share": 0.5},
}
HAND["H11"] = {"H01": HAND["H01"], "H05": dict(HAND["H05"], K=2), "H06": HAND["H06"], "H10": HAND["H10"]}


def streams(sid, rep=0):
    return seeds.Streams(FAKE1, seeds.DEVELOPMENT, sid, "STD", rep)


def family(sid, p=None, idx=0, freeze=0, pi1=None, rep=0, size=TINY, partner=None):
    p = HAND[sid] if p is None else p
    scn = wh.base_scenario(sid, p)
    if pi1 is not None:
        scn = dataclasses.replace(scn, pi1=pi1)
    st = streams(sid, rep)
    cm = wh.common(sid, p, scn, st)
    return wh.make_family(sid, p, scn, size, st, cm, idx, 0, freeze, size.B, partner), cm


def lag1(x):
    x = x - x.mean()
    return float((x[1:] * x[:-1]).mean() / (x * x).mean())


# ------------------------------------------------------------------ parameter sets

def test_sets_are_deterministic_and_inside_their_ranges():
    for k in (1, 2, 3):
        a, b = hp.heldout_set(k, FAKE1, FAKE2), hp.heldout_set(k, FAKE1, FAKE2)
        assert a == b
        assert set(a) == set(hp.ORDER) | {"H12"}
        assert 0.3 <= a["H01"]["w_c"] <= 0.6 and 0.2 <= a["H01"]["mirror_share"] <= 0.5 and 0.6 <= a["H01"]["mirror_r"] <= 0.9
        assert 5 <= a["H02a"]["H"] <= 21 and 2 <= a["H02b"]["H"] <= 21
        assert 0.03 <= a["H02c"]["rho"] <= 0.10
        assert 500 <= a["H03"]["calm_stay"] <= 1500 and 60 <= a["H03"]["stress_stay"] <= 250 and 2 <= a["H03"]["stress_vol"] <= 3
        h4 = a["H04"]
        assert h4["episodes_per_decade"] in (1, 2, 3) and 20 <= h4["episode_days"] <= 60
        assert 0.7 <= h4["w_c_stress"] <= 0.9 and 2 <= h4["stress_vol"] <= 4 and 0.5 <= h4["share_plus"] <= 1.0
        assert a["H05"]["K"] in (10, 30, 100) and 0.01 <= a["H05"]["pi1"] <= 0.05
        assert a["H06"]["retention_B"] in (0.3, 0.7) and 3 <= a["H06"]["half_life_B"] <= 6 and 1 <= a["H06"]["half_life_C"] <= 2
        assert 0.05 <= a["H08m"]["share"] <= 0.2 and 15 <= a["H08m"]["J"] <= 40
        assert 0.05 <= a["H08x"]["share"] <= 0.2 and 100 <= a["H08x"]["J"] <= 400 and a["H08x"]["expected_crashes"] < 1
        assert 0.2 <= a["H09"]["late_share"] <= 0.4 and 2 <= a["H09"]["late_years"] <= 5 and 2 <= a["H09"]["loss_years"] <= 5
        h10 = a["H10"]
        assert 0.01 <= h10["missing"] <= 0.05 and 1 <= h10["gap_days"] <= 5 and 0.02 <= h10["revised"] <= 0.05
        assert 0.01 <= h10["stopped"] <= 0.03 and 5 <= h10["final_loss"] <= 20
        assert a["H11"]["H05"]["K"] == 10 and a["H11"]["H01"] == a["H01"] and a["H11"]["H10"] == a["H10"]
        h12 = a["H12"]
        assert h12["K"] in (1, 2, 3, 4) and len(h12["factor_sharpe"]) == h12["K"]
        assert all(0 <= s <= 0.8 for s in h12["factor_sharpe"]) and 0 <= h12["factor_corr"] <= 0.5
        assert 0.05 <= h12["beta_annual_sd"] <= 0.4 and 0 <= h12["constant_beta_share"] <= 0.5
    assert hp.heldout_set(1, FAKE1, FAKE2) != hp.heldout_set(2, FAKE1, FAKE2)


def test_h12_draws_do_not_depend_on_version_1_and_back():
    assert hp.heldout_set(1, FAKE1, FAKE2)["H12"] == hp.heldout_set(1, "ef" * 32, FAKE2)["H12"]
    a, b = hp.heldout_set(1, FAKE1, FAKE2), hp.heldout_set(1, FAKE1, "ef" * 32)
    assert {k: v for k, v in a.items() if k != "H12"} == {k: v for k, v in b.items() if k != "H12"}


def test_staleness_weight_gives_the_autocorrelation():
    for rho in (0.0, 0.03, 0.07, 0.10, 0.4):
        k = hp.staleness_weight(rho)
        assert 0 <= k < 0.5
        assert k * (1 - k) / ((1 - k) ** 2 + k * k) == pytest.approx(rho, abs=1e-12)


# ------------------------------------------------------------------ the worlds

@pytest.mark.parametrize("sid", wh.ALL)
def test_every_world_builds_families_the_pipeline_can_read(sid):
    fam, _ = family(sid, pi1=0.5 if sid not in ("H07",) else None)
    H, m, days = fam.X.shape
    assert (H, m) == (TINY.H, TINY.m) and days == wh.CALENDAR
    assert np.all(np.isfinite(fam.X))
    assert fam.theta.shape == fam.theta_fwd.shape == (H, m)
    assert isinstance(fam.reserve_null, bool) and isinstance(fam.forward_null, bool)
    assert math.isfinite(fam.true_sharpe_f)


@pytest.mark.parametrize("sid", wh.ALL)
def test_batches_follow_the_programme_at_every_pre_registered_size(sid):
    size = wh.SIZES_OF[sid][0]
    st = seeds.Streams(FAKE1, seeds.DEVELOPMENT, sid, size, 0)
    b, fz, fams = next(wh.batches(sid, HAND[sid], size, st))
    assert b == 0 and fz == 0 and world.SIZES[size].nb_lo <= len(fams) <= world.SIZES[size].nb_hi
    with pytest.raises(ValueError):
        next(wh.batches(sid, HAND[sid], "LONG" if "LONG" not in wh.SIZES_OF[sid] else "XL", st))


def test_h01_mirror_pairs_and_signs():
    st = streams("H01")
    _, _, fams = next(wh.batches("H01", HAND["H01"], "STD", st))
    a, b = fams[0], fams[1]
    assert b.extra["mirror_of"] == a.idx
    assert np.corrcoef(a.extra["g"], b.extra["g"])[0, 1] == pytest.approx(-0.8, abs=0.05)
    assert wh.base_scenario("H01", HAND["H01"]).weights[0] == 0.45
    assert sum(wh.base_scenario("H01", HAND["H01"]).weights) == pytest.approx(1.0)


def test_h02_staleness_and_overlap():
    fb, _ = family("H02b", pi1=0.0)
    assert lag1(fb.X[0, 0]) > 0.6                    # a 5-day average: lag-1 autocorrelation 0.8
    fc, _ = family("H02c", pi1=0.0)
    assert lag1(fc.X[0, 0]) == pytest.approx(0.08, abs=0.03)
    fa, _ = family("H02a", pi1=0.0)
    assert abs(lag1(fa.X[0, 0])) < 0.05              # fresh marks: no serial correlation
    assert lag1(fa.X[0, 0] ** 2) > 0.05              # but an exposure with memory
    assert np.mean(fa.X ** 2) == pytest.approx(1.0, rel=0.1)


def test_h03_stress_has_no_edge_and_higher_volatility():
    fam, cm = family("H03", pi1=1.0)
    path = fam.extra["theta_path"]
    stress = cm.stress[: path.shape[2]]
    assert stress.any() and (~stress).any()
    assert np.all(path[:, :, stress] <= 0)
    assert np.std(fam.X[0, 0, stress]) > 1.8 * np.std(fam.X[0, 0, ~stress])


def test_h04_episodes_raise_the_common_weight():
    _, cm = family("H04")
    assert cm.stress.sum() == pytest.approx(round(3 * wh.CALENDAR / world.T_END) * 40, rel=0.3)
    assert set(np.unique(cm.w_c)) <= {0.05, 0.8}


def test_h05_selects_on_exploration_and_reserve():
    scn = wh.base_scenario("H05", HAND["H05"])
    assert scn.select_k == 3 and scn.select_days == world.HISTORY and scn.pi1 == 0.05


def test_h06_classes_and_decay():
    seen = set()
    for idx in range(30):
        fam, _ = family("H06", idx=idx, pi1=1.0)
        mech = fam.extra["mech"]
        seen.add(mech)
        if fam.has_edge and mech == 0:
            assert np.allclose(fam.theta_fwd[fam.theta > 0], fam.theta[fam.theta > 0])
        if fam.has_edge and mech == 1:
            assert np.all(fam.theta_fwd[fam.theta > 0] < 0.3 * fam.theta[fam.theta > 0] + 1e-12)
    assert seen == {0, 1, 2}


def test_h07_edges_and_nulls():
    fam, _ = family("H07")
    assert np.all(fam.theta >= -0.4) and fam.theta.min() < 0


def test_h08_rare_events_have_zero_mean_and_are_forward_null():
    fam, _ = family("H08m", pi1=0.0)
    assert fam.extra["rare_event"] and fam.forward_null and not fam.has_edge
    assert fam.extra["crash_prob"] == pytest.approx(2.0 / fam.n_forward)
    p = fam.extra["crash_prob"]
    assert (-25.0 + p * 25.0) * p + p * 25.0 * (1 - p) == pytest.approx(0.0)      # the expected daily effect
    assert len(fam.extra["crash_days"]) >= 1
    edge_fam, _ = family("H08m", pi1=1.0)
    assert "rare_event" not in edge_fam.extra


def test_h09_late_lost_and_not_cheap():
    late = lost = cheap = 0
    for idx in range(40):
        fam, _ = family("H09", idx=idx, pi1=1.0, size=world.Size("T", 4, 2, 2, 2, 2, 6, 12))
        cheap += fam.extra["cheap"]
        if "edge_start" in fam.extra:
            late += 1
            assert fam.extra["edge_start"] == fam.freeze + 3 * world.YEAR
            assert np.all(fam.extra["theta_path"][:, :, world.HISTORY : world.HISTORY + 3 * world.YEAR] <= 0)
        if "edge_end" in fam.extra:
            lost += 1
    assert late > 0 and lost > 0 and 0 < cheap < 40


def test_h10_artefacts():
    fam, _ = family("H10", pi1=0.0)
    share = fam.extra["missing"].mean()
    assert 0.01 < share < 0.06
    stopped = fam.extra["stop_day"] >= 0
    assert stopped.any()
    h, v = map(int, np.argwhere(stopped)[0])
    s = int(fam.extra["stop_day"][h, v])
    assert fam.X[h, v, s] == -10.0 and np.all(fam.X[h, v, s + 1 :] == 0)
    assert fam.extra["revision"][fam.extra["revision"] != 0].mean() == pytest.approx(0.1, abs=0.08)


def test_h12_several_factors_are_hedged():
    fam, cm = family("H12", pi1=0.0)
    assert cm.factors.shape == (2, wh.CALENDAR)
    assert np.corrcoef(cm.factors)[0, 1] == pytest.approx(0.3, abs=0.05)
    assert fam.extra["beta"].shape[:2] == (TINY.H, 2)
    # the hedged returns keep little of the factors once the rolling window has filled
    res = fam.X[:, :, 1000:].reshape(-1, fam.X.shape[2] - 1000)
    C = cm.factors[:, 1000 : 1000 + res.shape[1]]
    assert max(abs(np.corrcoef(r, c)[0, 1]) for r in res for c in C) < 0.2


def test_new_streams_do_not_collide_with_development_streams():
    assert min(wh.S_SIGN, wh.S_H12, wh.S_H07) >= 100
    assert max(seeds.PROGRAMME, seeds.ESTIMATE) < 100


def test_runner_still_refuses_held_out_scenarios(tmp_path):
    with pytest.raises((SystemExit, runlog.HeldOutRefused)):        # no tag manhattan-sim-confirm-1 here
        run.run_scenario("H01", "STD", 1, label="test", confirm=1, out=tmp_path, quiet=True)
    with pytest.raises((SystemExit, runlog.HeldOutRefused)):
        run.run_scenario("H12", "STD", 1, label="test", confirm=1, out=tmp_path, quiet=True, prereg_version="v2")


def test_development_code_hashes_do_not_include_the_held_out_files():
    for files in (run.CODE_FILES, run.CODE_FILES_HB, run.CODE_FILES_V2, run.CODE_FILES_V2_HB):
        assert "manhattan/sim/world_heldout.py" not in files and "manhattan/sim/heldout_params.py" not in files


# ------------------------------------------------------------------ the held-out runner (STD and LONG)
# Code checks only: hand-made parameters, a made-up hash, a programme of 4 batches of 2 families, and no metric's
# value is looked at. No held-out set's draws are used.

from manhattan.sim import pipeline_heldout as ph  # noqa: E402

SMALL = world.Size("SMALL", 4, 2, 2, 2, 3, 6, 12)


def test_the_ledger_view_of_gaps_and_revisions():
    fam, _ = family("H10", pi1=0.0)
    seen = ph.as_seen(fam)
    H = world.HISTORY
    assert np.array_equal(seen.X[:, :, :H], fam.X[:, :, :H])                  # history: final values
    miss = fam.extra["missing"][:, :, H:].copy()
    miss[:, :, -1] = False
    assert np.all(seen.X[:, :, H:][miss] == 0)                                # nothing on a day missing at its due time
    lagged = fam.X[:, :, H:] - fam.extra["revision"][:, :, H:]                # values stored at the lag
    assert np.allclose(seen.X[:, :, H:].sum(axis=2), lagged.sum(axis=2))      # every gap's return enters, once
    assert ph.as_seen(family("H01")[0]).X is not None and "missing" not in family("H01")[0].extra


@pytest.mark.parametrize("sid", ["H01", "H08m", "H10", "H12"])
def test_a_held_out_replication_runs_the_development_pipeline(sid):
    p = HAND[sid] if sid != "H01" else dict(HAND["H01"], mirror_share=0.5)
    out = ph.run_replication(sid, "STD", 0, p, branch=seeds.DEVELOPMENT, sha=FAKE1, size=SMALL)
    assert out["kind"] == "heldout" and out["n_families"] == 8 and out["heldout_params"] == p
    assert "m1_i_b4" in out and "m2_ii_y10" in out and "m3_p0.05_num" in out
    if sid in ph.RARE:
        assert "m10_den" in out and "m10_num_ii" in out and "m10_num_all" in out
    if sid == "H12":
        assert out["v31_p0.05_num"] == out["m3_p0.05_num"] and "oracle_p0.05_num" in out


def test_held_out_routing_has_its_own_code_identity():
    assert run.route("H01", "STD", "v1") == run.route("H12", "STD", "v2") == "heldout"
    assert run.route("D01", "STD", "v2") == "v1" and run.route("D11", "STD", "v2") == "v2"
    for f in ("manhattan/sim/world_heldout.py", "manhattan/sim/heldout_params.py", "manhattan/sim/pipeline_heldout.py"):
        assert f in run.CODE_FILES_HELDOUT
    assert set(run.CODE_FILES_V2) <= set(run.CODE_FILES_HELDOUT)
    assert run.code_hash("STD", version="heldout") != run.code_hash("STD", version="v2")
    assert run.reps_path("H01", "STD", 1, version="heldout").parent.parent.name == "heldout"
    assert run.is_heldout("H12") and run.is_heldout("H01") and not run.is_heldout("D11")


def test_hb_held_out_runs_are_refused_as_not_built(tmp_path, monkeypatch):
    """With the tag guard bypassed (as if on the tagged commit) an HB held-out run still stops before any
    replication; the set's values are replaced by hand-made ones so no set is drawn."""
    from manhattan.sim import heldout_params
    monkeypatch.setattr(runlog, "check_heldout", lambda *a, **k: None)
    monkeypatch.setattr(heldout_params, "heldout_set", lambda k, a, b: dict(HAND, H12=HAND["H12"]))
    from manhattan.sim import pipeline_v3, v3_guard
    monkeypatch.setattr(pipeline_v3, "adopted", lambda root=None: True)          # route A, as on the adopted commit
    monkeypatch.setattr(v3_guard, "not_at_head", lambda root=None: [])
    with pytest.raises(SystemExit, match="HB are not built"):
        run.run_scenario("H09", "HB", 400, confirm=1, out=tmp_path, quiet=True, prereg_version="v3")
    with pytest.raises(SystemExit, match="refused"):                             # version 1's pipeline: never (B1)
        run.run_scenario("H09", "HB", 400, confirm=1, out=tmp_path, quiet=True)
    end = runlog.read(tmp_path / "runs.jsonl")
    assert end[0]["options"]["heldout_params"] == HAND["H09"] and end[1]["status"] == "failed"
    assert end[-1]["status"] == "refused" and "pre-registration v1" in end[-1]["reason"]     # B1: logged, refused
    assert not (tmp_path / "heldout").exists()


def test_held_out_criteria_follow_the_pre_registrations():
    assert ph.required_criteria("H01", "STD") == ["V1", "V2", "V3", "V4", "V5"]
    assert ph.required_criteria("H05", "STD") == ["V2"]                     # V1 and V4 exempt: contaminated reserve
    assert ph.required_criteria("H08x", "STD") == ["V9"]
    assert ph.required_criteria("H08m", "STD") == ["V1", "V2", "V4", "V9"]
    assert ph.required_criteria("H12", "STD") == ["V1", "V2", "V3", "V4"]
    assert ph.required_criteria("H09", "HB") == ["V6", "V7", "V8", "V12"]
    assert ph.required_criteria("H11", "LONG") == ["V2"]
    p = ph.plan()
    assert len(p) == 21 and sum(z == "STD" for _, z in p) == 13 and sum(z == "HB" for _, z in p) == 7
    assert set(ph.READY) == {(s, z) for s, z in p if z != "HB"}


# ------------------------------------------------------------------ the held-out report

def test_the_held_out_report_reads_set_k_and_summarises_by_component(tmp_path, monkeypatch):
    """Records made by the runner on a programme of 8 families (STD patched to that size for this test), with
    hand-made parameters and a made-up hash, filed as set 1; the report must read them, call them pilots and
    group the required rows by component."""
    import json as _json
    from manhattan.sim import report_heldout as rh
    monkeypatch.setitem(world.SIZES, "STD", SMALL)
    for sid, reps in (("H08m", 3), ("H12", 2)):
        path = run.reps_path(sid, "STD", seeds.confirmation_branch(1), tmp_path, "heldout")
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w") as f:
            for r in range(reps):
                rec = ph.run_replication(sid, "STD", r, HAND[sid], branch=1, sha=FAKE1)
                rec["code"] = run.code_hash("STD", version="heldout")
                f.write(_json.dumps(rec, default=float) + "\n")
    text, summary = rh.build(1, tmp_path)
    assert text.startswith("# Manhattan simulation, confirmation run 1: held-out report")
    assert "**Incomplete" in text and summary["complete"] is False
    assert "### H08m at STD (3 of 2000 replications)" in text and "### H12 at STD (2 of 2000 replications)" in text
    assert "### H01 at STD" in text and "No records on file" in text and "Not built" in text
    assert "M10" in text and "hedge-aware test (3.1): SPA size at 0.05" in text
    comp = summary["components"]
    assert set(comp) == set(rh.COMPONENTS)
    assert comp["screening, candidate (ii)"].get("pilot", 0) > 0 and comp["within-family SPA test"].get("pilot", 0) > 0
    assert summary["failures"] == 0                         # pilots decide nothing
    other = rh.build(2, tmp_path)[1]
    assert other["runs"] == {}                              # set 2's branch has no records


def test_components_of_rows():
    from manhattan.sim import report_heldout as rh
    from manhattan.sim.metrics import Row
    mk = lambda c, w: Row("M", w, 0, 0, 0, 1, "mean", c, "", True, "pass")
    assert rh.components_of(mk("V1", "screening FDR, candidate (ii), batch 10")) == ["screening, candidate (ii)"]
    assert rh.components_of(mk("V4", "linked average error, candidate (i) (3 families passed)")) == ["screening, candidate (i)"]
    assert rh.components_of(mk("V2", "forward FDR, enrolment by E-ALL, year 3")) == ["forward test, E-ALL"]
    assert rh.components_of(mk("V3", "SPA size at 0.05")) == ["screening, candidate (i)", "within-family SPA test"]


# ------------------------------------------------------------------ route A of simulation pre-registration v3 (set 1)

def test_route_a_held_out_runs_compute_no_spa_and_enrol_every_family(monkeypatch):
    out = ph.run_replication("H08m", "STD", 0, HAND["H08m"], branch=seeds.DEVELOPMENT, sha=FAKE1, size=SMALL, route_a=True)
    assert out["kind"] == "heldout-a" and out["fwd_enrolled_all"] == out["n_families"] == 8
    assert not [k for k in out if k.startswith(("m3_", "m4_", "m1_i_", "v31_", "oracle_"))]
    assert "m10_num_all" in out and "m2_all_y10" in out and "m1_ii_b4" in out
    h12 = ph.run_replication("H12", "STD", 0, HAND["H12"], branch=seeds.DEVELOPMENT, sha=FAKE1, size=SMALL, route_a=True)
    assert not [k for k in h12 if k.startswith(("v31_", "oracle_", "m3_"))]
    assert run.route("H01", "STD", "v3") == "heldout-a" and run.route("H01", "STD", "v2") == "heldout"
    assert "manhattan/sim/pipeline_v3.py" in run.CODE_FILES_HELDOUT_A
    assert run.code_hash("STD", version="heldout-a") != run.code_hash("STD", version="heldout")


def test_route_a_held_out_runs_need_the_adopted_pre_registration(tmp_path, monkeypatch):
    monkeypatch.setattr(runlog, "check_heldout", lambda *a, **k: None)          # as if on the tagged commit
    with pytest.raises(SystemExit, match="adopted"):
        run.run_scenario("H01", "STD", 2000, confirm=1, prereg_version="v3", out=tmp_path, quiet=True)


def test_the_route_a_held_out_report(tmp_path, monkeypatch):
    import json as _json
    from manhattan.sim import report_heldout as rh
    monkeypatch.setitem(world.SIZES, "STD", SMALL)
    path = run.reps_path("H08m", "STD", seeds.confirmation_branch(1), tmp_path, "heldout-a")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w") as f:
        for r in range(2):
            rec = ph.run_replication("H08m", "STD", r, HAND["H08m"], branch=1, sha=FAKE1, route_a=True)
            rec["code"] = run.code_hash("STD", version="heldout-a")
            f.write(_json.dumps(rec, default=float) + "\n")
    text, summary = rh.build(1, tmp_path, route_a=True)
    assert "### H08m at STD (2 of 2000 replications)" in text and "M10" in text and "SPA size" not in text
    assert summary["components"]["forward test, E-ALL"].get("pilot", 0) >= 3
    assert summary["components"]["within-family SPA test"] == {}


# ------------------------------------------------------------------ route B of simulation pre-registration v3 (set 2)

def test_route_b_held_out_runs_use_the_prewhitened_spa_of_record():
    out = ph.run_replication("H01", "STD", 0, dict(HAND["H01"], mirror_share=0.5), branch=seeds.DEVELOPMENT, sha=FAKE1,
                             size=SMALL, route_b=True)
    assert out["kind"] == "heldout-b" and out["n_families"] == 8
    assert "m3_p0.05_num" in out and "m1_i_b4" in out and "m2_ii_y10" in out and 0.0 <= out["mean_phi"] <= 0.95
    h12 = ph.run_replication("H12", "STD", 0, HAND["H12"], branch=seeds.DEVELOPMENT, sha=FAKE1, size=SMALL, route_b=True)
    assert h12["kind"] == "heldout-b" and "pw_p0.05_num" in h12 and "oracle_p0.05_num" in h12
    assert h12["pw_p0.05_num"] == h12["m3_p0.05_num"]                 # the hedge-aware prewhitened test is the one of record
    assert not [k for k in h12 if k.startswith("v31_")]
    with pytest.raises(ValueError, match="not both"):
        ph.run_replication("H01", "STD", 0, HAND["H01"], branch=0, sha=FAKE1, size=SMALL, route_a=True, route_b=True)


def test_route_b_held_out_routing_code_and_adoption_gate(tmp_path, monkeypatch):
    assert run.route("H01", "STD", "v3b") == run.route("H12", "STD", "v3b") == "heldout-b"
    for f in ("manhattan/stats/spa_prewhiten.py", "manhattan/sim/pipeline_v3.py", "manhattan/sim/pipeline_heldout.py"):
        assert f in run.CODE_FILES_HELDOUT_B
    hashes = {run.code_hash("STD", version=v) for v in ("heldout", "heldout-a", "heldout-b")}
    assert len(hashes) == 3
    assert run.reps_path("H01", "STD", 2, version="heldout-b").parent.parent.name == "heldout-b"
    monkeypatch.setattr(runlog, "check_heldout", lambda *a, **k: None)          # as if on the tagged commit
    with pytest.raises(SystemExit, match="adopted"):
        run.run_scenario("H01", "STD", 2000, confirm=2, prereg_version="v3b", out=tmp_path, quiet=True)


def test_confirmation_planning_covers_the_held_out_runs_on_branch_k(tmp_path):
    from manhattan.sim import collect
    runs, branch = collect.plan_and_branch("v3b", 2)
    assert branch == seeds.confirmation_branch(2) != seeds.DEVELOPMENT
    assert runs and all(p in ph.READY for p in runs) and ("H12", "STD") in runs
    assert all(z in ("STD", "LONG") for _, z in runs)
    left = collect.missing(tmp_path, "v3b", confirm=2)
    assert set(left) == set(runs) and all(len(v) == run.replications(s, z) for (s, z), v in left.items())
    p = collect.plan(tmp_path, "v3b", confirm=2, max_jobs=500)
    assert p["include"] and {(i["scenario"], i["size"]) for i in p["include"]} <= set(runs)
    assert collect.kind("H01", "STD", "v3") == "v3-A" and collect.kind("H12", "STD", "v3b") == "v3b-D11"
    text, n_left = collect.status(tmp_path, "v3b", confirm=2)
    assert n_left > 0
    assert collect.plan_and_branch("v3b", None) == (run.development_plan("v3b"), seeds.DEVELOPMENT)


def test_the_route_b_held_out_report(tmp_path, monkeypatch):
    import json as _json
    from manhattan.sim import report_heldout as rh
    monkeypatch.setitem(world.SIZES, "STD", SMALL)
    for sid in ("H01", "H12"):
        p = dict(HAND["H01"], mirror_share=0.5) if sid == "H01" else HAND[sid]
        path = run.reps_path(sid, "STD", seeds.confirmation_branch(2), tmp_path, "heldout-b")
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w") as f:
            for r in range(2):
                rec = ph.run_replication(sid, "STD", r, p, branch=2, sha=FAKE1, route_b=True)
                rec["code"] = run.code_hash("STD", version="heldout-b")
                f.write(_json.dumps(rec, default=float) + "\n")
    text, summary = rh.build(2, tmp_path, route_b=True)
    assert "### H12 at STD (2 of 2000 replications)" in text and "prewhitened hedge-aware test" in text
    assert "mean prewhitening coefficient" in text and summary["code"] == run.code_hash("STD", version="heldout-b")
    with pytest.raises(ValueError, match="not both"):
        rh.build(2, tmp_path, route_a=True, route_b=True)
