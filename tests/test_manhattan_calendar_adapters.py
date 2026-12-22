"""Free official calendars (ops.calendar_adapters): FOMC dates, NHC as-issued Gulf landfalls and BIS policy-rate
changes as canonical events. Synthetic text in the layouts checked against the live files on 22 December 2026."""
from __future__ import annotations

from datetime import date

import pytest

from manhattan.ops import calendar_adapters as CA
from manhattan.ops import record_calendars as RC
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


# ------------------------------------------------------------------- item (20): release and meeting calendars

def test_alfred_releases_are_known_from_the_previous_release_except_after_a_disruption():
    rows = []
    rel = [date(2013, 7, 16), date(2013, 8, 15), date(2013, 9, 17), date(2013, 10, 30), date(2013, 11, 20)]
    for k, d in enumerate(rel):
        for m in range(k + 1):                       # each release publishes one more month (revisions as well)
            rows.append((date(2013, 6 + m, 1), 100.0 + m, d))
    rows.append((date(2013, 6, 1), 100.5, date(2013, 8, 30)))   # a revision-only vintage: not a release
    ev = CA.alfred_release_events(rows, "cpi")
    assert [e[2] for e in ev] == rel
    assert [e[3] for e in ev] == [rel[0], rel[0], rel[1], rel[3], rel[3]]       # the 43-day gap: known on its day
    assert V.parse_events(V.EVENT_SOURCES["us_release_calendar"], CA.canonical(ev))[0].event_type == "cpi"


def _esmis(dates, latest="2026-12-10"):
    rows = "".join(f'<td headers="view-release-date-table-column" class="views-field views-field-release-date">'
                   f'<time datetime="{d}T12:00:00Z">x</time></td>' for d in dates)
    box = (f'<td headers="view-release-date-table-column--2" class="views-field views-field-release-date">'
           f'<time datetime="{latest}T12:00:00Z">x</time></td>')
    return ("<table>" + box + "</table><table>" + rows + "</table>").encode()


def test_wasde_dates_come_from_the_esmis_release_table_only():
    ev = CA.wasde_events([_esmis(["2019-01-11", "2019-02-08"]), _esmis(["2018-12-11"])])
    assert [e[2] for e in ev] == [date(2018, 12, 11), date(2019, 1, 11), date(2019, 2, 8)]
    assert ev[1][3] == date(2018, 12, 11) and ev[2][3] == date(2019, 1, 11)
    assert V.parse_events(V.EVENT_SOURCES["commodity_calendar"], CA.canonical(ev))[0].event_type == "wasde"


def test_ecb_and_boe_meetings_with_the_unscheduled_decisions_known_on_their_day():
    inc = ('<dl><dt><div class="date">8 October 2008</div></dt><dd>x</dd>'
           '<dt><div class="date">2 October 2008</div></dt><dd>x</dd>'
           '<dt><div class="date">4 December 2007</div></dt><dd>x</dd></dl>')
    ev = CA.ecb_meetings(inc, 2008)
    assert [(e[2], e[3], e[4]["kind"]) for e in ev] == [(date(2008, 10, 2), date(2008, 1, 1), "scheduled"),
                                                         (date(2008, 10, 8), date(2008, 10, 8), "unscheduled")]
    old = "<title>Minutes of the Monetary Policy Committee Meeting held on 3 and 4 December 2008 | Bank</title>"
    new = "<div>Monetary Policy Summary <span>Published on 19 December 2019</span></div>"
    assert CA.boe_meeting(old)[0][2] == date(2008, 12, 4) and CA.boe_meeting(new)[0][2] == date(2019, 12, 19)
    assert CA.boe_meeting(new)[0][4] == {"bank": "boe", "kind": "scheduled"}
    with pytest.raises(V.VintageError, match="pre-2015"):           # look-ahead audit C3: no late-dated fallback
        CA.boe_meeting("<div>Minutes <span>Published on 17 December 2008</span></div>")
    assert CA.boe_page_urls(2008)[11].endswith("/minutes/2008/monetary-policy-committee-december-2008")
    assert CA.boe_page_urls(2019)[0].endswith("/monetary-policy-summary-and-minutes/2019/january-2019")
    parsed = V.parse_events(V.EVENT_SOURCES["cb_decisions"], CA.canonical(ev + CA.boe_meeting(old)))
    assert {dict(e.attributes)["bank"] for e in parsed} == {"ecb", "boe"}


def test_treasury_calendars_from_fiscal_data():
    import json
    rows = [_auc("Note", "10-Year", "2019-01-30", "2019-02-06", "No"), _auc("Note", "10-Year", "2019-05-01",
                                                                            "2019-05-08", "No"),
            _auc("Bill", "13-Week", "2019-01-31", "2019-02-04", "Yes")]
    bb = {"data": [{"operation_date": "2000-03-09", "total_par_amt_accepted": "1001000000.00"}]}
    ev = CA.treasury_events(json.dumps({"data": rows}).encode(), json.dumps(bb).encode())
    by = {}
    for e in ev:
        by.setdefault(e[0], []).append(e)
    assert [e[2] for e in by["refunding"]] == [date(2019, 1, 30), date(2019, 5, 1)]
    assert by["refunding"][1][3] == date(2019, 1, 30)                       # named by the previous statement
    assert all(e[3] < e[2] for e in by["auction"])                          # known from the announcement
    assert by["buyback"][0][4]["accepted_bn"] == 1.001
    assert len(V.parse_events(V.EVENT_SOURCES["treasury_ops"], CA.canonical(ev))) == len(ev)
    ua = CA.ust_announcement_events([("cpi", "c1", date(2019, 1, 11), date(2018, 12, 12), {})],
                                    [("fomc", "f1", date(2019, 1, 30), date(2019, 1, 1), {"kind": "scheduled"})])
    assert [e[4]["kind"] for e in ua] == ["cpi", "fomc"]
    assert V.parse_events(V.EVENT_SOURCES["us_release_calendar"], CA.canonical(ua))[0].event_type == "ust_announcement"


def _auc(typ, term, ann, auc, reopen):
    return {"security_type": typ, "security_term": term, "original_security_term": term, "announcemt_date": ann,
            "auction_date": auc, "issue_date": auc, "offering_amt": "1", "reopening": reopen, "cusip": term + ann}


def test_fomc_meetings_join_cb_meeting_dates_as_bank_fed():
    """Chat 02's back-fill: record:cb_meeting_dates:fed. The FOMC decisions of fomc_events become cb_decisions
    meetings with bank=fed, the same days and known days."""
    fomc = [("fomc", "fomc-2008-01-22", date(2008, 1, 22), date(2008, 1, 22), {"kind": "unscheduled", "title": "x"}),
            ("fomc", "fomc-2008-01-30", date(2008, 1, 30), date(2008, 1, 1), {"kind": "scheduled", "title": "y"})]
    ev = CA.fed_meetings(fomc)
    assert [(e[0], e[2], e[3], e[4]) for e in ev] == [
        ("meeting", date(2008, 1, 22), date(2008, 1, 22), {"bank": "fed", "kind": "unscheduled"}),
        ("meeting", date(2008, 1, 30), date(2008, 1, 1), {"bank": "fed", "kind": "scheduled"})]
    parsed = V.parse_events(V.EVENT_SOURCES["cb_decisions"], CA.canonical(ev))
    assert {dict(e.attributes)["bank"] for e in parsed} == {"fed"}
    assert SC.panel_name("record:cb_meeting_dates:fed")["name"] == "event:cb_decisions:meeting@bank=fed"


def test_payout_and_southern_harvest_windows_are_rule_calendars_per_country():
    """Chat 02's A7 (Korea April; Taiwan July-August) and A8 (Brazil February-April; Argentina April-June) as window
    edges, known from the rule, one name per country."""
    ev = RC.events("payout_months", [2019])
    got = {(e[4]["country"], e[4]["edge"]): e[2] for e in ev}
    assert got == {("KR", "start"): date(2019, 4, 1), ("KR", "end"): date(2019, 4, 30),
                   ("TW", "start"): date(2019, 7, 1), ("TW", "end"): date(2019, 8, 31)}
    ev = RC.events("southern_harvest_months", [2016])
    got = {(e[4]["country"], e[4]["edge"]): e[2] for e in ev}
    assert got == {("BR", "start"): date(2016, 2, 1), ("BR", "end"): date(2016, 4, 30),
                   ("AR", "start"): date(2016, 4, 1), ("AR", "end"): date(2016, 6, 30)}
    assert all(e[3] == RC.RULE_KNOWN for e in ev)
    for ref, name in (("record:payout_months:kr", "payout_months@country=KR"),
                      ("record:southern_harvest_months:ar", "southern_harvest_months@country=AR")):
        r = SC.panel_name(ref)
        assert r["kind"] == "event" and r["name"] == f"event:{RC.SOURCE}:{name}"
    assert {"payout_months", "southern_harvest_months"} <= RC.ALL


def test_boc_fixed_announcement_dates_make_only_off_schedule_moves_unscheduled(tmp_path):
    """Chat 04's consistency audit Z2: with the Bank of Canada's fixed announcement dates as cb_decisions meetings,
    a decision on a FAD is scheduled and the 2008 coordinated cut is not; a decision carrying only its country is
    read as the Bank of Canada's."""
    import subprocess
    from datetime import datetime, timezone
    from manhattan.ops import store as ST
    ev = CA.boc_meetings()
    years = {e[2].year for e in ev}
    assert len(ev) == 1 + 19 * 8 + 2 and years == set(range(2000, 2020))
    assert all(e[3] <= e[2] for e in ev)
    assert {e[2] for e in ev if e[4]["kind"] == "unscheduled"} == set(CA.BOC_UNSCHEDULED)
    remote = tmp_path / "r.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remote)], check=True)
    led = ST.Store(workdir=tmp_path / "w", remote=str(remote), run_id="t", commit="c" * 40).open()
    cb = V.EVENT_SOURCES["cb_decisions"]
    dec = [("policy_rate", "boc-r1", date(2008, 10, 8), date(2008, 10, 8), {"bank": "boc", "country": "CA", "rate": 2.5}),
           ("policy_rate", "boc-r2", date(2008, 10, 21), date(2008, 10, 21), {"country": "CA", "rate": 2.25}),
           ("policy_rate", "boc-r3", date(2019, 10, 30), date(2019, 10, 30), {"bank": "BoC", "country": "CA", "rate": 1.75})]
    it, files = V.capture_event_intent(cb, CA.canonical(ev + dec), datetime(2019, 12, 31, tzinfo=timezone.utc))
    led.write([it], "capture", files)
    flags = V.unscheduled_moves(V.event_table(led, {cb.id: cb}))
    assert [(b, d) for b, d, *_ in flags] == [("boc", date(2008, 10, 8))]
    assert V.decision_bank((("country", "US"),)) == "fed" and V.decision_bank((("bank", "ECB"),)) == "ecb"
    assert SC.panel_name("record:cb_meeting_dates:boc")["name"] == "event:cb_decisions:meeting@bank=boc"


def test_fed_purchase_operations_known_the_previous_weekday():
    """Master's queue (d): record:purchase_ops_dates, the Fed leg. Outright Treasury purchases only (sales and
    agency debt left out), each known on the previous weekday (the API keeps no schedule publication dates)."""
    import json
    ops = [{"operationId": "OR 051011 1", "operationType": "Outright Coupon Purchase", "operationDirection": "P",
            "operationDate": "2011-05-09", "maturityRangeStart": "2015-05-15", "maturityRangeEnd": "2016-10-31"},
           {"operationId": "OR 051011 2", "operationType": "Outright TIPS Purchase", "operationDirection": "P",
            "operationDate": "2011-05-10", "maturityRangeStart": "2017-01-15", "maturityRangeEnd": "2041-02-15"},
           {"operationId": "OS 1", "operationType": "Outright Coupon Sale", "operationDirection": "S",
            "operationDate": "2011-05-11"},
           {"operationId": "OA 1", "operationType": "Outright Agency Debt Purchase", "operationDirection": "P",
            "operationDate": "2011-05-11"}]
    ev = CA.fed_purchase_events(json.dumps({"treasury": {"auctions": ops}}).encode())
    assert [(e[2], e[3], e[4]["operation_type"]) for e in ev] == [(date(2011, 5, 9), date(2011, 5, 6), "coupon"),
                                                                  (date(2011, 5, 10), date(2011, 5, 9), "tips")]
    assert all(e[0] == "purchase_operation" and e[4]["bank"] == "fed" for e in ev)
    parsed = V.parse_events(V.EVENT_SOURCES["cb_decisions"], CA.canonical(ev))
    assert len(parsed) == 2
    assert SC.panel_name("record:purchase_ops_dates")["name"] == "event:cb_decisions:purchase_operation@bank=fed"
    assert SC.panel_name("record:purchase_ops_dates:boj")["kind"] == "unserved"
    with pytest.raises(V.VintageError):
        CA.fed_purchase_events(b'{"other": 1}')


def test_the_serving_event_table_carries_every_derived_event_source(tmp_path):
    """Chat 04's C3 (master): every DERIVED_EVENT_SOURCES source has a producer, and the serving event table
    (vintages.serving_events) is built through it, so unscheduled_cb_moves events exist where they are read."""
    import subprocess
    from datetime import datetime, timezone
    from manhattan.ops import source_catalogue as SC
    from manhattan.ops import store as ST
    assert set(SC.DERIVED_EVENT_SOURCES) == set(V.DERIVED_EVENT_PRODUCERS)
    remote = tmp_path / "r.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remote)], check=True)
    led = ST.Store(workdir=tmp_path / "w", remote=str(remote), run_id="t", commit="c" * 40).open()
    cb = V.EVENT_SOURCES["cb_decisions"]
    dec = [("policy_rate", "boc-r1", date(2008, 10, 8), date(2008, 10, 8), {"bank": "boc", "country": "CA",
                                                                              "rate": 2.5})]
    it, files = V.capture_event_intent(cb, CA.canonical(CA.boc_meetings() + dec),
                                       datetime(2019, 12, 31, tzinfo=timezone.utc))
    led.write([it], "capture", files)
    plain = V.event_table(led, {cb.id: cb})
    served = V.serving_events(led, {cb.id: cb})
    assert not plain.as_of(date(2019, 12, 31), "move", "unscheduled_cb_moves")
    (mv,) = served.as_of(date(2019, 12, 31), "move", "unscheduled_cb_moves")
    assert mv.event_date == date(2008, 10, 8) and dict(mv.attributes)["bank"] == "boc"


def test_the_real_screen_draft_patch_builds_events_through_serving_events():
    """C3's draft (unapplied, like the other runner patches): the real run's declared events come from
    vintages.serving_events. The patch must still apply to the script as it is."""
    import subprocess
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    patch = root / "docs/manhattan/ops/drafts/real-screen-serving-events.patch"
    text = patch.read_text()
    assert "V.serving_events(ledger)" in text and "def serving_event_table(ledger)" in text
    r = subprocess.run(["git", "apply", "--check", str(patch)], cwd=root, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
