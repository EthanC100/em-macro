"""External anchoring of the forward-recording ledger: proof that its history is not rewritten later.

Every night, after the runner's write is verified, ``statement(store)`` produces
``{"ledger", "records", "head", "asof_utc"}``. Its canonical bytes hold no outcome (the head is a SHA-256 of a chain
whose outcome fields are sealed, ``manhattan.ops.seal``), so they can be stamped and published:

- **Timestamp:** ``stamp`` runs a ``Stamper``. ``OtsStamper`` uses the OpenTimestamps client (``ots stamp``):
  - it is free and needs no account;
  - it stamps against public calendars, which later anchor in Bitcoin;
  - ``ots upgrade`` completes a proof after a few hours, and ``ots verify`` checks it.

  An RFC 3161 time-stamping authority (session N1's ``witness.py``) can stand beside it.
- **Custody:** the statement and its ``.ots`` go to the anchor custodian, who is not the writer, and may also be
  committed to a public place (FORWARD_RECORDING_READINESS.md lists the owner's choice). The ledger repository keeps
  a copy too.
- **Check:** ``verify(records, anchors)`` proves every anchored ``(records, head)`` is still a prefix of the
  ledger's chain. Removing, reordering or editing any anchored record changes the head at that length.

OpenTimestamps proves *when* a statement existed. ``verify`` proves the ledger still *extends* it. Together they
date every observation recorded before an anchored head.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = "manhattan.ops.anchor/1"


class AnchorError(RuntimeError):
    pass


def statement(records: list, *, ledger: str = "manhattan-ledger", asof_utc: datetime | None = None) -> dict:
    """The anchor statement of a chain (``Store.records``): its length and head hash. No outcome."""
    if not records:
        raise AnchorError("an empty ledger has nothing to anchor")
    t = (asof_utc or datetime.now(timezone.utc)).astimezone(timezone.utc)
    return {"schema": SCHEMA, "ledger": ledger, "records": len(records), "head": records[-1]["hash"],
            "asof_utc": t.isoformat(timespec="seconds")}


def statement_bytes(st: dict) -> bytes:
    return (json.dumps(st, sort_keys=True, separators=(",", ":")) + "\n").encode()


class Stamper:
    name = "none"

    def stamp(self, path: Path) -> Path:
        raise NotImplementedError


class OtsStamper(Stamper):
    """OpenTimestamps: ``ots stamp <file>`` writes ``<file>.ots`` (needs the ``opentimestamps-client`` package and
    network access to the public calendars)."""
    name = "opentimestamps"

    def __init__(self, exe: str = "ots"):
        self.exe = exe

    def stamp(self, path: Path) -> Path:
        if shutil.which(self.exe) is None:
            raise AnchorError("the OpenTimestamps client is not installed (pip install opentimestamps-client)")
        subprocess.run([self.exe, "stamp", str(path)], check=True, capture_output=True, timeout=300)
        out = Path(str(path) + ".ots")
        if not out.exists():
            raise AnchorError("ots stamp wrote no proof")
        return out


def stamp(st: dict, out_dir: Path, stamper: Stamper) -> dict:
    """Write ``anchor-<records>-<head12>.json`` and its proof into ``out_dir``. Returns the anchor record."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    data = statement_bytes(st)
    p = out_dir / f"anchor-{st['records']:08d}-{st['head'][:12]}.json"
    if p.exists() and p.read_bytes() != data:
        raise AnchorError(f"{p.name} exists with other content")
    existing = Path(str(p) + ".ots")
    if p.exists() and existing.exists():                     # a replayed night: the anchor exists (review R12)
        return {"statement": p.name, "sha256": hashlib.sha256(data).hexdigest(), "proof": existing.name,
                "stamper": stamper.name, "records": st["records"], "head": st["head"]}
    p.write_bytes(data)
    proof = stamper.stamp(p)
    return {"statement": p.name, "sha256": hashlib.sha256(data).hexdigest(), "proof": proof.name,
            "stamper": stamper.name, "records": st["records"], "head": st["head"]}


def load(out_dir: Path) -> list[dict]:
    return [json.loads(p.read_text()) for p in sorted(Path(out_dir).glob("anchor-*.json"))]


@dataclass
class Check:
    anchored: int
    ok: list
    broken: list            # (records, head, reason)

    @property
    def passed(self) -> bool:
        return not self.broken and self.anchored > 0


def verify(records: list, anchors: list[dict]) -> Check:
    """Every anchored (records, head) is a prefix of ``records``, and the chain itself verifies."""
    from .store import verify_chain
    bad = verify_chain(records)
    if bad:
        return Check(len(anchors), [], [(None, None, f"chain does not verify: {bad}")])
    ok, broken = [], []
    for a in sorted(anchors, key=lambda x: x["records"]):
        n = int(a["records"])
        if n < 1:
            broken.append((n, a.get("head"), "an anchor covers at least one record"))           # review R11
        elif n > len(records):
            broken.append((n, a["head"], "the ledger is shorter than an anchored length (records removed)"))
        elif records[n - 1]["hash"] != a["head"]:
            broken.append((n, a["head"], "the record at the anchored length has another hash (history rewritten)"))
        else:
            ok.append(n)
    return Check(len(anchors), ok, broken)


def verify_ots(statement_path: Path, exe: str = "ots") -> str:
    """``ots verify`` on a statement and its proof: 'verified', 'pending' (not yet in Bitcoin) or 'unavailable'."""
    if shutil.which(exe) is None:
        return "unavailable"
    p = subprocess.run([exe, "verify", str(statement_path) + ".ots"], capture_output=True, text=True, timeout=300)
    text = (p.stdout + p.stderr).lower()
    if p.returncode == 0 and "success" in text:
        return "verified"
    return "pending" if "pending" in text else "failed"


def check(records: list, out_dir: Path, custodian_dir: Path | None = None, ots=verify_ots) -> dict:
    """The full ``--check`` (review R8):
    - every statement is a prefix of the chain (``verify``);
    - every statement has an ``.ots`` proof, and ``ots verify`` does not fail. 'pending' (not yet in a Bitcoin
      block) is reported, not failed. 'unavailable' (no client) fails;
    - with ``custodian_dir``: the statements are read from the anchor custodian's copies, and the writer's folder
      must hold the same bytes for each of them."""
    src = Path(custodian_dir) if custodian_dir else Path(out_dir)
    paths = sorted(src.glob("anchor-*.json"))
    c = verify(records, [json.loads(p.read_text()) for p in paths])
    proofs, problems = {}, list(c.broken)
    for p in paths:
        if not Path(str(p) + ".ots").exists():
            problems.append((None, p.name, "no .ots proof"))
            continue
        res = ots(p)
        proofs[p.name] = res
        if res in ("failed", "unavailable"):
            problems.append((None, p.name, f"ots verify: {res}"))
        if custodian_dir:
            mine = Path(out_dir) / p.name
            if not mine.exists() or mine.read_bytes() != p.read_bytes():
                problems.append((None, p.name, "the writer's copy differs from the custodian's"))
    return {"anchored": c.anchored, "ok": len(c.ok), "proofs": proofs, "broken": problems,
            "passed": c.anchored > 0 and not problems}


def main(argv=None) -> int:
    """``python -m manhattan.ops.anchor --ledger-dir DIR --remote URL --out DIR [--check]``: stamp tonight's head with
    OpenTimestamps into ``--out`` (the custodian's or the anchor folder), or check the ledger against every anchor
    there. Prints the statement or the check: lengths and hashes, never a value."""
    import argparse
    from . import store as ST
    ap = argparse.ArgumentParser(prog="python -m manhattan.ops.anchor")
    ap.add_argument("--ledger-dir", required=True)
    ap.add_argument("--remote", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--custodian", help="--check: the anchor custodian's copies (the record of what was anchored)")
    a = ap.parse_args(argv)
    s = ST.Store(workdir=Path(a.ledger_dir), remote=a.remote).open()
    if a.check:
        c = check(s.records, Path(a.out), Path(a.custodian) if a.custodian else None)
        print(json.dumps(c, sort_keys=True))
        return 0 if c["passed"] else 1
    print(json.dumps(stamp(statement(s.records), Path(a.out), OtsStamper()), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
