"""Chat 04's safety review of chat 03's scripts/norgate_reexport.py (979578b0). Findings in
docs/manhattan/NORGATE_REEXPORT_REVIEW.md.

R1-R3 were fixed by chat 03 in 167450f6, so these are plain regression tests. The module skips where the script
is absent (this branch)."""
from __future__ import annotations

import importlib.util
import re
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "norgate_reexport.py"
if not SCRIPT.exists():
    pytest.skip("chat 03's norgate_reexport.py is not on this branch", allow_module_level=True)
_spec = importlib.util.spec_from_file_location("norgate_reexport_review", SCRIPT)
NR = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(NR)


def test_r1_the_push_disables_the_credential_helper(tmp_path, monkeypatch):
    """docs/infra/norgate_pipeline.md: the token reaches git through GIT_ASKPASS 'with credential.helper disabled, so
    the token is never written to disk'. The push (and the pull) must carry ``-c credential.helper=``. Recorded on a
    real call: a local repository with no remote, so the push itself fails after the command is built."""
    repo = tmp_path / "em-macro-data"
    (repo / "norgate").mkdir(parents=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(repo)], check=True)
    subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit",
                    "-q", "--allow-empty", "-m", "init"], check=True)
    out, meta = tmp_path / "x", tmp_path / "x_metadata"
    for d in (out, meta):
        d.mkdir()
        (d / "f.txt").write_text("synthetic\n")
    seen, real = [], subprocess.run

    def record(cmd, *a, **k):
        seen.append([str(c) for c in cmd])
        return real(cmd, *a, **k)
    monkeypatch.setattr(NR.subprocess, "run", record)
    monkeypatch.setenv("GIT_AUTHOR_NAME", "t")
    monkeypatch.setenv("GIT_AUTHOR_EMAIL", "t@example.invalid")
    monkeypatch.setenv("GIT_COMMITTER_NAME", "t")
    monkeypatch.setenv("GIT_COMMITTER_EMAIL", "t@example.invalid")
    with pytest.raises(NR.Stop):
        NR.offer_push(out, meta, "x", repo, NR.Log(None), ask=lambda _: "y")
    pushes = [c for c in seen if "push" in c]
    assert pushes and all("credential.helper=" in c for c in pushes), pushes


class _ND:
    def status(self):
        return True

    def last_database_update_time(self, db):
        import datetime as dt
        return dt.date.today().isoformat()


@pytest.mark.parametrize("bad", ["..", "../x", "/tmp/elsewhere", "2026-12_additions/../.."])
def test_r2_a_name_that_leaves_the_export_root_is_refused_first(tmp_path, capsys, bad):
    rc = NR.main(["--name", bad, "--out-root", str(tmp_path / "root"), "--data-repo", str(tmp_path / "repo"),
                  "--dry-run"], nd=_ND(), free_gb=lambda p: 100.0)
    out = capsys.readouterr().out
    stopped = [x for x in out.splitlines() if x.startswith("STOPPED:")]
    assert rc == 1 and stopped and "--name" in stopped[0]


def test_r3_no_answer_at_the_prompt_is_a_no_and_cleans_up(tmp_path):
    """EOF at the prompt (no terminal, a closed pipe). Ctrl-C (KeyboardInterrupt) takes the same path; it is not raised
    here, because pytest would stop the whole session."""
    exc = EOFError
    repo = tmp_path / "em-macro-data"
    (repo / "norgate").mkdir(parents=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(repo)], check=True)
    out, meta = tmp_path / "x", tmp_path / "x_metadata"
    for d in (out, meta):
        d.mkdir()
        (d / "f.txt").write_text("synthetic\n")

    def ask(_):
        raise exc

    pushed = NR.offer_push(out, meta, "x", repo, NR.Log(None), ask=ask)
    assert pushed is False
    assert not (repo / "norgate" / "x").exists() and not (repo / "norgate" / "x_metadata").exists()
    assert subprocess.run(["git", "-C", str(repo), "status", "--porcelain"], capture_output=True,
                          text=True).stdout.strip() == ""
