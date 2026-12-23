"""Chat 04's confirm of chat 03's b80f500c .. 53a97361 (H1 full H.10 partner set, H2 ECB pace per month). Findings in
docs/manhattan/CONFIRM_03_FEBB.md (section b80f500c).

H2b is a strict xfail: when fixed the test passes and the strict mark fails the run, so the fix must remove the mark.
The module skips where the code is absent (this branch)."""
from __future__ import annotations

from datetime import date

import pytest

V = pytest.importorskip("manhattan.ops.vintages")
if not hasattr(V, "EER_PARTNERS") or "CN" not in V.EER_PARTNERS:
    pytest.skip("chat 03's full H.10 partner set is not on this branch", allow_module_level=True)
from manhattan.ops import calendar_adapters as CA  # noqa: E402


def test_h1_the_partner_set_is_the_h10_areas_and_the_us():
    assert {"CN", "DK", "HK", "TW", "SG", "MY", "TH"} <= set(V.EER_PARTNERS) and "US" in V.EER_PARTNERS


@pytest.mark.xfail(strict=True, reason="H2b: a month's pace_bn is the latest decision's, but the event keeps the "
                                       "known day of the first covering decision, so the 80 bn pace of April 2016 "
                                       "reads as known from 22 January 2015")
def test_h2b_a_pace_is_never_known_before_the_decision_that_set_it():
    """Each event carries one known day. An attribute set by a later decision (``pace_decision``) must not be visible
    before that decision: store a new version of the month on each pace decision, or keep the pace known at the
    first decision."""
    for e in CA.ecb_purchase_events():
        a = e[4]
        if a.get("pace_decision"):
            assert date.fromisoformat(a["pace_decision"]) <= e[3], (e[1], e[3], a["pace_decision"])
