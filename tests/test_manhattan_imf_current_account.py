"""Master's queue (b): current_account for CO and TH from the IMF data API (latest-only, lag rule), and the
industrial_production gap stated. Synthetic files in the IMF's SDMX-CSV layout (fictitious values)."""
from __future__ import annotations

from datetime import date, timedelta

import pytest

from manhattan.hte import declared as DC
from manhattan.ops import source_catalogue as SC
from manhattan.ops import vintages as V

HEAD = "DATAFLOW,COUNTRY,BOP_ACCOUNTING_ENTRY,INDICATOR,UNIT,FREQUENCY,TIME_PERIOD,OBS_VALUE,SCALE,LICENSE\n"


def test_imf_sdmx_csv_keys_on_the_dimension_columns_and_reads_quarters():
    raw = (HEAD + "IMF.STA:BOP(21.0.0),,,,,,,,,metadata row\n"
           "IMF.STA:BOP(21.0.0),THA,NETCD_T,CAB,USD,Q,2019-Q1,1000.5,6,x\n"
           "IMF.STA:BOP(21.0.0),COL,NETCD_T,CAB,USD,Q,2019-Q4,-200,6,x\n"
           "IMF.STA:BOP(21.0.0),THA,NETCD_T,CABXEF,USD,Q,2019-Q1,7,6,x\n").encode()
    assert V.parse_vintage(V.SOURCES["imf_bop_ca"], raw) == [("ca_usd:CO", date(2019, 10, 1), -200.0, None)]
    # master's L1: TH's ca_usd comes from bot_ca's first-release vintages, not the IMF's current values
    assert V._sdmx_period("2019-M07") == date(2019, 7, 1) and V._sdmx_period("2019") == date(2019, 1, 1)
    for sid in ("imf_bop_ca", "imf_qnea_gdp", "imf_er_q"):
        s = V.SOURCES[sid]
        assert s.release_lag_days == 213 and s.period_label == "period_start" and s.layout_verified
        assert "latest" in s.reference.lower() and "120 days" in s.reference


def _vs(series: dict):
    versions = {}
    for name, rows in series.items():
        for p, a, v in rows:
            versions.setdefault((name, p), []).append((a, v, True))
    return V.Vintages(versions, 0, set(), set(), {}, 0)


Q = [date(2018, 1, 1), date(2018, 4, 1), date(2018, 7, 1), date(2018, 10, 1), date(2019, 1, 1)]


def _avail(p):
    return p + timedelta(days=213)


def test_sum4q_needs_all_four_quarters_and_is_known_when_the_last_is():
    rows = [(p, _avail(p), float(i + 1)) for i, p in enumerate(Q)]
    rows.append((Q[1], _avail(Q[4]) + timedelta(days=5), 20.0))            # a later revision of Q2 2018
    st = DC.derive(_vs({"a": rows}), {"s": {"op": "sum4q", "inputs": ["a"]}})
    got = list(zip(st._period["s"].astype("datetime64[D]").astype(object), st._available["s"].astype(
        "datetime64[D]").astype(object), st._value["s"]))
    rev = _avail(Q[4]) + timedelta(days=5)
    assert got == [(Q[3], _avail(Q[3]), 10.0), (Q[3], rev, 28.0),                  # the revision reaches both sums
                   (Q[4], _avail(Q[4]), 14.0), (Q[4], rev, 32.0)]                  # never before its last input


def test_the_current_account_chain_is_four_quarter_ca_over_dollar_gdp_in_per_cent():
    ca = [(p, _avail(p), 10.0) for p in Q]                                 # USD
    gdp = [(p, _avail(p), 2000.0) for p in Q]                              # domestic currency
    fx = [(p, _avail(p), 4.0) for p in Q]                                  # domestic per USD
    chain = SC._CHAINS["current_account:TH"]          # kept for a later pass; panel_name types TH no_pit_source
    assert [n for n, _ in chain[:-1]] == ["gdp_usd:TH", "ca_4q:TH", "gdp_usd_4q:TH"]
    spec = {n: dict(d) for n, d in chain}
    st = DC.derive(_vs({"ca_usd:TH": ca, "gdp_xdc:TH": gdp, "fx_xdc_usd:TH": fx}), spec)
    assert st._value["current_account:TH"].tolist() == pytest.approx([100 * 40 / 2000.0] * 2)   # 2 per cent
    assert st._available["current_account:TH"].astype("datetime64[D]").astype(object)[0] == _avail(Q[3])


def test_coverage_names_for_co_and_th():
    assert SC.panel_name("current_account:CO")["reason"] == "no_pit_source"     # master: no complete vintages
    th = SC.panel_name("current_account:TH")                     # master's L1: BOT vintages, revised guard passes
    assert th["kind"] == "derived" and th["vintage"] == "latest-only denominator: low-revision (GDP)"
    assert [n for n, _ in th["requires"]] == ["gdp_usd:TH", "ca_4q:TH", "gdp_usd_4q:TH"]
    assert sorted(s for s, x in V.SOURCES.items() if "ca_usd:TH" in [n for _, n in x.series_map]) == ["bot_ca"]
    for cc in ("CO", "TH"):
        ip = SC.panel_name(f"industrial_production:{cc}")
        if cc == "CO":                                     # master's item E: DANE's monthly releases (2006 on)
            assert ip["kind"] == "series" and ip["sources"] == ["dane_emm"]
            continue
        assert ip["kind"] == "unserved" and ip["reason"] == "no_pit_source" and "IMF production indexes" in ip["detail"]
    assert "rejected" in SC.panel_name("industrial_production:TH")["detail"]        # master: proxy rejected
