"""chat 01's build_night for the HTE forward evaluator (manhattan.hte.forward_night, chat 03, 23 December 2026): the
member's panel and declared arrays built through ONE window over one merged store equal the normal build, and each
row's first-seen day is the latest availability among the inputs known at that row. Synthetic fixtures only."""
from __future__ import annotations

import subprocess
from datetime import date, datetime, timedelta, timezone

import numpy as np
import pytest

from manhattan import roles
from manhattan.engine import pit
from manhattan.hte import declared as DC
from manhattan.hte import forward_night as FN
from manhattan.hte import vendor_panel as VP
from manhattan.marketdata import fixture_panels as FP
from manhattan.ops import source_catalogue  # noqa: F401  (registers the declared sources)
from manhattan.ops import store as ST
from manhattan.ops import vintages as V

UTC = timezone.utc
FENCE = roles.Fence(date(2019, 12, 31), {}, False)
START, END = date(2018, 1, 2), date(2019, 12, 31)


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("night")
    remote = tmp / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remote)], check=True)
    ledger = ST.Store(workdir=tmp / "w", remote=str(remote), run_id="t", commit="c" * 40).open()
    vint = {(date(2017 + (k + 6) // 12, (k + 6) % 12 + 1, 1),
             date(2017 + (k + 7) // 12, (k + 7) % 12 + 1, 15)): 100.0 + k for k in range(29)}
    cpi = V.SOURCES["alfred_cpi"]
    it, files = V.capture_vintage_intent(cpi, V.synthetic_realtime(vint), datetime(2017, 6, 1, tzinfo=UTC))
    ledger.write([it], "capture", files)
    ops = V.EVENT_SOURCES["treasury_ops"]
    raw = V.synthetic_events([("auction", f"a{k}", date(2019, 6, 12) + timedelta(weeks=4 * k),
                               date(2019, 6, 5) + timedelta(weeks=4 * k), {"size": 30 + k}) for k in range(4)])
    it, files = V.capture_event_intent(ops, raw, datetime(2018, 1, 1, tzinfo=UTC))
    ledger.write([it], "capture", files)
    ev = V.event_table(ledger, {ops.id: ops})
    dvint = V.vintages(ledger, {cpi.id: cpi}, ev)
    dstore = dvint.pit_store()
    fs = FP.fixture_store(tmp / "store", ("XA", "XB"), first_year=2016, last_year=2020)
    spec = VP.VendorPanelSpec(fs.source_id, (VP.DomainSpec("commodity", ("SYN_XA", "SYN_XB")),), START, END,
                              fixture_seed=0)
    dspec = DC.DeclaredSpec(series=("us_cpi",), events=(("treasury_ops", "auction", "size"),))
    return fs, spec, dspec, dstore, ev, dvint


def test_one_window_over_the_merged_store_gives_the_normal_build(world):
    fs, spec, dspec, dstore, ev, dvint = world
    base = VP.build(fs.vintages, spec, contracts=fs.contracts, fence=FP.FENCE)
    base_dec = DC.build(base, dstore, dspec, events=ev, fence=FENCE)
    merged = FN.merged_store(fs.vintages, dvint)
    win = pit.Reader(merged, caller="session", domain="commodity", fence=FENCE).window(
        START - timedelta(days=DC.LOOKBACK_DAYS), END)
    night = FN.build_night(win, merged, END, vintages=fs.vintages, spec=spec, contracts=fs.contracts, declared=dspec,
                           events=ev, fence=FENCE)
    p = night.panel
    assert night.fence_row == base.fence and (p.dates == base.dates).all()
    assert np.array_equal(p.returns("commodity"), base.returns("commodity"), equal_nan=True)
    assert np.array_equal(p.pnl_returns("commodity"), base.pnl_returns("commodity"), equal_nan=True)
    for name, arrs in base_dec.arrays.items():
        for k, v in arrs.items():
            assert np.array_equal(p.declared(name)[k], v[: p.fence], equal_nan=True), (name, k)


def test_first_seen_by_row_is_the_latest_input_availability_known_at_the_row(world):
    fs, spec, dspec, dstore, ev, dvint = world
    merged = FN.merged_store(fs.vintages, dvint)
    win = pit.Reader(merged, caller="session", domain="commodity", fence=FENCE).window(
        START - timedelta(days=DC.LOOKBACK_DAYS), END)
    night = FN.build_night(win, merged, END, vintages=fs.vintages, spec=spec, contracts=fs.contracts, declared=dspec,
                           events=ev, fence=FENCE)
    fsr, dates = night.first_seen_by_row, night.panel.dates.astype("datetime64[D]")
    assert not np.isnat(fsr).any() and (fsr <= dates).all()
    cpi = night.panel.declared("us_cpi")
    avail = dates[: night.fence_row] - cpi["age_days"].astype("timedelta64[D]")
    assert (fsr[: night.fence_row] >= avail).all()                                  # never before an input
    t = int(np.searchsorted(dates, np.datetime64("2019-06-06")))                    # the first auction is known
    assert fsr[t] >= np.datetime64("2019-06-06")


def test_merged_store_refuses_a_collision_and_build_night_needs_a_window(world):
    fs, spec, dspec, dstore, ev, dvint = world
    with pytest.raises(pit.PitError, match="two stores"):
        FN.merged_store(dvint, dvint)
    with pytest.raises(pit.AccessError):
        FN.build_night(object(), dstore, END, vintages=fs.vintages, spec=spec, contracts=fs.contracts)


def test_build_night_refuses_a_window_that_ends_after_the_night(world):
    fs, spec, dspec, dstore, ev, dvint = world
    merged = FN.merged_store(fs.vintages, dvint)
    win = pit.Reader(merged, caller="session", domain="commodity", fence=FENCE).window(
        START - timedelta(days=DC.LOOKBACK_DAYS), END)
    with pytest.raises(pit.AccessError, match="ends at the night"):
        FN.build_night(win, merged, END - timedelta(days=7), vintages=fs.vintages, spec=spec, contracts=fs.contracts)
