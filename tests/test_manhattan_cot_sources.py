"""A2 (chat 04's review; master, 22 December 2026): the COT sources write chat 02's cot_disagg and cot_tff names, as
net position / open interest. Synthetic rows only, in CFTC's historical-file layout, CFTC's public reporting API
layout (lower case, producer/merchant without "_all") and ICE Futures Europe's COT CSV layout."""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pytest

from manhattan.ops import source_catalogue as SC
from manhattan.ops import vintages as V

REFS = json.loads((Path(__file__).resolve().parents[1] / "tests/data/chat02_refs_601d746.json").read_text())["refs"]


def test_cftc_disaggregated_file_layout_gives_mm_and_pm_nets():
    raw = ("Market_and_Exchange_Names,Report_Date_as_YYYY-MM-DD,CFTC_Contract_Market_Code,Open_Interest_All,"
           "Prod_Merc_Positions_Long_All,Prod_Merc_Positions_Short_All,M_Money_Positions_Long_All,"
           "M_Money_Positions_Short_All\n"
           "WTI-PHYSICAL - NYMEX,2019-12-31,067651,1000,100,400,300,50\n"
           "BRENT LAST DAY - NYMEX,2019-12-31,06765T,1000,1,2,3,4\n"           # NYMEX financial Brent: not mapped
           "GOLD - COMEX,2019-12-31,088691,0,1,2,3,4\n").encode()              # no open interest: nothing
    rows = sorted(V.parse_vintage(V.SOURCES["cftc_disagg"], raw))
    assert rows == [("cot_disagg:mm:CL", date(2019, 12, 31), 0.25, None),
                    ("cot_disagg:pm:CL", date(2019, 12, 31), -0.3, None)]


def test_cftc_public_reporting_api_layout():
    raw = ("report_date_as_yyyy_mm_dd,cftc_contract_market_code,open_interest_all,prod_merc_positions_long,"
           "prod_merc_positions_short,m_money_positions_long_all,m_money_positions_short_all\n"
           "2019-12-31T00:00:00.000,002602,2000,500,100,0,1000\n").encode()
    rows = dict(((n, p), v) for n, p, v, _ in V.parse_vintage(V.SOURCES["cftc_disagg"], raw))
    assert rows == {("cot_disagg:mm:ZC", date(2019, 12, 31)): -0.5, ("cot_disagg:pm:ZC", date(2019, 12, 31)): 0.2}
    tff = ("report_date_as_yyyy_mm_dd,cftc_contract_market_code,open_interest_all,lev_money_positions_long,"
           "lev_money_positions_short\n2019-12-31T00:00:00.000,097741,400,300,100\n").encode()
    assert V.parse_vintage(V.SOURCES["cftc_tff"], tff) == [("cot_tff:JPY", date(2019, 12, 31), 0.5, None)]
    with pytest.raises(V.VintageError):
        V.parse_vintage(V.SOURCES["cftc_tff"], b"a,b\n1,2\n")


def test_ice_brent_futures_only_rows_and_its_declared_lag():
    hdr = ("Market_and_Exchange_Names,As_of_Date_In_Form_YYMMDD,As_of_Date_Form_MM/DD/YYYY,CFTC_Contract_Market_Code,"
           "Open_Interest_All,Prod_Merc_Positions_Long_All,Prod_Merc_Positions_Short_All,M_Money_Positions_Long_All,"
           "M_Money_Positions_Short_All,FutOnly_or_Combined\n")
    raw = (hdr + "ICE Brent Crude Futures - ICE Futures Europe,191231,12/31/2019,,1000,200,600,400,100,FutOnly\n"
           "ICE Brent Crude Futures and Options - ICE Futures Europe,191231,12/31/2019,,9,1,1,1,1,Combined\n"
           "ICE Gasoil Futures - ICE Futures Europe,191231,12/31/2019,,1000,1,1,1,1,FutOnly\n").encode()
    src = V.SOURCES["ice_cot"]
    rows = dict(((n, p), v) for n, p, v, _ in V.parse_vintage(src, raw))
    assert rows == {("cot_disagg:mm:B", date(2019, 12, 31)): 0.3, ("cot_disagg:pm:B", date(2019, 12, 31)): -0.4}
    # Tuesday positions, published Friday 18:30 London: declared known the next Tuesday, 18:00 New York (D1)
    assert V.lag_days(src, date(2019, 12, 31)) == 7 and "2011" in src.reference
    with pytest.raises(V.VintageError, match="mapped market"):              # D3: never a silent empty capture
        V.parse_vintage(src, (hdr + "ICE Gasoil Futures - ICE Futures Europe,191231,12/31/2019,,1,1,1,1,1,FutOnly\n")
                        .encode())
    assert V.ice_market("ICE  Brent Crude Futures -  ICE Futures Europe") == "B"
    assert V.ice_market("ICE Brent Crude Futures and Options - ICE Futures Europe") is None


def test_every_cot_reference_is_a_written_series_or_not_captured():
    names = {n for s in V.SOURCES.values() for _, n in s.series_map}
    for r in (x for x in REFS if x.startswith(("cot_disagg:", "cot_tff:"))):
        a = SC.panel_name(r)
        if a["kind"] == "series":
            assert a["name"] in names, r                                 # a source writes exactly this name
        else:
            assert a["reason"] in ("not_captured", "not_published"), r
    co, b = SC.panel_name("cot_disagg:mm:CO"), SC.panel_name("cot_disagg:mm:B")
    assert co["name"] == b["name"] == "cot_disagg:mm:B" and b["sources"] == ["ice_cot"]   # ICE Brent, not NYMEX
    assert SC.panel_name("cot_tff:FX_USDJPY")["name"] == "cot_tff:JPY"
    assert SC.panel_name("cot_tff:FX_AUDUSD")["name"] == "cot_tff:AUD"
    for r in ("cot_tff:SEK", "cot_tff:FX_USDNOK"):          # structural (master's 02-D26)
        assert SC.panel_name(r)["reason"] == "not_published"
    assert SC.panel_name("industrial_production:TH")["reason"] == "no_pit_source"     # 02-D27


def test_p1_a_week_absent_from_the_first_capture_is_known_when_first_seen(tmp_path):
    """Chat 04's P1 (FORWARD_CAPTURE_REVIEW.md; master, 23 December 2026): monitoring starts on 2 May 2016 with a file
    that lacks the 29 March 2016 week; the capture of 1 June 2016 first holds it. Its availability is 1 June (the
    session that saw it), not 6 April (its declared release): never back-dated to before it was seen."""
    import subprocess
    from datetime import datetime, timezone

    from manhattan.ops import store as ST
    remote = tmp_path / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remote)], check=True)
    led = ST.Store(workdir=tmp_path / "w", remote=str(remote), run_id="t", commit="c" * 40).open()
    hdr = ("Market_and_Exchange_Names,As_of_Date_In_Form_YYMMDD,As_of_Date_Form_MM/DD/YYYY,CFTC_Contract_Market_Code,"
           "Open_Interest_All,Prod_Merc_Positions_Long_All,Prod_Merc_Positions_Short_All,M_Money_Positions_Long_All,"
           "M_Money_Positions_Short_All,FutOnly_or_Combined\n")
    week = lambda d: f"ICE Brent Crude Futures - ICE Futures Europe,{d:%y%m%d},{d:%m/%d/%Y},,1000,200,600,400,100,FutOnly\n"  # noqa: E731,E501
    src = V.SOURCES["ice_cot"]
    for raw, at in (((hdr + week(date(2016, 3, 22))).encode(), datetime(2016, 5, 2, 12, 0, tzinfo=timezone.utc)),
                    ((hdr + week(date(2016, 3, 22)) + week(date(2016, 3, 29))).encode(),
                     datetime(2016, 6, 1, 12, 0, tzinfo=timezone.utc))):
        it, files = V.capture_vintage_intent(src, raw, at)
        led.write([it], "capture", files)
    vs = V.vintages(led, {src.id: src})
    (a22, _, r22), = vs.versions[("cot_disagg:mm:B", date(2016, 3, 22))]
    (a29, _, r29), = vs.versions[("cot_disagg:mm:B", date(2016, 3, 29))]
    assert a22 == date(2016, 3, 30) and r22                  # held by the first capture: backfill, its own release
    assert a29 == date(2016, 6, 1) and r29                   # absent then: known when first seen, not 6 April
    assert ("cot_disagg:mm:B", date(2016, 3, 29)) in vs.late
