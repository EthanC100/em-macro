"""Parity of the HTE forward evaluator's VENDOR engine (chat 03's ``hte.forward_night.build_night`` plus the lagged
execution model) against the screen's build of the same vendor panel, on chat 03's synthetic fixtures: night by
night, each night reading through a window that ends at the night, the recorded observations equal the backtest
bit for bit. Skipped where chat 03's modules are absent (main today). Developed and run against
claude/m03-data-fills at 851b1147."""
from __future__ import annotations

import subprocess
from datetime import date, datetime, timedelta, timezone

import numpy as np
import pytest

FN = pytest.importorskip("manhattan.hte.forward_night")

from manhattan import roles  # noqa: E402
from manhattan.engine import pit  # noqa: E402
from manhattan.hte import declared as DC, execution as EX, features, kernels, runner as HR  # noqa: E402
from manhattan.hte import vendor_panel as VP  # noqa: E402
from manhattan.hte.policy import Policy  # noqa: E402
from manhattan.marketdata import fixture_panels as FP  # noqa: E402
from manhattan.ops import hte_forward as HF  # noqa: E402
from manhattan.ops import source_catalogue  # noqa: E402,F401  (registers the declared sources)
from manhattan.ops import store as ST  # noqa: E402
from manhattan.ops import vintages as V  # noqa: E402

UTC = timezone.utc
FENCE = roles.Fence(date(2019, 12, 31), {}, False)
START, END = date(2017, 1, 3), date(2019, 12, 31)
NIGHTS = 8

DESCRIBE = {
    "trend": {"template": "trend", "domain": "commodity", "params": {"lookback": 60, "shape": "sign",
              "vol_halflife": 20, "rebalance": 5}, "cost_model": "c1", "sizing": "unit_risk", "sign": "+"},
    "meanrev": {"template": "meanrev", "domain": "commodity", "params": {"lookback": 20, "entry": 1.0, "hold": 3},
                "cost_model": "c2", "sizing": "equal", "sign": "-"},
    "breakout": {"template": "breakout", "domain": "commodity", "params": {"lookback": 50, "hold": 5},
                 "cost_model": "c1", "sizing": "equal", "sign": "+"},
}


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("hte_forward_vendor")
    remote = tmp / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remote)], check=True)
    ledger = ST.Store(workdir=tmp / "w", remote=str(remote), run_id="t", commit="c" * 40).open()
    vint = {(date(2016 + (k + 6) // 12, (k + 6) % 12 + 1, 1),
             date(2016 + (k + 7) // 12, (k + 7) % 12 + 1, 15)): 100.0 + k for k in range(41)}
    cpi = V.SOURCES["alfred_cpi"]
    it, files = V.capture_vintage_intent(cpi, V.synthetic_realtime(vint), datetime(2016, 6, 1, tzinfo=UTC))
    ledger.write([it], "capture", files)
    dvint = V.vintages(ledger, {cpi.id: cpi})
    fs = FP.fixture_store(tmp / "store", ("XA", "XB", "XC"), first_year=2015, last_year=2020)
    spec = VP.VendorPanelSpec(fs.source_id, (VP.DomainSpec("commodity", ("SYN_XA", "SYN_XB", "SYN_XC")),), START,
                              END, fixture_seed=0)
    dspec = DC.DeclaredSpec(series=("us_cpi",))
    merged = FN.merged_store(fs.vintages, dvint)
    return fs, spec, dspec, dvint, merged


def backtest(world, d, policy=Policy()):
    fs, spec, dspec, dvint, merged = world
    base = VP.build(fs.vintages, spec, contracts=fs.contracts, fence=FP.FENCE)
    base = base.with_declared(DC.build(base, dvint.pit_store(), dspec, fence=FENCE))
    cache = features.FeatureCache(base)
    Pw, Rw, c, k, rollw, shift = EX.ExecutionContext(base, policy).inputs(HR.signed_positions(cache, d), d, base.fence)
    with np.errstate(all="ignore"):
        net = kernels.stage3_series([Pw], [Rw], [c], [k], policy, rolls=[rollw], scale_shift=[shift])["net"][0]
    return np.asarray(base.dates, dtype="datetime64[D]"), net, base.fence


def after_cutoffs(night):
    """A start after every root's settlement of the night (the next morning, UTC)."""
    return datetime.combine(night, datetime.min.time(), timezone.utc) + timedelta(days=1, hours=6)


def engine(world, policy=Policy(), start=after_cutoffs):
    fs, spec, dspec, dvint, merged = world

    def night_panel(night):
        win = pit.Reader(merged, caller="session", domain="commodity", fence=FENCE).window(
            START - timedelta(days=DC.LOOKBACK_DAYS), night)          # the window ends at the night
        return FN.build_night(win, merged, night, started_utc=start(night), vintages=fs.vintages, spec=spec,
                              contracts=fs.contracts, declared=dspec, fence=FENCE)
    dates, _, _ = backtest(world, DESCRIBE["trend"], policy)
    return HF.VendorEngine(night_panel, dates, policy)


def test_the_vendor_replay_is_bit_identical_to_the_screens_build(world):
    eng = engine(world)
    ms = [HF.Member(f"XB-{k}", "F", d, ("fixture",)) for k, d in DESCRIBE.items()]
    rec = HF.Recorder(ms, eng, served_sources=("fixture",))
    dates, _, fence = backtest(world, DESCRIBE["trend"])
    nights = dates[fence - NIGHTS - 3: fence + 3]                     # a few nights past the last markable row
    outs = [rec.night(n) for n in nights]
    checked = 0
    for k, d in DESCRIBE.items():
        bd, want, f = backtest(world, d)
        got = {r.date: r for r in rec.observations(f"XB-{k}")}
        for i, day in enumerate(bd[Policy().warmup: f]):
            if day >= nights[0] and day in got and got[day].status == "observed":
                assert got[day].net == want[i], (k, str(day))          # bit for bit
                checked += 1
    assert checked >= 2 * NIGHTS and eng.calls == len(DESCRIBE) * len(nights)
    assert all(o["health"]["hte_revised"] == 0 for o in outs)


def test_the_window_must_end_at_the_night(world):
    """A window that ends after the night would let the panel's mark view read later marks: build_night is given
    the night, but the engine's builder must cut the window there (checked: the fence never passes the night)."""
    eng = engine(world)
    dates, _, fence = backtest(world, DESCRIBE["trend"])
    night = dates[fence - 10]
    n = eng.night_panel(night.astype(object))
    assert np.asarray(n.panel.dates, dtype="datetime64[D]")[n.fence_row - 1] <= night


def test_a_root_settled_after_the_start_withholds_the_night_never_an_early_or_stale_value(world):
    """Chat 04's V1: the night starts before a root's settlement cut-off (hte.settlement). build_night withholds the
    night (the panel ends at the previous session; ``late`` names the root), so the night's date is pending, not
    recorded and not missed; the next night, started after the cut-off, records it with exactly the backtest's value."""
    dates, _, fence = backtest(world, DESCRIBE["trend"])
    n1, n2 = dates[fence - 3], dates[fence - 2]
    early = {n1.astype(object)}

    def start(night):                                                    # n1 starts at noon UTC: before the close
        if night in early:
            return datetime.combine(night, datetime.min.time(), timezone.utc) + timedelta(hours=12)
        return after_cutoffs(night)
    eng = engine(world, start=start)
    built = eng.night_panel(n1.astype(object))
    assert built.late and np.asarray(built.panel.dates, dtype="datetime64[D]")[-1] < n1   # withheld, named
    m = HF.Member("XB-trend", "F", DESCRIBE["trend"], ("fixture",))
    rec = HF.Recorder([m], eng, served_sources=("fixture",))
    rec.night(dates[fence - 4])
    out = rec.night(n1)
    assert ("XB-trend", n1) not in rec.records and out["health"]["hte_missed"] == 0     # pending: not read early
    rec.night(n2)
    bd, want, f = backtest(world, DESCRIBE["trend"])
    r = rec.records[("XB-trend", n1)]
    i = int(np.flatnonzero(bd[Policy().warmup:f] == n1)[0])
    assert r.status == "observed" and r.night == n2 and r.net == want[i]             # the final value, next night
