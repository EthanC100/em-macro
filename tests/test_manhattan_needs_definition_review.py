"""Chat 04's review of chat 03's needs_definition coverage push (ba12bd18 on claude/m03-data-fills:
source_catalogue.LABEL_ROOTS, cumret_answer, rrr_changes, unscheduled_cb_moves). Findings in
docs/manhattan/NEEDS_DEFINITION_REVIEW.md.

Strict xfails: when chat 03 fixes a finding the test passes and the strict mark fails the run, so the fix must remove
the mark. The module skips where the code is absent (this branch)."""
from __future__ import annotations

import json

import pytest

S = pytest.importorskip("manhattan.ops.source_catalogue")
if not hasattr(S, "LABEL_ROOTS"):
    pytest.skip("chat 03's needs_definition coverage is not on this branch", allow_module_level=True)


def test_label_roots_reach_the_reviewed_contracts():
    """What ba12bd18 gets right: master's ten mappings, each to the draft instrument named."""
    want = {"G": "R", "LGO": "G", "CO": "B", "TY": "ZN", "RX": "FGBL", "DU": "FGBS", "XM": "XT", "LCC": "C",
            "LSU": "W", "CN": "CGB"}
    assert {k: S.LABEL_ROOTS[k] for k in want} == want
    assert S.panel_name("norgate_cumret:ret5:LGO")["root"] == "G"            # gasoil, by its label
    assert S.panel_name("norgate_cumret:basismom:CO")["root"] == "CO_M1M2"   # the spread whose leg is B


@pytest.mark.xfail(strict=True, reason="C1: 'G' is chat 02's gilt label and the draft root of ICE gasoil; the "
                                       "draft-root form of a gasoil ref (02's panel_ref) is read as the gilt")
def test_c1_no_label_is_also_another_instruments_root_unless_flagged():
    """In an instrument-keyed namespace chat 02 sends a ref either as a catalogue label (``...:LGO``) or in its
    draft-root form (``panel_ref``: ``...:G``, as for ``ust_ret_since_foreign_close:R`` today). ``panel_root`` reads
    every string through LABEL_ROOTS first, so ``...:G`` always resolves to the gilt (R). Either no label may equal
    another instrument's root, or such an answer must say it is ambiguous."""
    clash = sorted(r for r in S.LABEL_ROOTS.values() if S.LABEL_ROOTS.get(r, r) != r)
    for c in clash:
        assert "ambiguous" in S.panel_name(f"norgate_cumret:ret5:{c}"), c


@pytest.mark.xfail(strict=True, reason="C2: chat 02 declares rrr_changes as a series (the required reserve ratio, "
                                       "series_ts change with 0.25-1.0 point thresholds); 03 serves a +/-1 event")
def test_c2_rrr_changes_is_served_as_the_ratio_series_02_declares():
    p = S.panel_name("rrr_changes:BR")
    assert p["kind"] in ("series", "derived", "unserved"), p


@pytest.mark.xfail(strict=True, reason="C4: an answer on a root outside the subscription (ALI, JB) does not say "
                                       "so, though the coverage doc says the answers name them")
@pytest.mark.parametrize("ref", ["norgate_cumret:HG_minus_ALI", "norgate_cumret:TY_vs_world_mtd"])
def test_c4_an_answer_names_a_leg_outside_the_subscription(ref):
    assert "subscription" in json.dumps(S.panel_name(ref))
