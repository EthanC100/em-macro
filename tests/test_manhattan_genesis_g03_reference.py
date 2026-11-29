"""The G03 meeting-calendar trigger rule (N3 draft reference). Synthetic, fictitious meetings in 2031 only; no data."""
import importlib.util
import sys
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("g03ref", ROOT / "scripts/manhattan_genesis_g03_reference.py")
R = importlib.util.module_from_spec(spec)
sys.modules["g03ref"] = R
spec.loader.exec_module(R)

SHA = "0" * 64


def row(rid, key, kind="schedule_entry", local=None, tz="America/New_York", published="2030-06-01T15:00:00Z",
        basis="official_timestamp", supersedes=None, actual=None):
    return {"record_id": rid, "record_type": kind, "bank_id": key.split(":")[0], "meeting_key": key,
            "supersedes": supersedes, "scheduled_announcement_local": local, "actual_announcement_utc": actual,
            "tz": tz, "published_utc": published, "published_basis": basis, "source_url": "synthetic",
            "source_sha256": SHA, "retrieved_utc": published}


K = "FED_FOMC:2031-03-19"


def test_after_noon_announcement_holds_the_interval_that_contains_it():
    rows = [row("fed_a", K, local="2031-03-19T14:00")]
    (t,), rev = R.triggers(rows, 0)
    # 14:00 New York is after the 2031-03-19 noon rate: P = 03-19, A = 03-20; decide 03-18, hold (03-19, 03-20]
    assert (t.decision_date, t.first_held_from) == (date(2031, 3, 18), date(2031, 3, 19)) and rev == []
    (pre,), _ = R.triggers(rows, -1)
    assert (pre.decision_date, pre.first_held_from) == (date(2031, 3, 17), date(2031, 3, 18))


def test_before_noon_announcement_in_another_zone_moves_the_anchor_a_day_earlier():
    k = "SARB_MPC:2031-03-20"
    rows = [row("sarb_a", k, local="2031-03-20T15:00", tz="Africa/Johannesburg")]   # 09:00 New York
    (t,), _ = R.triggers(rows, 0)
    assert R.anchor(t.announcement_utc) == (date(2031, 3, 19), date(2031, 3, 20))
    assert (t.decision_date, t.first_held_from) == (date(2031, 3, 18), date(2031, 3, 19))


def test_schedule_known_only_after_the_decision_close_gives_no_trigger():
    late = [row("fed_b", K, local="2031-03-19T14:00", published="2031-03-18T22:00:00Z")]   # 18:00 New York on E
    assert R.triggers(late, 0) == ([], [])
    in_time = [row("fed_c", K, local="2031-03-19T14:00", published="2031-03-18T20:59:00Z")]  # 16:59 New York on E
    assert len(R.triggers(in_time, 0)[0]) == 1


def test_reschedule_published_before_the_trigger_is_followed():
    rows = [row("fed_d", K, local="2031-03-19T14:00"),
            row("fed_e", K, kind="reschedule_notice", local="2031-03-26T14:00", published="2031-03-10T15:00:00Z",
                supersedes="fed_d")]
    (t,), rev = R.triggers(rows, 0)
    assert t.decision_date == date(2031, 3, 25) and rev == []


def test_reschedule_published_after_the_trigger_is_a_revision_not_a_second_trigger():
    rows = [row("fed_f", K, local="2031-03-19T14:00"),
            row("fed_g", K, kind="reschedule_notice", local="2031-03-26T14:00", published="2031-03-19T13:00:00Z",
                supersedes="fed_f")]
    (t,), rev = R.triggers(rows, 0)
    assert t.decision_date == date(2031, 3, 18)
    assert [r["suppressed_decision_date"] for r in rev] == ["2031-03-25"]


def test_cancellation_before_the_decision_removes_the_trigger():
    rows = [row("fed_h", K, local="2031-03-19T14:00"),
            row("fed_i", K, kind="cancellation_notice", published="2031-03-12T15:00:00Z", supersedes="fed_h")]
    assert R.triggers(rows, 0)[0] == []


def test_unscheduled_meeting_has_no_pre_trigger_and_a_post_trigger_only_once_announced():
    k = "FED_FOMC:2031-03-12"
    # 14:00 UTC is 10:00 New York, before that day's noon rate: P = 03-11, A = 03-12
    rows = [row("fed_j", k, kind="actual_announcement", actual="2031-03-12T14:00:00Z",
                published="2031-03-12T14:00:00Z")]
    assert R.triggers(rows, 0)[0] == [] and R.triggers(rows, -1)[0] == []
    # o = 1 would need a decision at close(03-11), before the announcement existed: no trigger, no late entry
    assert R.triggers(rows, 1)[0] == []
    (post,), _ = R.triggers(rows, 2)
    assert (post.decision_date, post.first_held_from) == (date(2031, 3, 12), date(2031, 3, 13))
    # an afternoon announcement (14:00 New York) is known at that day's 17:00 close: o = 1 decides that day
    k2 = "FED_FOMC:2031-03-13"
    rows2 = [row("fed_m", k2, kind="actual_announcement", actual="2031-03-13T18:00:00Z",
                 published="2031-03-13T18:00:00Z")]
    (p1,), _ = R.triggers(rows2, 1)
    assert (p1.decision_date, p1.first_held_from) == (date(2031, 3, 13), date(2031, 3, 14))


def test_dst_is_resolved_by_the_zone_database():
    assert R.local_to_utc("2031-01-15T14:00", "America/New_York").hour == 19
    assert R.local_to_utc("2031-07-16T14:00", "America/New_York").hour == 18
    with pytest.raises(ValueError):
        R.local_to_utc("2031-03-09T02:30", "America/New_York")            # inside the spring-forward gap


def test_h10_holiday_is_never_a_decision_or_holding_date():
    k = "FED_FOMC:2031-11-12"
    (t,), _ = R.triggers([row("fed_k", k, local="2031-11-12T14:00")], 0)
    # 2031-11-11 (Veterans Day) is not an H.10 date: P = 11-12, s = 11-12, E = 11-10
    assert t.decision_date == date(2031, 11, 10) and R.CAL.is_session(t.decision_date)


def test_conservative_rows_mark_the_trigger_reconstructed():
    (t,), _ = R.triggers([row("fed_l", K, local="2031-03-19T14:00", basis="conservative_assumption")], 0)
    assert t.reconstructed
    assert R.engine_series([t])["reconstructed"] is True


def test_engine_event_signal_holds_exactly_the_intended_interval():
    """End to end on synthetic flat prices (2019, exploration role): the trigger fed to the compiler's event kind holds
    (P, A] and nothing else. 2019-03-20 is used as a fictitious meeting date, not a real one."""
    import numpy as np
    from manhattan import roles
    from manhattan import spec as S
    from manhattan.engine import backtest
    from manhattan.engine.pit import PitStore, Reader
    from manhattan.ops import compiler as CP

    (t,), _ = R.triggers([row("fed_z", "FED_FOMC:2019-03-20", local="2019-03-20T14:00", published="2018-06-01T15:00:00Z")], 0)
    assert (t.decision_date, t.first_held_from) == (date(2019, 3, 19), date(2019, 3, 20))
    days = np.array([np.datetime64(d.isoformat()) for d in R.CAL.sessions(date(2019, 1, 2), date(2019, 6, 28))])
    st = PitStore()
    for c, step in (("A", "2019-03-21"), ("B", "2019-03-20")):      # A: inside (03-20, 03-21]; B: just before it
        px = np.where(days >= np.datetime64(step), 1.01, 1.0)
        st.add(f"px_{c}", days, px, lag_days=0)
        ser = R.engine_series([t])
        st.add(f"evt_{c}", ser["periods"], ser["values"], available=ser["available"])
    u = CP.Universe("U_TEST", "fx_daily", "us_fed_fx", (("A", "px_A"), ("B", "px_B")),
                    {}, {"A": "evt_A", "B": "evt_B"}, ("synthetic",))
    strat = backtest.Strategy(instruments=tuple(backtest.Instrument(n, p) for n, p in u.instruments),
                              signal=CP.make_signal("event", {"hold": 1}, u, 1.0), rebalance="D", lag=1)
    w = Reader(st, caller="session", domain="fx_daily",
               fence=roles.Fence(exploration_end=date(2019, 12, 31), reserve={})).window(date(2019, 1, 2), date(2019, 6, 28))
    res = backtest.run(w, strat)
    d = res.dates.astype("datetime64[D]")
    booked = {str(d[i]): round(float(res.net[i]), 8) for i in np.flatnonzero(res.net != 0)}
    # one event, held one interval, 1/2 weight per instrument (the compiler divides by the number of instruments)
    assert booked == {"2019-03-21": 0.005}


def test_synthetic_rows_conform_to_the_draft_schema():
    jsonschema = pytest.importorskip("jsonschema")
    import json
    schema = json.loads((ROOT / "docs/manhattan/genesis/G03/meeting_calendar.schema.json").read_text())
    for r in (row("fed_aaaaaa", K, local="2031-03-19T14:00"),
              row("fed_bbbbbb", K, kind="cancellation_notice", supersedes="fed_aaaaaa"),
              row("fed_cccccc", K, kind="actual_announcement", actual="2031-03-19T18:00:00Z")):
        jsonschema.validate({k: v for k, v in r.items()}, schema)
