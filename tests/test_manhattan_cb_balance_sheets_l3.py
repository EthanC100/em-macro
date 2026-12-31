"""Master's L3 (23 December 2026): the SNB's monthly balance sheet (data.snb.ch snbbipo) and the Riksbank's weekly
report time series serve cb_balance_sheets:snb_rel and :riks_rel like the ECB and BoJ shares; the BoE has no free
weekly total after September 2014. Synthetic files in the live layouts (checked 23 December 2026)."""
from __future__ import annotations

import io
from datetime import date, datetime, timedelta

import pytest

from manhattan.ops import source_catalogue as SC
from manhattan.ops import vintages as V

SNB = ('\ufeff"CubeId";"snbbipo"\n"PublishingDate";"2026-11-30 09:00"\n\n"Date";"D0";"Value"\n'
       '"1996-12";"GFG";"11903.9"\n"1996-12";"T0";"72526.1"\n"2026-10";"T0";"923212.4"\n').encode("utf-8")


def _riksbank(rows):
    import openpyxl
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["THE RIKSBANK´S ASSETS AND LIABILITIES (WEEKLY REPORT) TIME SERIES, SEK MILLION"])
    ws.append(["Dates, Weekly Report", "Gold", None, "Total assets", None, "Total liabilities"])
    ws.append([None])
    for d, v in rows:
        ws.append([d, 1.0, None, v, None, v])
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def test_snb_total_assets_and_a_month_end_plus_one_month_lag():
    rows = V.parse_vintage(V.SOURCES["snb_bs"], SNB)
    assert rows == [("snb_assets", date(1996, 12, 1), 72526.1, None), ("snb_assets", date(2026, 10, 1), 923212.4, None)]
    known = date(2026, 10, 1) + timedelta(days=V.lag_days(V.SOURCES["snb_bs"], date(2026, 10, 1)))
    assert known == date(2026, 12, 1)                     # PublishingDate 30 November 09:00: the next session


def test_riksbank_weekly_total_assets():
    pytest.importorskip("openpyxl")                # optional (requirements-manhattan-data.txt); CI installs requirements.txt only
    raw = _riksbank([(datetime(2026, 12, 15), 831426), (datetime(1999, 9, 30), 216506)])
    rows = sorted(V.parse_vintage(V.SOURCES["riksbank_bs"], raw))
    assert rows == [("riksbank_assets", date(1999, 9, 30), 216506.0, None),
                    ("riksbank_assets", date(2026, 12, 15), 831426.0, None)]
    assert V.SOURCES["riksbank_bs"].release_lag_days == 7
    with pytest.raises(V.VintageError):
        V.parse_vintage(V.SOURCES["riksbank_bs"], b"<html>moved</html>")


def test_snb_and_riksbank_shares_are_derived_and_the_boe_is_named_unserved():
    for bank, assets, gdp in (("snb", "snb_assets", "gdp_4q:CH"), ("riks", "riksbank_assets", "gdp_4q:SE")):
        a = SC.panel_name(f"cb_balance_sheets:{bank}_rel")
        assert a["kind"] == "derived" and a["vintage"] == "latest-only: low-revision (stock)"
        assert a["requires"][0] == [f"cb_share:{bank}", {"op": "ratio_asof", "inputs": [assets, gdp], "scale": 1e6}]
        assert a["derivation"] == {"op": "diff", "inputs": [f"cb_share:{bank}", "cb_balance_sheets:fed"]}
    boe = SC.panel_name("cb_balance_sheets:boe_rel")
    assert boe["kind"] == "unserved" and boe["reason"] == "no_pit_source" and "RPWB75A" in boe["detail"]
