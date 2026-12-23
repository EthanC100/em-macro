"""Master's split-source splice test for cpi_yoy (23 December 2026): for each economy in
``source_catalogue.CPI_SPLICE``, fetch the national CPI file and the OECD revisions database's CPI vintages, and
check |national YoY - OECD YoY| <= 0.1pp over every month where both exist (OECD: each month's latest edition).
Exits 1 when a served splice no longer passes (the economy must then go back to a gap).

    python scripts/manhattan_cpi_splice.py
"""
from __future__ import annotations

import csv
import io
import sys
import urllib.request
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from manhattan.ops import forward_capture as F  # noqa: E402
from manhattan.ops import source_catalogue as SC  # noqa: E402

NATIONAL = {"HU": ("https://www.ksh.hu/stadat_files/ara/en/ara0040.csv", F.ksh_cpi_yoy, "HUN")}
OECD = ("https://sdmx.oecd.org/public/rest/data/OECD.SDD.STES,DSD_STES_REVISIONS@DF_STES_REVISIONS,4.0/"
        "{iso3}.M.CP...?startPeriod=1999&format=csvfile")


def _get(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "manhattan-forward-capture/1"})
    return urllib.request.urlopen(req, timeout=300).read()


def oecd_latest_yoy(raw: bytes) -> dict:
    """{month: YoY per cent} from OECD CP rows, each month from the latest edition holding it and a year earlier."""
    eds: dict = {}
    for r in csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))):
        if r["MEASURE"].strip() == "CP" and r["OBS_VALUE"].strip():
            eds.setdefault(r["EDITION"].strip(), {})[r["TIME_PERIOD"].strip()] = float(r["OBS_VALUE"])
    out = {}
    for ed in sorted(eds):
        ser = eds[ed]
        for p, v in ser.items():
            q = f"{int(p[:4]) - 1}-{p[5:7]}"
            if q in ser and ser[q]:
                out[date(int(p[:4]), int(p[5:7]), 1)] = 100.0 * (v / ser[q] - 1.0)
    return out


def main() -> int:
    bad = 0
    for cc, sp in SC.CPI_SPLICE.items():
        url, parse, iso3 = NATIONAL[cc]
        res = F.splice_test(parse(_get(url)), oecd_latest_yoy(_get(OECD.format(iso3=iso3))))
        print(cc, sp["national"], res)
        bad += not res["ok"]
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
