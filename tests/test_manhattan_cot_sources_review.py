"""Chat 04's review of chat 03's COT sources (1b2e2214 on claude/m03-data-fills: cftc_disagg / cftc_tff series_map,
ice_cot, _cot_answer). Findings in docs/manhattan/COT_SOURCES_REVIEW.md.

Brought onto chat 03's branch with the fixes (master, 22 December 2026): the strict xfails are removed. D2's expected
signs are corrected by chat 03 (the panel owner): see that test's docstring. The module skips where the COT sources
are absent."""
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


@pytest.mark.parametrize("tuesday", [date(2016, 3, 22), date(2019, 4, 16), date(2015, 12, 22), date(2020, 12, 22)])
def test_d1_ice_cot_is_never_known_before_the_next_london_business_day(tuesday):
    src = V.SOURCES["ice_cot"]
    known = tuesday + timedelta(days=V.lag_days(src, tuesday))
    # Good Friday + Easter Monday, or 25 December (Friday) + 28 December (Monday, Boxing Day substitute): ICE's
    # Friday 18:30 London publication cannot come before the Tuesday after.
    first_possible = datetime.combine(tuesday + timedelta(days=7), datetime.min.time().replace(hour=18, minute=30),
                                      tzinfo=ZoneInfo("Europe/London"))
    assert datetime.combine(known, src.release_time, tzinfo=ZoneInfo(src.release_tz)) >= first_possible


@pytest.mark.parametrize("ccy,sign", [("JPY", 1), ("CHF", 1), ("CAD", 1), ("EUR", 1), ("GBP", 1), ("AUD", 1),
                                      ("NZD", 1)])
def test_d2_cot_tff_states_its_sign_against_the_panel_instrument(ccy, sign):
    """02's B1-F09 trades cot_tff:<ccy> on the panel's <ccy> instrument with a fixed fade sign, so the answer carries
    the sign relative to the panel root. Chat 04 expected -1 for the USD-based pairs (FX_USDJPY long the dollar), but
    the vendor panel's fx_spot domain returns the value of one unit of the non-USD currency for every pair: it inverts
    USD-based quotes (vendor_panel.spot_domain, ``last / px - 1``; tests/test_manhattan_hte_realdata.py "USDJPY: long
    JPY"). CME's FX futures are long the currency too, so the sign is +1 for all seven (chat 03, the panel owner)."""
    a = S.panel_name(f"cot_tff:{ccy}")
    assert a.get("sign_vs_panel") == sign and a["panel_root"].startswith("FX_")
    assert S.cot_sign_vs_panel(ccy, "FX_USD" + ccy) == S.cot_sign_vs_panel(ccy, "FX_" + ccy + "USD") == 1


def test_d3_an_ice_file_without_the_mapped_market_is_refused():
    raw = HEAD + "ICE Brent Crude - ICE Futures Europe,03/22/2016,FutOnly,1000,300,100,200,500\n"
    with pytest.raises(V.VintageError):
        V.parse_vintage(V.SOURCES["ice_cot"], raw.encode())
