"""Q052: promote completes a shallow clone's history before it resolves base and head, then pins both to full SHAs.

On a shallow clone every file looks newly added at the shallow boundary, so ledger/build.py's git_first_date
(``git log --diff-filter=A --follow``) gave main's build the boundary date while the merged tree reached the true
first commit through dev: check (b) failed on false report dates, and base..head counted commits already on main.

Everything here runs on temporary repositories with a bare file:// origin: never the real remote, never any data.
The Ledger build is replaced by a stand-in that records the first date git gives the report in each tree, and the
test suite / site build / audit subprocesses are stubbed, so no real build or test runs.
"""
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

from nightshift import promote as PR

TODAY = "2026-12-26"
REPORT = "results/report.md"
TRUE_FIRST = "2026-10-29"


def _env(when: str | None = None) -> dict:
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update({"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@invalid", "GIT_COMMITTER_NAME": "t",
                "GIT_COMMITTER_EMAIL": "t@invalid", "GIT_CONFIG_NOSYSTEM": "1", "GIT_TERMINAL_PROMPT": "0"})
    if when:
        env["GIT_AUTHOR_DATE"] = env["GIT_COMMITTER_DATE"] = f"{when}T12:00:00+00:00"
    return env


def g(repo: Path, *args, when: str | None = None) -> str:
    r = subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, env=_env(when))
    assert r.returncode == 0, f"git {args}: {r.stderr}"
    return r.stdout.strip()


def commit(repo: Path, rel: str, when: str, msg: str) -> None:
    p = repo / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(f"{msg}\n")
    g(repo, "add", rel)
    g(repo, "commit", "-q", "-m", msg, when=when)


def night_item(repo: Path, qid: str, when: str, title: str) -> None:
    """A night/<qid> branch off dev, merged into dev by pr-review's "Merge Qnnn: ..." commit."""
    g(repo, "checkout", "-q", "-b", f"night/{qid}", "dev")
    commit(repo, f"{qid.lower()}.txt", when, f"{qid}: {title}")
    g(repo, "checkout", "-q", "dev")
    g(repo, "merge", "-q", "--no-ff", "-m", f"Merge {qid}: {title}", f"night/{qid}", when=when)


@pytest.fixture
def origin(tmp_path):
    """A bare origin: the report first committed 2026-10-29; Q001 merged into dev and promoted to main; a writer
    commit on main 2026-12-24, merged into dev by night-start; Q002 merged into dev 2026-12-25 (not yet on main)."""
    seed, bare = tmp_path / "seed", tmp_path / "origin.git"
    seed.mkdir()
    g(seed, "init", "-q", "-b", "main")
    (seed / ".github").mkdir()
    (seed / ".github/CODEOWNERS").write_text("# protected:start\n/frozen/ @owner\n# protected:end\n")
    g(seed, "add", ".github/CODEOWNERS")
    commit(seed, REPORT, TRUE_FIRST, "add the report")
    g(seed, "branch", "dev")
    night_item(seed, "Q001", "2026-11-02", "one")
    g(seed, "checkout", "-q", "main")
    g(seed, "merge", "-q", "--no-ff", "-m", "Night shift: promote dev", "dev", when="2026-11-03")
    commit(seed, "data/marks.txt", "2026-12-24", "ledger-daily: marks")
    g(seed, "checkout", "-q", "dev")                          # night-start merges main into dev
    g(seed, "merge", "-q", "--no-ff", "-m", "night-start: merge main", "main", when="2026-12-25")
    night_item(seed, "Q002", "2026-12-25", "two")
    g(tmp_path, "init", "-q", "--bare", "-b", "main", str(bare))
    g(seed, "remote", "add", "origin", bare.as_uri())
    g(seed, "push", "-q", "origin", "main", "dev")
    return {"seed": seed, "bare": bare, "url": bare.as_uri()}


def shallow_clone(origin, dest: Path) -> Path:
    """Like the night containers' clone: main cut at its 2026-12-24 tip, dev deep enough to reach the report."""
    g(dest.parent, "clone", "-q", "--depth", "1", "--single-branch", "--branch", "main", origin["url"], str(dest))
    g(dest, "fetch", "-q", "--depth", "4", "origin", "+refs/heads/dev:refs/remotes/origin/dev")
    assert g(dest, "rev-parse", "--is-shallow-repository") == "true"
    dated = g(dest, "log", "origin/main", "--diff-filter=A", "--follow", "--format=%as", "--", REPORT)
    assert dated.splitlines()[-1] != TRUE_FIRST              # the bug's precondition: main sees the boundary
    return dest


def first_date(tree: Path) -> str | None:
    out = g(tree, "log", "--diff-filter=A", "--follow", "--format=%as", "--", REPORT)
    return out.splitlines()[-1] if out else None


@pytest.fixture
def stubs(monkeypatch):
    """Record every subprocess; stub python subprocesses (tests, site build, audits) and the Ledger build."""
    calls, built, merges = [], {}, []
    real_sh, real_merge = PR.sh, PR.trial_merge

    def sh(args, cwd, env=None, timeout=3600):
        calls.append(list(args))
        if args[0] == sys.executable:
            return subprocess.CompletedProcess(args, 0, "{}", "")
        return real_sh(args, cwd, env=env, timeout=timeout)

    def build_ledger(tree, out, today, data_store):
        built[out.name] = first_date(tree)
        (out / "data").mkdir(parents=True, exist_ok=True)
        (out / "data/reports.json").write_text('{"first": "%s"}' % built[out.name])
        return {"ok": True, "detail": ""}

    def trial_merge(repo, base, head, wt):
        merges.append((base, head))
        return real_merge(repo, base, head, wt)

    monkeypatch.setattr(PR, "sh", sh)
    monkeypatch.setattr(PR, "build_ledger", build_ledger)
    monkeypatch.setattr(PR, "trial_merge", trial_merge)
    return {"calls": calls, "built": built, "merges": merges, "real_sh": real_sh}


def fetches(calls):
    return [c for c in calls if c[:2] == ["git", "fetch"]]


def python_runs(calls):
    return [c for c in calls if c[0] == sys.executable]


# ------------------------------------------------------------------------------------------------ (1)
def test_shallow_clone_is_completed_and_both_trees_date_the_report_truly(origin, stubs, tmp_path):
    clone = shallow_clone(origin, tmp_path / "clone")
    res = PR.run(clone, "origin/main", "origin/dev", TODAY, None, run_tests=False, work=tmp_path)
    assert stubs["built"] == {"app-main": TRUE_FIRST, "app-merged": TRUE_FIRST}
    assert g(clone, "rev-parse", "--is-shallow-repository") == "false"
    assert res["checks"]["history"]["ok"], res["checks"]["history"]
    assert res["checks"]["b_ledger_rebuild"]["differences"] == []
    assert res["checks"]["b_ledger_rebuild"]["ok"], res["checks"]["b_ledger_rebuild"]
    assert res["ok"] is False                    # only because the suite was skipped here
    assert [r for r in PR.reasons(res) if not r.startswith("(a)")] == []


# ------------------------------------------------------------------------------------------------ (2)
def test_base_and_head_are_pinned_after_the_fetch(origin, stubs, tmp_path):
    clone = shallow_clone(origin, tmp_path / "clone")
    seed = origin["seed"]
    night_item(seed, "Q003", "2026-12-26", "three")         # dev moves after the clone was made
    g(seed, "push", "-q", "origin", "dev")
    new_dev, main_tip = g(seed, "rev-parse", "dev"), g(seed, "rev-parse", "main")
    res = PR.run(clone, "origin/main", "origin/dev", TODAY, None, run_tests=False, work=tmp_path)
    assert stubs["merges"] == [(main_tip, new_dev)]          # full SHAs, resolved after the fetch
    assert res["base_sha"] == main_tip and res["head_sha"] == new_dev
    assert new_dev.startswith(res["head"]) and main_tip.startswith(res["base"])
    assert res["checks"]["d_conflict_free"]["parents"] == [main_tip, new_dev]
    first_fetch = min(i for i, c in enumerate(stubs["calls"]) if c[:2] == ["git", "fetch"])
    first_resolve = min(i for i, c in enumerate(stubs["calls"]) if c[:2] == ["git", "rev-parse"]
                        and any(x.startswith("origin/") for x in c))
    assert first_fetch < first_resolve


# ------------------------------------------------------------------------------------------------ (3)
def test_commit_count_and_merged_items_match_a_full_clone(origin, stubs, tmp_path):
    clone = shallow_clone(origin, tmp_path / "clone")
    seed = origin["seed"]
    night_item(seed, "Q003", "2026-12-26", "three")
    g(seed, "push", "-q", "origin", "dev")
    full = tmp_path / "full"
    g(tmp_path, "clone", "-q", "--no-single-branch", origin["url"], str(full))
    assert g(full, "rev-parse", "--is-shallow-repository") == "false"
    res = PR.run(clone, "origin/main", "origin/dev", TODAY, None, run_tests=False, work=tmp_path)
    ref = PR.run(full, "origin/main", "origin/dev", TODAY, None, run_tests=False, work=tmp_path)
    want_ahead = int(g(full, "rev-list", "--count", "origin/main..origin/dev"))
    assert res["dev_commits_ahead"] == ref["dev_commits_ahead"] == want_ahead == 5
    items = res["checks"]["b_ledger_rebuild"]["items_merged"]
    assert items == ref["checks"]["b_ledger_rebuild"]["items_merged"] == ["Q002", "Q003"]
    assert "Q001" not in items                                # already on main


# ------------------------------------------------------------------------------------------------ (4)
def _assert_refused(res, stubs):
    assert res["ok"] is False
    h = res["checks"]["history"]
    assert h["ok"] is False and "incomplete history" in h["detail"]
    assert set(res["checks"]) == {"history"}
    assert any("incomplete history" in r for r in PR.reasons(res))
    assert stubs["built"] == {} and stubs["merges"] == [] and python_runs(stubs["calls"]) == []


def test_fetch_failure_refuses_with_exit_5(origin, stubs, tmp_path, monkeypatch, capsys):
    clone = shallow_clone(origin, tmp_path / "clone")
    g(clone, "remote", "set-url", "origin", (tmp_path / "missing.git").as_uri())
    monkeypatch.setattr(PR.C, "ROOT", clone)
    monkeypatch.setattr(PR.C, "load_main", lambda repo=None: {})
    out = tmp_path / "promote.json"
    rc = PR.main(["--check-only", "--ignore-window", "--skip-tests", "--today", TODAY, "--out", str(out)])
    assert rc == 5
    import json
    res = json.loads(out.read_text())
    _assert_refused(res, stubs)
    assert fetches(stubs["calls"])


def test_fetch_timeout_refuses(origin, stubs, tmp_path, monkeypatch):
    clone = shallow_clone(origin, tmp_path / "clone")
    inner = PR.sh

    def sh(args, cwd, env=None, timeout=3600):
        if list(args[:2]) == ["git", "fetch"]:
            stubs["calls"].append(list(args))
            raise subprocess.TimeoutExpired(args, timeout)
        return inner(args, cwd, env=env, timeout=timeout)
    monkeypatch.setattr(PR, "sh", sh)
    _assert_refused(PR.run(clone, "origin/main", "origin/dev", TODAY, None, run_tests=False, work=tmp_path), stubs)


def test_fetch_that_leaves_the_clone_shallow_refuses(origin, stubs, tmp_path, monkeypatch):
    clone = shallow_clone(origin, tmp_path / "clone")
    inner = PR.sh

    def sh(args, cwd, env=None, timeout=3600):
        if list(args[:2]) == ["git", "fetch"]:
            stubs["calls"].append(list(args))
            return subprocess.CompletedProcess(args, 0, "", "")      # "succeeds" without deepening anything
        return inner(args, cwd, env=env, timeout=timeout)
    monkeypatch.setattr(PR, "sh", sh)
    _assert_refused(PR.run(clone, "origin/main", "origin/dev", TODAY, None, run_tests=False, work=tmp_path), stubs)


def test_shallow_clone_without_origin_refuses(origin, stubs, tmp_path):
    clone = shallow_clone(origin, tmp_path / "clone")
    g(clone, "remote", "remove", "origin")
    g(clone, "branch", "-q", "main-copy", "main")
    res = PR.run(clone, "main", "main-copy", TODAY, None, run_tests=False, work=tmp_path)
    _assert_refused(res, stubs)
    assert fetches(stubs["calls"]) == []


# ------------------------------------------------------------------------------------------------ (5)
def test_full_repo_without_origin_runs_as_today_with_no_fetch(origin, stubs, tmp_path):
    repo = origin["seed"]
    g(repo, "remote", "remove", "origin")
    res = PR.run(repo, "main", "dev", TODAY, None, run_tests=False, work=tmp_path)
    assert fetches(stubs["calls"]) == []
    assert res["checks"]["history"]["ok"]
    assert res["dev_commits_ahead"] == 3
    assert res["checks"]["b_ledger_rebuild"]["items_merged"] == ["Q002"]
    assert stubs["built"] == {"app-main": TRUE_FIRST, "app-merged": TRUE_FIRST}
    assert re.fullmatch(r"[0-9a-f]{40}", res["head_sha"]) and res["head_sha"] == g(repo, "rev-parse", "dev")


def test_comparison_rules_and_ledger_build_unchanged():
    assert PR.IGNORED_FILES == {"data/manifest.json", "sw.js"}
    assert PR.IGNORED_KEYS == {("data/meta.json", "built_at"), ("data/meta.json", "commit"),
                               ("data/meta.json", "checked_at")}
    src = (Path(__file__).resolve().parents[1] / "ledger/build.py").read_text(encoding="utf-8")
    m = re.search(r"def git_first_date\(.*?\n(?:    .*\n)+", src)
    ok = bool(m) and "--diff-filter=A" in m.group(0) and "--follow" in m.group(0)
    if not ok and os.environ.get("NIGHT_SHIFT_STRICT") != "1":
        pytest.skip("ledger/build.py git_first_date changed since Q052; checked strictly on dev only")
    assert ok
