"""Forward capture of the screen's declared sources: master's forward-period readiness audit (23 December 2026).

The nightly runner (``ops.runner``) captures only ``ops.data.SOURCES``: the synthetic source and three FRED FX series.
The screen's declared inputs live in ``ops.vintages`` (``SOURCES``, ``EVENT_SOURCES``), and nothing fetched them going
forward. This module says, for every one of them, how it is captured after freeze, and it does the capture. The runner
hook that calls it is an unapplied patch (``docs/manhattan/ops/drafts/runner-forward-capture.patch``), and the audit is
``docs/manhattan/hte/FORWARD_CAPTURE_AUDIT.md``.

**Routes** (``Plan.route``):

    fetch           a free URL serves the source's own layout; the bytes are captured as they are
    fetch_convert   a free URL serves another layout; ``CONVERTERS`` turns it into the source's layout
    adapter         pages read by an ``ops.calendar_adapters`` function (or ``ops.dane_emm``); the hook is listed, the
                    page fetch is still to build where ``Plan.needs`` says so
    rule            computed from a published rule for any year: no fetch, a person checks each year that the rule
                    still holds (``Plan.human``)
    reference_table a reviewed CSV in ``docs/manhattan/hte/reference``: a person adds each new row
    manual          a person captures each event (``Plan.human``)
    none            no forward route: the gap is open

**First seen.** Nothing here sets availability. The bytes go to ``vintages.capture_vintage_intent`` or
``capture_event_intent`` with the retrieval time, and replay makes each value available at max(its release, its
first sighting). The FRED converter gives each row ``realtime_start`` = the day it was seen, which is conservative:
FRED's own release day is never earlier than that in the file.

**Fails closed.** ``check`` refuses a capture when its layout check fails (``VintageError``) or when a series the
source maps is missing from the file (a renamed column or key would otherwise give fewer rows, silently). A refused
capture is recorded as ``forward_capture_failed`` with the reason class only, never a value, and the source's
consumers starve visibly (``ops.enrol`` reports ``source_not_served``). A file whose newest period is older than
``Plan.max_age_days`` is captured, and flagged ``stale`` in the health record.

Nothing here runs a network request at import or in tests: ``capture`` takes a ``fetch`` callable.
"""
from __future__ import annotations

import csv
import io
import re
import sys
import unicodedata
import zipfile
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Callable

from . import record_calendars  # noqa: F401  (registers rule_calendars)
from . import source_catalogue  # noqa: F401  (registers the declared sources)
from . import store as ST
from . import vintages as V

ROUTES = ("fetch", "fetch_convert", "adapter", "rule", "reference_table", "manual", "none")
AUTOMATIC = ("fetch", "fetch_convert")
CADENCES = ("nightly", "weekly", "monthly", "quarterly", "annual", "per_event")


class ForwardCaptureError(Exception):
    """A capture refused by ``check``: the message starts with its reason class (``format:``, ``missing:``)."""


@dataclass(frozen=True)
class Plan:
    source: str
    route: str
    cadence: str                     # how often the hook (or a person) acts
    urls: tuple = ()                 # templates: {from} (asof - lookback_days), {asof}, {year}, {id}
    convert: str | None = None       # a CONVERTERS key (fetch_convert)
    lookback_days: int = 45
    max_age_days: int | None = None  # newest period older than this at capture: flagged stale
    human: str = ""                  # what a person does, and how often ("" = nothing)
    needs: str = ""                  # what blocks automation (a free key, an adapter fetch to build, a URL to verify)
    headers: tuple = ()              # extra request headers ((name, value), ...)
    expect: tuple = ()               # series a layout-named source must emit (its series_map names come for free)
    builder: str | None = None       # a BUILDERS key: fetches several pages and returns the source's canonical file

    def __post_init__(self):
        if self.route not in ROUTES:
            raise ValueError(f"{self.source}: route {self.route!r}")
        if self.cadence not in CADENCES:
            raise ValueError(f"{self.source}: cadence {self.cadence!r}")
        if self.route in AUTOMATIC and not self.urls:
            raise ValueError(f"{self.source}: a {self.route} plan needs a URL")
        if self.builder is not None and (self.route != "adapter" or self.builder not in BUILDERS):
            raise ValueError(f"{self.source}: builder {self.builder!r} (adapter plans only)")
        if self.route == "fetch_convert" and self.convert not in CONVERTERS:
            raise ValueError(f"{self.source}: converter {self.convert!r}")
        if self.route in ("rule", "reference_table", "manual") and not self.human:
            raise ValueError(f"{self.source}: a {self.route} plan says what a person does")

    @property
    def automatic(self) -> bool:
        return (self.route in AUTOMATIC or self.builder is not None) and not self.needs

    def render(self, asof: date) -> list[str]:
        frm = asof - timedelta(days=self.lookback_days)
        sid = _fred_id(self.source) if self.convert == "fredgraph" else ""
        return [u.format(asof=asof.isoformat(), year=asof.year, id=sid, fromyear=frm.year, beyear=asof.year + 543,
                         mm=f"{asof.month:02d}", **{"from": frm.isoformat()})
                for u in self.urls]


# -- converters (another free layout -> the source's own layout) ------------------------------------------------------

def fredgraph_to_realtime(raw: bytes, seen: date) -> bytes:
    """FRED's keyless ``fredgraph.csv`` (``observation_date`` or ``DATE``, then the series) as a ``fred_realtime``
    file whose every row was first seen on ``seen`` (``realtime_start``). Missing values (``.``) are dropped."""
    rows = list(csv.reader(io.StringIO(raw.decode("utf-8-sig"))))
    if not rows or len(rows[0]) != 2 or rows[0][0].strip().lower() not in ("observation_date", "date"):
        raise V.VintageError("format: not a one-series fredgraph.csv")
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow(["realtime_start", "realtime_end", "date", "value"])
    for r in rows[1:]:
        if len(r) == 2 and r[1].strip() not in ("", "."):
            d = r[0].strip()[:10]                    # a value dated ahead (IORB's next day) is known from its date
            w.writerow([max(seen.isoformat(), d), "9999-12-31", d, r[1].strip()])
    return out.getvalue().encode()


def unzip_single(raw: bytes, seen: date) -> bytes:                 # noqa: ARG001  (same signature as the others)
    """The one text member of a CFTC yearly archive (``fut_fin_txt_<year>.zip``, ``fut_disagg_txt_<year>.zip``)."""
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        names = [n for n in z.namelist() if not n.endswith("/")]
        if len(names) != 1:
            raise V.VintageError(f"format: expected one member, found {len(names)}")
        return z.read(names[0])


def treasurydirect_to_fiscaldata(raw: bytes, seen: date) -> bytes:              # noqa: ARG001
    """TreasuryDirect's same-day announcements (``TA_WS/securities/announced?format=json``) as the Fiscal Data
    ``auctions_query`` JSON the ``fiscaldata_auctions`` layout reads (announcement fields only). Checked on 23
    December 2026: the 23 announcements both carried (24 September - 15 October 2026) agree on every field used
    (offering and maturing public amounts, issue and auction dates, terms, reopening, FRN and TIPS flags)."""
    import json
    rows = json.loads(raw.decode("utf-8"))
    if not isinstance(rows, list) or (rows and "announcementDate" not in rows[0]):
        raise V.VintageError("format: not a TreasuryDirect announced list")
    yn = lambda x: x if x in ("Yes", "No") else "No"                                       # noqa: E731
    num = lambda x: "null" if x in ("", None) else str(int(float(x)))                      # noqa: E731
    out = [{"cusip": r["cusip"], "security_type": r["securityType"], "security_term": r["securityTerm"],
            "original_security_term": r.get("originalSecurityTerm") or r["securityTerm"],
            "reopening": yn(r.get("reopening")), "floating_rate": yn(r.get("floatingRate")),
            "inflation_index_security": yn(r.get("inflationProtected")),
            "announcemt_date": r["announcementDate"][:10], "auction_date": r["competitiveAuctionCloseDate"][:10],
            "issue_date": r["issueDate"][:10], "offering_amt": num(r.get("offeringAmount")),
            "est_pub_held_mat_by_type_amt": num(r.get("privateHoldings"))} for r in rows]
    return json.dumps({"data": sorted(out, key=lambda x: (x["announcemt_date"], x["cusip"]))}).encode()


def semicolon_csv(raw: bytes, seen: date) -> bytes:                                # noqa: ARG001
    """A semicolon-separated CSV (the Bundesbank's SDMX-CSV) as a comma-separated one, cells unchanged."""
    rows = list(csv.reader(io.StringIO(raw.decode("utf-8-sig")), delimiter=";"))
    if not rows or "TIME_PERIOD" not in rows[0]:
        raise V.VintageError("format: not a semicolon SDMX-CSV")
    out = io.StringIO()
    csv.writer(out, lineterminator="\n").writerows(rows)
    return out.getvalue().encode()


def gpr_xls(raw: bytes, seen: date) -> bytes:                                     # noqa: ARG001
    """The authors' daily GPR workbook (``data_gpr_daily_recent.xls``: DAY as YYYYMMDD, GPRD, ...) as the
    ``wide_table`` CSV the source reads (``date``, then the columns). Needs xlrd."""
    try:
        import xlrd
    except ImportError:                                  # optional (requirements-manhattan-data.txt): a clear error
        raise V.VintageError("format: reading .xls needs xlrd (pip install -r requirements-manhattan-data.txt)") \
            from None
    try:
        sh = xlrd.open_workbook(file_contents=raw).sheet_by_index(0)
    except Exception as e:                                                       # noqa: BLE001
        raise V.VintageError(f"format: not the GPR workbook ({type(e).__name__})") from None
    head = [str(x).strip() for x in sh.row_values(0)]
    if "DAY" not in head or "GPRD" not in head:
        raise V.VintageError("format: no DAY / GPRD columns")
    di, gi = head.index("DAY"), head.index("GPRD")
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow(["date", "GPRD"])
    for k in range(1, sh.nrows):
        r = sh.row_values(k)
        d = str(r[di]).split(".")[0]
        if len(d) == 8 and d.isdigit() and r[gi] not in ("", None):
            w.writerow([f"{d[:4]}-{d[4:6]}-{d[6:]}", r[gi]])
    return out.getvalue().encode()

def acm_xls(raw: bytes, seen: date) -> bytes:                                     # noqa: ARG001
    """The NY Fed's ACM term-structure workbook (``ACMTermPremium.xls``, sheet ``ACM Daily``: ``DATE`` as
    ``21-Dec-2026``, then ACMY01..10, ACMTP01..10, ACMRNY01..10) as the ``wide_table`` CSV ``nyfed_acm`` reads
    (``DATE`` in ISO form, the columns as named). Needs xlrd."""
    try:
        import xlrd
    except ImportError:                                  # optional (requirements-manhattan-data.txt): a clear error
        raise V.VintageError("format: reading .xls needs xlrd (pip install -r requirements-manhattan-data.txt)") \
            from None
    try:
        sh = xlrd.open_workbook(file_contents=raw).sheet_by_name("ACM Daily")
    except Exception as e:                                                       # noqa: BLE001
        raise V.VintageError(f"format: not the ACM workbook with an ACM Daily sheet ({type(e).__name__})") from None
    head = [str(x).strip() for x in sh.row_values(0)]
    if not head or head[0] != "DATE" or "ACMTP10" not in head:
        raise V.VintageError("format: ACM Daily without DATE / ACMTP10")
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow(head)
    for k in range(1, sh.nrows):
        r = sh.row_values(k)
        try:
            d = datetime.strptime(str(r[0]).strip(), "%d-%b-%Y").date()
        except ValueError:
            continue
        w.writerow([d.isoformat()] + ["" if x in ("", None) else repr(float(x)) for x in r[1:]])
    return out.getvalue().encode()



_CLEV = {"CPI Inflation": "cleveland_nowcast", "Core CPI Inflation": "cleveland_nowcast:core_cpi",
         "PCE Inflation": "cleveland_nowcast:pce", "Core PCE Inflation": "cleveland_nowcast:core_pce"}


def cleveland_json(raw: bytes, seen: date) -> bytes:                              # noqa: ARG001
    """The Cleveland Fed's quarterly nowcast chart file (``nowcast_quarter.json``: one chart per quarter,
    subcaption ``2026:Q4``, a category label ``MM/DD`` per business day, four datasets) as ``canonical_vintage`` rows:
    each day's nowcast of the quarter's annualized inflation, released that day (the series as published, one point
    per day). Headline CPI is ``cleveland_nowcast``; core CPI, PCE and core PCE carry a suffix. Labels in months before
    the quarter's first belong to the next year (a quarter's nowcasts run until its data are out)."""
    import json
    try:
        charts = json.loads(raw.decode("utf-8-sig"))
        assert isinstance(charts, list) and charts
    except Exception:                                                            # noqa: BLE001
        raise V.VintageError("format: not the Cleveland nowcast chart file") from None
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow(["series", "period", "value", "release_date"])
    n = 0
    for ch in charts:
        try:
            y, q = ch["chart"]["subcaption"].split(":Q")
            y, q = int(y), int(q)
            labels = [c.get("label", "") for c in ch["categories"][0]["category"] if not c.get("vline")]
            sets = {d["seriesname"]: d["data"] for d in ch["dataset"]}
        except (KeyError, ValueError, IndexError, TypeError):
            raise V.VintageError("format: a nowcast chart without its quarter, labels or datasets") from None
        start = date(y, 3 * q - 2, 1)
        for name, series in _CLEV.items():
            for lab, pt in zip(labels, sets.get(name, [])):
                v = (pt or {}).get("value", "")
                if not re.fullmatch(r"\d\d/\d\d", lab) or v in ("", None):
                    continue
                mm, dd = int(lab[:2]), int(lab[3:])
                rel = date(y + (mm < start.month), mm, dd)
                w.writerow([series, start.isoformat(), v, rel.isoformat()])
                n += 1
    if not n:
        raise V.VintageError("format: no nowcast points")
    return out.getvalue().encode()


def gdpnow_xlsx(raw: bytes, seen: date) -> bytes:                                  # noqa: ARG001
    """The Atlanta Fed's GDPNow workbook (GDPTrackingModelDataAndForecasts.xlsx) as ``canonical_vintage`` rows
    ``gdpnow`` (period = the quarter's first day, released on its forecast date): every row of ``TrackingArchives``
    (Forecast Date, Quarter being forecasted, ..., GDP Nowcast) and the current quarter's ``TrackingHistory``
    (forecast dates across the first row, the ``GDP`` row's values). ``public_from`` drops what predates launch."""
    try:
        import openpyxl
    except ImportError:                                  # optional (requirements-manhattan-data.txt): a clear error
        raise V.VintageError("format: reading .xlsx needs openpyxl (pip install -r requirements-manhattan-data.txt)") \
            from None
    try:
        wb = openpyxl.load_workbook(io.BytesIO(raw), read_only=True, data_only=True)
        arch = list(wb["TrackingArchives"].iter_rows(values_only=True))
        hist = list(wb["TrackingHistory"].iter_rows(values_only=True))
    except Exception as e:                                                       # noqa: BLE001
        raise V.VintageError(f"format: not the GDPNow workbook ({type(e).__name__})") from None
    head = [str(x).strip() if x is not None else "" for x in arch[0]]
    if "Forecast Date" not in head or "GDP Nowcast" not in head:
        raise V.VintageError("format: TrackingArchives without Forecast Date / GDP Nowcast")
    fi, qi, gi = head.index("Forecast Date"), head.index("Quarter being forecasted"), head.index("GDP Nowcast")
    rows = {}

    def qstart(qend) -> date:
        return date(qend.year, qend.month - 2, 1)
    for r in arch[1:]:
        if isinstance(r[fi], datetime) and isinstance(r[qi], datetime) and isinstance(r[gi], (int, float)):
            rows[(qstart(r[qi].date()), r[fi].date())] = float(r[gi])
    title = next((str(r[0]) for r in hist if r and r[0] and "nowcast and components for" in str(r[0])), "")
    m = re.search(r"for (\d{4})q([1-4])", title)
    gdp = next((r for r in hist if r and r[0] == "GDP"), None)
    dates = next((r for r in hist if r and any(isinstance(x, datetime) for x in r)), None)
    if not (m and gdp and dates):
        raise V.VintageError("format: TrackingHistory without its quarter, dates or GDP row")
    q = date(int(m.group(1)), 3 * int(m.group(2)) - 2, 1)
    for d, v in zip(dates, gdp):
        if isinstance(d, datetime) and isinstance(v, (int, float)):
            rows[(q, d.date())] = float(v)
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow(["series", "period", "value", "release_date"])
    for (p, d), v in sorted(rows.items()):
        w.writerow(["gdpnow", p.isoformat(), repr(v), d.isoformat()])
    return out.getvalue().encode()


_MOF_WEEK = re.compile(r"^(\d{4})\D+(\d{1,2})\D+(\d{1,2})\s*~\s*(?:(\d{4})\D+)?(\d{1,2})\D+(\d{1,2})\s*$")


def _mof_week_end(cell: str) -> date | None:
    """The last day of a MoF week label (``2026．12．6～12．12``, ``2006．12．31～ 2007．1．6``); None if not a week."""
    m = _MOF_WEEK.match(unicodedata.normalize("NFKC", cell).strip())
    if not m:
        return None
    y = int(m[4]) if m[4] else int(m[1]) + (int(m[5]) < int(m[2]))
    return date(y, int(m[5]), int(m[6]))


def mof_week(raw: bytes, seen: date) -> bytes:                                    # noqa: ARG001
    """MoF's weekly International Transactions in Securities (``week.csv``, cp932) as the ``wide_table`` CSV
    ``jp_mof_flows`` reads: ``week_ending`` (the week's Saturday) and ``pia_lt_debt_net``, column 7 of the file:
    1. Portfolio Investment Assets (residents), long-term debt securities, Net (100 million yen). The header rows are
    checked so a moved column fails closed."""
    try:
        rows = list(csv.reader(io.StringIO(raw.decode("cp932"))))
    except UnicodeDecodeError:
        raise V.VintageError("format: not MoF's cp932 weekly file") from None
    norm = [[unicodedata.normalize("NFKC", c).strip() for c in r] for r in rows]
    have = (any(len(r) > 6 and r[1].startswith("1. Portfolio Investment Assets") for r in norm)
            and any(len(r) > 6 and r[4] == "Long-term debt securities" for r in norm)
            and any(len(r) > 6 and r[4:7] == ["Acquisition", "Disposition", "Net"] for r in norm)
            and any("Unit: 100 million Yen" in " ".join(r) for r in norm))
    if not have:
        raise V.VintageError("format: MoF weekly file without its Portfolio Investment Assets / Long-term debt "
                             "securities / Net header or its unit")
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow(["week_ending", "pia_lt_debt_net"])
    n = 0
    for r in rows:
        end = _mof_week_end(r[0]) if r else None
        if end is None or len(r) < 7:
            continue
        v = r[6].replace(",", "").strip()
        if not re.fullmatch(r"-?\d+(\.\d+)?", v):
            continue
        w.writerow([end.isoformat(), v])
        n += 1
    if not n:
        raise V.VintageError("format: no weekly rows")
    return out.getvalue().encode()

_EN_MONTHS = {m: i + 1 for i, m in enumerate(["January", "February", "March", "April", "May", "June", "July", "August",
                                               "September", "October", "November", "December"])}


def ksh_cpi_yoy(raw: bytes) -> dict:
    """{month: CPI change on the same month a year earlier, per cent} from KSH STADAT 1.2.1.2 (ara0040.csv, cp1250,
    ';'): the block "Corresponding period of the previous year = 100.0%", column Total (the year only on January)."""
    try:
        rows = list(csv.reader(io.StringIO(raw.decode("cp1250")), delimiter=";"))
        head = next(r for r in rows if r and r[0] == "Year")
        ti = head.index("Total")
    except (UnicodeDecodeError, StopIteration, ValueError):
        raise V.VintageError("format: not KSH's STADAT 1.2.1.2 with a Total column") from None
    out, block, y = {}, "", None
    for r in rows:
        if r and "= 100" in r[0]:
            block = r[0]
        if not (block.startswith("Corresponding period of the previous year") and len(r) > ti and r[1] in _EN_MONTHS):
            continue
        y = int(r[0]) if r[0].strip() else y
        if y and r[ti].strip():
            out[date(y, _EN_MONTHS[r[1]], 1)] = round(float(r[ti].replace(",", ".")) - 100.0, 6)
    if not out:
        raise V.VintageError("format: no previous-year = 100 rows in KSH's table")
    return out


def ksh_cpi(raw: bytes, seen: date) -> bytes:                                      # noqa: ARG001
    """``ksh_cpi``'s ``wide_table``: ``month`` and ``total_yoy`` for the months the split serves from KSH
    (source_catalogue.CPI_SPLICE: from 2026-01)."""
    from . import source_catalogue as SC
    start = SC.CPI_SPLICE["HU"]["from"]
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow(["month", "total_yoy"])
    for p, v in sorted(ksh_cpi_yoy(raw).items()):
        if p >= start:
            w.writerow([p.isoformat(), repr(v)])
    return out.getvalue().encode()


SPLICE_WINDOW = 60      # master (23 December 2026): the last 60 overlap months before the splice point


def splice_test(national: dict, oecd: dict, before: date | None = None, window: int = SPLICE_WINDOW,
                tol: float = 0.1) -> dict:
    """Master's splice test (recent-window rule): the last ``window`` months before ``before`` (the splice point)
    that both series hold must ALL have |national YoY - OECD YoY| <= ``tol`` pp. Fewer than ``window`` overlap
    months fails closed. ``max_full_pp`` reports the whole overlap for the record."""
    common = sorted(p for p in set(national) & set(oecd) if before is None or p < before)
    last = common[-window:]
    d = max((abs(national[p] - oecd[p]) for p in last), default=None)
    full = max((abs(national[p] - oecd[p]) for p in common), default=None)
    return {"months": len(last), "first": last[0] if last else None, "last": last[-1] if last else None,
            "max_abs_diff_pp": None if d is None else round(d, 3),
            "overlap_months": len(common), "max_full_pp": None if full is None else round(full, 3),
            "ok": len(last) >= window and round(d, 9) <= tol}


_CZ_MONTHS = {m: i + 1 for i, m in enumerate(["leden", "únor", "březen", "duben", "květen", "červen", "červenec",
                                               "srpen", "září", "říjen", "listopad", "prosinec"])}


def czso_cpi_yoy(raw: bytes) -> dict:
    """{month: CPI change on the same month a year earlier, per cent} from CZSO DataStat selection CEN0101HT02
    (Míra inflace - měsíční, CSV): rows "Přírůstek indexu spotřebitelských cen ke stejnému měsíci předchozího roku",
    Česko, Měsíce "listopad 2026"."""
    try:
        rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))
        assert rows and {"Ukazatel", "Území", "Měsíce", "Hodnota"} <= set(rows[0])
    except (UnicodeDecodeError, AssertionError):
        raise V.VintageError("format: not CZSO's CEN0101HT02 CSV (Ukazatel, Území, Měsíce, Hodnota)") from None
    out = {}
    for r in rows:
        if r["Ukazatel"].startswith("Přírůstek indexu spotřebitelských cen ke stejnému měsíci") and \
                r["Území"] == "Česko" and r["Hodnota"].strip():
            m, _, y = r["Měsíce"].strip().rpartition(" ")
            if m in _CZ_MONTHS and y.isdigit():
                out[date(int(y), _CZ_MONTHS[m], 1)] = float(r["Hodnota"])
    if not out:
        raise V.VintageError("format: no same-month-a-year-earlier rows for Česko")
    return out


def czso_cpi(raw: bytes, seen: date) -> bytes:                                     # noqa: ARG001
    """``czso_cpi``'s ``wide_table`` (``month``, ``total_yoy``) for the months the split serves from CZSO."""
    from . import source_catalogue as SC
    start = SC.CPI_SPLICE["CZ"]["from"]
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow(["month", "total_yoy"])
    for p, v in sorted(czso_cpi_yoy(raw).items()):
        if p >= start:
            w.writerow([p.isoformat(), repr(v)])
    return out.getvalue().encode()


CONVERTERS: dict[str, Callable[[bytes, date], bytes]] = {"gdpnow": gdpnow_xlsx, "cleveland": cleveland_json,"fredgraph": fredgraph_to_realtime, "unzip": unzip_single,
                                                         "treasurydirect": treasurydirect_to_fiscaldata,
                                                         "semicolon": semicolon_csv, "gpr_xls": gpr_xls,
                                                         "mof_week": mof_week, "acm_xls": acm_xls,
                                                         "ksh_cpi": ksh_cpi, "czso_cpi": czso_cpi}


# -- builders (several pages through the existing, tested parsers -> one canonical file) ---------------------------

def build_cb_decisions(fetch, asof: date) -> bytes:
    """``cb_decisions`` going forward: ECB meetings (this year's decision list, and next year's from December), BoE
    MPC pages of this year to the current month (a month without a meeting answers 404 and is skipped) and the NY
    Fed's outright Treasury purchases of the last 60 days (policy-rate changes are ``bis_policy_rates``). The
    BoC's fixed dates, CME and ECB purchase months stay with a person (``human_queue``)."""
    from . import calendar_adapters as CA
    ev = []
    for y in ([asof.year, asof.year + 1] if asof.month == 12 else [asof.year]):
        try:
            ev += CA.ecb_meetings(fetch(f"https://www.ecb.europa.eu/press/govcdec/mopo/{y}/html/index_include.en.html",
                                        ()), y)
        except Exception as e:                                       # noqa: BLE001
            if y == asof.year:
                raise V.VintageError(f"format: ECB decisions {y} ({type(e).__name__})") from None
    for u in CA.boe_page_urls(asof.year)[: asof.month]:
        try:
            page = fetch(u, ())
        except Exception as e:                                       # noqa: BLE001  (404: no meeting that month)
            if "404" in str(e):
                continue
            raise
        ev += CA.boe_meeting(page)
    frm = (asof - timedelta(days=60)).isoformat()
    ev += CA.fed_purchase_events(fetch("https://markets.newyorkfed.org/api/tsy/all/results/summary/search.json"
                                       f"?startDate={frm}&endDate={asof.isoformat()}", ()))
    uniq = sorted(set((e[0], e[1], e[2], e[3], tuple(sorted(e[4].items()))) for e in ev))
    return CA.canonical([(a, b, c, d, dict(t)) for a, b, c, d, t in uniq])


def build_us_release_calendar(fetch, asof: date) -> bytes:
    """``us_release_calendar`` going forward: FOMC meetings from the Fed's current calendar (this year and the next),
    as ``fomc`` and as ``ust_announcement`` (kind fomc). CPI and employment release dates need the FRED releases API
    (a free key) or BLS's schedule (refuses scripts): a person's step until then."""
    from . import calendar_adapters as CA
    fomc = [e for e in CA.fomc_calendar_events(fetch("https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm",
                                                     ())) if e[2].year >= asof.year]
    return CA.canonical(fomc + CA.ust_announcement_events(fomc))


def build_bis_policy_rates(fetch, asof: date) -> bytes:
    """``bis_policy_rates`` going forward: rate changes in the BIS WS_CBPOL daily data of the last 60 days."""
    from . import calendar_adapters as CA
    frm = (asof - timedelta(days=60)).isoformat()
    return CA.canonical(CA.bis_policy_rate_changes(
        fetch(f"https://stats.bis.org/api/v1/data/WS_CBPOL/D..?format=csv&startPeriod={frm}", ())))


def build_treasury_ops(fetch, asof: date) -> bytes:
    """``treasury_ops`` going forward: ``calendar_adapters.treasury_events`` on TreasuryDirect's same-day
    announcements (through ``treasurydirect_to_fiscaldata``) and Fiscal Data's buyback operations of the last 200 days
    (timely: the operation of 22 December 2026 was listed that day)."""
    from . import calendar_adapters as CA
    auctions = treasurydirect_to_fiscaldata(
        fetch("https://www.treasurydirect.gov/TA_WS/securities/announced?format=json&days=200", ()), asof)
    frm = (asof - timedelta(days=200)).isoformat()
    buybacks = fetch("https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/od/"
                     f"buybacks_operations?filter=operation_date:gte:{frm}&page[size]=1000", ())
    return CA.canonical(CA.treasury_events(auctions, buybacks))

_MOF = "https://www.mof.go.jp/policy/international_policy/reference/itn_transactions_in_securities/"
_REIWA = re.compile(r"令和(\d+|元)年(\d{1,2})月(\d{1,2})日")


def _reiwa(m) -> date:
    return date(2018 + (1 if m[1] == "元" else int(m[1])), int(m[2]), int(m[3]))


def mof_schedule(page: bytes) -> dict:
    """{week's last day: release day} from MoF's release schedule (``schedule.htm``: a row per release day, 令和 dates,
    listing the weeks it covers ``令和8年12月20日～12月26日`` and the months it covers, which are skipped)."""
    text = unicodedata.normalize("NFKC", re.sub(r"<[^>]+>", " ", page.decode("utf-8", "replace")))
    text = " ".join(text.split())
    out = {}
    day = None
    for m in re.finditer(r"令和(?:\d+|元)年\d{1,2}月\d{1,2}日(?:\s*\([月火水木金土日]\))?(?:\s*~\s*(?:令和(?:\d+|元)年)?"
                         r"\d{1,2}月\d{1,2}日)?", text):
        tok = m.group(0)
        if "~" in tok:                                  # a week covered: from ~ to (the year only when it changes)
            a, b = tok.split("~")
            start = _reiwa(_REIWA.search(a))
            mm = re.search(r"(?:令和(\d+|元)年)?(\d{1,2})月(\d{1,2})日", b)
            y = (2018 + (1 if mm[1] == "元" else int(mm[1]))) if mm[1] else start.year + (int(mm[2]) < start.month)
            if day is not None:
                out[date(y, int(mm[2]), int(mm[3]))] = day
        elif "(" in tok:                                # a release day (with its weekday)
            day = _reiwa(_REIWA.search(tok))
    if not out:
        raise V.VintageError("format: no weeks in MoF's release schedule (layout changed?)")
    return out


def build_jp_mof_release(fetch, asof: date) -> bytes:                              # noqa: ARG001
    """``jp_mof_release`` going forward: a ``release`` event per week (attribute period = its Saturday) on its day in
    MoF's release schedule, and for the newest week in ``week.csv`` the later of that and the file's Final Update day
    (the day it actually came out)."""
    sched = mof_schedule(fetch(_MOF + "schedule.htm", ()))
    rows = list(csv.reader(io.StringIO(fetch(_MOF + "week.csv", ()).decode("cp932"))))
    upd = next((m for r in rows[:3] for c in r
                if (m := re.search(r"Final Update\s+([A-Za-z]+)\s+(\d{1,2})\s*,\s*(\d{4})", c))), None)
    weeks = [e for r in rows if r and (e := _mof_week_end(r[0])) is not None]
    if upd is None or not weeks:
        raise V.VintageError("format: week.csv without its Final Update date or weeks")
    final = datetime.strptime(f"{upd[1]} {upd[2]} {upd[3]}", "%B %d %Y").date()
    newest = max(weeks)
    sched[newest] = max(sched.get(newest, final), final)
    return V.synthetic_events([("release", f"jp_mof_release-{p.isoformat()}", d, None, {"period": p.isoformat()})
                               for p, d in sorted(sched.items())])


_ES_MONTHS = {"ene": 1, "feb": 2, "mar": 3, "abr": 4, "may": 5, "jun": 6, "jul": 7, "ago": 8, "sep": 9, "oct": 10,
              "nov": 11, "dic": 12}
_DANE_PAGE = ("https://www.dane.gov.co/index.php/estadisticas-por-tema/industria/encuesta-mensual-manufacturera-con-"
              "enfoque-territorial-emmet")


def build_dane_emm(fetch, asof: date) -> bytes:
    """``dane_emm`` going forward: the newest EMMET release. The survey page links the national annex
    (``anex-EMMET-TotalNacional-<mon><year>.xlsx``) under its printed publication day (``15-dic-2026``); the annex is
    read by ``ops.dane_emm`` (sheet "Indices total por clase", total industry) and served year on year within the
    release, released on that day. A printed day after the capture day, or none, fails closed."""
    from . import dane_emm as D
    page = fetch(_DANE_PAGE, ()).decode("utf-8", "replace")
    link = re.search(r'href="([^"]*anex-EMMET-TotalNacional-[a-z]+\d{4}\.xlsx)"', page, re.I)
    days = list(re.finditer(r"\b(\d{1,2})-(ene|feb|mar|abr|may|jun|jul|ago|sep|oct|nov|dic)-(\d{4})\b",
                            page[:link.start()] if link else "", re.I))
    if link is None or not days:
        raise V.VintageError("format: no national EMMET annex with its publication day on DANE's page")
    d = days[-1]
    rel = date(int(d[3]), _ES_MONTHS[d[2].lower()], int(d[1]))
    if rel > asof:
        raise V.VintageError(f"format: the annex's printed day {rel} is after the capture day")
    url = link[1] if link[1].startswith("http") else "https://www.dane.gov.co" + link[1]
    rows = D.yoy_rows(D.annex_levels(D.read_sheets(fetch(url, ()))), rel)
    if not rows:
        raise V.VintageError("format: the EMMET annex gave no year-on-year rows")
    return D.canonical(rows)


_AG_DROUGHT = "https://agindrought.unl.edu/Home.aspx/ReturnCropsTimeSeriesM2020"
_AG_CROPS = (("corn", "corn"), ("soybeans", "soybeans"), ("winter_wheat", "winter wheat"))


def build_usdm_drought(fetch, asof: date) -> bytes:                                # noqa: ARG001
    """``usdm_drought`` going forward: for corn, soybeans and winter wheat, USDA Ag in Drought's United States series
    (the JSON its time-series page reads: per map date, the percent of the crop's production area in D0..D4,
    cumulative) as the ``wide_table`` ``ValidStart`` + one column per crop: the D1-D4 share's change on the week in
    percentage points (chat 02's pin), for maps exactly 7 days apart."""
    import json
    from urllib.parse import quote
    series = {}
    for col, crop in _AG_CROPS:
        url = (f"{_AG_DROUGHT}?ctype={quote(json.dumps(crop))}&ltype={quote(json.dumps('1'))}"
               f"&loc={quote(json.dumps('United States'))}")
        try:
            rows = json.loads(fetch(url, (("Content-Type", "application/json; charset=utf-8"),)))["d"]
            series[col] = {date.fromisoformat(r["Date"]): float(r["D1"]) for r in rows}
        except (ValueError, KeyError, TypeError):
            raise V.VintageError(f"format: Ag in Drought's {crop} series without Date / D1") from None
        if not series[col]:
            raise V.VintageError(f"format: no {crop} weeks")
    days = sorted(set.intersection(*(set(v) for v in series.values())))
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow(["ValidStart"] + [c for c, _ in _AG_CROPS])
    for prev, d in zip(days, days[1:]):
        if (d - prev).days == 7:
            w.writerow([d.isoformat()] + [repr(series[c][d] - series[c][prev]) for c, _ in _AG_CROPS])
    return out.getvalue().encode()


_IIP_AREAS = {"AUS": "AU", "BRA": "BR", "CAN": "CA", "CHE": "CH", "G163": "EA", "GBR": "GB", "IND": "IN", "JPN": "JP",
              "KOR": "KR", "MEX": "MX", "NOR": "NO", "NZL": "NZ", "SWE": "SE", "ZAF": "ZA"}
_IMF_API = "https://api.imf.org/external/sdmx/2.1/data/IMF.STA,{flow}/{key}?startPeriod={year}"


def _imf_quarters(raw: bytes, what: str) -> dict:
    """{(ISO3, quarter end): value} from an IMF SDMX-CSV response (COUNTRY, TIME_PERIOD ``2026-Q3``, OBS_VALUE in
    units: the SCALE column is display metadata, the values are not scaled)."""
    rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))
    if not rows or not {"COUNTRY", "TIME_PERIOD", "OBS_VALUE"} <= set(rows[0]):
        raise V.VintageError(f"format: the IMF {what} response without COUNTRY / TIME_PERIOD / OBS_VALUE")
    out = {}
    for r in rows:
        m = re.fullmatch(r"(\d{4})-Q([1-4])", r["TIME_PERIOD"].strip())
        v = r["OBS_VALUE"].strip()
        if m and v not in ("", "NaN"):
            y, q = int(m[1]), int(m[2])
            end = date(y, 12, 31) if q == 4 else date(y, 3 * q + 1, 1) - timedelta(days=1)
            out[(r["COUNTRY"].strip(), end)] = float(v)
    return out


def build_imf_iip(fetch, asof: date) -> bytes:
    """``imf_iip`` going forward: ``nfa_gdp:<ISO2>`` = net IIP (NETAL_P.NIIP, US dollars, quarter end) / the last
    four quarters' nominal GDP in US dollars x 100 (QNEA B1GQ, domestic currency, NSA, each quarter at the ER
    period-average XDC per USD: the current_account:CO/TH construction), chat 02's pin; period = the quarter end; EA
    is the euro-area aggregate (G163). The API is latest-only: every row is released on the capture day (first
    sighting), and a later revision is a later version that first-seen-only replay ignores."""
    keys, yr = "+".join(_IIP_AREAS), asof.year - 3
    hdr = _IMF_CSV
    niip = _imf_quarters(fetch(_IMF_API.format(flow="IIP", key=f"{keys}.NETAL_P.NIIP.USD.Q", year=yr), hdr), "IIP")
    gdp = _imf_quarters(fetch(_IMF_API.format(flow="QNEA", key=f"{keys}.B1GQ.V.NSA.XDC.Q", year=yr - 1), hdr), "QNEA")
    fx = _imf_quarters(fetch(_IMF_API.format(flow="ER", key=f"{keys}.XDC_USD.PA_RT.Q", year=yr - 1), hdr), "ER")
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow(["series", "period", "value", "release_date"])
    for (c3, end), nfa in sorted(niip.items()):
        qs = [end]
        for _ in range(3):
            first = date(qs[-1].year, qs[-1].month, 1)
            qs.append(date(first.year, first.month - 2, 1) - timedelta(days=1) if first.month > 3
                      else date(first.year - 1, 12, 31))
        if not all((c3, q) in gdp and fx.get((c3, q)) for q in qs):
            continue
        usd = sum(gdp[(c3, q)] / fx[(c3, q)] for q in qs)
        ratio = 100.0 * nfa / usd
        if not -1000.0 < ratio < 1000.0:
            raise V.VintageError(f"format: nfa_gdp:{_IIP_AREAS[c3]} {ratio:.0f}% at {end} (a unit or scale change?)")
        w.writerow([f"nfa_gdp:{_IIP_AREAS[c3]}", end.isoformat(), repr(round(ratio, 6)), asof.isoformat()])
    return out.getvalue().encode()


_WASDE_CSV = "https://www.usda.gov/sites/default/files/documents/oce-wasde-report-data-{ym}.csv"
_WASDE_TABLES = {"corn": ("U.S. Feed Grain and Corn Supply and Use", "Corn"),
                 "soybeans": ("U.S. Soybeans and Products Supply and Use (Domestic Measure)", "Oilseed, Soybean"),
                 "wheat": ("U.S. Wheat Supply and Use", "Wheat")}


def wasde_report(raw: bytes) -> tuple:
    """(release date, {crop: {marketing year: (ending stocks, total use)}}) from one WASDE report data file
    (``oce-wasde-report-data-YYYY-MM.csv``): the US supply-and-use tables of corn, soybeans and all wheat, million
    bushels, as that report published them."""
    rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))
    need = {"ReportTitle", "Commodity", "Region", "MarketYear", "Attribute", "Value", "Unit", "ReleaseDate"}
    if not rows or not need <= set(rows[0]):
        raise V.VintageError("format: not a WASDE report data file")
    rel = {r["ReleaseDate"].strip()[:10] for r in rows if r["ReleaseDate"].strip()}
    if len(rel) != 1:
        raise V.VintageError(f"format: a WASDE file with {len(rel)} release dates")
    out = {c: {} for c in _WASDE_TABLES}
    for crop, (title, comm) in _WASDE_TABLES.items():
        for r in rows:
            if (r["ReportTitle"].strip() == title and r["Commodity"].strip() == comm and r["Region"].strip()
                    == "United States" and r["Unit"].strip() == "Million Bushels" and r["MarketYear"].strip()
                    and r["Attribute"].strip() in ("Ending Stocks", "Use, Total")):
                k = 0 if r["Attribute"].strip() == "Ending Stocks" else 1
                cur = list(out[crop].get(r["MarketYear"].strip(), (None, None)))
                cur[k] = float(r["Value"])
                out[crop][r["MarketYear"].strip()] = tuple(cur)
        if not any(None not in v for v in out[crop].values()):
            raise V.VintageError(f"format: no US {crop} ending stocks and total use")
    return date.fromisoformat(rel.pop()), out


def wasde_revisions(prev: tuple, cur: tuple) -> list:
    """Chat 02's pin: per crop, (this report's ending stocks - the previous report's, same marketing year) / this
    report's total use x 100, for the newest marketing year in both reports (the projected year; in May the
    April-projected year, May's estimate). Rows (series, release date, value, release date)."""
    rel, now = cur
    out = []
    for crop in _WASDE_TABLES:
        both = sorted(y for y in now[crop] if y in prev[1][crop] and None not in now[crop][y]
                      and prev[1][crop][y][0] is not None and now[crop][y][1])
        if both:
            y = both[-1]
            es, use = now[crop][y]
            out.append((f"wasde_stocks_revision:{crop}", rel, round(100.0 * (es - prev[1][crop][y][0]) / use, 6), rel))
    return out


def build_usda_wasde(fetch, asof: date) -> bytes:
    """``usda_wasde`` going forward: the report data files of the last 13 months (a month whose report is not out
    yet, or missing, is skipped), each consecutive pair of reports giving ``wasde_stocks_revision:<crop>`` dated at
    the later report's release (12:00 ET). Only consecutive months pair (a missing month gives no value for itself
    or the month after: fail closed). On 23 December 2026 the May and June 2026 files answered 404 and USDA's
    historical-data page refuses scripts, so those months are gaps in the history."""
    reps = []
    for k in range(12, -1, -1):
        m = asof.year * 12 + asof.month - 1 - k
        try:
            raw = fetch(_WASDE_CSV.format(ym=f"{m // 12}-{m % 12 + 1:02d}"), ())
        except Exception:                                                        # noqa: BLE001  (not out yet)
            continue
        if raw.lstrip()[:1] == b"<":
            continue                                                             # the site's not-found page
        reps.append((m, wasde_report(raw)))
    reps = [(m, r) for m, r in reps if r[0] <= asof]
    pairs = [(a, b) for (ma, a), (mb, b) in zip(reps, reps[1:]) if mb == ma + 1]   # the previous report only
    if not pairs:
        raise V.VintageError("format: no two consecutive WASDE reports found")
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow(["series", "period", "value", "release_date"])
    for a, b in pairs:
        for s_, p_, v_, r_ in wasde_revisions(a, b):
            w.writerow([s_, p_.isoformat(), repr(v_), r_.isoformat()])
    return out.getvalue().encode()


_SNOTEL_STATES = ("AZ", "CA", "CO", "ID", "MT", "NV", "NM", "OR", "UT", "WA", "WY")
_SNOTEL = ("https://wcc.sc.egov.usda.gov/reportGenerator/view_csv/customMultipleStationReport/daily/start_of_period/"
           "{q}/{a},{b}/WTEQ::value,WTEQ::median_1991")
SNOWPACK_SEASON = ((11, 1), (6, 30))     # chat 02's pin; MELT_OUT can end it earlier
# chat 02's melt-out rule (sum of medians < 1% of the water year's peak): the medians are 1991-2020 climatology, so the
# date is fixed. Over the 11 states' active SNTL sites (23 December 2026) the sum peaks on 1 April (11,891 in) and
# first falls below 1% on 30 June (0.99%): the last day served is 29 June
MELT_OUT = (6, 29)


def snotel_west_index(raw: bytes) -> dict:
    """{day: 100 x sum SWE / sum 1991-2020 median - 100} over the western SNOTEL sites reporting that day with a
    median > 0 (chat 02's pin: the aggregate ratio, not the mean of site percentages), from the NRCS report
    generator's CSV (Date, Station Id, Station Name, SWE, median)."""
    rows = [r for r in csv.reader(io.StringIO(raw.decode("utf-8", "replace"))) if r and not r[0].startswith("#")]
    if not rows or rows[0][:2] != ["Date", "Station Id"] or len(rows[0]) < 5 or "Median" not in rows[0][4]:
        raise V.VintageError("format: not the SNOTEL report with SWE and its 1991-2020 median")
    acc: dict = {}
    for r in rows[1:]:
        if len(r) >= 5 and r[3].strip() and r[4].strip() and float(r[4]) > 0:
            a = acc.setdefault(date.fromisoformat(r[0]), [0.0, 0.0])
            a[0] += float(r[3])
            a[1] += float(r[4])
    return {d: round(100.0 * sw / md - 100.0, 6) for d, (sw, md) in acc.items() if md > 0}


def _in_snow_season(d: date) -> bool:
    (m1, d1), (m2, d2) = SNOWPACK_SEASON
    md = (d.month, d.day)
    return md >= (m1, d1) or md <= min((m2, d2), MELT_OUT)


def build_nrcs_snotel(fetch, asof: date) -> bytes:
    """``nrcs_snotel`` going forward: the West-wide SWE index (:func:`snotel_west_index`, 11 western states) on each
    Sunday of the last three weeks, period = the Sunday, known Monday (chat 02's pin). Out of season (after the melt-out
    date or 30 June, before 1 November) no value is served: the capture then re-reads the last in-season Sundays,
    which first-seen-only replay ignores, and the source shows stale."""
    from urllib.parse import quote
    end = asof - timedelta(days=1)
    if not _in_snow_season(end):                        # the last in-season week instead (unchanged, stale)
        m2, d2 = min(SNOWPACK_SEASON[1], MELT_OUT)
        end = date(end.year if (end.month, end.day) > (m2, d2) else end.year - 1, m2, d2)
    q = ("(" + " OR ".join(f'state="{st}"' for st in _SNOTEL_STATES)
         + ') AND network="SNTL" AND element="WTEQ" AND outServiceDate="2100-01-01"|name')
    raw = fetch(_SNOTEL.format(q=quote(q, safe='|="'), a=(end - timedelta(days=20)).isoformat(), b=end.isoformat()),
                ())
    idx = snotel_west_index(raw)
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow(["Date", "west_swe_pct"])
    for d in sorted(idx):
        if d.weekday() == 6 and _in_snow_season(d):
            w.writerow([d.isoformat(), repr(idx[d])])
    return out.getvalue().encode()



def build_bot_ca(fetch, asof: date) -> bytes:
    """``bot_ca`` going forward: the newest quarter-end table of the Bank of Thailand's monthly report (needs
    poppler's pdftotext on the capture host), parsed with its trade-balance identity, released on its printed date."""
    from . import bot_ca as B
    rows = B.forward_rows(fetch, asof)
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["series", "period", "value", "release_date"])
    for s, p, v, rel in rows:
        w.writerow([s, p.isoformat(), repr(v), rel.isoformat()])
    return buf.getvalue().encode()


_NBS = "https://www.stats.gov.cn/english/PressRelease/"
_NBS_LINK = re.compile(r"Purchasing Managers.{1,3} Index for (\w+) (\d{4})\"\s*href=\"\./(\d{6}/t(\d{8})_\d+\.html)\"")
_NBS_HEAD = re.compile(r"purchasing managers.{1,3} index \(PMI\) of China.{1,3}s manufacturing industry was "
                       r"(\d{2}\.\d)\s*%", re.I)


def build_nbs_pmi(fetch, asof: date) -> bytes:
    """``nbs_pmi`` going forward: the NBS English press-release list, each "Purchasing Managers' Index for <month>
    <year>" release on it, the headline manufacturing PMI from its first paragraph, released on the date in its
    URL (``tYYYYMMDD``, 09:30 Beijing). Canonical rows ``nbs_pmi`` (period = the month)."""
    import html as _html
    from . import calendar_adapters as CA
    listing = fetch(_NBS, ()).decode("utf-8", "replace")
    links = _NBS_LINK.findall(listing)
    if not links:
        raise V.VintageError("format: no PMI release on the NBS list")
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow(["series", "period", "value", "release_date"])
    for mon, year, path, ymd in links:
        m = CA.MONTHS.get(mon)
        if m is None:
            raise V.VintageError(f"format: month {mon!r}")
        page = _html.unescape(re.sub(r"<[^>]+>", " ", fetch(_NBS + path, ()).decode("utf-8", "replace")))
        hit = _NBS_HEAD.search(re.sub(r"\s+", " ", page))
        if hit is None:
            raise V.VintageError("format: no headline manufacturing PMI in the release")
        w.writerow(["nbs_pmi", date(int(year), m, 1).isoformat(), hit.group(1),
                    f"{ymd[:4]}-{ymd[4:6]}-{ymd[6:]}"])
    return out.getvalue().encode()


PD_BREAK = "SBN2024"
PD_COUPONS = ("PDPOSGSC-L2", "PDPOSGSC-G2L3", "PDPOSGSC-G3L6", "PDPOSGSC-G6L7", "PDPOSGSC-G7L11", "PDPOSGSC-G11L21",
              "PDPOSGSC-G21")


def build_nyfed_pd(fetch, asof: date) -> bytes:
    """``nyfed_pd`` going forward: primary dealers' net outright positions in Treasury coupons (TIPS excluded), the
    sum of the seven maturity buckets of the current series break (``PD_BREAK``), per Wednesday as-of date, from the
    NY Fed markets API (millions USD). A week missing any bucket is left out; a new series break makes the keys
    vanish, so the capture fails closed (``missing``) until the plan names the new break."""
    import json
    by: dict = {}
    for key in PD_COUPONS:
        js = json.loads(fetch(f"https://markets.newyorkfed.org/api/pd/get/{PD_BREAK}/timeseries/{key}.json", ())
                        .decode("utf-8"))
        for o in (js.get("pd") or {}).get("timeseries") or []:
            v = str(o.get("value", "")).strip()
            if v not in ("", "*"):
                by.setdefault(o["asofdate"][:10], {})[key] = float(v)
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow(["As Of Date", "primary_dealer_positions"])
    for d, vals in sorted(by.items()):
        if len(vals) == len(PD_COUPONS):
            w.writerow([d, repr(sum(vals.values()))])
    return out.getvalue().encode()


BUILDERS: dict = {"nyfed_pd": build_nyfed_pd, "nbs_pmi": build_nbs_pmi, "cb_decisions": build_cb_decisions, "us_release_calendar": build_us_release_calendar,
                  "bis_policy_rates": build_bis_policy_rates, "treasury_ops": build_treasury_ops,
                  "bot_ca": build_bot_ca, "jp_mof_release": build_jp_mof_release,
                  "dane_emm": build_dane_emm, "usdm_drought": build_usdm_drought,
                  "imf_iip": build_imf_iip, "usda_wasde": build_usda_wasde,
                  "nrcs_snotel": build_nrcs_snotel}


def _fred_id(sid: str) -> str:
    src = V.SOURCES[sid]
    if src.layout != "fred_realtime" or len(src.series_map) != 1:
        raise ValueError(f"{sid}: not a one-series FRED source")
    return src.series_map[0][0]


# -- the registry ----------------------------------------------------------------------------------------------------

_FREDGRAPH = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={id}&cosd={from}"
_PY_UA = (("User-Agent", "Python-urllib/%d.%d" % sys.version_info[:2]),)
_IMF = "https://api.imf.org/external/sdmx/2.1/data/IMF.{agency},{flow}/{keys}?startPeriod={{fromyear}}"   # a date: 403
_IMF_CSV = (("Accept", "application/vnd.sdmx.data+csv"),)
_OECD = "https://sdmx.oecd.org/public/rest/data/OECD.SDD.STES,DSD_STES_REVISIONS@DF_STES_REVISIONS,4.0/"
_OECD_CPI = "+".join(sorted(a for a, c in V.OECD_ISO2.items() if c in V.OECD_CPI_START))
_OECD_AREAS = "+".join(sorted(a for a, c in V.OECD_ISO2.items() if c not in ("CO", "TH")))   # not in the database
_LOOKBACK = {"daily": 45, "weekly": 120, "monthly": 1100, "quarterly": 1100, "irregular": 400, "annual": 1100}
_MAX_AGE = {"daily": 10, "weekly": 21, "monthly": 75, "quarterly": 200, "irregular": None, "annual": 800}


def _fred_plans() -> dict:
    out = {}
    for sid, src in V.SOURCES.items():
        if src.layout == "fred_realtime" and len(src.series_map) == 1:
            out[sid] = Plan(sid, "fetch_convert", "nightly", (_FREDGRAPH,), convert="fredgraph",
                            lookback_days=_LOOKBACK[src.frequency], max_age_days=_MAX_AGE[src.frequency],
                            headers=_PY_UA)
    return out


def _imf(sid: str, agency: str, flow: str, freq: str, max_age: int) -> Plan:
    parts = [k.split(".") for k, _ in V.SOURCES[sid].series_map]   # the API refuses whole keys joined by "+",
    keys = ".".join("+".join(dict.fromkeys(p[i] for p in parts))    # so join within each dimension (unmapped
                    for i in range(len(parts[0])))                   # cross-products parse to no name)
    return Plan(sid, "fetch", "weekly", (_IMF.format(agency=agency, flow=flow, keys=keys),),
                lookback_days=_LOOKBACK[freq], max_age_days=max_age, headers=_IMF_CSV)


_BUILD = "to build: a page fetch for the adapter (the parser exists and is tested)"
_CANONICAL = ("to build: no forward adapter; the historical file is a canonical CSV assembled for the real run")
_RULE_YEARLY = "each January, check that the rule (statute, exchange or agency schedule) still holds for the year"

FORWARD: dict[str, Plan] = {
    **_fred_plans(),
    # ---- CFTC and ICE positioning: the current year's file, every night (the release calendar dates each week)
    "cftc_tff": Plan("cftc_tff", "fetch_convert", "nightly",
                     ("https://www.cftc.gov/files/dea/history/fut_fin_txt_{year}.zip",), convert="unzip",
                     max_age_days=14),
    "cftc_disagg": Plan("cftc_disagg", "fetch_convert", "nightly",
                        ("https://www.cftc.gov/files/dea/history/fut_disagg_txt_{year}.zip",), convert="unzip",
                        max_age_days=14),
    "ice_cot": Plan("ice_cot", "fetch", "nightly", ("https://www.ice.com/publicdocs/futures/COTHist{year}.csv",),
                    max_age_days=14),             # on 22 December 2026 the newest week was 3 November: stale
    "cftc_release": Plan("cftc_release", "adapter", "weekly",
                         ("https://www.cftc.gov/MarketReports/CommitmentsofTraders/ReleaseSchedule/index.htm",),
                         needs="to build: a parser for CFTC's release-schedule page (each year's Friday dates and "
                               "holiday shifts); until then the fallback lag holds outside NO_FALLBACK_WINDOWS"),
    # ---- 2-year government yields (rate_diff_2y): official free files, next-day lag
    "boc_2y": Plan("boc_2y", "fetch", "nightly",
                   ("https://www.bankofcanada.ca/valet/observations/BD.CDN.2YR.DQ.YLD/json?start_date={from}",),
                   max_age_days=10),
    "riksbank_2y": Plan("riksbank_2y", "fetch", "nightly",
                        ("https://api.riksbank.se/swea/v1/Observations/SEGVB2YC/{from}/{asof}",), max_age_days=10),
    "ecb_yc_2y": Plan("ecb_yc_2y", "fetch", "nightly",
                      ("https://data-api.ecb.europa.eu/service/data/YC/B.U2.EUR.4F.G_N_A.SV_C_YM.SR_2Y"
                       "?format=csvdata&startPeriod={from}",), max_age_days=10),
    "mof_jgb_2y": Plan("mof_jgb_2y", "fetch", "nightly",
                       ("https://www.mof.go.jp/english/policy/jgbs/reference/interest_rate/jgbcme.csv",),
                       max_age_days=10),
    "mof_jgb_2y_hist": Plan("mof_jgb_2y_hist", "fetch", "monthly",
                            ("https://www.mof.go.jp/english/policy/jgbs/reference/interest_rate/historical/"
                             "jgbcme_all.csv",), max_age_days=45),
    "snb_2y": Plan("snb_2y", "fetch", "nightly", ("https://data.snb.ch/api/cube/rendeiduebd/data/csv/en",),
                   max_age_days=40),             # republished monthly (vintages.MONTH_END_SESSIONS)
    "norges_zc_2y": Plan("norges_zc_2y", "fetch", "nightly",
                         ("https://data.norges-bank.no/api/data/GOVT_ZEROCOUPON/B.2Y?format=sdmx-csv"
                          "&startPeriod={from}",), max_age_days=10),
    "rba_2y": Plan("rba_2y", "fetch", "nightly", ("https://www.rba.gov.au/statistics/tables/csv/f2-data.csv",),
                   max_age_days=10),
    "rba_2y_hist": Plan("rba_2y_hist", "fetch", "monthly",
                        ("https://www.rba.gov.au/statistics/tables/xls-hist/f02dhist.xls",), max_age_days=None),
    "boe_glc_2y": Plan("boe_glc_2y", "fetch", "nightly",
                       ("https://www.bankofengland.co.uk/-/media/boe/files/statistics/yield-curves/"
                        "latest-yield-curve-data.zip",), max_age_days=10),
    # ---- IMF and OECD (latest-only or edition-dated)
    "imf_ctot": _imf("imf_ctot", "RES", "CTOT", "monthly", 240),       # about 5 months behind (MONTH_END_SESSIONS)
    "imf_bop_ca": _imf("imf_bop_ca", "STA", "BOP", "quarterly", 300),
    "imf_qnea_gdp": _imf("imf_qnea_gdp", "STA", "QNEA", "quarterly", 300),
    "imf_er_q": _imf("imf_er_q", "STA", "ER", "quarterly", 300),
    **{f"imf_il_reserves_{c}": _imf(f"imf_il_reserves_{c}", "STA", "IL", "monthly",
                                    31 * (V.MONTH_END_SESSIONS[f"imf_il_reserves_{c}"][0] + 1))
       for c in ("br", "cl", "co", "id", "in", "kr", "mx", "pe", "ph", "th", "tw")},      # chat 04's M1: per economy
    "oecd_mei_revisions": Plan("oecd_mei_revisions", "fetch", "weekly",
                               tuple(_OECD + k + "?startPeriod={fromyear}&format=csvfile"
                                     for k in (_OECD_AREAS + ".Q.CA+B1GQ_V...", _OECD_AREAS + ".M.PRVM...",
                                               _OECD_CPI + ".M.CP...")),
                               lookback_days=800, max_age_days=120,
                               expect=tuple(f"current_account:{c}" for c in sorted(set(V.OECD_ISO2.values()))
                                            if c not in ("CO", "TH"))
                               + tuple(f"cpi_yoy:{c}" for c in sorted(V.OECD_CPI_START))),
    "bis_eer_weights": Plan("bis_eer_weights", "fetch", "weekly",
                            ("https://www.bis.org/statistics/eer/weightsb.xlsx",), max_age_days=None),
    # ---- weather and climate
    "cpc_oni": Plan("cpc_oni", "fetch", "weekly", ("https://www.cpc.ncep.noaa.gov/data/indices/oni.ascii.txt",),
                    max_age_days=120),           # keyed on each season's middle month: about 2-3 months behind
    "usdm_drought": Plan("usdm_drought", "adapter", "nightly", (_AG_DROUGHT,), builder="usdm_drought",
                         max_age_days=14, expect=("drought_monitor:corn", "drought_monitor:soybeans",
                                                  "drought_monitor:wheat")),
    "nhc_events": Plan("nhc_events", "adapter", "per_event", ("https://www.nhc.noaa.gov/index-at.xml",),
                       needs="to verify at season start (June): calendar_adapters.nhc_landfalls reads the "
                             "advisories, but on 23 December 2026 the 2026 archive page listed no storms and the live "
                             "feed was empty, so no builder could be checked live (master)"),
    # ---- US agencies with free keys or files to convert
    "eia_wpsr": Plan("eia_wpsr", "adapter", "weekly", ("https://api.eia.gov/v2/petroleum/",),
                     needs="a free EIA API key, and a converter to the weekly_table columns"),
    "eia_storage": Plan("eia_storage", "adapter", "weekly", ("https://api.eia.gov/v2/natural-gas/stor/wkly/",),
                        needs="a free EIA API key, and a converter to the weekly_table columns"),
    "nass_crop_progress": Plan("nass_crop_progress", "fetch", "weekly",
                               ("https://quickstats.nass.usda.gov/api/api_GET/?format=CSV&source_desc=SURVEY"
                                "&statisticcat_desc=PROGRESS&year={year}",),
                               needs="a free NASS Quick Stats key (ETHAN_FREE_KEYS.md)"),
    "usda_esr": Plan("usda_esr", "none", "weekly", needs=_CANONICAL + " (FAS ESR API: free key)"),
    "usda_ams": Plan("usda_ams", "none", "nightly", needs=_CANONICAL + " (MyMarketNews API: free key)"),
    "usda_wasde": Plan("usda_wasde", "adapter", "nightly", (_WASDE_CSV,), builder="usda_wasde", max_age_days=45,
                       expect=("wasde_stocks_revision:corn", "wasde_stocks_revision:soybeans",
                               "wasde_stocks_revision:wheat")),
    "fiscal_auctions": Plan("fiscal_auctions", "fetch_convert", "nightly",
                            ("https://www.treasurydirect.gov/TA_WS/securities/announced?format=json&days=200",),
                            convert="treasurydirect", max_age_days=14),   # Fiscal Data lags by weeks: TD same day
    "cpi_vintages": Plan("cpi_vintages", "none", "monthly",
                         needs=_CANONICAL + " (the US rows can come from ALFRED as alfred_cpi does; other "
                                            "countries need their statistics offices' release pages)"),
    # ---- other countries
    "bot_ca": Plan("bot_ca", "adapter", "weekly", builder="bot_ca", max_age_days=200),   # needs pdftotext
    "dane_emm": Plan("dane_emm", "adapter", "monthly", (_DANE_PAGE,), builder="dane_emm", max_age_days=100,
                     expect=("industrial_production:CO",)),
    "gacc_imports": Plan("gacc_imports", "none", "monthly", needs=_CANONICAL + " (GACC's site refuses scripts)"),
    "imf_iip": Plan("imf_iip", "adapter", "weekly", ("https://api.imf.org/external/sdmx/2.1/data/IMF.STA,IIP/",),
                    builder="imf_iip", max_age_days=200, expect=tuple(f"nfa_gdp:{c}" for c in sorted(_IIP_AREAS.values()))),
    # ---- master's L3: central-bank balance sheets
    "snb_bs": Plan("snb_bs", "fetch", "weekly", ("https://data.snb.ch/api/cube/snbbipo/data/csv/en",),
                   max_age_days=95),             # published at the next month's end (period = month start)
    "riksbank_bs": Plan("riksbank_bs", "fetch", "weekly",
                        ("https://www.riksbank.se/globalassets/media/statistik/tillgangar-och-skulder/eng/{year}/"
                         "time-series-weekly-report.xlsx",), max_age_days=21),   # the year's folder: check each January
    # ---- sources in chat 02's executable counts (23 December 2026) whose layouts are not yet verified
    "snb_sight": Plan("snb_sight", "fetch", "weekly", ("https://data.snb.ch/api/cube/snbgwdchfsgw/data/csv/en",),
                      max_age_days=14),
    "buba_10y": Plan("buba_10y", "fetch_convert", "nightly",
                     ("https://api.statistiken.bundesbank.de/rest/data/BBSIS/D.I.ZAR.ZI.EUR.S1311.B.A604.R10XX.R.A.A."
                      "_Z._Z.A?startPeriod={from}",), headers=(("Accept", "application/vnd.sdmx.data+csv;version=1.0.0"),),
                     convert="semicolon", max_age_days=10),
    # the current week only (each file is overwritten weekly, Monday about 07:00 UTC): fetched nightly so no week is
    # missed; the archives' weekly-states folders hold the history
    "cpc_hdd": Plan("cpc_hdd", "fetch", "nightly",
                    ("https://www.cpc.ncep.noaa.gov/products/analysis_monitoring/cdus/degree_days/wsahddy.txt",),
                    max_age_days=14, expect=("hdd_dev",)),
    "cpc_cdd": Plan("cpc_cdd", "fetch", "nightly",
                    ("https://www.cpc.ncep.noaa.gov/products/analysis_monitoring/cdus/degree_days/wsacddy.txt",),
                    max_age_days=14, expect=("cdd_dev",)),
    "nass_cattle_on_feed": Plan("nass_cattle_on_feed", "fetch", "monthly",
                                ("https://quickstats.nass.usda.gov/api/api_GET/?format=CSV&commodity_desc=CATTLE"
                                 "&statisticcat_desc=INVENTORY&year={year}",),
                                needs="a free NASS Quick Stats key (ETHAN_FREE_KEYS.md)"),
    "nass_hogs_pigs": Plan("nass_hogs_pigs", "fetch", "quarterly",
                           ("https://quickstats.nass.usda.gov/api/api_GET/?format=CSV&commodity_desc=HOGS"
                            "&statisticcat_desc=INVENTORY&year={year}",),
                           needs="a free NASS Quick Stats key (ETHAN_FREE_KEYS.md)"),
    "cleveland_nowcast": Plan("cleveland_nowcast", "fetch_convert", "nightly",
                              ("https://www.clevelandfed.org/-/media/files/webcharts/inflationnowcasting/"
                               "nowcast_quarter.json?sc_lang=en",), convert="cleveland", max_age_days=120,
                              expect=("cleveland_nowcast",)),
    "atl_gdpnow": Plan("atl_gdpnow", "fetch_convert", "nightly",
                       ("https://www.atlantafed.org/-/media/Project/Atlanta/FRBA/Documents/research-and-data/data/"
                        "gdpnow/GDPTrackingModelDataAndForecasts.xlsx",), convert="gdpnow", max_age_days=120,
                       expect=("gdpnow",)),
    "nbs_pmi": Plan("nbs_pmi", "adapter", "nightly", builder="nbs_pmi", max_age_days=75,
                    expect=("nbs_pmi",)),
    "nyfed_acm": Plan("nyfed_acm", "fetch_convert", "weekly",
                      ("https://www.newyorkfed.org/medialibrary/media/research/data_indicators/ACMTermPremium.xls",),
                      convert="acm_xls", max_age_days=45, expect=("ACMTP10",)),
    "nyfed_pd": Plan("nyfed_pd", "adapter", "weekly", builder="nyfed_pd", max_age_days=21,
                     expect=("primary_dealer_positions",)),
    "gpr_daily": Plan("gpr_daily", "fetch_convert", "nightly",
                      ("https://www.matteoiacoviello.com/gpr_files/data_gpr_daily_recent.xls",), convert="gpr_xls",
                      max_age_days=10),
    "jp_mof_flows": Plan("jp_mof_flows", "fetch_convert", "weekly", (_MOF + "week.csv",), convert="mof_week",
                         max_age_days=21, expect=("jp_mof_flows",)),
    "jp_mof_release": Plan("jp_mof_release", "adapter", "weekly", (_MOF + "schedule.htm", _MOF + "week.csv"),
                           builder="jp_mof_release"),
    "czso_cpi": Plan("czso_cpi", "fetch_convert", "monthly",
                     ("https://data.csu.gov.cz/api/dotaz/v1/data/vybery/CEN0101HT02?format=CSV",),
                     convert="czso_cpi", max_age_days=75, expect=("cpi_yoy:CZ",)),
    "ksh_cpi": Plan("ksh_cpi", "fetch_convert", "monthly", ("https://www.ksh.hu/stadat_files/ara/en/ara0040.csv",),
                    convert="ksh_cpi", max_age_days=75, expect=("cpi_yoy:HU",)),
    "jp_mof_intervention": Plan("jp_mof_intervention", "manual", "monthly",
                                human="at each month end (and each quarterly release), capture MoF's intervention "
                                      "totals page with its release date"),
    "norges_fx": Plan("norges_fx", "manual", "monthly",
                      human="on the last business day of each month, capture Norges Bank's FX purchase "
                            "announcement for the next month"),
    # nightly: NRCS's report generator is slow and variable (75 s to over 240 s on 23 December 2026: one time-out,
    # then a pass), so a failed night is retried the next; the 21-day window still holds the last three Sundays
    "nrcs_snotel": Plan("nrcs_snotel", "adapter", "nightly", (_SNOTEL,), builder="nrcs_snotel", max_age_days=15,
                        expect=("snowpack",)),
    "china_events": Plan("china_events", "manual", "per_event",
                         human="capture each China reserve cotton auction notice and GACC's annual release calendar "
                               "(published each December)"),
    # ---- events
    "cb_decisions": Plan("cb_decisions", "adapter", "nightly", builder="cb_decisions",
                         human="each December, add the BoC's next-year fixed announcement dates (calendar_adapters."
                               "BOC_FADS, from the BoC's schedule release); after each ECB decision that changes "
                               "net asset purchases, add its row to ECB_PSPP_DECISIONS (purchases ended in 2022)"),
    "bis_policy_rates": Plan("bis_policy_rates", "adapter", "nightly", builder="bis_policy_rates"),
    "treasury_ops": Plan("treasury_ops", "adapter", "nightly", builder="treasury_ops"),
    "us_release_calendar": Plan("us_release_calendar", "adapter", "nightly", builder="us_release_calendar",
                                human="CPI and employment release dates (ust_announcement kinds cpi, employment): "
                                      "each December, enter BLS's next-year schedule, until a free FRED key lets "
                                      "the releases API do it"),
    "dmo_calendars": Plan("dmo_calendars", "adapter", "monthly",
                          ("https://www.dmo.gov.uk/data/ExportReport?reportCode=D1A",),
                          needs=_BUILD + " (dmo_auctions, finanzagentur_auctions, mof_auctions read the files; "
                                         "the quarterly calendars are published ahead)"),
    "commodity_calendar": Plan("commodity_calendar", "reference_table", "per_event",
                               human="after each OPEC (and OPEC+) meeting, add its row to reference/"
                                     "opec_meetings.csv with the press-release URL; WASDE dates as usda_wasde",
                               needs="WASDE dates: " + _BUILD),
    "rule_calendars": Plan("rule_calendars", "rule", "annual",
                           human=_RULE_YEARLY + "; add the year's rows to reference/gold_festivals.csv and "
                                                "sunat_annual_return.csv (SUNAT's resolution, published each "
                                                "December or January)"),
    "cme_margins": Plan("cme_margins", "manual", "per_event",
                        human="after each CME Clearing performance-bond advisory for a mapped root, capture the "
                              "advisory (effective and announcement dates); about 2-6 a month across roots",
                        needs="CME's advisory notices page refuses scripts (Akamai)"),
    "cme_price_limits": Plan("cme_price_limits", "rule", "annual",
                             human="each May and November (CME's semi-annual limit resets), record the new limit "
                                   "per root; calendar_adapters.cme_price_limit_events is a fixed table"),
    "energy_events": Plan("energy_events", "manual", "per_event",
                          human="capture each DoE SPR notice of sale and BSEE storm shut-in report when issued "
                                "(a few a year)"),
    "agency_ratings": Plan("agency_ratings", "manual", "per_event",
                           human="capture each sovereign rating action from the agency's press release the day it is "
                                 "issued (about 2-6 a month across the countries)",
                           needs="licence of the history unchecked (MANUAL_EVENT_SOURCES)"),
    "issuance_events": Plan("issuance_events", "manual", "per_event",
                            human="capture each sovereign eurobond pricing from the issuer's press release (about "
                                  "1-4 a month)"),
    "commodity_policy_events": Plan("commodity_policy_events", "manual", "per_event",
                                    human="apply EVENT_COLLECTION_RULES_DRAFT.md each week: record each qualifying "
                                          "first public statement (Ethan approves the rule first)"),
}


# -- checks and capture ----------------------------------------------------------------------------------------------

def expected_series(src: V.ReleaseSource) -> set:
    """The series names a source must emit: every ``series_map`` name (except wildcard maps) and the plan's
    ``expect`` (for layouts that name their own series, such as ``oecd_revisions``)."""
    plan = FORWARD.get(src.id)
    return {n for c, n in src.series_map if "*" not in c and "*" not in n} | set(plan.expect if plan else ())


def check(sid: str, raw: bytes, asof: date) -> dict:
    """Parse ``raw`` as the source does and refuse it if a mapped series is missing (``ForwardCaptureError``). Returns
    the newest period, the row count and ``stale`` (newest period older than the plan's ``max_age_days``)."""
    plan = FORWARD[sid]
    if sid in V.EVENT_SOURCES:
        try:
            evs = V.parse_events(V.EVENT_SOURCES[sid], raw)
        except V.VintageError as e:
            raise ForwardCaptureError(f"format: {e}") from None
        last = max((e.event_date for e in evs), default=None)
        return {"rows": len(evs), "last_period": last, "stale": False}
    src = V.SOURCES[sid]
    try:
        rows = V.parse_vintage(src, raw)
    except V.VintageError as e:
        raise ForwardCaptureError(f"format: {e}") from None
    if not rows:
        raise ForwardCaptureError("format: no rows")
    missing = sorted(expected_series(src) - {r[0] for r in rows})
    if missing:
        raise ForwardCaptureError(f"missing: {len(missing)} mapped series absent ({', '.join(missing[:5])})")
    last = max(r[1] for r in rows)
    stale = plan.max_age_days is not None and (asof - last).days > plan.max_age_days
    return {"rows": len(rows), "last_period": last, "stale": stale}


def capture(store, sid: str, asof: date, fetch: Callable[[str, tuple], bytes], clock: Callable[[], datetime]) -> dict:
    """Fetch, convert, check and capture one automatic source. Returns {"source", "status", "detail"}: ``status`` is
    ``captured`` (or ``unchanged``: identical bytes), ``stale``, ``failed`` (recorded as ``forward_capture_failed``,
    reason class only) or ``skipped`` (not automatic)."""
    plan = FORWARD[sid]
    if not plan.automatic:
        return {"source": sid, "status": "skipped", "detail": plan.route}
    try:
        if plan.builder is not None:
            raw = BUILDERS[plan.builder](fetch, asof)
        else:
            raw = join_parts([fetch(u, plan.headers) for u in plan.render(asof)])
        seen = clock()
        if plan.convert:
            raw = CONVERTERS[plan.convert](raw, seen.date())
        info = check(sid, raw, asof)
        if sid in V.EVENT_SOURCES:
            it, files = V.capture_event_intent(V.EVENT_SOURCES[sid], raw, seen)
        else:
            it, files = V.capture_vintage_intent(V.SOURCES[sid], raw, seen)
    except Exception as e:                                       # noqa: BLE001  (a source failure is not fatal)
        reason = (str(e).split(":")[0] if isinstance(e, ForwardCaptureError)
                  else "format" if isinstance(e, V.VintageError) else type(e).__name__)
        store.write([ST.Intent("forward_capture_failed", ("forward_capture_failed", sid, asof.isoformat()),
                               {"source": sid, "asof": asof.isoformat(), "reason": reason[:40]})],
                    f"forward capture failed {sid}")
        return {"source": sid, "status": "failed", "detail": reason[:40]}
    res = store.write([it], f"forward capture {sid}", files=files)
    status = "stale" if info["stale"] else ("captured" if res["appended"] else "unchanged")
    return {"source": sid, "status": status, "detail": str(info["last_period"])}


def join_parts(parts: list[bytes]) -> bytes:
    """One file from a plan's several responses: CSV parts with the same header keep the first header only."""
    if len(parts) == 1:
        return parts[0]
    heads = {p.split(b"\n", 1)[0].strip() for p in parts}
    if len(heads) != 1:
        raise V.VintageError("format: the parts of one capture have different headers")
    body = [parts[0].rstrip(b"\n")] + [p.split(b"\n", 1)[1].rstrip(b"\n") for p in parts[1:] if b"\n" in p]
    return b"\n".join(b for b in body if b) + b"\n"


def due(sid: str, asof: date) -> bool:
    """Whether the nightly hook fetches ``sid`` on ``asof``: nightly plans every run, weekly ones on Mondays,
    monthly ones on the first weekday of the month (every Monday as well, so a missed run costs a week at most)."""
    plan = FORWARD[sid]
    if not plan.automatic:
        return False
    if plan.cadence == "nightly":
        return True
    return asof.weekday() == 0 or (plan.cadence == "monthly" and asof.day <= 3 and asof.weekday() < 5)


def human_queue() -> list[tuple]:
    """(source, cadence, what a person does) for every plan that needs a person."""
    return sorted((p.source, p.cadence, p.human) for p in FORWARD.values() if p.human)


# every automatic plan fetched, converted and passed ``check`` against the live source on 22-23 December 2026 (from
# this container, through ``http_fetch``); ice_cot parsed but was stale (newest week 3 November 2026). A new automatic
# plan is added here only after the same live check.
LIVE_CHECKED = frozenset({
    "alfred_cpi", "alfred_gdp", "alfred_sahm", "alfred_unrate", "bis_eer_weights", "bis_policy_rates", "boc_2y",
    "atl_gdpnow", "boe_glc_2y", "bot_ca", "buba_10y", "cb_decisions", "cleveland_nowcast", "cpc_cdd", "cpc_hdd", "dane_emm", "usdm_drought", "usda_wasde", "nbs_pmi", "nrcs_snotel", "nyfed_pd", "fiscal_auctions", "gpr_daily", "snb_sight", "treasury_ops",
    "us_release_calendar",
    "cftc_disagg", "cftc_tff", "cpc_oni", "ecb_yc_2y", "fred_baa10y", "fred_dcoilwtico", "fred_dcpf3m",
    "fred_dexdnus", "fred_dexhkus", "fred_dfii10", "fred_dgs10", "fred_dgs2", "fred_dgs5", "fred_dtb3",
    "fred_dtwexbgs", "fred_ecbassetsw", "fred_empire", "fred_houst", "fred_icsa", "fred_iorb", "fred_jpnassets",
    "fred_mortgage30us", "fred_payems", "fred_philly", "fred_sloos", "fred_sofr", "fred_stlfsi4", "fred_swpt",
    "fred_t10yie", "fred_walcl", "fred_wmtsecl1", "fred_wresbal", "fred_wshosho", "ice_cot", "imf_bop_ca",
    "imf_ctot", "imf_er_q", "imf_iip", *(f"imf_il_reserves_{c}" for c in ("br", "cl", "co", "id", "in", "kr", "mx", "pe", "ph", "th", "tw")),
    "imf_qnea_gdp", "czso_cpi", "jp_mof_flows", "jp_mof_release", "ksh_cpi", "nyfed_acm", "mof_jgb_2y", "mof_jgb_2y_hist", "norges_zc_2y", "oecd_mei_revisions",
    "rba_2y", "rba_2y_hist", "riksbank_2y", "riksbank_bs", "snb_2y", "snb_bs"})
STALE_AT_CHECK = {"ice_cot": "newest week 3 November 2026 on 22 December"}

# chat 02's count rows named by a ref key rather than a source id (its message of 23 December 2026)
REF_KEY_SOURCES = {
    "ust_2y": ("fred_dgs2",), "ust_10y": ("fred_dgs10",), "sofr": ("fred_sofr",), "iorb": ("fred_iorb",),
    "usd_broad": ("fred_dtwexbgs",), "us_cpi": ("alfred_cpi",), "unrate": ("alfred_unrate",), "us_gdp": ("alfred_gdp",),
    "fed_assets": ("fred_walcl",), "cdd_dev": ("cpc_cdd",), "hdd_dev": ("cpc_hdd",), "ust_coupon_sizes": ("fiscal_auctions",),
    "rating_upgrades_ig": ("agency_ratings",), "rating_actions": ("agency_ratings",),
    "export_bans": ("commodity_policy_events",), "mine_disruptions": ("commodity_policy_events",),
    "tariff_events": ("commodity_policy_events",), "lng_train_starts": ("commodity_policy_events",),
    "em_eurobond_dates": ("issuance_events",), "hurricane_landfalls": ("nhc_events",),
    "unscheduled_cb_moves": ("cb_decisions",),
    "y2": ("boc_2y", "boe_glc_2y", "ecb_yc_2y", "mof_jgb_2y", "norges_zc_2y", "rba_2y", "riksbank_2y", "snb_2y"),
}
# rows that read no ops.vintages source: the price panels (Norgate, the iMac's nightly export; H.10 spot through
# marketdata.spot_capture) and a manual key
PANEL_INPUTS = {"norgate_price_only": "Norgate futures panel (licensed; the iMac's nightly export)",
                "gold_silver_ratio": "Norgate futures panel", "wheat_corn_ratio": "Norgate futures panel",
                "rows_to_notice": "Norgate contract calendar (first notice days)",
                "h10_fx_spot": "fx_spot panel from H.10 (marketdata.spot_capture, run on the iMac)",
                "tic_official": "manual capture (TIC releases; CATALOGUE manual_capture)"}


def sources_of(row_key: str) -> tuple:
    """The ops.vintages source ids behind one of chat 02's count rows (empty for a panel input)."""
    if row_key in PANEL_INPUTS:
        return ()
    return REF_KEY_SOURCES.get(row_key, (row_key,))


def automatic_sources() -> tuple:
    """The plans the nightly hook fetches (``--forward-sources auto``)."""
    return tuple(sorted(s for s, p in FORWARD.items() if p.automatic))


UA = "manhattan-forward-capture/1"


# hosts that answer slowly but do answer: NRCS's report generator takes about 75 s for any SNTL-wide query (measured
# 23 December 2026), whatever the date range
SLOW_HOSTS = {"wcc.sc.egov.usda.gov": 240.0}


def http_fetch(url: str, headers: tuple = (), timeout: float | None = None) -> bytes:
    """GET ``url`` (the runner's fetch). No credentials: every automatic plan is keyless. The User-Agent names this
    client; FRED refuses unknown agents, so its plans send Python's own (``_PY_UA``). Neither imitates a browser.
    The timeout is 60 s, or the host's in :data:`SLOW_HOSTS`."""
    import urllib.request
    from urllib.parse import urlsplit
    if not url.startswith("https://"):
        raise ValueError("https only")
    if timeout is None:
        timeout = SLOW_HOSTS.get(urlsplit(url).hostname or "", 60.0)
    req = urllib.request.Request(url, headers={"User-Agent": UA, **dict(headers)})
    with urllib.request.urlopen(req, timeout=timeout) as r:                       # noqa: S310  (https only)
        return r.read()


# -- for chat 01's forward evaluator (master, 23 December 2026) --------------------------------------------------------

def _sources_of_series(name: str) -> set:
    out = {sid for sid, src in V.SOURCES.items() if name in [n for _, n in src.series_map]}
    if not out:
        for sid, src in V.SOURCES.items():
            if not src.series_map and V.layout_emits(name) and any(
                    n == name or (n.endswith("*") and name.startswith(n[:-1]))
                    for n in V.LAYOUT_SERIES.get(src.layout, ())):
                out.add(sid)
    return out


def sources_of_ref(ref: str) -> tuple:
    """The ``ops.vintages`` source ids a served reference reads (``source_catalogue.panel_name``): a series' own
    sources, a derivation's inputs' sources (recursively, through ``requires``), an event's source. A panel reference
    (Norgate / H.10 panel) reads none: ``()``. Raises ``KeyError`` for an unknown or unserved reference, so a member
    can never be enrolled on a source the screen does not serve."""
    from . import source_catalogue as SC
    a = SC.panel_name(ref)
    kind = a.get("kind")
    if kind == "unserved":
        raise KeyError(f"{ref}: unserved ({a.get('reason')})")
    if kind in ("panel", "runner_derived"):
        return ()
    if kind == "event":
        name = a["name"]
        return (name.split(":")[1],) if name.startswith("event:") else ()
    out: set = set(a.get("sources") or ())
    if kind == "derived":
        steps = [d for _, d in a.get("requires", [])] + [a["derivation"]]
        made = {n for n, _ in a.get("requires", [])}
        for d in steps:
            for inp in d.get("inputs", []):
                if inp in made:
                    continue
                srcs = _sources_of_series(inp)
                if not srcs:
                    raise KeyError(f"{ref}: input {inp} has no serving source")
                out |= srcs
            if d.get("event"):
                out.add(d["event"][0])
    if kind == "series" and not out:
        raise KeyError(f"{ref}: a series with no source")
    out |= {V.SOURCES[x].release_calendar for x in out if x in V.SOURCES and V.SOURCES[x].release_calendar}
    return tuple(sorted(out))


def first_seen_by_date(ledger, sources: tuple, dates, events=None) -> dict:
    """For chat 01's ``hte_forward.plan`` (recomputed at completion from the Store, no window): for each date, the
    latest first-seen day among the values of ``sources`` known at that date's close (each series' newest period's
    version in force), with whether any of them is reconstructed (backfilled or late). ``{date: (day | None, bool)}``.
    Same rules as ``vintages.vintages`` (first capture session backfill, chat 04's P1 for rows absent from it)."""
    vs = V.vintages(ledger, {s: V.SOURCES[s] for s in sources}, events)
    by_series: dict = {}
    for (s, p), versions in vs.versions.items():
        by_series.setdefault(s, []).append((p, versions))
    out = {}
    for d in dates:
        day, recon = None, False
        for s, rows in by_series.items():
            best = None
            for p, versions in rows:
                known = [v for v in versions if v[0] <= d]
                if p <= d and known and (best is None or p > best[0]):
                    best = (p, known[-1])
            if best is not None:
                a, _, r = best[1]
                day = a if day is None or a > day else day
                recon = recon or r
        out[d] = (day, recon)
    return out
