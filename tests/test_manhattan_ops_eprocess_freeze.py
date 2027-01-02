"""U8, the freeze-night computation (manhattan/ops/eprocess_freeze.py), on synthetic data with a stub of chat 01's
core-factor API. Checks: the C9 flag, the H3 single anchor, the H1b configuration check, the freeze order, the sealed
start-up matching every later night, and the factors slot (live factors, complete rows, the newest factor dropped
while fewer than 252 rows remain)."""
from __future__ import annotations

from datetime import date, timedelta
from types import SimpleNamespace as NS

import numpy as np
import pytest

from manhattan.ops import eprocess_freeze as EF
from manhattan.ops import eprocess_record as ER
from manhattan.ops import eprocess_step as ES
from manhattan.ops import startup_state as SS

FREEZE = date(2026, 11, 13)


def _weekdays(start: date, end: date) -> list[str]:
    out, d = [], start
    while d <= end:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += timedelta(days=1)
    return out


DAYS = _weekdays(date(2022, 1, 3), date(2027, 6, 30))
RNG = np.random.default_rng(7)
NET = {x: RNG.normal(0.0005, 0.006, len(DAYS)) for x in ("XA", "XB")}
FAMS = [{"family": "F-A", "members": [{"executable": "XA", "hypothesis": "h"}]},
        {"family": "F-B", "members": [{"executable": "XB", "hypothesis": "h"}]}]
EXES = {x: NS(universe=NS(sources=("synthetic",))) for x in ("XA", "XB")}


def _regs(day=FREEZE, status="witnessed", other=None):
    r = {x: {"registration_status": status, "registration_utc": f"{day.isoformat()}T16:45:00Z"} for x in ("XA", "XB")}
    if other:
        r["XB"] = {"registration_status": "witnessed", "registration_utc": f"{other.isoformat()}T10:00:00Z"}
    return r


def _series():
    return {x: (DAYS, v) for x, v in NET.items()}


class StubFactors:
    """chat 01's API at 5a7003a2 (master, 22 December 2026): ``hedge_matrix(series, names, days) -> (C, closed,
    live)`` with C NaN unless closed, closed = isfinite(C), live = days >= live_from; ``regression_set(series,
    names, days, min_rows=252) -> (names, row mask)`` takes the FactorSeries dict, starts from the factors live on
    days[-1] and drops the newest while the mask holds fewer than min_rows rows and more than one factor remains. It
    may return fewer than min_rows rows: the caller fails closed."""

    def __init__(self, live_from: dict, closed_gaps: set = frozenset()):
        self.live_from = {k: np.datetime64(v) for k, v in live_from.items()}
        self.gaps = {np.datetime64(d) for d in closed_gaps}

    def hedge_matrix(self, series, names, days):
        days = np.asarray(days, dtype="datetime64[D]")
        C = np.column_stack([series[n][np.searchsorted(np.array(DAYS, dtype="datetime64[D]"), days)] for n in names])
        live = np.column_stack([days >= self.live_from[n] for n in names])
        gap = np.array([d in self.gaps for d in days])[:, None]
        C = np.where(live & ~gap, C, np.nan)
        return C, np.isfinite(C), live

    def regression_set(self, series, names, days, min_rows=252):
        t1 = np.asarray(days, dtype="datetime64[D]")[-1]
        use = sorted((n for n in names if self.live_from[n] <= t1), key=lambda n: self.live_from[n])
        while True:
            C, closed, live = self.hedge_matrix(series, use, days)
            mask = (closed & live).all(axis=1)
            if mask.sum() >= min_rows or len(use) <= 1:
                return use, mask
            use = use[:-1]                                         # drop the newest


FSER = {n: RNG.normal(0, 0.004, len(DAYS)) for n in ("carry", "trend", "bh", "value")}
CORE = ER.core_factor_record([{"id": n} for n in ("carry", "trend", "bh", "value")])


@pytest.fixture()
def c9(monkeypatch):
    monkeypatch.setattr(SS, "ENABLED", True)


def test_the_freeze_is_refused_with_the_flag_off():
    with pytest.raises(EF.FreezeError, match="C9"):
        EF.freeze_night("B1", FAMS, _regs(), _series(), executables=EXES, sources=("synthetic",), prior_enrolled=0,
                        unhedged_for_life=True)


def test_h3_one_witnessed_anchor_day(c9):
    for regs, match in ((_regs(status="provisional"), "not witnessed"),
                        (_regs(other=FREEZE + timedelta(days=3)), "differ")):
        with pytest.raises(EF.FreezeError, match=match):
            EF.freeze_night("B1", FAMS, regs, _series(), executables=EXES, sources=("synthetic",), prior_enrolled=0,
                            unhedged_for_life=True)
    assert EF.anchor_day(FAMS, _regs()) == (FREEZE, f"{FREEZE.isoformat()}T16:45:00Z")


def test_h1b_and_the_freeze_order_refuse_the_freeze(c9):
    with pytest.raises(EF.FreezeError, match="XB"):
        EF.freeze_night("B1", FAMS, _regs(), _series(), executables={"XA": EXES["XA"]}, sources=("synthetic",),
                        prior_enrolled=0, unhedged_for_life=True)
    with pytest.raises(EF.FreezeError, match="core factors"):
        EF.freeze_night("B1", FAMS, _regs(), _series(), executables=EXES, sources=("synthetic",), prior_enrolled=0)


def test_the_sealed_start_up_is_what_every_later_night_checks(c9):
    with ER.rehearsal():
        it = EF.freeze_night("B1", FAMS, _regs(), _series(), executables=EXES, sources=("synthetic",),
                             prior_enrolled=0, unhedged_for_life=True)
        fr = it.payload
        assert it.type == "eprocess_freeze" and fr["startup_days"] == {"XA": 756, "XB": 756}
        assert fr["families"][0]["enrolment_time"].startswith(FREEZE.isoformat())
        st = SS.state_of(DAYS, NET["XA"], FREEZE)
        assert st["dates"][-1] < FREEZE.isoformat() and SS.matches_freeze(fr, "XA", st)
        # a later night, through the step, with the C9 check on: no mismatch, weeks written for both families
        asof = FREEZE + timedelta(days=120)
        n = sum(d < asof.isoformat() for d in DAYS)
        its, c = ES.weekly_intents([fr], {x: (DAYS[:n], v[:n]) for x, v in NET.items()}, asof, check_startup=True)
        assert c["startup_mismatch"] == 0 and c["families_waiting"] == 0
        assert {i.key[1] for i in its if i.type == "eprocess_week"} == {"F-A", "F-B"}
        moved = {x: (DAYS[:n], v[:n].copy()) for x, v in NET.items()}
        moved["XB"][1][DAYS.index("2026-06-01")] += 0.01              # a start-up value differs from the frozen one
        old = {x: (DAYS[:n], v[:n].copy()) for x, v in NET.items()}
        old["XB"][1][100] += 0.01                                     # older than the 756 sessions: not state
        assert ES.weekly_intents([fr], old, asof, check_startup=True)[1]["startup_mismatch"] == 0
        _, c = ES.weekly_intents([fr], moved, asof, check_startup=True)
        assert c["startup_mismatch"] == 1


def test_the_factors_slot_uses_live_factors_and_complete_rows(c9):
    lo = FREEZE - timedelta(days=200)                                  # value goes live late: too few rows
    prov = StubFactors({"carry": "2022-01-03", "trend": "2022-01-03", "bh": "2022-01-03", "value": lo.isoformat()},
                       closed_gaps={"2026-06-15"})
    with ER.rehearsal():
        fr = EF.freeze_night("B1", FAMS, _regs(), _series(), executables=EXES, sources=("synthetic",),
                             prior_enrolled=0, core_factors=CORE, factor_provider=prov, factor_series=FSER,
                             factor_names=("carry", "trend", "bh", "value")).payload
    f = fr["values"]["factors"]["by_family"]["F-A"]
    assert sorted(f["returns"]) == ["bh", "carry", "trend"]           # value dropped: fewer than 252 live rows
    assert len(f["dates"]) == 755 and "2026-06-15" not in f["dates"]   # 756 sessions, one not closed
    assert f["dates"][-1] < FREEZE.isoformat() and fr["hedge_window_days"] == 755
    assert fr["hedge_window_days_by_family"] == {"F-A": 755, "F-B": 755}
    assert fr["core_factors_sha256"] == CORE["sha256"] and fr["unhedged_for_life"] is False
    with pytest.raises(EF.FreezeError, match="factor series"):
        EF.freeze_night("B1", FAMS, _regs(), _series(), executables=EXES, sources=("synthetic",), prior_enrolled=0,
                        core_factors=CORE)


def test_the_factors_slot_fails_closed_below_252_rows(c9):
    """regression_set may return fewer than 252 rows (one factor left, live 200 days): the caller refuses, and never
    fills a missing value."""
    late = (FREEZE - timedelta(days=200)).isoformat()
    prov = StubFactors({n: late for n in ("carry", "trend", "bh", "value")})
    with ER.rehearsal(), pytest.raises(EF.FreezeError, match="fewer than 252"):
        EF.freeze_night("B1", FAMS, _regs(), _series(), executables=EXES, sources=("synthetic",), prior_enrolled=0,
                        core_factors=CORE, factor_provider=prov, factor_series=FSER,
                        factor_names=("carry", "trend", "bh", "value"))
    rows = np.ones(756, bool)
    class Holey(StubFactors):                                          # a regression row with a NaN: refused
        def regression_set(self, series, names, days, min_rows=252):
            return list(names), rows
    with ER.rehearsal(), pytest.raises(EF.FreezeError, match="nothing is filled"):
        EF.freeze_night("B1", FAMS, _regs(), _series(), executables=EXES, sources=("synthetic",), prior_enrolled=0,
                        core_factors=CORE, factor_provider=Holey({"carry": "2022-01-03"}, {"2026-06-15"}),
                        factor_series=FSER, factor_names=("carry",))


def test_an_older_core_factor_api_is_a_freeze_error(c9):
    class Old:                                                         # c7046542: (C, closed), no regression_set
        def hedge_matrix(self, series, names, days):
            return np.zeros((len(days), len(names))), np.ones((len(days), len(names)), bool)
    with pytest.raises(EF.FreezeError, match="5a7003a2"):
        EF.core_api(Old())
    class TwoTuple(StubFactors):
        def regression_set(self, series, names, days, min_rows=252):
            return list(names), np.ones(len(days), bool)

        def hedge_matrix(self, series, names, days):
            return super().hedge_matrix(series, names, days)[:2]
    with pytest.raises(EF.FreezeError, match="5a7003a2"):
        EF.factors_slot(TwoTuple({"carry": "2022-01-03"}), FSER, ["carry"], DAYS[:756])
    import importlib.util
    if importlib.util.find_spec("manhattan.factors.core") is None:   # not merged here: a clear refusal
        with pytest.raises(EF.FreezeError, match="not installed"):
            EF.core_api(None)


def test_reconstructed_start_up_days_come_from_first_seen_days(c9):
    """Master's U8-3 rule: a start-up day is reconstructed when its value was first seen after the next session of
    the family calendar; an unknown first-seen day counts as reconstructed; the explicit override wins."""
    lab = EF.reconstructed_from_seen(["2026-11-02", "2026-11-03", "2026-11-04"],
                                     ["2026-11-03", "2026-11-05", None], ["2026-11-02", "2026-11-03", "2026-11-04",
                                                                         "2026-11-05"])
    assert lab == {"2026-11-02": False, "2026-11-03": True, "2026-11-04": True}
    pre = [d for d in DAYS if d < FREEZE.isoformat()]
    cut = pre[-100]                                         # the last 100 start-up days were captured live
    seen = {x: [d if d >= cut else "2026-11-12" for d in DAYS] for x in NET}
    ser = {x: (DAYS, NET[x], seen[x]) for x in NET}
    with ER.rehearsal():
        fr = EF.freeze_night("B1", FAMS, _regs(), ser, executables=EXES, sources=("synthetic",), prior_enrolled=0,
                             unhedged_for_life=True).payload
        assert fr["startup_reconstructed_days"] == {"XA": 656, "XB": 656}
        none = EF.freeze_night("B1", FAMS, _regs(), ser, executables=EXES, sources=("synthetic",), prior_enrolled=0,
                               unhedged_for_life=True, reconstructed=lambda x, d: False).payload
        assert none["startup_reconstructed_days"] == {"XA": 0, "XB": 0}
