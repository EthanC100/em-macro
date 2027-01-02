"""Forward chunk 5. Japan MoF weekly bond flows (``jp_mof_flows`` + ``jp_mof_release``): the ``week.csv`` converter,
the release schedule parser, the release-calendar builder and the replay with its holiday fallback lags. And the NY
Fed ACM workbook converter (``nyfed_acm``).

Synthetic vendor-layout fixtures only (MoF's cp932 layout as read on 23 December 2026, made-up values): no fetch.
"""
from __future__ import annotations

import csv
import io
import subprocess
import sys
import types
from datetime import date, datetime, timedelta, timezone

import pytest

from manhattan.ops import forward_capture as F
from manhattan.ops import store as ST
from manhattan.ops import vintages as V

UTC = timezone.utc

_HEAD = [
    ["対外及び対内証券売買契約等の状況　(週次・指定報告機関ベース）"] + [""] * 18 + ["最終更新日  令和8年12月17日", "", "", ""],
    ["International Transactions in Securities (Weekly; based on reports from designated major investors)"]
    + [""] * 18 + ["Final Update  December  17 , 2026", "", "", ""],
    [""] * 23,
    [""] * 19 + ["Unit: 100 million Yen", "", "", ""],
    ["", "1. Portfolio Investment Assets"] + [""] * 10 + ["2. Portfolio Investment Liabilities"] + [""] * 10,
    ["", "Equity and investment fund shares", "", "", " Long-term debt securities", "", "", "Subtotal",
     "Short-term debt securities", "", "", "Total"] + [""] * 11,
    ["", "Acquisition", "Disposition", "Net", "Acquisition", "Disposition", "Net", "Net", "Acquisition",
     "Disposition", "Net", "Net"] + [""] * 11,
]


def _week(label: str, net: str) -> list:
    return [label, "1,000 ", "900 ", "100 ", "20,000 ", "19,000 ", net, "1,100 ", "10 ", "5 ", "5 ", "1,105 "] \
        + ["1 "] * 11


def mof_csv(weeks, head=_HEAD) -> bytes:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\r\n")
    w.writerows(head)
    w.writerows(_week(lab, net) for lab, net in weeks)
    w.writerow(["   (Note 2)", "Totals may not add due to rounding."] + [""] * 21)
    return buf.getvalue().encode("cp932")


WEEKS = [("2006．12．24～ 12．30", "1,709 "), ("2006．12．31～ 2007．1．6", "-798 "),
         ("2026．12．6～12．12", "6,115 "), ("2026．12．13～12．19", "-2,000 ")]


def test_converter_serves_residents_long_term_bond_net_by_week_end():
    out = F.mof_week(mof_csv(WEEKS), date(2026, 12, 23)).decode().splitlines()
    assert out == ["week_ending,pia_lt_debt_net", "2006-12-30,1709", "2007-01-06,-798", "2026-12-12,6115",
                   "2026-12-19,-2000"]
    rows = V.parse_vintage(V.SOURCES["jp_mof_flows"], F.mof_week(mof_csv(WEEKS), date(2026, 12, 23)))
    assert rows[2] == ("jp_mof_flows", date(2026, 12, 12), 6115.0, None)


def test_week_label_without_the_end_year_rolls_over_the_year_end():
    assert F._mof_week_end("2026．12．27～ 1．2") == date(2027, 1, 2)
    assert F._mof_week_end("期間") is None


def test_a_moved_column_fails_closed():
    moved = [r[:] for r in _HEAD]
    moved[6] = ["", "Acquisition", "Disposition", "Net", "Net", "Acquisition", "Disposition", "Net"] + [""] * 15
    with pytest.raises(V.VintageError, match="header"):
        F.mof_week(mof_csv(WEEKS, moved), date(2026, 12, 23))
    with pytest.raises(V.VintageError):
        F.mof_week("not, the file\n".encode("cp932"), date(2026, 12, 23))


SCHEDULE = """<table><tr><th>公表予定日</th><th>内容</th></tr>
<tr><td>令和8年10月1日（木）</td><td>令和8年9月13日～9月19日、令和8年9月20日～9月26日</td></tr>
<tr><td>令和8年11月10日（火）</td><td>令和8年10月</td></tr>
<tr><td>令和8年12月17日（木）</td><td>令和8年12月6日～12月12日</td></tr>
<tr><td>令和8年12月24日（木）</td><td>令和8年12月13日～12月19日</td></tr>
<tr><td>令和9年1月7日（木）</td><td>令和8年12月20日～12月26日、令和8年12月27日～令和9年1月2日</td></tr>
</table>""".encode()


def test_schedule_maps_each_week_to_its_release_day_and_skips_months():
    s = F.mof_schedule(SCHEDULE)
    assert s == {date(2026, 9, 19): date(2026, 10, 1), date(2026, 9, 26): date(2026, 10, 1),
                 date(2026, 12, 12): date(2026, 12, 17), date(2026, 12, 19): date(2026, 12, 24),
                 date(2026, 12, 26): date(2027, 1, 7), date(2027, 1, 2): date(2027, 1, 7)}
    with pytest.raises(V.VintageError):
        F.mof_schedule(b"<p>no table</p>")


def _fetcher(final="December  17 , 2026", weeks=WEEKS[:3]):
    head = [r[:] for r in _HEAD]
    head[1][19] = f"Final Update  {final}"

    def fetch(url, headers=()):
        return SCHEDULE if url.endswith("schedule.htm") else mof_csv(weeks, head)
    return fetch


def _releases(raw):
    return {dict(e.attributes)["period"]: e.event_date for e in V.parse_events(V.EVENT_SOURCES["jp_mof_release"], raw)}


def test_release_builder_takes_the_actual_day_of_the_newest_week():
    on_time = _releases(F.build_jp_mof_release(_fetcher(), date(2026, 12, 18)))
    assert on_time["2026-12-12"] == date(2026, 12, 17) and on_time["2027-01-02"] == date(2027, 1, 7)
    late = _releases(F.build_jp_mof_release(_fetcher("December  18 , 2026"), date(2026, 12, 18)))
    assert late["2026-12-12"] == date(2026, 12, 18)                 # out a day late: the later day is the release
    early = _releases(F.build_jp_mof_release(_fetcher("December  16 , 2026"), date(2026, 12, 18)))
    assert early["2026-12-12"] == date(2026, 12, 17)                # never earlier than the schedule said
    assert F.check("jp_mof_release", F.build_jp_mof_release(_fetcher(), date(2026, 12, 18)),
                   date(2026, 12, 18))["rows"] == 6


def test_fallback_lag_is_longer_in_mofs_holiday_windows():
    src = V.SOURCES["jp_mof_flows"]
    assert V.lag_days(src, date(2026, 12, 12)) == 10
    assert V.lag_days(src, date(2026, 12, 26)) == 21 and V.lag_days(src, date(2027, 1, 2)) == 21
    assert V.lag_days(src, date(2019, 4, 27)) == 21                 # Golden Week 2019: out 10 May (13 days)
    assert V.lag_days(src, date(2026, 9, 19)) == 21                 # Silver Week 2026: out 1 October (12 days)
    assert V.lag_days(src, date(2020, 7, 18)) == 10                 # Olympic holidays 2020: 4th business day 27 July
    assert V.lag_days(src, date(2026, 1, 10)) == 10


@pytest.fixture
def ledger(tmp_path):
    remote = tmp_path / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remote)], check=True)
    return ST.Store(workdir=tmp_path / "w", remote=str(remote), run_id="t", commit="c" * 40).open()


def _put(ledger, intent_files):
    it, files = intent_files
    ledger.write([it], "capture", files)


def test_replay_stamps_weeks_on_their_calendar_day_and_history_on_the_fallback(ledger):
    src, cal = V.SOURCES["jp_mof_flows"], V.EVENT_SOURCES["jp_mof_release"]
    seen = datetime(2026, 12, 17, 6, 0, tzinfo=UTC)                 # 15:00 Tokyo on 17 December, the release day
    _put(ledger, V.capture_event_intent(cal, F.build_jp_mof_release(_fetcher(), date(2026, 12, 18)), seen))
    hist = [("2026．11．22～11．28", "100 "), ("2026．11．29～12．5", "200 "), ("2026．12．6～12．12", "300 ")]
    _put(ledger, V.capture_vintage_intent(src, F.mof_week(mof_csv(hist), seen.date()), seen))
    nxt = datetime(2026, 12, 24, 3, 0, tzinfo=UTC)
    _put(ledger, V.capture_vintage_intent(src, F.mof_week(mof_csv(hist + [("2026．12．13～12．19", "400 ")]),
                                                          nxt.date()), nxt))
    vs = V.vintages(ledger, {"jp_mof_flows": src}, V.event_table(ledger, V.EVENT_SOURCES))
    first = {p: vs.versions[("jp_mof_flows", p)][0][0] for p in
             (date(2026, 11, 28), date(2026, 12, 12), date(2026, 12, 19))}
    assert first[date(2026, 12, 12)] == date(2026, 12, 17)          # its calendar day (08:50 Tokyo, before the close)
    assert ("jp_mof_flows", date(2026, 12, 19)) in vs.versions and not vs.late
    assert first[date(2026, 12, 19)] == date(2026, 12, 24)          # scheduled 24 December, first seen that day
    assert first[date(2026, 11, 28)] == date(2026, 12, 8)           # not in the calendar: week end + 10 days


# ---- NY Fed ACM workbook (nyfed_acm): xlrd replaced by a stand-in serving the publisher's sheet layout

class _Sheet:
    def __init__(self, rows):
        self.rows, self.nrows = rows, len(rows)

    def row_values(self, k):
        return self.rows[k]


def _fake_xlrd(monkeypatch, head=None):
    cols = head or (["DATE"] + [f"ACMY{k:02d}" for k in range(1, 11)] + [f"ACMTP{k:02d}" for k in range(1, 11)])
    sheets = {"ACM Monthly": _Sheet([cols, ["30-Nov-2026"] + [0.5] * (len(cols) - 1)]),
              "ACM Daily": _Sheet([cols] + [[d] + [0.5 + i / 10 + j / 100 for j in range(1, len(cols))]
                                            for i, d in enumerate(["18-Dec-2026", "21-Dec-2026", ""], 1)])}

    class Book:
        def sheet_by_name(self, name):
            return sheets[name]

    def open_workbook(file_contents):
        if not file_contents.startswith(b"\xd0\xcf"):
            raise ValueError("not an OLE2 file")
        return Book()
    monkeypatch.setitem(sys.modules, "xlrd", types.SimpleNamespace(open_workbook=open_workbook))


XLS = b"\xd0\xcf\x11\xe0 synthetic"


def test_acm_converter_reads_the_daily_sheet_with_iso_dates(monkeypatch):
    _fake_xlrd(monkeypatch)
    out = F.acm_xls(XLS, date(2026, 12, 23)).decode().splitlines()
    assert out[0].startswith("DATE,ACMY01") and out[0].endswith("ACMTP10")
    assert [r.split(",")[0] for r in out[1:]] == ["2026-12-18", "2026-12-21"]
    info = F.check("nyfed_acm", F.acm_xls(XLS, date(2026, 12, 23)), date(2026, 12, 23))
    assert info["last_period"] == date(2026, 12, 21) and not info["stale"]


def test_acm_converter_refuses_a_workbook_without_the_ten_year_premium(monkeypatch):
    _fake_xlrd(monkeypatch, ["DATE", "ACMY10"])
    with pytest.raises(V.VintageError, match="ACMTP10"):
        F.acm_xls(XLS, date(2026, 12, 23))
    with pytest.raises(V.VintageError, match="workbook"):
        F.acm_xls(b"<html>moved</html>", date(2026, 12, 23))


# ---- CPC weekly degree days (cpc_hdd, cpc_cdd): the current week's file, fetched nightly

def _cpc(kind="HEATING", us=" UNITED STATES     162  -24  -23    1066  -332  -238   -24   -18"):
    return (f"\n              {kind} DEGREE DAY DATA WEEKLY SUMMARY\n"
            "     POPULATION-WEIGHTED STATE,REGIONAL,AND NATIONAL AVERAGES\n"
            "          LAST DATE OF DATA COLLECTION PERIOD IS DEC 19, 2026\n"
            " ALABAMA           128    -7  -13     594  -250  -377   -30   -39\n" + us + "\n").encode("latin-1")


def test_cpc_plans_fetch_the_current_week_nightly_and_fail_closed():
    for sid, kind, name in (("cpc_hdd", "HEATING", "hdd_dev"), ("cpc_cdd", "COOLING", "cdd_dev")):
        plan = F.FORWARD[sid]
        assert plan.automatic and plan.cadence == "nightly" and plan.urls[0].endswith(".txt")
        info = F.check(sid, _cpc(kind), date(2026, 12, 23))
        assert info["last_period"] == date(2026, 12, 19) and not info["stale"]
        assert V.parse_vintage(V.SOURCES[sid], _cpc(kind))[0][:3] == (name, date(2026, 12, 19), -24.0)
        with pytest.raises(F.ForwardCaptureError, match="format"):
            F.check(sid, _cpc(kind, us=""), date(2026, 12, 23))
    assert F.check("cpc_hdd", _cpc(), date(2027, 1, 20))["stale"]       # a file that stops updating is flagged


# ---- DANE EMMET (dane_emm): the newest national annex under its printed publication day

def _emmet_xlsx() -> bytes:
    import openpyxl
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "7. Indices total por clase "
    ws.append(["Dominios", "AÑO", "MES ", "Clases industriales", "Producción \nNominal", "Producción \nreal"])
    for y in (2025, 2026):
        for m in range(1, 11 if y == 2026 else 13):
            ws.append(["T_IND", y, m, "Total Industria", 1.0, 100.0 + (y - 2025) * 10 + m])
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _dane_page(day="15-dic-2026"):
    return (f'<p>Boletín técnico</p><span>{day}</span><a href="/files/b.pdf">Descargar</a>'
            '<p>Anexo total nacional</p><span>' + day + '</span>'
            '<a href="/files/operaciones/EMMET/anex-EMMET-TotalNacional-oct2026.xlsx">Descargar</a>').encode()


def test_dane_builder_dates_the_newest_annex_at_its_printed_day():
    pytest.importorskip("openpyxl")
    seen = []

    def fetch(url, headers=()):
        seen.append(url)
        return _dane_page() if "index.php" in url else _emmet_xlsx()
    raw = F.build_dane_emm(fetch, date(2026, 12, 23))
    assert seen[1] == "https://www.dane.gov.co/files/operaciones/EMMET/anex-EMMET-TotalNacional-oct2026.xlsx"
    rows = V.parse_vintage(V.SOURCES["dane_emm"], raw)
    assert {r[3] for r in rows} == {date(2026, 12, 15)} and max(r[1] for r in rows) == date(2026, 10, 1)
    assert rows[-1][2] == pytest.approx(100.0 * (120.0 / 110.0 - 1.0), abs=1e-6)
    assert F.check("dane_emm", raw, date(2026, 12, 23))["last_period"] == date(2026, 10, 1)
    with pytest.raises(V.VintageError, match="after the capture day"):
        F.build_dane_emm(lambda u, h=(): _dane_page("24-dic-2026") if "index.php" in u else _emmet_xlsx(),
                         date(2026, 12, 23))
    with pytest.raises(V.VintageError, match="annex"):
        F.build_dane_emm(lambda u, h=(): b"<p>moved</p>", date(2026, 12, 23))


# ---- USDA Ag in Drought (usdm_drought): chat 02's pin, the D1-D4 production-area share's change on the week

def _ag(points):
    import json
    return json.dumps({"d": [{"__type": "AgInDroughtSite.code.AffectedCropData2020", "Date": d, "None": 100 - d0,
                              "D0": d0, "D1": d1, "D2": 0, "D3": 0, "D4": 0} for d, d0, d1 in points]}).encode()


def test_drought_builder_serves_the_weekly_change_of_the_d1_to_d4_share():
    weeks = {"corn": [("2026-12-15", 30, 13), ("2026-12-08", 31, 14), ("2026-12-01", 40, 20), ("2026-11-17", 45, 25)],
             "soybeans": [("2026-12-15", 36, 20), ("2026-12-08", 40, 21), ("2026-12-01", 41, 30),
                          ("2026-11-17", 50, 33)],
             "winter wheat": [("2026-12-15", 62, 39), ("2026-12-08", 63, 40), ("2026-12-01", 63, 42),
                              ("2026-11-17", 70, 50)]}
    asked = []

    def fetch(url, headers=()):
        from urllib.parse import parse_qs, urlsplit
        import json
        q = parse_qs(urlsplit(url).query)
        asked.append(json.loads(q["ctype"][0]))
        assert json.loads(q["loc"][0]) == "United States" and dict(headers)["Content-Type"].startswith("application/json")
        return _ag(weeks[json.loads(q["ctype"][0])])
    raw = F.build_usdm_drought(fetch, date(2026, 12, 23))
    assert asked == ["corn", "soybeans", "winter wheat"]
    assert raw.decode().splitlines() == ["ValidStart,corn,soybeans,winter_wheat",
                                         "2026-12-08,-6.0,-9.0,-2.0", "2026-12-15,-1.0,-1.0,-1.0"]  # 17 Nov: a gap
    rows = V.parse_vintage(V.SOURCES["usdm_drought"], raw)
    assert ("drought_monitor:wheat", date(2026, 12, 15), -1.0, None) in rows
    assert V.lag_days(V.SOURCES["usdm_drought"], date(2026, 12, 15)) == 2            # Tuesday map, Thursday release
    assert F.check("usdm_drought", raw, date(2026, 12, 23))["last_period"] == date(2026, 12, 15)
    with pytest.raises(V.VintageError, match="Date / D1"):
        F.build_usdm_drought(lambda u, h=(): b'{"d": [{"Date": "2026-12-15"}]}', date(2026, 12, 23))


# ---- IMF IIP (imf_iip): nfa_gdp = net IIP / four quarters of USD GDP x 100 (chat 02's pin), first sighting

def _sdmx(rows):
    return ("DATAFLOW,COUNTRY,TIME_PERIOD,OBS_VALUE,SCALE\n"
            + "".join(f"IMF.STA:X,{c},{t},{v},6\n" for c, t, v in rows)).encode()


def test_iip_builder_divides_by_four_quarters_of_dollar_gdp():
    quarters = ["2025-Q3", "2025-Q4", "2026-Q1", "2026-Q2"]
    pages = {"IIP": _sdmx([("JPN", "2026-Q2", "300"), ("JPN", "2026-Q1", "290"), ("G163", "2026-Q2", "-50")]),
             "QNEA": _sdmx([("JPN", q, "15000") for q in quarters] + [("JPN", "2025-Q2", "15000")]
                           + [("G163", q, "100") for q in quarters[1:]]),            # EA misses 2025-Q3
             "ER": _sdmx([("JPN", q, "150") for q in ["2025-Q2"] + quarters] + [("G163", q, "0.9") for q in quarters])}
    seen = []

    def fetch(url, headers=()):
        seen.append(url)
        assert dict(headers)["Accept"] == "application/vnd.sdmx.data+csv"
        return pages[url.split("IMF.STA,")[1].split("/")[0]]
    rows = V.parse_vintage(V.SOURCES["imf_iip"], F.build_imf_iip(fetch, date(2026, 12, 23)))
    assert sorted(rows) == [("nfa_gdp:JP", date(2026, 3, 31), 290 / 400 * 100, date(2026, 12, 23)),
                            ("nfa_gdp:JP", date(2026, 6, 30), 75.0, date(2026, 12, 23))]   # 300 / (4 x 100)
    assert "G163+GBR" in seen[0] and seen[0].endswith("NETAL_P.NIIP.USD.Q?startPeriod=2023")
    pages["IIP"] = _sdmx([("JPN", "2026-Q2", "300000")])                               # 75,000%: a unit change
    with pytest.raises(V.VintageError, match="scale"):
        F.build_imf_iip(fetch, date(2026, 12, 23))
    pages["IIP"] = b"<html>maintenance</html>"
    with pytest.raises(V.VintageError, match="IIP"):
        F.build_imf_iip(fetch, date(2026, 12, 23))


# ---- master (23 December 2026): cpi_yoy for BR, CO, KR from the OECD revisions database's CPI vintages

_OECD_HEAD = "DATAFLOW,REF_AREA,FREQ,MEASURE,UNIT_MEASURE,ACTIVITY,EDITION,TIME_PERIOD,OBS_VALUE,OBS_STATUS,UNIT_MULT\n"


def _cp(area, edition, months):
    return "".join(f"X,{area},M,CP,IX,_Z,{edition},{p},{v},A,0\n" for p, v in months)


def test_oecd_cpi_vintages_give_year_on_year_within_each_edition_from_the_first_edition():
    old = [(f"{y}-{m:02d}", 100 + (y - 2000) * 12 + m) for y in (2000, 2001) for m in range(1, 13)]
    raw = (_OECD_HEAD + _cp("BRA", "200103", old[:14]) + _cp("BRA", "200104", old[:14] + [("2001-03", "150")])
           + _cp("POL", "200103", old[:14])).encode()                   # PL: splice refused, never from OECD
    rows = [r for r in V.parse_vintage(V.SOURCES["oecd_mei_revisions"], raw) if r[0].startswith("cpi_yoy")]
    assert {r[0] for r in rows} == {"cpi_yoy:BR"}
    got = {(r[1], r[3]): r[2] for r in rows}
    assert got == {(date(2001, 1, 1), date(2001, 3, 31)): round(100 * (113 / 101 - 1), 6),   # from Jan 2001 (start)
                   (date(2001, 2, 1), date(2001, 3, 31)): round(100 * (114 / 102 - 1), 6),
                   (date(2001, 1, 1), date(2001, 4, 30)): round(100 * (113 / 101 - 1), 6),
                   (date(2001, 2, 1), date(2001, 4, 30)): round(100 * (114 / 102 - 1), 6),
                   (date(2001, 3, 1), date(2001, 4, 30)): round(100 * (150 / 103 - 1), 6)}
    from manhattan.ops import source_catalogue as SC
    assert F.sources_of_ref("cpi_yoy:KR") == ("oecd_mei_revisions",)
    assert F.sources_of_ref("cpi_yoy:PL") == F.sources_of_ref("cpi_yoy:TH") == ("cpi_vintages",)
    assert F.sources_of_ref("cpi_yoy:US") == ("alfred_cpi",)
    assert "cpi_yoy:CO" in F.FORWARD["oecd_mei_revisions"].expect
    assert F.FORWARD["oecd_mei_revisions"].urls[-1].split("4.0/")[1].startswith("BRA+COL+CZE+HUN+KOR.M.CP")
    assert SC.panel_name("nfa_gdp:JP")["vintage"].startswith("latest-only")       # master: the IIP history


# ---- WASDE (usda_wasde): chat 02's pin, the ending-stocks revision in pp of use, newest year in both reports

_WASDE_COLS = ["WasdeNumber", "ReportDate", "ReportTitle", "Attribute", "ReliabilityProjection", "Commodity", "Region",
               "MarketYear", "ProjEstFlag", "AnnualQuarterFlag", "Value", "Unit", "ReleaseDate", "ReleaseTime",
               "ForecastYear", "ForecastMonth"]
_TABLES = {"corn": ("U.S. Feed Grain and Corn Supply and Use", "Corn"),
           "soybeans": ("U.S. Soybeans and Products Supply and Use (Domestic Measure)", "Oilseed, Soybean"),
           "wheat": ("U.S. Wheat Supply and Use", "Wheat")}


def _wasde(release, years):
    """years: {marketing year: (ending stocks, total use)}, the same for each crop."""
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(_WASDE_COLS)
    for title, comm in _TABLES.values():
        w.writerow(["1", "x", f"Reliability of {comm}", "Ending Stocks", "", comm, "United States", "", "", "Annual",
                    "99", "Million Bushels", release, "12:00:00", "", ""])          # no marketing year: ignored
        for y, (es, use) in years.items():
            for att, v in (("Ending Stocks", es), ("Use, Total", use)):
                w.writerow(["1", "x", title, att, "", comm, "United States", y, "", "Annual", f"{v:.2f}",
                            "Million Bushels", release, "12:00:00", "", ""])
    return buf.getvalue().encode("utf-8-sig")


def test_wasde_revision_uses_the_newest_year_in_both_reports_and_rolls_over_in_may():
    files = {"2026-04": _wasde("2026-04-09", {"2024/25": (1500, 15000), "2025/26": (2000, 16000)}),
             "2026-05": _wasde("2026-05-12", {"2024/25": (1500, 15000), "2025/26": (2080, 16100),
                                                 "2026/27": (1800, 16500)}),
             "2026-06": _wasde("2026-06-11", {"2025/26": (2080, 16100), "2026/27": (1750, 16400)}),
             "2026-08": _wasde("2026-08-12", {"2025/26": (2000, 16000), "2026/27": (1700, 16000)})}

    def fetch(url, headers=()):
        ym = url.rsplit("data-", 1)[1][:7]
        if ym not in files:
            raise OSError("404")
        return files[ym]
    rows = V.parse_vintage(V.SOURCES["usda_wasde"], F.build_usda_wasde(fetch, date(2026, 8, 20)))
    got = {(r[0], r[1]): r[2] for r in rows}
    assert got[("wasde_stocks_revision:corn", date(2026, 5, 12))] == round(100 * 80 / 16100, 6)   # May: April's year
    assert got[("wasde_stocks_revision:wheat", date(2026, 6, 11))] == round(100 * -50 / 16400, 6)   # projected year
    assert not any(r[1] == date(2026, 8, 12) for r in rows)                     # July missing: no August value
    assert all(r[1] == r[3] for r in rows)                                     # period = the release date
    with pytest.raises(V.VintageError, match="consecutive"):
        F.build_usda_wasde(lambda u, h=(): files["2026-04"] if "2026-04" in u else b"<html>not found</html>",
                           date(2026, 8, 20))
    with pytest.raises(V.VintageError, match="WASDE"):
        F.wasde_report(b"a,b\n1,2\n")


# ---- master's split-source cpi_yoy: HU from the OECD vintages to 2025-12, KSH after (splice test passed)

def _ksh(rows_yoy, rows_mom=()):
    lines = ["1.2.1.2. The consumer price index by main consumption groups;;;;;;;;;;",
             "Year;Period;Food;Alcoholic beverages, tobacco;Clothing and footwear;Consumer durable goods;Fuel and power;"
             "Other goods, including motor fuels;Services;Total;Consumer price index of pensioners",
             "Corresponding period of the previous year = 100.0%;;;;;;;;;;"]
    for y, m, v in rows_yoy:
        lines.append(f"{y};{m};101,0;102,0;100,0;99,0;100,0;100,0;104,0;{v};101,0")
    lines.append("Previous month = 100.0%;;;;;;;;;;")
    for y, m, v in rows_mom:
        lines.append(f"{y};{m};100,1;100,2;100,0;99,9;100,0;100,0;100,4;{v};100,1")
    return ("\r\n".join(lines) + "\r\n").encode("cp1250")


def test_ksh_cpi_reads_the_previous_year_block_total_and_serves_from_the_split():
    raw = _ksh([("2025", "December", "104,1"), ("2026", "January", "102,1"), ("", "February", "101,4"),
                ("", "March", "")], [("2026", "January", "100,9")])
    yoy = F.ksh_cpi_yoy(raw)
    assert yoy == {date(2025, 12, 1): 4.1, date(2026, 1, 1): 2.1, date(2026, 2, 1): 1.4}    # never the m/m block
    rows = V.parse_vintage(V.SOURCES["ksh_cpi"], F.ksh_cpi(raw, date(2026, 12, 23)))
    assert [(r[0], r[1], r[2]) for r in rows] == [("cpi_yoy:HU", date(2026, 1, 1), 2.1),
                                                   ("cpi_yoy:HU", date(2026, 2, 1), 1.4)]   # 2025-12 is OECD's
    assert V.lag_days(V.SOURCES["ksh_cpi"], date(2026, 11, 1)) > 29                    # month end + 15 sessions
    with pytest.raises(V.VintageError):
        F.ksh_cpi_yoy("nothing;here\n".encode("cp1250"))


def test_the_split_is_declared_and_oecd_rows_after_the_freeze_are_not_served():
    from manhattan.ops import source_catalogue as SC
    a = SC.panel_name("cpi_yoy:HU")
    assert a["sources"] == ["ksh_cpi", "oecd_mei_revisions"] and F.sources_of_ref("cpi_yoy:HU") == tuple(a["sources"])
    assert [(x["source"], x["from"], x["to"]) for x in a["split"]] == [("oecd_mei_revisions", "1999-04", "2025-12"),
                                                                       ("ksh_cpi", "2026-01", None)]
    assert a["splice"]["max_abs_diff_pp"] <= 0.1 and a["splice"]["months"] > 0
    import json
    json.dumps(a)                                                               # manifest-safe
    old = [(f"{y}-{m:02d}", 100 + (y - 2024) * 5 + m / 10) for y in (2024, 2025, 2026) for m in range(1, 13)]
    raw = (_OECD_HEAD + _cp("HUN", "202612", old)).encode()
    hu = [r for r in V.parse_vintage(V.SOURCES["oecd_mei_revisions"], raw) if r[0] == "cpi_yoy:HU"]
    assert hu and max(r[1] for r in hu) == date(2025, 12, 1)                    # 2026 is KSH's, not OECD's
    for cc in ("PL",):                                                          # splice failed: no split, a gap
        assert F.sources_of_ref(f"cpi_yoy:{cc}") == ("cpi_vintages",)
        assert "split refused" in SC.panel_name(f"cpi_yoy:{cc}")["detail"]


def test_splice_test_is_the_recent_window_rule_and_fails_closed():
    months = [date(2020 + k // 12, k % 12 + 1, 1) for k in range(72)]           # 2020-01 .. 2025-12
    nat = {m: 2.0 for m in months}
    oecd = {m: 2.05 for m in months}
    oecd[months[0]] = 9.0                                                      # outside the last 60: ignored
    r = F.splice_test(nat, oecd, before=date(2026, 1, 1))
    assert r["ok"] and r["months"] == 60 and r["first"] == date(2021, 1, 1) and r["max_full_pp"] == 7.0
    oecd[months[-1]] = 2.2                                                     # inside the window: refused
    assert not F.splice_test(nat, oecd, before=date(2026, 1, 1))["ok"]
    assert F.splice_test(nat, oecd, before=date(2025, 12, 1))["ok"]            # window 2020-12..2025-11: within
    short = {m: 2.0 for m in months[-59:]}
    assert not F.splice_test(short, short, before=date(2026, 1, 1))["ok"]      # fewer than 60: fail closed
    assert not F.splice_test({months[0]: 2.0}, {months[1]: 2.0})["ok"]          # no overlap
    from manhattan.ops import source_catalogue as SC
    assert SC.SPLICE_RULE["window_months"] == F.SPLICE_WINDOW == 60
    assert all(v["months"] == 60 and v["max_abs_diff_pp"] <= 0.1 for v in SC.CPI_SPLICE.values())


def test_czso_cpi_reads_the_same_month_rows_and_serves_from_the_split():
    head = '"Ukazatel","Území","Měsíce","Hodnota","MJ_TEXT","MJ_SYMBOL","POZNAMKA","POZNAMKA_TEXT"\n'
    rows = [("Přírůstek indexu spotřebitelských cen ke stejnému měsíci předchozího roku", "prosinec 2025", "2.1"),
            ("Přírůstek indexu spotřebitelských cen ke stejnému měsíci předchozího roku", "leden 2026", "1.6"),
            ("Přírůstek indexu spotřebitelských cen k předchozímu měsíci", "leden 2026", "0.9"),
            ("Přírůstek průměrného ročního indexu spotřebitelských cen - měsíční", "leden 2026", "2.0")]
    raw = (head + "".join(f'"{u}","Česko","{m}","{v}","procento","%","",""\n' for u, m, v in rows)).encode("utf-8")
    assert F.czso_cpi_yoy(raw) == {date(2025, 12, 1): 2.1, date(2026, 1, 1): 1.6}
    got = V.parse_vintage(V.SOURCES["czso_cpi"], F.czso_cpi(raw, date(2026, 12, 23)))
    assert [(r[0], r[1], r[2]) for r in got] == [("cpi_yoy:CZ", date(2026, 1, 1), 1.6)]
    assert F.sources_of_ref("cpi_yoy:CZ") == ("czso_cpi", "oecd_mei_revisions")
    with pytest.raises(V.VintageError):
        F.czso_cpi_yoy(b"a,b\n1,2\n")


# ---- SNOTEL (nrcs_snotel): chat 02's pin, West-wide aggregate SWE vs the 1991-2020 median, Sundays, in season

def _snotel(days):
    """days: {iso day: [(swe, median), ...]} per site."""
    lines = ["#comment line", "Date,Station Id,Station Name,Snow Water Equivalent (in) Start of Day Values,"
             "Median Snow Water Equivalent (1991-2020) (in) Start of Day Values"]
    for d, sites in days.items():
        for k, (sw, md) in enumerate(sites):
            lines.append(f"{d},{k},Site {k},{'' if sw is None else sw},{'' if md is None else md}")
    return ("\n".join(lines) + "\n").encode()


def test_snotel_index_is_the_aggregate_ratio_on_sundays_in_season():
    idx = F.snotel_west_index(_snotel({"2026-12-20": [(10.0, 8.0), (1.0, 4.0), (2.0, 0.0), (None, 5.0)]}))
    assert idx == {date(2026, 12, 20): round(100 * 11 / 12 - 100, 6)}         # median 0 and missing SWE skipped
    asked = []

    def fetch(url, headers=()):
        asked.append(url)
        return _snotel({"2026-12-19": [(5.0, 5.0)], "2026-12-20": [(6.0, 5.0)], "2026-12-13": [(4.0, 5.0)]})
    rows = V.parse_vintage(V.SOURCES["nrcs_snotel"], F.build_nrcs_snotel(fetch, date(2026, 12, 23)))
    assert [(r[0], r[1], r[2]) for r in rows] == [("snowpack", date(2026, 12, 13), -20.0),
                                                   ("snowpack", date(2026, 12, 20), 20.0)]    # Sundays only
    assert "2026-12-02,2026-12-22" in asked[0] and 'state=%22WY%22' not in asked[0] and 'state="WY"' in asked[0]
    assert V.lag_days(V.SOURCES["nrcs_snotel"], date(2026, 12, 20)) == 1                     # known Monday
    assert not F._in_snow_season(date(2026, 7, 5)) and not F._in_snow_season(date(2026, 10, 25))
    assert F._in_snow_season(date(2026, 11, 1)) and F._in_snow_season(date(2027, 3, 1))
    assert F.snotel_west_index(_snotel({"2026-07-05": [(0.0, 0.0)]})) == {}                 # never 0 or -100
    from manhattan.ops import source_catalogue as SC
    assert SC.panel_name("snowpack")["vintage"].startswith("QC-revised")
    with pytest.raises(V.VintageError):
        F.snotel_west_index(b"<html>maintenance</html>")


def test_snotel_out_of_season_rereads_the_last_in_season_weeks():
    asked = []
    F.build_nrcs_snotel(lambda u, h=(): asked.append(u) or _snotel({"2026-06-14": [(1.0, 2.0)]}), date(2026, 8, 3))
    m, d = min(F.SNOWPACK_SEASON[1], F.MELT_OUT)
    assert f",2026-{m:02d}-{d:02d}/" in asked[0]


def test_slow_hosts_get_a_longer_fetch_timeout(monkeypatch):
    import urllib.request
    seen = []

    class _R:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self):
            return b"ok"
    monkeypatch.setattr(urllib.request, "urlopen", lambda req, timeout: seen.append(timeout) or _R())
    F.http_fetch("https://wcc.sc.egov.usda.gov/reportGenerator/x")
    F.http_fetch("https://api.imf.org/x")
    F.http_fetch("https://api.imf.org/x", timeout=5)
    assert seen == [240.0, 60.0, 5]
