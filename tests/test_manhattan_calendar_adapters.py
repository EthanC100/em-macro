"""Free official calendars (ops.calendar_adapters): FOMC dates, NHC as-issued Gulf landfalls and BIS policy-rate
changes as canonical events. Synthetic text in the layouts checked against the live files on 22 December 2026."""
from __future__ import annotations

from datetime import date

import pytest

from manhattan.ops import calendar_adapters as CA
from manhattan.ops import source_catalogue as SC  # noqa: F401  (registers the event sources)
from manhattan.ops import vintages as V


def _fomc_page(titles):
    return "<html><body>" + "".join(f'<div class="panel"><h5>{t}</h5><p>Statement</p></div>' for t in titles) + \
        "</body></html>"


def test_fomc_entries_become_us_release_calendar_events():
    page = _fomc_page(["January 9 Conference Call - 2008", "January 29-30 Meeting - 2008",
                       "April/May 30-1 Meeting - 2008", "October 4 (unscheduled) - 2008", "Minutes of 2007 - 2007"])
    ev = CA.fomc_events(page, 2008)
    assert [(e[2], e[4]["kind"]) for e in ev] == [(date(2008, 1, 9), "unscheduled"), (date(2008, 1, 30), "scheduled"),
                                                   (date(2008, 5, 1), "scheduled"), (date(2008, 10, 4), "unscheduled")]
    assert ev[1][3] == date(2008, 1, 1) and ev[0][3] == date(2008, 1, 9)    # scheduled: known from 1 January
    parsed = V.parse_events(V.EVENT_SOURCES["us_release_calendar"], CA.canonical(ev))
    assert {e.event_type for e in parsed} == {"fomc"} and len(parsed) == 4
    with pytest.raises(V.VintageError):
        CA.fomc_events("<html></html>", 2008)


def _advisory(num, when, lon, mph, headline, storm="Hurricane Zed"):
    return f"""<html><pre>
ZCZC MIATCPAT2 ALL
BULLETIN
{storm} Advisory Number {num}
NWS National Hurricane Center Miami FL       AL992019
{when}

...{headline}...


SUMMARY OF {when.split(' ')[0]} INFORMATION
----------------------------------------------
LOCATION...29.5N {lon}W
MAXIMUM SUSTAINED WINDS...{mph} MPH...150 KM/H
</pre></html>""".encode()


def test_the_first_reported_gulf_landfall_takes_the_category_before_the_report():
    advs = [_advisory("12", "400 AM CDT Sat Jul 13 2019", 91.8, 70, "ZED EXPECTED TO BE A HURRICANE WHEN IT MAKES "
                      "LANDFALL LATER TODAY"),
            _advisory("13", "1000 AM CDT Sat Jul 13 2019", 92.0, 100, "ZED BECOMES A HURRICANE"),
            _advisory("13A", "100 PM CDT Sat Jul 13 2019", 92.1, 70, "ZED MAKES LANDFALL NEAR INTRACOASTAL CITY "
                      "LOUISIANA AND WEAKENS TO A TROPICAL STORM", storm="Tropical Storm Zed"),
            _advisory("14", "400 PM CDT Sat Jul 13 2019", 92.3, 60, "ZED MOVING INLAND")]
    ev = CA.nhc_landfalls("al992019", reversed(advs))
    assert len(ev) == 1 and ev[0][1] == "al992019-13A" and ev[0][2] == date(2019, 7, 13)
    assert ev[0][4]["category"] == 2                                   # 100 mph before the report: category 2
    parsed = V.parse_events(V.EVENT_SOURCES["nhc_events"], CA.canonical(ev))
    assert dict(parsed[0].attributes)["category"] == 2
    stated = [_advisory("5", "100 PM CDT Sat Jul 13 2019", 92.1, 80, "ZED MAKES LANDFALL AS A CATEGORY 3 HURRICANE")]
    assert CA.nhc_landfalls("x", stated)[0][4]["category"] == 3
    east = [_advisory("5", "100 PM EDT Sat Jul 13 2019", 80.1, 120, "ZED MAKES LANDFALL")]   # Atlantic coast
    assert CA.nhc_landfalls("x", east) == []
    weak = [_advisory("4", "100 PM CDT Sat Jul 13 2019", 92.1, 60, "ZED STRENGTHENS"),
            _advisory("5", "400 PM CDT Sat Jul 13 2019", 92.1, 60, "ZED MAKES LANDFALL", storm="Tropical Storm Zed")]
    assert CA.nhc_landfalls("x", weak) == []                           # a tropical storm: not in the universe
    assert [CA.saffir_simpson(x) for x in (73, 74, 96, 111, 130, 157)] == [0, 1, 2, 3, 4, 5]


def test_bis_rate_changes_are_a_known_day_check_of_recorded_decisions():
    raw = ("FREQ,REF_AREA,UNIT_MEASURE,TIME_PERIOD,OBS_VALUE\n"
           + "".join(f"D,BR,368,2019-07-{d:02d},6.5\n" for d in range(29, 32))
           + "".join(f"D,BR,368,2019-08-{d:02d},6.0\n" for d in range(1, 4))
           + "D,MX,368,2019-08-15,8.0\nD,MX,368,2019-08-16,7.75\n").encode()
    ch = CA.bis_policy_rate_changes(raw)
    assert [(e[4]["country"], e[2], e[4]["change_pp"]) for e in ch] == [("BR", date(2019, 8, 1), -0.5),
                                                                           ("MX", date(2019, 8, 16), -0.25)]
    assert V.parse_events(V.EVENT_SOURCES["bis_policy_rates"], CA.canonical(ch))[0].event_type == "rate_change"
    rec = [V.Event("policy_rate", "br1", date(2019, 7, 31), date(2019, 7, 31), (("country", "BR"), ("rate", 6.0)))]
    out = CA.check_cb_decisions(ch, rec)
    assert [m[4]["country"] for m in out["missing_decisions"]] == ["MX"]   # MX's decision was not recorded
