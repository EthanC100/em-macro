"""Master's (ii) adapters: DM government bond auction calendars (Finanzagentur, UK DMO, MoF) as dmo_calendars /
auction events, each known before its auction day by a stated conservative rule. Synthetic rows in each office's
layout (checked against the live files on 22 December 2026)."""
from __future__ import annotations

from datetime import date, datetime

from manhattan.ops import calendar_adapters as CA
from manhattan.ops import source_catalogue as SC


def test_finanzagentur_auctions_known_at_the_previous_quarter_end():
    rows = [("Auction Results since 1999",), (None, None, "ISIN"),
            ("1", datetime(2001, 3, 7), "DE0001", "Bund", 0.05, datetime(2011, 1, 4), "10 Y", 5000, "N", "Auc"),
            ("2", datetime(2002, 4, 3), "DE0002", "Schatz", 0.04, datetime(2004, 3, 12), "2 Y", 7000, "N", "Auc"),
            (None, datetime(2002, 4, 4), "DE0003", "Bobl", 0.04, datetime(2007, 2, 16), "5 Y", 500, "R", "OH"),
            ("3", datetime(2002, 7, 1), "DE0004", "Bubill", None, datetime(2003, 1, 10), "6 M", 5000, "N", "Auc")]
    ev = CA.finanzagentur_auctions(rows)
    assert [(e[2], e[3], e[4]["tenor"]) for e in ev] == [
        (date(2002, 4, 3), date(2002, 3, 29), "2 Y"),          # Q2 calendar: last weekday of March 2002
        (date(2002, 7, 1), date(2002, 6, 28), "6 M")]          # the first day of a quarter: still the day before
    assert all(e[0] == "auction" and e[4]["country"] == "DE" and e[3] < e[2] for e in ev)   # 2001 Q1 and taps out


def test_dmo_auctions_known_on_the_tuesday_of_the_preceding_week():
    rows = [["Data Date: 22-Dec-2026", "GILT MARKET"], ["Auction Date", "Gilt Name"],
            [40590.0, "4 1/4% Treasury Gilt 2032", 3000.0], ["", ""]]          # 40590 = Wednesday 16 Feb 2011
    (e,) = CA.dmo_auctions(rows)
    assert e[2] == date(2011, 2, 16) and e[3] == date(2011, 2, 8) and e[3].weekday() == 1
    assert e[4]["country"] == "GB" and e[4]["instrument"] == "4 1/4% Treasury Gilt 2032"


def test_mof_auctions_known_on_the_previous_weekday_with_the_sheet_tenor():
    sheets = {"10年債": [["", "１０年債（10-year）"], ["回号", "入札日"], ["Issue Number", "Auction Date"],
                         [300.0, 39818.0, 39829.0], ["", ""]]}             # 39818 = Monday 5 Jan 2009
    (e,) = CA.mof_auctions(sheets)
    assert e[2] == date(2009, 1, 5) and e[3] == date(2009, 1, 2) and e[4]["tenor"] == "10-year"
    assert e[4]["country"] == "JP"


def test_the_record_calendar_names_the_event():
    a = SC.panel_name("record:dm_auction_dates")
    assert a["kind"] == "event" and "dmo_calendars:auction" in a["name"]


def test_ecb_purchase_months_are_known_from_the_decision_that_covered_them():
    """Master's item C: Eurosystem PSPP purchase months from the ECB's dated decisions (each row with its URL)."""
    ev = CA.ecb_purchase_events()
    by = {e[1]: e for e in ev}
    assert len(ev) == 46 + 2                                          # March 2015 to December 2018, Nov-Dec 2019
    assert by["ecb-pspp-2015-03"][2:4] == (date(2015, 3, 9), date(2015, 1, 22))   # first purchase day
    assert by["ecb-pspp-2016-09"][3] == date(2015, 1, 22)            # inside the first stated horizon
    assert by["ecb-pspp-2016-10"][3] == date(2015, 12, 3)            # known only from the extension
    assert by["ecb-pspp-2018-12"][3] == date(2018, 6, 14) and by["ecb-pspp-2018-12"][4]["pace_bn"] == 15
    assert by["ecb-pspp-2019-11"][3] == date(2019, 9, 12)            # open-ended restart
    assert by["ecb-pspp-2019-12"][3] == date(2019, 11, 29)           # the last weekday of the month before
    assert not [k for k in by if k.startswith("ecb-pspp-2019-0") or k == "ecb-pspp-2019-10"]   # no net purchases
    assert all(e[3] < e[2] and e[4]["source_url"].startswith("https://www.ecb.europa.eu/") for e in ev)
    a = SC.panel_name("record:ecb_purchase_dates")
    assert a["kind"] == "event" and a["name"] == "event:cb_decisions:purchase_calendar@bank=ecb"
