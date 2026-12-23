"""Thailand's current account as first released: the Bank of Thailand's monthly report tables (master's L1, 23 December
2026, after chat 04's BLOCKER_LEDGER review), served as true vintages from 2006 for ``current_account:TH``.

**Source.** Each quarter-end "Economic and Monetary Conditions" release has a table PDF
(``macro-<Buddhist year>-<MM>-table_m.pdf``) whose columns are the latest months, the reference month last (8 or 9
columns to 2009, 6 after). Release dates: ``docs/manhattan/hte/reference/bot_monthly_releases.csv``, one row per
quarter-end release from 2006-03 to 2019-12. Where the press release prints its date, that date is used. Otherwise the
date is the last weekday of the following month + 7 days. Either way it is never earlier than the last weekday of the
following month: the only printed date before that rule (June 2006) is not trusted.

**Parse (pdftotext -layout).** The Thai labels extract garbled before 2010, so rows are located by structure. The
parser finds the exports row (thousands with commas), the imports row two rows below and the trade-balance row two
rows below that. It requires exports - imports = trade balance (within 2m) in every column. The current account is the
next numeric row. Months are assigned backwards from the reference month.

**Vintages.** Each release gives every quarter it fully covers: its three months summed, in US dollars, released on
the release date. A later release that covers the quarter again adds a version (``versioned``).

**Guard (master's L1).** Fails closed with ``VintageError``:
- (a) the identity in every release;
- (b) each release against the next on their common months, within the single-step revision distribution measured
  on the archive (at most 1,069m a month); larger steps are flagged, not refused;
- (c) the last archived release (December 2019) against BOT's current series (IMF BOP, BOT's own data), its quarters
  within the same 1,069m a month.
"""
from __future__ import annotations

import csv
import io
import re
import subprocess
from datetime import date, timedelta
from pathlib import Path

from . import vintages as V

RELEASES_CSV = Path(__file__).resolve().parents[2] / "docs" / "manhattan" / "hte" / "reference" / \
    "bot_monthly_releases.csv"
SERIES = "ca_usd:TH"
STEP_MAX = 1069.0              # largest release-to-release revision in the 2006-2019 archive, million USD a month
_NUM = re.compile(r"^\(?-?[\d,]+(\.\d+)?\)?$|^n\.a\.$")


def pdf_text(raw: bytes) -> str:
    """``pdftotext -layout`` of a table PDF (poppler-utils on the capture host)."""
    r = subprocess.run(["pdftotext", "-layout", "-", "-"], input=raw, capture_output=True, check=True)
    return r.stdout.decode("utf-8", "replace")


def _rows(text: str) -> list[list[str]]:
    out = []
    for ln in text.splitlines():
        tail = []
        for t in reversed(ln.split()):
            if not _NUM.match(t):
                break
            tail.append(t)
        if len(tail) >= 3:
            out.append(tail[::-1])
    return out


def _val(t: str):
    return None if t == "n.a." else float(t.strip("()").replace(",", ""))


def table_months(text: str, reference: date) -> dict:
    """{month start: current account, million USD} of one release's table; ``VintageError`` if the
    exports / imports / trade-balance block is not found or its identity fails."""
    rows = _rows(text)
    for i in range(len(rows) - 5):
        a, b, c, d, e, f = rows[i:i + 6]
        n = len(a)
        if not all(len(x) == n for x in (b, c, d, e, f)) or not all("," in t for t in a):
            continue
        ex, im, tb = ([_val(t) for t in x] for x in (a, c, e))
        if None in ex + im + tb or min(ex) <= 1000:
            continue
        if all(abs(x - y - z) <= 2 for x, y, z in zip(ex, im, tb)):
            out = {}
            for k, t in enumerate(f):
                mm = reference.year * 12 + reference.month - 1 - (n - 1 - k)
                v = _val(t)
                if v is not None:
                    out[date(mm // 12, mm % 12 + 1, 1)] = v
            if reference not in out:
                raise V.VintageError(f"BOT {reference:%Y-%m}: no current account for the reference month")
            return out
    raise V.VintageError(f"BOT {reference:%Y-%m}: no exports - imports = trade balance block")


def _last_weekday(y: int, m: int) -> date:
    d = date(y + m // 12, m % 12 + 1, 1) - timedelta(days=1)
    while d.weekday() >= 5:
        d -= timedelta(days=1)
    return d


def releases() -> list[dict]:
    """The release table with each release date bounded below by the last weekday of the following month."""
    out = []
    for r in csv.DictReader(RELEASES_CSV.open()):
        ref = date.fromisoformat(r["reference_month"] + "-01")
        floor = _last_weekday(ref.year, ref.month + 1)
        rel = max(date.fromisoformat(r["release_date"]), floor)
        out.append({"reference_month": ref, "release": rel, "date_source": r["date_source"],
                    "table_url": r["table_url"], "has_table": "404" not in r["notes"]})
    return out


def quarter_rows(months: dict, release: date) -> list[tuple]:
    """Canonical rows (series, quarter start, USD, release) for every quarter the release covers fully."""
    out = []
    for q in sorted({date(p.year, 3 * ((p.month - 1) // 3) + 1, 1) for p in months}):
        ms = [date(q.year, q.month + k, 1) for k in range(3)]
        if all(m in months for m in ms) and release > ms[-1]:
            out.append((SERIES, q, round(sum(months[m] for m in ms) * 1e6, 1), release))
    return out


def guard(by_release: dict, current_quarterly: dict) -> list[tuple]:
    """Master's L1 guard over {release month start: {month: value}} (each already passed the identity, (a)).
    Returns the flagged (b) steps [(month, release, next release, step)]; raises ``VintageError`` when (c) fails:
    a quarter of the last release differs from ``current_quarterly`` ({quarter start: USD}) by more than
    ``STEP_MAX`` a month."""
    rels = sorted(by_release)
    flags = []
    for a, b in zip(rels, rels[1:]):
        for m in sorted(set(by_release[a]) & set(by_release[b])):
            step = abs(by_release[b][m] - by_release[a][m])
            if step > STEP_MAX:
                flags.append((m, a, b, step))
    last = by_release[rels[-1]]
    checked = 0
    for _, q, usd, _ in quarter_rows(last, date.max):
        if q in current_quarterly:
            checked += 1
            gap = abs(usd - current_quarterly[q]) / 3e6
            if gap > STEP_MAX:
                raise V.VintageError(f"BOT guard (c): {q:%Y-%m} differs from the current series by {gap:.0f}m a month")
    if not checked:
        raise V.VintageError("BOT guard (c): no quarter of the last release in the current series")
    return flags


def capture_file(fetch, current_quarterly: dict, rows=None, text=pdf_text, log=None) -> tuple[bytes, list]:
    """The capture driver: every release with a table, parsed, guarded and written as one ``canonical_vintage`` file
    for source ``bot_ca``. ``fetch(url) -> bytes``; a release without a table is skipped and logged. Returns
    (bytes, flags)."""
    log = log or (lambda msg: None)
    by_release, rel_of = {}, {}
    for r in (releases() if rows is None else rows):
        if not r["has_table"]:
            log(f"bot_ca: skipped {r['reference_month']:%Y-%m}: no table")
            continue
        by_release[r["reference_month"]] = table_months(text(fetch(r["table_url"])), r["reference_month"])
        rel_of[r["reference_month"]] = r["release"]
    flags = guard(by_release, current_quarterly)
    out = []
    for ref in sorted(by_release):
        out += quarter_rows(by_release[ref], rel_of[ref])
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["series", "period", "value", "release_date"])
    for s, p, v, rel in out:
        w.writerow([s, p.isoformat(), repr(v), rel.isoformat()])
    return buf.getvalue().encode(), flags


_TH_MONTHS = {"มกราคม": 1, "กุมภาพันธ์": 2, "มีนาคม": 3, "เมษายน": 4, "พฤษภาคม": 5, "มิถุนายน": 6, "กรกฎาคม": 7,
              "สิงหาคม": 8, "กันยายน": 9, "ตุลาคม": 10, "พฤศจิกายน": 11, "ธันวาคม": 12}
_TH_DATE = re.compile(r"(\d{1,2})\s+(" + "|".join(_TH_MONTHS) + r")\s+(25\d\d)")


def printed_release_date(press_text: str, reference: date) -> date | None:
    """The latest Thai date (Buddhist year) printed in a press release after its reference month, or None."""
    found = [date(int(y) - 543, _TH_MONTHS[m], int(d)) for d, m, y in _TH_DATE.findall(press_text)]
    after = [d for d in found if d > reference]
    return max(after) if after else None


def forward_rows(fetch, asof: date, text=pdf_text) -> list[tuple]:
    """The newest quarter-end release published by ``asof`` (its printed date, never before the last weekday of the
    following month; skipped until then): canonical rows of the quarters it covers."""
    m = asof.month - 1 - (asof.month - 1) % 3                    # the last quarter end before this quarter
    ref = date(asof.year, m, 1) if m else date(asof.year - 1, 12, 1)
    floor = _last_weekday(ref.year, ref.month + 1)
    if asof < floor:                                             # not out yet: the quarter before
        k = ref.year * 12 + ref.month - 1 - 3
        ref = date(k // 12, k % 12 + 1, 1)
        floor = _last_weekday(ref.year, ref.month + 1)
    base = ("https://www.bot.or.th/content/dam/bot/documents/th/thai-economy/state-of-thai-economy/monthly-report/"
            f"macro-{ref.year + 543}-{ref.month:02d}")
    months = table_months(text(fetch(base + "-table_m.pdf")), ref)
    printed = printed_release_date(text(fetch(base + "-press.pdf")), ref)
    release = max(printed or floor + timedelta(days=7), floor)
    if release > asof:
        release = asof                                           # seen now; the first-seen rule dates it no earlier
    return quarter_rows(months, release)
