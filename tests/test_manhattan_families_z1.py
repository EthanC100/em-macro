"""Chat 04's consistency audit Z1 (claude/m04-hb-model @ 3b9568b, tests/test_manhattan_consistency_02_03.py),
brought in without its strict xfail: chat 02's converter refuses latest-only refs for first-release hypotheses
(hte_bundles.latest_only). Updated 2026-12-23 for the master's L1: TH is served with an exempted vintage flag. Z2 is chat 03's and stays there."""
from __future__ import annotations

import pytest


def test_z1_no_first_release_hypothesis_reads_a_latest_only_series():
    HB = pytest.importorskip("manhattan.families.hte_bundles")
    if not hasattr(HB, "DRAFT_NORGATE_ROOTS"):
        pytest.skip("chat 02's converter is not on this branch")
    _, man = HB.convert(layout=HB.POST_REEXPORT_LAYOUT, root_map=HB.DRAFT_NORGATE_ROOTS, keys={"B2-F53"})
    read = set(man.get("declared_names") or [])
    # current_account:CO is unserved (no_pit_source); TH is served from BOT first releases with a vintage flag the
    # master exempted (L1, 2026-12-23). No ref the guard refuses is read; CO never is.
    assert "current_account:CO" not in read, sorted(read)
    refused = {r for r, x in HB.SERVED.items() if HB.latest_only(r)}
    names = {(HB.SERVED[r].get("name") or r) for r in refused}
    assert not read & names, sorted(read & names)
    th = HB.SERVED.get("current_account:TH") or {}
    if th.get("kind") != "unserved":
        assert HB.vintage_exempt("current_account:TH")
