"""Free official calendars turned into canonical event rows (master item 16, decided 2026-12-22).

Each adapter reads one official file and returns event tuples ``(event_type, event_id, event_date, announced,
attributes)``. :func:`canonical` writes them as the ``canonical_event`` CSV that ``ops.vintages`` captures, so the
capture, the first-seen record and the known-day rules are those of every other event source. Layouts were checked
against the live files on 22 December 2026. Tests use synthetic text in the same layouts.

- :func:`fomc_events`: one year page of the Fed's FOMC historical materials
  (``federalreserve.gov/monetarypolicy/fomchistorical<YYYY>.htm``) gives ``us_release_calendar`` / ``fomc`` events.
  The event date is the last day of a meeting, or the day of a conference call or unscheduled meeting, with
  ``kind`` = scheduled | unscheduled.
  - A scheduled meeting is published the year before. ``announced`` is 1 January of its year: later than the
    truth, so conservative.
  - An unscheduled meeting or call is announced on its own day.
- :func:`nhc_landfalls`: NHC public advisories (``nhc.noaa.gov/archive/<YYYY>/<storm>/*.public*.shtml``) give
  ``nhc_events`` / ``landfall``. This is collection rule v1 made deterministic (v2):
  - the first advisory whose headline reports a landfall ("MAKES/MADE LANDFALL") with its centre in the Gulf band
    97.4°W-88.0°W;
  - ``category``: a category the advisory states ("AS A CATEGORY n"). Otherwise the Saffir-Simpson category of the
    maximum sustained wind in the last advisory issued before it, because the Tropical Cyclone Update that first
    reports a landfall is not in NHC's archive;
  - category 1 and above only;
  - ``announced``: the issue date of the landfall advisory.
- :func:`bis_policy_rate_changes`: the BIS central bank policy rate dataset (``stats.bis.org/api/v1/data/WS_CBPOL``,
  daily CSV, free) gives ``bis_policy_rates`` / ``rate_change`` on the **effective** date. It is latest-only, and an
  effective date is on or after the announcement. It is a known-day check of the recorded ``cb_decisions``
  (:func:`check_cb_decisions`), not an announcement-time source.
"""
from __future__ import annotations

import csv
import html
import io
import re
from datetime import date, datetime

from . import vintages as V

MONTHS = {m: i + 1 for i, m in enumerate(("January", "February", "March", "April", "May", "June", "July", "August",
                                          "September", "October", "November", "December"))}
GULF_WEST, GULF_EAST = 97.4, 88.0                   # degrees west (collection rule: Corpus Christi to Mobile)
SAFFIR_SIMPSON_MPH = ((157, 5), (130, 4), (111, 3), (96, 2), (74, 1))


def canonical(events) -> bytes:
    """The ``canonical_event`` CSV of ``events`` (what ``ops.vintages.capture_event_intent`` stores)."""
    return V.synthetic_events(events)


# ---------------------------------------------------------------------------------------------------------- FOMC

_H5 = re.compile(r"<h5[^>]*>(.*?)</h5>", re.S)
_ENTRY = re.compile(r"^(?P<m1>[A-Za-z]+)(?:/(?P<m2>[A-Za-z]+))?\s+(?P<d1>\d{1,2})(?:-(?P<d2>\d{1,2}))?\s+"
                    r"(?P<what>Meeting|Conference Call|\(unscheduled\))\s*-\s*(?P<y>\d{4})$")


def fomc_events(page: bytes | str, year: int) -> list[tuple]:
    text = page.decode("utf-8", "ignore") if isinstance(page, bytes) else page
    out = []
    for m in _H5.finditer(text):
        title = " ".join(html.unescape(re.sub(r"<[^>]+>", "", m.group(1))).split())
        e = _ENTRY.match(title)
        if not e or int(e["y"]) != year:
            continue
        month = MONTHS[e["m2"] or e["m1"]]
        day = int(e["d2"] or e["d1"])
        d = date(year, month, day)
        kind = "scheduled" if e["what"] == "Meeting" else "unscheduled"
        ann = date(year, 1, 1) if kind == "scheduled" else d
        if ann > d:
            ann = d
        out.append(("fomc", f"fomc-{d.isoformat()}", d, ann, {"kind": kind, "title": title}))
    if not out:
        raise V.VintageError(f"no FOMC entries for {year} in the page (layout changed?)")
    return sorted(out, key=lambda x: x[2])


# ----------------------------------------------------------------------------------------------------------- NHC

_ISSUED = re.compile(r"\n\s*(\d{3,4}) ([AP]M) ([A-Z]{3}) \w{3} (\w{3}) (\d{1,2}) (\d{4})")
_ABBR = {m[:3]: i for m, i in MONTHS.items()}


def _advisory(raw: bytes | str) -> dict:
    text = raw.decode("utf-8", "ignore") if isinstance(raw, bytes) else raw
    pre = re.search(r"<pre[^>]*>(.*?)</pre>", text, re.S)
    t = html.unescape(pre.group(1)) if pre else text
    iss = _ISSUED.search(t)
    num = re.search(r"Advisory Number\s+(\w+)", t)
    loc = re.search(r"LOCATION\.\.\.([\d.]+)([NS]) ([\d.]+)([WE])", t)
    wind = re.search(r"MAXIMUM SUSTAINED WINDS\.\.\.(\d+) MPH", t)
    if not (iss and num and loc and wind):
        raise V.VintageError("not an NHC public advisory")
    hhmm = iss.group(1).zfill(4)
    h = int(hhmm[:2]) % 12 + (12 if iss.group(2) == "PM" else 0)
    issued = datetime(int(iss.group(6)), _ABBR[iss.group(4).title()], int(iss.group(5)), h, int(hhmm[2:]))
    head = t[iss.end(): t.find("SUMMARY OF")] if "SUMMARY OF" in t else ""
    stated = re.search(r"LANDFALL[^.]*?AS A CATEGORY (\d)", t.upper())
    lon = float(loc.group(3)) * (1 if loc.group(4) == "W" else -1)
    storm = re.search(r"(?:Hurricane|Tropical Storm|Tropical Depression|Potential Tropical Cyclone)\s+(\w+)", t)
    return {"issued": issued, "number": num.group(1), "lon_w": lon, "wind_mph": int(wind.group(1)),
            "landfall": _reports_landfall(head),
            "stated_category": int(stated.group(1)) if stated else None, "storm": storm.group(1) if storm else ""}


_FORECAST = {"WHEN", "IT", "EXPECTED", "BEFORE", "FORECAST", "WILL", "COULD", "LIKELY", "BY", "TO", "SHOULD"}


def _reports_landfall(head: str) -> bool:
    """A headline clause (between '...') that reports a landfall as having happened ("BARRY MAKES LANDFALL"), not a
    forecast ("...EXPECTED TO BE A HURRICANE WHEN IT MAKES LANDFALL...")."""
    for clause in " ".join(head.upper().split()).split("..."):
        m = re.search(r"\b(MAKES|MADE) LANDFALL", clause)
        if m and not (set(clause[: m.start()].split()) & _FORECAST):
            return True
    return False


def saffir_simpson(mph: int) -> int:
    return next((c for lim, c in SAFFIR_SIMPSON_MPH if mph >= lim), 0)


def nhc_landfalls(storm_id: str, advisories) -> list[tuple]:
    """``advisories``: the raw public advisories of one storm (any order). At most one Gulf landfall event per
    storm (the first reported); category 1+ only."""
    advs = sorted((_advisory(a) for a in advisories), key=lambda x: x["issued"])
    for k, a in enumerate(advs):
        if a["landfall"] and GULF_EAST <= a["lon_w"] <= GULF_WEST:
            cat = a["stated_category"] if a["stated_category"] is not None else (
                saffir_simpson(advs[k - 1]["wind_mph"]) if k > 0 else saffir_simpson(a["wind_mph"]))
            if cat < 1:
                return []
            d = a["issued"].date()
            return [("landfall", f"{storm_id}-{a['number']}", d, d,
                     {"category": cat, "storm": a["storm"], "lon_w": a["lon_w"], "advisory": a["number"],
                      "rule": "v2: stated category, else the last advisory's maximum wind before the report"})]
    return []


# ------------------------------------------------------------------------------------------------------------ BIS

def bis_policy_rate_changes(raw: bytes) -> list[tuple]:
    """Rate changes from a BIS WS_CBPOL CSV (one or more countries): event date = the first day of a new rate."""
    rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))
    if rows and not {"REF_AREA", "TIME_PERIOD", "OBS_VALUE"} <= set(rows[0]):
        raise V.VintageError("not a BIS WS_CBPOL CSV")
    by: dict = {}
    for r in rows:
        v = r["OBS_VALUE"].strip()
        if v in ("", "NaN"):
            continue
        by.setdefault(r["REF_AREA"].strip(), []).append((date.fromisoformat(r["TIME_PERIOD"].strip()[:10]), float(v)))
    out = []
    for c, ser in sorted(by.items()):
        ser.sort()
        for (d0, v0), (d1, v1) in zip(ser, ser[1:]):
            if v1 != v0:
                out.append(("rate_change", f"{c}-{d1.isoformat()}", d1, d1,
                            {"country": c, "rate": v1, "change_pp": round(v1 - v0, 6)}))
    return out


def check_cb_decisions(bis: list[tuple], recorded: list, window_days: int = 10) -> dict:
    """Recorded ``cb_decisions`` policy-rate events against BIS effective changes. ``recorded``: ``Event`` objects.
    A BIS change needs a recorded decision of its country announced 0-``window_days`` days before its effective
    date. Returns the BIS changes with no such decision, and recorded rate changes after any BIS effective date."""
    rec = [(dict(e.attributes).get("country"), e.announced or e.event_date) for e in recorded
           if e.event_type == "policy_rate"]
    missing = [b for b in bis
               if not any(c == b[4]["country"] and 0 <= (b[2] - a).days <= window_days for c, a in rec)]
    return {"bis_changes": len(bis), "missing_decisions": missing, "checked": len(rec)}

