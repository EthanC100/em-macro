"""Q050: a Lab sleeve's ``launched`` date must be the launch day (UTC), so it cannot be back-dated to fill at old marks.

Temporary sleeves and registry, the INST fixture of tests/test_nightshift.py, no live data.
"""
from __future__ import annotations

import csv
from datetime import date

import pytest
import yaml

from lab import book as LB

INST = {"US10Y": {"instrument": "US10Y", "kind": "yield", "unit": "%", "frequency": "daily"},
        "IT-DE": {"instrument": "IT-DE", "kind": "spread", "unit": "bp", "frequency": "monthly"}}

TODAY = date(2026, 12, 25)


def _sleeve(sid="L001", **kw):
    s = {"id": sid, "title": "t", "launched": "2026-12-25", "retire_on": "2027-06-25", "nominated_by": "explorer",
         "exploration_variants": ["V1"], "opposition": {"p_works": 40, "summary": "case", "model": "m"},
         "rules": "hold", "kind": "static", "instrument": "US10Y", "direction": "long", "stop": 4.5,
         "risk_pct": 0.5}
    s.update(kw)
    return s


def _setup(tmp_path, **kw):
    root, reg = tmp_path / "sleeves", tmp_path / "registry.csv"
    root.mkdir()
    (root / "L001.yaml").write_text(yaml.safe_dump(_sleeve(**kw)))
    return root, reg


def test_q050_backdated_launch_is_refused_and_writes_nothing(tmp_path):
    root, reg = _setup(tmp_path, launched="2026-11-01", retire_on="2027-05-01")
    with pytest.raises(ValueError) as ei:
        LB.launch("L001", TODAY, root, reg, INST)
    msg = str(ei.value)
    assert "launched" in msg and "2026-11-01" in msg and "2026-12-25" in msg and "UTC" in msg, msg
    assert LB.registry(reg) == []


def test_q050_future_dated_launch_is_refused(tmp_path):
    root, reg = _setup(tmp_path, launched="2026-12-26", retire_on="2027-06-26")
    with pytest.raises(ValueError) as ei:
        LB.launch("L001", TODAY, root, reg, INST)
    msg = str(ei.value)
    assert "2026-12-26" in msg and "2026-12-25" in msg and "UTC" in msg, msg
    assert LB.registry(reg) == []


def test_q050_launch_on_the_launched_day_still_works(tmp_path):
    root, reg = _setup(tmp_path)
    row = LB.launch("L001", TODAY, root, reg, INST)
    assert row["launched"] == "2026-12-25"
    assert [r["id"] for r in LB.registry(reg)] == ["L001"]
    assert LB.check_frozen(LB.sleeves(root), LB.registry(reg)) == []


def _backdated_registry(tmp_path):
    """A registry row dated the launch day for a sleeve whose yaml says it launched earlier (as the old code allowed)."""
    root, reg = _setup(tmp_path, launched="2026-11-01", retire_on="2027-05-01")
    p = root / "L001.yaml"
    with reg.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=LB.REG_COLS)
        w.writeheader()
        w.writerow({"id": "L001", "launched": "2026-12-25", "sha256": LB.sha256(p), "file": "lab/sleeves/L001.yaml"})
    return root, reg


def test_q050_registry_yaml_date_mismatch_is_reported(tmp_path):
    root, reg = _backdated_registry(tmp_path)
    errs = LB.check_frozen(LB.sleeves(root), LB.registry(reg))
    assert errs and any("L001" in e and "2026-11-01" in e and "2026-12-25" in e for e in errs), errs


def test_q050_build_shows_no_pnl_for_a_mismatched_sleeve(tmp_path, monkeypatch):
    root, reg = _backdated_registry(tmp_path)
    marks = [{"instrument": "US10Y", "date": d, "value": v, "frequency": "daily", "fetched_at": f"{d}T12:00:00+00:00",
              "note": ""} for d, v in [("2026-11-02", "4.0"), ("2026-11-20", "3.8"), ("2026-12-24", "3.7")]]
    import ledger.marks as LM
    monkeypatch.setattr(LB, "registry", lambda path=reg: list(csv.DictReader(reg.open(newline="", encoding="utf-8"))))
    monkeypatch.setattr(LB, "sleeves", lambda r=root: [(p, LB.load_sleeve(p)) for p in sorted(root.glob("L*.yaml"))])
    monkeypatch.setattr(LB, "_instruments", lambda: INST)
    monkeypatch.setattr(LM, "read_marks", lambda *a, **k: marks)
    lb = LB.build(TODAY)
    assert any("L001" in e for e in lb["errors"]), lb["errors"]
    assert lb["series"] == [], lb["series"]
    assert all(s["id"] != "L001" or (not s["series"] and s["pnl_pct"] == 0.0) for s in lb["sleeves"]), lb["sleeves"]
