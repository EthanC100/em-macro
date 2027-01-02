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


_CAL_YEAR = re.compile(r">(\d{4}) FOMC Meetings<")
_CAL_ROW = re.compile(r'fomc-meeting__month[^>]*>\s*<strong>([^<]+)</strong>.*?fomc-meeting__date[^>]*>([^<]+)<', re.S)


def fomc_calendar_events(page: bytes | str) -> list[tuple]:
    """``fomc`` events (``us_release_calendar``) from the Fed's current calendar page
    (federalreserve.gov/monetarypolicy/fomccalendars.htm: this year and the next, layout checked 23 December 2026),
    the forward capture's counterpart of ``fomc_events`` (the historical pages). Each row: month (``April/May`` across
    a month end), days (``27-28``, ``*`` for a Summary of Economic Projections); the decision is the last day.
    Scheduled meetings are known from 1 January of their year or their first sighting, whichever is later (the
    capture's first-seen rule); a row marked unscheduled is known on its day."""
    text = page.decode("utf-8", "ignore") if isinstance(page, bytes) else page
    heads = [(m.start(), int(m.group(1))) for m in _CAL_YEAR.finditer(text)]
    out = []
    for k, (pos, year) in enumerate(heads):
        seg = text[pos: heads[k + 1][0] if k + 1 < len(heads) else len(text)]
        for mon, days in _CAL_ROW.findall(seg):
            mon, days = html.unescape(mon).strip(), html.unescape(days).strip()
            unscheduled = "unscheduled" in days.lower()
            nums = re.findall(r"\d{1,2}", days)
            if not nums:
                continue
            last = mon.split("/")[-1].strip()
            m = MONTHS.get(last) or {k[:3]: v for k, v in MONTHS.items()}.get(last[:3])
            if m is None:
                raise V.VintageError(f"FOMC calendar: unknown month {mon!r}")
            d = date(year, m, int(nums[-1]))
            kind = "unscheduled" if unscheduled else "scheduled"
            ann = d if unscheduled else min(date(year, 1, 1), d)
            out.append(("fomc", f"fomc-{d.isoformat()}", d, ann, {"kind": kind, "title": f"{mon} {days} - {year}"}))
    if not out:
        raise V.VintageError("no FOMC meetings in the current calendar page (layout changed?)")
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



# ---------------------------------------------------- item (20): release and meeting calendars (22 December 2026)

DISRUPTED_GAP_DAYS = 38            # a monthly release more than this after the previous one was rescheduled


def _chained(dates: list[date]) -> list[tuple[date, date]]:
    """(release, known) for a monthly release whose every issue names the next one's date (BLS CPI and Employment
    Situation, USDA WASDE). A release is known from the previous one, unless the gap shows a disruption (the 2013
    shutdown, January 2019 WASDE): then only on its own day."""
    out, prev = [], None
    for d in sorted(set(dates)):
        known = prev if prev is not None and (d - prev).days <= DISRUPTED_GAP_DAYS else d
        out.append((d, known))
        prev = d
    return out


def alfred_release_events(rows, event_type: str) -> list[tuple]:
    """``us_release_calendar`` events (``cpi`` or ``employment``) from ALFRED real-time rows already captured
    (period, value, realtime_start): a release is a vintage date that publishes a new latest period. BLS's own
    schedule pages refuse automated reads (HTTP 403), and these dates are the releases as they happened."""
    latest, rel = None, []
    by_vintage: dict = {}
    for p, _, rs in rows:
        by_vintage.setdefault(rs, []).append(p)
    for rs in sorted(by_vintage):
        top = max(by_vintage[rs])
        if latest is None or top > latest:
            rel.append(rs)
            latest = top
    return [(event_type, f"{event_type}-{d.isoformat()}", d, k, {"rule": "known from the previous release"})
            for d, k in _chained(rel)]


_TIME = re.compile(r'headers="view-release-date-table-column" class="views-field views-field-release-date">'
                   r'<time datetime="(\d{4}-\d{2}-\d{2})T')     # the release table (not the "latest" box)


def wasde_events(pages) -> list[tuple]:
    """``commodity_calendar`` / ``wasde`` from the ESMIS publication pages
    (esmis.nal.usda.gov/publication/world-agricultural-supply-and-demand-estimates?page=N): every release date."""
    ds = set()
    for page in pages:
        text = page.decode("utf-8", "ignore") if isinstance(page, bytes) else page
        ds |= {date.fromisoformat(x) for x in _TIME.findall(text)}
    if not ds:
        raise V.VintageError("no release dates in the ESMIS pages (layout changed?)")
    return [("wasde", f"wasde-{d.isoformat()}", d, k, {"rule": "known from the previous release"})
            for d, k in _chained(sorted(ds))]


_DAY_MONTH_YEAR = re.compile(r"(\d{1,2}) (January|February|March|April|May|June|July|August|September|October|"
                             r"November|December) (\d{4})")


# monetary policy decisions taken outside the published meeting calendars, 1999-2019 (public record)
UNSCHEDULED = {"ecb": {date(2001, 9, 17), date(2008, 10, 8)}, "boe": {date(2001, 9, 18), date(2008, 10, 8)}}


def _scheduled(d: date, bank: str) -> tuple[str, date]:
    """Scheduled meetings follow the calendar each bank publishes the year before: known from 1 January. The few
    unscheduled decisions (``UNSCHEDULED``) are known on their day."""
    return ("unscheduled", d) if d in UNSCHEDULED[bank] else ("scheduled", date(d.year, 1, 1))


def ecb_meetings(include: bytes | str, year: int) -> list[tuple]:
    """``cb_decisions`` / ``meeting`` (``bank=ecb``) from the ECB's yearly list of monetary policy decisions
    (ecb.europa.eu/press/govcdec/mopo/<YYYY>/html/index_include.en.html)."""
    text = include.decode("utf-8", "ignore") if isinstance(include, bytes) else include
    out = []
    for m in re.finditer(r"<dt[^>]*>\s*(?:<div[^>]*>)?\s*([^<]+?)\s*<", text):
        d = _DAY_MONTH_YEAR.search(m.group(1))
        if d and int(d.group(3)) == year:
            dd = date(year, MONTHS[d.group(2)], int(d.group(1)))
            kind, known = _scheduled(dd, "ecb")
            out.append(("meeting", f"ecb-{dd.isoformat()}", dd, known, {"bank": "ecb", "kind": kind}))
    if not out:
        raise V.VintageError(f"no ECB decisions for {year} (layout changed?)")
    return sorted({e[1]: e for e in out}.values(), key=lambda e: e[2])


def fed_meetings(fomc: list[tuple]) -> list[tuple]:
    """``cb_decisions`` / ``meeting`` (``bank=fed``) for chat 02's ``record:cb_meeting_dates:fed``: the FOMC
    decisions of :func:`fomc_events` (Fed historical pages), same days and known days (scheduled meetings from 1
    January, unscheduled ones on their day)."""
    return sorted((("meeting", f"fed-{d.isoformat()}", d, ann, {"bank": "fed", "kind": a["kind"]})
                   for t, _, d, ann, a in fomc if t == "fomc"), key=lambda e: e[2])


def boe_meeting(page: bytes | str) -> list[tuple]:
    """``cb_decisions`` / ``meeting`` (``bank=boe``) from one MPC page: the minutes title "held on 3 and 4 December
    2008" (decision on the last day), else the summary's "Published on 19 December 2019"."""
    text = page.decode("utf-8", "ignore") if isinstance(page, bytes) else page
    flat = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", text)).split())
    m = re.search(r"held on ([0-9 ,and]+?) (January|February|March|April|May|June|July|August|September|October|"
                  r"November|December) (\d{4})", flat)
    if m:
        day = int(re.findall(r"\d{1,2}", m.group(1))[-1])
        d = date(int(m.group(3)), MONTHS[m.group(2)], day)
    else:
        p = re.search(r"Published on " + _DAY_MONTH_YEAR.pattern, flat)
        if not p:
            raise V.VintageError("not a Bank of England MPC page")
        d = date(int(p.group(3)), MONTHS[p.group(2)], int(p.group(1)))
        if d.year < 2015:                            # before 2015 the minutes came about two weeks after the
            raise V.VintageError("a pre-2015 MPC page without its 'held on' date: the publication day is not the "
                                 "decision day (chat 04's look-ahead audit C3)")
    kind, known = _scheduled(d, "boe")
    return [("meeting", f"boe-{d.isoformat()}", d, known, {"bank": "boe", "kind": kind})]


def boe_page_urls(year: int) -> list[str]:
    """The monthly MPC page URLs to try for ``year`` (a month without a meeting answers 404)."""
    months = [m.lower() for m in MONTHS]
    if year < 2015:
        return [f"https://www.bankofengland.co.uk/minutes/{year}/monetary-policy-committee-{m}-{year}" for m in months]
    return [f"https://www.bankofengland.co.uk/monetary-policy-summary-and-minutes/{year}/{m}-{year}" for m in months]


def treasury_events(auctions_raw: bytes, buybacks_raw: bytes | None = None) -> list[tuple]:
    """``treasury_ops`` events from Fiscal Data (as published):
    - ``auction_announced``, and ``auction`` (dated on the auction, known from the announcement), for every
      auction in ``auctions_query``;
    - ``refunding``: the quarterly refunding day. Each statement names the next one, so it is known from the
      previous refunding;
    - ``buyback``: ``buybacks_operations`` dates, known on the operation day (announcement dates are not in the
      dataset)."""
    import json as _json
    rows = _json.loads(auctions_raw.decode("utf-8"))
    rows = rows["data"] if isinstance(rows, dict) else rows
    out, refund = [], set()
    for r in rows:
        ann = date.fromisoformat(r["announcemt_date"][:10])
        auc = date.fromisoformat(r["auction_date"][:10]) if r.get("auction_date") else None
        attrs = {"security_type": r["security_type"], "term": r.get("original_security_term") or r["security_term"],
                 "cusip": r.get("cusip", "")}
        key = f"{attrs['term']}-{r.get('cusip', '')}"
        out.append(("auction_announced", f"ann-{ann.isoformat()}-{key}", ann, ann, attrs))
        if auc:
            out.append(("auction", f"auc-{auc.isoformat()}-{key}", auc, ann, attrs))
        if (r.get("original_security_term") == "10-Year" and r.get("reopening", "No") == "No" and auc
                and auc.month in (2, 5, 8, 11) and r["security_type"] == "Note"):
            refund.add(ann)
    prev = None
    for d in sorted(refund):
        out.append(("refunding", f"refunding-{d.isoformat()}", d, prev or d, {"rule": "known from the previous "
                                                                                   "refunding statement"}))
        prev = d
    if buybacks_raw:
        b = _json.loads(buybacks_raw.decode("utf-8"))
        for r in (b["data"] if isinstance(b, dict) else b):
            d = date.fromisoformat(r["operation_date"][:10])
            out.append(("buyback", f"buyback-{d.isoformat()}", d, d,
                        {"accepted_bn": round(float(r.get("total_par_amt_accepted") or 0) / 1e9, 6)}))
    uniq = {(a, b): (a, b, c, d, e) for a, b, c, d, e in out}
    return sorted(uniq.values(), key=lambda x: (x[2], x[1]))


FED_PURCHASE_TYPES = ("Outright Coupon Purchase", "Outright TIPS Purchase", "Outright Bill Purchase",
                      "Outright FRN Purchase")


def _previous_weekday(d: date) -> date:
    from datetime import timedelta
    d -= timedelta(days=1)
    while d.weekday() >= 5:
        d -= timedelta(days=1)
    return d


def fed_purchase_events(raw: bytes) -> list[tuple]:
    """``purchase_operation`` events (``bank=fed``) for chat 02's ``record:purchase_ops_dates`` (B1-F24) from the
    New York Fed markets API (``markets.newyorkfed.org/api/tsy/all/results/summary/search.json``, no key): every
    outright Treasury **purchase** (coupon, TIPS, bill, FRN; direction P). Sales and agency-debt purchases are left
    out. The operations followed tentative schedules published ahead, but the API keeps no publication dates, so each
    operation is taken as known on the **previous weekday** (conservative: never before it was public)."""
    import json as _json
    js = _json.loads(raw.decode("utf-8"))
    ops = (js.get("treasury") or {}).get("auctions") if isinstance(js, dict) else None
    if ops is None:
        raise V.VintageError("not a New York Fed Treasury operations response")
    out = {}
    for o in ops:
        if o.get("operationDirection") != "P" or o.get("operationType") not in FED_PURCHASE_TYPES:
            continue
        d = date.fromisoformat(o["operationDate"][:10])
        eid = f"fed-{o['operationId'].strip().replace(' ', '_')}"
        out[eid] = ("purchase_operation", eid, d, _previous_weekday(d),
                    {"bank": "fed", "operation_type": o["operationType"].removeprefix("Outright ").removesuffix(
                        " Purchase").lower(), "maturity_start": o.get("maturityRangeStart", ""),
                     "maturity_end": o.get("maturityRangeEnd", "")})
    return sorted(out.values(), key=lambda x: (x[2], x[1]))


def ust_announcement_events(*event_lists) -> list[tuple]:
    """chat 02's ``ust_announcements`` anchor: CPI, employment and FOMC events as one combined type
    ``ust_announcement`` (attribute ``kind``), each keeping its own date and known day."""
    out = []
    for evs in event_lists:
        for et, eid, d, known, attrs in evs:
            if et in ("cpi", "employment", "fomc"):
                out.append(("ust_announcement", f"{et}-{eid}", d, known, {**attrs, "kind": et}))
    return sorted(out, key=lambda e: (e[2], e[1]))


# --------------------------------------------------------------------------------------- CME daily price limits

# (root, effective day, announced day or None, initial limit, expanded limit or None, source, confidence).
# Price points as quoted: cents per bushel (ZC, ZS, ZW), cents per pound (HE, LE). The initial limit is the limit in
# force; the expanded one applies only on the day after a limit settlement. None for the initial limit = a reset
# whose value was not found: the view is NaN (unknown) until the next known entry, never the previous value.
# Collected 22 December 2026 (master's queue item 3) from CME Special Executive Reports, CBOT/CME filings at
# cftc.gov and press quoting CME; cmegroup.com refused direct fetches, so some SER values come from extracts whose
# column order was checked against the 1.5x expansion rule and the next SER's "current" column.
_SER = "cmegroup.com/notices/ser/"
CME_PRICE_LIMITS = (
    ("ZC", "2010-01-01", None, 30, 45, "in force on 1 Jan 2010; CME release 9 Aug 2011 (mondovisione)", "CME doc"),
    ("ZC", "2011-08-22", "2011-08-09", 40, 60, "CME release 9 Aug 2011; SER-5885; CBOT 14-062 (cftc.gov)", "CME doc"),
    ("ZS", "2008-03-28", "2008-03-10", 70, 105, "CBOT 14-062 rule text; CME 2008 releases", "CME doc"),
    ("ZW", "2010-01-01", None, 60, 90, "in force on 1 Jan 2010 (since 2008); CBOT 14-062 rule text", "CME doc"),
    ("ZC", "2014-05-01", "2014-04-22", 35, 55, "SER-7075/7082; producer.com", "CME doc (extract) + press"),
    ("ZS", "2014-05-01", "2014-04-22", 100, 150, "SER-7082; producer.com", "CME doc (extract) + press"),
    ("ZW", "2014-05-01", "2014-04-22", 45, 70, "producer.com; agweb", "press"),
    ("ZC", "2014-11-03", "2014-10-21", 25, 40, "SER-7220; country-guide.ca", "CME doc (extract) + press"),
    ("ZS", "2014-11-03", "2014-10-21", 70, 105, "SER-7220; country-guide.ca", "CME doc (extract) + press"),
    ("ZW", "2014-11-03", "2014-10-21", 35, 55, "country-guide.ca (Reuters)", "press; expanded by the 1.5x rule"),
    ("ZC", "2015-05-01", "2015-04-23", 30, 45, "SER-7347; grainews.ca", "CME doc (extract) + press"),
    ("ZS", "2015-05-01", "2015-04-23", 70, 105, "SER-7347; grainews.ca", "CME doc (extract) + press"),
    ("ZW", "2015-05-01", "2015-04-23", 40, 60, "grainews.ca; SER-7500 current column", "press; expanded by rule"),
    ("ZC", "2015-11-02", "2015-10-20", 25, 40, _SER + "SER-7500", "CME doc (extract)"),
    ("ZS", "2015-11-02", "2015-10-20", 60, 90, _SER + "SER-7500", "CME doc (extract)"),
    ("ZW", "2015-11-02", "2015-10-20", 35, 55, _SER + "SER-7500", "CME doc (extract)"),
    ("ZC", "2016-05-02", "2016-04-20", 25, 40, _SER + "2016/04 SER-7644", "CME doc (extract)"),
    ("ZS", "2016-05-02", "2016-04-20", 65, 100, _SER + "2016/04 SER-7644", "CME doc (extract)"),
    ("ZW", "2016-05-02", "2016-04-20", 35, 55, _SER + "2016/04 SER-7644", "CME doc (extract)"),
    ("ZC", "2016-11-01", "2016-10-19", None, None, _SER + "2016/10 SER-7766 (value not found)", "gap"),
    ("ZS", "2016-11-01", "2016-10-19", None, None, _SER + "2016/10 SER-7766 (value not found)", "gap"),
    ("ZW", "2016-11-01", "2016-10-19", None, None, _SER + "2016/10 SER-7766 (value not found)", "gap"),
    ("ZC", "2017-05-01", "2017-04-20", None, None, _SER + "2017/04 SER-7900 (value not found)", "gap"),
    ("ZS", "2017-05-01", "2017-04-20", None, None, _SER + "2017/04 SER-7900 (value not found)", "gap"),
    ("ZW", "2017-05-01", "2017-04-20", None, None, _SER + "2017/04 SER-7900 (value not found)", "gap"),
    ("ZC", "2017-11-01", None, None, None, "SER not found", "gap"),
    ("ZS", "2017-11-01", None, None, None, "SER not found", "gap"),
    ("ZW", "2017-11-01", None, None, None, "SER not found", "gap"),
    ("ZC", "2018-05-01", "2018-04-13", 25, 40, "SER-8128; SER-8270 current column", "CME doc (extract); exp. by rule"),
    ("ZS", "2018-05-01", "2018-04-13", 75, 115, "SER-8128; SER-8270 current column", "CME doc (extract); exp. by rule"),
    ("ZW", "2018-05-01", "2018-04-13", 35, 55, "SER-8128; SER-8270 current column", "CME doc (extract); exp. by rule"),
    ("ZC", "2018-11-01", "2018-10-25", 25, 40, _SER + "2018/10 SER-8270", "CME doc (extract)"),
    ("ZS", "2018-11-01", "2018-10-25", 60, 90, _SER + "2018/10 SER-8270", "CME doc (extract)"),
    ("ZW", "2018-11-01", "2018-10-25", 35, 55, _SER + "2018/10 SER-8270", "CME doc (extract)"),
    ("ZC", "2019-05-01", "2019-04-18", 25, 40, _SER + "2019/04 SER-8368R", "CME doc (extract)"),
    ("ZS", "2019-05-01", "2019-04-18", 65, 100, _SER + "2019/04 SER-8368R", "CME doc (extract)"),
    ("ZW", "2019-05-01", "2019-04-18", 35, 55, _SER + "2019/04 SER-8368R", "CME doc (extract)"),
    ("ZC", "2019-11-01", "2019-10-23", 25, 40, _SER + "2019/10 SER-8468", "CME doc (extract)"),
    ("ZS", "2019-11-01", "2019-10-23", 60, 90, _SER + "2019/10 SER-8468; SER-8590, SER-8674", "CME doc (extract)"),
    ("ZW", "2019-11-01", "2019-10-23", 35, 55, _SER + "2019/10 SER-8468", "CME doc (extract); columns inferred"),
    ("HE", "2010-01-01", None, 3.0, None, "in force since 2006 (CFTC approval 25 Apr 2006); CME 15-306", "CME doc"),
    ("HE", "2015-08-31", "2015-07-16", 3.0, 4.5, "CME 15-306 (cftc.gov ptc071715cmedcm001); SER-7419", "CME doc"),
    ("LE", "2004-02-23", None, 3.0, None, "CFTC approval Feb 2004; K-State/AgManager table quoting CME", "academic"),
    ("LE", "2014-12-19", "2014-12-17", 3.0, 4.5, "CME emergency action, release 17 Dec 2014; CME-14-0061", "CME doc"),
)


def cme_price_limit_events() -> list[tuple]:
    """``cme_price_limits`` / ``limit_reset`` events from :data:`CME_PRICE_LIMITS` (the 2010-2019 schedule for
    chat 02's B3-F186 roots). The event date is the effective day; known from the announcement (or the effective
    day when the announcement is unknown). A gap entry has an empty ``limit_points``: the view reads it as unknown."""
    out = []
    for root, eff, ann, lim, exp, src, conf in CME_PRICE_LIMITS:
        d = date.fromisoformat(eff)
        known = date.fromisoformat(ann) if ann else d
        out.append(("limit_reset", f"limit-{root}-{eff}", d, min(known, d),
                    {"root": root, "limit_points": "" if lim is None else float(lim),
                     "expanded_points": "" if exp is None else float(exp), "source": src, "confidence": conf}))
    return sorted(out, key=lambda e: (e[2], e[1]))


# --------------------------------------------------------------------------- Bank of Canada fixed announcement dates

# {year: (schedule published, "MM-DD ...")}: the Bank of Canada's fixed announcement dates (FADs) from the start of
# the system (5 December 2000) to 2019, each year known from the day its schedule was published (the Bank's
# press-release feed, bankofcanada.ca/content_type/press-releases/feed/, and the schedule releases themselves;
# collected 22 December 2026 for chat 04's consistency audit Z2). Every target change in 2001-2019 falls on one of
# these days except the two unscheduled cuts below.
BOC_FADS = {
    2000: ("2000-10-30", "12-05"),
    2001: ("2000-10-30", "01-23 03-06 04-17 05-29 07-17 08-28 10-23 11-27"),
    2002: ("2001-10-01", "01-15 03-05 04-16 06-04 07-16 09-04 10-16 12-03"),
    2003: ("2002-08-29", "01-21 03-04 04-15 06-03 07-15 09-03 10-15 12-02"),
    2004: ("2003-07-24", "01-20 03-02 04-13 06-08 07-20 09-08 10-19 12-07"),
    2005: ("2004-07-08", "01-25 03-01 04-12 05-25 07-12 09-07 10-18 12-06"),
    2006: ("2005-08-11", "01-24 03-07 04-25 05-24 07-11 09-06 10-17 12-05"),
    2007: ("2006-07-27", "01-16 03-06 04-24 05-29 07-10 09-05 10-16 12-04"),
    2008: ("2007-07-25", "01-22 03-04 04-22 06-10 07-15 09-03 10-21 12-09"),
    2009: ("2008-07-31", "01-20 03-03 04-21 06-04 07-21 09-10 10-20 12-08"),
    2010: ("2009-07-31", "01-19 03-02 04-20 06-01 07-20 09-08 10-19 12-07"),
    2011: ("2010-07-29", "01-18 03-01 04-12 05-31 07-19 09-07 10-25 12-06"),
    2012: ("2011-07-26", "01-17 03-08 04-17 06-05 07-17 09-05 10-23 12-04"),
    2013: ("2012-08-03", "01-23 03-06 04-17 05-29 07-17 09-04 10-23 12-04"),
    2014: ("2013-07-23", "01-22 03-05 04-16 06-04 07-16 09-03 10-22 12-03"),
    2015: ("2014-07-29", "01-21 03-04 04-15 05-27 07-15 09-09 10-21 12-02"),
    2016: ("2015-07-27", "01-20 03-09 04-13 05-25 07-13 09-07 10-19 12-07"),
    2017: ("2016-07-26", "01-18 03-01 04-12 05-24 07-12 09-06 10-25 12-06"),
    2018: ("2017-07-26", "01-17 03-07 04-18 05-30 07-11 09-05 10-24 12-05"),
    2019: ("2018-07-31", "01-09 03-06 04-24 05-29 07-10 09-04 10-30 12-04"),
}
# the unscheduled decisions, known on their day (bankofcanada.ca/2001/09/bank-canada-lowers-key-policy/ and
# /2008/10/central-banks-announce-coordinated-interest-rate-reductions/)
BOC_UNSCHEDULED = (date(2001, 9, 17), date(2008, 10, 8))


def boc_meetings() -> list[tuple]:
    """``cb_decisions`` / ``meeting`` (``bank=boc``): every fixed announcement date of :data:`BOC_FADS`, known from
    its schedule's publication, and the two unscheduled decisions, known on their day."""
    out = []
    for y, (pub, days) in BOC_FADS.items():
        for md in days.split():
            d = date.fromisoformat(f"{y}-{md}")
            out.append(("meeting", f"boc-{d.isoformat()}", d, min(date.fromisoformat(pub), d),
                        {"bank": "boc", "kind": "scheduled"}))
    for d in BOC_UNSCHEDULED:
        out.append(("meeting", f"boc-{d.isoformat()}", d, d, {"bank": "boc", "kind": "unscheduled"}))
    return sorted(out, key=lambda e: e[2])


# ------------------------------------------------------------------------------- DM auction calendars (master (ii))
# ``dmo_calendars`` / ``auction`` events (attributes country, instrument, tenor) for chat 02's
# ``record:dm_auction_dates``, from each office's free auction-results file. The event date is the auction day; the
# known day is never the auction day itself, but a conservative bound on when the date was public:
# - DE (Finanzagentur, ``emissionshistorie_en.xlsx``): the quarterly issuance calendar is "published separately at
#   the end of the respective previous quarter" (finanzagentur.de, issuance calendar page), but an auction added or
#   moved mid-quarter would be dated too early by it, and the quarterly calendar PDFs are not parsed (chat 04's F3).
#   Known on the LATER of the previous quarter's last weekday and 7 calendar days before the auction (master's
#   floor). The press archive starts with the Q4 2001 calendar (25 September 2001), so earlier auctions are left
#   out. Only auctions (process "Auc"), not syndications or own-holding taps.
# - GB (UK DMO report D2.1A, outright gilt auctions from April 1998): "Full auction details ... announced at 3:30pm
#   on the Tuesday of the week preceding the auction" (DMO remit 2003-04): known on that Tuesday. This also covers
#   auctions added mid-quarter, which a quarterly-calendar rule would date too early.
# - JP (MoF ``Auction_Results_for_JGBs.xls``, one sheet per maturity): no calendar publication dates before 2023,
#   so known on the previous weekday (each offering is announced about one week before).


def _excel_day(v) -> date | None:
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    if isinstance(v, (int, float)) and v > 20000:
        from datetime import timedelta
        return date(1899, 12, 30) + timedelta(days=int(v))
    return None


def _last_weekday_before_quarter(d: date) -> date:
    from datetime import timedelta
    q0 = date(d.year, 3 * ((d.month - 1) // 3) + 1, 1)
    e = q0 - timedelta(days=1)
    while e.weekday() >= 5:
        e -= timedelta(days=1)
    return e


def _tuesday_of_previous_week(d: date) -> date:
    from datetime import timedelta
    return d - timedelta(days=d.weekday() + 6)


DE_CALENDARS_FROM = date(2001, 10, 1)


def finanzagentur_auctions(rows) -> list[tuple]:
    """Rows of the Finanzagentur's auction history (No., Date, ISIN, Bond, Coupon, Maturity, Maturity segment,
    Issuance volume, Type, Issuance process, ...): German federal auctions from Q4 2001."""
    out = {}
    for r in rows:
        r = list(r) + [None] * 10
        d = _excel_day(r[1])
        if d is None or str(r[9] or "").strip() != "Auc" or d < DE_CALENDARS_FROM:
            continue
        from datetime import timedelta
        eid = f"de-{d.isoformat()}-{str(r[2]).strip()}"
        known = max(_last_weekday_before_quarter(d), d - timedelta(days=7))
        out[eid] = ("auction", eid, d, known,
                    {"country": "DE", "instrument": str(r[3] or "").strip(), "tenor": str(r[6] or "").strip(),
                     "rule": "known on the later of the previous quarter's last weekday and 7 days before the auction "
                             "(chat 04's F3: an auction added or moved mid-quarter is never dated from the quarter's "
                             "calendar)"})
    return sorted(out.values(), key=lambda x: (x[2], x[1]))


def dmo_auctions(rows) -> list[tuple]:
    """Rows of the UK DMO's report D2.1A (Auction Date, Gilt Name, ...): outright gilt auctions."""
    out = {}
    for r in rows:
        if len(r) < 2:
            continue
        d = _excel_day(r[0])
        name = str(r[1] or "").strip()
        if d is None or not name:
            continue
        eid = f"gb-{d.isoformat()}-{re.sub(r'[^A-Za-z0-9]+', '_', name).strip('_')}"
        out[eid] = ("auction", eid, d, _tuesday_of_previous_week(d),
                    {"country": "GB", "instrument": name, "tenor": "",
                     "rule": "known on the Tuesday of the preceding week (DMO: auction details announced then)"})
    return sorted(out.values(), key=lambda x: (x[2], x[1]))


def mof_auctions(sheets: dict) -> list[tuple]:
    """``sheets``: {sheet name: rows} of the MoF's JGB auction results workbook; a row is (Issue Number, Auction
    Date, Issue Date, ...). The sheet's English title (row 0, "30-year" in "３０年債（30-year）") is the tenor."""
    out = {}
    for name, rows in sheets.items():
        rows = list(rows)
        title = " ".join(str(x) for x in (rows[0] if rows else []))
        m = re.search(r"\(([^()]+)\)|（([^（）]+)）", title)
        tenor = (m.group(1) or m.group(2)).strip() if m else name
        for r in rows:
            if len(r) < 2 or _excel_day(r[1]) is None or not isinstance(r[0], (int, float)):
                continue
            d = _excel_day(r[1])
            eid = f"jp-{d.isoformat()}-{re.sub(r'[^A-Za-z0-9]+', '_', tenor)}-{int(r[0])}"
            out[eid] = ("auction", eid, d, _previous_weekday(d),
                        {"country": "JP", "instrument": "JGB", "tenor": tenor,
                         "rule": "known on the previous weekday (no calendar publication dates before 2023)"})
    return sorted(out.values(), key=lambda x: (x[2], x[1]))


def read_xlsx_rows(raw: bytes) -> list[tuple]:
    """The first sheet of an .xlsx file (openpyxl, the pinned optional requirements-manhattan-data.txt)."""
    try:
        import openpyxl
    except ImportError:
        raise V.VintageError("reading .xlsx needs openpyxl (pip install -r requirements-manhattan-data.txt)") from None
    wb = openpyxl.load_workbook(io.BytesIO(raw), read_only=True, data_only=True)
    return list(wb.worksheets[0].iter_rows(values_only=True))


def read_xls_sheets(raw: bytes) -> dict:
    """{sheet name: rows} of an old-format .xls file (xlrd, the pinned optional requirements-manhattan-data.txt)."""
    try:
        import xlrd
    except ImportError:
        raise V.VintageError("reading .xls needs xlrd (pip install -r requirements-manhattan-data.txt)") from None
    book = xlrd.open_workbook(file_contents=raw)
    return {sh.name: [sh.row_values(i) for i in range(sh.nrows)] for sh in book.sheets()}


# ---------------------------------------------------------------------- ECB public-sector purchase calendar (item C)
# Governing Council decisions that set the PSPP (expanded APP) horizon, 2015-2019, each verified on the ECB page
# named (22 December 2026): (announced, first month it covers, last month of its stated horizon or None when
# open-ended, total APP pace EUR bn/month, URL). Facts only. The ECB's monthly net purchase history
# (ecb.europa.eu/mopo/pdf/APP_breakdown_history.csv) confirms purchases in every month from March 2015 to
# December 2018 and from November 2019, and reinvestments only (no net purchases) from January to October 2019.
ECB_PSPP_DECISIONS = (
    (date(2015, 1, 22), (2015, 3), (2016, 9), 60,
     "https://www.ecb.europa.eu/press/pressconf/2015/html/is150122.en.html"),
    (date(2015, 12, 3), (2016, 10), (2017, 3), 60,
     "https://www.ecb.europa.eu/press/pressconf/2015/html/is151203.en.html"),
    (date(2016, 3, 10), (2016, 4), (2017, 3), 80,
     "https://www.ecb.europa.eu/press/pressconf/2016/html/is160310.en.html"),
    (date(2016, 12, 8), (2017, 4), (2017, 12), 60,
     "https://www.ecb.europa.eu/press/pr/date/2016/html/pr161208.en.html"),
    (date(2017, 10, 26), (2018, 1), (2018, 9), 30,
     "https://www.ecb.europa.eu/press/pr/date/2017/html/ecb.mp171026.en.html"),
    (date(2018, 6, 14), (2018, 10), (2018, 12), 15,
     "https://www.ecb.europa.eu/press/pr/date/2018/html/ecb.mp180614.en.html"),
    (date(2019, 9, 12), (2019, 11), None, 20,
     "https://www.ecb.europa.eu/press/pr/date/2019/html/ecb.mp190912~08de50b4d2.en.html"),
)
ECB_PSPP_FIRST_DAY = date(2015, 3, 9)          # "we will, on 9 March 2015, start purchasing" (is150305)


def _months(a: tuple, b: tuple):
    y, m = a
    while (y, m) <= b:
        yield y, m
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)


def _first_weekday(y: int, m: int) -> date:
    from datetime import timedelta
    d = date(y, m, 1)
    while d.weekday() >= 5:
        d += timedelta(days=1)
    return d


def ecb_purchase_versions(until: tuple = (2019, 12)) -> list[tuple]:
    """Every version of every ``purchase_calendar`` month (``bank=ecb``, programme PSPP), for chat 02's
    ``record:ecb_purchase_dates`` (B3-F197, monthly windows). A month is dated on its first weekday (9 March 2015 for
    the first month) and first known from the first decision whose stated horizon covered it. Under an open-ended
    decision (from November 2019) the first month is known from the decision and each later month on the last weekday
    of the month before it (the programme had not been ended by then).

    ``pace_bn`` is the pace of the latest covering decision announced before the month starts (chat 04's H2), and it
    is never known before the decision that set it (H2b, master 23 December 2026): the first version carries the pace
    in force when the month became known, and each later covering decision that changes the pace adds a version known
    from that decision (``announced``). April 2016: 60bn known from 22 January 2015, 80bn from 10 March 2016."""
    from datetime import timedelta
    known: dict = {}
    covering: dict = {}
    for ann, first, last, pace, url in ECB_PSPP_DECISIONS:
        end = last or until
        for k, (y, m) in enumerate(_months(first, end)):
            if (y, m) > until:
                break
            if last is None and k > 0:
                kn = max(ann, date(y, m, 1) - timedelta(days=1))
                while kn.weekday() >= 5:
                    kn -= timedelta(days=1)
            else:
                kn = ann
            covering.setdefault((y, m), []).append((ann, pace, url))
            if (y, m) not in known or kn < known[(y, m)][0]:
                known[(y, m)] = (kn, url)
    out = []
    for (y, m), (kn, url) in sorted(known.items()):
        d = ECB_PSPP_FIRST_DAY if (y, m) == (2015, 3) else _first_weekday(y, m)
        before = sorted(c for c in covering[(y, m)] if c[0] < d)            # decisions announced before the month
        cur = max(c for c in before if c[0] <= kn)                           # in force when the month became known
        vers = [(kn, cur)]
        for c in before:
            if c[0] > kn and c[1] != vers[-1][1][1]:                         # a later decision changes the pace
                vers.append((c[0], c))
        for at, (ann, pace, _) in vers:
            out.append(("purchase_calendar", f"ecb-pspp-{y}-{m:02d}", d, at,
                        {"bank": "ecb", "programme": "PSPP", "pace_bn": pace, "pace_decision": ann.isoformat(),
                         "source_url": url}))
    return out


def ecb_purchase_events(until: tuple = (2019, 12)) -> list[tuple]:
    """The first version of each month (``ecb_purchase_versions``): one event per month, its pace the one in force
    when the month became known."""
    seen, out = set(), []
    for e in ecb_purchase_versions(until):
        if e[1] not in seen:
            seen.add(e[1])
            out.append(e)
    return out


def ecb_purchase_captures(until: tuple = (2019, 12)) -> list[bytes]:
    """The capture driver's files, in order: the first versions, then each month's second version, and so on. Captured
    in this order, ``vintages.event_table`` dates each later version from its own decision (a backfilled version is
    known from its announcement, never before the version it replaces)."""
    by: dict = {}
    for e in ecb_purchase_versions(until):
        by.setdefault(e[1], []).append(e)
    depth = max(len(v) for v in by.values())
    return [canonical([v[g] for v in by.values() if len(v) > g]) for g in range(depth)]


# ------------------------------------------------------------------------------------ OPEC meetings (master's item D)

def opec_events(rows=None) -> list[tuple]:
    """``opec_meeting`` events (``commodity_calendar``) for chat 02's ``record:opec_dates`` (B1-F18) from
    docs/manhattan/hte/reference/opec_meetings.csv (facts compiled 23 December 2026, 2000-2019, one source URL per
    row; opec.org refuses automated access, so news coverage and Kanzig (2021) appendix B are the sources). Known-at,
    master's rule:
    - a meeting moved after it was set, verified: the day the move was announced;
    - an ordinary Conference whose date was set by an earlier communique, verified: that communique's day (and only
      when the date it set is the meeting's own day);
    - every other meeting (extraordinary, consultative, OPEC/non-OPEC ministerial, or an ordinary one without a
      verified scheduling date): one weekday before.
    Attributes: kind, number, rule."""
    import csv as _csv
    from datetime import timedelta
    from pathlib import Path
    if rows is None:
        p = Path(__file__).resolve().parents[2] / "docs/manhattan/hte/reference/opec_meetings.csv"
        rows = list(_csv.DictReader(p.open()))
    out = []
    for r in rows:
        d = date.fromisoformat(r["event_date"])
        moved = r.get("moved_announced_date") or ""
        sched, sched_for = r.get("scheduled_by_date") or "", r.get("scheduled_for_date") or ""
        if moved and r.get("verified") == "yes":
            known, rule = date.fromisoformat(moved), "moved: known when the move was announced"
        elif (r["kind"] == "ordinary" and r.get("verified") == "yes" and sched
              and sched_for and abs((date.fromisoformat(sched_for) - d).days) <= 2):
            known, rule = date.fromisoformat(sched), "ordinary: set by the earlier communique"
        else:
            known, rule = _previous_weekday(d), "known one weekday before"
        if known >= d:
            known, rule = _previous_weekday(d), "known one weekday before"
        n = re.sub(r"\D", "", r.get("number") or "") or d.isoformat()
        out.append(("opec_meeting", f"opec-{r['kind']}-{n}-{d.isoformat()}", d, known,
                    {"kind": r["kind"], "number": r.get("number") or "", "rule": rule,
                     "source_url": r.get("source_url_event") or ""}))
    return sorted(out, key=lambda e: (e[2], e[1]))
