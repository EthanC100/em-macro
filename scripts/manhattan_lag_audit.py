#!/usr/bin/env python3
"""Lag audit: every served source whose availability comes from a DECLARED lag (no release date in its rows) is
fetched live and its declared lag is checked against what the source shows (master, 23 December 2026; the live
catches of snb_2y, imf_ctot and the IMF reserves are why).

    python scripts/manhattan_lag_audit.py [--sources a,b] [--json OUT] [--md OUT]

For each source (and each series it serves):
- the fetch time, the newest period the live file holds, and the source's own publication timestamp where it states
  one (the SNB portal's ``PublishingDate``);
- **look-ahead check:** the first period NOT yet in the file must not be declared known on or before the fetch day
  (``vintages.lag_days``). A failure means the declared lag lets a value be read before the source published it;
- **publication check:** where the file states when it was published, the newest period must not be declared known
  before that day.

Sources whose rows carry their own release dates (FRED via first sighting, canonical files, OECD editions) and event
sources are listed as not applicable. Nothing is written to the repository unless ``--md``/``--json`` say so; the
fetch is ``forward_capture.http_fetch`` (keyless, HTTPS only).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from manhattan.ops import forward_capture as FC  # noqa: E402
from manhattan.ops import vintages as V  # noqa: E402

STEP = {"daily": timedelta(days=1), "weekly": timedelta(days=7)}
# a flag that is not a look-ahead, with the reason (LAG_AUDIT.md section 2); the check still runs and prints it
REVIEWED = {
    "mof_jgb_2y_hist": "the history file is refreshed monthly; the current month of y2:JP comes from mof_jgb_2y "
                       "(next-day, checked ok)",
    "rba_2y_hist": "the 1995-2013 archive (static); y2:AU from 2013 comes from rba_2y (checked ok)",
    "ice_cot": "the yearly CSV is a compilation ICE refreshes irregularly; the weekly report itself is published each "
               "Friday (ice.com report 122), which the 7-day lag dates; forward capture of the weekly page is a gap",
}


def next_period(p: date, freq: str) -> date:
    if freq in STEP:
        return p + STEP[freq]
    months = {"monthly": 1, "quarterly": 3, "annual": 12}.get(freq)
    if months is None:
        raise ValueError(freq)
    k = p.year * 12 + p.month - 1 + months
    return date(k // 12, k % 12 + 1, min(p.day, 28) if freq == "annual" else 1)


def declared(src) -> bool:
    """Whether the source's availability comes from a declared lag (not per-row release dates)."""
    if src.layout not in V.NO_RELEASE_IN_ROW:             # rows carry their release (BIS weights: publication dates)
        return False
    # a release calendar with a fallback lag (CFTC, ICE): the fallback is what serves a week the calendar lacks
    return src.release_calendar is None or src.release_lag_days is not None


def published_at(raw: bytes) -> date | None:
    m = re.search(rb'"PublishingDate";"(\d{4}-\d{2}-\d{2})', raw[:400])
    return date.fromisoformat(m.group(1).decode()) if m else None


def audit_source(sid: str, fetch=FC.http_fetch, now: datetime | None = None) -> list[dict]:
    plan, src = FC.FORWARD[sid], V.SOURCES[sid]
    now = now or datetime.now(timezone.utc)
    today = now.date()
    if plan.builder is not None:
        raw = FC.BUILDERS[plan.builder](fetch, today)
    else:
        raw = FC.join_parts([fetch(u, plan.headers) for u in plan.render(today)])
    pub = published_at(raw)
    if plan.convert:
        raw = FC.CONVERTERS[plan.convert](raw, today)
    newest: dict = {}
    for s, p, _, _ in V.parse_vintage(src, raw):
        newest[s] = max(newest.get(s, p), p)
    out = []
    for s, p in sorted(newest.items()):
        nxt = next_period(p, src.frequency)
        known_next = nxt + timedelta(days=V.lag_days(src, nxt))
        known_newest = p + timedelta(days=V.lag_days(src, p))
        if sid in REVIEWED:
            pass
        row = {"source": sid, "series": s, "frequency": src.frequency, "fetched_utc": now.isoformat(timespec="minutes"),
               "newest_period": p.isoformat(), "published": pub.isoformat() if pub else None,
               "first_unpublished": nxt.isoformat(), "declared_known_first_unpublished": known_next.isoformat(),
               "declared_known_newest": known_newest.isoformat()}
        problems = []
        if known_next < today:
            problems.append("look-ahead: the first unpublished period is declared known before the fetch day")
        elif known_next == today:
            problems.append("same day: declared known on the fetch day (check the release time)")
        if pub is not None and known_newest < pub:
            problems.append("look-ahead: the newest period is declared known before its stated publication")
        if problems and sid in REVIEWED:
            problems = [f"reviewed: {REVIEWED[sid]}"]
        row["status"] = "; ".join(problems) or "ok"
        out.append(row)
    return out


def candidates() -> list[str]:
    return sorted(s for s, p in FC.FORWARD.items() if p.automatic and s in V.SOURCES and declared(V.SOURCES[s]))


def not_applicable() -> list[str]:
    return sorted(s for s, p in FC.FORWARD.items() if s in V.SOURCES and s not in candidates())


def render_md(rows: list[dict]) -> str:
    head = ("| source | series | freq | newest period | published | first unpublished | declared known | status |\n"
            "|---|---|---|---|---|---|---|---|\n")
    return head + "".join(
        f"| `{r['source']}` | {r['series']} | {r['frequency']} | {r['newest_period']} | {r['published'] or ''} | "
        f"{r['first_unpublished']} | {r['declared_known_first_unpublished']} | {r['status']} |\n" for r in rows)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sources")
    ap.add_argument("--json")
    ap.add_argument("--md")
    a = ap.parse_args(argv)
    sids = a.sources.split(",") if a.sources else candidates()
    rows, failed = [], []
    for sid in sids:
        try:
            rows += audit_source(sid)
        except Exception as e:                                    # noqa: BLE001  (reported, never fatal)
            failed.append({"source": sid, "error": type(e).__name__})
    bad = [r for r in rows if r["status"].startswith("look-ahead")]
    if a.json:
        Path(a.json).write_text(json.dumps({"rows": rows, "fetch_failed": failed}, indent=1))
    if a.md:
        Path(a.md).write_text(render_md(rows))
    print(f"{len(rows)} series in {len(set(r['source'] for r in rows))} sources; look-ahead {len(bad)}; "
          f"fetch failed {len(failed)}")
    for r in bad:
        print("LOOK-AHEAD", r["source"], r["series"], r["status"])
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
