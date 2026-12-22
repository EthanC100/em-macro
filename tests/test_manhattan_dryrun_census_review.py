"""Chat 04's end-to-end dry run of chat 02's census (claude/m02-families @ 0f1dd49) through chat 01's synthetic
million screen (claude/m01-sim-recovery @ 8f9c602e). Report: docs/manhattan/DRYRUN_CENSUS_REVIEW.md.

The first test checks the recorded run (synthetic; structure only). The second runs where chat 02's converter is and
is a strict xfail at 0f1dd49: when fixed it passes and the strict mark fails the run, so the fix removes the mark."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

D = Path(__file__).resolve().parents[1] / "results" / "manhattan_sim" / "v2" / "m04" / "dryrun_census"


def test_d1_the_screen_input_is_the_census_minus_the_declared_exclusions():
    """W3: every executable the screen sees is counted, and the census counts B7-F270 (02-D24) which the screen
    does not see. The run's own robustness pass computed exactly the screen input."""
    s = json.loads((D / "structure.json").read_text(encoding="utf-8"))
    run = json.loads((D / "dryrun.json").read_text(encoding="utf-8"))
    tot, scr = s["census_totals"], s["screen_input"]
    excluded = tot["executables"] - scr["executables"]
    assert set(s["not_screened"]) == {"B7-F270"} and excluded == 6912
    assert tot["families"] - scr["families"] == 1
    assert run["full"]["robustness"]["executables_computed"] == scr["executables"]
    assert all(r["executables"] == scr["executables"] for r in run["reps"])


@pytest.mark.xfail(strict=True, reason="D1: B7-F270 is kept out of the HTE input only because 'seas' is unserved; "
                                       "02-D24's long-history exclusion is not in the converter")
def test_d1_b7_f270_is_excluded_by_its_decision_not_by_accident():
    HB = pytest.importorskip("manhattan.families.hte_bundles")
    if not hasattr(HB, "DRAFT_NORGATE_ROOTS"):
        pytest.skip("chat 02's converter is not on this branch")
    _, man = HB.convert(layout=HB.POST_REEXPORT_LAYOUT, root_map=HB.DRAFT_NORGATE_ROOTS, keys={"B7-F270"})
    rows = [r for r in man["rows"] if r["key"] == "B7-F270"]
    assert rows and all(not r["converted"] and "02-D24" in r["reason"] for r in rows), [r["reason"] for r in rows]
