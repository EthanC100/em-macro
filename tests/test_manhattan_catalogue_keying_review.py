"""Chat 04's review of chat 03's per-namespace keying (0a80e01 on claude/m03-data-fills: ``keying``, ``ROOT_ALIASES``).
Findings in docs/manhattan/FREEZE_NIGHT_REVIEW.md (section "CO -> B").

A1 was found at 0a80e01 and fixed at aa0405cc (the alias now rewrites the last sub-key before the answer is built), so
these are plain regression tests. The module skips where the keying code is absent (this branch)."""
from __future__ import annotations

import pytest

S = pytest.importorskip("manhattan.ops.source_catalogue")
if not hasattr(S, "ROOT_ALIASES"):
    pytest.skip("chat 03's per-namespace keying is not on this branch", allow_module_level=True)


def test_entity_keyed_co_stays_colombia_and_instrument_keyed_panel_root_maps_to_b():
    """What 0a80e01 gets right: the alias is gated on keying."""
    assert S.keying("current_account") == "entity" and S.keying("cot_disagg") == "instrument"
    ca = S.panel_name("current_account:CO")
    assert "root_alias" not in ca and ca.get("root") != "B"
    p = S.panel_name("norgate_cumret:downbeta:CO")
    assert p["kind"] == "panel" and p["root"] == "B" and p["root_alias"] == "CO"


def test_a1_co_and_b_series_refs_resolve_to_one_served_name():
    """chat02_refs_601d746 declares both cot_disagg:mm:CO and cot_disagg:mm:B (and :pm:). Both are ICE Brent in an
    instrument-keyed namespace, so they must resolve to the same served series, or a capture writes one and the
    other family reads an empty series."""
    for pos in ("mm", "pm"):
        co, b = S.panel_name(f"cot_disagg:{pos}:CO"), S.panel_name(f"cot_disagg:{pos}:B")
        assert co["kind"] == b["kind"] == "series"
        assert co["name"] == b["name"]


def test_a1_co_event_ref_filters_on_the_reference_root():
    co, b = S.panel_name("cme_margin_changes:CO"), S.panel_name("cme_margin_changes:B")
    assert co["kind"] == b["kind"] == "event"
    assert co["name"] == b["name"]
