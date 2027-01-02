"""Forward capture of the screen's declared sources (master's forward-period readiness audit, 23 December 2026):
every served source has a plan; the FRED converter stamps first sighting; a capture fails closed on a format change
or a missing mapped series, records only the reason class, and flags a stale file. Synthetic bytes only; no network."""
from __future__ import annotations

import glob
import importlib.util
import io
import json
import zipfile
from datetime import date, datetime, timezone
from pathlib import Path

import pytest

from manhattan.ops import forward_capture as FC
from manhattan.ops import record_calendars  # noqa: F401  (registers the calendars)
from manhattan.ops import source_catalogue  # noqa: F401  (registers the sources)
from manhattan.ops import vintages as V

ROOT = Path(__file__).resolve().parents[1]
SEEN = datetime(2027, 1, 5, 23, 0, tzinfo=timezone.utc)


def _served_sources() -> set:
    spec = importlib.util.spec_from_file_location("ct", ROOT / "scripts" / "manhattan_coverage_table.py")
    CT = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(CT)
    refs = json.load(open(sorted(glob.glob(str(ROOT / "tests" / "data" / "chat02_refs_*.json")))[-1]))["refs"]
    refs = [r for v in refs.values() for r in v] if isinstance(refs, dict) else refs
    out = set()
    for r in CT.table(refs):
        if r["kind"] in ("unserved", "panel", "runner_derived"):
            continue
        out |= set(r["sources"].split())
        if r["name_or_view"].startswith("event:"):
            out.add(r["name_or_view"].split(":")[1])
    return out


class _Store:
    def __init__(self):
        self.records, self.files = [], {}

    def write(self, intents, message, files=None):
        new = [i for i in intents if i.key not in {r.key for r in self.records}]
        self.records += new
        self.files.update(files or {})
        return {"appended": len(new)}


def test_every_served_source_has_a_forward_plan():
    served = _served_sources()
    assert len(served) > 50
    missing = sorted(served - set(FC.FORWARD) - set(source_catalogue.DERIVED_EVENT_SOURCES))
    assert not missing, missing
    for sid, p in FC.FORWARD.items():
        assert sid in V.SOURCES or sid in V.EVENT_SOURCES, sid
        assert (V.SOURCES.get(sid) or V.EVENT_SOURCES[sid]).licence == "public", sid
        if p.route in ("manual", "rule", "reference_table"):
            assert p.human, sid
    assert {s for s, _, _ in FC.human_queue()} >= {"agency_ratings", "rule_calendars", "commodity_calendar"}


def test_fred_plans_cover_every_one_series_fred_source_and_render_its_id():
    fred = {s for s, x in V.SOURCES.items() if x.layout == "fred_realtime"}
    assert fred <= set(FC.FORWARD)
    url = FC.FORWARD["fred_dgs2"].render(date(2027, 1, 5))[0]
    assert "id=DGS2" in url and "cosd=2026-11-21" in url       # daily: 45 days back


def test_the_fredgraph_converter_stamps_the_day_it_was_seen():
    raw = b"observation_date,DGS2\n2027-01-01,.\n2027-01-04,4.25\n"
    out = FC.fredgraph_to_realtime(raw, date(2027, 1, 5)).decode().splitlines()
    assert out == ["realtime_start,realtime_end,date,value", "2027-01-05,9999-12-31,2027-01-04,4.25"]
    rows = V.parse_vintage(V.SOURCES["fred_dgs2"], "\n".join(out).encode())
    assert rows == [("ust_2y", date(2027, 1, 4), 4.25, date(2027, 1, 5))]     # released = first seen
    with pytest.raises(V.VintageError):
        FC.fredgraph_to_realtime(b"<html>blocked</html>", date(2027, 1, 5))


def test_unzip_takes_the_one_member():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("FinFutYY.txt", "a,b\n1,2\n")
    assert FC.unzip_single(buf.getvalue(), date(2027, 1, 5)) == b"a,b\n1,2\n"


def _ctot(keys, period="2026-11"):
    head = "DATAFLOW,COUNTRY,INDICATOR,TYPE,FREQUENCY,TIME_PERIOD,OBS_VALUE\n"
    rows = "".join(f"IMF.RES:CTOT,{k.replace('.', ',')},{period},100.5\n" for k in keys)
    return (head + rows).encode()


def test_check_refuses_a_missing_mapped_series_and_flags_a_stale_file():
    keys = [k for k, _ in V.SOURCES["imf_ctot"].series_map]
    info = FC.check("imf_ctot", _ctot(keys), date(2027, 1, 5))
    assert info["rows"] == len(keys) and not info["stale"]
    with pytest.raises(FC.ForwardCaptureError, match="^missing"):
        FC.check("imf_ctot", _ctot(keys[1:]), date(2027, 1, 5))           # one country's key renamed or dropped
    with pytest.raises(FC.ForwardCaptureError, match="^format"):
        FC.check("imf_ctot", b"<html>maintenance</html>\n", date(2027, 1, 5))
    assert FC.check("imf_ctot", _ctot(keys, "2026-01"), date(2027, 1, 5))["stale"]     # older than 240 days


def test_capture_records_a_failure_by_reason_class_only_and_captures_good_bytes():
    st = _Store()
    good = b"observation_date,DGS2\n2027-01-04,4.25\n"
    r = FC.capture(st, "fred_dgs2", date(2027, 1, 5), lambda u, h: good, lambda: SEEN)
    assert r["status"] == "captured" and st.records[-1].type == "capture_vintage"
    assert FC.capture(st, "fred_dgs2", date(2027, 1, 5), lambda u, h: good, lambda: SEEN)["status"] == "unchanged"
    r = FC.capture(st, "fred_dgs2", date(2027, 1, 6), lambda u, h: b"<html>4.31</html>", lambda: SEEN)
    assert r == {"source": "fred_dgs2", "status": "failed", "detail": "format"}
    fail = st.records[-1]
    assert fail.type == "forward_capture_failed" and fail.payload == {"source": "fred_dgs2", "asof": "2027-01-06",
                                                                       "reason": "format"}

    def boom(u, h):
        raise OSError("connection reset")
    assert FC.capture(st, "fred_dgs2", date(2027, 1, 7), boom, lambda: SEEN)["detail"] == "OSError"
    assert FC.capture(st, "agency_ratings", date(2027, 1, 7), boom, lambda: SEEN)["status"] == "skipped"


def test_due_by_cadence():
    mon, tue = date(2027, 1, 4), date(2027, 1, 5)
    assert FC.due("fred_dgs2", tue) and FC.due("fred_dgs2", mon)
    assert FC.due("oecd_mei_revisions", mon) and not FC.due("oecd_mei_revisions", tue)
    assert FC.due("fiscal_auctions", tue)                              # TreasuryDirect, same day
    assert FC.due("imf_ctot", mon) and not FC.due("imf_ctot", tue)
    assert not FC.due("agency_ratings", mon)


def test_a_plan_is_checked_when_it_is_written():
    with pytest.raises(ValueError):
        FC.Plan("x", "fetch", "nightly")                                 # no URL
    with pytest.raises(ValueError):
        FC.Plan("x", "manual", "per_event")                              # no human step
    with pytest.raises(ValueError):
        FC.Plan("x", "fetch_convert", "nightly", ("u",), convert="nope")


def test_parts_of_one_capture_keep_one_header_and_must_agree():
    assert FC.join_parts([b"A,B\n1,2\n", b"A,B\n3,4\n"]) == b"A,B\n1,2\n3,4\n"
    with pytest.raises(V.VintageError):
        FC.join_parts([b"A,B\n1,2\n", b"A,C\n3,4\n"])


def test_the_oecd_plan_expects_every_current_account_economy():
    exp = FC.expected_series(V.SOURCES["oecd_mei_revisions"])
    assert "current_account:KR" in exp and "current_account:TH" not in exp
    assert len(exp) == len({c for c in V.OECD_ISO2.values() if c not in ("CO", "TH")}) + len(V.OECD_CPI_START)
    assert {f"cpi_yoy:{c}" for c in ("BR", "CO", "KR")} <= exp                 # master: OECD CPI vintages
    assert all("startPeriod=" in u and "..." in u for u in FC.FORWARD["oecd_mei_revisions"].render(date(2027, 1, 4)))


def test_every_source_in_chat_02s_counts_has_a_plan():
    """Chat 02's per-source executable counts (dense, after the re-export, at 1cdda9bc): every row is a panel input
    or joins to ops.vintages sources that each have a forward plan."""
    import csv
    rows = list(csv.DictReader(open(ROOT / "tests" / "data" / "chat02_source_counts_1cdda9bc.csv")))
    assert sum(int(r["executables"]) for r in rows if r["source"] == "norgate_price_only") == 290544
    missing = sorted({s for r in rows for s in FC.sources_of(r["source"])} - set(FC.FORWARD))
    assert not missing, missing


def test_every_automatic_plan_was_live_checked():
    assert set(FC.automatic_sources()) == FC.LIVE_CHECKED


def test_treasurydirect_announcements_become_fiscal_data_rows():
    import json
    td = [{"cusip": "912797XX1", "securityType": "Bill", "securityTerm": "4-Week", "originalSecurityTerm": "17-Week",
           "reopening": "Yes", "floatingRate": "", "inflationProtected": "", "announcementDate": "2026-12-22T00:00:00",
           "competitiveAuctionCloseDate": "2026-12-24T00:00:00", "issueDate": "2026-12-29T00:00:00",
           "offeringAmount": "90000000000", "privateHoldings": "286992845500"}]
    out = json.loads(FC.treasurydirect_to_fiscaldata(json.dumps(td).encode(), date(2026, 12, 22)))["data"][0]
    assert out == {"cusip": "912797XX1", "security_type": "Bill", "security_term": "4-Week",
                   "original_security_term": "17-Week", "reopening": "Yes", "floating_rate": "No",
                   "inflation_index_security": "No", "announcemt_date": "2026-12-22", "auction_date": "2026-12-24",
                   "issue_date": "2026-12-29", "offering_amt": "90000000000",
                   "est_pub_held_mat_by_type_amt": "286992845500"}
    with pytest.raises(V.VintageError):
        FC.treasurydirect_to_fiscaldata(b'{"error": "maintenance"}', date(2026, 12, 22))


FOMC_PAGE = """<h4><a id="1">2027 FOMC Meetings</a></h4>
<div class="fomc-meeting__month col"><strong>Jan/Feb</strong></div><div class="fomc-meeting__date col">31-1</div>
<div class="fomc-meeting__month col"><strong>March</strong></div><div class="fomc-meeting__date col">16-17*</div>
<div class="fomc-meeting__month col"><strong>April</strong></div><div class="fomc-meeting__date col">8 (unscheduled)</div>"""


def test_the_fomc_calendar_builder_and_the_cb_builder_skip_404_months():
    from manhattan.ops import calendar_adapters as CA
    ev = CA.fomc_calendar_events(FOMC_PAGE)
    assert [(e[2], e[3], e[4]["kind"]) for e in ev] == [(date(2027, 2, 1), date(2027, 1, 1), "scheduled"),
                                                        (date(2027, 3, 17), date(2027, 1, 1), "scheduled"),
                                                        (date(2027, 4, 8), date(2027, 4, 8), "unscheduled")]
    raw = FC.build_us_release_calendar(lambda u, h: FOMC_PAGE.encode(), date(2027, 1, 4))
    types = {e.event_type for e in V.parse_events(V.EVENT_SOURCES["us_release_calendar"], raw)}
    assert types == {"fomc", "ust_announcement"}
    with pytest.raises(V.VintageError):
        CA.fomc_calendar_events("<html>redesigned</html>")
    calls = []

    def fetch(u, h):
        calls.append(u)
        if "ecb.europa.eu" in u:
            return b'<dt><div>17 December 2026</div></dt>'
        if "newyorkfed" in u:
            return b'{"treasury": {"auctions": []}}'
        raise OSError("HTTP Error 404: Not Found")                   # BoE months without a meeting
    raw = FC.build_cb_decisions(fetch, date(2026, 3, 9))
    assert sum("bankofengland" in u for u in calls) == 3                # January to March only
    evs = V.parse_events(V.EVENT_SOURCES["cb_decisions"], raw)
    assert [(e.event_type, e.event_date) for e in evs] == [("meeting", date(2026, 12, 17))]


def test_builders_are_automatic_and_fail_closed_by_reason():
    st = _Store()
    assert FC.FORWARD["cb_decisions"].automatic and FC.FORWARD["bis_policy_rates"].automatic
    r = FC.capture(st, "us_release_calendar", date(2027, 1, 4), lambda u, h: b"<html>redesigned</html>", lambda: SEEN)
    assert r == {"source": "us_release_calendar", "status": "failed", "detail": "format"}


def test_semicolon_and_gpr_converters_and_the_newly_verified_sources():
    raw = ("DATAFLOW;BBK_STD_FREQ;TIME_PERIOD;OBS_VALUE\nBBK:BBSIS(1.0);D;2026-12-21;2.61\n").encode()
    assert FC.semicolon_csv(raw, date(2026, 12, 22)).decode().splitlines() == [
        "DATAFLOW,BBK_STD_FREQ,TIME_PERIOD,OBS_VALUE", "BBK:BBSIS(1.0),D,2026-12-21,2.61"]
    with pytest.raises(V.VintageError):
        FC.semicolon_csv(b"<html/>", date(2026, 12, 22))
    with pytest.raises(V.VintageError):
        FC.gpr_xls(b"<!DOCTYPE html>", date(2026, 12, 22))
    key = "D.I.ZAR.ZI.EUR.S1311.B.A604.R10XX.R.A.A._Z._Z.A"
    head = "DATAFLOW;BBK_STD_FREQ;BBK_SEIS_BEARER_REG;BBK_SEIS_ITEM;BBK_SEIS_VALUATION;BBK_STD_CURRENCY;" \
           "BBK_SEIS_ISSUER_CLASS;BBK_SEIS_LISTED_SUB;BBK_SEIS_SECURITY_CLASS;BBK_SEIS_MATURITY;BBK_SEIS_INTEREST_TYPE;" \
           "BBK_SEIS_INTEREST_RATE;BBK_SEIS_REDEMPTION;BBK_X1;BBK_X2;BBK_X3;TIME_PERIOD;OBS_VALUE\n"
    row = "BBK:BBSIS(1.0);" + key.replace(".", ";") + ";2026-12-21;2.61\n"
    got = V.parse_vintage(V.SOURCES["buba_10y"], FC.semicolon_csv((head + row).encode(), date(2026, 12, 22)))
    assert got == [("de_10y", date(2026, 12, 21), 2.61, None)]
    assert source_catalogue.panel_name("us_de_10y")["derivation"] == {"op": "diff", "inputs": ["ust_10y", "de_10y"]}
    snb = '"CubeId";"snbgwdchfsgw"\n\n"Date";"D0";"Value"\n"2026-12-18";"GI";"1"\n"2026-12-18";"TG";"456056"\n'
    assert V.parse_vintage(V.SOURCES["snb_sight"], snb.encode()) == [("snb_sight_deposits", date(2026, 12, 18),
                                                                       456056.0, None)]
    gpr = b"date,GPRD,N10D\n2026-12-21,214.87,370\n"
    assert V.parse_vintage(V.SOURCES["gpr_daily"], gpr) == [("gpr_index", date(2026, 12, 21), 214.87, None)]


def test_the_cleveland_chart_file_becomes_daily_as_published_nowcasts():
    import json
    chart = [{"chart": {"subcaption": "2026:Q4"},
              "categories": [{"category": [{"label": "12/30"}, {"label": "CPI Nov", "vline": "true"},
                                           {"label": "12/31"}, {"label": "01/02"}]}],
              "dataset": [{"seriesname": "CPI Inflation", "data": [{"value": "3.1"}, {"value": "3.2"},
                                                                   {"value": "3.3"}]},
                          {"seriesname": "Core PCE Inflation", "data": [{"value": "2.5"}, {"value": ""},
                                                                        {"value": "2.6"}]}]}]
    raw = FC.cleveland_json(json.dumps(chart).encode(), date(2027, 1, 2))
    rows = sorted(V.parse_vintage(V.SOURCES["cleveland_nowcast"], raw), key=lambda r: (r[0], r[3]))
    assert rows == [("cleveland_nowcast", date(2026, 10, 1), 3.1, date(2026, 12, 30)),
                    ("cleveland_nowcast", date(2026, 10, 1), 3.2, date(2026, 12, 31)),
                    ("cleveland_nowcast", date(2026, 10, 1), 3.3, date(2027, 1, 2)),      # January: next year
                    ("cleveland_nowcast:core_pce", date(2026, 10, 1), 2.5, date(2026, 12, 30)),
                    ("cleveland_nowcast:core_pce", date(2026, 10, 1), 2.6, date(2027, 1, 2))]
    with pytest.raises(V.VintageError):
        FC.cleveland_json(b"<html/>", date(2027, 1, 2))


def test_the_nbs_builder_reads_each_pmi_release_on_the_list():
    listing = ('<li><a title="Purchasing Managers\u2019 Index for November 2026" href="./202612/t20261201_1965979.html">'
               '</a></li>').encode()
    page = ("<p>In November, the purchasing managers\u2019 index (PMI) of China\u2019s manufacturing industry was "
            "49.4 percent, a decrease of ...</p>").replace("49.4 percent", "49.4%").encode()
    raw = FC.build_nbs_pmi(lambda u, h: listing if u.endswith("PressRelease/") else page, date(2026, 12, 22))
    assert V.parse_vintage(V.SOURCES["nbs_pmi"], raw) == [("nbs_pmi", date(2026, 11, 1), 49.4, date(2026, 12, 1))]
    with pytest.raises(V.VintageError):
        FC.build_nbs_pmi(lambda u, h: b"<html>redesigned</html>", date(2026, 12, 22))


def test_the_gdpnow_workbook_becomes_dated_nowcasts():
    pytest.importorskip("openpyxl")                # optional (requirements-manhattan-data.txt); CI installs requirements.txt only
    import io as _io
    from datetime import datetime as dt

    import openpyxl
    wb = openpyxl.Workbook()
    a = wb.active
    a.title = "TrackingArchives"
    a.append(["Forecast Date", "Quarter being forecasted", "PCE", "GDP Nowcast"])
    a.append([dt(2019, 5, 1), dt(2019, 6, 30), 4.5, 1.1])
    h = wb.create_sheet("TrackingHistory")
    h.append([None, None, dt(2019, 7, 31), dt(2019, 8, 1)])
    h.append(["Evolution of GDP nowcast and components for 2019q3", None, None, None])
    h.append(["GDP", "GDP Nowcast", 1.9, 2.0])
    buf = _io.BytesIO()
    wb.save(buf)
    raw = FC.gdpnow_xlsx(buf.getvalue(), date(2019, 8, 2))
    assert V.parse_vintage(V.SOURCES["atl_gdpnow"], raw) == [
        ("gdpnow", date(2019, 4, 1), 1.1, date(2019, 5, 1)), ("gdpnow", date(2019, 7, 1), 1.9, date(2019, 7, 31)),
        ("gdpnow", date(2019, 7, 1), 2.0, date(2019, 8, 1))]
    with pytest.raises(V.VintageError):
        FC.gdpnow_xlsx(b"<html/>", date(2019, 8, 2))


def test_primary_dealer_coupon_positions_are_the_sum_of_the_seven_buckets():
    import json

    def fetch(u, h):
        key = u.rsplit("/", 1)[1][:-5]
        pts = [{"asofdate": "2026-12-09", "keyid": key, "value": "10"}]
        if key != "PDPOSGSC-G21":
            pts.append({"asofdate": "2026-12-16", "keyid": key, "value": "20"})       # one bucket not yet out
        return json.dumps({"pd": {"timeseries": pts}}).encode()
    raw = FC.build_nyfed_pd(fetch, date(2026, 12, 22))
    assert V.parse_vintage(V.SOURCES["nyfed_pd"], raw) == [("primary_dealer_positions", date(2026, 12, 9), 70.0,
                                                             None)]
    assert len(FC.PD_COUPONS) == 7


def test_the_lag_audit_flags_a_declared_lag_that_reads_ahead_of_the_source():
    """scripts/manhattan_lag_audit.py on a synthetic SNB file: the newest day published is 30 November (stated
    PublishingDate 1 December); with the monthly-republish lag no look-ahead, with a 1-day lag the audit flags it."""
    import importlib.util
    from datetime import datetime as dt
    spec = importlib.util.spec_from_file_location("lagaudit", ROOT / "scripts" / "manhattan_lag_audit.py")
    LA = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(LA)
    raw = ('"CubeId";"rendeiduebd"\n"PublishingDate";"2026-12-01 14:30"\n\n"Date";"D0";"D1";"Value"\n'
           '"2026-11-30";"CHF";"2J";"-0.1"\n').encode()
    rows = LA.audit_source("snb_2y", fetch=lambda u, h: raw, now=dt(2026, 12, 23, 7, 40, tzinfo=timezone.utc))
    assert rows[0]["status"] == "ok" and rows[0]["published"] == "2026-12-01"
    assert "boe_glc_2y" in LA.candidates() and "bis_eer_weights" not in LA.candidates()
    import dataclasses
    fast = dataclasses.replace(V.SOURCES["snb_2y"], release_lag_days=1)
    old = V.SOURCES["snb_2y"]
    V.SOURCES["snb_2y"] = fast
    saved = V.MONTH_END_SESSIONS.pop("snb_2y")
    try:
        rows = LA.audit_source("snb_2y", fetch=lambda u, h: raw, now=dt(2026, 12, 23, 7, 40, tzinfo=timezone.utc))
        assert rows[0]["status"].startswith("look-ahead")
    finally:
        V.SOURCES["snb_2y"] = old
        V.MONTH_END_SESSIONS["snb_2y"] = saved


def test_sources_of_ref_follows_derivations_events_and_calendars_and_refuses_the_unserved():
    assert FC.sources_of_ref("fx_reserves:CO") == ("imf_il_reserves_co",)
    assert FC.sources_of_ref("us_de_10y") == ("buba_10y", "fred_dgs10")
    assert FC.sources_of_ref("current_account:TH") == ("bot_ca", "imf_er_q", "imf_qnea_gdp")
    assert FC.sources_of_ref("cot_tff:EUR") == ("cftc_release", "cftc_tff")          # the weeks' release calendar
    assert FC.sources_of_ref("record:ecb_purchase_dates") == ("cb_decisions",)
    for ref in ("nonsense_key", "current_account:CO", "cb_balance_sheets:boe_rel"):
        with pytest.raises(KeyError):
            FC.sources_of_ref(ref)


def test_first_seen_by_date_is_the_latest_input_sighting_known_at_each_close(tmp_path):
    import subprocess

    from manhattan.ops import store as ST
    remote = tmp_path / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remote)], check=True)
    led = ST.Store(workdir=tmp_path / "w", remote=str(remote), run_id="t", commit="c" * 40).open()
    src = V.SOURCES["fred_dgs2"]
    for day, rows in ((date(2027, 1, 5), [("2027-01-04", "4.25")]), (date(2027, 1, 7), [("2027-01-04", "4.25"),
                                                                                         ("2027-01-06", "4.30")])):
        raw = FC.fredgraph_to_realtime(("observation_date,DGS2\n" + "".join(f"{a},{b}\n" for a, b in rows)).encode(),
                                       day)
        it, files = V.capture_vintage_intent(src, raw, datetime(day.year, day.month, day.day, 23, 0,
                                                                tzinfo=timezone.utc))
        led.write([it], "capture", files)
    days = [date(2027, 1, 4), date(2027, 1, 6), date(2027, 1, 7), date(2027, 1, 8)]
    got = FC.first_seen_by_date(led, ("fred_dgs2",), days)
    assert got[date(2027, 1, 4)] == (None, False)                   # nothing known at the 4th's close
    assert got[date(2027, 1, 6)][0] == got[date(2027, 1, 7)][0] == date(2027, 1, 6)   # the 4th's value, seen 5th pm
    assert got[date(2027, 1, 8)][0] == date(2027, 1, 8)             # the 6th's value, seen after the 7th's close


def test_xls_converters_fail_closed_without_xlrd(monkeypatch):
    """Master's C2: where the optional xlrd is absent (the tests workflow installs requirements.txt only), the .xls
    converters raise VintageError (a format failure, recorded as such), never ModuleNotFoundError."""
    import sys
    monkeypatch.setitem(sys.modules, "xlrd", None)
    for conv in (FC.gpr_xls, FC.acm_xls):
        with pytest.raises(V.VintageError, match="needs xlrd"):
            conv(b"\xd0\xcf\x11\xe0 not really", date(2026, 12, 23))


def test_xlsx_readers_fail_closed_without_openpyxl(monkeypatch):
    """Master (31 December): where the optional openpyxl is absent, the .xlsx readers raise VintageError with a
    clear message, never ModuleNotFoundError (GDPNow, the DANE annex, the BoE yield-curve archive)."""
    import io
    import sys
    import zipfile
    from manhattan.ops import dane_emm as D
    monkeypatch.setitem(sys.modules, "openpyxl", None)
    with pytest.raises(V.VintageError, match="needs openpyxl"):
        FC.gdpnow_xlsx(b"PK\x03\x04 not really", date(2026, 12, 23))
    with pytest.raises(V.VintageError, match="needs openpyxl"):
        D.read_sheets(b"PK\x03\x04 not really")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("GLC Nominal daily data 2025.xlsx", b"x")
    with pytest.raises(V.VintageError, match="needs openpyxl"):
        V.parse_vintage(V.SOURCES["boe_glc_2y"], buf.getvalue())
