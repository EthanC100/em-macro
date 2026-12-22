"""Chat 04's review of chat 03's U8 freeze night (aa0405cc on claude/m03-data-fills: manhattan/ops/eprocess_freeze.py)
and the coverage script. Findings in docs/manhattan/FREEZE_NIGHT_REVIEW.md.

Brought onto chat 03's branch with the fixes (master, 22 December 2026): the strict xfails are removed, and the
stubs follow chat 01's API at 5a7003a2 (``regression_set(..., min_rows=252)``, a 3-tuple ``hedge_matrix``). The
module skips where the freeze-night code is absent."""
from __future__ import annotations

import importlib.util
import inspect
from datetime import date, timedelta
from pathlib import Path
from types import SimpleNamespace as NS

import numpy as np
import pytest

EF = pytest.importorskip("manhattan.ops.eprocess_freeze")
from manhattan.ops import eprocess_record as ER  # noqa: E402
from manhattan.ops import startup_state as SS  # noqa: E402

FREEZE = date(2026, 11, 13)


def _days(start: date, end: date, weekdays=(0, 1, 2, 3, 4)) -> list[str]:
    out, d = [], start
    while d <= end:
        if d.weekday() in weekdays:
            out.append(d.isoformat())
        d += timedelta(days=1)
    return out


DAYS = _days(date(2019, 1, 1), date(2027, 3, 31))
MWF = _days(date(2019, 1, 1), date(2027, 3, 31), (0, 2, 4))       # a family on a sparser calendar
RNG = np.random.default_rng(11)
SERIES = {"XA": (DAYS, RNG.normal(0.0004, 0.006, len(DAYS))), "XB": (MWF, RNG.normal(0.0004, 0.006, len(MWF)))}
FAMS = [{"family": "F-A", "members": [{"executable": "XA", "hypothesis": "h"}]},
        {"family": "F-B", "members": [{"executable": "XB", "hypothesis": "h"}]}]
EXES = {x: NS(universe=NS(sources=("synthetic",))) for x in ("XA", "XB")}
REGS = {x: {"registration_status": "witnessed", "registration_utc": f"{FREEZE.isoformat()}T16:45:00Z"}
        for x in ("XA", "XB")}
NAMES = ("carry", "trend", "bh")
FSER = {n: RNG.normal(0, 0.004, len(DAYS)) for n in NAMES}
CORE = ER.core_factor_record([{"id": n} for n in NAMES])


@pytest.fixture()
def c9(monkeypatch):
    monkeypatch.setattr(SS, "ENABLED", True)


def _freeze(**kw):
    return EF.freeze_night("B1", FAMS, REGS, SERIES, executables=EXES, sources=("synthetic",), prior_enrolled=0, **kw)


class C7046542API:
    """chat 01's core-factor API as it is at c7046542 (manhattan/factors/core.py): ``hedge_matrix(series, names,
    days) -> (C, closed)``, liveness from ``live_factors(series, names, day)``; there is no ``regression_set``. The
    freeze refuses it with a FreezeError ("core-factor API < 5a7003a2"), never an AttributeError (U8-1)."""

    def hedge_matrix(self, series, names, days):
        days = np.asarray(days, dtype="datetime64[D]")
        ix = np.searchsorted(np.array(DAYS, dtype="datetime64[D]"), days)
        C = np.column_stack([series[n][ix] for n in names])
        return C, np.isfinite(C)

    def live_factors(self, series, names, day):
        return tuple(names)


class Spy:
    """A provider of the API eprocess_freeze expects, recording each hedge window it is asked for."""

    def __init__(self):
        self.windows = []

    def regression_set(self, series, names, window_days, min_rows=252):
        self.windows.append([str(d) for d in np.asarray(window_days, dtype="datetime64[D]")])
        return list(names), np.ones(len(window_days), bool)

    def hedge_matrix(self, series, names, days):
        days = np.asarray(days, dtype="datetime64[D]")
        ix = np.searchsorted(np.array(DAYS, dtype="datetime64[D]"), days)
        C = np.column_stack([series[n][ix] for n in names])
        ok = np.ones_like(C, bool)
        return C, ok, ok


def test_u8_1_the_factors_slot_runs_on_chat_01s_actual_api(c9):
    """With chat 01's API as it is, the freeze night either writes a record with factors or refuses with a
    FreezeError. Today it fails with AttributeError. If chat 01 adds ``regression_set`` and a 3-tuple instead, this
    stub must be updated to that API (and the mark removed) in the same change."""
    with ER.rehearsal():
        try:
            fr = _freeze(core_factors=CORE, factor_provider=C7046542API(), factor_series=FSER,
                         factor_names=NAMES).payload
        except EF.FreezeError:
            return
    assert fr["hedge_window_days"] >= ER.L_BETA_MIN


def test_u8_2_each_family_gets_756_sessions_of_its_own_calendar(c9):
    spy = Spy()
    with ER.rehearsal():
        _freeze(core_factors=CORE, factor_provider=spy, factor_series=FSER, factor_names=NAMES)
    own_b = [d for d in MWF if d < FREEZE.isoformat()][-ER.L_BETA:]
    assert own_b in spy.windows


def test_u8_3_the_freeze_night_can_label_reconstructed_start_up_days():
    """Option A (FORWARD_RECORDING_READINESS, open point 1): reconstructed start-up days are labelled and counted in
    the freeze record. ``state_of`` takes ``reconstructed``; ``freeze_night`` never passes it. If the fix names the
    input differently, rename it here."""
    assert "reconstructed" in inspect.signature(EF.freeze_night).parameters


@pytest.mark.parametrize("core,unhedged", [({"definitions": [{"id": "carry"}], "sha256": "0" * 64}, False),
                                           (CORE, True)])
def test_u8_4_every_refusal_is_a_freeze_error(c9, core, unhedged):
    with ER.rehearsal(), pytest.raises(EF.FreezeError):
        _freeze(core_factors=core, unhedged_for_life=unhedged, factor_provider=Spy(), factor_series=FSER,
                factor_names=NAMES)


@pytest.mark.parametrize("stamp", [FREEZE.isoformat(), f"{FREEZE.isoformat()}T16:45:00"])
def test_u8_5_an_anchor_needs_a_utc_registration_time(c9, stamp):
    """A date-only stamp, or one without an offset, is refused."""
    regs = {x: {"registration_status": "witnessed", "registration_utc": stamp} for x in ("XA", "XB")}
    with pytest.raises(EF.FreezeError):
        EF.anchor_day(FAMS, regs)


def test_u8_5_an_offset_stamp_is_anchored_on_its_utc_date(c9):
    """Master's U8-5 decision: a full stamp with an offset is accepted and converted to UTC before its date is
    taken (chat 04's case: 23:30 at -05:00 on the 13th is the 14th in UTC)."""
    regs = {x: {"registration_status": "witnessed", "registration_utc": f"{FREEZE.isoformat()}T23:30:00-05:00"}
            for x in ("XA", "XB")}
    assert EF.anchor_day(FAMS, regs) == (FREEZE + timedelta(days=1), "2026-11-14T04:30:00Z")


# ------------------------------------------------------------------------------------- the coverage script

def _ct():
    p = Path(__file__).resolve().parents[1] / "scripts" / "manhattan_coverage_table.py"
    if not p.exists():
        pytest.skip("chat 03's coverage script is not on this branch")
    spec = importlib.util.spec_from_file_location("coverage_table_review", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_u8_6_a_served_intermediate_is_not_reported_unserved():
    CT = _ct()
    for ref in ("y2:AU", "gdp_usd:CO"):
        assert CT.row(ref)["kind"] != "unserved", ref


def test_u8_7_revised_history_is_not_listed_as_latest_only():
    CT = _ct()
    md = CT.render(CT.table(["rate_diff_2y:AU", "current_account:CO"]), "md")
    line = next(x for x in md.splitlines() if x.startswith("Latest-only"))
    assert "current_account" in line and "rate_diff_2y" not in line


# ---- chat 04's confirm of 3ed26854 (f43385cd's U8-1 cases and U8-5 with an offset), plain tests

def test_u8_1_an_empty_regression_set_refuses_the_freeze(c9):
    """An empty ``use`` from ``regression_set`` must refuse, or the family is frozen hedged on nothing without
    unhedged_for_life (fail-open at aa0405cc; refused at 3ed26854)."""

    class Empty(Spy):
        def regression_set(self, series, names, window_days, min_rows=252):
            return [], np.zeros(len(window_days), bool)

    with ER.rehearsal(), pytest.raises(EF.FreezeError):
        _freeze(core_factors=CORE, factor_provider=Empty(), factor_series=FSER, factor_names=NAMES)


def test_u8_1_a_short_regression_set_is_refused_by_the_caller(c9):
    class Short(Spy):
        def regression_set(self, series, names, window_days, min_rows=252):
            r = np.zeros(len(window_days), bool)
            r[-100:] = True
            return list(names), r

    with ER.rehearsal(), pytest.raises(EF.FreezeError):
        _freeze(core_factors=CORE, factor_provider=Short(), factor_series=FSER, factor_names=NAMES)


def test_u8_5_an_offset_registration_is_anchored_on_its_utc_date(c9):
    regs = {x: {"registration_status": "witnessed", "registration_utc": f"{FREEZE.isoformat()}T23:30:00-05:00"}
            for x in ("XA", "XB")}
    day, when = EF.anchor_day(FAMS, regs)
    assert day == FREEZE + timedelta(days=1) and when.endswith("04:30:00Z")
