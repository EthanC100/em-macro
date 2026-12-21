"""scripts/manhattan_real_screen.py: real mode refuses at preflight while the owner switch is off (no work done).
The full rehearsal is run by hand (REAL_DATA.md section 6.1); it takes minutes and is not part of the suite."""
from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _mod():
    spec = importlib.util.spec_from_file_location("real_screen", ROOT / "scripts" / "manhattan_real_screen.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_real_mode_refuses_while_the_switch_is_off(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENBLAS_NUM_THREADS", "1")
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    m = _mod()
    with pytest.raises(SystemExit, match="owner switch is off"):
        m.main(["--root", str(tmp_path / "r"), "--target", "100", "--workers", "1"])
    assert not (tmp_path / "r" / "store").exists() and not (tmp_path / "r" / "snapshot").exists()  # nothing done


def test_preflight_refuses_a_root_inside_the_repository_and_github_actions(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENBLAS_NUM_THREADS", "1")
    m = _mod()
    with pytest.raises(SystemExit, match="inside the repository"):
        m.main(["--rehearsal", "--root", str(ROOT / "results" / "x_rehearsal"), "--target", "100"])
    assert not (ROOT / "results" / "x_rehearsal").exists()                 # not even created
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    with pytest.raises(SystemExit, match="GitHub Actions"):
        m.main(["--rehearsal", "--root", str(tmp_path / "r2"), "--target", "100"])
