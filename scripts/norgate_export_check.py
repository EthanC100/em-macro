#!/usr/bin/env python3
"""Check a Norgate export folder before stopping the server: one command, a short PASS / FIX list in plain English.

    python scripts/norgate_export_check.py C:\\norgate-export\\2026-12_additions ^
        --metadata C:\\norgate-export\\2026-12_additions_metadata --markets additions

It reads only the export's own files (file names, headers, row counts, dates, hashes), never a price, and prints
no value. Checks:
- every market of the group is present under its expected Norgate symbol (``norgate_export.TARGETS``), and
  coverage.csv says OK or GAP. GAP is normal for bond futures, which list fewer than 12 months ahead;
- each market's history reaches the needed start: the first decision (``--first-decision``, the window's start)
  minus 66 months (core-factor value, chat 01's CORE_FACTORS_DRAFT) minus the 300-row warm-up. A market that
  Norgate itself starts later (its metadata's first quoted date) is a NOTE: a re-export cannot fix it;
- only individual contracts (``<ROOT>-<YYYY><month>``): no continuous or back-adjusted series;
- every contract file has the columns date, open, high, low, close, volume, open_interest, at least one row, and
  volume and open interest that are not empty everywhere;
- the metadata folder has a row for every exported contract and a first_notice_date column;
- manifest.csv lists every file, with the right size and SHA-256;
- the folder is not inside the public em-macro repository, and the repository holds no Norgate export file.

Exit code 0 when everything passes (NOTEs allowed), 1 when something needs fixing.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import re
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(HERE))
import norgate_export as NE  # noqa: E402

FIRST_DECISION = date(2010, 1, 4)     # the exploration window's start (manhattan_real_screen.REHEARSAL_START)
VALUE_MONTHS = 66                     # core-factor value (AMP 2013), CORE_FACTORS_DRAFT
WARMUP_ROWS = 300                     # hte Policy.warmup (weekdays)
CONTINUOUS = re.compile(r"(_CCB|_CC\b|&|\$|CONT|BACKADJ|_BA\b)", re.I)


def needed_start(first_decision: date = FIRST_DECISION) -> date:
    m = first_decision.year * 12 + first_decision.month - 1 - VALUE_MONTHS
    d = date(m // 12, m % 12 + 1, min(first_decision.day, 28))
    return d - timedelta(days=round(WARMUP_ROWS * 7 / 5))


def group(name: str) -> list[str]:
    return {"additions": NE.ADDITION_CODES, "commodities": NE.COMMODITY_CODES, "financials": NE.FINANCIAL_CODES,
            "all": list(NE.TARGETS)}[name]


def _sha(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def _inside(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


class _Unreadable(Exception):
    pass


def _rows(p: Path, need: tuple = ()) -> list[dict]:
    """Every row of a CSV as dicts; a file that is not UTF-8, is malformed, or lacks a needed column raises
    _Unreadable (the caller prints a FIX, never a traceback)."""
    try:
        with open(p, encoding="utf-8-sig", newline="") as f:
            rd = csv.DictReader(f)
            rows = list(rd)
            cols = rd.fieldnames or []
    except (UnicodeDecodeError, csv.Error, OSError) as e:
        raise _Unreadable(p.name) from e
    if any(c not in cols for c in need):
        raise _Unreadable(p.name)
    return rows


def check(folder: Path, metadata: Path | None, markets: list[str], first_decision: date = FIRST_DECISION,
          repo: Path = REPO, verify_hashes: bool = True) -> dict:
    folder = Path(folder)
    fix, note, ok = [], [], []
    need = needed_start(first_decision)

    # 0. licensed data stays out of the public repository (when this script runs from an em-macro checkout; on
    # the Norgate server it sits in a plain folder and there is no repository to check)
    is_repo = (Path(repo) / ".git").exists()
    if is_repo and _inside(folder, repo):
        fix.append(f"The export folder {folder} is inside the public em-macro repository. Move it out "
                   "(licensed data never goes into em-macro).")
    try:
        if not is_repo:
            raise OSError("not a repository")
        tracked = subprocess.run(["git", "-C", str(repo), "ls-files", "--others", "--cached", "--exclude-standard"],
                                 capture_output=True, text=True, timeout=60).stdout.splitlines()
    except (OSError, subprocess.SubprocessError):
        tracked = []
    leaked = [t for t in tracked if re.search(r"(^|/)contracts/[^/]+/[^/]+-\d{4}[FGHJKMNQUVXZ]\.csv$", t)
              or t.endswith(("manifest.json", "all_markets.csv")) and "norgate" in t.lower()]
    if leaked:
        fix.append(f"The em-macro repository holds {len(leaked)} file(s) that look like a Norgate export "
                   f"(first: {leaked[0]}). Delete them before any commit.")
    elif is_repo:
        ok.append("No Norgate export file inside the em-macro repository.")

    # 1. manifest and coverage
    man_p, cov_p = folder / "manifest.csv", folder / "coverage.csv"
    if not man_p.exists() or not cov_p.exists():
        fix.append("manifest.csv or coverage.csv is missing: run the export again with the 'all' command.")
        return {"fix": fix, "note": note, "ok": ok, "passed": False}
    try:
        manifest = _rows(man_p, ("file",))
        coverage = {r["market"]: r for r in _rows(cov_p, ("market",))}
    except _Unreadable as e:
        fix.append(f"{e} is not a readable CSV: run the export again into an empty folder.")
        return {"fix": fix, "note": note, "ok": ok, "passed": False, "needed_start": need.isoformat()}
    bad_files = []
    for r in manifest:
        p = folder / r["file"]
        if not p.exists():
            bad_files.append(f"{r['file']} (listed, not on disk)")
        elif str(p.stat().st_size) != str(r.get("bytes", p.stat().st_size)):
            bad_files.append(f"{r['file']} (size differs from the manifest)")
        elif verify_hashes and r.get("sha256") and _sha(p) != r["sha256"]:
            bad_files.append(f"{r['file']} (SHA-256 differs from the manifest)")
    on_disk = {p.relative_to(folder).as_posix() for p in (folder / "contracts").rglob("*.csv")}
    unlisted = sorted(on_disk - {r["file"] for r in manifest})
    if bad_files or unlisted:
        fix.append(f"{len(bad_files) + len(unlisted)} file(s) do not match manifest.csv "
                   f"(first: {(bad_files + unlisted)[0]}). Run the export again into an empty folder.")
    else:
        ok.append(f"manifest.csv matches all {len(manifest)} files (sizes{' and SHA-256' if verify_hashes else ''}).")

    mj = folder / "manifest.json"
    if mj.exists():
        import json as _json
        errs = _json.loads(mj.read_text(encoding="utf-8")).get("errors") or []
        if errs:
            fix.append(f"The export logged {len(errs)} contract error(s) (first: {errs[0].get('market')} "
                       f"{errs[0].get('contract')}: {errs[0].get('error')}). Re-run the export for those markets.")
    # 2. markets, symbols, contracts, columns, dates
    meta_rows = []
    if metadata:
        mp = Path(metadata) / "metadata.csv" if Path(metadata).is_dir() else Path(metadata)
        if not mp.exists():
            fix.append(f"No metadata.csv in {metadata}: run 'norgate_export.py metadata' for the same markets.")
        else:
            try:
                meta_rows = _rows(mp, ("market", "contract"))
            except _Unreadable:
                fix.append("metadata.csv is not a readable CSV: run the metadata command again for the same "
                           "markets.")
            else:
                if not meta_rows:
                    fix.append("metadata.csv has no rows: run the metadata command for the same markets.")
                elif "first_notice_date" not in meta_rows[0]:
                    fix.append("metadata.csv has no first_notice_date column: run the current norgate_export.py "
                               "metadata command.")
    else:
        fix.append("No --metadata folder given: the screen needs each contract's first notice date. Run "
                   "'norgate_export.py metadata' and pass its folder.")
    meta_by = {(r.get("market"), r.get("contract")): r for r in meta_rows}
    for code in markets:
        if code in NE.NOT_IN_SUBSCRIPTION:
            continue
        n_fix = len(fix)
        cov = coverage.get(code)
        want = NE.TARGETS[code]
        if cov is None or cov.get("status") in ("MISSING", "NO_CONTRACTS", ""):
            fix.append(f"{code}: not exported (coverage says {cov.get('status') if cov else 'nothing'}). Check "
                       f"all_markets.csv for Norgate's spelling of the same contract (expected {', '.join(want)}), or "
                       "--markets is not the group you exported.")
            continue
        if cov.get("norgate_symbol") not in want:
            fix.append(f"{code}: exported as {cov.get('norgate_symbol')!r}, expected {', '.join(want)}: a "
                       "different contract, not a spelling. Re-export with the current script.")
            continue
        rows = [r for r in manifest if r.get("market") == code and r["file"].startswith("contracts/")]
        if not rows:
            fix.append(f"{code}: no contract files in contracts/{code}/.")
            continue
        cont = [r["file"] for r in rows if CONTINUOUS.search(Path(r["file"]).stem)
                or not NE.CONTRACT_RE.search(Path(r["file"]).stem)]
        if cont:
            fix.append(f"{code}: {len(cont)} file(s) are not individual contracts (first: {cont[0]}); the screen "
                       "needs raw contracts only, never continuous or back-adjusted series.")
        empty, no_act, bad_hdr, unreadable = [], 0, [], []
        for r in rows:
            p = folder / r["file"]
            if not p.exists():
                continue
            try:
                with open(p, encoding="utf-8-sig", newline="") as f:
                    rd = csv.reader(f)
                    hdr = next(rd, [])
                    if hdr != NE.OUT_COLUMNS:
                        bad_hdr.append(r["file"])
                        continue
                    n = vol = oi = 0
                    for line in rd:
                        if len(line) != len(NE.OUT_COLUMNS):
                            raise ValueError("short or long row")
                        n += 1
                        vol += bool(line[5].strip())
                        oi += bool(line[6].strip())
            except (UnicodeDecodeError, csv.Error, ValueError):
                unreadable.append(r["file"])
                continue
            if n == 0:
                empty.append(r["file"])
            if n and not (vol and oi):
                no_act += 1
        for u in unreadable:
            fix.append(f"{code}: {u} is not a readable CSV (re-export).")
        if bad_hdr:
            fix.append(f"{code}: {len(bad_hdr)} file(s) without the columns {','.join(NE.OUT_COLUMNS)} "
                       f"(first: {bad_hdr[0]}).")
        if empty:
            fix.append(f"{code}: {len(empty)} contract file(s) have no rows (first: {empty[0]}).")
        if no_act and no_act == len(rows) - len(unreadable) - len(bad_hdr):
            fix.append(f"{code}: volume or open interest is empty in every contract (the screen's costs and "
                       "activity columns need them).")
        elif no_act:
            note.append(f"{code}: {no_act} of {len(rows)} contracts have no volume or no open interest at all "
                        "(usually old or never-traded months).")
        first = min((r["first_date"] for r in rows if r.get("first_date")), default="")
        nq = [m.get("first_quoted_date", "") for (mk, _), m in meta_by.items() if mk == code]
        norgate_first = min((x for x in nq if x), default="")
        if first and first > need.isoformat():
            if norgate_first and norgate_first < first:
                fix.append(f"{code}: the export starts {first}, but Norgate has data from {norgate_first}. "
                           f"Re-export: the history should reach {need.isoformat()}.")
            else:
                note.append(f"{code}: history starts {first}, after the needed {need.isoformat()} "
                            "(that is Norgate's own start; nothing to re-export).")
        if meta_rows:
            missing_meta = [r["contract"] for r in rows if (code, r.get("contract")) not in meta_by]
            if not any(mk == code for mk, _ in meta_by):
                fix.append(f"{code}: no metadata rows at all. Run the metadata command for the same markets.")
            elif missing_meta:
                fix.append(f"{code}: {len(missing_meta)} contract(s) have no metadata row (first: "
                           f"{missing_meta[0]}). Run the metadata command for the same markets.")
            fn = sum(bool(meta_by.get((code, r.get("contract")), {}).get("first_notice_date")) for r in rows)
            if fn == 0:
                note.append(f"{code}: no first notice date in the metadata (normal for a cash-settled market).")
        if len(fix) == n_fix:
            ok.append(f"{code}: {len(rows)} contracts under {cov['norgate_symbol']}, {cov['status']}, from {first}.")
    return {"fix": fix, "note": note, "ok": ok, "passed": not fix, "needed_start": need.isoformat()}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Check a Norgate export folder (PASS / FIX list).")
    ap.add_argument("folder", type=Path)
    ap.add_argument("--metadata", type=Path, help="the metadata export folder (or its metadata.csv)")
    ap.add_argument("--markets", default="additions", choices=["additions", "commodities", "financials", "all"])
    ap.add_argument("--first-decision", default=FIRST_DECISION.isoformat())
    ap.add_argument("--no-hashes", action="store_true", help="skip the SHA-256 check (faster)")
    a = ap.parse_args(argv)
    r = check(a.folder, a.metadata, group(a.markets), date.fromisoformat(a.first_decision),
              verify_hashes=not a.no_hashes)
    print(f"Norgate export check: {a.folder}  (markets: {a.markets}; history needed from "
          f"{r.get('needed_start', '?')})")
    for x in r["fix"]:
        print(f"  FIX   {x}")
    for x in r["note"]:
        print(f"  NOTE  {x}")
    for x in r["ok"]:
        print(f"  ok    {x}")
    print("PASS: safe to stop the server." if r["passed"] else
          f"{len(r['fix'])} thing(s) to FIX before stopping the server.")
    return 0 if r["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
