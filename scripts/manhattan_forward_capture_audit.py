#!/usr/bin/env python3
"""The forward-capture audit table (docs/manhattan/hte/FORWARD_CAPTURE_AUDIT.md), from ``ops.forward_capture`` and
chat 02's per-source executable counts (read-only: nothing is fetched).

    python scripts/manhattan_forward_capture_audit.py [counts.csv] [--gaps]

One row per ops.vintages source: the screened executables that read it (chat 02's count; an executable reading
several sources counts under each), its forward route and state, and what is missing or what a person does. Sorted by
executables. ``--gaps`` keeps the sources that are not automatic.
"""
from __future__ import annotations

import argparse
import collections
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from manhattan.ops import forward_capture as FC  # noqa: E402


def state(sid: str) -> str:
    p = FC.FORWARD[sid]
    if p.automatic:
        return "automatic, **stale at check**" if sid in FC.STALE_AT_CHECK else "automatic (live-checked)"
    if p.route in ("manual", "rule", "reference_table"):
        return f"a person ({p.cadence.replace('_', ' ')})" + ("; **blocked**" if p.needs else "")
    return "**gap**"


def table(counts: Path, gaps: bool = False) -> list[tuple]:
    exe, panel = collections.Counter(), collections.Counter()
    for r in csv.DictReader(open(counts)):
        srcs = FC.sources_of(r["source"])
        if not srcs:
            panel[r["source"]] += int(r["executables"])
        for s in set(srcs):
            exe[s] += int(r["executables"])
    rows = []
    for sid, n in exe.items():
        p = FC.FORWARD[sid]
        if gaps and p.automatic:
            continue
        rows.append((n, sid, p.route, state(sid), FC.STALE_AT_CHECK.get(sid, "") or p.needs or "", p.human))
    rows.sort(key=lambda r: (-r[0], r[1]))
    return rows, panel


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("counts", nargs="?", default=str(ROOT / "tests" / "data" / "chat02_source_counts_1cdda9bc.csv"))
    ap.add_argument("--gaps", action="store_true")
    a = ap.parse_args(argv)
    rows, _ = table(Path(a.counts), a.gaps)
    print("| executables | source | route | forward state | missing | what a person does |")
    print("|---:|---|---|---|---|---|")
    for n, sid, route, st, need, human in rows:
        print(f"| {n:,} | `{sid}` | {route} | {st} | {need} | {human} |")
    return 0


if __name__ == "__main__":
    sys.exit(main())
