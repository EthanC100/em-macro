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
