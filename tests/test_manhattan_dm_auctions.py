"""Master's (ii) adapters: DM government bond auction calendars (Finanzagentur, UK DMO, MoF) as dmo_calendars /
auction events, each known before its auction day by a stated conservative rule. Synthetic rows in each office's
layout (checked against the live files on 22 December 2026)."""
from __future__ import annotations

from datetime import date, datetime

from manhattan.ops import calendar_adapters as CA
from manhattan.ops import source_catalogue as SC


def test_finanzagentur_auctions_known_at_the_later_of_quarter_end_and_a_week_before():
    rows = [("Auction Results since 1999",), (None, None, "ISIN"),
            ("1", datetime(2001, 3, 7), "DE0001", "Bund", 0.05, datetime(2011, 1, 4), "10 Y", 5000, "N", "Auc"),
            ("2", datetime(2002, 4, 3), "DE0002", "Schatz", 0.04, datetime(2004, 3, 12), "2 Y", 7000, "N", "Auc"),
            (None, datetime(2002, 4, 4), "DE0003", "Bobl", 0.04, datetime(2007, 2, 16), "5 Y", 500, "R", "OH"),
            ("3", datetime(2002, 7, 1), "DE0004", "Bubill", None, datetime(2003, 1, 10), "6 M", 5000, "N", "Auc")]
    ev = CA.finanzagentur_auctions(rows)
    assert [(e[2], e[3], e[4]["tenor"]) for e in ev] == [
        (date(2002, 4, 3), date(2002, 3, 29), "2 Y"),          # early in the quarter: the calendar's day is later
        (date(2002, 7, 1), date(2002, 6, 28), "6 M")]          # the first day of a quarter: still the day before
    mid = CA.finanzagentur_auctions([("9", datetime(2002, 5, 22), "DE0005", "Bobl", 0.05, datetime(2007, 5, 18),
                                      "5 Y", 5000, "N", "Auc")])
    assert mid[0][3] == date(2002, 5, 15)                      # F3: mid-quarter, 7 days before, not 29 March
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


def test_opec_meetings_are_known_by_master_s_rule():
    """Master's item D (B1-F18): ordinary Conferences known from the verified communique that set them, verified
    moves from their announcement, every other meeting one weekday before; facts with one URL per row."""
    rows = [{"event_date": "2016-06-02", "kind": "ordinary", "number": "169th", "scheduled_by_date": "2015-12-04",
             "scheduled_for_date": "2016-06-02", "moved_announced_date": "", "verified": "yes",
             "source_url_event": "https://example.org/a"},
            {"event_date": "2016-09-28", "kind": "extraordinary", "number": "170th", "scheduled_by_date": "",
             "scheduled_for_date": "", "moved_announced_date": "", "verified": "yes", "source_url_event": "u"},
            {"event_date": "2019-07-01", "kind": "ordinary", "number": "176th", "scheduled_by_date": "2019-03-18",
             "scheduled_for_date": "2019-06-25", "moved_announced_date": "2019-06-19", "verified": "yes",
             "source_url_event": "u"},
            {"event_date": "2005-06-15", "kind": "ordinary", "number": "136th", "scheduled_by_date": "2005-01-30",
             "scheduled_for_date": "2005-06-07", "moved_announced_date": "2005-04-04", "verified": "no",
             "source_url_event": "u"}]
    ev = {e[4]["number"]: e for e in CA.opec_events(rows)}
    assert ev["169th"][3] == date(2015, 12, 4)                  # set by the earlier communique
    assert ev["170th"][3] == date(2016, 9, 27)                  # extraordinary: one weekday before
    assert ev["176th"][3] == date(2019, 6, 19)                  # moved: the move's announcement
    assert ev["136th"][3] == date(2005, 6, 14)                  # unverified: one weekday before
    real = CA.opec_events()
    assert len(real) == 80 and all(e[3] < e[2] for e in real) and all(e[4]["source_url"] for e in real)
    assert SC.panel_name("record:opec_dates")["name"] == "event:commodity_calendar:opec_meeting"


def test_h2_the_pace_is_the_latest_decision_known_before_the_month():
    """Chat 04's H2 (master): 10 March 2016 raised the pace to 80bn from April 2016; October 2016 was first covered by
    the 3 December 2015 extension (known then) but bought at the pace of the later 10 March 2016 decision."""
    by = {e[1]: e for e in CA.ecb_purchase_versions()}             # the latest version of each month
    assert by["ecb-pspp-2016-03"][4]["pace_bn"] == 60 and by["ecb-pspp-2016-04"][4]["pace_bn"] == 80
    assert by["ecb-pspp-2016-10"][3] == date(2016, 3, 10) and by["ecb-pspp-2016-10"][4]["pace_bn"] == 80
    assert {e[1]: e for e in CA.ecb_purchase_events()}["ecb-pspp-2016-10"][3] == date(2015, 12, 3)   # first known
    assert by["ecb-pspp-2016-10"][4]["pace_decision"] == "2016-03-10"
    assert by["ecb-pspp-2017-04"][4]["pace_bn"] == 60 and by["ecb-pspp-2018-10"][4]["pace_bn"] == 15
    assert all(date.fromisoformat(e[4]["pace_decision"]) < e[2] for e in by.values())


def test_h2b_a_pace_is_never_known_before_the_decision_that_set_it():
    """Chat 04's H2b (strict xfail on claude/m04-hb-model, brought in without the mark; master, 23 December 2026)."""
    for e in CA.ecb_purchase_versions():
        a = e[4]
        assert date.fromisoformat(a["pace_decision"]) <= e[3], (e[1], e[3], a["pace_decision"])
    for e in CA.ecb_purchase_events():
        assert date.fromisoformat(e[4]["pace_decision"]) <= e[3], (e[1], e[3], e[4]["pace_decision"])


def test_h2b_april_2016_reads_60bn_until_10_march_2016_then_80bn(tmp_path):
    """Master's H2b check end to end: the capture driver's files in order, replayed by vintages.event_table."""
    import subprocess
    from datetime import timezone

    from manhattan.ops import store as ST
    from manhattan.ops import vintages as V
    remote = tmp_path / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remote)], check=True)
    led = ST.Store(workdir=tmp_path / "w", remote=str(remote), run_id="t", commit="c" * 40).open()
    src = V.EVENT_SOURCES["cb_decisions"]
    files = CA.ecb_purchase_captures()
    assert len(files) >= 2
    for k, raw in enumerate(files):
        it, f = V.capture_event_intent(src, raw, datetime(2026, 12, 23, 12, k, tzinfo=timezone.utc))
        led.write([it], "capture", f)
    tab = V.event_table(led, {src.id: src})

    def pace(day):
        return {e.event_id: dict(e.attributes)["pace_bn"] for e in tab.as_of(day, "purchase_calendar", "cb_decisions")}
    assert "ecb-pspp-2016-04" not in pace(date(2015, 1, 21))
    assert pace(date(2015, 1, 23))["ecb-pspp-2016-04"] == 60
    assert pace(date(2016, 3, 10))["ecb-pspp-2016-04"] == 60          # the decision's day: usable the next session
    assert pace(date(2016, 3, 11))["ecb-pspp-2016-04"] == 80
    assert tab.reconstructed("cb_decisions", "purchase_calendar", "ecb-pspp-2016-04")
