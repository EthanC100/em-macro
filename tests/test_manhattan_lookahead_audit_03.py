"""Chat 04's look-ahead audit of chat 03's new data (claude/m03-data-fills @ 6c73e78: beaff3f rate_diff_2y,
6c73e78 current_account CO/TH, aa11247 calendars). Findings in docs/manhattan/LOOKAHEAD_AUDIT_03.md.

A1 and A4 are strict xfails at 6c73e78: when one is fixed, its test passes and the strict mark fails the run, so the
fix must remove the mark. They skip on branches without the sources. No data is read: the tests check the declared
availability rules."""
from __future__ import annotations

import json
from datetime import date, timedelta

import pytest

SC = pytest.importorskip("manhattan.ops.source_catalogue")
from manhattan.ops import vintages as V  # noqa: E402

if "rba_2y" not in V.SOURCES:
    pytest.skip("chat 03's rate_diff_2y sources (beaff3f) are not on this branch", allow_module_level=True)


def _rba_publication(p: date) -> date:
    """RBA table F2 (daily yields) is updated weekly: "Fridays, for daily yields up to 2 business days earlier"
    (rba.gov.au/statistics/tables/frequency-statistical-releases.html, read 22 December 2026). Monday to Wednesday
    appear that Friday; Thursday and Friday the Friday after."""
    friday = p + timedelta(days=(4 - p.weekday()) % 7)
    return friday if p.weekday() <= 2 else friday + timedelta(days=7)


@pytest.mark.xfail(strict=True, reason="A1: rba_2y is reconstructed with a next-day lag, but RBA F2 is published "
                                       "weekly; history sees each yield up to 8 days early")
def test_a1_rba_2y_is_never_available_before_the_rba_publishes_it():
    src = V.SOURCES["rba_2y"]
    if src.release_calendar is not None:                       # a weekly release calendar is a fix
        return
    for p in (date(2015, 6, 1) + timedelta(days=k) for k in range(5)):      # Monday to Friday
        rel = p + timedelta(days=src.release_lag_days)
        assert rel >= _rba_publication(p), f"{p:%a %d %b}: used from {rel}, published {_rba_publication(p)}"


def test_a1_control_the_other_2y_sources_publish_by_the_next_day():
    """MoF: "released at 9:30 a.m. on the next business day" (Tokyo, before the New York close of the observation day
    itself); BoE: "by noon on the following business day" (London). A next-day lag is right for both."""
    for sid in ("mof_jgb_2y", "mof_jgb_2y_hist", "boe_glc_2y"):
        assert V.SOURCES[sid].release_lag_days >= 1


@pytest.mark.xfail(strict=True, reason="A4: current_account:CO/TH is served from today's revised IMF values for a "
                                       "hypothesis declared on first releases; nothing in the served entry says so")
def test_a4_a_latest_only_current_account_says_it_is_not_a_first_release():
    """The declared data (batch_02 ``current_account``) is the first release, and B2-F53 trades 1-4 quarter changes
    with thresholds of 0 to 1 point of GDP. The other eight economies are served from OECD vintages (as issued). CO
    and TH come from latest-only IMF files. The served entry should carry that, or the reference stay unserved for a
    first-release key, so that the screen can exclude or flag it."""
    for cc in ("TH", "CO"):
        e = SC.panel_name(f"current_account:{cc}")
        assert e["kind"] == "unserved" or "latest" in json.dumps(e).lower(), e
