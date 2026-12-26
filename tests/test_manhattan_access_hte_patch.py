"""The unapplied runner and access patches stay applicable in their adoption order (master, 23 December 2026), on a
copy of the files they touch (nothing in the repository changes):

    1. access-startup-state.patch      (C9 start-up windows)
    2. runner-eprocess-step.patch      (the weekly e-process step; G0's counts["series"])
    3. runner-forward-capture.patch    (the screen's declared sources, forward)
    4. access-hte-observation.patch    (chat 01's HTE forward observations)

With all four applied, the startup-state, HTE access, runner, attempts, e-process, blinding and binding-access tests
pass (301 on 23 December 2026, checked in a scratch worktree); patch 2 alone on main fails (its import context
expects patch 1), and patch 1 alone leaves G0 red (counts["series"] comes from patch 2)."""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DRAFTS = ROOT / "docs" / "manhattan" / "ops" / "drafts"
ORDER = ("access-startup-state.patch", "runner-eprocess-step.patch", "runner-forward-capture.patch",
         "access-hte-observation.patch")
FILES = ("manhattan/access.py", "manhattan/attempts.py", "manhattan/ops/startup_state.py", "manhattan/ops/runner.py",
         "manhattan/ops/blinding.py", "tests/test_manhattan_ops_runner.py")


def test_the_four_patches_apply_in_adoption_order(tmp_path):
    for f in FILES:
        (tmp_path / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / f, tmp_path / f)
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    for patch in ORDER:
        r = subprocess.run(["git", "apply", str(DRAFTS / patch)], cwd=tmp_path, capture_output=True, text=True)
        assert r.returncode == 0, (patch, r.stderr)
    access = (tmp_path / "manhattan/access.py").read_text()
    runner = (tmp_path / "manhattan/ops/runner.py").read_text()
    assert 'FORWARD_KINDS = ("forward_observation", "hte_forward_observation")' in access
    assert "def run_bound_hte(" in access and "hte_forward.plan" in access
    assert "forward_capture as FC" in runner and "eprocess_step as ES" in runner
