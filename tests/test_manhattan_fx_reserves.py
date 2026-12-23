"""Master's L2 (23 December 2026): fx_reserves from the IMF data API (International Liquidity, total reserves with gold
at market value, US dollars), latest-only and flagged low-revision (a stock), known two months after the month end.
Synthetic SDMX-CSV in the API's layout (checked live 23 December 2026)."""
from __future__ import annotations

from datetime import date, timedelta

from manhattan.ops import source_catalogue as SC
from manhattan.ops import vintages as V

RAW = ("DATAFLOW,COUNTRY,INDICATOR,UNIT,FREQUENCY,TIME_PERIOD,OBS_VALUE,SCALE\n"
       "IMF.STA:IL(9.0.0),BRA,TRGMV_REVS,USD,M,2018-M01,381000000000,6\n"
       "IMF.STA:IL(9.0.0),BRA,TRGMV_REVS,XDR,M,2018-M01,262000000000,6\n"            # SDR units: not ours
       "IMF.STA:IL(9.0.0),TWN,TRGMV_REVS,USD,M,2018-M02,456000000000,6\n").encode()


def test_total_reserves_in_dollars_become_fx_reserves_series():
    rows = sorted(V.parse_vintage(V.SOURCES["imf_il_reserves"], RAW))
    assert rows == [("fx_reserves:BR", date(2018, 1, 1), 381e9, None), ("fx_reserves:TW", date(2018, 2, 1), 456e9, None)]


def test_known_two_months_after_the_month_end_plus_one_session():
    src = V.SOURCES["imf_il_reserves"]
    known = lambda d: d + timedelta(days=V.lag_days(src, d))  # noqa: E731
    assert known(date(2018, 1, 1)) == date(2018, 4, 2)        # 31 March was a Saturday
    assert known(date(2018, 10, 1)) == date(2019, 1, 2)       # 31 December + 1 session (1 January a holiday)


def test_all_eleven_economies_are_served_with_the_stock_flag():
    for cc in ("BR", "CL", "CO", "ID", "IN", "KR", "MX", "PE", "PH", "TH", "TW"):
        a = SC.panel_name(f"fx_reserves:{cc}")
        assert a["kind"] == "series" and a["sources"] == ["imf_il_reserves"], cc
        assert a["vintage"] == "latest-only: low-revision (stock)" and a["keying"] == "entity"
