"""Chat 02's families as HTE bundles (manhattan/families/hte_bundles.py, 03-D17). Synthetic data only: HTE's own
generator panel, whose domain sizes match chat 03's rehearsal roots. No return statistic is read or asserted."""
from __future__ import annotations

from datetime import date

import numpy as np
import pytest

from manhattan.families import hte_bundles as HB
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
    for t in ("fam_window", "fam_lead", "fam_spread"):
        assert t in TP.TEMPLATES and not TP.TEMPLATES[t].test_only
        assert t not in OC.KINDS                                     # 02-D7: nothing in the compiler or KINDS
    assert set(TP.PRODUCTION_TEMPLATES) == {"trend", "xsmom", "meanrev", "breakout", "carry"}


def test_every_template_passes_the_hte_pit_probe():
    for t in ("fam_window", "fam_lead", "fam_spread"):
        res = pit.probe(t)
        assert res["passed"] and res["checks"] == res["expected_checks"] > 0, (t, res)


def test_conversion_is_deterministic_and_lists_every_hypothesis():
    b1, m1 = HB.convert(density="coarse")
    b2, m2 = HB.convert(density="coarse")
    assert [R.ids.full_hash(b.spec) for b in b1] == [R.ids.full_hash(b.spec) for b in b2]
    assert m1 == m2 and m1["converted_specs"] == len(b1) > 0
    from manhattan.families import catalogue as C, census as N
    doc = N.merged(C.load(HB.LATEST))
    n_uni = sum(1 + (len(h.get("alt_universes") or []) if h["domain"] in HB.HTE_DOMAIN else 0)
                for f in doc["families"] for h in f["hypotheses"])
    assert len(m1["rows"]) == n_uni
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


def test_converted_families_register_run_and_reconcile_on_a_synthetic_panel(tmp_path, panel):
    bundles, manifest = HB.convert(density="coarse")
    ws = Workspace(tmp_path)
    reg = ws.registry()
    reg.submit(bundles)
    fr = reg.freeze()
    assert fr["n_candidates"] == manifest["candidates"]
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
