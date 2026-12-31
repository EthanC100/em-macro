"""First-seen capture of release-dated (non-daily, per-vintage) series and of event/calendar records.

``manhattan.ops.data`` captures daily sources whose availability is a fixed lag (``daily_lag``), and it refuses
anything else (``validate_capture_source``). This module covers what that refuses: weekly, monthly and irregular
releases whose availability is **per vintage** (``release_dates``), and date lists (auctions, release calendars,
WASDE, OPEC meetings, index inclusions, rating actions...). It follows the same first-seen rules and the same
private ledger (``manhattan.ops.store``). Design: docs/manhattan/hte/REAL_DATA.md section 9.

**First seen, before evaluated.** A capture stores the raw bytes (``raw/<sha256>.bin``) and a record of type
``capture_vintage`` or ``capture_event`` (source, SHA-256, size, rows, coverage, retrieval time, the source
definition) before any value is used. Identical bytes give the same key. Replays read only the ledger.

**Availability of a released value** (the day at whose close it may be used), for source calendar ``cal``:

    release     the vintage's release time: the row's own release date (FRED real-time ``realtime_start``, a
                canonical ``release_date`` column) or the date a captured **release calendar** gives for the period
                (CFTC, EIA), at the source's declared local release time; mapped to a day by the calendar's close
                (released after the close: the next session)
    seen        the retrieval time mapped the same way
    backfill    released before the source's first capture and held by it (the first capture session): available on
                its release day, ``reconstructed``; a row released before that session but first held by a later
                capture is available when that capture saw it (``late``, chat 04's P1), never back-dated
    otherwise   available = max(release, seen); ``late`` and ``reconstructed`` when seen > release + grace

A value can never be released before its period ends (``period_end`` labels) or begins (``period_start``): such a row
refuses the capture. **Revisions.** ``first_seen_only`` sources keep the first value and count later differing
ones (as ``ops.data``). ``versioned`` sources (FRED real-time vintages) add each later vintage as a PIT revision,
available from its own release (never before the value it revises, never before it was seen unless backfilled).

**Events.** An event record says that an event of a type happens (happened) on ``event_date``, with an optional
``announced`` date (when the schedule was public: a release calendar published in advance). Availability is the
announcement day when the source gives one and it precedes monitoring (backfill, reconstructed), else when first
seen. A later capture that moves an event (same ``event_id``, a new date) is a reschedule, known from when it was
seen. ``EventTable.as_of(day)`` answers with what was known at that day's close: no event is known before it was
announced or seen.

Nothing here fetches: the caller passes bytes and a retrieval time, as ``ops.data.capture_intent``. Layouts:

    canonical_vintage   series, period, value, release_date               (any agency, after a thin adapter)
    fred_realtime       realtime_start, realtime_end, date, value         (FRED/ALFRED API observations with
                                                                          real-time periods; one series per file)
    cftc_cot            Report_Date_as_YYYY-MM-DD, CFTC_Contract_Market_Code, <position columns>  (release dates
                                                                          from the ``cftc_release`` calendar)
    ice_cot             Market_and_Exchange_Names, As_of_Date_Form_MM/DD/YYYY, FutOnly_or_Combined, <position
                                                                          columns> (ICE Futures Europe's COT, the
                                                                          CFTC long disaggregated format)
    weekly_table        week_ending, <one column per series>              (EIA-style weekly tables; release dates
                                                                          from a calendar source)
    canonical_event     event_type, event_id, event_date, announced, attributes (JSON)

Column names of the agency layouts are this module's declarations (marked unverified in the source descriptors
until checked against a real file on the runner); a file that does not match refuses the capture.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import re
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from manhattan.availability import validate_source
from manhattan.engine.pit import PitStore

from . import store as ST
from . import timing as TM

LAYOUTS = ("canonical_vintage", "fred_realtime", "cftc_cot", "weekly_table", "wide_table", "nass_quickstats",
           "sdmx_csv", "snb_csv", "oecd_revisions", "cpc_degree_days", "cpc_oni_ascii", "boc_valet_json",
           "riksbank_json", "fiscaldata_auctions", "mof_jgb_csv", "rba_csv", "boe_glc_zip", "rba_xls", "ice_cot",
           "bis_eer_weights", "riksbank_bs_xlsx")
NO_RELEASE_IN_ROW = ("cftc_cot", "ice_cot", "weekly_table", "wide_table", "sdmx_csv", "snb_csv", "cpc_degree_days",
                     "cpc_oni_ascii", "boc_valet_json", "riksbank_json", "mof_jgb_csv", "rba_csv", "boe_glc_zip",
                     "rba_xls", "riksbank_bs_xlsx")
BINARY_LAYOUTS = ("boe_glc_zip", "mof_jgb_csv", "rba_xls", "bis_eer_weights", "riksbank_bs_xlsx")      # not UTF-8 CSV: parsed by their own readers
EVENT_LAYOUTS = ("canonical_event",)
REVISIONS = ("first_seen_only", "versioned")


class VintageError(ValueError):
    pass


ONI_SEASONS = ("DJF", "JFM", "FMA", "MAM", "AMJ", "MJJ", "JJA", "JAS", "ASO", "SON", "OND", "NDJ")
OECD_ISO2 = {"AUS": "AU", "BRA": "BR", "CAN": "CA", "CHE": "CH", "CHL": "CL", "COL": "CO", "CZE": "CZ", "GBR": "GB",
             "HUN": "HU", "JPN": "JP", "KOR": "KR", "MEX": "MX", "NOR": "NO", "NZL": "NZ", "POL": "PL", "SWE": "SE",
             "THA": "TH", "ZAF": "ZA", "USA": "US", "IND": "IN", "IDN": "ID", "TUR": "TR", "EA19": "EA", "EA20": "EA",
             "EA": "EA", "EA18": "EA", "EA17": "EA"}


# series names a layout emits itself (no ``series_map``); "<prefix>:*" stands for one name per area
LAYOUT_SERIES = {"oecd_revisions": ("industrial_production:*", "current_account:*", "gdp_4q:*", "cpi_yoy:*"),
                 "cpc_degree_days": ("hdd_dev", "cdd_dev"), "cpc_oni_ascii": ("oni_index",),
                 "fiscaldata_auctions": ("bill_supply", "ust_coupon_sizes", "ust_refunding_sizes",
                                         "ust_refunding_size_change"),
                 "bis_eer_weights": ("eer_weight:*", "eer_weight_first:*"),
                 "riksbank_bs_xlsx": ("riksbank_assets",)}


def layout_emits(name: str) -> bool:
    """Whether some declared source's layout emits ``name`` (``LAYOUT_SERIES``) or maps a column to it."""
    for src in SOURCES.values():
        if name in [n for _, n in src.series_map]:
            return True
        for pat in LAYOUT_SERIES.get(src.layout, ()):
            if name == pat or (pat.endswith(":*") and name.startswith(pat[:-1])):
                return True
    return False


COUPON_TENORS = ("2-Year", "3-Year", "5-Year", "7-Year", "10-Year", "20-Year", "30-Year")


def _fiscaldata_auctions(raw: bytes) -> list:
    """Treasury auctions from Fiscal Data (``v1/accounting/od/auctions_query``, JSON ``{"data": [...]}`` or a list
    of pages' rows): announcement fields only, each row released on its announcement day.

    - ``bill_supply`` (USD bn), per announcement day a: the offering amounts of the bills (CMBs included) announced
      on a, minus the public-held bills maturing on their issue dates (``est_pub_held_mat_by_type_amt``). Each issue
      date's maturing amount counts once, on the first announcement day that names that issue date in the file, so
      a 4-week and a 13-week auction settling on the same Thursday do not subtract it twice. A CMB-only issue date
      (maturing amount null) subtracts nothing.
    - ``ust_coupon_sizes`` (USD bn), per quarterly refunding day q (the announcement day of a new 10-year note
      auctioned in February, May, August or November): for each nominal coupon tenor (2, 3, 5, 7, 10, 20 and 30
      years; TIPS and FRNs excluded), its latest offering size announced by q times its number of auctions in the
      three months before q. A proxy for "the sizes planned for the coming quarter" (sizes changed only in the
      refunding statement's text enter at the tenor's next announcement)."""
    js = json.loads(raw.decode("utf-8"))
    rows = js["data"] if isinstance(js, dict) else [r for page in js for r in (page["data"] if isinstance(page, dict)
                                                                                 else [page])]
    if rows and not {"security_type", "announcemt_date", "issue_date", "offering_amt"} <= set(rows[0]):
        raise VintageError("not a Fiscal Data auctions_query file")

    def amt(x):
        x = str(x or "").strip()
        return None if x.lower() in ("null", "none") else _num(x)

    out = []
    bills = [r for r in rows if r["security_type"] == "Bill" and amt(r["offering_amt"]) is not None]
    first_ann: dict = {}
    mat: dict = {}
    for r in sorted(bills, key=lambda r: r["announcemt_date"]):
        d = r["issue_date"]
        first_ann.setdefault(d, r["announcemt_date"])
        m = amt(r.get("est_pub_held_mat_by_type_amt"))
        if m is not None:
            mat[d] = max(mat.get(d, 0.0), m)
    offer: dict = {}
    for r in bills:
        offer[r["announcemt_date"]] = offer.get(r["announcemt_date"], 0.0) + amt(r["offering_amt"])
    for a, o in offer.items():
        m = sum(v for d, v in mat.items() if first_ann[d] == a)
        da = date.fromisoformat(a[:10])
        out.append(("bill_supply", da, round((o - m) / 1e9, 6), da))
    cps = [r for r in rows if r["security_type"] in ("Note", "Bond") and r.get("floating_rate", "No") != "Yes"
           and r.get("inflation_index_security", "No") != "Yes"
           and r.get("original_security_term", r.get("security_term")) in COUPON_TENORS
           and amt(r["offering_amt"]) is not None]
    refund = sorted({r["announcemt_date"] for r in cps if r.get("original_security_term") == "10-Year"
                     and r.get("reopening", "No") == "No" and r.get("auction_date")
                     and int(r["auction_date"][5:7]) in (2, 5, 8, 11)})
    for q in refund:
        dq = date.fromisoformat(q[:10])
        lo = _shift_back_months(dq, 3)
        total = 0.0
        for ten in COUPON_TENORS:
            mine = sorted((r for r in cps if r["original_security_term"] == ten and r["announcemt_date"] <= q),
                          key=lambda r: (r["announcemt_date"], r.get("auction_date", "")))
            if not mine:
                continue
            k = sum(1 for r in mine if lo.isoformat() < r.get("auction_date", "") <= dq.isoformat())
            total += amt(mine[-1]["offering_amt"]) * k
        out.append(("ust_coupon_sizes", dq, round(total / 1e9, 6), dq))
    # the refunding auctions themselves (new 3y, 10y, 30y announced on the statement day): their total size, and
    # its change from the previous refunding, exact and known on the statement day
    prev = None
    for q in refund:
        dq = date.fromisoformat(q[:10])
        same = [r for r in cps if r["announcemt_date"] == q and r.get("reopening", "No") == "No"
                and r["original_security_term"] in ("3-Year", "10-Year", "30-Year")]
        if len(same) != 3:
            prev = None
            continue
        tot = sum(amt(r["offering_amt"]) for r in same) / 1e9
        out.append(("ust_refunding_sizes", dq, round(tot, 6), dq))
        if prev is not None:
            out.append(("ust_refunding_size_change", dq, round(tot - prev, 6), dq))
        prev = tot
    return out


def _shift_back_months(d: date, k: int) -> date:
    m = d.year * 12 + d.month - 1 - k
    return date(m // 12, m % 12 + 1, min(d.day, 28))


def _qend(p: date) -> date:
    return date(p.year + (p.month > 9), (p.month + 2) % 12 + 1, 1) - timedelta(days=1)


# master (23 December 2026): cpi_yoy from the OECD revisions database's CPI vintages (MEASURE CP, an index, one edition
# a month), each economy from the month of its first edition (read live 23 December 2026); earlier periods are the
# first edition's history, not first releases, and are not served. Only economies whose CPI still advances in the
# current editions are served here: on 23 December 2026 the 202612 edition ended at 2026-10 (BR, CO) and 2026-11 (KR),
# while CZ, HU, PL stopped at 2025-12, MX at 2026-01 (last advance in 202603), ZA at 2025-01 and CL at 2023-12; those
# and TH (absent) stay on cpi_vintages, as forward capture from here would starve
OECD_CPI_START = {"BR": date(2001, 1, 1), "CO": date(2020, 5, 1), "KR": date(1999, 2, 1), "HU": date(1999, 4, 1),
                  "CZ": date(1999, 3, 1)}
# master's split-source rule: an economy whose OECD CPI vintages froze is served from them up to the freeze (the last
# period below) and from its national statistics office after, only where the splice test passed (CPI_SPLICE in
# source_catalogue: YoY within 0.1pp over every overlap month); the OECD rows after the freeze are not served
OECD_CPI_END = {"HU": date(2025, 12, 1), "CZ": date(2025, 12, 1)}


def _oecd_revisions(rows) -> list:
    """OECD MEI Original Release Data and Revisions (SDMX-CSV, dataflow DSD_STES_REVISIONS@DF_STES_REVISIONS):
    one row per (area, measure, edition, period). Within each edition (a vintage, known at the edition month's end):
    - ``industrial_production:<ISO2>``: PRVM (ACTIVITY BTE) year on year, per cent (same edition, so a base change
      between editions never enters);
    - ``current_account:<ISO2>``: four-quarter sum of CA over four-quarter sum of B1GQ_V, per cent of GDP;
    - ``gdp_4q:<ISO2>``: four-quarter sum of nominal GDP (B1GQ_V), national currency (for central-bank balance
      sheets as a share of GDP);
    - ``cpi_yoy:<ISO2>``: CP (consumer price index) year on year, per cent, monthly, for :data:`OECD_CPI_START`'s
      economies from their first edition's month."""
    if rows and not {"REF_AREA", "MEASURE", "EDITION", "TIME_PERIOD", "OBS_VALUE"} <= set(rows[0]):
        raise VintageError("not an OECD revisions SDMX-CSV")
    by: dict = {}
    for r in rows:
        v = _num(r["OBS_VALUE"])
        area = OECD_ISO2.get(r["REF_AREA"].strip())
        if v is not None and (r.get("UNIT_MULT") or "0").strip() not in ("", "0"):
            v = v * 10.0 ** int(r["UNIT_MULT"])                      # national currency units
        if v is None or area is None:
            continue
        meas, act = r["MEASURE"].strip(), r.get("ACTIVITY", "").strip()
        if meas == "PRVM" and act not in ("BTE", ""):
            continue
        tp, ed = r["TIME_PERIOD"].strip(), r["EDITION"].strip()
        if "-Q" in tp:
            p = date(int(tp[:4]), 3 * int(tp[-1]) - 2, 1)
        else:
            p = date(int(tp[:4]), int(tp[5:7]), 1)
        rel = date(int(ed[:4]) + (ed[4:6] == "12"), int(ed[4:6]) % 12 + 1, 1) - timedelta(days=1)  # edition month end
        by.setdefault((area, meas, ed, rel, r.get("FREQ", "").strip()), {})[p] = v
    out = []
    for (area, meas, ed, rel, freq), ser in by.items():
        per = sorted(ser)
        if meas == "PRVM":
            lag = 4 if freq == "Q" else 12
            for p in per:
                y = date(p.year - 1, p.month, 1)
                if y in ser and ser[y] != 0 and (rel >= (_qend(p) if freq == "Q" else p)):
                    out.append((f"industrial_production:{area}", p, round(100.0 * (ser[p] / ser[y] - 1.0), 6), rel))
        elif meas == "CP" and freq == "M" and area in OECD_CPI_START:
            for p in per:
                y = date(p.year - 1, p.month, 1)
                if (p >= OECD_CPI_START[area] and p <= OECD_CPI_END.get(area, date.max) and y in ser and ser[y] != 0
                        and rel >= p):
                    out.append((f"cpi_yoy:{area}", p, round(100.0 * (ser[p] / ser[y] - 1.0), 6), rel))
        elif meas == "B1GQ_V":
            gdp = ser
            ca = by.get((area, "CA", ed, rel, freq), {})
            for p in per:
                q = [date(p.year - (p.month - 1 - 3 * k < 0), (p.month - 1 - 3 * k) % 12 + 1, 1) for k in range(4)]
                if all(x in gdp for x in q) and rel >= _qend(p):
                    g = sum(gdp[x] for x in q)
                    out.append((f"gdp_4q:{area}", p, g, rel))
                    if all(x in ca for x in q) and g:
                        out.append((f"current_account:{area}", p, round(100.0 * sum(ca[x] for x in q) / g, 6), rel))
    return out


def _cpc_degree_days(raw: bytes) -> list:
    """NOAA CPC weekly degree-day summary (population-weighted state, regional and national averages): the first
    'UNITED STATES' row's week deviation from normal, as ``hdd_dev`` or ``cdd_dev`` for the week ending on the file's
    'LAST DATE OF DATA COLLECTION PERIOD'."""
    import re
    text = raw.decode("latin-1")
    kind = "hdd_dev" if "HEATING DEGREE DAY" in text.upper() else "cdd_dev" if "COOLING DEGREE DAY" in text.upper() \
        else None
    m = re.search(r"LAST DATE OF DATA COLLECTION PERIOD IS\s+([A-Z]{3})\s+(\d{1,2}),\s+(\d{4})", text.upper())
    row = next((ln for ln in text.splitlines() if ln.strip().upper().startswith("UNITED STATES")), None)
    if kind is None or m is None or row is None:
        raise VintageError("not a CPC weekly degree-day summary")
    mon = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"].index(m.group(1)) + 1
    nums = row.split()[2:]
    return [(kind, date(int(m.group(3)), mon, int(m.group(2))), float(nums[1]), None)]


@dataclass(frozen=True)
class ReleaseSource:
    id: str
    agency: str
    layout: str
    frequency: str                  # weekly | monthly | quarterly | annual | irregular | daily
    period_label: str               # period_end | period_start | observation_date
    calendar: str                   # ops.timing calendar: maps release and seen times to days
    release_tz: str
    release_time: time              # local release time of a vintage
    grace_days: int
    revisions: str = "first_seen_only"
    release_calendar: str | None = None     # event source id giving release dates (cftc_cot, weekly_table)
    series_map: tuple = ()          # ((column or raw series id, series name), ...); empty: names as given
    licence: str = "public"
    reference: str = ""
    layout_verified: bool = False   # column names checked against a real file
    date_column: str = "week_ending"    # wide_table: the period column
    release_lag_days: int | None = None  # rows without a release date and no calendar: period + this many days, an
                                         # owner-approved conservative assumption (marked in ``reference``)
    families: tuple = ()            # chat 02 data keys this source serves (batch 1-2 declarations)
    public_from: date | None = None  # the date the source first published: a vintage released before it was never
                                     # public (a model's backcast or an internal archive) and is dropped, never used

    def __post_init__(self):
        if self.layout not in LAYOUTS:
            raise VintageError(f"layout must be one of {LAYOUTS}")
        if self.revisions not in REVISIONS:
            raise VintageError(f"revisions must be one of {REVISIONS}")
        if self.layout in NO_RELEASE_IN_ROW and not self.release_calendar and self.release_lag_days is None:
            raise VintageError(f"{self.id}: layout {self.layout} carries no release date; name a release calendar "
                               "or a declared release lag")
        object.__setattr__(self, "families", tuple(self.families))
        if self.licence not in ("public", "licensed"):
            raise VintageError("licence is public or licensed")
        object.__setattr__(self, "series_map", tuple(tuple(x) for x in self.series_map))
        validate_source(self.publication_contract())

    def publication_contract(self) -> dict:
        return {"name": self.id, "frequency": self.frequency, "period_label": self.period_label,
                "availability": {"kind": "release_dates", "reference": self.reference or self.agency,
                                 "day_mapping": f"release at {self.release_time.isoformat()} {self.release_tz}, "
                                                f"mapped to the {self.calendar} close; seen times likewise"}}

    def definition(self) -> dict:
        d = asdict(self)
        d["release_time"] = self.release_time.isoformat()
        return {"schema_version": 1, "source": d}


@dataclass(frozen=True)
class EventSource:
    id: str
    agency: str
    layout: str
    calendar: str
    event_types: tuple
    licence: str = "public"
    reference: str = ""
    layout_verified: bool = False

    def __post_init__(self):
        if self.layout not in EVENT_LAYOUTS:
            raise VintageError(f"layout must be one of {EVENT_LAYOUTS}")
        object.__setattr__(self, "event_types", tuple(self.event_types))

    def definition(self) -> dict:
        return {"schema_version": 1, "source": asdict(self)}


# -- parsing (pure) -----------------------------------------------------------------------------------------------

def _csv(raw: bytes) -> list[dict]:
    return list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))


def _num(x: str):
    x = (x or "").strip().replace(",", "")
    if x in ("", ".", "NA", "N/A"):
        return None
    v = float(x)
    if v != v or v in (float("inf"), float("-inf")):
        raise VintageError("non-finite value")
    return v


def _name(src: ReleaseSource, raw_id: str) -> str | None:
    if not src.series_map:
        return raw_id
    return dict(src.series_map).get(raw_id)


def _sdmx_period(tp: str) -> date:
    """An SDMX time period's first day: YYYY-MM-DD, YYYY-MM, YYYY, YYYY-Qn (IMF and others), YYYY-Mmm (IMF)."""
    m = re.fullmatch(r"(\d{4})-Q([1-4])", tp)
    if m:
        return date(int(m[1]), 3 * int(m[2]) - 2, 1)
    m = re.fullmatch(r"(\d{4})-M(\d{2})", tp)
    if m:
        return date(int(m[1]), int(m[2]), 1)
    return date.fromisoformat(tp if len(tp) == 10 else (tp + "-01" if len(tp) == 7 else tp + "-01-01"))


def _mof_jgb(src: ReleaseSource, raw: bytes) -> list[tuple]:
    """Japan MoF JGB interest rates (jgbcme_all.csv, jgbcme.csv): a title line, then ``Date,1Y,2Y,...``; dates
    ``YYYY/M/D``; ``-`` is no value; the file is Shift-JIS (cp932). Several blocks (the history and the current month concatenated) are allowed."""
    out, cols = [], None
    for line in raw.decode("cp932").lstrip("\ufeff").splitlines():         # Shift-JIS footnotes (※)
        f = [x.strip() for x in line.split(",")]
        if f and f[0] == "Date":
            cols = f
            continue
        if cols is None or not f or not re.fullmatch(r"\d{4}/\d{1,2}/\d{1,2}", f[0]):
            continue
        y, m, d = map(int, f[0].split("/"))
        for c, v in zip(cols[1:], f[1:]):
            name = _name(src, c)
            if name is None or v in ("-", ""):
                continue
            out.append((name, date(y, m, d), float(v), None))
    if cols is None:
        raise VintageError(f"{src.id}: no 'Date,...' header in the MoF file")
    return out


def _rba_csv(src: ReleaseSource, raw: bytes) -> list[tuple]:
    """RBA statistical table CSV (e.g. F2 daily): metadata rows, a ``Series ID`` row naming the columns, then
    ``DD-Mon-YYYY`` rows."""
    out, ids = [], None
    for f in csv.reader(io.StringIO(raw.decode("utf-8-sig"))):
        if not f:
            continue
        if f[0].strip() == "Series ID":
            ids = [x.strip() for x in f]
            continue
        if ids is None or not re.fullmatch(r"\d{2}-[A-Za-z]{3}-\d{4}", f[0].strip()):
            continue
        p = datetime.strptime(f[0].strip(), "%d-%b-%Y").date()
        for c, v in zip(ids[1:], f[1:]):
            name, val = _name(src, c), _num(v)
            if name is not None and val is not None:
                out.append((name, p, val, None))
    if ids is None:
        raise VintageError(f"{src.id}: no 'Series ID' row in the RBA file")
    return out


def rba_table(src: ReleaseSource, rows, to_date) -> list[tuple]:
    """The rows of an RBA statistical table (any format): a ``Series ID`` or ``Mnemonic`` row names the columns,
    then one row per day; ``to_date`` turns a row's first cell into a date, or None for a non-data row."""
    out, ids = [], None
    for r in rows:
        if not r:
            continue
        if str(r[0]).strip() in ("Series ID", "Mnemonic"):
            ids = [str(x).strip() for x in r]
            continue
        d = to_date(r[0]) if ids is not None else None
        if d is None:
            continue
        for c, v in zip(ids[1:], r[1:]):
            name, val = _name(src, c), _num(str(v)) if v != "" else None
            if name is not None and val is not None:
                out.append((name, d, val, None))
    if ids is None:
        raise VintageError(f"{src.id}: no 'Series ID' or 'Mnemonic' row in the RBA table")
    return out


def _riksbank_bs(raw: bytes) -> list[tuple]:
    """The Riksbank's weekly report time series (``time-series-weekly-report.xlsx``, SEK millions, from 30 September
    1999): the first sheet's header row names ``Total assets``; each later row with a date in the first column gives
    ``riksbank_assets`` on that balance-sheet date. Needs ``openpyxl``, imported only here (master's L3)."""
    try:
        import openpyxl
    except ImportError:
        raise VintageError("riksbank_bs_xlsx needs openpyxl (requirements-manhattan-data.txt)") from None
    try:
        wb = openpyxl.load_workbook(io.BytesIO(raw), read_only=True, data_only=True)
    except Exception as e:                                       # noqa: BLE001  (not a workbook: format change)
        raise VintageError(f"riksbank_bs_xlsx: not a workbook ({type(e).__name__})") from None
    rows = list(wb.worksheets[0].iter_rows(values_only=True))
    col = next(((i, r.index(c)) for i, r in enumerate(rows[:10]) for c in r
                if isinstance(c, str) and c.strip().lower() == "total assets"), None)
    if col is None:
        raise VintageError("riksbank_bs_xlsx: no 'Total assets' header")
    out = []
    for r in rows[col[0] + 1:]:
        d, v = r[0], r[col[1]] if len(r) > col[1] else None
        if isinstance(d, datetime) and isinstance(v, (int, float)):
            out.append(("riksbank_assets", d.date(), float(v), None))
    if not out:
        raise VintageError("riksbank_bs_xlsx: no dated rows")
    return out


def _rba_xls(src: ReleaseSource, raw: bytes) -> list[tuple]:
    """RBA historical table in the old Excel format (e.g. xls-hist/f02dhist.xls, daily 1995-2013): sheet ``Data``,
    a ``Mnemonic`` row, Excel serial dates. Needs ``xlrd`` (the pinned optional ``requirements-manhattan-data.txt``),
    imported only here."""
    try:
        import xlrd
    except ImportError as e:                                  # optional dependency: a clear error, never a guess
        raise VintageError(f"{src.id}: reading .xls needs xlrd: pip install -r requirements-manhattan-data.txt") from e
    book = xlrd.open_workbook(file_contents=raw)
    sheet = book.sheet_by_name("Data") if "Data" in book.sheet_names() else book.sheet_by_index(0)

    def to_date(v):
        return xlrd.xldate_as_datetime(v, book.datemode).date() if isinstance(v, float) else None
    return rba_table(src, (sheet.row_values(i) for i in range(sheet.nrows)), to_date)


def _boe_glc(src: ReleaseSource, raw: bytes) -> list[tuple]:
    """Bank of England yield-curve archive (a zip of ``GLC Nominal daily data*.xlsx``): sheet ``4. spot curve`` (``4. nominal spot curve`` in the older files), a
    ``years:`` row of maturities, then one row per day. ``series_map`` keys are maturities in years ("2")."""
    import zipfile
    try:
        from openpyxl import load_workbook
    except ImportError:
        raise VintageError("boe_glc_zip needs openpyxl (requirements-manhattan-data.txt)") from None
    want = {float(k): v for k, v in src.series_map} if src.series_map else {}
    out, sheets = [], 0
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        for nm in sorted(z.namelist()):
            if not (nm.endswith(".xlsx") and "Nominal" in nm and "daily" in nm):
                continue
            wb = load_workbook(io.BytesIO(z.read(nm)), read_only=True, data_only=True)
            sheet = next((x for x in wb.sheetnames if x.startswith("4.") and x.endswith("spot curve")), None)
            if sheet is None:                       # "4. spot curve" (recent files) or "4. nominal spot curve"
                raise VintageError(f"{src.id}: {nm} has no '4. ... spot curve' sheet")
            sheets += 1
            mats = None
            for row in wb[sheet].iter_rows(values_only=True):
                if row and row[0] == "years:":
                    mats = {i: float(x) for i, x in enumerate(row) if i and isinstance(x, (int, float))}
                    continue
                if mats is None or not row or not isinstance(row[0], datetime):
                    continue
                for i, m in mats.items():
                    name = want.get(m) if want else str(m)
                    v = row[i] if i < len(row) else None
                    if name is not None and isinstance(v, (int, float)) and v == v:
                        out.append((name, row[0].date(), round(float(v), 10), None))
            wb.close()
    if not sheets:
        raise VintageError(f"{src.id}: no 'GLC Nominal daily data' workbook in the archive")
    return out


# COT net positions as a share of open interest (chat 02's cot_disagg and cot_tff definitions): position key -> the
# column stem; long and short are "<stem>_positions_long_all" (or "..._long", as CFTC's public reporting API names
# producer/merchant), open interest "open_interest_all". Columns are matched case-insensitively.
COT_POSITIONS = {"mm": "m_money", "pm": "prod_merc", "lev": "lev_money"}


def _cot_col(r: dict, stem: str, side: str):
    for k in (f"{stem}_positions_{side}_all", f"{stem}_positions_{side}"):
        if k in r:
            return _num(r[k])
    return None


def _cot_nets(src: ReleaseSource, market: str, period: date, r: dict) -> list[tuple]:
    """The mapped (``series_map``: "<market>:<position>" -> name) net positions of one report row:
    (long - short) / open interest; a row without open interest, or a position the row lacks, gives nothing."""
    out = []
    oi = _num(r.get("open_interest_all", ""))
    for pos, stem in COT_POSITIONS.items():
        name = dict(src.series_map).get(f"{market}:{pos}")
        if name is None:
            continue
        lo, sh = _cot_col(r, stem, "long"), _cot_col(r, stem, "short")
        if lo is None or sh is None or not oi:
            continue
        out.append((name, period, (lo - sh) / oi, None))
    return out


# BIS effective-exchange-rate weights (bis.org/statistics/eer/weightsb.xlsx: one sheet per three-year trade period,
# broad indices, in per cent). Publication dates of each vintage, upper bounds from dated public notices: the broad
# indices' launch (BIS Quarterly Review, March 2006: 1993-95 to 1999-2001), the 2008-10 update (notices of late
# 2011), the 2011-13 update (Bank of Japan notice of 20 November 2015) and the 2017-19 update (BIS, 26 January 2023).
# A vintage with no dated notice is taken as published with the next dated one (conservative; it is then never the
# latest); one after the last dated vintage is not used. The current file holds every vintage as revised since, so
# the weights are "as revised, not as issued".
BIS_EER_PUBLISHED = {"1993_1995": date(2006, 3, 31), "1996_1998": date(2006, 3, 31), "1999_2001": date(2006, 3, 31),
                     "2008_2010": date(2011, 12, 17), "2011_2013": date(2015, 11, 20), "2017_2019": date(2023, 1, 26)}
BIS_EER_FIRST = "1999_2001"            # the latest set of the first publication: used before it, flagged (master)
# the partners set (chat 04's H1, master): every H.10 currency area the BIS broad matrix holds, and the US, the euro
# area as XM (its members dropped). Sri Lanka and Venezuela are in H.10 but not in the BIS matrix. Leaving an area
# out (China above all) would inflate the others' weights.
EER_PARTNERS = ("AU", "BR", "CA", "CN", "DK", "XM", "HK", "IN", "JP", "KR", "MY", "MX", "NZ", "NO", "SG", "ZA", "SE",
                "CH", "TW", "TH", "GB", "US")


def bis_eer_rows(sheets: dict) -> list[tuple]:
    """{sheet: rows} of the BIS broad weighting matrices -> (series, period, value, release) rows: for each economy k
    of EER_PARTNERS and partner j != k in it, ``eer_weight:<k>:<j>`` = k's BIS weight on j renormalised over the set
    (shares of 1), dated at the period's first year and released on its publication date; and the first published
    set again as ``eer_weight_first:<k>:<j>``, released at 1 January 1990 (the flagged pre-publication series)."""
    names = sorted(sheets)
    dated = sorted(BIS_EER_PUBLISHED)
    out = []
    for n in names:
        if not re.fullmatch(r"\d{4}_\d{4}", n):
            continue
        later = [BIS_EER_PUBLISHED[m] for m in dated if m >= n]
        if not later:
            continue
        rel = min(later) if n in BIS_EER_PUBLISHED else min(BIS_EER_PUBLISHED[m] for m in dated if m > n)
        rows = list(sheets[n])
        hi = next((i for i, r in enumerate(rows) if r and r[0] and str(r[0]).strip().startswith("In the EER for")),
                  None)
        if hi is None:
            raise VintageError(f"BIS weights {n}: no 'In the EER for' header row")
        cols = {str(c).strip(): j for j, c in enumerate(rows[hi]) if c}
        per = date(int(n[:4]), 1, 1)
        for r in rows[hi + 1:]:
            k = str(r[1]).strip() if len(r) > 1 and r[1] else ""
            if k not in EER_PARTNERS:
                continue
            w = {j: float(r[cols[j]]) for j in EER_PARTNERS if j != k and j in cols
                 and isinstance(r[cols[j]], (int, float))}
            tot = sum(w.values())
            if tot <= 0:
                continue
            for j, v in w.items():
                out.append((f"eer_weight:{k}:{j}", per, v / tot, rel))
                if n == BIS_EER_FIRST:
                    out.append((f"eer_weight_first:{k}:{j}", date(1990, 1, 1), v / tot, date(1990, 1, 1)))
    return out


def parse_vintage(src: ReleaseSource, raw: bytes) -> list[tuple]:
    """(series, period, value, release_date | None) rows. A missing value is no row."""
    rows = [] if src.layout in BINARY_LAYOUTS else _csv(raw)
    out = []
    if src.layout == "bis_eer_weights":
        try:
            import openpyxl
        except ImportError:
            raise VintageError("bis_eer_weights needs openpyxl (requirements-manhattan-data.txt)") from None
        wb = openpyxl.load_workbook(io.BytesIO(raw), read_only=True, data_only=True)
        return bis_eer_rows({ws.title: list(ws.iter_rows(values_only=True)) for ws in wb.worksheets})
    if src.layout == "canonical_vintage":
        need = {"series", "period", "value", "release_date"}
        if rows and not need <= set(rows[0]):
            raise VintageError(f"{src.id}: canonical_vintage needs columns {sorted(need)}")
        for r in rows:
            v = _num(r["value"])
            name = _name(src, r["series"])
            if v is None or name is None:
                continue
            out.append((name, date.fromisoformat(r["period"]), v, date.fromisoformat(r["release_date"])))
    elif src.layout == "fred_realtime":
        need = {"realtime_start", "realtime_end", "date", "value"}
        if rows and not need <= set(rows[0]):
            raise VintageError(f"{src.id}: fred_realtime needs columns {sorted(need)}")
        if len(src.series_map) != 1:
            raise VintageError(f"{src.id}: a fred_realtime file holds one series; map it in series_map")
        name = src.series_map[0][1]
        for r in rows:
            v = _num(r["value"])
            if v is None:
                continue
            out.append((name, date.fromisoformat(r["date"]), v, date.fromisoformat(r["realtime_start"])))
    elif src.layout == "cftc_cot" and src.series_map:
        rows = [{k.strip().lower(): v for k, v in r.items()} for r in rows]
        if rows and not {"report_date_as_yyyy-mm-dd", "cftc_contract_market_code"} <= set(rows[0]) \
                and not {"report_date_as_yyyy_mm_dd", "cftc_contract_market_code"} <= set(rows[0]):
            raise VintageError(f"{src.id}: not a CFTC report layout")
        for r in rows:
            day = r.get("report_date_as_yyyy-mm-dd") or r.get("report_date_as_yyyy_mm_dd")
            out += _cot_nets(src, r["cftc_contract_market_code"].strip(), date.fromisoformat(day.strip()[:10]), r)
    elif src.layout == "ice_cot":
        rows = [{k.strip().lower(): v for k, v in r.items()} for r in rows]
        need = {"market_and_exchange_names", "as_of_date_form_mm/dd/yyyy", "futonly_or_combined"}
        if rows and not need <= set(rows[0]):
            raise VintageError(f"{src.id}: not an ICE COT layout (needs {sorted(need)})")
        hit = False
        for r in rows:
            lab = ice_market(r["market_and_exchange_names"])
            if r["futonly_or_combined"].strip() != "FutOnly" or lab is None:
                continue
            hit = True
            m, d, y = r["as_of_date_form_mm/dd/yyyy"].strip().split("/")
            out += _cot_nets(src, lab, date(int(y), int(m), int(d)), r)
        if rows and not hit:                         # chat 04's D3: never a silent empty capture
            raise VintageError(f"{src.id}: no futures-only row of a mapped market (ICE_COT_MARKETS)")
    elif src.layout == "cftc_cot":
        if rows and not {"Report_Date_as_YYYY-MM-DD", "CFTC_Contract_Market_Code"} <= set(rows[0]):
            raise VintageError(f"{src.id}: not a CFTC report layout")
        for r in rows:
            code = r["CFTC_Contract_Market_Code"].strip()
            p = date.fromisoformat(r["Report_Date_as_YYYY-MM-DD"].strip()[:10])
            for col, val in r.items():
                if col in ("Report_Date_as_YYYY-MM-DD", "CFTC_Contract_Market_Code", "Market_and_Exchange_Names"):
                    continue
                name = _name(src, f"{code}:{col}")
                v = _num(val)
                if name is not None and v is not None:
                    out.append((name, p, v, None))
    elif src.layout in ("weekly_table", "wide_table"):
        dc = "week_ending" if src.layout == "weekly_table" else src.date_column
        if rows and dc not in rows[0]:
            raise VintageError(f"{src.id}: {src.layout} needs a {dc} column")
        for r in rows:
            p = date.fromisoformat(r[dc].strip()[:10])
            for col, val in r.items():
                if col == dc:
                    continue
                name = _name(src, col)
                v = _num(val)
                if name is not None and v is not None:
                    out.append((name, p, v, None))
    elif src.layout == "nass_quickstats":
        # USDA NASS Quick Stats CSV: one row per (statistic, period); ``load_time`` is when NASS loaded the value
        # (taken as its release); the period is ``week_ending`` when present, else the end of the reference period
        need = {"short_desc", "year", "Value", "load_time"}
        if rows and not need <= set(rows[0]):
            raise VintageError(f"{src.id}: nass_quickstats needs columns {sorted(need)}")
        for r in rows:
            name = _name(src, r["short_desc"].strip())
            v = _num(r["Value"])
            if name is None or v is None:
                continue
            p = r.get("week_ending", "").strip()
            p = date.fromisoformat(p[:10]) if p else date(int(r["year"]), 12, 31)
            out.append((name, p, v, date.fromisoformat(r["load_time"].strip()[:10])))
    elif src.layout == "sdmx_csv":
        # SDMX-CSV (Bundesbank, Norges Bank): KEY or SERIES_KEY, TIME_PERIOD, OBS_VALUE (one or many series).
        # Norges Bank labels its headers "TIME_PERIOD:Time Period": keep the id before the colon
        rows = [{(k.split(":")[0] if k else k): v for k, v in r.items()} for r in rows]
        if rows and not {"TIME_PERIOD", "OBS_VALUE"} <= set(rows[0]):
            raise VintageError(f"{src.id}: not an SDMX-CSV layout")
        keycol = next((k for k in ("KEY", "SERIES_KEY") if rows and k in rows[0]), None)
        dims = []
        if keycol is None and rows and "DATAFLOW" in rows[0]:
            # IMF data API (SDMX-CSV 1.0): the series key is the dimension columns between DATAFLOW and TIME_PERIOD
            cols = list(rows[0])
            dims = cols[cols.index("DATAFLOW") + 1: cols.index("TIME_PERIOD")]
        for r in rows:
            key = r[keycol].strip() if keycol else (".".join(r[c].strip() for c in dims) if dims else "value")
            name = _name(src, key)
            v = _num(r["OBS_VALUE"])
            if name is None or v is None:
                continue
            out.append((name, _sdmx_period(r["TIME_PERIOD"].strip()), v, None))
    elif src.layout == "snb_csv":
        # SNB data portal CSV: metadata lines, then a header "Date;D0;Value" (semicolon separated)
        text = raw.decode("utf-8-sig").splitlines()
        start = next((i for i, ln in enumerate(text) if ln.replace('"', "").startswith("Date;")), None)
        if start is None:
            raise VintageError(f"{src.id}: no 'Date;...' header in the SNB file")
        for r in csv.DictReader(text[start:], delimiter=";"):
            dims = [r[k].strip() for k in sorted(k for k in r if k and re.fullmatch(r"D\d+", k)) if r[k]]
            name = _name(src, ":".join(dims) or "value")         # one dimension: "2J"; two: "CHF:2J"
            v = _num(r.get("Value", ""))
            if name is None or v is None:
                continue
            dd = r["Date"].strip()
            out.append((name, date.fromisoformat(dd if len(dd) == 10 else dd + "-01"), v, None))
    elif src.layout == "mof_jgb_csv":
        out += _mof_jgb(src, raw)
    elif src.layout == "rba_csv":
        out += _rba_csv(src, raw)
    elif src.layout == "boe_glc_zip":
        out += _boe_glc(src, raw)
    elif src.layout == "rba_xls":
        out += _rba_xls(src, raw)
    elif src.layout == "riksbank_bs_xlsx":
        out += _riksbank_bs(raw)
    elif src.layout == "oecd_revisions":
        out += _oecd_revisions(rows)
    elif src.layout == "fiscaldata_auctions":
        out += _fiscaldata_auctions(raw)
    elif src.layout == "cpc_degree_days":
        out += _cpc_degree_days(raw)
    elif src.layout == "cpc_oni_ascii":
        for ln in raw.decode("utf-8").splitlines()[1:]:
            f = ln.split()
            if len(f) == 4 and f[0] in ONI_SEASONS:
                m = ONI_SEASONS.index(f[0]) + 1                    # the season's middle month
                out.append(("oni_index", date(int(f[1]), m, 1), float(f[3]), None))
    elif src.layout == "boc_valet_json":
        js = json.loads(raw.decode("utf-8"))
        for o in js.get("observations", []):
            for k, cell in o.items():
                if k == "d" or not isinstance(cell, dict):
                    continue
                name, v = _name(src, k), _num(str(cell.get("v", "")))
                if name is not None and v is not None:
                    out.append((name, date.fromisoformat(o["d"]), v, None))
    elif src.layout == "riksbank_json":
        name = dict(src.series_map).get("*", "value") if src.series_map else "value"
        for o in json.loads(raw.decode("utf-8")):
            v = _num(str(o.get("value", "")))
            if v is not None:
                out.append((name, date.fromisoformat(o["date"]), v, None))
    seen = {}
    for s, p, v, rel in out:
        k = (s, p, rel)
        if k in seen and seen[k] != v:
            raise VintageError(f"{src.id}: conflicting values for one vintage of {s} {p}")
        seen[k] = v
        if rel is not None:
            if src.period_label == "period_end" and rel < p:
                raise VintageError(f"{src.id}: {s} {p} released {rel}, before its period ended")
            if src.period_label in ("period_start", "observation_date") and rel < p:
                raise VintageError(f"{src.id}: {s} {p} released {rel}, before its period")
    return sorted(set(out), key=lambda x: (x[0], x[1], x[3] or date.min))


@dataclass(frozen=True)
class Event:
    event_type: str
    event_id: str
    event_date: date
    announced: date | None
    attributes: tuple               # sorted (key, value) pairs


def parse_events(src: EventSource, raw: bytes) -> list[Event]:
    rows = _csv(raw)
    need = {"event_type", "event_id", "event_date", "announced", "attributes"}
    if rows and not need <= set(rows[0]):
        raise VintageError(f"{src.id}: canonical_event needs columns {sorted(need)}")
    out, ids = [], {}
    for r in rows:
        et = r["event_type"].strip()
        if et not in src.event_types:
            raise VintageError(f"{src.id}: event type {et!r} is not declared")
        ann = date.fromisoformat(r["announced"]) if r["announced"].strip() else None
        ed = date.fromisoformat(r["event_date"])
        attrs = json.loads(r["attributes"] or "{}")
        if not isinstance(attrs, dict):
            raise VintageError("attributes is a JSON object")
        e = Event(et, r["event_id"].strip(), ed, ann, tuple(sorted((str(k), attrs[k]) for k in attrs)))
        if not e.event_id or (e.event_type, e.event_id) in ids and ids[(e.event_type, e.event_id)] != e:
            raise VintageError(f"{src.id}: event ids must be non-empty and unique within a capture")
        ids[(e.event_type, e.event_id)] = e
        out.append(e)
    return sorted(set(out), key=lambda e: (e.event_type, e.event_id))


# -- capture (intent + raw bytes, like ops.data.capture_intent) -----------------------------------------------------

def _check_time(retrieved: datetime) -> None:
    if not isinstance(retrieved, datetime) or retrieved.tzinfo is None or retrieved.utcoffset() is None:
        raise VintageError("capture retrieval time requires an explicit time zone")


def capture_vintage_intent(src: ReleaseSource, raw: bytes, retrieved: datetime) -> tuple[ST.Intent, dict]:
    _check_time(retrieved)
    sha = hashlib.sha256(raw).hexdigest()
    rows = parse_vintage(src, raw)
    periods = sorted(r[1] for r in rows)
    it = ST.Intent("capture_vintage", ("capture_vintage", src.id, sha),
                   {"source": src.id, "sha256": sha, "bytes": len(raw), "rows": len(rows),
                    "first_period": periods[0].isoformat() if periods else None,
                    "last_period": periods[-1].isoformat() if periods else None,
                    "source_definition": src.definition()},
                   source=src.id, retrieved_utc=TM.iso(retrieved))
    return it, {f"raw/{sha}.bin": raw}


def capture_event_intent(src: EventSource, raw: bytes, retrieved: datetime) -> tuple[ST.Intent, dict]:
    _check_time(retrieved)
    sha = hashlib.sha256(raw).hexdigest()
    evs = parse_events(src, raw)
    it = ST.Intent("capture_event", ("capture_event", src.id, sha),
                   {"source": src.id, "sha256": sha, "bytes": len(raw), "rows": len(evs),
                    "source_definition": src.definition()},
                   source=src.id, retrieved_utc=TM.iso(retrieved))
    return it, {f"raw/{sha}.bin": raw}


# -- replay --------------------------------------------------------------------------------------------------------

def _day(cal: TM.Calendar, t: datetime) -> date:
    """The first session at whose close a time is usable: the same session if before its close, else the next."""
    local = t.astimezone(ZoneInfo(cal.tz))
    d = local.date()
    if cal.is_session(d) and local.timetz().replace(tzinfo=None) < cal.close:
        return d
    return cal.next_session(d)


def _replay(ledger, rtype: str, sources: dict):
    """(source, retrieved, raw) for every verified capture of the given sources, in chain order."""
    for rec in ledger.of_type(rtype):
        p = rec["payload"]
        src = sources.get(p["source"])
        if src is None:
            continue
        if tuple(rec["key"]) != (rtype, src.id, p["sha256"]) or rec["provenance"].get("source") != src.id:
            raise ST.StoreError("capture source identities conflict")
        if p.get("source_definition") != ST._canon(src.definition()):
            raise ST.StoreError(f"{src.id}: capture source definition differs from replay configuration")
        raw = ledger.raw_path(p["sha256"]).read_bytes()
        if hashlib.sha256(raw).hexdigest() != p["sha256"] or len(raw) != p["bytes"]:
            raise ST.StoreError("a raw capture does not match its record")
        yield src, TM.parse_time(rec["provenance"]["retrieved_utc"]), raw


@dataclass
class EventTable:
    """Every version of every event, with the day each version became known (the first session at whose close it
    may be used)."""
    versions: dict = field(default_factory=dict)      # (source, type, id) -> [(known_day, Event, reconstructed)]
    captures: int = 0

    def as_of(self, day: date, event_type: str | None = None, source: str | None = None) -> list[Event]:
        out = []
        for (src, et, _), vs in sorted(self.versions.items()):
            if (event_type and et != event_type) or (source and src != source):
                continue
            known = [e for d, e, _ in vs if d <= day]
            if known:
                out.append(known[-1])
        return out

    def known_day(self, source: str, event_type: str, event_id: str) -> date | None:
        vs = self.versions.get((source, event_type, event_id))
        return vs[0][0] if vs else None

    def reconstructed(self, source: str, event_type: str, event_id: str) -> bool:
        return any(r for _, _, r in self.versions.get((source, event_type, event_id), []))

    def release_date(self, source: str, period: date) -> date | None:
        """For a release calendar source: the date of the ``release`` whose ``period`` attribute is ``period`` (the
        latest version: when the value was actually published)."""
        for e in self.as_of(date.max, "release", source):
            if dict(e.attributes).get("period") == period.isoformat():
                return e.event_date
        return None


COUNTRY_BANK = {"US": "fed", "CA": "boc", "GB": "boe", "UK": "boe", "EA": "ecb", "EU": "ecb", "JP": "boj",
                "AU": "rba", "NZ": "rbnz", "CH": "snb", "SE": "riksbank", "NO": "norges"}


def decision_bank(attrs) -> str | None:
    """The bank of a ``policy_rate`` decision: its ``bank`` attribute in lower case, else the bank of its ``country``.
    The capture contract (chat 04's consistency audit Z2) is that a decision carries both ``bank`` (lower case) and
    ``country``; ``cb_policy_rate`` filters on ``country`` and ``unscheduled_cb_moves`` on ``bank``."""
    a = dict(attrs)
    b = a.get("bank")
    if b:
        return str(b).lower()
    return COUNTRY_BANK.get(str(a.get("country", "")).upper())


def _meeting_days(tab: EventTable, bank: str | None, day: date, source: str) -> set:
    """The bank's meeting days known on ``day``: ``meeting`` events of ``source`` with its ``bank``, and for the Fed
    also the FOMC calendar (``us_release_calendar`` / ``fomc``: scheduled meetings known from the published
    schedule, unscheduled ones on their day; Z2)."""
    days = {m.event_date for m in tab.as_of(day, "meeting", source)
            if str(dict(m.attributes).get("bank", "")).lower() == bank}
    if bank == "fed":
        days |= {m.event_date for m in tab.as_of(day, "fomc", "us_release_calendar")}
    return days


# Sources whose publication pauses over the year end: values dated 20 December to 2 January take this lag instead of
# ``release_lag_days`` (chat 04's consistency audit Z5: RBA F2 may skip the Christmas Friday).
YEAR_END_LAG = {"rba_2y": 16, "rba_2y_hist": 16}
# periods (month, day) from .. to (inclusive, may wrap the year end) whose declared fallback lag is longer: a
# publisher that moves and bundles releases around its holidays. jp_mof_flows: MoF publishes a week (ending Saturday)
# on Tokyo's 4th business day after it, and bundles weeks over Golden Week, Silver Week and the year end (week of 13-19
# September 2026 out on 1 October; 20-26 December 2026 and 27 December-2 January out on 7 January 2027, MoF's
# schedule.htm read 23 December 2026). Checked against Japan's holidays 2005-2026: the 4th business day is at most
# 9 days after the week outside these windows and at most 13 inside them.
SEASON_LAG = {"jp_mof_flows": (((4, 19), (5, 9), 21), ((9, 12), (9, 26), 21), ((12, 19), (1, 4), 21))}


# Sources whose publication timing is unknown: a value is known only at the end of its month plus this many sessions
# of the source's calendar (released at the source's time, 18:00 New York). Master's K3 (22 December 2026): no RBA
# source confirms F2's publication frequency for 1995-2013, and that history was revised in 2023.
MONTH_END_SESSIONS = {"rba_2y_hist": 10,
                      # master (item E) set IMF CTOT at one month after the month end + 5 business days; the
                      # forward-capture audit found July 2026 the newest month on 22 December 2026 (August not out
                      # after 4.7 months), so six months + 5 business days (conservative; IMF's cadence unpublished)
                      "imf_ctot": (6, 5),
                      # forward-capture audit (23 December 2026): the SNB portal republishes the cube monthly
                      # (PublishingDate 2026-12-01 14:30 for data to 30 November); 5 sessions, conservative
                      "snb_2y": 5,
                      # master's L2 / chat 04's M1: per-economy IMF reserves lags are set in source_catalogue
                      # master's L3: the SNB's monthly balance sheet, published at the next month's end
                      "snb_bs": (1, 1)}


# Publication outages in which a calendar's fallback lag must not be used (chat 04's F1; master, 22 December 2026):
# the report PERIODS whose release a US federal shutdown delayed. 2018-19: the last report before the lapse came out on
# 21 December 2018 (period 18 December); CFTC resumed on 1 February 2019 with two reports a week (press release
# 7864-19, 29 January 2019), which reaches the period of 26 February 2019 on 5 March, after which the 5 March report
# came out on its normal Friday. 2013 (1-16 October): CFTC press release 6745-13 (23 October 2013) issued the delayed
# reports "on a rolling basis as soon as they are ready", the first (due 4 October, period 1 October) on 25 October, two
# in the week of 28 October and at least two in the week of 4 November, and resumed the normal schedule "by the
# November 8, 2013 release date" (period 5 November). The per-report dates are not published, so the five delayed
# periods (1-29 October) and the 5 November period (which may have been one of the catch-up releases) are refused;
# from 12 November the normal lag holds. The 20-22 January 2018 lapse delayed no report. Such a period is refused
# unless the release calendar holds its actual date.
NO_FALLBACK_WINDOWS = {"cftc_release": ((date(2013, 10, 1), date(2013, 11, 5)),
                                        (date(2018, 12, 25), date(2019, 2, 26)))}


def lag_days(src: ReleaseSource, period: date) -> int:
    """The declared lag of a row without a release date: ``release_lag_days``, :data:`SEASON_LAG` inside a source's
    holiday windows, :data:`YEAR_END_LAG` for a period dated 20 December to 2 January, or, for :data:`MONTH_END_SESSIONS`, the days to the month end plus those
    sessions (whichever is the latest)."""
    if src.id in MONTH_END_SESSIONS:
        rule = MONTH_END_SESSIONS[src.id]
        months, sessions = rule if isinstance(rule, tuple) else (0, rule)
        k = period.year * 12 + period.month - 1 + months + 1            # the month after the (shifted) month end
        nxt = date(k // 12, k % 12 + 1, 1)
        known = TM.calendar(src.calendar).advance(nxt - timedelta(days=1), sessions)
        return max((known - period).days, src.release_lag_days or 0)
    md = (period.month, period.day)
    for a, b, days in SEASON_LAG.get(src.id, ()):
        if (a <= md <= b) if a <= b else (md >= a or md <= b):
            return max(days, src.release_lag_days or 0)
    if src.id in YEAR_END_LAG and ((period.month == 12 and period.day >= 20) or (period.month == 1 and period.day <= 2)):
        return max(YEAR_END_LAG[src.id], src.release_lag_days or 0)
    return src.release_lag_days


def unscheduled_moves(tab: EventTable, source: str = "cb_decisions") -> list[tuple]:
    """Policy-rate decisions not on the bank's meeting calendar as it was known the day before the decision:
    [(bank, decision date, event_id, known_day)]. Calendars come from ``meeting`` events with a ``bank`` attribute
    (and, for the Fed, the FOMC calendar) and decisions from ``policy_rate`` events, both in ``source``; the bank is
    :func:`decision_bank`. A computed flag: no judgement."""
    out = []
    for e in tab.as_of(date.max, "policy_rate", source):
        bank = decision_bank(e.attributes)
        day_before = e.event_date - timedelta(days=1)
        meetings = _meeting_days(tab, bank, day_before, source)
        if e.event_date not in meetings:
            out.append((bank, e.event_date, e.event_id, tab.known_day(source, "policy_rate", e.event_id)))
    return out


def with_unscheduled(tab: EventTable, source: str = "cb_decisions") -> EventTable:
    """A copy of ``tab`` with derived ``unscheduled_cb_moves``/``move`` events: each unscheduled policy-rate decision
    (``unscheduled_moves``) with attributes ``bank`` and ``direction`` (+1 a hike, -1 a cut, 0 unchanged, against
    the bank's previous decision known before it), known from the decision's own known day. Derived, never
    captured: the captured sources keep their pinned definitions."""
    import copy
    out = copy.copy(tab)
    out.versions = dict(tab.versions)
    by_bank: dict = {}
    for e in tab.as_of(date.max, "policy_rate", source):
        by_bank.setdefault(decision_bank(e.attributes), []).append(e)
    flagged = {(b, eid) for b, _, eid, _ in unscheduled_moves(tab, source)}
    for bank, evs in by_bank.items():
        evs.sort(key=lambda e: (e.event_date, e.event_id))
        prev = None
        for e in evs:
            rate = dict(e.attributes).get("rate")
            if (bank, e.event_id) in flagged:
                d = 0 if prev is None or rate is None else (1 if float(rate) > prev else -1 if float(rate) < prev else 0)
                known = tab.known_day(source, "policy_rate", e.event_id)
                ev = Event("move", e.event_id, e.event_date, e.announced,
                           tuple(sorted({"bank": bank, "direction": d}.items())))
                out.versions[("unscheduled_cb_moves", "move", e.event_id)] = [
                    (known, ev, tab.reconstructed(source, "policy_rate", e.event_id))]
            if rate is not None:
                prev = float(rate)
    return out


# Derived event sources (source_catalogue.DERIVED_EVENT_SOURCES) and the function that produces each from the
# captured table. Every serving path builds its event table through serving_events, so a derived source is never
# silently absent (chat 04's C3).
DERIVED_EVENT_PRODUCERS = {"unscheduled_cb_moves": lambda tab: with_unscheduled(tab)}


def serving_events(ledger, sources: dict | None = None) -> EventTable:
    """The event table a serving path reads: :func:`event_table` of the captured sources, then every derived event
    source of :data:`DERIVED_EVENT_PRODUCERS` added (``unscheduled_cb_moves`` from ``cb_decisions``)."""
    tab = event_table(ledger, EVENT_SOURCES if sources is None else sources)
    for produce in DERIVED_EVENT_PRODUCERS.values():
        tab = produce(tab)
    return tab


# chat 04's E1 (master, 23 December 2026): an event whose ``announced`` comes from a RULE (the adapters' "rule"
# attribute "known ...": OPEC one weekday before, the DE floor, "known from the previous release"), or from a
# latest-only effective date (BIS policy rates), is not the source's own published fact. Such an event absent from
# the source's first capture is known at the first capture holding it, never back-dated to its rule date (P1's
# rule for events). ``announced`` back-dates only a published fact, or an event the first capture held
RULE_DATED_SOURCES = frozenset({"bis_policy_rates"})


def rule_dated(source_id: str, e) -> bool:
    """Whether event ``e``'s ``announced`` is a rule's or a latest-only effective date (E1), not a published fact."""
    return source_id in RULE_DATED_SOURCES or str(dict(e.attributes).get("rule", "")).startswith("known")


def event_table(ledger, sources: dict) -> EventTable:
    tab = EventTable()
    first_day: dict = {}
    for src, retrieved, raw in _replay(ledger, "capture_event", sources):
        tab.captures += 1
        cal = TM.calendar(src.calendar)
        seen = _day(cal, retrieved)
        start = first_day.setdefault(src.id, seen)
        for e in parse_events(src, raw):
            vs = tab.versions.setdefault((src.id, e.event_type, e.event_id), [])
            if vs and vs[-1][1] == e:
                continue
            prev = vs[-1][1] if vs else None
            ruled = rule_dated(src.id, e) and seen != start         # E1: a rule date, absent from the first capture
            if vs and e.announced is not None and (prev.announced is None or e.announced > prev.announced):
                # a later version with its own, later announcement (a new decision that changed an attribute;
                # master's H2b): known from that announcement when backfilled, never before the version it replaces
                ann = cal.next_session(e.announced)
                if ruled and ann < start:
                    d, rec = max(seen, ann, vs[-1][0]), True
                else:
                    d, rec = (max(ann, vs[-1][0]), True) if ann < start else (max(seen, ann, vs[-1][0]), False)
            elif vs:                                     # a reschedule or correction: known when seen
                d, rec = max(seen, vs[-1][0]), False
            elif e.announced is not None:
                ann = cal.next_session(e.announced)      # announcement time unknown: usable the session after
                if ruled and ann < start:
                    d, rec = max(seen, ann), True        # E1: known when first held, never at its rule date
                else:
                    d, rec = (ann, True) if ann < start else (max(seen, ann), False)
            else:                                        # no announcement date: known when seen, never earlier
                d, rec = seen, seen > e.event_date
            vs.append((d, e, rec))
    return tab


@dataclass
class Vintages:
    versions: dict           # (series, period) -> [(available_day, value, reconstructed)]
    revisions: int
    late: set
    backfill: set
    monitoring_start: dict
    captures: int
    not_public: int = 0      # vintages dropped because they were released before the source's ``public_from``

    def pit_store(self, store: PitStore | None = None, names=None) -> PitStore:
        """The PIT store; ``store``: add into an existing store (hte.forward_night's merged store), ``names``: only
        these series."""
        st = PitStore() if store is None else store
        by: dict = {}
        for (s, p), vs in self.versions.items():
            if names is not None and s not in names:
                continue
            per_day = {}
            for d, v, _ in vs:
                per_day[d] = v
            for d, v in per_day.items():
                by.setdefault(s, []).append((p, d, v))
        for s, rows in sorted(by.items()):
            rows.sort()
            st.add(s, [r[0] for r in rows], [r[2] for r in rows], available=[r[1] for r in rows],
                   reconstructed=any(k[0] == s for k in self.late | self.backfill))
        return st


def vintages(ledger, sources: dict, events: EventTable | None = None) -> Vintages:
    """Replay release-dated captures. ``events``: the event table holding the release calendars the sources name."""
    versions: dict = {}
    late, back = set(), set()
    start_of: dict = {}
    first_local: dict = {}
    revisions = n = not_public = 0
    for src, retrieved, raw in _replay(ledger, "capture_vintage", sources):
        n += 1
        cal = TM.calendar(src.calendar)
        seen = _day(cal, retrieved)
        start = start_of.setdefault(src.id, seen)
        first_local.setdefault(src.id, retrieved.astimezone(ZoneInfo(cal.tz)).date())
        for s, p, v, rel in parse_vintage(src, raw):
            at = src.release_time
            if rel is None and src.release_calendar is None:
                rel = p + timedelta(days=lag_days(src, p))           # the declared conservative lag
            if rel is None:
                if events is None:
                    raise VintageError(f"{src.id}: release dates come from {src.release_calendar}; pass the events")
                rel = events.release_date(src.release_calendar, p)
                if rel is None and src.release_lag_days is not None:
                    # the calendar does not hold this period: the declared fallback lag, at 18:00 (after the close),
                    # never across a publication outage (chat 04's F1: refused, the calendar must hold those weeks)
                    fb = p + timedelta(days=lag_days(src, p))
                    hit = [w for w in NO_FALLBACK_WINDOWS.get(src.release_calendar, ()) if w[0] <= p <= w[1]]
                    if hit:
                        raise VintageError(f"{src.id}: period {p} is in the publication outage {hit[0][0]} to "
                                           f"{hit[0][1]}; its release date must come from {src.release_calendar}")
                    rel, at = fb, time(18, 0)
                if rel is None:
                    raise VintageError(f"{src.id}: no release date for period {p} in {src.release_calendar}")
            if src.public_from is not None and rel < src.public_from:
                not_public += 1                              # never published as such: not as-published data
                continue
            nominal = _day(cal, datetime.combine(rel, at, tzinfo=ZoneInfo(src.release_tz)))
            k = (s, p)
            vs = versions.setdefault(k, [])
            if vs and vs[-1][1] == v:
                continue
            if vs and src.revisions == "first_seen_only":
                revisions += 1
                continue
            if nominal < start and seen == start:
                # backfill: released before monitoring began and held by the first capture session
                avail = nominal if nominal < first_local[src.id] else max(nominal, seen)
                recon = True
                back.add(k)
            elif nominal < start:
                # chat 04's P1 (master, 23 December 2026): a row ABSENT from the first capture session and released
                # before it is known when a later capture first holds it, never back-dated to its declared release
                avail, recon = max(nominal, seen), True
                late.add(k)
            else:
                avail = max(nominal, seen)
                recon = seen > nominal + timedelta(days=src.grace_days)
                if recon:
                    late.add(k)
            if vs:
                revisions += 1
                avail = max(avail, vs[-1][0])
            vs.append((avail, v, recon))
    return Vintages(versions, revisions, late, back, start_of, n, not_public)


def sahm_realtime(vintage_rows, *, threshold_months: int = 12) -> list:
    """The real-time Sahm rule from as-published unemployment-rate vintages (ALFRED UNRATE), as FRED's SAHMREALTIME
    defines it: for each vintage, the three-month average of the latest three months minus the minimum of the
    three-month averages over the previous 12 months, all computed **within that vintage** (what was published on
    its date, never later revisions).

    ``vintage_rows``: (vintage_date, {period (date): value}) pairs, one per release. Returns
    [(vintage_date, latest period, value)], skipping vintages with fewer than 15 months."""
    out = []
    for vd, series in sorted(vintage_rows, key=lambda x: x[0]):
        per = sorted(series)
        if len(per) < 3 + threshold_months:
            continue
        vals = [series[p] for p in per]
        ma = [sum(vals[i - 2:i + 1]) / 3 for i in range(2, len(vals))]
        out.append((vd, per[-1], round(ma[-1] - min(ma[-1 - threshold_months:-1]), 6)))
    return out


# -- declared sources for batch 1 (chat 02, families README section 3) ----------------------------------------------

ET = "America/New_York"
SOURCES: dict = {}
EVENT_SOURCES: dict = {}


def _reg(x):
    (EVENT_SOURCES if isinstance(x, EventSource) else SOURCES)[x.id] = x
    return x


_reg(EventSource("cftc_release", "CFTC", "canonical_event", "us_fed_fx", ("release",),
                 reference="CFTC Commitments of Traders release schedule (cftc.gov); normally Friday 15:30 ET for "
                           "Tuesday positions, later after federal holidays"))
_reg(EventSource("eia_storage_release", "EIA", "canonical_event", "us_fed_fx", ("release",),
                 reference="EIA Weekly Natural Gas Storage Report schedule (ir.eia.gov/ngs/schedule.html); normally "
                           "Thursday 10:30 ET"))
_reg(EventSource("us_release_calendar", "BLS/BEA/Census/Fed", "canonical_event", "us_fed_fx",
                 ("cpi", "employment", "gdp", "fomc", "retail_sales", "ust_announcement"),
                 reference="agency release calendars (bls.gov/schedule, bea.gov/news/schedule, federalreserve.gov)"))
_reg(EventSource("auctions", "US Treasury / UK DMO / EM debt offices", "canonical_event", "us_fed_fx",
                 ("auction_announced", "auction", "settlement"),
                 reference="TreasuryDirect auction announcements and results; DMO gilt operations calendar"))
_reg(EventSource("commodity_calendar", "USDA / OPEC / EPA", "canonical_event", "us_fed_fx",
                 ("wasde", "crop_progress", "opec_meeting", "rvp_transition"),
                 reference="USDA WASDE and NASS schedules; OPEC press releases; EPA RVP season dates"))
_reg(EventSource("market_calendar", "exchanges / index providers / rating agencies", "canonical_event", "us_fed_fx",
                 ("first_notice", "index_inclusion", "rating_action", "purchase_operation", "pension_date",
                  "festival"),
                 reference="exchange contract calendars; index provider announcements; central bank operation "
                           "schedules; public holiday calendars. Index inclusions and rating actions may be licensed"))
# CFTC contract market codes, checked on CFTC's public reporting API (publicreporting.cftc.gov, datasets 72hh-3qpy and
# gpe5-46if, 22 December 2026): each holds 1,072 weekly reports from 2006-06-13 (NZD 1,069). CFTC reports no ICE
# Futures Europe Brent (06765T is NYMEX's financial Brent last-day contract, a different market) and no SEK or NOK
# futures.
LATE_COT = time(18, 0)
CFTC_DISAGG_CODES = {"067651": "CL", "023651": "NG", "022651": "HO", "111659": "RB", "002602": "ZC", "005602": "ZS",
                     "001602": "ZW", "001612": "KE", "033661": "CT", "080732": "SB", "083731": "KC", "073732": "CC",
                     "057642": "LE", "054642": "HE", "085692": "HG", "084691": "SI", "088691": "GC"}
CFTC_TFF_CODES = {"042601": "TU", "044601": "FV", "043602": "TY", "020601": "US", "099741": "EUR", "097741": "JPY",
                  "096742": "GBP", "092741": "CHF", "090741": "CAD", "232741": "AUD", "112741": "NZD"}
# ICE market names -> the draft root, by pattern (checked on ICE's 2011-2019 files: one spelling, "ICE Brent Crude
# Futures - ICE Futures Europe", futures-only rows); whitespace and case are tolerated, anything else is not matched
ICE_COT_MARKETS = {r"ice\s+brent\s+crude\s+futures\s*-\s*ice\s+futures\s+europe": "B"}


def ice_market(name: str) -> str | None:
    return next((lab for pat, lab in ICE_COT_MARKETS.items() if re.fullmatch(pat, " ".join(name.lower().split()))),
                None)
_reg(ReleaseSource("cftc_tff", "CFTC", "cftc_cot", "weekly", "observation_date", "us_fed_fx", ET, time(15, 30), 7,
                   release_calendar="cftc_release", release_lag_days=7,
                   series_map=tuple((f"{c}:lev", f"cot_tff:{lab}") for c, lab in CFTC_TFF_CODES.items()),
                   reference="CFTC Traders in Financial Futures, futures only (cftc.gov historical compressed files, "
                             "or the public reporting API gpe5-46if): leveraged-fund net position / open interest"))
_reg(ReleaseSource("cftc_disagg", "CFTC", "cftc_cot", "weekly", "observation_date", "us_fed_fx", ET, time(15, 30), 7,
                   release_calendar="cftc_release", release_lag_days=7,
                   series_map=tuple((f"{c}:{pos}", f"cot_disagg:{pos}:{lab}") for c, lab in CFTC_DISAGG_CODES.items()
                                    for pos in ("mm", "pm")),
                   reference="CFTC Disaggregated Commitments of Traders, futures only (or the public reporting API "
                             "72hh-3qpy): managed-money (mm) and producer/merchant (pm) net position / open interest. "
                             "Known at the release in the cftc_release calendar (normally Friday 15:30 ET); a week "
                             "the calendar does not hold is known 7 days after the Tuesday, 18:00 New York (master, D1)"))
_reg(ReleaseSource("ice_cot", "ICE Futures Europe", "ice_cot", "weekly", "observation_date", "us_fed_fx", ET, LATE_COT,
                   7, release_lag_days=7,
                   series_map=tuple((f"{lab}:{pos}", f"cot_disagg:{pos}:{lab}") for lab in ICE_COT_MARKETS.values()
                                    for pos in ("mm", "pm")),
                   reference="ice.com/publicdocs/futures/COTHist<year>.csv (free, from 2011; CFTC long disaggregated "
                             "format, futures-only rows): ICE Brent managed-money and producer/merchant net position / "
                             "open interest. Tuesday positions published on the Friday, 18:30 London, 'subject to "
                             "change due to public holidays' (ICE's CoT notes): declared known the next Tuesday (7 "
                             "days), 18:00 New York, past Easter and Friday-Christmas double holidays (chat 04's D1)"))
_reg(ReleaseSource("bis_eer_weights", "BIS", "bis_eer_weights", "annual", "period_start", "us_fed_fx", ET, LATE_COT,
                   7, release_lag_days=0,
                   reference="bis.org/statistics/eer/weightsb.xlsx (free): broad EER weighting matrices per three-year "
                             "trade period, renormalised over chat 02's partners set (EER_PARTNERS) for "
                             "h10_logfx:partners. Each vintage is known from its publication (BIS_EER_PUBLISHED); "
                             "before March 2006 the first published set is served as eer_weight_first (flagged). "
                             "Weights as revised, not as issued"))
_reg(ReleaseSource("eia_storage", "EIA", "weekly_table", "weekly", "period_end", "us_fed_fx", ET, time(10, 30), 7,
                   release_calendar="eia_storage_release",
                   reference="EIA Weekly Natural Gas Storage Report (Lower 48 working gas, Bcf)"))
_reg(ReleaseSource("alfred_cpi", "BLS via FRED/ALFRED", "fred_realtime", "monthly", "period_start", "us_fed_fx", ET,
                   time(8, 30), 7, revisions="versioned", series_map=(("CPIAUCSL", "us_cpi"),),
                   reference="FRED API series/observations with realtime_start/realtime_end (ALFRED vintages)"))


# -- synthetic agency-layout fixtures (tests only; no number describes anything) ------------------------------------

def _frac(*parts) -> float:
    return int.from_bytes(hashlib.sha256(json.dumps(list(map(str, parts))).encode()).digest()[:8], "big") / 2 ** 64


def synthetic_cot(periods, codes=("099741", "043602"), cols=("Lev_Money_Positions_Long_All",
                                                               "Lev_Money_Positions_Short_All")) -> bytes:
    """A synthetic CFTC report (historical-file layout): open interest 200,000 + positions below 100,000."""
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["Market_and_Exchange_Names", "Report_Date_as_YYYY-MM-DD", "CFTC_Contract_Market_Code",
                "Open_Interest_All", *cols])
    for p in periods:
        for c in codes:
            w.writerow([f"SYNTHETIC {c}", p.isoformat(), c, 200000 + int(1e4 * _frac("cot", c, "oi", p)),
                        *[int(1e5 * _frac("cot", c, col, p)) for col in cols]])
    return buf.getvalue().encode()


def synthetic_weekly(periods, cols=("lower48_bcf",), revise=None) -> bytes:
    revise = revise or {}
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["week_ending", *cols])
    for p in periods:
        w.writerow([p.isoformat(), *[revise.get((c, p), round(3000 * _frac("eia", c, p), 1)) for c in cols]])
    return buf.getvalue().encode()


def synthetic_realtime(vintages_: dict) -> bytes:
    """``vintages_``: {(period, realtime_start): value}."""
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["realtime_start", "realtime_end", "date", "value"])
    for (p, rs), v in sorted(vintages_.items()):
        w.writerow([rs.isoformat(), "9999-12-31", p.isoformat(), v])
    return buf.getvalue().encode()


def synthetic_events(events) -> bytes:
    """``events``: iterable of (event_type, event_id, event_date, announced | None, attributes dict)."""
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["event_type", "event_id", "event_date", "announced", "attributes"])
    for et, eid, ed, ann, attrs in events:
        w.writerow([et, eid, ed.isoformat(), ann.isoformat() if ann else "", json.dumps(attrs, sort_keys=True)])
    return buf.getvalue().encode()


_ISO = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def vintage_snapshots(rows) -> list:
    """Whole-series snapshots as published on each release date, from real-time rows (period, value, realtime_start)
    such as ALFRED's: on release date d a period's value is the row with the latest realtime_start <= d. Returns
    [(d, {period: value})] for every distinct realtime_start, the input ``sahm_realtime`` takes."""
    rows = sorted(rows, key=lambda r: (r[2], r[0]))
    out, cur = [], {}
    for d in sorted({r[2] for r in rows}):
        for p, v, rs in rows:
            if rs == d:
                cur[p] = v
        out.append((d, dict(cur)))
    return out
