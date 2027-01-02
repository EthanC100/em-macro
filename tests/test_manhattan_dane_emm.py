"""Master's item E: Colombia's industrial production from DANE's monthly survey releases (real vintages 2006-2019),
year on year within each release. Synthetic sheets in the three layouts (checked against the live annexes on
23 December 2026)."""
from __future__ import annotations

from datetime import date, datetime

import pytest

from manhattan.ops import dane_emm as D
from manhattan.ops import source_catalogue as SC
from manhattan.ops import vintages as V


def _mmm(years=(2005, 2006), drift=False):
    rows = [["A.14 Empalme de series índices"], ["", ""], ["Mes", "Año", "Producción", "Producción Real", "Ventas"]]
    k = 0
    for y in years:
        for m in range(1, 13):
            yr = y if not (drift and y == 2006 and m >= 4) else 2005.7 - 0.03 * m      # DANE's drifting Año column
            rows.append([float(m), yr, 1.0, 100.0 + k, 1.0])
            k += 1
    return {"Contenido": [["x"]], " índice sin trilla": rows + [["", ""], ["Fuente: DANE", ""]]}


def test_mmm_layout_with_a_drifting_year_column():
    lv = D.annex_levels(_mmm(drift=True))
    assert min(lv) == date(2005, 1, 1) and max(lv) == date(2006, 12, 1) and len(lv) == 24
    assert lv[date(2006, 4, 1)] == 115.0 and lv[date(2005, 4, 1)] == 103.0        # never overwritten
    rows = D.yoy_rows(lv, date(2007, 2, 20))
    assert rows[0] == ("industrial_production:CO", date(2006, 1, 1), round(100 * (112 / 100 - 1), 6), date(2007, 2, 20))
    assert len(rows) == 12 and all(p >= date(2006, 1, 1) for _, p, _, _ in rows)     # from 2006 only
    bad = _mmm()
    bad[" índice sin trilla"][5][0] = 9.0                                             # a month out of sequence
    with pytest.raises(V.VintageError, match="sequence"):
        D.annex_levels(bad)


def test_emm_long_and_wide_layouts():
    long = {"7. Indices total por clase ": [["Enero 2014 - Junio 2018p"],
                                           ["Dominios", "AÑO", "MES ", "Clases industriales", "Producción \nNominal",
                                            "Producción \nreal"], [None], [None]]
            + [["T_IND", y, m, "Total Industria", 1.0, 90.0 + 12 * (y - 2014) + m] for y in (2014, 2015)
               for m in range(1, 13)]
            + [["C10", 2014, 1, "Alimentos", 1.0, 50.0]]}
    lv = D.annex_levels(long)
    assert len(lv) == 24 and lv[date(2015, 1, 1)] == 103.0
    serial = lambda y, m: (date(y, m, 1) - date(1899, 12, 30)).days  # noqa: E731
    wide = {"3 Índices Producción Real": [["x"], [None, None] + [serial(2014, m) for m in range(1, 13)],
                                          [None, "Total Industria"] + [100.0 + m for m in range(1, 13)]]}
    assert D.annex_levels(wide)[date(2014, 3, 1)] == 103.0
    with pytest.raises(V.VintageError):
        D.annex_levels({"Contenido": [["nothing"]]})


def test_release_dates_are_checked_and_ids_served_from_2006():
    rel = {r["reference_month"]: r for r in D.releases()}
    assert len(rel) == 168
    assert rel[date(2008, 1, 1)]["release"] == date(2008, 3, 29) and rel[date(2008, 1, 1)]["flag"]   # misprint
    assert rel[date(2006, 5, 1)]["release"] == date(2006, 7, 19) and not rel[date(2006, 5, 1)]["flag"]
    dated = [r for r in D.releases() if r["release"]]
    assert all(r["release"] > r["reference_month"] for r in dated)
    raw = D.canonical(D.yoy_rows(D.annex_levels(_mmm()), date(2007, 2, 20)))
    parsed = V.parse_vintage(V.SOURCES["dane_emm"], raw)
    assert parsed and all(r[0] == "industrial_production:CO" and r[3] == date(2007, 2, 20) for r in parsed)
    a = SC.panel_name("industrial_production:CO")
    assert a["kind"] == "series" and a["sources"] == ["dane_emm"]
    assert D.read_sheets.__doc__ and datetime


def test_the_capture_driver_skips_an_undated_release_and_logs_it(monkeypatch):
    """Chat 04's confirm (master, 23 December 2026): the undated 2006-01 release is skipped explicitly and logged."""
    pytest.importorskip("openpyxl")                # optional (requirements-manhattan-data.txt); CI installs requirements.txt only
    import io

    import openpyxl
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = " índice sin trilla"
    for row in _mmm()[" índice sin trilla"]:
        ws.append(row)
    buf = io.BytesIO()
    wb.save(buf)
    rows = [{"reference_month": date(2006, 1, 1), "release": None, "annex_url": "u0"},
            {"reference_month": date(2006, 12, 1), "release": date(2007, 2, 20), "annex_url": "u1"}]
    seen, logged = [], []
    raw, skipped = D.capture_file(lambda u: seen.append(u) or buf.getvalue(), rows, logged.append)
    assert seen == ["u1"] and skipped == [(date(2006, 1, 1), "no release date")]
    assert logged == ["dane_emm: skipped 2006-01: no release date"]
    parsed = V.parse_vintage(V.SOURCES["dane_emm"], raw)
    assert len(parsed) == 12 and {r[3] for r in parsed} == {date(2007, 2, 20)}
    assert next(r for r in D.releases() if r["reference_month"] == date(2006, 1, 1))["release"] is None
