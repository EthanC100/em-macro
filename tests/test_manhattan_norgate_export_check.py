"""scripts/norgate_export_check.py on a synthetic export folder (fictitious values; the layout of
scripts/norgate_export.py): PASS when complete, FIX for each problem Ethan can fix before stopping the server."""
from __future__ import annotations

import csv
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import norgate_export_check as C  # noqa: E402


def _export(base: Path, start="2002-01-02", markets=(("ZN", "ZN"), ("LBR", "LBR")), lbr_start="2022-09-01"):
    out = base / "export"
    (out / "contracts").mkdir(parents=True)
    entries, cov, meta = [], [], []
    for code, sym in markets:
        first = lbr_start if code == "LBR" else start
        cov.append({"market": code, "norgate_symbol": sym, "status": "OK"})
        for k, cid in enumerate((f"{sym}-2003H", f"{sym}-2003M")):
            p = out / "contracts" / code / f"{cid}.csv"
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("date,open,high,low,close,volume,open_interest\n"
                         f"{first},1,1,1,1,10,20\n2003-03-03,1,1,1,1,,\n")
            entries.append({"file": p.relative_to(out).as_posix(), "market": code, "norgate_symbol": sym,
                            "contract": cid, "rows": 2, "first_date": first, "last_date": "2003-03-03"})
            meta.append({"market": code, "norgate_symbol": sym, "contract": cid, "first_quoted_date": first,
                         "first_notice_date": "2003-02-27" if code == "ZN" else ""})
    with open(out / "coverage.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["market", "norgate_symbol", "status"])
        w.writeheader()
        w.writerows(cov)
    for e in entries:
        p = out / e["file"]
        e["bytes"], e["sha256"] = p.stat().st_size, hashlib.sha256(p.read_bytes()).hexdigest()
    with open(out / "manifest.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(entries[0]))
        w.writeheader()
        w.writerows(entries)
    (out / "manifest.json").write_text(json.dumps({"errors": []}))
    md = base / "meta"
    md.mkdir()
    with open(md / "metadata.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(meta[0]))
        w.writeheader()
        w.writerows(meta)
    return out, md


def test_a_complete_export_passes_and_a_late_listing_is_only_a_note(tmp_path):
    out, md = _export(tmp_path)
    r = C.check(out, md, ["ZN", "LBR"], repo=tmp_path / "repo")
    assert r["passed"], r["fix"]
    assert any("LBR" in n and "Norgate's own start" in n for n in r["note"])
    assert any("LBR" in n and "first notice" in n for n in r["note"])                   # cash-settled style
    assert C.needed_start() < C.FIRST_DECISION.replace(year=2004)


def test_each_problem_is_a_plain_fix(tmp_path):
    out, md = _export(tmp_path, markets=(("ZN", "ZN"),))
    (out / "contracts" / "ZN" / "ZN_CCB.csv").write_text("date,open,high,low,close,volume,open_interest\n")
    rows = list(csv.DictReader(open(out / "manifest.csv")))
    rows.append({**rows[0], "file": "contracts/ZN/ZN_CCB.csv", "contract": "ZN_CCB", "rows": 0,
                 "bytes": (out / "contracts" / "ZN" / "ZN_CCB.csv").stat().st_size,
                 "sha256": hashlib.sha256((out / "contracts" / "ZN" / "ZN_CCB.csv").read_bytes()).hexdigest()})
    with open(out / "manifest.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    r = C.check(out, md, ["ZN", "ZF"], repo=tmp_path / "repo")
    text = " | ".join(r["fix"])
    assert not r["passed"]
    assert "not individual contracts" in text and "ZF: not exported" in text and "no rows" in text
    (out / "contracts" / "ZN" / "ZN-2003H.csv").write_text("tampered\n")
    assert any("manifest" in x for x in C.check(out, md, ["ZN"], repo=tmp_path / "repo")["fix"])


def test_a_truncated_export_and_missing_metadata_and_the_public_repo(tmp_path):
    out, md = _export(tmp_path / "a", start="2009-06-01", markets=(("ZN", "ZN"),))
    rows = list(csv.DictReader(open(md / "metadata.csv")))
    for r in rows:
        r["first_quoted_date"] = "1999-01-04"                        # Norgate has more history than exported
    with open(md / "metadata.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    r = C.check(out, md, ["ZN"], repo=tmp_path / "repo")
    assert any("Re-export: the history should reach" in x for x in r["fix"])
    assert any("No --metadata" in x for x in C.check(out, None, ["ZN"], repo=tmp_path / "repo")["fix"])
    (tmp_path / ".git").mkdir()
    inside = C.check(out, md, ["ZN"], repo=tmp_path)                  # the folder sits inside "the repo"
    assert any("inside the public em-macro repository" in x for x in inside["fix"])


def test_the_command_prints_pass_or_fix(tmp_path, capsys):
    out, md = _export(tmp_path, markets=(("ZN", "ZN"),))
    code = C.main([str(out), "--metadata", str(md), "--markets", "additions", "--no-hashes"])
    text = capsys.readouterr().out
    assert code == 1 and "FIX" in text and "ZT: not exported" in text      # the other additions are missing
    assert "safe to stop" not in text


def test_on_the_server_a_plain_parent_folder_is_not_a_repository(tmp_path):
    out, md = _export(tmp_path, markets=(("ZN", "ZN"),))
    r = C.check(out, md, ["ZN"], repo=tmp_path)                       # no .git: the Windows server's layout
    assert r["passed"], r["fix"]


def _rewrite_manifest(out: Path):
    rows = list(csv.DictReader(open(out / "manifest.csv")))
    for e in rows:
        p = out / e["file"]
        e["bytes"], e["sha256"] = p.stat().st_size, hashlib.sha256(p.read_bytes()).hexdigest()
    with open(out / "manifest.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def test_a_header_only_metadata_file_is_a_fix_not_a_pass(tmp_path):
    out, md = _export(tmp_path)
    hdr = (md / "metadata.csv").read_text().splitlines()[0]
    (md / "metadata.csv").write_text(hdr + "\n")
    r = C.check(out, md, ["ZN", "LBR"], repo=tmp_path / "repo")
    assert not r["passed"]
    assert any("metadata.csv has no rows" in x for x in r["fix"])
    assert C.main([str(out), "--metadata", str(md), "--markets", "additions"]) == 1


def test_a_market_with_no_metadata_rows_is_a_fix(tmp_path):
    out, md = _export(tmp_path)
    lines = (md / "metadata.csv").read_text().splitlines()
    (md / "metadata.csv").write_text("\n".join(l for l in lines if not l.startswith("LBR,")) + "\n")
    r = C.check(out, md, ["ZN", "LBR"], repo=tmp_path / "repo")
    assert not r["passed"]
    assert any(x.startswith("LBR: no metadata rows") for x in r["fix"])
    assert any(x.startswith("ZN:") for x in r["ok"])


def test_malformed_csvs_are_fixes_not_tracebacks(tmp_path, capsys):
    out, md = _export(tmp_path)
    (out / "contracts" / "ZN" / "ZN-2003H.csv").write_text(
        "date,open,high,low,close,volume,open_interest\n2002-01-02,1,1,1\n")              # short row
    (out / "contracts" / "LBR" / "LBR-2003H.csv").write_bytes(
        b"date,open,high,low,close,volume,open_interest\n2022-09-01,1,1,1,1,\xff\xfe,2\n")  # not UTF-8
    _rewrite_manifest(out)
    r = C.check(out, md, ["ZN", "LBR"], repo=tmp_path / "repo")
    text = " | ".join(r["fix"])
    assert "ZN: contracts/ZN/ZN-2003H.csv is not a readable CSV (re-export)" in text
    assert "LBR: contracts/LBR/LBR-2003H.csv is not a readable CSV (re-export)" in text
    (md / "metadata.csv").write_bytes(b"\xff\xfe\x00bad")
    (out / "coverage.csv").write_bytes(b"\xff\xfe\x00bad")
    assert C.main([str(out), "--metadata", str(md), "--markets", "all"]) == 1
    assert "not a readable CSV" in capsys.readouterr().out
