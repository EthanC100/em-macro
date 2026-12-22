"""Chat 04's converter<->source consistency audit: chat 02's converted templates (claude/m02-families @ 51c856d)
against chat 03's sources (claude/m03-data-fills @ 71cc9d0). Findings in docs/manhattan/CONSISTENCY_AUDIT_02_03.md.

Z1 runs where chat 02's converter is (it skips elsewhere); Z2 runs where chat 03's unscheduled-move derivation is.
Both are strict xfails at those commits: when one is fixed, its test passes and the strict mark fails the run, so
the fix must remove the mark. Synthetic data only."""
from __future__ import annotations

import subprocess
from datetime import date, datetime, timezone

import pytest


@pytest.mark.xfail(strict=True, reason="Z1: chat 02's converter still reads current_account:CO/TH for B2-F53, a "
                                       "first-release key; chat 03 marks both latest-only at 71cc9d0")
def test_z1_no_first_release_hypothesis_reads_a_latest_only_series():
    HB = pytest.importorskip("manhattan.families.hte_bundles")
    if not hasattr(HB, "DRAFT_NORGATE_ROOTS"):
        pytest.skip("chat 02's converter is not on this branch")
    _, man = HB.convert(layout=HB.POST_REEXPORT_LAYOUT, root_map=HB.DRAFT_NORGATE_ROOTS, keys={"B2-F53"})
    read = set(man.get("declared_names") or [])
    assert not read & {"current_account:CO", "current_account:TH"}, sorted(read)


@pytest.mark.xfail(strict=True, reason="Z2: no cb_decisions meeting calendar exists for the Fed (FOMC dates are "
                                       "us_release_calendar/fomc), so every scheduled FOMC decision is flagged an "
                                       "unscheduled move")
def test_z2_a_scheduled_fomc_decision_is_not_an_unscheduled_move(tmp_path):
    V = pytest.importorskip("manhattan.ops.vintages")
    if not hasattr(V, "with_unscheduled"):
        pytest.skip("chat 03's unscheduled-move derivation is not on this branch")
    import manhattan.ops.source_catalogue  # noqa: F401  (registers the event sources)
    from manhattan.ops import store as ST
    remote = tmp_path / "r.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remote)], check=True)
    led = ST.Store(workdir=tmp_path / "w", remote=str(remote), run_id="t", commit="c" * 40).open()
    cb, cal = V.EVENT_SOURCES["cb_decisions"], V.EVENT_SOURCES["us_release_calendar"]
    at = datetime(2019, 1, 2, tzinfo=timezone.utc)
    # what the adapters capture: the FOMC calendar as us_release_calendar/fomc (ops.calendar_adapters.fomc_events,
    # scheduled meetings known a year ahead), and the decision in cb_decisions (filtered as @bank=fed by chat 02 and
    # as @country=US for cb_policy_rate)
    fomc = V.synthetic_events([("fomc", "fomc-2019-07-31", date(2019, 7, 31), date(2018, 12, 1),
                                {"kind": "scheduled"})])
    dec = V.synthetic_events([("policy_rate", "fed-2019-07-31", date(2019, 7, 31), date(2019, 7, 31),
                               {"bank": "fed", "country": "US", "rate": 2.25})])
    for src, raw in ((cal, fomc), (cb, dec)):
        it, files = V.capture_event_intent(src, raw, at)
        led.write([it], "capture", files)
    tab = V.with_unscheduled(V.event_table(led, {cb.id: cb, cal.id: cal}))
    moves = tab.as_of(date(2019, 12, 31), "move", "unscheduled_cb_moves")
    assert [e.event_id for e in moves] == [], "a scheduled FOMC decision was flagged unscheduled"
