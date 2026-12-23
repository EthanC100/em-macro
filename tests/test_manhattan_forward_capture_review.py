"""Chat 04's review of chat 03's forward capture (2de80919: ops.forward_capture, the replay in ops.vintages.vintages).
Findings in docs/manhattan/FORWARD_CAPTURE_REVIEW.md.

P1 is a strict xfail: when fixed the test passes and the strict mark fails the run, so the fix must remove the mark.
The module skips where the code is absent (this branch)."""
from __future__ import annotations

import subprocess
from datetime import date, datetime, timezone

import pytest

V = pytest.importorskip("manhattan.ops.vintages")
if "ice_cot" not in V.SOURCES:
    pytest.skip("chat 03's ICE COT source is not on this branch", allow_module_level=True)
from manhattan.ops import store as ST  # noqa: E402

HEAD = ("Market_and_Exchange_Names,As_of_Date_Form_MM/DD/YYYY,FutOnly_or_Combined,Open_Interest_All,"
        "M_Money_Positions_Long_All,M_Money_Positions_Short_All,Prod_Merc_Positions_Long_All,"
        "Prod_Merc_Positions_Short_All\n")
BRENT = "ICE Brent Crude Futures - ICE Futures Europe"


def _row(d):
    return f"{BRENT},{d},FutOnly,1000,300,100,200,500\n"


@pytest.fixture
def ledger(tmp_path):
    remote = tmp_path / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remote)], check=True)
    return ST.Store(workdir=tmp_path / "w", remote=str(remote), run_id="t", commit="c" * 40).open()


@pytest.mark.xfail(strict=True, reason="P1: a row absent from the source's first capture and first seen later is "
                                       "stamped with its declared release when that falls before the first capture")
def test_p1_a_row_first_seen_later_is_never_available_before_it_was_seen(ledger):
    """The first capture (30 April 2016) holds the week of 22 March only; the week of 29 March first appears on 1 June.
    Its declared release (Tuesday + 7 days: 5 April) is before the first capture, so the replay's reconstructed branch
    stamps it 5 April, although the 30 April capture shows it was not available then. A row missing from an earlier
    capture of the same source can be available no earlier than the capture that first holds it."""
    src = V.SOURCES["ice_cot"]
    for when, body in ((datetime(2016, 4, 30, 23, tzinfo=timezone.utc), HEAD + _row("03/22/2016")),
                       (datetime(2016, 6, 1, 23, tzinfo=timezone.utc), HEAD + _row("03/22/2016") + _row("03/29/2016"))):
        it, files = V.capture_vintage_intent(src, body.encode(), when)
        ledger.write([it], "capture", files)
    vs = V.vintages(ledger, {"ice_cot": src})
    (avail, _, _), = vs.versions[("cot_disagg:mm:B", date(2016, 3, 29))]
    assert avail >= date(2016, 6, 1)
