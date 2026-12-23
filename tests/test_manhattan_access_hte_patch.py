"""The unapplied access patches stay applicable in their adoption order (master, 23 December 2026): first
docs/manhattan/ops/drafts/access-startup-state.patch, then access-hte-observation.patch (chat 01's HTE forward
observations). Checked on a copy of the files they touch; nothing in the repository changes."""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DRAFTS = ROOT / "docs" / "manhattan" / "ops" / "drafts"
FILES = ("manhattan/access.py", "manhattan/attempts.py", "manhattan/ops/startup_state.py", "manhattan/ops/runner.py")


def test_the_hte_access_patch_applies_after_the_startup_state_patch(tmp_path):
    for f in FILES:
        (tmp_path / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / f, tmp_path / f)
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    for patch in ("access-startup-state.patch", "access-hte-observation.patch"):
        r = subprocess.run(["git", "apply", str(DRAFTS / patch)], cwd=tmp_path, capture_output=True, text=True)
        assert r.returncode == 0, (patch, r.stderr)
    text = (tmp_path / "manhattan/access.py").read_text()
    assert 'FORWARD_KINDS = ("forward_observation", "hte_forward_observation")' in text
    assert "def run_bound_hte(" in text and "hte_forward.plan" in text
