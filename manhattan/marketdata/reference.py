"""The draft instrument reference file (decision 03-D2) as market-data instruments.

``docs/manhattan/hte/reference/instruments_draft.json`` holds public contract specifications for chat 02's
instruments (futures, M1-M2 spreads, spot FX, EM swaps). Each record cites its sources and says, field group by
field group, whether its value was **verified** from the exchange's, central bank's or administrator's own domain.
It is a draft for Ethan's review, and no runner may use it until he accepts it. Its SHA-256 then goes into the
real-data authorization (``manhattan.hte.realdata.RealDataAuthorization.instrument_file_sha256``).

``futures_instrument(record)`` builds a ``schema.Instrument`` only from a record with everything a panel needs:
root, tick, multiplier, currency, zone and settlement time. Otherwise it returns ``(None, reasons)``: no value is
guessed. ``require_verified=True`` also refuses a record with any unverified field group.
"""
from __future__ import annotations

import hashlib
import json
from datetime import time
from pathlib import Path

from .schema import Instrument

PATH = Path(__file__).resolve().parents[2] / "docs" / "manhattan" / "hte" / "reference" / "instruments_draft.json"


def load(path: Path = PATH) -> dict:
    return json.loads(Path(path).read_text())


def sha256(path: Path = PATH) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def records(kind: str | None = None, path: Path = PATH) -> list[dict]:
    return [r for r in load(path)["instruments"] if kind is None or r["kind"] == kind]


def futures_instrument(rec: dict, *, require_verified: bool = False, fence_domain: str | None = None):
    """(Instrument | None, reasons)."""
    why = []
    if rec.get("kind") != "future":
        return None, ["not a future"]
    for k in ("root", "tick", "multiplier", "currency", "exchange_tz", "session_close"):
        if rec.get(k) in (None, ""):
            why.append(f"{k} unknown")
    if require_verified and not rec.get("fully_verified"):
        why.append("unverified: " + ", ".join(k for k, v in (rec.get("verified") or {}).items() if not v))
    if why:
        return None, why
    hh, mm = map(int, rec["session_close"].split(":"))
    root = "".join(ch for ch in rec["root"] if ch.isalnum()).upper()
    inst = Instrument(f"REF_{root}", "future", fence_domain or rec.get("fence_domain") or "futures_daily",
                      rec["exchange_tz"], time(hh, mm), rec["currency"], rec.get("exchange") or "", root=root,
                      multiplier=float(rec["multiplier"]), tick=float(rec["tick"]))
    return inst, []


# ---------------------------------------------------------------- the real-data plan (03-D22)

PANEL_DOMAINS = ("commodity", "rates", "fx")


def snapshot_markets(snapshot: Path) -> set:
    """The Norgate market codes a snapshot folder delivers (its ``manifest.csv``; no value is read)."""
    import csv
    with open(Path(snapshot) / "manifest.csv", encoding="utf-8-sig", newline="") as f:
        return {r["market"] for r in csv.DictReader(f) if r["file"].startswith("contracts/")}


def norgate_plan(path: Path, snapshots, *, require_verified: bool = False) -> dict:
    """What a real run reads, from the reviewed instrument file (draft format) and the Norgate snapshot folders.

    Each future whose ``hte_domain`` is a panel domain becomes an instrument (``futures_instrument``; nothing is
    guessed). Its Norgate market is the record's ``norgate_market`` if given, else its root, which is the export's
    market code (``scripts/norgate_export.py`` TARGETS). A market is read from the first snapshot that delivers it.
    Returns instruments, market_map (market -> instrument id), domains (domain -> instrument ids), per-snapshot
    markets, and every record left out with its reason."""
    snaps = [Path(s) for s in snapshots]
    delivered = [snapshot_markets(s) for s in snaps]
    insts, market_map, domains, left_out, by_snapshot = {}, {}, {}, {}, {str(s): [] for s in snaps}
    for rec in records("future", path):
        dom = rec.get("hte_domain")
        if dom not in PANEL_DOMAINS:
            left_out[rec["root"]] = f"hte_domain {dom!r} is not a panel domain"
            continue
        inst, why = futures_instrument(rec, require_verified=require_verified)
        if inst is None:
            left_out[rec["root"]] = "; ".join(why)
            continue
        market = rec.get("norgate_market") or inst.root
        where = [s for s, m in zip(snaps, delivered) if market in m]
        if not where:
            left_out[rec["root"]] = f"Norgate market {market} is in no snapshot"
            continue
        if market in market_map:
            left_out[rec["root"]] = f"Norgate market {market} is already mapped to {market_map[market]}"
            continue
        insts[inst.instrument_id] = inst
        market_map[market] = inst.instrument_id
        domains.setdefault(dom, []).append(inst.instrument_id)
        by_snapshot[str(where[0])].append(market)
    return {"instruments": insts, "market_map": market_map,
            "domains": {d: tuple(v) for d, v in domains.items()},
            "markets_by_snapshot": {k: sorted(v) for k, v in by_snapshot.items()},
            "left_out": dict(sorted(left_out.items())), "instrument_file_sha256": sha256(path)}


def write_ingest_instruments(plan: dict, out: Path) -> Path:
    """The instrument list ``python -m manhattan.marketdata ingest-norgate`` reads (``norgate_market`` per row)."""
    by_iid = {v: k for k, v in plan["market_map"].items()}
    rows = []
    for iid, inst in sorted(plan["instruments"].items()):
        d = inst.to_dict()
        d["norgate_market"] = by_iid[iid]
        rows.append(d)
    Path(out).write_text(json.dumps(rows, indent=1, default=str))
    return Path(out)
