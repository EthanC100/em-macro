#!/usr/bin/env python3
"""Coverage of chat 02's references by chat 03's serving layer, as one table (read-only: no data is read).

    python scripts/manhattan_coverage_table.py [refs.json] [--format md|csv] [--out FILE]

``refs.json``: a snapshot of chat 02's references ({"refs": [...]} or {"refs": {key: [...]}}); by default the latest
``tests/data/chat02_refs_*.json``. One row per reference: key, keying (instrument / entity / none), kind (series,
event, derived, panel, runner_derived, unserved), the reason when unserved, the vintage flag (latest-only; revised history), how an event's history is captured (manual, no adapter), the
sources, and the first day of history where it was checked (``source_catalogue.HISTORY_FROM``). A summary by kind follows the table.
"""
from __future__ import annotations

import argparse
import collections
import csv
import io
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from manhattan.ops import record_calendars as RC  # noqa: E402,F401  (registers the calendars)
from manhattan.ops import source_catalogue as SC  # noqa: E402

COLUMNS = ("ref", "key", "keying", "kind", "reason", "path", "blocked", "vintage", "capture", "intermediate", "sources",
           "history_from", "name_or_view")
# chat 02's classification (its README, "Chat 03's coverage table"): keys read only by EM-swap hypotheses have no HTE
# domain (03-D9), nor do the EM-rates entities (a tenor suffix: BRL5Y) of these event keys
EM_SWAP_ONLY = frozenset({"em_fx_spot", "em_real_5y", "rrr_changes"})
EM_RATES_EVENT_KEYS = frozenset({"rating_actions", "rating_upgrades_ig", "em_eurobond_dates"})


def path(ref: str, p: dict) -> str:
    """How chat 02's converter reaches the reference: a runner characteristic its templates compute on the panel,
    a panel cumulative return or multi-leg column, an event or record calendar, a series, or no HTE domain."""
    import re
    key, _, sub = ref.partition(":")
    if key in EM_SWAP_ONLY or (key in EM_RATES_EVENT_KEYS and re.search(r"\d+Y$", sub)):
        return "no HTE domain (03-D9)"
    if p.get("reason") == "unknown_key" and (key in SC.PANEL_CHARACTERISTICS or key in SC.FX_CHARACTERISTICS):
        return "runner characteristic (chat 02)"          # chat 02's internal "<char>:<instrument>" strings
    if p.get("blocked"):
        return "blocked (not in subscription)"
    if p.get("characteristic") or (p.get("kind") == "panel" and p.get("view") not in (None, "cum")
                                   and key in ("norgate_cumret", "h10_logfx") and not p.get("legs")):
        return "runner characteristic (chat 02)"
    if p.get("kind") == "panel":
        return "panel (multi-leg)" if p.get("legs") else "panel"
    if key == "record" or ref.startswith("calendar:"):
        return "record calendar" if p.get("kind") != "unserved" else p.get("reason", "")
    return {"event": "event", "series": "series", "derived": "series (derived)",
            "runner_derived": "runner derived"}.get(p.get("kind"), p.get("reason", ""))


def _refs(path: Path) -> list[str]:
    d = json.loads(path.read_text())["refs"]
    if isinstance(d, dict):
        return sorted({r for v in d.values() for r in v})
    return sorted(set(d))


def _sources(p: dict, seen: frozenset = frozenset()) -> list[str]:
    """A served answer's sources; for a derived name, those of its inputs, followed through other derived names."""
    if p.get("kind") != "derived":
        return list(p.get("sources", []))
    d = p.get("derivation") or {}
    names = list(d.get("inputs", [])) + [n for _, req in p.get("requires", []) for n in req.get("inputs", [])]
    built = {n for n, _ in p.get("requires", [])} | {p.get("name")}
    out: set[str] = set()
    for n in names:
        if n in built or n in seen:
            continue
        leaf = _leaf_sources(n)
        out.update(leaf if leaf else _sources(SC.panel_name(n), seen | {p.get("name", "")}))
    return sorted(out)


def _leaf_sources(name: str) -> list[str]:
    """Sources that emit a served series ``name`` themselves (a column map or the layout's own names)."""
    V = SC.V
    return sorted(sid for sid, src in V.SOURCES.items()
                  if name in [n for _, n in src.series_map]
                  or any(name == pat or (pat.endswith(":*") and name.startswith(pat[:-1]))
                         for pat in V.LAYOUT_SERIES.get(src.layout, ())))


def _intermediates() -> dict:
    """Names chat 03 computes inside a chain ({name: derivation}): the ``requires`` steps of every derived answer
    (the IMF current-account chain, cb_share, gdp_4q, ...)."""
    out = {}
    for chain in SC._CHAINS.values():
        for nm, d in chain[:-1]:
            out.setdefault(nm, dict(d))
    return out


def _answer(ref: str) -> dict:
    """``panel_name``, except that a served name that is not one of chat 02's keys (review U8-6) is reported as what
    it is: a series a source emits (``y2:AU``) or a chain intermediate (``gdp_usd:CO``), marked intermediate."""
    p = SC.panel_name(ref)
    if p.get("reason") != "unknown_key":
        return p
    leaf = _leaf_sources(ref)
    if leaf:
        return {"ref": ref, "key": ref.partition(":")[0], "kind": "series", "name": ref, "sources": leaf,
                "keying": p.get("keying", ""), "intermediate": True}
    inter = _intermediates()
    if ref in inter:
        return {"ref": ref, "key": ref.partition(":")[0], "kind": "derived", "name": ref,
                "derivation": inter[ref], "keying": p.get("keying", ""), "intermediate": True}
    return p


def row(ref: str) -> dict:
    p = _answer(ref)
    sources = _sources(p)
    starts = [f"{s} {SC.HISTORY_FROM[s]}" for s in sources if s in SC.HISTORY_FROM]
    return {"ref": ref, "key": p.get("key") or ref.partition(":")[0], "keying": p.get("keying", ""),
            "kind": p.get("kind", ""), "reason": p.get("reason", ""), "vintage": "; ".join(x for x in (p.get("vintage", ""), "revised history" if p.get("history_note") else "") if x),
            "path": path(ref, p), "blocked": p.get("blocked", ""), "capture": p.get("capture", "").partition(":")[0], "intermediate": "yes" if p.get("intermediate") else "",
            "sources": " ".join(sources),
            "history_from": "; ".join(starts),
            "name_or_view": p.get("name") or (f"{p.get('domain')}:{p.get('root')}" if p.get("root") else "")
            or p.get("function", "")}


def table(refs: list[str]) -> list[dict]:
    return [row(r) for r in refs]


def render(rows: list[dict], fmt: str) -> str:
    if fmt == "csv":
        buf = io.StringIO()
        w = csv.DictWriter(buf, fieldnames=COLUMNS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
        return buf.getvalue()
    out = ["| " + " | ".join(COLUMNS) + " |", "|" + "---|" * len(COLUMNS)]
    out += ["| " + " | ".join(str(r[c]).replace("|", "/") for c in COLUMNS) + " |" for r in rows]
    kinds = collections.Counter((r["kind"], r["reason"]) for r in rows)
    paths = collections.Counter(r["path"] for r in rows)
    out += ["", f"**{len(rows)} references.** By kind:", ""]
    out += [f"- {k}{' (' + why + ')' if why else ''}: {n}" for (k, why), n in sorted(kinds.items())]
    out += ["", "By chat 02's path:", ""] + [f"- {k}: {n}" for k, n in sorted(paths.items())]
    latest = sorted({r["key"] for r in rows if "latest-only" in r["vintage"]})
    revised = sorted({r["key"] for r in rows if "revised history" in r["vintage"]})
    if latest:
        out += ["", "Latest-only (not for first-release hypotheses): " + ", ".join(latest)]
    if revised:
        out += ["", "Revised history, not as issued (not for first-release hypotheses): " + ", ".join(revised)]
    n_int = sum(1 for r in rows if r["intermediate"])
    if n_int:
        out += ["", f"{n_int} rows are served intermediates (a source's own series or a chain step), not chat 02 keys"]
    return "\n".join(out) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("refs", nargs="?", type=Path)
    ap.add_argument("--format", choices=("md", "csv"), default="md")
    ap.add_argument("--out", type=Path)
    a = ap.parse_args(argv)
    path = a.refs or max((ROOT / "tests" / "data").glob("chat02_refs_*.json"), key=lambda p: p.stat().st_mtime)
    text = render(table(_refs(path)), a.format)
    if a.out:
        a.out.write_text(text)
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
