#!/usr/bin/env python3
"""Check Ethan's free API keys (docs/manhattan/hte/ETHAN_FREE_KEYS.md) in one command:

    python scripts/manhattan_check_keys.py

For each key it reads the environment variable(s) below, makes ONE tiny live call, and prints OK, MISSING (the
variable is not set) or REJECTED (the service refused the key), plus the executable-reads the key unlocks. Counts come
from chat 02's per-source counts (tests/data/chat02_source_counts_1cdda9bc.csv; dense, after the re-export). Keys
that serve only part of a source say so.

It never prints, logs or stores a key: only the variable name and the verdict. Exit code 0 when every SET key is OK
(missing keys are allowed: each is optional), 1 when a set key is rejected or its service cannot be reached.

Variables (set them in the shell or as the environment's secrets; never in the repository):
    FRED_API_KEY, EIA_API_KEY, NASS_API_KEY, FAS_API_KEY, AMS_API_KEY,
    BCCH_USER + BCCH_PASS (Banco Central de Chile), INEGI_TOKEN, BANXICO_TOKEN
"""
from __future__ import annotations

import base64
import csv
import json
import os
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
COUNTS = ROOT / "tests" / "data" / "chat02_source_counts_1cdda9bc.csv"
UA = "manhattan-forward-capture/1"


@dataclass(frozen=True)
class Key:
    name: str
    env: tuple                       # environment variables (all needed)
    sources: tuple                   # forward sources the key makes automatic (their whole counts)
    partial: str = ""                # what it adds beyond whole sources (counted as "part of")
    signup: str = ""


KEYS = (
    Key("FRED", ("FRED_API_KEY",), (), "CPI and employment release dates in us_release_calendar (part of 3,744)",
        "fredaccount.stlouisfed.org -> API keys"),
    Key("EIA", ("EIA_API_KEY",), ("eia_wpsr", "eia_storage"), "", "eia.gov/opendata -> register"),
    Key("NASS", ("NASS_API_KEY",), ("nass_crop_progress", "nass_cattle_on_feed", "nass_hogs_pigs"), "",
        "quickstats.nass.usda.gov/api -> request a key"),
    Key("FAS/ESR", ("FAS_API_KEY",), ("usda_esr",), "", "apps.fas.usda.gov/opendatawebv2 -> API key"),
    Key("AMS", ("AMS_API_KEY",), ("usda_ams",), "", "mymarketnews.ams.usda.gov -> My Account -> API key"),
    Key("BCCh", ("BCCH_USER", "BCCH_PASS"), (),
        "cpi_yoy:CL (part of cpi_vintages 2,880) and rate_diff_2y:CL (part of 2,880)",
        "si3.bcentral.cl/Siete/es/Siete/API -> register (user and password)"),
    Key("INEGI", ("INEGI_TOKEN",), (), "cpi_yoy:MX (part of cpi_vintages 2,880)",
        "inegi.org.mx/servicios/api_indicadores.html -> token"),
    Key("Banxico", ("BANXICO_TOKEN",), (), "rate_diff_2y:MX (part of 2,880); cpi_yoy:MX as an alternative to INEGI",
        "banxico.org.mx/SieAPIRest -> token request"),
)


def counts(path: Path = COUNTS) -> dict:
    with open(path, newline="") as f:
        return {r["source"]: int(r["executables"]) for r in csv.DictReader(f)}


def _get(url: str, headers: dict | None = None, timeout: float = 30.0) -> tuple[int, bytes]:
    req = urllib.request.Request(url, headers={"User-Agent": UA, **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:                  # noqa: S310  (https only)
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read() or b""


def probe(name: str, v: dict, get=_get) -> str:
    """One tiny call per key: 'OK' or 'REJECTED' (raises OSError when the service cannot be reached)."""
    if name == "FRED":
        st, _ = get(f"https://api.stlouisfed.org/fred/series?series_id=GDP&file_type=json&api_key={quote(v['FRED_API_KEY'])}")
        return "OK" if st == 200 else "REJECTED"
    if name == "EIA":
        st, _ = get(f"https://api.eia.gov/v2/?api_key={quote(v['EIA_API_KEY'])}")
        return "OK" if st == 200 else "REJECTED"
    if name == "NASS":
        st, body = get("https://quickstats.nass.usda.gov/api/get_counts/?commodity_desc=CORN&year=2025&key="
                       + quote(v["NASS_API_KEY"]))
        return "OK" if st == 200 and b"count" in body else "REJECTED"
    if name == "FAS/ESR":
        st, _ = get("https://apps.fas.usda.gov/OpenData/api/esr/regions", {"API_KEY": v["FAS_API_KEY"]})
        return "OK" if st == 200 else "REJECTED"
    if name == "AMS":
        auth = base64.b64encode(f"{v['AMS_API_KEY']}:".encode()).decode()
        st, _ = get("https://marsapi.ams.usda.gov/services/v1.2/reports", {"Authorization": f"Basic {auth}"})
        return "OK" if st == 200 else "REJECTED"
    if name == "BCCh":
        st, body = get("https://si3.bcentral.cl/SieteRestWS/SieteRestWS.ashx?function=GetSeries"
                       f"&timeseries=F073.TCO.PRE.Z.D&firstdate=2026-12-01&user={quote(v['BCCH_USER'])}"
                       f"&pass={quote(v['BCCH_PASS'])}")
        try:
            return "OK" if st == 200 and json.loads(body.decode("utf-8", "replace")).get("Codigo") == 0 else "REJECTED"
        except ValueError:
            return "REJECTED"
    if name == "INEGI":
        st, body = get("https://www.inegi.org.mx/app/api/indicadores/desarrolladores/jsonxml/INDICATOR/628194/es/0700/"
                       f"true/BIE/2.0/{quote(v['INEGI_TOKEN'])}?type=json")
        return "OK" if st == 200 and b"Series" in body else "REJECTED"
    if name == "Banxico":
        st, _ = get("https://www.banxico.org.mx/SieAPIRest/service/v1/series/SF43718/datos/oportuno?token="
                    + quote(v["BANXICO_TOKEN"]))
        return "OK" if st == 200 else "REJECTED"
    raise KeyError(name)


def unlocks(k: Key, n: dict) -> str:
    whole = sum(n.get(s, 0) for s in k.sources)
    parts = [f"{whole:,} ({' + '.join(f'{s} {n.get(s, 0):,}' for s in k.sources)})"] if k.sources else []
    if k.partial:
        parts.append(k.partial)
    return "; ".join(parts)


def main(argv=None, env=None, get=_get) -> int:
    env = os.environ if env is None else env
    n = counts()
    bad = 0
    print(f"{'key':<9} {'status':<9} unlocks (executable-reads)")
    for k in KEYS:
        vals = {e: env.get(e, "").strip() for e in k.env}
        if not all(vals.values()):
            missing = ", ".join(e for e, x in vals.items() if not x)
            status = "MISSING"
            hint = f"   set {missing} (sign up: {k.signup})"
        else:
            try:
                status = probe(k.name, vals, get)
            except OSError as e:
                status = "UNREACHABLE"
                hint = f"   could not reach the service ({type(e).__name__}); try again later"
            else:
                hint = "" if status == "OK" else f"   the service refused the key in {', '.join(k.env)}: check it"
            bad += status != "OK"
        print(f"{k.name:<9} {status:<9} {unlocks(k, n)}")
        if hint:
            print(hint)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
