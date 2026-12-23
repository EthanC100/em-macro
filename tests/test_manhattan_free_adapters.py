"""Items (9) and (10): free adapters for manual_capture and not_captured references (REAL_DATA 13). Synthetic files in
the layouts checked against the live sources on 21 Dec 2026; no real values."""
from __future__ import annotations

import json
from collections import Counter
from datetime import date
from pathlib import Path

import numpy as np
import pytest

from manhattan import roles
from manhattan.engine.pit import Reader
from manhattan.hte import declared as DC
from manhattan.ops import source_catalogue as SC
from manhattan.ops import vintages as V

REFS = json.loads((Path(__file__).parent / "data" / "declared_series_refs_6075adb.json").read_text())["refs"]
FENCE = roles.Fence(date(2019, 12, 31), {}, False)
HEAD = "DATAFLOW,REF_AREA,FREQ,MEASURE,UNIT_MEASURE,ACTIVITY,EDITION,TIME_PERIOD,OBS_VALUE,OBS_STATUS,UNIT_MULT\n"


def _oecd(rows):
    return (HEAD + "".join(f"X,{a},{f},{m},XDC,{act},{ed},{tp},{v},A,{um}\n"
                           for a, f, m, act, ed, tp, v, um in rows)).encode()


def test_oecd_revisions_give_yoy_ip_ca_share_and_gdp_per_edition():
    src = V.SOURCES["oecd_mei_revisions"]
    rows = []
    for ed, bump in (("201503", 0.0), ("201504", 1.0)):           # the April edition revises the last quarter
        for k, tp in enumerate(["2014-Q1", "2014-Q2", "2014-Q3", "2014-Q4"]):
            rows.append(("KOR", "Q", "B1GQ_V", "_T", ed, tp, 100 + k + (bump if k == 3 else 0), 3))
            rows.append(("KOR", "Q", "CA", "_T", ed, tp, 5, 3))
        for m in range(1, 13):
            rows.append(("KOR", "M", "PRVM", "BTE", ed, f"2014-{m:02d}", 100 + m, 0))
            rows.append(("KOR", "M", "PRVM", "BTE", ed, f"2013-{m:02d}", 100, 0))
        rows.append(("KOR", "M", "PRVM", "C", ed, "2014-01", 999, 0))          # manufacturing only: dropped
        rows.append(("COL", "M", "PRVM", "BTE", ed, "2014-01", 1, 0))          # no year-before value: no row
    out = V.parse_vintage(src, _oecd(rows))
    by = {(s, p, r): v for s, p, v, r in out}
    mar, apr = date(2015, 3, 31), date(2015, 4, 30)
    assert by[("gdp_4q:KR", date(2014, 10, 1), mar)] == pytest.approx(406e3)    # UNIT_MULT 3: thousands to units
    assert by[("gdp_4q:KR", date(2014, 10, 1), apr)] == pytest.approx(407e3)
    assert by[("current_account:KR", date(2014, 10, 1), mar)] == pytest.approx(100 * 20 / 406)
    assert by[("industrial_production:KR", date(2014, 12, 1), mar)] == pytest.approx(12.0)
    assert not any(v == 999 or s.endswith(":CO") and s.startswith("gdp") for s, _, v, _ in out)
    assert {r for *_, r in out} == {mar, apr}                   # every value is known at its edition's month end


def test_cpc_degree_days_oni_and_central_bank_yield_layouts():
    hdd = (b"              HEATING DEGREE DAY DATA WEEKLY SUMMARY\n"
           b"          LAST DATE OF DATA COLLECTION PERIOD IS JAN  5, 2019\n"
           b" NEW ENGLAND        250   10   20    1800   30   2   1   0   0\n"
           b" UNITED STATES     164  -41 -114    1768  -118    -9    -6    -1\n"
           b" UNITED STATES     181  -12 -114    1931  -125    -1    -6     0\n")
    assert V.parse_vintage(V.SOURCES["cpc_hdd"], hdd) == [("hdd_dev", date(2019, 1, 5), -41.0, None)]
    cdd = hdd.replace(b"HEATING", b"COOLING")
    assert V.parse_vintage(V.SOURCES["cpc_cdd"], cdd)[0][0] == "cdd_dev"
    with pytest.raises(V.VintageError):
        V.parse_vintage(V.SOURCES["cpc_hdd"], b"nothing here\n")
    oni = b" SEAS  YR   TOTAL   ANOM\n  DJF 2018  25.01  -0.90\n  NDJ 2018  26.80   0.80\n"
    assert V.parse_vintage(V.SOURCES["cpc_oni"], oni) == [("oni_index", date(2018, 1, 1), -0.9, None),
                                                           ("oni_index", date(2018, 12, 1), 0.8, None)]
    boc = json.dumps({"observations": [{"d": "2019-01-02", "BD.CDN.2YR.DQ.YLD": {"v": "1.85"}},
                                       {"d": "2019-01-03", "BD.CDN.2YR.DQ.YLD": {"v": ""}}]}).encode()
    assert V.parse_vintage(V.SOURCES["boc_2y"], boc) == [("y2:CA", date(2019, 1, 2), 1.85, None)]
    rb = json.dumps([{"date": "2019-01-02", "value": -0.4}]).encode()
    assert V.parse_vintage(V.SOURCES["riksbank_2y"], rb) == [("y2:SE", date(2019, 1, 2), -0.4, None)]
    ecb = (b"KEY,TIME_PERIOD,OBS_VALUE\nYC.B.U2.EUR.4F.G_N_A.SV_C_YM.SR_2Y,2019-01-02,-0.6\n")
    assert V.parse_vintage(V.SOURCES["ecb_yc_2y"], ecb) == [("y2:EU", date(2019, 1, 2), -0.6, None)]
    for sid, lag in (("cpc_hdd", 4), ("cpc_oni", 150), ("boc_2y", 1), ("riksbank_2y", 1), ("ecb_yc_2y", 1)):
        assert V.SOURCES[sid].release_lag_days == lag        # rows carry no release date: the declared lag


def _vintages(series: dict):
    versions = {}
    for name, rows in series.items():
        for p, a, v in rows:
            versions.setdefault((name, p), []).append((a, v, False))
    return V.Vintages(versions, 0, set(), set(), {}, 0)


def test_sum_ratio_asof_and_chained_derivations_are_point_in_time():
    wk = [date(2019, 1, 5), date(2019, 1, 12)]
    st = _vintages({
        "hdd_dev": [(w, date(2019, 1, w.day + 4), -10.0) for w in wk],
        "cdd_dev": [(w, date(2019, 1, w.day + 4), 1.0) for w in wk[:1]],          # the second week is missing
        "fed_assets": [(date(2019, 1, 2), date(2019, 1, 3), 4000e3)],               # millions
        "us_gdp": [(date(2018, 7, 1), date(2018, 10, 26), 20000.0),                 # billions SAAR
                   (date(2018, 10, 1), date(2019, 2, 28), 20500.0)],                # known after the assets
        "ecb_assets": [(date(2019, 1, 2), date(2019, 1, 8), 4.6e6)],                # millions of euro
        "gdp_4q:EA": [(date(2018, 7, 1), date(2018, 12, 31), 11.5e12)]})
    chain = SC.panel_name("cb_balance_sheets:ecb_rel")
    spec = {nm: d for nm, d in chain["requires"]}
    spec["hdd_anomaly"] = SC.panel_name("hdd_anomaly")["derivation"]
    spec[chain["name"]] = chain["derivation"]
    out = DC.derive(st, spec)
    w = Reader(out, caller="session", domain="declared", fence=FENCE).window(date(2018, 1, 1), date(2019, 12, 31))
    p, v, a = w.as_of_with_availability("hdd_anomaly", date(2019, 1, 31))
    assert p.tolist() == [np.datetime64("2019-01-05")] and v[0] == -9.0          # only weeks with both summaries
    _, v, _ = w.as_of_with_availability("cb_balance_sheets:fed", date(2019, 1, 31))
    assert v[-1] == pytest.approx(100 * 4000e3 / (20000.0 * 1e3))                # the GDP known on 3 January
    _, v, a = w.as_of_with_availability("cb_balance_sheets:ecb_rel", date(2019, 1, 31))
    assert v[-1] == pytest.approx(100 * 4.6e12 / 11.5e12 - 20.0)
    assert a[-1] == np.datetime64("2019-01-08")                                     # known when both shares are
    assert w.as_of("cb_balance_sheets:ecb_rel", date(2019, 1, 7))[0].size == 0


def test_a_derivation_after_event_change_still_reads_the_vintages():
    """Regression: the event loop once rebound the name of the vintage store, breaking every later derivation."""
    class Ev:
        versions = {}
    d = [date(2019, 1, k) for k in range(2, 6)]
    st = _vintages({"ust_2y": [(x, x, 2.0) for x in d], "y2:CA": [(x, x, 1.5) for x in d]})
    out = DC.derive(st, {"fomc_2y_change": {"op": "event_change", "inputs": ["ust_2y"],
                                            "event": ["us_release_calendar", "fomc"]},
                         "rate_diff_2y:CA": SC.panel_name("rate_diff_2y:CA")["derivation"]}, events=Ev())
    w = Reader(out, caller="session", domain="declared", fence=FENCE).window(date(2018, 1, 1), date(2019, 12, 31))
    assert np.allclose(w.as_of("rate_diff_2y:CA", date(2019, 1, 31))[1], -0.5)


def test_the_new_keys_resolve_as_planned():
    def kinds(key):
        return Counter((SC.panel_name(r)["kind"], SC.panel_name(r).get("reason")) for r in REFS[key])
    assert kinds("current_account") == {("series", None): 17, ("derived", None): 1,     # TH: BOT vintages (L1)
                                        ("unserved", "no_pit_source"): 1}           # CO: master, 23 December
    assert kinds("industrial_production") == {("series", None): 9,                       # CO: DANE vintages (E)
                                              ("unserved", "no_pit_source"): 1}           # TH: master, 02-D27
    assert kinds("rate_diff_2y") == {("derived", None): 8, ("unserved", "not_captured"): 11}   # queue (a), Z4
    assert kinds("cb_balance_sheets") == {("derived", None): 5, ("unserved", "manual_capture"): 1}   # L3: BoE left
    assert kinds("fx_reserves") == {("series", None): 11}                           # master's L2: IMF IL
    assert SC.panel_name("fx_reserves:BR")["vintage"] == "latest-only: low-revision (stock)"
    assert SC.panel_name("oni_index")["sources"] == ["cpc_oni"]
    assert SC.panel_name("hdd_anomaly")["derivation"]["op"] == "sum"
    assert SC.panel_name("current_account:KR")["sources"] == ["oecd_mei_revisions"]
    for ref in ("industrial_production:CO", "industrial_production:TH"):
        assert "OECD" in SC.panel_name(ref)["detail"]
    assert SC._CHAINS["current_account:TH"][-1][1]["op"] == "ratio"                   # IMF chain, kept unserved
    assert "ECOS" in SC.panel_name("rate_diff_2y:KR")["detail"]
