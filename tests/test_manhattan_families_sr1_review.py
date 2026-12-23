"""Chat 04's review of chat 02's served-subset rule SR/1 (claude/m02-families @ 8d790f2,
``manhattan/families/hte_bundles.py``). See docs/manhattan/SR1_REVIEW.md.

W1 was a strict xfail on 8d790f2; chat 02 fixed it (sr1_universes skips a kept set the hypothesis already
declares, and convert refuses duplicate HTE specs), so the mark is removed. SR/1 is on by default since 02-D19, so
the ``served_subset`` flag is gone. Both skip on branches without SR/1."""
from __future__ import annotations

import collections
import copy

import pytest

HB = pytest.importorskip("manhattan.families.hte_bundles")
if not hasattr(HB, "_sr1_subset"):
    pytest.skip("SR/1 (chat 02) is not on this branch", allow_module_level=True)
from manhattan.families import catalogue as C  # noqa: E402
from manhattan.families import census as N  # noqa: E402


def _dupes(man):
    by = collections.defaultdict(list)
    for r in man["rows"]:
        if r["converted"]:
            by[r["hte_spec"]].append((r["key"], r["universe"], bool(r.get("restricted"))))
    return {k: v for k, v in by.items() if len(v) > 1}


def test_w1_control_no_duplicate_hte_spec_in_todays_catalogue():
    """Today, SR/1 adds no HTE spec that another converted row already has, before or after the re-export."""
    for lay in (HB.EXPORT_2026_11_LAYOUT, HB.POST_REEXPORT_LAYOUT):
        _, man = HB.convert(layout=lay, root_map=HB.DRAFT_NORGATE_ROOTS)
        assert any(r.get("restricted") for r in man["rows"])
        assert _dupes(man) == {}


def test_w1_a_restricted_universe_never_duplicates_an_existing_one(monkeypatch):
    """U_DMXUS3 without JB is [RX, G], the instruments of U_RXG2. If B1-F16's hypothesis also listed U_RXG2 (as
    an alt universe), SR/1 would convert both, with the same HTE spec under two universe identities: one strategy
    counted twice in P_h and in the screen. The rule should refuse the restriction (or reuse the existing
    universe) when the kept set is already a universe of that hypothesis."""
    doc = copy.deepcopy(N.merged(C.load(HB.LATEST)))
    f = next(f for f in doc["families"] if f["key"] == "B1-F16")
    assert set(doc["universes"]["U_RXG2"]["instruments"]) == {"RX", "G"}
    f["hypotheses"][0]["alt_universes"] = ["U_RXG2"]
    monkeypatch.setattr(C, "load", lambda path: doc)
    _, man = HB.convert(layout=HB.POST_REEXPORT_LAYOUT, root_map=HB.DRAFT_NORGATE_ROOTS, keys={"B1-F16"},
                        include_inherited=False)
    assert _dupes(man) == {}
