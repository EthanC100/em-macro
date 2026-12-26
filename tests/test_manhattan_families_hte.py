"""Chat 02's families as HTE bundles (manhattan/families/hte_bundles.py, 03-D17). Synthetic data only: HTE's own
generator panel, whose domain sizes match chat 03's rehearsal roots. No return statistic is read or asserted."""
from __future__ import annotations

import json
from datetime import date

import numpy as np
import pytest

from manhattan.families import catalogue as C
from manhattan.families import census as N
from manhattan.families import hte_bundles as HB
from manhattan import spec as S
from manhattan.hte import data as D
from manhattan.hte import features as F
from manhattan.hte import pit
from manhattan.hte import registry as R
from manhattan.hte import templates as TP
from manhattan.hte.policy import Policy
from manhattan.hte.runner import Runner, Workspace, reconcile
from manhattan.ops import compiler as OC

PANEL = D.PanelParams(seed=7, n_days=760, protected_days=100)


@pytest.fixture(scope="module")
def panel():
    return D.generate(PANEL)


def test_templates_are_in_hte_and_not_in_the_compiler():
    for t in ("fam_window", "fam_lead", "fam_spread", "fam_xs", "fam_own", "fam_signed", "fam_series", "fam_xsd", "fam_event"):
        assert t in TP.TEMPLATES and not TP.TEMPLATES[t].test_only
        assert t not in OC.KINDS                                     # 02-D7: nothing in the compiler or KINDS
    assert set(TP.PRODUCTION_TEMPLATES) == {"trend", "xsmom", "meanrev", "breakout", "carry"}


def test_every_template_passes_the_hte_pit_probe():
    for t in ("fam_window", "fam_lead", "fam_spread", "fam_xs", "fam_own", "fam_signed", "fam_series", "fam_xsd", "fam_event"):
        res = pit.probe(t)
        assert res["passed"] and res["checks"] == res["expected_checks"] > 0, (t, res)


def test_conversion_is_deterministic_and_lists_every_hypothesis():
    b1, m1 = HB.convert(density="coarse")
    b2, m2 = HB.convert(density="coarse")
    assert [R.ids.full_hash(b.spec) for b in b1] == [R.ids.full_hash(b.spec) for b in b2]
    assert m1 == m2 and m1["converted_specs"] == len(b1) > 0
    from manhattan.families import catalogue as C, census as N
    doc = C.with_density(N.merged(C.load(HB.LATEST)), "dense")
    n_uni = sum(1 + (len(h.get("alt_universes") or []) if h["domain"] in HB.HTE_DOMAIN else 0)
                for f in doc["families"] for h in C.live_hypotheses(f))
    n_sr1 = sum(len(C.sr1_universes(h, doc)) for f in doc["families"] for h in C.live_hypotheses(f))
    assert n_sr1 == 12 and len(m1["rows"]) == n_uni + n_sr1     # 7 + 02-D26 (B1-F09, B8-F295) + 02-D27 (B2-F54, B2-F53, B4-F217)
    assert all(r["converted"] or r["reason"] for r in m1["rows"])


def test_window_positions_hold_the_declared_sessions(panel):
    cache = F.FeatureCache(panel, enabled=False)
    p = {"anchor": "month_end_last_session", "entry_sessions": 2, "exit_offset": 1, "reversal_sessions": 1,
         "assets": 0b101}
    P = HB.TEMPLATES["fam_window"].build(cache, "rates", p)
    days = [np.datetime64(x, "D").astype(object) for x in panel.dates[:P.shape[0]]]
    i = max(k for k, d in enumerate(days) if d.year == days[0].year and d.month == days[0].month)
    assert list(P[i - 2:i + 3, 0]) == [1.0, 1.0, 1.0, 1.0, -1.0]   # E..X held, one reversal session
    assert (P[:, 1] == 0).all() and (P[:, 2] == P[:, 0]).all()     # only the masked assets


def test_spread_and_lead_use_only_past_rows(panel):
    cache = F.FeatureCache(panel, enabled=False)
    S = HB.TEMPLATES["fam_spread"].build(cache, "commodity", {"a": 0, "b": 1, "wa": 1.0, "wb": -1.0,
                                                              "lookback": 63, "threshold": 1.0})
    assert np.allclose(np.abs(S[:, 0]) + np.abs(S[:, 1]), np.where(S[:, 0] != 0, 1.0, 0.0))
    assert (S[:, 2:] == 0).all() and (S[:62] == 0).all()                 # no z-score before a full window
    L = HB.TEMPLATES["fam_lead"].build(cache, "rates", {"driver_domain": "commodity", "driver": 8, "lookback": 21,
                                                        "threshold": 0.0, "assets": 0b1100})
    assert (L[:21] == 0).all() and set(np.unique(L[:, 2])) <= {-1.0, 0.0, 1.0}


# ---------------------------------------------------------------- chat 03's review of PR #122 (vendor-panel safety)

class _Timing:
    def __init__(self, a):
        self.feature_shift = a


class _VendorStub:
    """The two things the templates read from a chat-03 vendor panel: ``meta`` (it is a vendor panel) and
    ``timing`` (feature shifts per domain). Synthetic random-walk columns only."""

    def __init__(self, shifts, T=300, A=3, seed=3):
        rng = np.random.default_rng(seed)
        self.cum = {d: np.cumsum(rng.normal(0, 0.01, (T, A)), axis=0) for d in shifts}
        self.meta = {d: tuple(range(A)) for d in shifts}
        self.timing = {d: _Timing(a) for d, a in shifts.items()}
        self.dates = np.arange(np.datetime64("2001-01-01"), np.datetime64("2001-01-01") + np.timedelta64(T, "D"))
        self.data_hash = f"stub-{seed}-{T}"

    def domains(self):
        return tuple(self.cum)


class _StubCache:
    def __init__(self, panel):
        self.panel = panel

    def get(self, dom, name):
        assert name == "cum"
        return self.panel.cum[dom]


def _lead(cache, **kw):
    p = {"driver_domain": "commodity", "driver": 1, "lookback": 5, "threshold": 0.0, "assets": 0b1, **kw}
    return HB.TEMPLATES["fam_lead"].build(cache, "rates", p)


def test_lead_shifts_a_slower_drivers_rows_by_the_feature_shift_difference():
    """03 review (1): a driver known 3 rows later than the traded domain's rows is read 3 rows back."""
    fast = _StubCache(_VendorStub({"rates": 0, "commodity": 0}))
    slow = _StubCache(_VendorStub({"rates": 1, "commodity": 4}))
    assert HB.driver_shift(slow, "commodity", "rates") == 3 and HB.driver_shift(slow, "rates", "commodity") == 0
    a, b = _lead(fast), _lead(slow)
    assert np.array_equal(b[3:], a[:-3]) and (b[:3] == 0).all()
    # point in time: changing the driver at row t changes no position before row t + 3
    t = 150
    bumped = _VendorStub({"rates": 1, "commodity": 4})
    bumped.cum["commodity"][t:, 1] += 1.0
    c = _lead(_StubCache(bumped))
    assert np.array_equal(c[: t + 3], b[: t + 3]) and not np.array_equal(c, b)
    # a faster driver is not moved earlier
    assert np.array_equal(_lead(_StubCache(_VendorStub({"rates": 4, "commodity": 1}))), a)


def test_vendor_panel_without_timing_is_refused():
    stub = _VendorStub({"rates": 0, "commodity": 0})
    stub.timing = {}
    with pytest.raises(HB.PanelIndexError, match="timing"):
        _lead(_StubCache(stub))


def test_out_of_range_columns_raise_on_a_vendor_panel_and_never_wrap(panel):
    """03 review (2): ``% A`` traded another root; a bundle addressing a missing column is refused."""
    v = _StubCache(_VendorStub({"rates": 0, "commodity": 0}))
    with pytest.raises(HB.PanelIndexError):
        _lead(v, driver=3)
    with pytest.raises(HB.PanelIndexError):
        _lead(v, assets=0b1000)
    with pytest.raises(HB.PanelIndexError):
        HB.TEMPLATES["fam_spread"].build(v, "rates", {"a": 0, "b": 5, "wa": 1.0, "wb": -1.0, "lookback": 20,
                                                      "threshold": 0.5})
    # HTE's synthetic panel (the PIT probe's corner points): flat, not another column
    cache = F.FeatureCache(panel, enabled=False)
    A = cache.get("commodity", "cum").shape[1]
    S = HB.TEMPLATES["fam_spread"].build(cache, "commodity", {"a": A, "b": 0, "wa": 1.0, "wb": -1.0,
                                                              "lookback": 20, "threshold": 0.0})
    assert (S == 0).all()


def test_fx_spot_ids_are_not_inverted():
    """chat 03's fx_spot domain already returns the non-USD currency's value for every pair (FX_USDJPY included),
    which is the catalogue's convention: masks carry no sign."""
    layout = {"fx": ("FX_EURUSD", "FX_USDJPY")}
    mask, why = HB._mask(layout, HB.DRAFT_NORGATE_ROOTS, ["EUR", "JPY"], "fx")
    assert why is None and mask == 0b11


def test_root_map_follows_chat_03s_instrument_file():
    """03 review (4): the gilt is R (G is gasoil), Brent B, JGB JB, ASX 10-year XT; FX on spot ids; ZQ2, LBS and ES
    are not converted."""
    M = HB.DRAFT_NORGATE_ROOTS
    assert (M["G"], M["CO"], M["JB"], M["XM"], M["LGO"]) == ("R", "B", "JB", "XT", "G")
    assert "LBS" not in M and "LBS" in HB.UNMAPPED
    assert M["ZQ2"] == "ZQ2" and HB.SPREADS["ZQ2"] == ("ZQ",)       # chat 03's rank-2 SpreadSpec (columns.py ZQ2)
    assert M["ES"] == "ES" and HB.EXPORT_2026_11_LAYOUT["equity"] == ("ES",)     # chat 03's equity domain
    fx = [k for k, v in M.items() if v.startswith("FX_")]
    assert all(M[k] in (f"FX_{k}USD", f"FX_USD{k}") for k in fx) and len(fx) == 28
    assert not set(M.values()) & {"6J", "6S", "6A", "6C", "6N", "BRN", "FLG", "JGB", "YM", "LBS"}
    layout = {"rates": ("FGBL", "R"), "commodity": ("CL", "B")}
    _, why = HB._mask(layout, M, ["TY"], "rates")
    assert why.startswith("awaiting re-export")
    _, why = HB._mask(layout, M, ["ZQ2"], "rates")
    assert why.startswith("awaiting re-export")


def test_manifest_records_layout_modules_and_the_root_map(tmp_path):
    """03 review (3) and (5): what chat 03's --bundles requires; records stay synthetic."""
    bundles, manifest = HB.convert(density="coarse", keys={"B1-F16"})
    assert manifest["layout"] == {d: list(r) for d, r in HB.REHEARSAL_LAYOUT.items()}
    assert manifest["template_modules"] == ["manhattan.families.hte_bundles"]
    assert manifest["root_map_sha256"] == HB.root_map_sha256(HB.REHEARSAL_ROOT_MAP)
    _, full = HB.convert(density="coarse")
    assert "h41_reserves" in full["declared_names"] and full["needs_activity"] is True
    assert all(b.family["synthetic"] is True and b.hypothesis["synthetic"] is True for b in bundles)
    HB.write(bundles, manifest, tmp_path)
    with pytest.raises(HB.ConvertError, match="layout"):
        HB.write(bundles, {**manifest, "layout": {}}, tmp_path / "x")
    with pytest.raises(HB.ConvertError, match="sha256"):
        HB.write(bundles, {**manifest, "root_map_sha256": "0" * 64}, tmp_path / "y")


def test_converted_families_register_run_and_reconcile_on_a_synthetic_panel(tmp_path, panel):
    bundles, manifest = HB.convert(density="coarse")
    ws = Workspace(tmp_path)
    reg = ws.registry()
    reg.submit(bundles)
    fr = reg.freeze()
    assert fr["n_candidates"] == manifest["candidates"]
    # R4: every registered candidate is in the candidate map, with its variants and executables
    mapped = {r["candidate"]: r for r in manifest["candidate_map"]}
    fv = ws.registry().frozen()
    assert {fv.candidate_hash(i) for i in range(len(fv))} == set(mapped)
    assert all(r["variants"] and len(r["variants"]) == len(r["executables"]) for r in mapped.values())
    assert sum(r["campaign"] for r in mapped.values()) * 4 == len(mapped)          # c1 x equal of c1/c2 x 2
    out = Runner(ws, panel, Policy(), chunk_size=256, workers=1).run()
    rec = reconcile(ws, out["run_id"])
    assert rec["state"] == "closed" and rec["violations"] == []


def test_bundles_round_trip_through_files(tmp_path):
    bundles, manifest = HB.convert(density="coarse", keys={"B3-F147", "B1-F16", "B3-F130"})
    assert {r["key"] for r in manifest["rows"] if r["converted"]} == {"B3-F147", "B1-F16", "B3-F130"}
    HB.write(bundles, manifest, tmp_path)
    back = HB.read(tmp_path)
    assert [R.ids.full_hash(b.spec) for b in back] == [R.ids.full_hash(b.spec) for b in bundles]


def test_the_rehearsal_driver_needs_chat_03s_screen_and_says_so():
    import importlib.util
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    spec = importlib.util.spec_from_file_location("m02_rehearsal", root / "scripts" / "manhattan_families_rehearsal.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    if (root / "scripts" / "manhattan_real_screen.py").exists():
        pytest.skip("chat 03's screen is present: the rehearsal itself is run by hand (README, HTE bundles)")
    with pytest.raises(SystemExit, match="PR #124"):
        m._rs()


def test_coverage_adds_up_and_counts_awaiting_reexport_separately():
    cov = HB.coverage(density="coarse")
    assert cov["converted"]["executables"] + sum(x["executables"] for x in cov["not_converted"].values()) \
        == cov["total"]["executables"]
    assert 0 < cov["share"]["executables"] < 1
    assert any(k.startswith("awaiting re-export") for k in cov["not_converted"])


def test_xs_ranks_a_complete_cross_section_and_is_point_in_time():
    stub = _VendorStub({"commodity": 0}, T=400, A=6, seed=11)
    p = {"char": "skew", "window": 60, "transform": "level", "lookback": 5, "n_long": 2, "assets": 0b111111}
    X = HB.TEMPLATES["fam_xs"].build(_StubCache(stub), "commodity", p)
    live = np.abs(X).sum(axis=1) > 0
    assert not live[:64].any() and live[64:].all()                  # 60-row window + 5-row mean
    assert np.allclose(X[live].sum(axis=1), 0.0) and set(np.unique(X)) <= {-0.25, 0.0, 0.25}
    # the top two by the characteristic are long
    c = HB._characteristic(stub.cum["commodity"], "skew", 60)
    lvl = c[-5:].mean(axis=0)
    assert set(np.flatnonzero(X[-1] > 0)) == set(np.argsort(lvl)[-2:])
    t = 250
    bumped = _VendorStub({"commodity": 0}, T=400, A=6, seed=11)
    bumped.cum["commodity"][t + 1:] += np.random.default_rng(1).normal(0, 0.05, (400 - t - 1, 6)).cumsum(axis=0)
    Y = HB.TEMPLATES["fam_xs"].build(_StubCache(bumped), "commodity", p)
    assert np.array_equal(X[: t + 1], Y[: t + 1])
    w = HB._characteristic(stub.cum["commodity"], "w52", 30)
    assert (w[29:] <= 0).all() and np.isnan(w[:29]).all()


def test_ratio_aliases_and_h10_drivers_convert_on_the_export_layout():
    _, man = HB.convert(density="coarse", layout=HB.EXPORT_2026_11_LAYOUT, root_map=HB.DRAFT_NORGATE_ROOTS,
                        keys={"B1-F40", "B1-F49", "B3-F158", "B3-F134", "B4-F208"})
    got = {r["key"]: r.get("template") for r in man["rows"] if r["converted"]}
    assert got == {"B1-F40": "fam_spread", "B1-F49": "fam_spread", "B3-F158": "fam_spread", "B3-F134": "fam_lead",
                   "B4-F208": "fam_xs"}


def test_own_characteristics_streak_and_rvol():
    cum = np.cumsum(np.array([[0.0], [0.01], [0.02], [-0.01], [-0.01], [0.0], [0.03]]), axis=0)
    st = HB._characteristic(cum, "streak", 1)[:, 0]
    assert np.isnan(st[0]) and list(st[1:]) == [1.0, 2.0, -1.0, -2.0, 0.0, 1.0]
    stub = _VendorStub({"commodity": 0}, T=200, A=3, seed=4)
    p = {"char": "rvol", "window": 20, "transform": "change", "lookback": 5, "threshold": 0.0, "assets": 0b11}
    O = HB.TEMPLATES["fam_own"].build(_StubCache(stub), "commodity", p)
    assert (O[:, 2] == 0).all() and (O[:25] == 0).all() and set(np.unique(O)) <= {-1.0, 0.0, 1.0}
    rv = HB._characteristic(stub.cum["commodity"], "rvol", 20)
    assert np.array_equal(O[-1, :2], np.sign(rv[-1, :2] - rv[-6, :2]))


def test_signed_window_holds_the_sign_of_the_period_to_date_difference():
    stub = _VendorStub({"rates": 0, "fx": 0}, T=300, A=3, seed=8)
    stub.dates = np.array([np.datetime64("2001-01-01") + np.timedelta64(i, "D") for i in range(300)])
    p = {"anchor": "month_end_last_session", "entry_sessions": 2, "exit_offset": 1, "lookback": 1,
         "threshold": 0.0, "period": "M", "plus_domain": "rates", "plus_mask": 0b001, "minus_domain": "rates",
         "minus_mask": 0b110, "assets": 0b011}
    P = HB.TEMPLATES["fam_signed"].build(_StubCache(stub), "fx", p)
    days = [np.datetime64(x, "D").astype(object) for x in stub.dates]
    i = max(k for k, d in enumerate(days) if (d.year, d.month) == (2001, 3))          # last row of March
    j = max(k for k, d in enumerate(days) if (d.year, d.month) == (2001, 2))          # last row of February
    c = stub.cum["rates"]
    v = (c[i - 3, 0] - c[j, 0]) - (c[i - 3, 1:] - c[j, 1:]).mean()                    # known before the window
    assert list(P[i - 2:i + 2, 0]) == [np.sign(v)] * 4 and P[i - 3, 0] == 0 and P[i + 2, 0] == 0
    assert (P[:, 2] == 0).all() and (P[:, 0] == P[:, 1]).all()


class _ActivityStub(_VendorStub):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        rng = np.random.default_rng(5)
        self.act = {d: {"volume": np.exp(rng.normal(8, 0.6, c.shape)), "oi": np.exp(10 + np.cumsum(
            rng.normal(0, 0.02, c.shape), axis=0))} for d, c in self.cum.items()}
        self.roll = {d: np.zeros(c.shape, bool) for d, c in self.cum.items()}

    def activity(self, dom):
        return {"volume": self.act[dom]["volume"], "open_interest": self.act[dom]["oi"]}

    def rolls(self, dom):
        return self.roll[dom]


class _ActivityCache(_StubCache):
    def get(self, dom, name):
        if name in ("volume", "oi"):
            return self.panel.act[dom][name]
        return super().get(dom, name)


def test_volume_and_open_interest_characteristics():
    stub = _ActivityStub({"commodity": 0}, T=120, A=2, seed=2)
    stub.roll["commodity"][60, 0] = True
    get = HB._activity(_ActivityCache(stub), "commodity", np.array([0, 1]))
    c = stub.cum["commodity"]
    cov = HB._characteristic(c, "cover", 1, get)
    r = c[1:] - c[:-1]
    o = stub.act["commodity"]["oi"]
    want = np.where(o[1:] < o[:-1], r, 0.0)
    assert np.isnan(cov[61, 0]) and cov[61, 1] == want[60, 1]                 # the row after a roll is NaN
    assert np.array_equal(np.delete(cov[1:, 0], 60), np.delete(want[:, 0], 60))
    ab = HB._characteristic(c, "abvol", 20, get)
    v = stub.act["commodity"]["volume"]
    t = 50
    assert ab[t, 0] == (r[t - 1, 0] if v[t, 0] > 2 * v[t - 20:t, 0].mean() else 0.0)
    tv = HB._characteristic(c, "turnover", 10, get)
    assert np.isclose(tv[30, 1], (v[21:31, 1] / o[21:31, 1]).mean())
    assert np.isfinite(HB._characteristic(c, "cgo", 30, get)[40]).all()


def test_observation_transforms_match_the_catalogue_kinds():
    from manhattan.families import kinds as K
    # weekly-like releases: period changes every 3 rows; a revision of observation 2 at row 7 is ignored (one vintage)
    period = np.repeat(np.arange(6.0), 3)
    value = np.repeat(np.array([1.0, 4.0, 2.0, 8.0, 5.0, 7.0]), 3)
    value[7] = 2.5                                             # revision of observation 2, seen at row 7 only
    age = np.tile([1.0, 2.0, 3.0], 6)
    for how, L in (("level", 2), ("change", 2), ("zscore", 3)):
        x = HB.obs_transform(value, period, age, how, L, 10)
        for t in range(18):
            obs = list(np.array([1.0, 4.0, 2.0, 8.0, 5.0, 7.0])[: int(period[t]) + 1])   # first-published only
            want = K.transform(np.array(obs), how, L)
            assert (np.isnan(want) and np.isnan(x[t])) or np.isclose(x[t], want), (how, t)
    assert np.isnan(HB.obs_transform(value, period, age, "level", 1, 2)[2])     # older than max_age: fail closed


def test_series_template_reads_declared_arrays_by_root():
    stub = _VendorStub({"rates": 0}, T=40, A=3, seed=1)
    stub.meta = {"rates": tuple(type("M", (), {"root": r})() for r in ("ZT", "ZF", "ZN"))}
    period = np.repeat(np.arange(10.0), 4)
    vals = {"a": np.repeat(np.arange(10.0), 4), "b": np.repeat(-np.arange(10.0), 4)}
    stub.declared = lambda n: {"value": vals[n], "period": period, "age_days": np.zeros(40)}
    p = {"series": "ZN=a@1|ZT=b@0.5", "transform": "change", "lookback": 1, "threshold": 0.0, "max_age_days": 5}
    P = HB.TEMPLATES["fam_series"].build(_StubCache(stub), "rates", p)
    assert (P[:4] == 0).all() and (P[4:, 2] == 1.0).all() and (P[4:, 0] == -0.5).all() and (P[:, 1] == 0).all()
    with pytest.raises(HB.PanelIndexError):
        HB.TEMPLATES["fam_series"].build(_StubCache(stub), "rates", {**p, "series": "FGBL=a@1"})


def test_declared_sets_are_current():
    import json
    d = json.loads(HB.DECLARED_SETS_PATH.read_text())
    assert d["sets"] == HB.series_sets()


def test_event_window_converts_with_chat_03s_event_names_and_holds_the_window():
    _, man = HB.convert(density="coarse", layout=HB.EXPORT_2026_11_LAYOUT, root_map=HB.DRAFT_NORGATE_ROOTS,
                        keys={"B4-F228"})
    row = next(r for r in man["rows"] if r["key"] == "B4-F228")
    assert row["template"] == "fam_event"
    assert HB.EVENT_NAMES["mine_disruptions:copper"].startswith("event:")
    assert set(man["declared_names"]) == {HB.EVENT_NAMES["mine_disruptions:copper"]}
    stub = _VendorStub({"commodity": 0}, T=30, A=2, seed=1)
    stub.meta = {"commodity": tuple(type("M", (), {"root": r})() for r in ("CL", "HG"))}
    rs = np.array([np.nan] * 5 + list(range(25)), float)
    val = np.where(np.arange(30) < 5, np.nan, -1.0)
    known = np.array([np.nan] * 8 + list(range(22)), float)           # known three rows after the event date
    stub.declared = lambda n: {"value": val, "rows_since": rs, "age_days": rs, "rows_to_next": np.full(30, np.nan),
                               "value_known": val, "rows_since_known": known}
    p = {"events": "HG=event:test:mine_disruption:direction@1", "anchor": "availability",
         "direction_filter": 0, "constant_value": 0, "entry_delay_sessions": 2, "hold_sessions": 3}
    P = HB.TEMPLATES["fam_event"].build(_StubCache(stub), "commodity", p)
    assert list(np.flatnonzero(P[:, 1])) == [10, 11, 12] and (P[10:13, 1] == -1).all() and (P[:, 0] == 0).all()
    Q = HB.TEMPLATES["fam_event"].build(_StubCache(stub), "commodity", {**p, "anchor": "event_date"})
    assert list(np.flatnonzero(Q[:, 1])) == [7, 8, 9]


def test_manifest_pins_every_formula_the_bundles_read(monkeypatch):
    from manhattan.families import columns as DC
    _, man = HB.convert(density="coarse", layout=HB.EXPORT_2026_11_LAYOUT, root_map=HB.DRAFT_NORGATE_ROOTS,
                        keys={"B3-F158", "B5-F247"})
    assert set(man["formulas"]) == {"oilshare", "streak"}
    before = man["formulas_sha256"]
    monkeypatch.setitem(DC.COLUMNS, "oilshare", {**DC.COLUMNS["oilshare"], "params": {"legs": {"ZL": 1.0, "ZM": -0.9}}})
    _, again = HB.convert(density="coarse", layout=HB.EXPORT_2026_11_LAYOUT, root_map=HB.DRAFT_NORGATE_ROOTS,
                          keys={"B3-F158", "B5-F247"})
    assert again["formulas_sha256"] != before


def test_named_columns_are_registered_only_where_the_panel_holds_their_roots():
    _, reh = HB.convert(density="coarse", keys={"B1-F35"})
    assert all(not r["converted"] for r in reh["rows"]) and any("named column" in r["reason"] for r in reh["rows"])
    _, real = HB.convert(density="coarse", layout=HB.EXPORT_2026_11_LAYOUT, root_map=HB.DRAFT_NORGATE_ROOTS,
                         keys={"B1-F35"})
    assert all(r["converted"] and r["template"] == "fam_series" for r in real["rows"])


def test_every_bundle_registers_the_primary_binding_for_chat_01s_stages():
    """chat 03's screen_stages refuses a variant without its primary binding (c1 x equal); every spec has it and
    every grid point's c1 x equal candidate is in the candidate map."""
    bundles, man = HB.convert(density="coarse", layout=HB.EXPORT_2026_11_LAYOUT, root_map=HB.DRAFT_NORGATE_ROOTS)
    assert bundles
    for b in bundles:
        assert "c1" in b.spec["bindings"]["cost_model"] and "equal" in b.spec["bindings"]["sizing"]
    pts = {}
    for r in man["candidate_map"]:
        key = (r["hte_spec"], json.dumps(r["params"], sort_keys=True))
        pts.setdefault(key, set()).add((r["cost"], r["sizing"]))
    assert all(("c1", "equal") in v for v in pts.values())




def test_event_rules_downgrades_only_and_price_quote_convention():
    """B1-F03 (master, 2026-12-22): direction -1 only, entered +1. B4-F226: rate-terms direction on price-quoted bond
    futures enters with weight -1 (declared quote_convention)."""
    from manhattan.families import columns as DC
    stub = _VendorStub({"rates": 0}, T=30, A=2, seed=1)
    stub.meta = {"rates": tuple(type("M", (), {"root": r})() for r in ("FGBL", "R"))}
    known = np.array([np.nan] * 5 + list(range(25)), float)
    val = np.where(np.arange(30) < 15, -1.0, 1.0)                 # a downgrade, then an upgrade from row 15
    known[15:] = np.arange(15)
    stub.declared = lambda n: {"value": val, "rows_since": known, "age_days": known, "value_known": val,
                               "rows_since_known": known, "rows_to_next": np.full(30, np.nan)}
    base = {"events": "FGBL=e@1", "anchor": "availability", "entry_delay_sessions": 0, "hold_sessions": 3}
    P = HB.TEMPLATES["fam_event"].build(_StubCache(stub), "rates", {**base, "direction_filter": -1,
                                                                     "constant_value": 1})
    assert list(np.flatnonzero(P[:, 0])) == [5, 6, 7] and (P[5:8, 0] == 1).all()     # the upgrade is ignored
    Q = HB.TEMPLATES["fam_event"].build(_StubCache(stub), "rates", {**base, "events": "FGBL=e@-1",
                                                                     "direction_filter": 0, "constant_value": 0})
    assert (Q[5:8, 0] == 1).all() and (Q[15:18, 0] == -1).all()                      # cut -> long bonds
    _, man = HB.convert(density="coarse", layout=HB.EXPORT_2026_11_LAYOUT, root_map=HB.DRAFT_NORGATE_ROOTS,
                        keys={"B1-F03"})
    assert man["event_rules"] == {"B1-F03": DC.event_rule_sha256("B1-F03")}
    b, _ = HB.convert(density="coarse", layout=HB.EXPORT_2026_11_LAYOUT, root_map=HB.DRAFT_NORGATE_ROOTS,
                      keys={"B1-F03"})
    assert all(x.spec["grid"]["direction_filter"] == [-1] and x.spec["grid"]["constant_value"] == [1] for x in b)
    doc = C.with_density(N.merged(C.load(HB.LATEST)), "coarse")
    h = next(f for f in doc["families"] if f["key"] == "B4-F226")["hypotheses"][0]
    e, _ = HB._event_entries(h, HB.DRAFT_NORGATE_ROOTS, ["TY", "RX", "G", "CGB"])
    assert e and all(x.endswith("@-1") for x in e.split("|"))


def test_first_forward_batch_follows_the_rule():
    from manhattan.families import forward_batch as FB
    e = FB.eligible(density="coarse")
    order = [f["key"] for f in N.merged(C.load(HB.LATEST))["families"]]
    assert e == sorted(e, key=order.index) and FB.first_batch(density="coarse") == e[:FB.BATCH_SIZE]
    _, man = HB.convert(density="coarse", layout=HB.EXPORT_2026_11_LAYOUT, root_map=HB.DRAFT_NORGATE_ROOTS,
                        keys=set(e[:5]))
    assert all(r["converted"] for r in man["rows"])


def test_record_calendar_window_holds_around_known_anchors():
    stub = _VendorStub({"commodity": 0}, T=40, A=2, seed=1)
    anchors = [12, 30]
    rs = np.full(40, np.nan)
    rn = np.full(40, np.nan)
    for t in range(40):
        past = [a for a in anchors if a <= t]
        fut = [a for a in anchors if a > t]
        rs[t] = t - past[-1] if past else np.nan
        rn[t] = fut[0] - t if fut else np.nan
    stub.declared = lambda n: {"value": np.ones(40), "rows_since": rs, "rows_to_next": rn, "age_days": rs}
    p = {"calendar": "event:rule_calendars:x", "entry_sessions": 2, "exit_offset": 1, "reversal_sessions": 2,
         "assets": 0b01}
    P = HB.TEMPLATES["fam_recwin"].build(_StubCache(stub), "commodity", p)
    assert list(np.flatnonzero(P[:, 0] == 1)) == [10, 11, 12, 13, 28, 29, 30, 31]
    assert list(np.flatnonzero(P[:, 0] == -1)) == [14, 15, 32, 33] and (P[:, 1] == 0).all()


def test_partial_calendars_and_the_coupon_substitution():
    _, man = HB.convert(density="coarse", layout=HB.EXPORT_2026_11_LAYOUT, root_map=HB.DRAFT_NORGATE_ROOTS,
                        keys={"B2-F55", "B2-F56", "B2-F68"})
    rows = {r["key"]: r for r in man["rows"]}
    assert rows["B2-F55"]["converted"] and rows["B2-F55"]["template"] == "fam_recwin"
    assert rows["B2-F56"]["converted"]                      # Peru's SUNAT dates served (chat 03, febb040)
    assert HB.bucket(rows["B2-F68"]["reason"]) == "declared series unserved: licensed"     # master, 2026-12-22
    assert HB.DECLARED_NAMES["ust_coupon_sizes"] == "ust_refunding_sizes" and not HB.REJECTED_PROXIES


def test_first_notice_windows_are_per_root():
    stub = _VendorStub({"commodity": 0}, T=20, A=2, seed=1)
    rn = np.full((20, 2), np.nan)
    rs = np.full((20, 2), np.nan)
    for t in range(20):
        rn[t, 0], rs[t, 0] = (8 - t, np.nan) if t < 8 else (np.nan, t - 8)      # root 0: notice on row 8
    stub.act = {"commodity": {"rows_to_notice": rn, "rows_since_notice": rs}}   # root 1 cash-settled: NaN

    class Cache(_StubCache):
        def get(self, dom, name):
            return self.panel.act[dom][name] if name in ("rows_to_notice", "rows_since_notice") else \
                super().get(dom, name)
    p = {"calendar": "feat:notice", "entry_sessions": 2, "exit_offset": 0, "reversal_sessions": 1, "assets": 0b11}
    P = HB.TEMPLATES["fam_recwin"].build(Cache(stub), "commodity", p)
    assert list(np.flatnonzero(P[:, 0] == 1)) == [6, 7, 8] and list(np.flatnonzero(P[:, 0] == -1)) == [9]
    assert (P[:, 1] == 0).all()


def test_central_bank_meeting_windows_read_the_instruments_own_bank():
    b, man = HB.convert(density="coarse", layout=HB.EXPORT_2026_11_LAYOUT, root_map=HB.DRAFT_NORGATE_ROOTS,
                        keys={"B3-F129"})
    cal = {r["universe"]: x.spec["grid"]["calendar"] for r, x in
           zip([r for r in man["rows"] if r["converted"]], b)}
    assert cal["U_RX1"] == ["event:cb_decisions:meeting@bank=ecb"]
    assert cal["U_GILT1"] == ["event:cb_decisions:meeting@bank=boe"]
    assert HB.PARTIAL_CALENDARS["record:gold_festival_dates"][0] == "accept"      # all three festivals served


def test_msci_review_family_is_never_servable_licensed():
    """Master (2026-12-22): B2-F68's weight changes are MSCI's licensed content, so it is never servable, not a
    temporary partial calendar."""
    _, man = HB.convert(density="coarse", layout=HB.POST_REEXPORT_LAYOUT, root_map=HB.DRAFT_NORGATE_ROOTS,
                        keys={"B2-F68"})
    rows = [r for r in man["rows"] if r["hte_domain"] is not None]
    assert rows and all(not r["converted"] for r in rows)
    assert {HB.bucket(r["reason"]) for r in rows} == {"declared series unserved: licensed"}


class _PostPanel:
    """A synthetic vendor-like panel with the post-re-export layout (roots by name, timing, every view chat 03
    serves), to check that each re-export bundle's template runs on its real roots. Random numbers only."""

    def __init__(self, layout, T=320, seed=3):
        rng = np.random.default_rng(seed)
        self.layout = layout
        self.cum = {d: np.cumsum(rng.normal(0, 0.01, (T, len(rs))), axis=0) for d, rs in layout.items()}
        self.meta = {d: tuple(type("M", (), {"root": r})() for r in rs) for d, rs in layout.items()}
        self.timing = {d: _Timing(i % 2) for i, d in enumerate(layout)}
        self.dates = np.arange(np.datetime64("2005-01-03"), np.datetime64("2005-01-03") + np.timedelta64(T, "D"))
        self.data_hash = f"post-{seed}"
        self.rng = rng
        self.T = T

    def domains(self):
        return tuple(self.cum)

    def activity(self, dom):
        n = self.cum[dom].shape
        return {"volume": np.exp(self.rng.normal(8, .5, n)), "open_interest": np.exp(self.rng.normal(10, .2, n))}

    def rolls(self, dom):
        return np.zeros(self.cum[dom].shape, bool)

    def declared(self, name):
        T = self.T
        per = (np.arange(T) // 5).astype(float)
        rs = (np.arange(T) % 20).astype(float)
        return {"value": self.rng.normal(0, 1, T), "period": per, "age_days": np.zeros(T), "rows_since": rs,
                "rows_to_next": 20 - rs, "value_known": np.sign(self.rng.normal(0, 1, T)), "rows_since_known": rs}


class _PostCache:
    def __init__(self, panel):
        self.panel = panel

    def get(self, dom, name, **kw):
        pn = self.panel
        if name == "cum":
            return pn.cum[dom]
        shape = pn.cum[dom].shape
        if name in ("volume", "oi", "dollar_volume", "turnover"):
            return np.exp(pn.rng.normal(8, .5, shape))
        if name in ("rows_to_notice", "rows_since_notice"):
            return (np.arange(shape[0]) % 21).astype(float)[:, None] * np.ones(shape)
        if name == "derived":
            return pn.rng.normal(0, 1, shape[0])
        return pn.rng.normal(0, 1, shape)


def test_every_reexport_bundle_binds_its_template_on_the_post_reexport_roots():
    ready = HB.reexport_readiness(density="coarse")
    assert ready and all(v["roots"] for v in ready.values())
    bundles, man = HB.convert(density="coarse", layout=HB.POST_REEXPORT_LAYOUT, root_map=HB.DRAFT_NORGATE_ROOTS,
                              keys=set(ready))
    assert bundles
    cache = _PostCache(_PostPanel(HB.POST_REEXPORT_LAYOUT))
    from manhattan.hte import registry as RG
    for b in bundles:
        p, _, _ = RG.point(b.spec, 0)
        out = HB.TEMPLATES[b.spec["template"]].build(cache, b.hypothesis["domain"], p)
        assert out.shape[1] == len(HB.POST_REEXPORT_LAYOUT[b.hypothesis["domain"]])
        assert np.isfinite(out).all()


def test_panel_derived_drivers_convert_as_features():
    _, man = HB.convert(density="coarse", layout=HB.EXPORT_2026_11_LAYOUT, root_map=HB.DRAFT_NORGATE_ROOTS,
                        keys={"B3-F137", "B3-F139", "B3-F149", "B3-F133"})
    assert all(r["converted"] and r["template"] == "fam_series" for r in man["rows"])
    assert HB._driver_feature("CL_minus_HG", HB.DRAFT_NORGATE_ROOTS) == "feat:diff:commodity:CL:HG"
    assert HB._driver_feature("cattle_feeding_margin", HB.DRAFT_NORGATE_ROOTS) == \
        "feat:lin:commodity:GF*-0.6,LE*1,ZC*-0.4"
    assert HB._driver_feature("rvol20:CL", HB.DRAFT_NORGATE_ROOTS) is None
    cache = _PostCache(_PostPanel(HB.EXPORT_2026_11_LAYOUT))
    arr = HB._series_arrays(cache, "fx", "feat:diff:commodity:CL:HG", 0, cache.panel.T)
    c = cache.panel.cum["commodity"]
    roots = list(HB.EXPORT_2026_11_LAYOUT["commodity"])
    d = HB.driver_shift(cache, "commodity", "fx")
    want = c[:, roots.index("CL")] - c[:, roots.index("HG")]
    assert np.allclose(arr[0][d:], want[: cache.panel.T - d])


def test_zq2_and_the_usd_cocoa_spread_convert_after_the_reexport():
    _, now = HB.convert(density="coarse", layout=HB.EXPORT_2026_11_LAYOUT, root_map=HB.DRAFT_NORGATE_ROOTS,
                        keys={"B3-F155", "B4-F207"})
    assert all(not r["converted"] and r["reason"].startswith("awaiting re-export") for r in now["rows"])
    b, post = HB.convert(density="coarse", layout=HB.POST_REEXPORT_LAYOUT, root_map=HB.DRAFT_NORGATE_ROOTS,
                         keys={"B3-F155", "B4-F207"})
    assert all(r["converted"] for r in post["rows"])
    name = HB._driver_feature("CC_minus_LCC_usd", HB.DRAFT_NORGATE_ROOTS)
    assert name == "feat:mlin:CC@commodity*1,C@commodity*-1,FX_GBPUSD@fx*-1"
    cache = _PostCache(_PostPanel(HB.POST_REEXPORT_LAYOUT))
    v = HB._series_arrays(cache, "commodity", name, 0, cache.panel.T)[0]
    pn, lay = cache.panel, HB.POST_REEXPORT_LAYOUT
    cc = pn.cum["commodity"][:, list(lay["commodity"]).index("CC")]
    lcc = pn.cum["commodity"][:, list(lay["commodity"]).index("C")]
    d = HB.driver_shift(cache, "fx", "commodity")
    gbp = np.full(pn.T, np.nan)
    gbp[d:] = pn.cum["fx"][: pn.T - d, list(lay["fx"]).index("FX_GBPUSD")]
    assert np.allclose(v, cc - lcc - gbp, equal_nan=True)
    for x in b:
        p, _, _ = RG_point(x.spec)
        assert np.isfinite(HB.TEMPLATES[x.spec["template"]].build(cache, x.hypothesis["domain"], p)).all()


def RG_point(spec):
    from manhattan.hte import registry as RG
    return RG.point(spec, 0)


def test_queued_views_and_series_flip_on_when_served(monkeypatch):
    assert HB.PANEL_VIEWS_SERVED == {"downbeta", "inflbeta", "limit"}       # chat 03 serves all three (4b74042)
    monkeypatch.setattr(HB, "PANEL_VIEWS_SERVED", frozenset())
    _, man = HB.convert(density="coarse", layout=HB.EXPORT_2026_11_LAYOUT, root_map=HB.DRAFT_NORGATE_ROOTS,
                        keys={"B3-F186", "B4-F204", "B1-F11"})
    # rate_diff_2y is served for the G10 core (chat 03, beaff3f): only B1-F11 on U_G10FX_CORE4 converts today
    assert [(r["key"], r["universe"]) for r in man["rows"] if r["converted"]] == [("B1-F11", "U_G10FX_CORE4")]
    class All(tuple):
        def __contains__(self, x):
            return True
    monkeypatch.setattr(HB, "PANEL_VIEWS_SERVED", frozenset({"limit", "inflbeta"}))
    monkeypatch.setattr(HB, "SERIES_SETS", All())
    served = {k: ({"kind": "series", "name": k} if k.startswith("rate_diff_2y") else v) for k, v in HB.SERVED.items()}
    monkeypatch.setattr(HB, "SERVED", served)
    monkeypatch.setattr(HB, "DECLARED_NAMES", {**HB.DECLARED_NAMES, **{k: k for k in served if k.startswith("rate_diff_2y")}})
    monkeypatch.setattr(HB.R, "validate_bundle", lambda b: [])
    b, man = HB.convert(density="coarse", layout=HB.EXPORT_2026_11_LAYOUT, root_map=HB.DRAFT_NORGATE_ROOTS,
                        keys={"B3-F186", "B4-F204", "B1-F11"})
    conv = {(r["key"], r["universe"]): r.get("template") for r in man["rows"] if r["converted"]}
    assert conv[("B3-F186", "U_LIMIT5")] == "fam_own" and conv[("B4-F204", "U_CMDTY8")] == "fam_xs"
    assert any(k[0] == "B1-F11" and t == "fam_series" for k, t in conv.items())
    cache = _PostCache(_PostPanel(HB.EXPORT_2026_11_LAYOUT))
    for x in b:
        p, _, _ = RG_point(x.spec)
        assert np.isfinite(HB.TEMPLATES[x.spec["template"]].build(cache, x.hypothesis["domain"], p)).all()


def test_served_subset_rule_sr1():
    """SR/1 (02-D19, on by default): only permanent blocks, separable signals, >= 2 and >= half of the universe
    kept; each ~SR1 row has its own hypothesis id, its parent and the kept and dropped lists, also in the manifest."""
    _, on = HB.convert(density="coarse", layout=HB.EXPORT_2026_11_LAYOUT, root_map=HB.DRAFT_NORGATE_ROOTS,
                       keys={"B1-F16", "B3-F152", "B1-F24"})
    r16 = next(r for r in on["rows"] if r["key"] == "B1-F16" and r["universe"] == "U_DMXUS3~SR1[-JB]")
    parent = next(r for r in on["rows"] if r["key"] == "B1-F16" and r["universe"] == "U_DMXUS3")
    assert not parent["converted"] and "restricted" not in parent                  # the parent row is unchanged
    assert parent["sr1"] == "U_DMXUS3~SR1[-JB]"                                     # W6: and says where it runs
    assert r16["converted"] and r16["hypothesis"] != parent["hypothesis"]
    assert r16["restricted"] == {"rule": "SR/1", "parent": parent["hypothesis"], "parent_universe": "U_DMXUS3",
                                 "kept": ["G", "RX"], "dropped": ["JB"]}
    assert on["sr1"]["rule"] == C.SR1_RULE and on["sr1"]["restricted"] == [
        {"parent": parent["hypothesis"], "hypothesis": r16["hypothesis"], "universe": "U_DMXUS3~SR1[-JB]",
         "kept": ["G", "RX"], "dropped": ["JB"]}]
    assert all(not r.get("restricted") for r in on["rows"] if r["key"] in ("B3-F152", "B1-F24"))   # spread; 1 root
    assert HB._sr1_subset({"signal": {"kind": "spread_ts"}}, HB.EXPORT_2026_11_LAYOUT, HB.DRAFT_NORGATE_ROOTS,
                          ["RX", "G", "JB"]) is None
    assert HB._sr1_subset({"signal": {"kind": "series_ts"}}, HB.EXPORT_2026_11_LAYOUT, HB.DRAFT_NORGATE_ROOTS,
                          ["TY", "RX", "JB"]) is None          # TY waits for the re-export: no restriction
    # W4: a cross-section keeps at least three; W5: permanence is the structured set, delisting excluded
    xs = {"signal": {"kind": "series_xs"}}
    assert HB._sr1_subset(xs, HB.POST_REEXPORT_LAYOUT, HB.DRAFT_NORGATE_ROOTS, ["RX", "G", "JB"]) is None
    assert HB._sr1_subset(xs, HB.POST_REEXPORT_LAYOUT, HB.DRAFT_NORGATE_ROOTS,
                          ["RX", "G", "CN", "JB"]) == ("RX", "G", "CN")
    ts = {"signal": {"kind": "series_ts"}}
    assert "LBS" in HB.NOT_IN_SUBSCRIPTION and "LBS" in HB.SR1_DELISTED
    assert HB._sr1_subset(ts, HB.POST_REEXPORT_LAYOUT, HB.DRAFT_NORGATE_ROOTS, ["HG", "CL", "LBS"]) is None


def test_sr1_retires_when_a_dropped_instrument_is_served(monkeypatch):
    """W2: on a panel that serves a dropped instrument, the restricted row is refused (the full universe replaces
    it), and with the root subscribed the ~SR1 hypothesis leaves the census."""
    lay = {**HB.POST_REEXPORT_LAYOUT, "rates": (*HB.POST_REEXPORT_LAYOUT["rates"], "JB")}
    _, man = HB.convert(density="coarse", layout=lay, root_map=HB.DRAFT_NORGATE_ROOTS, keys={"B1-F16"})
    r = next(r for r in man["rows"] if r["universe"] == "U_DMXUS3~SR1[-JB]")
    full = next(r for r in man["rows"] if r["universe"] == "U_DMXUS3")
    assert full["converted"] and not r["converted"] and r["reason"].startswith("SR/1 retired")
    monkeypatch.setattr(HB, "SR1_PERMANENT_ROOTS", frozenset({"ALI", "AH"}))      # JB subscribed
    doc = C.with_density(N.merged(C.load(HB.LATEST)), "coarse")
    h = next(f for f in doc["families"] if f["key"] == "B1-F16")["hypotheses"][0]
    assert C.sr1_universes(h, doc) == []


def test_sr1_counts_match_between_census_and_screen():
    """W3: SR/1 is adopted, so the census (the multiplicity count) and the converter's manifest (what the screen
    runs) hold exactly the same hypotheses, and every campaign executable a converted row screens is one of the
    census's executables of that hypothesis on that universe."""
    doc = C.with_density(N.merged(C.load(HB.LATEST)), "coarse")
    census = {}
    for b in C.build(doc):
        for hyp, vs in b.hypotheses:
            census[S.spec_id(hyp)] = {C.binding_id(x) for v in vs for x in C.bindings_of(hyp, v)}
    _, man = HB.convert(density="coarse", layout=HB.POST_REEXPORT_LAYOUT, root_map=HB.DRAFT_NORGATE_ROOTS)
    assert {r["hypothesis"] for r in man["rows"]} == set(census)
    spec_rows = {r["hte_spec"]: r for r in man["rows"] if r["converted"]}
    n_sr1 = 0
    for c in man["candidate_map"]:
        if c["campaign"]:
            r = spec_rows[c["hte_spec"]]
            assert set(c["executables"]) <= census[r["hypothesis"]]
            n_sr1 += bool(r.get("restricted"))
    assert n_sr1 > 0
    assert len(man["sr1"]["restricted"]) == sum(1 for b in C.build(doc) for hyp, _ in b.hypotheses
                                                if hyp.get("restricted"))


def test_sr1_reads_no_returns_and_is_deterministic(monkeypatch):
    """02-D19: SR/1's (kept, dropped) lists and ~SR1 identities come from the catalogue and the instrument maps
    alone. Any panel or file read beyond the catalogue raises; two runs give the same identities."""
    import builtins
    doc = C.with_density(N.merged(C.load(HB.LATEST)), "dense")
    real_open = builtins.open

    def no_data(f, *a, **k):
        raise AssertionError(f"SR/1 opened {f}")
    monkeypatch.setattr(builtins, "open", no_data)
    for mod in ("manhattan.hte.vendor_panel", "manhattan.data"):
        monkeypatch.setitem(__import__("sys").modules, mod, None)              # importing a data loader fails

    def ids():
        out = []
        for b in C.build(doc):
            for hyp, _ in b.hypotheses:
                if hyp.get("restricted"):
                    out.append((S.spec_id(hyp), hyp["restricted"]["parent"], tuple(hyp["restricted"]["kept"]),
                                tuple(hyp["restricted"]["dropped"])))
        return out
    first, second = ids(), ids()
    monkeypatch.setattr(builtins, "open", real_open)
    assert first == second and len(first) == 12 and all(x[3] for x in first)


def test_sr1_registered_right_after_parent():
    """02-D19: each ~SR1 hypothesis comes directly after its parent (the stage (c) greedy founder's order)."""
    doc = C.with_density(N.merged(C.load(HB.LATEST)), "dense")
    n = 0
    for b in C.build(doc):
        hyps = [h for h, _ in b.hypotheses]
        for i, h in enumerate(hyps):
            if h.get("restricted"):
                parents = [S.spec_id(p) for p in hyps[:i] if not p.get("restricted")]
                assert parents and parents[-1] == h["restricted"]["parent"]
                j = i - 1
                while hyps[j].get("restricted"):
                    assert hyps[j]["restricted"]["parent"] == h["restricted"]["parent"]
                    j -= 1
                n += 1
    assert n == 12


def test_first_release_hypotheses_refuse_latest_only_refs(monkeypatch):
    """Chat 04's look-ahead audit A4: current_account CO/TH is latest-only, so B2-F53 does not convert on a universe
    that reads them, whatever served_refs says; a ref chat 03 marks "vintage": "latest-only" is refused too."""
    _, man = HB.convert(density="coarse", layout=HB.POST_REEXPORT_LAYOUT, root_map=HB.DRAFT_NORGATE_ROOTS,
                        keys={"B2-F53"})
    by = {r["universe"]: r for r in man["rows"]}
    # chat 03 types CO no_pit_source; TH is served again from BOT vintages (0b7d10e): the IT10 parent runs as ~SR1[-COP]
    assert not by["U_EMFX_IT10"]["converted"] and "no_pit_source" in by["U_EMFX_IT10"]["reason"]
    assert by["U_EMFX_IT10~SR1[-COP]"]["converted"] and by["U_EMFX_IT5"]["converted"]
    monkeypatch.setattr(HB, "SERVED", {**HB.SERVED, "current_account:KR": {**HB.SERVED["current_account:KR"],
                                                                         "vintage": "latest-only"}})
    _, man = HB.convert(density="coarse", layout=HB.POST_REEXPORT_LAYOUT, root_map=HB.DRAFT_NORGATE_ROOTS,
                        keys={"B2-F53"})
    assert not {r["universe"]: r for r in man["rows"]}["U_EMFX_IT5"]["converted"]


def test_basis_momentum_ranks_each_roots_own_spread_change():
    """fam_bxs (B7-F269): the characteristic is the 252-row change of the root's own M1M2 spread column, paired by
    root name (the spread columns' order differs from the roots'); the top and bottom n_long are long and short."""
    lay = HB.POST_REEXPORT_LAYOUT
    cache = _PostCache(_PostPanel(lay, T=320))
    names = list(lay["commodity"])
    roots = ["CL", "B", "NG", "HO", "ZC", "ZS", "ZW", "HG", "GC"]
    p = {"window": 252, "lookback": 1, "n_long": 2, "assets": sum(1 << names.index(r) for r in roots),
         "spreads": sum(1 << names.index(f"{r}_M1M2") for r in ["CL", "CO", "NG", "HO", "ZC", "ZS", "ZW", "HG", "GC"])}
    P9 = HB._bxs(cache, "commodity", p)                           # Brent: root B, spread column CO_M1M2
    assert np.isfinite(P9).all() and (P9[:, [names.index(f"{r}_M1M2") for r in ["CL", "NG"]]] == 0).all()
    roots = ["CL", "NG", "HO", "ZC", "ZS", "ZW", "HG", "GC"]
    p["assets"] = sum(1 << names.index(r) for r in roots)
    p["spreads"] = sum(1 << names.index(f"{r}_M1M2") for r in roots)
    P = HB._bxs(cache, "commodity", p)
    cum = cache.panel.cum["commodity"]
    t = 300
    c = np.array([cum[t, names.index(f"{r}_M1M2")] - cum[t - 252, names.index(f"{r}_M1M2")] for r in roots])
    order = np.argsort(c, kind="stable")
    want = np.zeros(len(names))
    for k in order[:2]:
        want[names.index(roots[k])] = -0.25
    for k in order[-2:]:
        want[names.index(roots[k])] = 0.25
    assert np.allclose(P[t], want)
    assert (P[:252] == 0).all()                                   # nothing before the window is complete


def test_batch_7_bundles_run_on_the_post_reexport_panel():
    b, man = HB.convert(density="coarse", layout=HB.POST_REEXPORT_LAYOUT, root_map=HB.DRAFT_NORGATE_ROOTS,
                        keys={f"B7-F{i}" for i in range(260, 290)})
    assert len(b) >= 40
    cache = _PostCache(_PostPanel(HB.POST_REEXPORT_LAYOUT))
    for x in b:
        p, _, _ = RG_point(x.spec)
        assert np.isfinite(HB.TEMPLATES[x.spec["template"]].build(cache, x.hypothesis["domain"], p)).all()


def test_fx_spot_characteristics_are_computed_on_the_panel_not_read_as_misparsed_columns():
    """chat 03's catalogue types h10_logfx:<char>:<ccy> as the cum view of a root named "<char>:<ccy>", which no
    panel holds. The converter computes the characteristic on the fx panel instead (B4-F200's skew126: fam_xs),
    refuses one no template computes (seasonality), and refuses volume or open-interest characteristics on spot."""
    b, man = HB.convert(density="coarse", layout=HB.POST_REEXPORT_LAYOUT, root_map=HB.DRAFT_NORGATE_ROOTS,
                        keys={"B4-F200", "B7-F270", "B7-F285"})
    assert HB.spot_characteristic("h10_logfx:skew126:EUR")
    by = {(r["key"], r["universe"]): r for r in man["rows"]}
    assert by[("B4-F200", "U_H10_14")]["template"] == "fam_xs"
    assert not by[("B7-F270", "U_H10_14")]["converted"]
    assert by[("B7-F285", "U_H10_14")]["template"] == "fam_own"
    for x in b:
        assert "feat:cum:fx:" not in json.dumps(x.spec["grid"])
    tname, why = HB._grid_and_template(
        {"signal": {"kind": "series_xs", "transform": "level",
                    "series": {c: f"h10_logfx:cgo:{c}" for c in ("EUR", "JPY", "GBP", "CHF")}},
         "grid": {"lookback": [1], "n_long": [1], "max_age_days": [4]}, "domain": "fx_daily"},
        "fx", HB.POST_REEXPORT_LAYOUT, HB.DRAFT_NORGATE_ROOTS,
        {"U": {"instruments": ["EUR", "JPY", "GBP", "CHF"]}}, "U", "test")
    assert tname is None and "fx spot has neither" in why


def test_long_history_families_are_in_the_census_but_never_in_the_screen_input():
    """02-D24: B7-F270 (return seasonality) stays in the census, marked long-history engine, and the converter emits
    no bundle and no candidate for it (W3: the screen's input and the HTE-servable count exclude it)."""
    assert "B7-F270" in C.LONG_HISTORY
    b, man = HB.convert(density="coarse", layout=HB.POST_REEXPORT_LAYOUT, root_map=HB.DRAFT_NORGATE_ROOTS,
                        keys={"B7-F270", "B7-F278"})
    rows = [r for r in man["rows"] if r["key"] == "B7-F270"]
    assert len(rows) == 3 and not any(r["converted"] for r in rows)
    assert all(r["reason"].startswith("long-history engine") for r in rows)
    assert not any("B7-F270" in x.family["name"] for x in b)
    assert {r["hypothesis"] for r in rows}.isdisjoint({c["hte_spec"] for c in man["candidate_map"]})
    assert man["long_history"] == [{"key": "B7-F270", "reason": C.LONG_HISTORY["B7-F270"]}]
    doc = C.with_density(N.merged(C.load(HB.LATEST)), "dense")
    assert any(b.key == "B7-F270" for b in C.build(doc))                      # still in the census


def test_batch_8_characteristics_match_their_definitions():
    """R1-R4 (02-D25) on random returns: resmom, idvol, the 5-row return and coskewness with ES returns."""
    rng = np.random.default_rng(8)
    T, A = 300, 4
    cum = np.cumsum(rng.normal(0, 0.01, (T, A)), axis=0)
    r = np.vstack([np.full((1, A), np.nan), np.diff(cum, axis=0)])
    m = r.mean(axis=1)
    t = 290
    ret = HB._characteristic(cum, "ret", 5)
    assert np.allclose(ret[t], cum[t] - cum[t - 5]) and np.isnan(ret[4]).all()
    rm = HB._characteristic(cum, "resmom", 252)
    r1, m1, r2, m2 = r[t - 251:t - 125], m[t - 251:t - 125], r[t - 125:t + 1], m[t - 125:t + 1]
    b = np.array([np.polyfit(m1, r1[:, k], 1)[0] for k in range(A)])
    assert np.allclose(rm[t], (r2 - b * m2[:, None]).sum(axis=0))
    iv = HB._characteristic(cum, "idvol", 63)
    rw, mw = r[t - 62:t + 1], m[t - 62:t + 1]
    res = np.array([rw[:, k] - np.polyval(np.polyfit(mw, rw[:, k], 1), mw) for k in range(A)]).T
    assert np.allclose(iv[t], res.std(axis=0, ddof=1))

    class _Eq:
        panel = type("P", (), {"timing": None, "meta": None})()

        def get(self, dom, name):
            assert (dom, name) == ("equity", "cum")
            return es_cum[:, None]
    es_cum = np.cumsum(rng.normal(0, 0.01, T))
    cs = HB._coskew(_Eq(), "commodity", np.arange(A), cum, 252)
    e = np.diff(es_cum)[t - 252:t]
    rw = r[t - 251:t + 1]
    xm, ym = e - e.mean(), rw - rw.mean(axis=0)
    assert np.allclose(cs[t], (ym * (xm ** 2)[:, None]).mean(axis=0) / (ym.std(axis=0) * (xm ** 2).mean()))


def test_batch_8_bundles_run_on_the_post_reexport_panel():
    b, man = HB.convert(density="coarse", layout=HB.POST_REEXPORT_LAYOUT, root_map=HB.DRAFT_NORGATE_ROOTS,
                        keys={f"B8-F{i}" for i in range(290, 298)})
    blocked = [(r["key"], r["universe"]) for r in man["rows"] if not r["converted"]]
    assert blocked == [("B8-F295", "U_G10FX9")]              # cot_tff SEK/NOK: never published (NOT_PUBLISHED)
    assert ("B8-F295", "U_G10FX9~SR1[-NOK-SEK]") in {(r["key"], r["universe"]) for r in man["rows"] if r["converted"]}
    assert len(b) == len(man["rows"]) - 1 == 18                # 02-D26: it runs on the restricted universe
    cache = _PostCache(_PostPanel(HB.POST_REEXPORT_LAYOUT))
    for x in b:
        p, _, _ = RG_point(x.spec)
        assert np.isfinite(HB.TEMPLATES[x.spec["template"]].build(cache, x.hypothesis["domain"], p)).all()


def test_screened_map_matches_the_screen_input():
    """Chat 01's screen/census_check: census ``screened.hypotheses_sha256`` maps each census hypothesis id (spec_id)
    the screen takes to sha256 of its sorted XB ids; the converter's rows (what the screen reads, Executable.hypothesis
    = spec_id) cover exactly those hypotheses, and no long-history one."""
    import hashlib
    doc = C.with_density(N.merged(C.load(HB.LATEST)), "coarse")
    c = N.census(doc)
    mp = c["screened"]["hypotheses_sha256"]
    _, man = HB.convert(density="coarse", layout=HB.POST_REEXPORT_LAYOUT, root_map=HB.DRAFT_NORGATE_ROOTS)
    screen = {r["hypothesis"] for r in man["rows"] if r["key"] not in C.LONG_HISTORY}
    assert set(mp) == screen
    long = {r["hypothesis"] for r in man["rows"] if r["key"] in C.LONG_HISTORY}
    assert long and not long & set(mp)
    for b in C.build(doc):
        for hyp, vs in b.hypotheses:
            hid = S.spec_id(hyp)
            if hid in mp:
                xb = sorted(C.binding_id(x) for v in vs for x in C.bindings_of(hyp, v))
                assert mp[hid] == hashlib.sha256("\n".join(xb).encode()).hexdigest()
    for cnd in man["candidate_map"]:
        if cnd["campaign"]:
            r = next(r for r in man["rows"] if r.get("hte_spec") == cnd["hte_spec"])
            assert r["hypothesis"] in mp


def test_no_characteristic_ref_ever_maps_to_a_cum_level_feature():
    """Chat 04's K5: a served ref with a ``characteristic`` field (or the old misparsed form) routes to the
    characteristic templates, never to the spot's cum (level) view; census-wide, every hypothesis reading one is
    converted by a characteristic template or refused, and no bundle reads its pair's cum for it."""
    chars = {k for k, x in HB.SERVED.items() if x.get("characteristic") or HB.spot_characteristic(k)}
    assert chars
    assert all(HB.feature_name(HB.SERVED[k]) is None for k in chars)
    doc = C.with_density(N.merged(C.load(HB.LATEST)), "coarse")
    reads = {}
    for f in doc["families"]:
        for h in C.live_hypotheses(f):
            for lab, r in (h["signal"].get("series") or {}).items():
                if HB.served_key(r, lab) in chars:
                    reads[f["key"]] = True
    assert reads
    b, man = HB.convert(density="coarse", layout=HB.POST_REEXPORT_LAYOUT, root_map=HB.DRAFT_NORGATE_ROOTS,
                        keys=set(reads))
    for r in man["rows"]:
        if r["converted"]:
            assert r["template"] in ("fam_xs", "fam_own", "fam_bxs", "fam_xsd", "fam_series"), r
    for x in b:
        for v in x.spec["grid"].get("series", []):
            for e in v.split("|"):
                name = e.split("=", 1)[1].rsplit("@", 1)[0]
                assert not (name.startswith("feat:cum:fx:") and name.count(":") > 3), e
                assert "FX_USDFX_" not in name and "FX_FX_" not in name, e


def test_a_change_never_spans_a_data_gap():
    """Chat 04's K4: a gap longer than max_age (the series stale, as rba_2y's 2013-05-17 to 09-02 stitch) breaks
    every window; the first post-gap rows are NaN until L fresh observations exist."""
    T = 40
    value = np.array([float(i) for i in range(T)])
    period = np.arange(T, dtype=float)
    age = np.zeros(T)
    value[10:20] = 9.0
    period[10:20] = 9.0                                        # nothing new: the last observation goes stale
    age[10:20] = np.arange(1, 11)
    ch = HB.obs_transform(value, period, age, "change", 2, 5.0)
    assert np.isfinite(ch[5]) and np.isnan(ch[15])
    assert np.isnan(ch[20]) and np.isnan(ch[21]) and np.isfinite(ch[22])   # 2 fresh observations after the gap
    lv = HB.obs_transform(value, period, age, "level", 3, 5.0)
    assert np.isnan(lv[20]) and np.isnan(lv[21]) and np.isfinite(lv[22])
    no_gap = HB.obs_transform(np.arange(T, dtype=float), np.arange(T, dtype=float), np.zeros(T), "change", 2, 5.0)
    assert np.isfinite(no_gap[2:]).all()


def test_multi_leg_features_read_each_leg_as_known_at_the_decision_numerically():
    """Master's ask (ba12bd1): a multi-leg value's availability is its latest leg's. For corr63_ES_TY and the USD
    cocoa spread, the value at row t must not change when any leg's rows after t - shift(leg) are randomised, and
    must change when the last row it may read is (so the check bites)."""
    lay = HB.POST_REEXPORT_LAYOUT
    for name, dom in ((HB._driver_feature("corr63_ES_TY", HB.DRAFT_NORGATE_ROOTS), "rates"),
                      (HB._driver_feature("CC_minus_LCC_usd", HB.DRAFT_NORGATE_ROOTS), "commodity")):
        panel = _PostPanel(lay, T=320, seed=11)
        cache = _PostCache(panel)
        T, t = panel.T, 250
        base = HB._series_arrays(cache, dom, name, 0, T)[0]
        assert np.isfinite(base[t])
        legs = [p.split("*")[0] if "*" in p else p for p in name.split(":")[2].split(",")]
        for leg in legs:
            r2, d2 = leg.split("@")
            sh = HB.driver_shift(cache, d2, dom)
            j = list(lay[d2]).index(r2)
            keep = panel.cum[d2].copy()
            rng = np.random.default_rng(5)
            panel.cum[d2][t - sh + 1:, j] = rng.normal(0, 1, T - (t - sh + 1))     # not yet known at row t
            after = HB._series_arrays(cache, dom, name, 0, T)[0]
            assert np.allclose(after[: t + 1], base[: t + 1], equal_nan=True), (name, leg, sh)
            panel.cum[d2][:] = keep
            panel.cum[d2][t - sh, j] += 0.05                                      # the last row it may read
            moved = HB._series_arrays(cache, dom, name, 0, T)[0]
            assert not np.isclose(moved[t], base[t]), (name, leg, sh)
            panel.cum[d2][:] = keep


def _retyped_not_published(monkeypatch):
    """chat 03's typing of CFTC's missing SEK/NOK TFF reports as reason not_published (requested 2026-12-22)."""
    served = {k: ({**v, "reason": "not_published"} if k in ("cot_tff:SEK", "cot_tff:NOK") else v)
              for k, v in HB.SERVED.items()}
    monkeypatch.setattr(HB, "SERVED", served)
    monkeypatch.setattr(HB, "NOT_PUBLISHED", frozenset(
        r for r, x in served.items() if x.get("kind") == "unserved" and x.get("reason") in HB.STRUCTURAL_UNSERVED))
    sets = set(HB.SERIES_SETS)
    monkeypatch.setattr(HB, "SERIES_SETS", tuple(sorted(sets | set(HB.series_sets()))))


def test_not_published_refs_are_unserved_and_a_permanent_block(monkeypatch):
    """CFTC publishes no TFF report for SEK or NOK futures. NOT_PUBLISHED is read from chat 03's structural reason
    (never a manual list or a detail's text, W5); rows reading one carry it (a permanent block, kept out of the
    temporary list), and NA/1 treats a hypothesis reading one as permanently unservable."""
    from manhattan.families import distinct as D
    assert HB.NOT_PUBLISHED == {r for r, x in HB.SERVED.items()
                                if x.get("kind") == "unserved" and x.get("reason") in HB.STRUCTURAL_UNSERVED}
    _retyped_not_published(monkeypatch)
    assert {"cot_tff:SEK", "cot_tff:NOK"} <= HB.NOT_PUBLISHED and "industrial_production:TH" in HB.NOT_PUBLISHED
    _, man = HB.convert(density="dense", layout=HB.POST_REEXPORT_LAYOUT, root_map=HB.DRAFT_NORGATE_ROOTS,
                        keys={"B1-F09", "B8-F295"})
    hit = [r for r in man["rows"] if not r["converted"] and "not_published" in r["reason"]]
    assert {(r["key"], r["universe"]) for r in hit} == {("B1-F09", "U_G10FX9"), ("B8-F295", "U_G10FX9")}
    assert all(HB.bucket(r["reason"]).startswith("declared series never published") for r in hit)
    doc = N.merged(C.load(HB.LATEST))
    f = next(f for f in doc["families"] if f["key"] == "B8-F295")
    h = next(h for h in f["hypotheses"] if "U_G10FX9" in [h["universe"], *(h.get("alt_universes") or [])])
    assert D.permanently_unservable(doc, h, "U_G10FX9")


def test_sr1_drops_a_member_whose_series_is_never_published(monkeypatch):
    """02-D26: SR/1's condition (c) covers a member whose declared series chat 03 types not_published. B1-F09 and
    B8-F295 run on U_G10FX9~SR1[-NOK-SEK] (seven of nine kept); a temporary not_captured member never restricts."""
    doc = N.merged(C.load(HB.LATEST))
    h = next(h for f in doc["families"] if f["key"] == "B1-F09" for h in f["hypotheses"]
             if h["universe"] == "U_G10FX9")
    ins = doc["universes"]["U_G10FX9"]["instruments"]
    temp = {k: ({**v, "reason": "not_captured"} if k in ("cot_tff:SEK", "cot_tff:NOK") else v)
            for k, v in HB.SERVED.items()}
    monkeypatch.setattr(HB, "SERVED", temp)
    monkeypatch.setattr(HB, "NOT_PUBLISHED", frozenset())
    assert HB._sr1_subset(h, HB.POST_REEXPORT_LAYOUT, HB.DRAFT_NORGATE_ROOTS, ins) is None   # temporary: waits
    monkeypatch.undo()
    _retyped_not_published(monkeypatch)
    kept = HB._sr1_subset(h, HB.POST_REEXPORT_LAYOUT, HB.DRAFT_NORGATE_ROOTS, ins)
    assert kept is not None and set(ins) - set(kept) == {"NOK", "SEK"} and len(kept) == 7
    _, man = HB.convert(density="coarse", layout=HB.POST_REEXPORT_LAYOUT, root_map=HB.DRAFT_NORGATE_ROOTS,
                        keys={"B1-F09", "B8-F295"})
    rows = {(r["key"], r["universe"]): r for r in man["rows"]}
    for k in ("B1-F09", "B8-F295"):
        r = rows[(k, "U_G10FX9~SR1[-NOK-SEK]")]
        assert r["converted"] and r["restricted"]["dropped"] == ["NOK", "SEK"]
        assert rows[(k, "U_G10FX9")]["sr1"] == "U_G10FX9~SR1[-NOK-SEK]"
    assert "02-D26" in C.SR1_RULE and "not_published" in C.SR1_RULE


def test_sign_vs_panel_is_read_into_series_entries(monkeypatch):
    """Master (2026-12-22): the FX panel is long the foreign currency of every pair, and chat 03's sign_vs_panel is
    +1 for every ref today, so no signal flips. The converter still reads the field: -1 flips the entry's weight
    (series_ts) and the series' orientation before ranking (series_xs); absent or +1 changes nothing; any other
    value is refused."""
    doc = N.merged(C.load(HB.LATEST))
    h = next(h for f in doc["families"] if f["key"] == "B1-F09" for h in f["hypotheses"] if h["universe"] == "U_UST4")
    ins = doc["universes"]["U_UST4"]["instruments"]
    base, _ = HB._entries(h, HB.DRAFT_NORGATE_ROOTS, ins)
    assert "ZT=cot_tff:TU@1" in base.split("|")
    assert all(HB.sign_vs_panel(r) == 1 for r in HB.SERVED)        # no ref is flipped today
    served = dict(HB.SERVED)
    served["cot_tff:TU"] = {**served["cot_tff:TU"], "sign_vs_panel": -1}
    monkeypatch.setattr(HB, "SERVED", served)
    got, _ = HB._entries(h, HB.DRAFT_NORGATE_ROOTS, ins)
    assert got == base.replace("ZT=cot_tff:TU@1", "ZT=cot_tff:TU@-1")
    served["cot_tff:TU"] = {**served["cot_tff:TU"], "sign_vs_panel": 0}
    with pytest.raises(HB.ConvertError):
        HB._entries(h, HB.DRAFT_NORGATE_ROOTS, ins)

    class _Series:                                   # two roots whose series rank opposite ways
        class panel:
            @staticmethod
            def domains():
                return ("rates",)
        def get(self, dom, name):
            return np.zeros((40, 2))
    calls = {}
    def arrays(cache, dom, name, col, T):
        calls[name] = col
        v = np.full(T, 1.0 if col == 0 else 2.0)
        return v, np.arange(T), np.zeros(T)
    monkeypatch.setattr(HB, "_series_arrays", arrays)
    monkeypatch.setattr(HB, "obs_transform", lambda v, per, age, tr, lb, ma: v)
    p = {"series": "A=s:a@1|B=s:b@1", "transform": "level", "lookback": 1, "max_age_days": 10, "n_long": 1}
    up = HB._xsd(_Series(), "rates", p)
    down = HB._xsd(_Series(), "rates", {**p, "series": "A=s:a@-1|B=s:b@-1"})
    assert up[-1, 1] > 0 > up[-1, 0] and np.array_equal(down, -up)


def test_dm_auction_dates_read_each_instruments_own_country():
    """Chat 04's F2 (master, 2026-12-22): record:dm_auction_dates maps the Bund to Germany's auctions, the gilt to
    the UK's and the JGB to Japan's (event:dmo_calendars:auction@country=..), never one pooled event; a JGB auction
    opens no window on the Bund or the gilt."""
    from types import SimpleNamespace as NS
    b, man = HB.convert(density="coarse", layout=HB.POST_REEXPORT_LAYOUT, root_map=HB.DRAFT_NORGATE_ROOTS,
                        keys={"B1-F15"})
    cal = {r["universe"]: x.spec["grid"]["calendar"] for r, x in zip([r for r in man["rows"] if r["converted"]], b)}
    assert cal["U_DMXUS3~SR1[-JB]"] == ["FGBL=event:dmo_calendars:auction@country=DE|"
                                       "R=event:dmo_calendars:auction@country=GB"]
    assert HB._attr_calendar("event:dmo_calendars:auction", "country", {"FGBL": "DE", "R": "GB", "JB": "JP"}) in \
        HB.CALENDAR_CHOICES
    T = 60
    def arrays(at):
        rs = np.full(T, np.nan)
        rn = np.full(T, np.nan)
        for t in range(T):
            past = [a for a in at if a <= t]
            fut = [a for a in at if a > t]
            rs[t] = t - past[-1] if past else np.nan
            rn[t] = fut[0] - t if fut else np.nan
        return {"rows_since": rs, "rows_to_next": rn}
    events = {"DE": [], "GB": [], "JP": [30]}
    class Panel:
        meta = {"rates": [NS(root="FGBL"), NS(root="R"), NS(root="JB")]}
        @staticmethod
        def declared(name):
            return arrays(events[name.rsplit("=", 1)[1]])
    class Cache:
        panel = Panel()
        def get(self, dom, name):
            return np.zeros((T, 3))
    p = {"calendar": HB._attr_calendar("event:dmo_calendars:auction", "country",
                                       {"FGBL": "DE", "R": "GB", "JB": "JP"}),
         "entry_sessions": 2, "exit_offset": 1, "reversal_sessions": 2, "assets": 7}
    out = HB._recwin(Cache(), "rates", p)
    assert not out[:, 0].any() and not out[:, 1].any()           # Bund and gilt: no window from a JGB auction
    assert out[28:32, 2].tolist() == [1.0, 1.0, 1.0, 1.0] and out[32:34, 2].tolist() == [-1.0, -1.0]
    events["DE"] = [30]
    out = HB._recwin(Cache(), "rates", p)
    assert np.array_equal(out[:, 0], out[:, 2]) and not out[:, 1].any()


def test_vintage_guard_exempts_only_price_based_low_revision(monkeypatch):
    """Master (2026-12-22): a latest-only series flagged "latest-only: price-based, low-revision" (IMF CTOT
    tot_index) passes the vintage guard; any other latest-only series is still refused."""
    served = dict(HB.SERVED)
    served["tot_index:AU"] = {"kind": "series", "name": "tot_index:AU", "vintage": "latest-only: price-based, low-revision"}
    served["tot_index:CA"] = {"kind": "series", "name": "tot_index:CA", "vintage": "latest_only"}
    monkeypatch.setattr(HB, "SERVED", served)
    assert not HB.latest_only("tot_index:AU") and HB.vintage_exempt("tot_index:AU")
    assert HB.latest_only("tot_index:CA") and not HB.vintage_exempt("tot_index:CA")
    served["current_account:CO"] = {"kind": "series", "name": "current_account:CO", "vintage": "latest-only"}
    assert HB.latest_only("current_account:CO")
    _, man = HB.convert(density="coarse", layout=HB.EXPORT_2026_11_LAYOUT, root_map=HB.DRAFT_NORGATE_ROOTS,
                        keys={"B1-F01"})
    assert man["vintage_exemption"] == list(HB.VINTAGE_EXEMPTIONS)
    served["fx_reserves:KR"] = {"kind": "series", "name": "fx_reserves:KR", "vintage": "latest-only: low-revision (stock)"}
    assert not HB.latest_only("fx_reserves:KR") and HB.vintage_exempt("fx_reserves:KR")       # master, 2026-12-23
    served["current_account:TH"] = {"kind": "derived", "vintage": "latest-only denominator: low-revision (GDP)"}
    assert not HB.latest_only("current_account:TH")                                           # master's L1
    served["x:Y"] = {"kind": "series", "vintage": "latest-only: some other reason"}
    assert HB.latest_only("x:Y")                     # any latest-only flag the master has not exempted is refused


def test_view_bundles_declare_their_inputs():
    """Chat 03 (2026-12-23): the screen attaches only the manifest's declared_names, so a bundle reading a feature
    view lists the view's inputs itself: breakeven_10y for inflbeta (B4-F204), the CME limit schedule per root for
    limit (B3-F186), and the BIS weight names of chat 03's partners answer (B4-F218)."""
    _, man = HB.convert(density="coarse", layout=HB.POST_REEXPORT_LAYOUT, root_map=HB.DRAFT_NORGATE_ROOTS,
                        keys={"B4-F204", "B3-F186", "B4-F218"})
    conv = {(r["key"], r["universe"]) for r in man["rows"] if r["converted"]}
    assert ("B4-F204", "U_CMDTY16") in conv and ("B3-F186", "U_LIMIT5") in conv and ("B4-F218", "U_H10_14") in conv
    names = set(man["declared_names"])
    assert "breakeven_10y" in names
    assert {n for n in names if n.startswith("event:cme_price_limits:")} >= {
        f"event:cme_price_limits:limit_reset:limit_points@root={r}" for r in ("HE", "LE", "ZC")}
    eur = HB.SERVED["h10_logfx:partners:EUR"]
    assert set(eur["declared"]) | set(eur["declared_pre_publication"]) <= names
    assert HB.feature_name(eur) == "feat:view:partners"


def test_no_pit_source_is_structural_for_sr1_and_calendars_typed_structural_are_never_servable(monkeypatch):
    """02-D27 (narrow): chat 03's "no_pit_source" drops a member under SR/1 like "not_published"; "access refused"
    or any other reason never does. Record calendars chat 03 types structurally (index inclusions, syndications)
    are never servable."""
    doc = N.merged(C.load(HB.LATEST))
    h = next(h for f in doc["families"] if f["key"] == "B2-F54" for h in f["hypotheses"])
    ins = doc["universes"][h["universe"]]["instruments"]
    th = next(lab for lab, r in h["signal"]["series"].items() if r.endswith(":TH"))
    ref = HB.served_key(h["signal"]["series"][th], th)
    assert "no_pit_source" in HB.STRUCTURAL_UNSERVED and "access_refused" not in HB.STRUCTURAL_UNSERVED
    for reason, dropped in (("no_pit_source", True), ("access_refused", False), ("not_captured", False)):
        served = {**HB.SERVED, ref: {"kind": "unserved", "reason": reason}}
        monkeypatch.setattr(HB, "SERVED", served)
        monkeypatch.setattr(HB, "NOT_PUBLISHED", frozenset(
            r for r, x in served.items() if x.get("kind") == "unserved" and x.get("reason") in HB.STRUCTURAL_UNSERVED))
        kept = HB._sr1_subset(h, HB.POST_REEXPORT_LAYOUT, HB.DRAFT_NORGATE_ROOTS, ins)
        assert (kept is not None and th not in kept) == dropped, reason
    assert "02-D27" in C.SR1_RULE and "no_pit_source" in C.SR1_RULE
    cals = {**HB._SERVED_DOC.get("calendars", {}),
            "record:index_inclusion_dates": {"kind": "unserved", "reason": "no_complete_free_archive"},
            "record:syndication_dates": {"kind": "unserved", "reason": "mechanism_needs_unavailable_mandate_dates"}}
    monkeypatch.setattr(HB, "_SERVED_DOC", {**HB._SERVED_DOC, "calendars": cals})
    _, man = HB.convert(density="coarse", layout=HB.POST_REEXPORT_LAYOUT, root_map=HB.DRAFT_NORGATE_ROOTS,
                        keys={"B1-F06", "B2-F75"})
    rows = [r for r in man["rows"] if not r["converted"] and "record calendar" in r["reason"]]
    assert {r["key"] for r in rows} == {"B1-F06", "B2-F75"} and all(HB.bucket(r["reason"]) == "record calendar structurally unservable (chat 03)" for r in rows)



def test_country_attributed_rule_calendars_are_read_per_instrument():
    """Chat 04's F2 applied to every rule calendar served with a country attribute (chat 02, 2026-12-23): each
    currency reads only its own country's dates; weather windows read each crop's own window end."""
    b, man = HB.convert(density="coarse", layout=HB.POST_REEXPORT_LAYOUT, root_map=HB.DRAFT_NORGATE_ROOTS,
                        keys={"B2-F55", "B2-F56", "B2-F67", "B2-F102"})
    conv = [r for r in man["rows"] if r["converted"]]
    cal = {r["key"]: x.spec["grid"]["calendar"][0] for r, x in zip(conv, b)}
    ev = "event:rule_calendars:"
    assert cal["B2-F56"] == f"FX_USDCLP={ev}mining_tax_dates@country=CL|FX_USDPEN={ev}mining_tax_dates@country=PE"
    assert cal["B2-F55"] == (f"FX_USDMXN={ev}remittance_peak_dates@country=MX|"
                             f"FX_USDPHP={ev}remittance_peak_dates@country=PH")
    assert cal["B2-F67"] == (f"FX_USDTHB={ev}tourism_season_dates@country=TH|"
                             f"FX_USDTRY={ev}tourism_season_dates@country=TR")
    # weather windows: each crop's own window, at its end (two-pair filter, chat 03's 1cdda9bc)
    assert cal["B2-F102"] == (f"KC={ev}weather_windows@window=kc_frost,edge=end|"
                              f"ZC={ev}weather_windows@window=zc_pollination,edge=end")
    assert all(c in HB.CALENDAR_CHOICES for c in cal.values())



def test_sr1_restriction_lifts_when_the_dropped_member_is_served(monkeypatch):
    """Master (2026-12-23): SR/1 is reversible. If chat 03 serves current_account:TH (true vintages) and CO stays
    no_pit_source, B2-F53 drops only COP; if both are served it runs on the full U_EMFX_IT10 and no ~SR1 row
    remains (never both)."""
    def run(served_refs):
        served = {**HB.SERVED, **served_refs}
        monkeypatch.setattr(HB, "SERVED", served)
        monkeypatch.setattr(HB, "NOT_PUBLISHED", frozenset(
            r for r, x in served.items() if x.get("kind") == "unserved" and x.get("reason") in HB.STRUCTURAL_UNSERVED))
        names = {k: v for k, v in HB.DECLARED_NAMES.items() if k not in served_refs}
        monkeypatch.setattr(HB, "DECLARED_NAMES", {**names, **{k: k for k, x in served_refs.items()
                                                                if x["kind"] != "unserved"}})
        monkeypatch.setattr(HB, "SERIES_SETS", tuple(sorted(set(HB.SERIES_SETS) | set(HB.series_sets()))))
        _, man = HB.convert(density="coarse", layout=HB.POST_REEXPORT_LAYOUT, root_map=HB.DRAFT_NORGATE_ROOTS,
                            keys={"B2-F53"})
        return {r["universe"]: r for r in man["rows"] if r["universe"].startswith("U_EMFX_IT10")}
    base = run({"current_account:TH": {"kind": "unserved", "reason": "no_pit_source"}})
    assert set(base) == {"U_EMFX_IT10", "U_EMFX_IT10~SR1[-COP-THB]"}
    th = {"current_account:TH": {"kind": "series", "name": "current_account:TH"}}
    one = run(th)
    assert set(one) == {"U_EMFX_IT10", "U_EMFX_IT10~SR1[-COP]"} and one["U_EMFX_IT10~SR1[-COP]"]["converted"]
    both = run({**th, "current_account:CO": {"kind": "series", "name": "current_account:CO"}})
    assert set(both) == {"U_EMFX_IT10"} and both["U_EMFX_IT10"]["converted"]


def test_members_file_for_the_forward_evaluator(tmp_path):
    """Chat 01's hte_members.json: one entry per campaign executable, describe verbatim from the frozen view with
    the view's root and index, row_keys over the held instruments only (an SR/1 member never lists a dropped
    member's ref); a campaign candidate missing from the view is refused."""
    b, man = HB.convert(density="coarse", layout=HB.POST_REEXPORT_LAYOUT, root_map=HB.DRAFT_NORGATE_ROOTS,
                        keys={"B1-F09", "B2-F55"})
    d = HB.write(b, man, tmp_path / "bundles")
    cands = json.loads((d / "candidates.json").read_text())
    hashes = sorted({c["candidate"] for c in cands})

    class View:
        root = "view-root-test"

        def __init__(self, hs):
            self.hs = hs

        def __len__(self):
            return len(self.hs)

        def candidate_hash(self, i):
            return self.hs[i]

        def describe(self, i):
            return {"template": "t", "domain": "d", "params": {"i": i}, "cost_model": "c1", "sizing": "equal",
                    "spec_hash": "s", "hypothesis_hash": "h", "family_hash": "f", "sign": "+"}
    screened = {"hypotheses_sha256": {r["hypothesis"]: "x" for r in man["rows"]}, "executables_sha256": "e"}
    m = HB.members(View(hashes), d, screened=screened)
    camp = [c for c in cands if c["campaign"]]
    assert m["n_enrolled"] == sum(len(c["executables"]) for c in camp) == len(m["members"]) > 0
    e = m["members"][0]
    i = hashes.index(next(c["candidate"] for c in camp if e["id"] in c["executables"]))
    assert e["describe"] == {**View(hashes).describe(i), "view": "view-root-test", "index": i}
    sr1 = [x for x in m["members"] if x["universe"] == "U_G10FX9~SR1[-NOK-SEK]"]
    assert sr1 and all("cot_tff:SEK" not in x["row_keys"] and "cot_tff:NOK" not in x["row_keys"] for x in sr1)
    assert all("cot_tff:EUR" in x["row_keys"] and "h10_fx_spot" in x["row_keys"] for x in sr1)
    remit = [x for x in m["members"] if x["key"] == "B2-F55"]
    assert remit and all("record:remittance_peak_dates" in x["row_keys"] for x in remit)
    with pytest.raises(HB.ConvertError):
        HB.members(View(hashes[1:]), d, screened=screened)
    out = HB.write_members(View(hashes), d, tmp_path / "b8" / "hte_members.json", screened=screened)
    assert json.loads(out.read_text())["members_sha256"] == m["members_sha256"]
