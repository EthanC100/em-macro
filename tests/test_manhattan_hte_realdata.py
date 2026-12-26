"""HTE real-data path and lagged, contract-aware execution (docs/manhattan/hte/REAL_DATA.md).

Synthetic vendor-layout fixtures only: fictitious roots (XA, XB), deliveries in the real vendor layouts filled with
seeded SHA-256 numbers (manhattan/marketdata/fixture_panels.py), ingested by the real adapters into a temporary
store outside the repository. No licensed byte, no network, no real return. Groups: panel identity and point in time;
the data guard and the owner switch; lagged execution in the kernels; the runner end to end on a vendor panel; the
contract-level stage.
"""
from __future__ import annotations

import dataclasses
import json
import math
from datetime import date

import numpy as np
import pytest

from manhattan.execution_realism.fixtures import synthetic_costs
from manhattan.hte import contract_stage as CS
from manhattan.hte import data as D
from manhattan.hte import execution as EX
from manhattan.hte import features as F
from manhattan.hte import fixtures as X
from manhattan.hte import kernels, realdata
from manhattan.hte import runner as RN
from manhattan.hte import vendor_panel as VP
from manhattan.hte.policy import Policy
from manhattan.hte.runner import Runner, Workspace, reconcile
from manhattan.marketdata import fixture_panels as FP
from manhattan.marketdata.errors import MarketDataError

START, END = date(2017, 1, 2), date(2019, 12, 31)
IDS = ("SYN_XA", "SYN_XB")
COSTS = synthetic_costs(roots=("XA", "XB"))


def _spec(fs, **kw):
    kw.setdefault("fixture_seed", 0)
    return VP.VendorPanelSpec(fs.source_id, (VP.DomainSpec("commodity", IDS),), kw.pop("start", START),
                              kw.pop("end", END), **kw)


def _store(path, **kw):
    kw.setdefault("first_year", 2016)
    kw.setdefault("last_year", 2020)
    return FP.fixture_store(path, ("XA", "XB"), **kw)


def _panel(fs, **kw):
    return VP.build(fs.vintages, _spec(fs, **kw), contracts=fs.contracts, fence=FP.FENCE)


@pytest.fixture(scope="module")
def export(tmp_path_factory):
    return _store(tmp_path_factory.mktemp("export") / "store")


@pytest.fixture(scope="module")
def vpanel(export):
    return _panel(export)


def _cand(template="trend", params=None, cost_model="c1", sign="+"):
    params = params or {"lookback": 40, "shape": "sign", "vol_halflife": 20, "rebalance": 1}
    return {"template": template, "domain": "commodity", "params": params, "sizing": "unit_risk", "sign": sign,
            "cost_model": cost_model}


# -- the panel: identity and point in time ---------------------------------------------------------------------------

def test_vendor_panel_identity_is_deterministic_and_bound_to_its_arrays(export, vpanel, tmp_path):
    again = _panel(export)
    assert again.data_hash == vpanel.data_hash and vpanel.recompute_hash() == vpanel.data_hash
    other = _store(tmp_path / "s2")                               # same deliveries, another store directory
    assert _panel(other).data_hash == vpanel.data_hash
    ident = vpanel.provenance["identity"]
    assert ident["datasets"] == list(export.dataset_ids) and ident["pit_store_sha256"]["futures_daily"]
    assert ident["reconstructed"] is True                         # a backfilled snapshot is exploration material
    assert vpanel.provenance["reads"]["futures_daily"] > 0       # every value came through a metered PIT window
    assert _panel(export, roll_sessions=6).data_hash != vpanel.data_hash
    with pytest.raises(ValueError):                               # arrays are read-only
        vpanel.returns("commodity")[5, 0] = 1.0


def test_futures_returns_are_same_contract_changes_and_rolls_are_marked(vpanel):
    mk = vpanel.market("commodity")
    R = vpanel.pnl_returns("commodity")
    lv, ex, held = mk["level"], mk["exit_level"], mk["held"]
    rolls = vpanel.rolls("commodity")
    assert rolls.sum() >= 20 and not rolls[0].any()
    for j in range(2):
        for t in np.flatnonzero(rolls[:, j])[:6]:
            assert held[t, j] != held[t - 1, j] and lv[t, j] != ex[t, j]
            # the return over the next session is on the new month, from its own roll-day settlement
            assert R[t + 1, j] == pytest.approx(ex[t + 1, j] / lv[t, j] - 1.0, rel=1e-12)
        same = np.flatnonzero(~rolls[1:, j]) + 1
        assert np.allclose(R[same, j], ex[same, j] / lv[same - 1, j] - 1.0, rtol=1e-12)


def test_feature_shift_follows_the_declared_publication_delay(tmp_path, vpanel):
    tm = vpanel.timing["commodity"]
    assert (tm.feature_shift, tm.exec_after_decision) == (1, 1)  # close + 10 h is after 17:00 New York
    assert tm.execution_offset(1) == 2 and tm.execution_offset(3) == 4
    fast = _panel(_store(tmp_path / "fast", delay_minutes=60))  # close + 1 h is before 17:00 New York
    assert fast.timing["commodity"].feature_shift == 0 and fast.timing["commodity"].execution_offset(1) == 1
    with pytest.raises(ValueError):
        tm.execution_offset(0)                                    # no same-close fill on vendor data


def test_receipt_times_preliminary_then_final(tmp_path):
    d = date(2018, 6, 12)
    fs = _store(tmp_path / "st", layout="statistics", start=date(2015, 9, 1),
                revise_final={("XA-2018U", d): 77.77})
    p = _panel(fs)
    tm = p.timing["commodity"]
    assert (tm.feature_shift, tm.mark_shift) == (0, 1)           # preliminary same evening, final next morning
    assert tm.scale_shift(1) == tm.execution_offset(1) + 1       # the vol scale waits for the final mark
    t = int(np.flatnonzero(p.dates == np.datetime64(d))[0])
    j = 0
    assert p.market("commodity")["exit_level"][t, j] == 77.77    # marks: the final
    assert p.returns("commodity")[t, j] != p.pnl_returns("commodity")[t, j]   # features: the preliminary
    assert realdata.fixture_verified(p)                           # one revised final among hundreds of marks


def test_values_after_t_never_change_anything_before_t(export, vpanel, tmp_path):
    T = date(2018, 9, 14)
    changed = {(cid, d): 99.99 for cid in export.contracts for d in
               (date(2018, 9, 17), date(2018, 10, 1), date(2019, 3, 5))}
    other = _panel(_store(tmp_path / "pert", revise=changed))
    t = int(np.flatnonzero(vpanel.dates == np.datetime64(T))[0])
    for f in ("returns", "pnl_returns", "carry"):
        a, b = getattr(vpanel, f)("commodity"), getattr(other, f)("commodity")
        assert np.array_equal(a[: t + 1], b[: t + 1], equal_nan=True), f
        assert not np.array_equal(a, b, equal_nan=True), f
    pol = Policy(capital=1e6)
    W = pol.warmup
    for d in (_cand(), _cand("carry", {"smooth": 20, "mode": "xs", "quantile": 0.25, "rebalance": 5}),
              _cand("meanrev", {"lookback": 20, "entry": 1.0, "hold": 3})):
        nets = []
        for p in (vpanel, other):
            ex = EX.ExecutionContext(p, pol, COSTS)
            inp = RN._candidate_inputs(F.FeatureCache(p, None), d, pol, p.fence, ex)
            nets.append(RN._series(pol, [inp])["net"][0])
        upto = t - W + 1                                          # window rows earning sessions <= T
        assert np.array_equal(nets[0][:upto], nets[1][:upto]), d["template"]
        assert not np.array_equal(nets[0], nets[1])


def test_the_fence_refuses_dates_after_the_exploration_end(export):
    from manhattan import roles
    with pytest.raises((roles.RoleError, PermissionError)):
        _panel(export, end=date(2020, 3, 31))


def test_a_missing_roll_price_stops_the_build(tmp_path, export):
    from manhattan.marketdata.continuous import front_contract
    cs = sorted((c for c in export.contracts.values() if c.instrument_id == "SYN_XA"), key=lambda c: c.notice)
    days = [d.astype(object) for d in np.arange(np.datetime64("2018-01-02"), np.datetime64("2018-12-31"))]
    days = [d for d in days if d.weekday() < 5]
    held = [front_contract(cs, d, 5).contract_id for d in days]
    k = next(i for i in range(1, len(days)) if held[i] != held[i - 1])
    files_drop = {(held[k], days[k - 1])}                         # the new month's price on the roll day
    from manhattan.marketdata.adapters import fixture as FXA
    from manhattan.marketdata.adapters.norgate import NorgateExportAdapter, norgate_source
    from manhattan.marketdata.ingest import ingest
    from manhattan.marketdata.store import DatasetStore
    from manhattan.marketdata.vintages import VintageSet
    src = norgate_source(delay_minutes=600, delay_reference="synthetic test assumption",
                         owner_approval="synthetic test (not an owner decision)")
    insts = FP.instruments(("XA", "XB"))
    st = DatasetStore(tmp_path / "gap3", allow_licensed=True)
    files = FXA.synthetic_norgate_export(export.contracts, date(2019, 12, 31), 0, drop=files_drop)
    res = ingest(NorgateExportAdapter({"XA": "SYN_XA", "XB": "SYN_XB"}, insts, src), files,
                 request={"snapshot": "synthetic"}, retrieved_utc=FP.RETRIEVED, instruments=insts, store=st,
                 fence=FP.FENCE, caller="session", policy="exclude")
    vs = VintageSet(st, [res.dataset_id], insts, {src.source_id: src}, FP.CLOCK)
    with pytest.raises(MarketDataError, match="roll"):
        VP.build(vs, _spec(export), contracts=export.contracts, fence=FP.FENCE)


# -- the data guard and the owner switch ------------------------------------------------------------------------------

def _auth(tmp_path, **kw):
    base = dict(approval_ref="test", publication_delay_minutes=600, publication_delay_reference="test",
                instrument_file_sha256="a" * 64, host="imac", store_root=str(tmp_path / "store"),
                workspace_root=str(tmp_path / "ws"))
    base.update(kw)
    return realdata.RealDataAuthorization(**base)


def test_the_guard_accepts_verified_fixtures_and_refuses_everything_else(export, vpanel, tmp_path, monkeypatch):
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    assert realdata.verify_panel(vpanel) == vpanel.data_hash
    assert realdata.verify_panel(D.generate(X.SMALL_PANEL))      # synthetic panels: unchanged path
    # values that do not regenerate (standing in for real data) are refused while the switch is off
    real = _panel(_store(tmp_path / "real", revise={(c, d): 42.42 for c in export.contracts
                                                    for d in (date(2018, 2, k) for k in range(1, 28))
                                                    if date(2018, 2, 1) <= d}))
    assert not realdata.fixture_verified(real)
    assert realdata.data_class(real) == "vendor_historical_reconstructed"
    with pytest.raises(realdata.RealDataRefused, match="switched off"):
        realdata.verify_panel(real)
    with pytest.raises(realdata.RealDataRefused, match="switched off"):
        realdata.verify_panel(real, _auth(tmp_path))
    with pytest.raises(realdata.RealDataRefused):
        Runner(Workspace(tmp_path / "w"), real, Policy())
    # a relabelled or altered panel no longer matches its hash
    with pytest.raises(realdata.RealDataRefused, match="data hash"):
        realdata.verify_panel(dataclasses.replace(vpanel, fence=vpanel.fence - 1))
    with pytest.raises(D.NotSynthetic):
        realdata.verify_panel(object())


def test_the_owner_switch_needs_every_key(export, tmp_path, monkeypatch):
    real = _panel(_store(tmp_path / "real2", revise={(c, date(2018, 2, k)): 42.42 for c in export.contracts
                                                     for k in range(5, 28) if date(2018, 2, k).weekday() < 5}))
    assert realdata.REAL_DATA_ENABLED is False                    # off in the code; tests flip a copy only
    monkeypatch.setattr(realdata, "REAL_DATA_ENABLED", True)
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    with pytest.raises(realdata.RealDataRefused, match="RealDataAuthorization"):
        realdata.verify_panel(real)
    assert realdata.verify_panel(real, _auth(tmp_path)) == real.data_hash
    for bad, why in (({"approval_ref": " "}, "approval_ref"), ({"host": "github"}, "host"),
                     ({"store_root": str(realdata._REPO / "data" / "x")}, "inside the public repository"),
                     ({"instrument_file_sha256": "x"}, "instrument_file"),
                     ({"data_identity": "binding_by_hash"}, "data_identity")):
        with pytest.raises(realdata.RealDataRefused, match=why):
            realdata.verify_panel(real, _auth(tmp_path, **bad))
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    with pytest.raises(realdata.RealDataRefused, match="GitHub Actions"):
        realdata.verify_panel(real, _auth(tmp_path))


def test_the_switch_is_off_in_the_source():
    import ast
    import inspect
    tree = ast.parse(inspect.getsource(realdata))
    vals = [n.value.value for n in ast.walk(tree) if isinstance(n, ast.Assign)
            and any(getattr(t, "id", None) == "REAL_DATA_ENABLED" for t in n.targets)]
    assert vals == [False]


# -- lagged execution in the kernels -----------------------------------------------------------------------------------

def test_array_costs_roll_legs_and_the_decision_time_scale_match_the_reference_loops():
    rng = np.random.default_rng(3)
    n, A = 400, 3
    P = np.round(rng.normal(size=(n, A)), 1) * (rng.random((n, A)) > 0.3)
    R = rng.normal(0, 0.01, size=(n, A))
    c = rng.uniform(1e-4, 5e-4, size=(n, A))
    k = rng.uniform(1e-4, 1e-3, size=(n, A))
    roll = rng.random((n, A)) < 0.03
    pol = Policy()
    for shift in (0, 1, 3):
        o = kernels.stage3_series([P], [R], [c], [k], pol, rolls=[roll], scale_shift=shift)["net"][0]
        ref = kernels.ref_stage3_series(P, R, c, k, pol, rollw=roll, scale_shift=shift)
        assert np.allclose(o, ref, rtol=1e-11, atol=1e-15), shift
    s = kernels.screen(P, R, c, rollw=roll)
    r = kernels.ref_screen(P, R, c, rollw=roll)
    for key in ("lin_cost", "net_mean", "turnover", "holder_bound"):
        assert s[key] == pytest.approx(r[key], rel=1e-11)
    plain = kernels.screen(P, R, c)
    assert s["lin_cost"] > plain["lin_cost"] and s["turnover"] > plain["turnover"]   # both legs of a roll


def test_lag_moves_positions_and_the_scale_and_lag_zero_is_the_old_convention():
    panel = D.generate(X.SMALL_PANEL)
    d = _cand()
    d["domain"] = "fx"
    cache = F.FeatureCache(panel, None)
    P = RN.signed_positions(cache, d)
    R = panel.returns("fx")
    old = kernels.align(P, R, 300, panel.fence)
    for lag in (1, 2):
        pol = Policy(execution_lag=lag)
        Pw, Rw, c, k, rollw, shift = RN._candidate_inputs(cache, d, pol, panel.fence)
        assert np.array_equal(Pw, P[299 - lag: panel.fence - 1 - lag]) and np.array_equal(Rw, old[1])
        assert shift == lag and rollw is None
        assert (c, k) == kernels.cost_coefficients("fx", 1.0)
    pol0 = Policy(execution_lag=0, benchmark_only=True)
    Pw0, Rw0, *_ = RN._candidate_inputs(cache, d, pol0, panel.fence)
    assert np.array_equal(Pw0, old[0])
    net0 = RN._series(pol0, [RN._candidate_inputs(cache, d, pol0, panel.fence)])["net"][0]
    ref0 = kernels.ref_stage3_series(old[0], old[1], *kernels.cost_coefficients("fx", 1.0), pol0)
    assert np.allclose(net0, ref0, rtol=1e-12, atol=1e-16)       # pairwise sums: a few ulps (BRIDGE section 3)


def test_a_same_close_edge_disappears_under_the_lag():
    """A strategy that fades the last return earns a planted lag-1 reversal only at the same close."""
    rng = np.random.default_rng(11)
    n, A = 1500, 4
    e = rng.normal(0, 0.01, size=(n, A))
    R = e.copy()
    R[1:] -= 0.4 * e[:-1]                                         # MA(1) reversal
    P = -np.sign(R)                                               # position from data through t
    pol = Policy(execution_lag=0, benchmark_only=True)
    same = kernels.screen(*kernels.align(P, R, 300, n, 0), 0.0)["gross_mean"]
    lagged = kernels.screen(*kernels.align(P, R, 300, n, 1), 0.0)["gross_mean"]
    assert same > 0.005 and abs(lagged) < 0.1 * same
    assert pol.execution_lag == 0


# -- the runner end to end on a vendor fixture -----------------------------------------------------------------------

def _vendor_ws(path):
    ws = Workspace(path)
    reg = ws.registry()
    reg.submit(X.small_bundles(domains=("commodity",), templates=("trend", "carry", "meanrev")))
    reg.freeze()
    return ws


@pytest.fixture(scope="module")
def vendor_run(tmp_path_factory, vpanel):
    ws = _vendor_ws(tmp_path_factory.mktemp("vws"))
    r = Runner(ws, vpanel, Policy(capital=1e6), chunk_size=16, contract_costs=COSTS)
    return ws, r, r.run()


def test_runner_closes_a_vendor_fixture_run_with_contract_costs(vendor_run):
    ws, r, out = vendor_run
    rec = reconcile(ws, out["run_id"])
    assert rec["state"] == "closed" and not rec["violations"]
    ident = r.ident
    assert ident["execution"] == kernels.EXECUTION_LAGGED
    det = ident["execution_detail"]
    assert det["contract_cost_model"] == COSTS.model_id()
    assert det["domains"]["commodity"] == {"offset": 2, "scale_shift": 2, "cost_basis": "contract_model",
                                           "rolls": True}
    pk = [json.loads(p.read_text()) for p in (ws.run_dir(out["run_id"]) / "packages").glob("*.json")]
    assert pk and all(p["data_class"] == "synthetic_vendor_layout" and p["synthetic"] for p in pk)
    assert all(p["realistic_return_claims"] is False and p["confirmatory"] is False for p in pk)


def test_vendor_runs_are_deterministic_across_workers_and_chunks(vendor_run, vpanel, tmp_path):
    _, _, out = vendor_run
    ws = _vendor_ws(tmp_path / "w2")
    other = Runner(ws, vpanel, Policy(capital=1e6), chunk_size=7, workers=2, contract_costs=COSTS).run()
    assert other["result_root"] == out["result_root"]


def test_contract_costs_and_lag_are_new_runs(vendor_run, vpanel):
    ws, r, _ = vendor_run
    assert Runner(ws, vpanel, Policy(capital=1e6)).run_id != r.run_id               # domain constants
    assert Runner(ws, vpanel, Policy(capital=2e6), contract_costs=COSTS).run_id != r.run_id
    assert Runner(ws, vpanel, Policy(capital=1e6, execution_lag=2), contract_costs=COSTS).run_id != r.run_id


# -- the contract-level stage ------------------------------------------------------------------------------------------

def test_contract_stage_runs_candidates_in_whole_contracts_on_the_held_months(vendor_run):
    ws, r, out = vendor_run
    market = CS.settlement_panel(r.panel, "commodity")
    assert market.roots == ("XA", "XB") and market.data_kind == "synthetic"
    from manhattan.hte import store
    t = store.read_arrays(ws.run_dir(out["run_id"]) / "results.bin", out["results_sha256"])
    reps = np.flatnonzero(t["s3"] == RN.S3["computed"])[:3]
    assert reps.size
    for i in reps:
        a = CS.evaluate(r, int(i), market, COSTS)
        b = CS.evaluate(r, int(i), market, COSTS)
        assert a.result_hash == b.result_hash                                 # deterministic
        assert a.summary["label"] == "screening_net" and a.summary["realistic_return_claims"] is False
        assert a.summary["lag"] == 1
        assert a.window_net.size == r.panel.fence - r.policy.warmup and np.isfinite(a.window_net).all()
        C, info = CS.candidate_contracts(r, int(i), market)
        dec = C[np.isfinite(C)]
        assert np.array_equal(dec, np.round(dec)) and info["offset"] == 2
    bench = CS.bench(r, reps, COSTS)
    assert bench["candidates"] == reps.size and bench["mean_s"] > 0


def test_contract_stage_charges_both_roll_legs(vendor_run):
    _, r, _ = vendor_run
    market = CS.settlement_panel(r.panel, "commodity")
    from manhattan.execution_realism import adapter as AD
    from manhattan.execution_realism.timing import ExecutionTiming
    n, A = market.shape
    C = np.full((n, A), np.nan)
    C[310] = [3, -2]                                              # hold through every later roll
    res = AD.execute(market, COSTS, AD.ExecutionPolicy(capital=1e6, timing=ExecutionTiming(1)), contracts=C)
    legs = [f for f in res.fills if f.leg in ("roll_out", "roll_in")]
    assert len(res.rolls) >= 8 and len(legs) == 2 * len(res.rolls)
    assert math.isclose(res.net.sum(), res.gross.sum() - res.costs.sum(), rel_tol=1e-12)


def test_the_hoelder_screen_stays_exact_with_array_costs_and_roll_legs():
    """Dominated means the stage-2 net mean is provably <= 0, also when every return has its position's sign."""
    rng = np.random.default_rng(0)
    fired = 0
    for _ in range(400):
        P = np.round(rng.normal(size=(60, 3)), 2) * (rng.random((60, 3)) > 0.5)
        R = rng.normal(0, 0.01, (60, 3)) * rng.choice([0.01, 1.0], size=(60, 3))
        c = rng.uniform(1e-4, 5e-2, (60, 3))
        roll = rng.random((60, 3)) < 0.2
        for Rx in (R, np.abs(R) * np.sign(P)):
            s = kernels.screen(P, Rx, c, rollw=roll)
            fired += s["dominated"]
            assert not (s["dominated"] and s["net_mean"] > 0)
    assert fired > 50


# -- spot FX from H.10 (03-D10 step 1) ---------------------------------------------------------------------------------

FXIDS = ("SYN_EURUSD", "SYN_USDJPY", "SYN_GBPUSD")


@pytest.fixture(scope="module")
def mixed(tmp_path_factory):
    root = tmp_path_factory.mktemp("mixed")
    fs = FP.fx_fixture_store(root / "x", FXIDS, join=_store(root / "s"))
    spec = VP.VendorPanelSpec(fs.source_id, (VP.DomainSpec("commodity", IDS),
                                             VP.DomainSpec("fx", FXIDS, source_id="fred_h10")),
                              START, END, fixture_seed=0)
    return fs, VP.build(fs.vintages, spec, contracts=fs.contracts, fence=FP.FENCE)


def test_h10_adapter_parses_fred_layouts_and_refuses_the_rest():
    from manhattan.marketdata.adapters.fred_h10 import FredH10Adapter, h10_source
    from manhattan.marketdata.errors import NotAuthorized, SchemaError
    from manhattan.marketdata.fence import FenceGate
    insts = FP.fx_instruments()
    ad = FredH10Adapter({"SYNDEXUSEU": "SYN_EURUSD"}, insts)
    gate = FenceGate(FP.FENCE, insts, "session", policy="exclude")
    for header in ("observation_date", "DATE"):
        raw = FP.synthetic_h10_csv("SYN_EURUSD", date(2019, 1, 1), date(2019, 1, 31), header=header,
                                   drop={date(2019, 1, 15)})
        obs = ad.parse({"a.csv": raw}, {}, FP.RETRIEVED, gate).observations
        assert len(obs) == 22 and all(o.field == "fixing" for o in obs)          # 23 weekdays, one gap
    assert not h10_source().availability_ready and h10_source().licence == "public"
    with pytest.raises(SchemaError):
        ad.parse({"a.csv": b"DATE,SYNDEXJPUS\n2019-01-02,110.0\n"}, {}, FP.RETRIEVED, gate)
    with pytest.raises(SchemaError):
        FredH10Adapter({"X": "SYN_XA"}, {**insts, **FP.instruments(("XA",))})
    with pytest.raises(NotAuthorized):
        ad.fetch({})


def test_spot_fx_domain_returns_timing_and_guard(mixed):
    fs, p = mixed
    tm = p.timing["fx"]
    assert tm.feature_shift >= 5 and tm.execution_offset(1) == tm.feature_shift + 1   # weekly publication
    assert realdata.fixture_verified(p) and realdata.verify_panel(p) == p.data_hash
    lv, R = p.market("fx")["level"], p.pnl_returns("fx")
    t = 400
    assert R[t, 0] == pytest.approx(lv[t, 0] / lv[t - 1, 0] - 1.0)                 # EURUSD: USD per EUR
    assert R[t, 1] == pytest.approx(lv[t - 1, 1] / lv[t, 1] - 1.0)                 # USDJPY: long JPY
    assert not p.rolls("fx").any()
    pol = Policy(capital=1e6)
    ex = EX.ExecutionContext(p, pol, COSTS)
    assert ex.describe()["fx"]["cost_basis"] == "domain_constants_spot"
    assert ex.describe()["commodity"]["cost_basis"] == "contract_model"
    d = _cand()
    d["domain"] = "fx"
    Pw, Rw, c, k, rollw, shift = RN._candidate_inputs(F.FeatureCache(p, None), d, pol, p.fence, ex)
    assert np.isfinite(RN._series(pol, [(Pw, Rw, c, k, rollw, shift)])["net"][0]).all()
    with pytest.raises(ValueError, match="futures roots only"):
        CS.settlement_panel(p, "fx")


def test_cbrt_adapter_parses_bulletins_and_feeds_a_spot_domain(tmp_path):
    from datetime import time as dtime
    from manhattan.marketdata.adapters.cbrt import CbrtAdapter, cbrt_source, synthetic_bulletin
    from manhattan.marketdata.errors import NotAuthorized, SchemaError
    from manhattan.marketdata.fence import FenceGate
    from manhattan.marketdata.ingest import ingest
    from manhattan.marketdata.schema import Instrument, session_dates
    from manhattan.marketdata.store import DatasetStore
    from manhattan.marketdata.vintages import VintageSet
    inst = {"SYN_USDTRY": Instrument("SYN_USDTRY", "fx_spot", "fx_daily", "Europe/Istanbul", dtime(15, 30), "TRY",
                                     "SYNFX", base="USD", quote="TRY")}
    ad = CbrtAdapter({"USD": "SYN_USDTRY"}, inst)
    gate = FenceGate(FP.FENCE, inst, "session", policy="exclude")
    raw = synthetic_bulletin(date(2019, 6, 3), {"USD": (1, 5.8000, 5.8100), "EUR": (1, 6.5, 6.6)})
    (o,) = ad.parse({"a.xml": raw}, {}, FP.RETRIEVED, gate).observations
    assert o.value == pytest.approx(5.805) and o.field == "fixing" and o.session_date == date(2019, 6, 3)
    with pytest.raises(SchemaError):
        ad.parse({"a.xml": b"<x/>"}, {}, FP.RETRIEVED, gate)
    with pytest.raises(SchemaError):
        ad.parse({"a.xml": synthetic_bulletin(date(2019, 6, 3), {"USD": (1, 5.9, 5.8)})}, {}, FP.RETRIEVED, gate)
    with pytest.raises(NotAuthorized):
        ad.fetch({})
    assert not cbrt_source().availability_ready
    src = cbrt_source(delay_minutes=60, delay_reference="CBRT release calendar 15:30",
                      owner_approval="decided by master under Ethan's delegation, 2026-12-21 (02-D14)")
    files = {f"{d:%Y%m%d}.xml": synthetic_bulletin(d, {"USD": (1, 5.0 + i * 1e-3, 5.01 + i * 1e-3)})
             for i, d in enumerate(session_dates(date(2018, 1, 2), date(2019, 12, 31)))}
    st = DatasetStore(tmp_path / "st")
    res = ingest(CbrtAdapter({"USD": "SYN_USDTRY"}, inst, src), files, request={"cbrt": "synthetic"},
                 retrieved_utc=FP.RETRIEVED, instruments=inst, store=st, fence=FP.FENCE, caller="session",
                 policy="exclude")
    vs = VintageSet(st, [res.dataset_id], inst, {src.source_id: src}, FP.CLOCK)
    p = VP.build(vs, VP.VendorPanelSpec(src.source_id, (VP.DomainSpec("fx", ("SYN_USDTRY",)),), date(2018, 1, 2),
                                        date(2019, 12, 31)), contracts={}, fence=FP.FENCE)
    assert p.timing["fx"].feature_shift == 0          # 15:30 Istanbul + 60 min is before 17:00 New York
    R = p.pnl_returns("fx")
    assert R[10, 0] == pytest.approx(p.market("fx")["level"][9, 0] / p.market("fx")["level"][10, 0] - 1.0)
    with pytest.raises(realdata.RealDataRefused):     # not a fixture: the real-data guard refuses it
        realdata.verify_panel(p)


# -- spread columns: M1-M2 calendar spreads and inter-commodity spreads (chat 02's spread instruments) ---------------

def test_spread_columns_are_long_short_legs_with_both_legs_costed(export, tmp_path):
    from manhattan.hte import execution as EXE
    spreads = (VP.SpreadSpec("SYN_XA_M1M2", (("SYN_XA", 0, 1), ("SYN_XA", 1, -1))),
               VP.SpreadSpec("SYN_XA_XB", (("SYN_XA", 0, 1), ("SYN_XB", 0, -1))))
    spec = VP.VendorPanelSpec(export.source_id, (VP.DomainSpec("commodity", IDS, spreads=spreads),), START, END,
                              fixture_seed=0)
    p = VP.build(export.vintages, spec, contracts=export.contracts, fence=FP.FENCE)
    metas = p.meta["commodity"]
    assert [m.asset_class for m in metas] == ["future", "future", "spread", "spread"]
    assert metas[2].legs[1][:3] == ("XA", 1, -1) and realdata.fixture_verified(p)   # legs regenerate exactly
    R, mk = p.returns("commodity"), p.market("commodity")
    assert np.array_equal(R[:, 3], R[:, 0] - R[:, 1])                    # inter-commodity: long XA, short XB
    held, held2 = mk["held"][:, 2], mk["held2"][:, 2]
    from manhattan.marketdata.schema import parse_contract
    for t in range(p.fence):                                             # the short leg is the next contract
        _, y1, m1 = parse_contract(held[t])
        _, y2, m2 = parse_contract(held2[t])
        assert (y2 * 12 + m2) > (y1 * 12 + m1)
    kl, kl2 = mk["known_level"][:, 2], mk["known_level2"][:, 2]
    rows = [t for t in range(2, p.fence) if held[t] == held[t - 1] and held2[t] == held2[t - 1]
            and np.isfinite([kl[t], kl[t - 1], kl2[t], kl2[t - 1]]).all()]
    assert len(rows) > 100
    want = np.array([(kl[t] / kl[t - 1] - 1) - (kl2[t] / kl2[t - 1] - 1) for t in rows])
    assert np.allclose(R[rows, 2], want)                                 # front minus second, same contracts
    assert p.rolls("commodity")[:, 2].sum() >= p.rolls("commodity")[:, 0].sum()
    C, _ = EXE.contract_coefficients(p, "commodity", COSTS, 1e6)
    half = slice(p.fence // 2, p.fence)
    assert np.allclose(C[half, 3], C[half, 0] + C[half, 1])              # both legs' costs, each at its own contract
    assert (C[half, 2] > C[half, 0]).all()

    ws = _vendor_ws(tmp_path / "ws")
    r = Runner(ws, p, Policy(capital=1e6), chunk_size=16, contract_costs=COSTS)
    out = r.run()
    assert reconcile(ws, out["run_id"])["state"] == "closed"
    market = CS.settlement_panel(p, "commodity")
    assert market.roots == ("XA", "XB")                                  # the contract stage executes outrights only
    from manhattan.hte import store
    t = store.read_arrays(ws.run_dir(out["run_id"]) / "results.bin", out["results_sha256"])
    seen = set()
    for i in np.flatnonzero(t["s3"] == RN.S3["computed"])[:6]:
        try:
            CS.evaluate(r, int(i), market, COSTS)
            seen.add("ok")
        except CS.SpreadNotExecuted:
            seen.add("spread")
    assert "spread" in seen
