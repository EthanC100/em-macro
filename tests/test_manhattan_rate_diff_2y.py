"""Master's queue (a): more 2-year government yields for rate_diff_2y (B1-F11). The four new layouts are parsed from
synthetic files in the vendors' layouts (fictitious values), and the catalogue serves each new country as a
point-in-time diff against the US 2-year, with the countries still unserved named with their reason."""
from __future__ import annotations

import io
import zipfile
from pathlib import Path
from datetime import date, datetime, timedelta

import pytest

from manhattan.ops import source_catalogue as C
from manhattan.ops import vintages as V

SERVED = ("CA", "SE", "EU", "JP", "CH", "AU", "GB", "NO")
ALL = ("AU", "BR", "CA", "CH", "CL", "CO", "CZ", "EU", "GB", "HU", "JP", "KR", "MX", "NO", "NZ", "PL", "SE", "TH",
       "ZA")


def test_mof_jgb_csv_reads_both_blocks_and_skips_dashes_and_the_shift_jis_footnote():
    raw = ("Interest Rate,,,(Unit : %)\r\nDate,1Y,2Y,3Y\r\n1974/9/24,9.1,8.2,-\r\n2019/1/4,0.11,-,0.13\r\n"
           "Interest Rate (January 2019),,,(Unit : %)\r\nDate,1Y,2Y,3Y\r\n2019/1/7,0.12,0.21,0.14\r\n,,,\r\n"
           '"  ※If you cannot download the latest csv data, please clear the cache"\r\n').encode("cp932")
    rows = V.parse_vintage(V.SOURCES["mof_jgb_2y"], raw)
    assert rows == [("y2:JP", date(1974, 9, 24), 8.2, None), ("y2:JP", date(2019, 1, 7), 0.21, None)]
    assert V.SOURCES["mof_jgb_2y_hist"].series_map == (("2Y", "y2:JP"),)
    with pytest.raises(V.VintageError, match="Date"):
        V.parse_vintage(V.SOURCES["mof_jgb_2y"], b"nothing\n")


def test_snb_csv_with_two_dimensions_keys_on_both():
    raw = ('\ufeff"CubeId";"rendeiduebd"\n"PublishingDate";"2019-02-01 14:30"\n\n"Date";"D0";"D1";"Value"\n'
           '"2019-01-04";"CHF";"2J";"-0.71"\n"2019-01-04";"EUR";"2J";"-0.6"\n"2019-01-04";"CHF";"5J";"-0.4"\n'
           '"2019-01-07";"CHF";"2J";\n').encode("utf-8")
    assert V.parse_vintage(V.SOURCES["snb_2y"], raw) == [("y2:CH", date(2019, 1, 4), -0.71, None)]


def test_rba_csv_reads_the_series_id_row():
    raw = ("\ufeffF2 CAPITAL MARKET YIELDS - GOVERNMENT BONDS - DAILY\nTitle,2 year,3 year\n"
           "Units,Per cent per annum,Per cent per annum\n\nSeries ID,FCMYGBAG2D,FCMYGBAG3D\n"
           "02-Jan-2019,1.80,1.85\n03-Jan-2019,,1.82\n").encode("utf-8")
    assert V.parse_vintage(V.SOURCES["rba_2y"], raw) == [("y2:AU", date(2019, 1, 2), 1.8, None)]
    with pytest.raises(V.VintageError, match="Series ID"):
        V.parse_vintage(V.SOURCES["rba_2y"], b"Title,x\n02-Jan-2019,1\n")


def _glc_zip(files: dict) -> bytes:
    from openpyxl import Workbook
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name, (sheet, rows) in files.items():
            wb = Workbook()
            wb.active.title = "info"
            ws = wb.create_sheet(sheet)
            ws.append([None, "UK nominal spot curve"])
            ws.append([])
            ws.append(["Maturity"])
            ws.append(["years:", 0.5, 1, 1.5, 2, 2.5])
            for r in rows:
                ws.append(r)
            b = io.BytesIO()
            wb.save(b)
            z.writestr(name, b.getvalue())
    return buf.getvalue()


def test_boe_glc_zip_reads_the_two_year_spot_from_old_and_new_sheet_names():
    pytest.importorskip("openpyxl")                # optional (requirements-manhattan-data.txt); CI installs requirements.txt only
    raw = _glc_zip({
        "GLC Nominal daily data_1979 to 1984.xlsx": ("4. nominal spot curve",
                                                     [[datetime(1979, 1, 2), None, 11.4, 11.7, 11.9, 12.1]]),
        "GLC Nominal daily data_2025 to present.xlsx": ("4. spot curve",
                                                        [["Refresh"] * 6, [datetime(2025, 1, 1)],
                                                         [datetime(2025, 1, 2), 4.4, 4.3, 4.2, 4.19, 4.18]]),
        "GLC Real daily data_2025 to present.xlsx": ("4. spot curve", [[datetime(2025, 1, 2), 9, 9, 9, 9, 9]]),
    })
    assert V.parse_vintage(V.SOURCES["boe_glc_2y"], raw) == [("y2:GB", date(1979, 1, 2), 11.9, None),
                                                            ("y2:GB", date(2025, 1, 2), 4.19, None)]
    with pytest.raises(V.VintageError, match="Nominal"):
        V.parse_vintage(V.SOURCES["boe_glc_2y"], _glc_zip({"other.xlsx": ("4. spot curve", [])}))


def test_every_new_source_is_a_market_yield_with_its_publication_lag():
    """MoF and BoE publish by the next business day; RBA F2 weekly (Fridays) and the SNB's timing is unconfirmed,
    so both use 12 calendar days, at least 8 business days (chat 04's look-ahead audit A1, A2)."""
    lag = {"mof_jgb_2y_hist": 1, "mof_jgb_2y": 1, "boe_glc_2y": 14, "snb_2y": 12, "rba_2y": 12}   # BoE: lag audit
    for sid, want in lag.items():
        s = V.SOURCES[sid]
        assert s.release_lag_days == want and s.layout_verified and s.families == ("rate_diff_2y",)
        assert s.licence == "public" and s.revisions == "first_seen_only"
    # forward-capture audit: the SNB republishes monthly, so a day is known 5 sessions after its month end
    assert V.lag_days(V.SOURCES["snb_2y"], date(2019, 1, 4)) == (date(2019, 2, 7) - date(2019, 1, 4)).days
    assert V.lag_days(V.SOURCES["snb_2y"], date(2019, 1, 30)) == 12             # never under 12 calendar days


def test_the_catalogue_serves_eight_of_nineteen_and_names_why_the_rest_are_not():
    got = {cc: C.panel_name(f"rate_diff_2y:{cc}") for cc in ALL}
    served = {cc for cc, r in got.items() if r["kind"] == "derived"}
    assert served == set(SERVED)
    for cc in SERVED:
        d = got[cc]["derivation"]
        assert d == {"op": "diff", "inputs": [f"y2:{cc}", "ust_2y"]}
        assert any(f"y2:{cc}" in [n for _, n in s.series_map] for s in V.SOURCES.values())
    for cc in set(ALL) - set(SERVED):
        assert got[cc]["kind"] == "unserved" and got[cc]["reason"] == "not_captured" and got[cc]["detail"]
    assert "key" in got["KR"]["detail"]


def test_z5_the_rba_lag_widens_over_the_year_end():
    """Chat 04's consistency audit Z5: values dated 20 December to 2 January take 16 days (the Christmas Friday
    release may be skipped); the rest keep 12."""
    s = V.SOURCES["rba_2y"]
    assert [V.lag_days(s, date(2019, m, d)) for m, d in ((12, 19), (12, 20), (12, 31), (1, 2), (1, 3))] == \
        [12, 16, 16, 16, 12]
    assert V.lag_days(V.SOURCES["mof_jgb_2y"], date(2019, 12, 24)) == 1          # other sources unchanged


def test_norway_is_the_zero_coupon_2y_from_2015_with_labelled_sdmx_headers():
    """Master's Z4 decision (b): rate_diff_2y:NO from Norges Bank's zero-coupon 2-year (from 2015-01-02), next-day
    lag; the SDMX-CSV headers are labelled ("TIME_PERIOD:Time Period")."""
    raw = ("STRUCTURE,STRUCTURE_ID,ACTION,FREQ:Frequency,TENOR:Tenor,TIME_PERIOD:Time Period,"
           "OBS_VALUE:Observation Value,DECIMALS:Decimals\n"
           "dataflow,NB:GOVT_ZEROCOUPON(1.0): x,I,B: Business,2Y: 2 years,2015-01-02,0.893,3\n"
           "dataflow,NB:GOVT_ZEROCOUPON(1.0): x,I,B: Business,2Y: 2 years,2015-01-05,,3\n").encode()
    assert V.parse_vintage(V.SOURCES["norges_zc_2y"], raw) == [("y2:NO", date(2015, 1, 2), 0.893, None)]
    s = V.SOURCES["norges_zc_2y"]
    assert s.release_lag_days == 2 and "2015" in s.reference and s.families == ("rate_diff_2y",)   # lag audit


def test_rba_history_rows_and_the_optional_xlrd_dependency(monkeypatch):
    """Master's decision: AU before 2013 from RBA's xls-hist/f02dhist.xls with xlrd as a pinned optional dependency
    (requirements-manhattan-data.txt), imported only in the adapter. The row logic is tested on synthetic rows; a
    missing xlrd is a clear error, never a silent gap."""
    import builtins
    src = V.SOURCES["rba_2y_hist"]
    rows = [["F2 CAPITAL MARKET YIELDS", "", ""], ["Mnemonic", "FCMYGBAG2D", "FCMYGBAG3D"],
            [34702.0, 10.23, 10.22], [34703.0, "", 10.3], ["Notes", "", ""]]
    to_date = lambda v: date(1995, 1, 3) + timedelta(days=int(v) - 34702) if isinstance(v, float) else None  # noqa
    assert V.rba_table(src, rows, to_date) == [("y2:AU", date(1995, 1, 3), 10.23, None)]
    with pytest.raises(V.VintageError, match="Mnemonic"):
        V.rba_table(src, [[34702.0, 1.0]], to_date)
    real = builtins.__import__

    def no_xlrd(name, *a, **k):
        if name == "xlrd":
            raise ImportError("xlrd")
        return real(name, *a, **k)
    monkeypatch.setattr(builtins, "__import__", no_xlrd)
    with pytest.raises(V.VintageError, match="requirements-manhattan-data.txt"):
        V.parse_vintage(src, b"not an xls")
    monkeypatch.setattr(builtins, "__import__", real)
    # master's K3: known at month end + 10 business days (us_fed_fx sessions), never sooner than the 12-day lag
    known = lambda d: d + timedelta(days=V.lag_days(src, d))  # noqa: E731
    assert known(date(2012, 12, 3)) == known(date(2012, 12, 31)) == date(2013, 1, 15)   # 1 January is a holiday
    assert known(date(2013, 5, 17)) == date(2013, 6, 14) and known(date(2012, 2, 1)) == date(2012, 3, 14)
    assert V.lag_days(V.SOURCES["rba_2y"], date(2012, 12, 27)) == 16                  # the current file keeps Z5
    assert "revised 2023, not as issued" in src.reference
    from manhattan.ops import source_catalogue as SC
    assert "revised 2023, not as issued" in SC.panel_name("rate_diff_2y:AU")["history_note"]
    assert "xlrd==" in (Path(__file__).resolve().parents[1] / "requirements-manhattan-data.txt").read_text()
