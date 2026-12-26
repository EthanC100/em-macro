"""scripts/norgate_reexport.py: the one-command Norgate re-export, with norgatedata, the export and the check mocked
(NDU is not available here) and a real local git remote standing in for em-macro-data. No Norgate data anywhere."""
from __future__ import annotations

import datetime as dt
import importlib.util
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

SPEC = importlib.util.spec_from_file_location("norgate_reexport",
                                              Path(__file__).parents[1] / "scripts" / "norgate_reexport.py")
R = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(R)
TODAY = dt.date(2026, 12, 23)


class FakeND:
    def __init__(self, up=True, updated="2026-12-22 21:00:00"):
        self.up, self.updated = up, updated

    def status(self):
        if self.up is None:
            raise SystemExit(1)                                    # norgatedata sys.exits when NDU is closed
        return self.up

    def last_database_update_time(self, db):
        assert db == "Futures"
        return self.updated


def _git(*a, cwd=None):
    return subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True, text=True).stdout


@pytest.fixture
def world(tmp_path):
    remote = tmp_path / "remote" / "em-macro-data.git"
    remote.parent.mkdir()
    _git("init", "-q", "--bare", "-b", "main", str(remote))
    repo = tmp_path / "em-macro-data"
    _git("clone", "-q", str(remote), str(repo))
    _git("-C", str(repo), "config", "user.email", "t@example.invalid")
    _git("-C", str(repo), "config", "user.name", "t")
    (repo / "norgate" / "2026-11_futures").mkdir(parents=True)
    (repo / "norgate" / "2026-11_futures" / "manifest.csv").write_text("x\n")
    _git("-C", str(repo), "add", "-A")
    _git("-C", str(repo), "commit", "-q", "-m", "november")
    _git("-C", str(repo), "push", "-q", "origin", "HEAD:main")
    return SimpleNamespace(root=tmp_path / "exports", repo=repo, remote=remote)


def _runner(calls, fail=None):
    def run(cmd):
        calls.append(cmd)
        command, out = cmd[3], Path(cmd[cmd.index("--out") + 1])
        (out / "contracts" / "ZT").mkdir(parents=True)
        (out / "contracts" / "ZT" / "ZT-2027H.csv").write_text("date,open,high,low,close,volume,open_interest\n")
        return SimpleNamespace(returncode=1 if command == fail else 0, stdout=f"ZT OK ({command})\n")
    return run


def _pass(out, meta, markets):
    return {"fix": [], "note": ["LBR starts in 2022"], "ok": ["ZT: 1 contracts"], "passed": True}


def _main(world, *extra, nd=None, runner=None, checker=_pass, answer="n"):
    calls = []
    rc = R.main(["--out-root", str(world.root), "--data-repo", str(world.repo), *extra], nd=nd or FakeND(),
                runner=runner or _runner(calls), checker=checker, ask=lambda prompt: answer, today=TODAY,
                free_gb=lambda p: 50.0)
    return rc, calls


def _log(world, name="2026-12_additions"):
    return (world.root / f"{name}_reexport_log.txt").read_text()


def test_a_declined_push_leaves_the_clone_as_it_was(world):
    head = _git("-C", str(world.repo), "rev-parse", "HEAD")
    rc, calls = _main(world, answer="")
    assert rc == 0
    assert [c[3] for c in calls] == ["all", "metadata"] and calls[0][4:6] == ["--markets", "additions"]
    assert calls[0][-1] == str(world.root / "2026-12_additions")
    assert calls[1][-1] == str(world.root / "2026-12_additions_metadata")
    assert _git("-C", str(world.repo), "rev-parse", "HEAD") == head
    assert not _git("-C", str(world.repo), "status", "--porcelain").strip()
    assert not (world.repo / "norgate" / "2026-12_additions").exists()
    log = _log(world)
    assert "PASS" in log and "Not pushed" in log and "answer: (none)" in log


def test_y_commits_and_pushes_both_folders_and_never_touches_november(world):
    rc, _ = _main(world, answer="y")
    assert rc == 0
    files = _git("--git-dir", str(world.remote), "ls-tree", "-r", "--name-only", "main").split()
    assert "norgate/2026-12_additions/contracts/ZT/ZT-2027H.csv" in files
    assert "norgate/2026-12_additions_metadata/contracts/ZT/ZT-2027H.csv" in files
    assert "norgate/2026-11_futures/manifest.csv" in files
    assert "pushed:" in _log(world)


def test_a_failed_check_stops_before_any_prompt_or_copy(world):
    asked = []

    def fail(out, meta, markets):
        return {"fix": ["ZT: 3 contract files have no rows: re-run the export"], "note": [], "ok": [], "passed": False}
    rc = R.main(["--out-root", str(world.root), "--data-repo", str(world.repo)], nd=FakeND(), runner=_runner([]),
                checker=fail, ask=lambda p: asked.append(p) or "y", today=TODAY, free_gb=lambda p: 50.0)
    assert rc == 1 and not asked
    assert not (world.repo / "norgate" / "2026-12_additions").exists()
    log = _log(world)
    assert "FIX   ZT: 3 contract files have no rows" in log and "STOPPED: FAIL" in log


def test_dry_run_runs_the_preflight_only(world):
    calls = []
    rc, _ = _main(world, "--dry-run", runner=_runner(calls))
    assert rc == 0 and not calls
    assert not (world.root / "2026-12_additions").exists()
    assert not (world.root / "2026-12_additions_reexport_log.txt").exists()


@pytest.mark.parametrize("nd,msg", [(FakeND(up=False), "not reachable"), (FakeND(up=None), "not reachable"),
                                    (FakeND(updated="2026-12-10 21:00:00"), "more than 4 days ago")])
def test_preflight_refuses_ndu_problems(world, nd, msg):
    calls = []
    rc, _ = _main(world, nd=nd, runner=_runner(calls))
    assert rc == 1 and not calls and msg in _log(world)


def test_preflight_refuses_missing_norgatedata(world, monkeypatch):
    monkeypatch.setattr(R, "_norgatedata", lambda: None)
    rc = R.main(["--out-root", str(world.root), "--data-repo", str(world.repo)], runner=_runner([]), checker=_pass,
                ask=lambda p: "n", today=TODAY, free_gb=lambda p: 50.0)
    assert rc == 1 and "pip install norgatedata" in _log(world)


def test_preflight_refuses_a_dirty_clone_low_disk_and_existing_folders(world):
    (world.repo / "stray.txt").write_text("x")
    rc, calls = _main(world)
    assert rc == 1 and not calls and "uncommitted changes" in _log(world)
    (world.repo / "stray.txt").unlink()
    rc = R.main(["--out-root", str(world.root), "--data-repo", str(world.repo)], nd=FakeND(), runner=_runner([]),
                checker=_pass, ask=lambda p: "n", today=TODAY, free_gb=lambda p: 1.0)
    assert rc == 1 and "GB free" in _log(world)
    rc, _ = _main(world, "--name", "2026-11_futures")
    assert rc == 1 and "November folder" in _log(world, "2026-11_futures")
    (world.repo / "norgate" / "2026-12_additions").mkdir()
    (world.repo / "norgate" / "2026-12_additions" / "a").write_text("x")
    _git("-C", str(world.repo), "add", "-A")
    _git("-C", str(world.repo), "commit", "-q", "-m", "earlier")
    _git("-C", str(world.repo), "push", "-q", "origin", "HEAD:main")
    rc, _ = _main(world)
    assert rc == 1 and "never overwrites" in _log(world)


def test_preflight_refuses_a_wrong_or_missing_clone(world, tmp_path):
    rc = R.main(["--out-root", str(world.root), "--data-repo", str(tmp_path / "nowhere")], nd=FakeND(),
                runner=_runner([]), checker=_pass, ask=lambda p: "n", today=TODAY, free_gb=lambda p: 50.0)
    assert rc == 1 and "No em-macro-data clone" in _log(world)
    other = tmp_path / "other"
    _git("init", "-q", "-b", "main", str(other))
    _git("-C", str(other), "remote", "add", "origin", "https://github.com/x/something-else.git")
    rc = R.main(["--out-root", str(world.root), "--data-repo", str(other)], nd=FakeND(), runner=_runner([]),
                checker=_pass, ask=lambda p: "n", today=TODAY, free_gb=lambda p: 50.0)
    assert rc == 1 and "is not the em-macro-data clone" in _log(world)


def test_output_inside_the_public_repository_is_refused(world, tmp_path):
    pub = tmp_path / "em-macro"
    _git("init", "-q", "-b", "main", str(pub))
    _git("-C", str(pub), "remote", "add", "origin", "https://github.com/EthanC100/em-macro.git")
    root = pub / "exports"
    rc = R.main(["--out-root", str(root), "--data-repo", str(world.repo)], nd=FakeND(), runner=_runner([]),
                checker=_pass, ask=lambda p: "y", today=TODAY, free_gb=lambda p: 50.0)
    assert rc == 1
    assert "inside the public em-macro repository" in (root / "2026-12_additions_reexport_log.txt").read_text()


def test_an_export_error_stops_the_run(world):
    calls = []
    rc, _ = _main(world, runner=_runner(calls, fail="metadata"))
    assert rc == 1 and [c[3] for c in calls] == ["all", "metadata"]
    assert "norgate_export.py metadata stopped" in _log(world)


# ---- chat 04's review of 979578b0 (R1-R4)

def test_r1_every_remote_git_call_disables_the_credential_helper(world, monkeypatch):
    seen = []
    real = subprocess.run

    def spy(cmd, *a, **k):
        if cmd and str(cmd[0]).endswith("git") or (cmd and "git" in Path(str(cmd[0])).name):
            seen.append(list(cmd))
        return real(cmd, *a, **k)
    monkeypatch.setattr(R.subprocess, "run", spy)
    rc, _ = _main(world, answer="y")
    assert rc == 0
    remote = [c for c in seen if {"pull", "push", "fetch", "ls-remote"} & set(c)]
    assert {next(x for x in c if x in ("pull", "push", "fetch", "ls-remote")) for c in remote} == {"pull", "push"}
    for c in remote:
        i = c.index("-c")
        assert c[i + 1] == "credential.helper=" and i < c.index(next(x for x in c if x in ("pull", "push")))


@pytest.mark.parametrize("bad", ["../2026-12_x", "2026-12_Additions", "2026-12", "x_additions", "2026-12_a/b",
                                 "2026-12_a\\..\\b", "C:/x", ""])
def test_r2_name_is_validated_before_anything(world, bad, capsys):
    calls = []
    rc, _ = _main(world, "--name", bad, runner=_runner(calls))
    assert rc == 1 and not calls and "STOPPED: --name" in capsys.readouterr().out
    assert not world.root.exists()                                              # nothing created


def test_r2_rmtree_refuses_paths_outside_their_root(tmp_path):
    root = tmp_path / "exports"
    (root / "a").mkdir(parents=True)
    victim = tmp_path / "keep"
    victim.mkdir()
    for bad in (victim, root, root / ".." / "keep", tmp_path):
        with pytest.raises(R.Stop, match="Refusing to delete"):
            R.safe_rmtree(bad, root)
    assert victim.exists()
    R.safe_rmtree(root / "a", root)
    assert not (root / "a").exists()


@pytest.mark.parametrize("exc", [EOFError, KeyboardInterrupt])
def test_r3_no_answer_at_the_prompt_is_no_with_full_cleanup(world, exc):
    head = _git("-C", str(world.repo), "rev-parse", "HEAD")

    def ask(prompt):
        raise exc()
    rc = R.main(["--out-root", str(world.root), "--data-repo", str(world.repo)], nd=FakeND(), runner=_runner([]),
                checker=_pass, ask=ask, today=TODAY, free_gb=lambda p: 50.0)
    assert rc == 0
    assert _git("-C", str(world.repo), "rev-parse", "HEAD") == head
    assert not _git("-C", str(world.repo), "status", "--porcelain").strip()
    assert not (world.repo / "norgate" / "2026-12_additions").exists() and "Not pushed" in _log(world)


def test_r4_git_is_resolved_explicitly_or_stops(world, monkeypatch, tmp_path):
    monkeypatch.setattr(R, "_GIT", [])
    monkeypatch.setattr(R.shutil, "which", lambda name: None)
    monkeypatch.setattr(R, "WINDOWS_GIT", tmp_path / "no" / "git.exe")
    calls = []
    rc, _ = _main(world, runner=_runner(calls))
    assert rc == 1 and not calls and "git is not installed here" in _log(world)
    fake = tmp_path / "Git" / "cmd" / "git.exe"
    fake.parent.mkdir(parents=True)
    fake.write_text("")
    monkeypatch.setattr(R, "WINDOWS_GIT", fake)
    monkeypatch.setattr(R, "_GIT", [])
    assert R.git_exe() == str(fake)                                           # the Git for Windows default
    monkeypatch.setattr(R, "_GIT", [])
    monkeypatch.setattr(R.shutil, "which", lambda name: "/usr/bin/git")
    assert R.git_exe() == "/usr/bin/git"
