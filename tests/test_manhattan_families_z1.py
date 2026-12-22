"""Chat 04's consistency audit Z1 (claude/m04-hb-model @ 3b9568b, tests/test_manhattan_consistency_02_03.py),
brought in without its strict xfail: chat 02's converter refuses latest-only refs for first-release hypotheses
(hte_bundles.latest_only; chat 03 marks current_account CO/TH latest-only). Z2 is chat 03's and stays there."""
from __future__ import annotations

import pytest


def test_z1_no_first_release_hypothesis_reads_a_latest_only_series():
    HB = pytest.importorskip("manhattan.families.hte_bundles")
    if not hasattr(HB, "DRAFT_NORGATE_ROOTS"):
        pytest.skip("chat 02's converter is not on this branch")
    _, man = HB.convert(layout=HB.POST_REEXPORT_LAYOUT, root_map=HB.DRAFT_NORGATE_ROOTS, keys={"B2-F53"})
    read = set(man.get("declared_names") or [])
    assert not read & {"current_account:CO", "current_account:TH"}, sorted(read)
