"""Chat 04's review of chat 02's batch 8 (claude/m02-families @ 94eb0f7, B8-F290..F297, R1-R7). Findings in
docs/manhattan/BATCH_08_REVIEW.md.

Brought into chat 02's branch with B8-1, B8-2 and B8-7 fixed (master accepted all three) and their strict xfails
removed. No data is read."""
from __future__ import annotations

import re
from pathlib import Path

import pytest

HB = pytest.importorskip("manhattan.families.hte_bundles")
if not hasattr(HB, "served_key"):
    pytest.skip("chat 02's batch 8 converter is not on this branch", allow_module_level=True)
from manhattan.families import distinct as D  # noqa: E402

TREND_MIN = D.TREND_MIN_LOOKBACK


def test_b8_1_short_term_reversal_stays_below_the_trend_horizon():
    """The ``level`` transform of fam_xs is the mean of the characteristic over the last ``lookback`` rows, so ret5
    with lookback L ranks on (approximately) the (5 + L - 1)-row return. CF/1's trend class starts at 21 rows."""
    b, _ = HB.convert(layout=HB.POST_REEXPORT_LAYOUT, root_map=HB.DRAFT_NORGATE_ROOTS, keys={"B8-F293"})
    assert b
    for bd in b:
        g = bd.spec["grid"]
        horizon = max(w + L - 1 for w in g["window"] for L in g["lookback"])
        assert horizon < TREND_MIN, f"effective horizon {horizon} rows"


def test_b8_2_no_card_cites_a_post_2019_result():
    text = (Path(HB.__file__).resolve().parent / "batch_08.yaml").read_text(encoding="utf-8")
    hits = re.findall(r"\((20[2-9]\d)[^)]*\)", text)
    assert not hits, hits


def test_b8_7_a_country_keyed_ref_is_never_rewritten_to_a_root():
    """``cb_policy_rate:US`` names the United States, not the T-bond whose label is US. Rewriting it to
    ``cb_policy_rate:ZB`` happens to be harmless today (that key is not served, so served_key falls back), but in a
    country-keyed namespace a label that is also a country code (US, CN, CO) must never be rewritten, and an
    instrument-keyed fallback must never land on a country's series (CN: Canada's bond label, China's code)."""
    assert HB.panel_ref("cb_policy_rate:US", "US") == "cb_policy_rate:US"
