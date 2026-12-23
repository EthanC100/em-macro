"""Master's item E: tot_index from the IMF Commodity Terms of Trade database (IMF.RES:CTOT), latest-only but
price-based with lagged weights, known six months after the reference month's end + 5 business days. Synthetic
SDMX-CSV in the IMF data API layout (checked 23 December 2026)."""
from __future__ import annotations

from datetime import date, timedelta

from manhattan.ops import source_catalogue as SC
from manhattan.ops import vintages as V

RAW = ("DATAFLOW,COUNTRY,INDICATOR,WGT_TYPE,FREQUENCY,TIME_PERIOD,OBS_VALUE,SCALE\n"
       "IMF.RES:CTOT(5.0.1),AUS,CEMPI_CTOTNX_TT,R_RW_IX,M,2018-M01,94.85,0\n"
       "IMF.RES:CTOT(5.0.1),AUS,CEMPI_CTOTNX_TT,R_FW_IX,M,2018-M01,102.31,0\n"           # fixed weights: not ours
       "IMF.RES:CTOT(5.0.1),NZL,CEMPI_CTOTNX_TT,R_RW_IX,M,2018-M02,101.5,0\n").encode()


def test_rolling_weight_rows_become_tot_index_series():
    rows = sorted(V.parse_vintage(V.SOURCES["imf_ctot"], RAW))
    assert rows == [("tot_index:AU", date(2018, 1, 1), 94.85, None), ("tot_index:NZ", date(2018, 2, 1), 101.5, None)]


def test_known_six_months_after_the_month_end_plus_five_business_days():
    """Forward-capture audit (23 December 2026): on 22 December the newest month was July 2026, so master's
    one-month rule was look-ahead; six months + 5 business days is conservative."""
    src = V.SOURCES["imf_ctot"]
    known = lambda d: d + timedelta(days=V.lag_days(src, d))  # noqa: E731
    assert known(date(2018, 1, 1)) == date(2018, 8, 7)        # 31 July + 5 sessions
    assert known(date(2018, 11, 1)) == date(2019, 6, 7)       # 31 May + 5 sessions
    assert known(date(2026, 8, 1)) > date(2026, 12, 22)      # August was still unpublished then
    assert V.lag_days(V.SOURCES["rba_2y_hist"], date(2012, 12, 3)) == (date(2013, 1, 15) - date(2012, 12, 3)).days


def test_tot_index_refs_are_served_with_the_low_revision_flag():
    for cc in ("AU", "BR", "CA", "CL", "NO", "NZ", "ZA"):
        a = SC.panel_name(f"tot_index:{cc}")
        assert a["kind"] == "series" and a["sources"] == ["imf_ctot"], cc
        assert a["vintage"] == "latest-only: price-based, low-revision"
