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
    assert sorted(V.parse_vintage(V.SOURCES["imf_il_reserves_br"], RAW)) == [("fx_reserves:BR", date(2018, 1, 1),
                                                                               381e9, None)]
    assert sorted(V.parse_vintage(V.SOURCES["imf_il_reserves_tw"], RAW)) == [("fx_reserves:TW", date(2018, 2, 1),
                                                                               456e9, None)]


def test_per_economy_lags_are_the_observed_lag_plus_a_month():
    """Chat 04's M1: BR (newest November on 23 December 2026) is known 2 months after the month end; CO and PE (newest
    January) 12 months; every first unpublished month stays unknown until a month after 23 December 2026."""
    known = lambda sid, d: d + timedelta(days=V.lag_days(V.SOURCES[sid], d))  # noqa: E731
    assert known("imf_il_reserves_br", date(2018, 1, 1)) == date(2018, 4, 2)     # 31 March a Saturday
    assert known("imf_il_reserves_co", date(2018, 1, 1)) == date(2019, 2, 1)     # 31 January 2019 + 1 session
    for cc, (y, m) in SC.RESERVES_NEWEST.items():
        nxt = date(y + m // 12, m % 12 + 1, 1)
        assert known(f"imf_il_reserves_{cc.lower()}", nxt) >= date(2027, 1, 23), cc


def test_the_other_imf_aggregators_keep_a_month_of_margin():
    """The same check for every multi-economy IMF source (live 23 December 2026): CTOT July for all seven, QNEA Q3
    for TH and CO, ER Q3 for TH and Q2 for CO, BoP Q2 for CO; the next period is not known before 23 January 2027."""
    first_unpublished = {"imf_ctot": [date(2026, 8, 1)], "imf_qnea_gdp": [date(2026, 10, 1)],
                         "imf_er_q": [date(2026, 7, 1), date(2026, 10, 1)], "imf_bop_ca": [date(2026, 7, 1)]}
    for sid, periods in first_unpublished.items():
        for p in periods:
            assert p + timedelta(days=V.lag_days(V.SOURCES[sid], p)) >= date(2027, 1, 23), (sid, p)


def test_all_eleven_economies_are_served_with_the_stock_flag():
    for cc in ("BR", "CL", "CO", "ID", "IN", "KR", "MX", "PE", "PH", "TH", "TW"):
        a = SC.panel_name(f"fx_reserves:{cc}")
        assert a["kind"] == "series" and a["sources"] == [f"imf_il_reserves_{cc.lower()}"], cc
        assert a["vintage"] == "latest-only: low-revision (stock)" and a["keying"] == "entity"
