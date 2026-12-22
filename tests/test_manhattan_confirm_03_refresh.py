"""Chat 04's confirm of chat 03's pushes 3f3cb58 (H1b), d5ee778 (Z4) and 3ba3a6f (AU history, panel-root and fx_pair
mapping) on claude/m03-data-fills. Findings in docs/manhattan/CONFIRM_03_LEFTOVERS.md.

K5 is a strict xfail on chat 02's converter (claude/m02-families @ 94eb0f7): when fixed, the test passes and the
strict mark fails the run, so the fix must remove the mark. It skips where the converter is absent (this branch)."""
from __future__ import annotations

import pytest

HB = pytest.importorskip("manhattan.families.hte_bundles")
if not hasattr(HB, "feature_name"):
    pytest.skip("chat 02's converter is not on this branch", allow_module_level=True)

# chat 03's typing of an H.10 characteristic reference since 6f09419 (panel_name at 3ba3a6f)
TYPED = {"ref": "h10_logfx:coskew252:EUR", "key": "h10_logfx", "kind": "panel", "domain": "fx", "root": "FX_EURUSD",
         "view": "cum", "characteristic": "coskew252", "function": "coskewness with the H.10 basket over 252 rows"}


@pytest.mark.xfail(strict=True, reason="K5: with chat 03's typed refs, a characteristic ref reads as the plain cum "
                                       "view, so a refreshed snapshot would drop the characteristic")
def test_k5_a_typed_characteristic_ref_is_never_read_as_the_plain_cum_view():
    """A ref that carries a ``characteristic`` must go to the characteristic templates (fam_xs/fam_own), never to a
    ``feat:cum`` series: ranking on the cum view ranks on the spot level, not on coskewness or w52."""
    assert HB.feature_name(TYPED) is None
