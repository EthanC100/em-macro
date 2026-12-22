"""Chat 04's review of chat 03's COT sources (1b2e2214 on claude/m03-data-fills: cftc_disagg / cftc_tff series_map,
ice_cot, _cot_answer). Findings in docs/manhattan/COT_SOURCES_REVIEW.md.

Strict xfails: when chat 03 fixes a finding the test passes and the strict mark fails the run, so the fix must remove
the mark. The module skips where the COT sources are absent (this branch)."""
from __future__ import annotations

from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

V = pytest.importorskip("manhattan.ops.vintages")
if "ice_cot" not in V.SOURCES:
    pytest.skip("chat 03's COT sources are not on this branch", allow_module_level=True)
from manhattan.ops import source_catalogue as S  # noqa: E402

HEAD = ("Market_and_Exchange_Names,As_of_Date_Form_MM/DD/YYYY,FutOnly_or_Combined,Open_Interest_All,"
        "M_Money_Positions_Long_All,M_Money_Positions_Short_All,Prod_Merc_Positions_Long_All,"
        "Prod_Merc_Positions_Short_All\n")
BRENT = "ICE Brent Crude Futures - ICE Futures Europe"


def test_unit_and_sign_follow_02s_columns():
    """(long - short) / open interest, futures-only rows; the combined row is ignored."""
    raw = (HEAD + f"{BRENT},03/22/2016,FutOnly,1000,300,100,200,500\n{BRENT},03/22/2016,Combined,2000,1,1,1,1\n")
    rows = sorted(V.parse_vintage(V.SOURCES["ice_cot"], raw.encode()))
    assert rows == [("cot_disagg:mm:B", date(2016, 3, 22), 0.2, None),
                    ("cot_disagg:pm:B", date(2016, 3, 22), -0.3, None)]
    assert S.panel_name("cot_disagg:mm:CO")["name"] == "cot_disagg:mm:B"
    assert S.panel_name("cot_disagg:mm:B")["sources"] == ["ice_cot"]
    assert S.panel_name("cot_tff:FX_USDJPY")["name"] == "cot_tff:JPY"


@pytest.mark.xfail(strict=True, reason="D1: ice_cot is known Tuesday + 6 days; in weeks whose Friday and Monday are "
                                       "both UK bank holidays (Easter, a Friday Christmas) that is a holiday Monday, "
                                       "before ICE's next publication day")
@pytest.mark.parametrize("tuesday", [date(2016, 3, 22), date(2019, 4, 16), date(2015, 12, 22), date(2020, 12, 22)])
def test_d1_ice_cot_is_never_known_before_the_next_london_business_day(tuesday):
    src = V.SOURCES["ice_cot"]
    known = tuesday + timedelta(days=V.lag_days(src, tuesday))
    # Good Friday + Easter Monday, or 25 December (Friday) + 28 December (Monday, Boxing Day substitute): ICE's
    # Friday 18:30 London publication cannot come before the Tuesday after.
    first_possible = datetime.combine(tuesday + timedelta(days=7), datetime.min.time().replace(hour=18, minute=30),
                                      tzinfo=ZoneInfo("Europe/London"))
    assert datetime.combine(known, src.release_time, tzinfo=ZoneInfo(src.release_tz)) >= first_possible


@pytest.mark.parametrize("ccy", ["JPY", "CHF", "CAD", "EUR", "GBP", "AUD", "NZD"])
def test_d2_withdrawn_cot_tff_has_the_panels_sign(ccy):
    """D2 withdrawn (master, 22 December 2026): vendor_panel inverts USD-based quotes (``last / px - 1``), so every
    fx_spot instrument is long the non-USD currency, the same as a CME futures long. ``sign_vs_panel`` is +1 for all
    seven (field added by chat 03 with the fix commits; this test fails until then on 1b2e2214)."""
    assert S.panel_name(f"cot_tff:{ccy}").get("sign_vs_panel") == 1


@pytest.mark.xfail(strict=True, reason="D3: an ICE file without the mapped Brent market parses to no rows, silently")
def test_d3_an_ice_file_without_the_mapped_market_is_refused():
    raw = HEAD + "ICE Brent Crude - ICE Futures Europe,03/22/2016,FutOnly,1000,300,100,200,500\n"
    with pytest.raises(V.VintageError):
        V.parse_vintage(V.SOURCES["ice_cot"], raw.encode())
