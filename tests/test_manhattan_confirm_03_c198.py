"""Chat 04's confirm of chat 03's c198cce8 / 4c700d3c (U8-3 rule, CFTC fallback timing, KC spread, NHC landfalls, DM
auction calendars). Findings in docs/manhattan/CONFIRM_03_C198.md.

Brought onto chat 03's branch with the F1 fix (master, 22 December 2026): the strict xfail is removed; weeks meeting a
shutdown window are refused unless the release calendar holds them. The module skips where the code is absent."""
from __future__ import annotations

import subprocess
from datetime import date, datetime, timedelta, timezone

import pytest

V = pytest.importorskip("manhattan.ops.vintages")
if "ice_cot" not in V.SOURCES or V.SOURCES["cftc_tff"].release_lag_days is None:
    pytest.skip("chat 03's CFTC fallback is not on this branch", allow_module_level=True)
from manhattan.ops import store as ST  # noqa: E402
from manhattan.ops import eprocess_freeze as EF  # noqa: E402


@pytest.fixture
def ledger(tmp_path):
    remote = tmp_path / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remote)], check=True)
    return ST.Store(workdir=tmp_path / "w", remote=str(remote), run_id="t", commit="c" * 40).open()


def test_u8_3_rule_labels_late_and_unknown_first_seen_days():
    cal = ["2019-03-04", "2019-03-05", "2019-03-06", "2019-03-07"]
    lab = EF.reconstructed_from_seen(cal[:3], ["2019-03-05", "2019-03-07", None], cal)
    assert lab == {"2019-03-04": False, "2019-03-05": True, "2019-03-06": True}


@pytest.mark.parametrize("tuesday,not_before", [(date(2018, 12, 25), date(2019, 1, 28)),
                                                (date(2013, 10, 1), date(2013, 10, 18))])
def test_f1_no_fallback_release_inside_a_cftc_shutdown(ledger, tuesday, not_before):
    """CFTC published nothing during the federal shutdowns (1-16 October 2013; 22 December 2018 - 25 January 2019) and
    caught up over the following weeks. A week the calendar does not hold must not be declared known 6 days after
    its Tuesday inside those windows: refuse it, or date it after the shutdown."""
    it, files = V.capture_vintage_intent(V.SOURCES["cftc_tff"], V.synthetic_cot([tuesday]),
                                         datetime(2019, 6, 3, 23, 0, tzinfo=timezone.utc))
    ledger.write([it], "capture", files)
    try:
        vs = V.vintages(ledger, {"cftc_tff": V.SOURCES["cftc_tff"]}, V.EventTable())
    except V.VintageError:
        return
    (avail, _, _), = vs.versions[("cot_tff:EUR", tuesday)]
    assert avail >= not_before


def test_f1_a_calendar_date_inside_a_shutdown_is_used(ledger):
    """The refusal applies to the fallback only: a catch-up release the cftc_release calendar holds is used."""
    tuesday = date(2018, 12, 25)
    cal = V.synthetic_events([("release", f"cot-{tuesday}", date(2019, 2, 1), date(2019, 1, 30),
                               {"period": tuesday.isoformat()})])
    it, files = V.capture_event_intent(V.EVENT_SOURCES["cftc_release"], cal,
                                       datetime(2019, 1, 31, 23, 0, tzinfo=timezone.utc))
    ledger.write([it], "calendar", files)
    it, files = V.capture_vintage_intent(V.SOURCES["cftc_tff"], V.synthetic_cot([tuesday]),
                                         datetime(2019, 6, 3, 23, 0, tzinfo=timezone.utc))
    ledger.write([it], "capture", files)
    vs = V.vintages(ledger, {"cftc_tff": V.SOURCES["cftc_tff"]}, V.event_table(ledger, V.EVENT_SOURCES))
    (avail, _, _), = vs.versions[("cot_tff:EUR", tuesday)]
    assert avail >= date(2019, 2, 1)


def test_f1_2013_window_follows_cftc_release_6745_13():
    """Master's ask (23 December): the 2013 window covers the five delayed periods (1-29 October) and the 5 November
    period released on the resumed date (8 November, PR 6745-13); the 12 November period has its normal lag."""
    w13 = V.NO_FALLBACK_WINDOWS["cftc_release"][0]
    assert w13 == (date(2013, 10, 1), date(2013, 11, 5))
    assert "6745-13" in open(V.__file__).read()
