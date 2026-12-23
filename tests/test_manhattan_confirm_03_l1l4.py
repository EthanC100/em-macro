"""Chat 04's confirm of chat 03's f6e06f0c .. 0b7d10e0 (H2b, L1-L4). Findings in docs/manhattan/BLOCKER_LEDGER_REVIEW.md
(section "Confirm").

M1 is a strict xfail: when fixed the test passes and the strict mark fails the run, so the fix must remove the mark.
The module skips where the code is absent (this branch)."""
from __future__ import annotations

from datetime import date, timedelta

import pytest

V = pytest.importorskip("manhattan.ops.vintages")
pytest.importorskip("manhattan.ops.source_catalogue")          # registers the catalogue's sources
if "imf_il_reserves" not in V.SOURCES:
    pytest.skip("chat 03's IMF reserves source is not on this branch", allow_module_level=True)

# Live check, 23 December 2026 (api.imf.org IMF.STA:IL, <ISO3>.TRGMV_REVS.USD.M): the newest month per economy.
NEWEST_ON_2026_12_23 = {"BR": (2026, 11), "CL": (2026, 9), "CO": (2026, 1), "ID": (2026, 10), "IN": (2026, 10),
                        "KR": (2026, 9), "MX": (2026, 11), "PE": (2026, 1), "PH": (2026, 10), "TH": (2026, 11),
                        "TW": (2026, 9)}


def _src_of(name):
    return next(s for s in V.SOURCES.values() if name in [n for _, n in s.series_map])


_M1 = pytest.mark.xfail(strict=True, reason="M1: one 2-month lag for all eleven economies; CO and PE were 11 months "
                                            "behind on 23 December 2026, so February-September 2026 read as known")


@pytest.mark.parametrize("cc", [pytest.param(c, marks=_M1) if c in ("CO", "PE") else c
                                for c in sorted(NEWEST_ON_2026_12_23)])
def test_m1_no_reserves_month_is_known_before_the_imf_publishes_it(cc):
    """The first month NOT yet published on 23 December 2026 must not be declared known by that day."""
    y, m = NEWEST_ON_2026_12_23[cc]
    nxt = date(y + m // 12, m % 12 + 1, 1)
    src = _src_of(f"fx_reserves:{cc}")
    assert nxt + timedelta(days=V.lag_days(src, nxt)) > date(2026, 12, 23)
