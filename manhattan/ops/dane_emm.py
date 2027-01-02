"""Colombia's industrial production as first released: DANE's monthly manufacturing survey (MMM 2006-2015, EMM
2015-2018, EMMET 2019), one annex workbook per monthly release (master's item E: real vintages from 2006).

Each release's workbook holds the whole real production index history in that release's base (2001, 2014 or 2018 =
100). As for the OECD revisions source, the served series ``industrial_production:CO`` is the year-on-year change in
per cent computed WITHIN one release, so a rebasing between releases never enters; each release is a vintage known
from its release day (``docs/manhattan/hte/reference/dane_emm_releases.csv``: release dates read from the dated
bulletins or press releases, one URL per row, compiled 23 December 2026). Periods before January 2006 are not served
(master: no latest-only history). A release whose printed date precedes the previous month's release is a misprint:
it is dated at its reference month's start + 88 days (the longest gap observed), and flagged.

Layouts (the header row is found by its text, never a fixed row):
- 2006-2014 (MMM, .xls): sheet "indice sin trilla" (total industry without coffee threshing), columns Mes, Año, ...,
  "Producción Real"; the dates run on from the first row, one month a row, checked against Mes (the Año column
  drifts in some files);
- 2015-03 to 2019 (EMM/EMMET, .xlsx): sheet "N. Indices total por clase", rows with Dominios = T_IND, columns AÑO,
  MES, "Producción real";
- 2015-01/02: sheet "Índices Producción Real", wide: a row of dates (Excel serials) and the row "Total Industria".
"""
from __future__ import annotations

import csv
import io
import re
from datetime import date, timedelta
from pathlib import Path

from . import vintages as V

START = date(2006, 1, 1)
MAX_GAP_DAYS = 88
RELEASES_CSV = Path(__file__).resolve().parents[2] / "docs/manhattan/hte/reference/dane_emm_releases.csv"
SERIES = "industrial_production:CO"


def _norm(x) -> str:
    return " ".join(str(x or "").replace("\n", " ").lower().split())


def _excel(v) -> date | None:
    if isinstance(v, (int, float)) and v > 20000:
        return date(1899, 12, 30) + timedelta(days=int(v))
    if hasattr(v, "year") and hasattr(v, "month"):
        return date(v.year, v.month, 1)
    return None


def read_sheets(raw: bytes) -> dict:
    """{sheet: rows} of a DANE annex, by its bytes (an .xls name can hold an .xlsx file)."""
    from . import calendar_adapters as CA
    if raw[:4] == b"PK\x03\x04":
        try:
            import openpyxl
        except ImportError:
            raise V.VintageError("reading .xlsx needs openpyxl (pip install -r requirements-manhattan-data.txt)") \
                from None
        wb = openpyxl.load_workbook(io.BytesIO(raw), read_only=True, data_only=True)
        return {ws.title: [list(r) for r in ws.iter_rows(values_only=True)] for ws in wb.worksheets}
    if raw[:8] == b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1":
        return CA.read_xls_sheets(raw)
    raise V.VintageError("not an .xls or .xlsx workbook")


def annex_levels(sheets: dict) -> dict:
    """{month: real production index} of total industry from one release's sheets, or VintageError."""
    for name, rows in sheets.items():
        n = _norm(name)
        if "trilla" in n and "sin" in n:                               # 2006-2014
            for i, r in enumerate(rows):
                cells = [_norm(c) for c in r]
                if "mes" in cells and "año" in cells and "producción real" in cells:
                    cm, cy, cv = cells.index("mes"), cells.index("año"), cells.index("producción real")
                    # DANE's Año column drifts in some files (2005.73..., or 2005 for an April 2006 row), so the
                    # dates come from the first row and one month per row; each row's Mes must match
                    out, cur = {}, None
                    for rr in rows[i + 1:]:
                        if len(rr) <= cv or not isinstance(rr[cm], (int, float)) or not isinstance(rr[cv],
                                                                                              (int, float)):
                            if cur is not None:
                                break
                            continue
                        if cur is None:
                            cur = date(int(round(float(rr[cy]))), int(rr[cm]), 1)
                        elif int(rr[cm]) != cur.month:
                            raise V.VintageError(f"annex month sequence broken at {cur} (Mes {rr[cm]})")
                        out[cur] = float(rr[cv])
                        cur = date(cur.year + cur.month // 12, cur.month % 12 + 1, 1)
                    if out:
                        return out
    for name, rows in sheets.items():
        n = _norm(name)
        if "indices total por clase" in n or "índices total por clase" in n:   # 2015-03 to 2019
            for i, r in enumerate(rows):
                cells = [_norm(c) for c in r]
                if "dominios" in cells and "año" in cells and "producción real" in cells:
                    cd, cy, cm, cv = (cells.index("dominios"), cells.index("año"), cells.index("mes"),
                                      cells.index("producción real"))
                    out = {}
                    for rr in rows[i + 1:]:
                        if len(rr) > cv and str(rr[cd] or "").strip() == "T_IND" and isinstance(rr[cv], (int, float)):
                            out[date(int(rr[cy]), int(rr[cm]), 1)] = float(rr[cv])
                    if out:
                        return out
    for name, rows in sheets.items():
        if "producción real" in _norm(name):                              # 2015-01/02: wide
            for i, r in enumerate(rows[:-1]):
                ds = [_excel(c) for c in r]
                if sum(d is not None for d in ds) >= 12:
                    for rr in rows[i + 1:i + 4]:
                        if any(_norm(c) == "total industria" for c in rr):
                            return {d: float(v) for d, v in zip(ds, rr) if d is not None
                                    and isinstance(v, (int, float))}
    raise V.VintageError("no total-industry real production index in this annex")


def yoy_rows(levels: dict, release: date, start: date = START) -> list[tuple]:
    """Canonical vintage rows (series, period, value, release): the year-on-year change in per cent within this
    release, for periods from ``start``."""
    out = []
    for p, v in sorted(levels.items()):
        y = date(p.year - 1, p.month, 1)
        if p >= start and y in levels and levels[y] != 0 and p < release:
            out.append((SERIES, p, round(100.0 * (v / levels[y] - 1.0), 6), release))
    return out


def releases() -> list[dict]:
    """The release table, with each release's date checked: a printed date before the previous month's release is
    replaced by the reference month's start + MAX_GAP_DAYS (``flag``)."""
    rows = list(csv.DictReader(RELEASES_CSV.open()))
    out, prev = [], None
    for r in rows:
        ref = date.fromisoformat(r["reference_month"] + "-01")
        rel = date.fromisoformat(r["release_date"]) if r["release_date"] else None
        flag = ""
        if rel is not None and prev is not None and rel < prev:
            rel, flag = ref + timedelta(days=MAX_GAP_DAYS), "printed date precedes the previous release: start + 88"
        out.append({"reference_month": ref, "release": rel, "annex_url": r["annex_url"], "flag": flag,
                    "verified": r["verified"] == "yes"})
        if rel is not None:
            prev = rel
    return out


def canonical(rows) -> bytes:
    """The canonical_vintage CSV that ``vintages.capture_vintage_intent`` stores for source ``dane_emm``."""
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["series", "period", "value", "release_date"])
    for s, p, v, rel in rows:
        w.writerow([s, p.isoformat(), repr(v), rel.isoformat()])
    return buf.getvalue().encode()


def capture_file(fetch, rows=None, log=None) -> tuple[bytes, list]:
    """The capture driver: one ``canonical`` file from every dated release. ``fetch(url) -> bytes`` reads an annex
    workbook. A release without a release date (reference month 2006-01: no bulletin or press release survives) is
    skipped explicitly and logged, never dated by a guess (chat 04's confirm of 4b7ffb5f; master, 23 December 2026).
    Returns (bytes, skipped), skipped = [(reference month, reason)]."""
    log = log or (lambda msg: None)
    out, skipped = [], []
    for r in (releases() if rows is None else rows):
        if r["release"] is None:
            skipped.append((r["reference_month"], "no release date"))
            log(f"dane_emm: skipped {r['reference_month']:%Y-%m}: no release date")
            continue
        out += yoy_rows(annex_levels(read_sheets(fetch(r["annex_url"]))), r["release"])
    return canonical(out), skipped
