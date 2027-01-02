"""Capture of the free spot-FX fixings a real run reads (H.10 through FRED, CBRT bulletins): a run source.

    python -m manhattan.marketdata capture-spot --instruments FILE --out DIR [--start 2009-12-01] [--end 2019-12-31]

Runs where the real screen runs (the iMac), because it downloads. Both sources are public (``licence="public"``), but
the files are kept with the run's private material all the same, outside the repository.

**What is fetched.**
- **H.10:** one FRED CSV per series, ``fredgraph.csv?id=<ID>&cosd=<start>&coed=<end>``. The URL bounds the dates,
  so no value after ``--end`` is downloaded.
- **CBRT:** one daily bulletin per weekday, ``kurlar/YYYYMM/DDMMYYYY.xml``. A day without a bulletin (a Turkish
  holiday) is recorded as ``absent``.
- ``--end`` may not pass the exploration end of ``config/manhattan.yaml`` (the fence).

**First seen.**
- Each file's SHA-256, size and download time go into ``capture.jsonl`` (append-only).
- A file already captured is never fetched again, so its first-seen time is kept.
- Every row is captured after its publication, so it is backfill: reconstructed, with no confirmatory weight
  (FORWARD_RECORDING_CAMPAIGN.md).

**Ingest.** ``ingest_capture`` checks every file against ``capture.jsonl``, then ingests each source with its own
adapter (``FredH10Adapter``, ``CbrtAdapter``). The retrieval time is the source's latest download, the conservative
choice. The publication delays are arguments, recorded with their reference (03-D24).
"""
from __future__ import annotations

import hashlib
import json
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from .adapters.cbrt import CbrtAdapter, cbrt_source
from .adapters.fred_h10 import FredH10Adapter, h10_source
from .errors import ProvenanceError
from .fence import default_fence
from .ingest import ingest

UTC = timezone.utc
FRED_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={id}&cosd={start}&coed={end}"
CBRT_URL = "https://www.tcmb.gov.tr/kurlar/{d:%Y%m}/{d:%d%m%Y}.xml"
USER_AGENT = "em-macro-capture/1"
MAX_CBRT_ABSENT_SHARE = 0.15     # Turkish public holidays are about 5% of weekdays


def http_fetch(url: str, timeout: float = 60.0) -> bytes | None:
    """The default fetcher: the body, or None for HTTP 404 (no bulletin that day). Other errors raise."""
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise


def _log(out: Path) -> dict:
    p = out / "capture.jsonl"
    if not p.exists():
        return {}
    return {r["file"]: r for r in (json.loads(x) for x in p.read_text().splitlines() if x.strip())}


def capture(out: Path, plan: dict, start: date, end: date, *, fetch=http_fetch, now=lambda: datetime.now(UTC),
            fence=None) -> dict:
    """Download what ``plan`` (``reference.spot_plan``) needs for [start, end] into ``out``. Returns counts."""
    fence = fence or default_fence()
    if end > fence.exploration_end:
        raise ProvenanceError(f"--end {end} passes the exploration end {fence.exploration_end} (the fence)")
    out = Path(out)
    (out / "h10").mkdir(parents=True, exist_ok=True)
    (out / "cbrt").mkdir(parents=True, exist_ok=True)
    seen, counts = _log(out), {"fetched": 0, "kept": 0, "absent": 0}
    jobs = [(f"h10/{fid}.csv", FRED_URL.format(id=fid, start=start.isoformat(), end=end.isoformat()))
            for fid in sorted(plan["h10"])]
    if plan["cbrt"]:
        d = start
        while d <= end:
            if d.weekday() < 5:
                jobs.append((f"cbrt/{d:%Y%m%d}.xml", CBRT_URL.format(d=d)))
            d += timedelta(days=1)
    with open(out / "capture.jsonl", "a") as log:
        for rel, url in jobs:
            if rel in seen:
                counts["kept"] += 1
                continue
            body = fetch(url)
            t = now().astimezone(UTC).isoformat(timespec="seconds")
            if body is None:
                rec = {"file": rel, "url": url, "status": "absent", "retrieved_utc": t}
                counts["absent"] += 1
            else:
                (out / rel).write_bytes(body)
                rec = {"file": rel, "url": url, "status": "ok", "retrieved_utc": t, "bytes": len(body),
                       "sha256": hashlib.sha256(body).hexdigest()}
                counts["fetched"] += 1
            log.write(json.dumps(rec, sort_keys=True) + "\n")
            log.flush()
    return counts


def sources(h10_delay_minutes: int, cbrt_delay_minutes: int, reference: str, approval: str) -> dict:
    return {"h10": h10_source(delay_minutes=h10_delay_minutes, delay_reference=reference, owner_approval=approval),
            "cbrt": cbrt_source(delay_minutes=cbrt_delay_minutes, delay_reference=reference, owner_approval=approval)}


def ingest_capture(out: Path, plan: dict, store, srcs: dict, *, fence=None) -> dict:
    """Ingest a capture folder: {"dataset_ids": [...], "sources": {source_id: descriptor}, "rows": n}."""
    fence = fence or default_fence()
    out, seen = Path(out), _log(Path(out))
    groups = {"h10": (FredH10Adapter(plan["h10"], plan["instruments"], srcs["h10"]), "h10/"),
              "cbrt": (CbrtAdapter(plan["cbrt"], plan["instruments"], srcs["cbrt"]), "cbrt/")}
    res = {"dataset_ids": [], "sources": {}, "rows": 0}
    for key, (adapter, prefix) in groups.items():
        if not (plan["h10"] if key == "h10" else plan["cbrt"]):
            continue
        recs = [r for f, r in seen.items() if f.startswith(prefix) and r["status"] == "ok"]
        if not recs:
            raise ProvenanceError(f"the capture holds no {key} file: run capture-spot first")
        if key == "cbrt":
            absent = sum(1 for f, r in seen.items() if f.startswith(prefix) and r["status"] == "absent")
            if absent > MAX_CBRT_ABSENT_SHARE * (absent + len(recs)):
                raise ProvenanceError(f"{absent} of {absent + len(recs)} CBRT weekdays have no bulletin: more than "
                                      "holidays explain (has the archive path kurlar/YYYYMM/DDMMYYYY.xml changed?)")
        files = {}
        for r in recs:
            data = (out / r["file"]).read_bytes()
            if hashlib.sha256(data).hexdigest() != r["sha256"]:
                raise ProvenanceError(f"{r['file']} does not match its capture record")
            files[Path(r["file"]).name] = data
        retrieved = max(datetime.fromisoformat(r["retrieved_utc"]) for r in recs)
        r = ingest(adapter, files, request={"capture": out.name, "source": key}, retrieved_utc=retrieved,
                   instruments=plan["instruments"], store=store, fence=fence, caller="session", policy="exclude")
        res["dataset_ids"].append(r.dataset_id)
        res["sources"][adapter.source.source_id] = adapter.source
        res["rows"] += r.manifest.row_count
    return res
