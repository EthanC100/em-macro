"""Registration binding: the merged pull request is the one that froze this batch (readiness item R04, N2 finding 1).

``runner register`` takes the pull request's ``merged_at`` from the GitHub API as one source of the registration
time R. Before this module, any merged pull request's time could set R, including an earlier, unrelated one, which
would move R and the first observation back. ``bind`` refuses that. It accepts a pull request only when its merge
commit is the commit on ``main``'s first-parent history that **introduced the batch folder**, with byte-identical
contents to what the runner is about to register:

    1. the pull request is merged (GitHub's ``merged``, ``merged_at``, ``merge_commit_sha``), into ``main`` of the
       expected repository;
    2. the batch checkout is clean and the batch folder at the runner's commit is the same git tree as at the merge
       commit (so manifest and every spec are the merged bytes; nothing was added or edited since);
    3. the merge commit is on the first-parent chain of the runner's commit (it reached ``main`` by that merge);
    4. the batch folder does not exist in the merge commit's first parent (this merge introduced it), so an older
       pull request, or one that only touched the batch later, cannot be used;
    5. in production the batch checkout is at the runner's own commit (``GITHUB_SHA``).

Freeze pull requests are merged with a merge commit or a squash (one commit on ``main`` that introduces the batch);
a rebase merge of several commits is refused by rule 4 and the batch must be re-frozen.

The binding is recorded in every registration record: repository, pull request number, base, merge commit, batch
path, the batch folder's tree id and the manifest's blob id, and the checkout's head.

``synthetic_freeze_merge`` builds a local repository with such a merge, for tests and rehearsals only.
"""
from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass
from pathlib import Path

from . import timing as TM


class BindingError(ValueError):
    pass


GIT_ENV = {"PATH": "/usr/bin:/bin:/usr/local/bin", "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1",
           "GIT_TERMINAL_PROMPT": "0", "LC_ALL": "C"}


def _git(repo: Path, *args: str, check: bool = True, extra_env: dict | None = None) -> subprocess.CompletedProcess:
    env = dict(GIT_ENV, HOME=os.environ.get("HOME", "/nonexistent"), **(extra_env or {}))
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, env=env, timeout=120)
    if check and r.returncode:
        raise BindingError(f"git {args[0]} failed")
    return r


@dataclass(frozen=True)
class Binding:
    merged: object                  # datetime: GitHub's merge time
    merge_commit: str
    record: dict                    # stored in each registration


def bind(batches_dir: Path, batch_number: int, pr: dict, *, head: str | None, repository: str | None,
         base_ref: str = "main") -> Binding:
    """Check rules 1-5 of the module docstring and return the binding; ``BindingError`` (nothing recorded) else.
    ``head``: the commit the batch checkout must be at (production: the runner's commit; ``None`` in a rehearsal,
    whose batches live in a synthetic repository). ``repository``: ``owner/name`` the pull request must target."""
    try:
        merged, merge_commit = TM.merged_at_from_api(pr)
    except TM.TimingError as e:
        raise BindingError(str(e)) from None
    base = pr.get("base") if isinstance(pr.get("base"), dict) else {}
    if base.get("ref") != base_ref:
        raise BindingError("the pull request was not merged into main")
    full = (base.get("repo") or {}).get("full_name") if isinstance(base.get("repo"), dict) else None
    if repository is not None and full != repository:
        raise BindingError("the pull request belongs to another repository")
    if not isinstance(merge_commit, str) or len(merge_commit) != 40 or not all(c in "0123456789abcdef"
                                                                                for c in merge_commit):
        raise BindingError("the merge commit is not a full commit id")
    d = Path(batches_dir).resolve()
    top = _git(d, "rev-parse", "--show-toplevel").stdout.strip()
    if not top:
        raise BindingError("the batches folder is not in a git checkout")
    top = Path(top)
    rel = (d / f"AB-{batch_number:04d}").relative_to(top).as_posix()
    checkout_head = _git(top, "rev-parse", "HEAD").stdout.strip()
    if head is not None and checkout_head != head:
        raise BindingError("the batch checkout is not at the runner's commit")
    if _git(top, "status", "--porcelain", "--untracked-files=all", "--", rel).stdout.strip():
        raise BindingError("the batch folder has uncommitted changes")
    if _git(top, "cat-file", "-e", f"{merge_commit}^{{commit}}", check=False).returncode:
        raise BindingError("the merge commit is not in the checkout")
    first_parents = set(_git(top, "rev-list", "--first-parent", checkout_head).stdout.split())
    if merge_commit not in first_parents:
        raise BindingError("the merge commit is not on main's first-parent history")
    tree_at_head = _git(top, "rev-parse", f"{checkout_head}:{rel}", check=False).stdout.strip()
    tree_at_merge = _git(top, "rev-parse", f"{merge_commit}:{rel}", check=False).stdout.strip()
    if not tree_at_merge or tree_at_merge != tree_at_head:
        raise BindingError("the batch folder differs from the one the pull request merged")
    parent = _git(top, "rev-parse", "--verify", "--quiet", f"{merge_commit}^1", check=False).stdout.strip()
    if not parent:
        raise BindingError("the merge commit has no parent")
    if _git(top, "cat-file", "-e", f"{parent}:{rel}", check=False).returncode == 0:
        raise BindingError("the batch existed before this merge: the pull request did not freeze it")
    manifest_blob = _git(top, "rev-parse", f"{merge_commit}:{rel}/manifest.json").stdout.strip()
    rec = {"method": "first_parent_introduction", "repository": full, "pull_request": pr.get("number"),
           "base_ref": base_ref, "merge_commit": merge_commit, "merge_parent": parent, "batch_path": rel,
           "batch_tree": tree_at_merge, "manifest_blob": manifest_blob, "checkout_head": checkout_head,
           "checkout_pinned_to_runner_commit": head is not None}
    return Binding(merged, merge_commit, rec)


# ---------------------------------------------------------------- synthetic freeze (tests and rehearsals only)

def synthetic_freeze_merge(batches_dir: Path, batch_number: int, *, merged_at: str, pr_number: int | None = None,
                           repository: str = "synthetic/em-macro", repo: Path | None = None) -> dict:
    """Commit ``batches_dir/AB-NNNN`` (already written by ``freeze_pr.prepare``) on a branch of a SYNTHETIC
    repository and merge it into ``main`` with ``--no-ff``, as Ethan's merge of the freeze pull request would; return
    the GitHub API's pull-request JSON for that merge. ``repo`` (default ``batches_dir``) is created if needed. It is
    never this em-macro checkout."""
    d = Path(batches_dir).resolve()
    top = Path(repo).resolve() if repo is not None else d
    here = Path(__file__).resolve().parents[2]
    if top == here or here in top.parents or top in here.parents:
        raise BindingError("a synthetic freeze is never made in the real checkout")
    name = f"AB-{batch_number:04d}"
    rel = (d / name).relative_to(top).as_posix()
    ident = ["-c", "user.name=synthetic", "-c", "user.email=synthetic@invalid", "-c", "commit.gpgsign=false"]
    fixed = {"GIT_AUTHOR_DATE": "2026-11-13T15:00:00Z", "GIT_COMMITTER_DATE": "2026-11-13T15:00:00Z"}
    if not (top / ".git").exists():
        _git(top, "init", "-q", "-b", "main")
    if _git(top, "rev-parse", "--verify", "--quiet", "HEAD", check=False).returncode:
        _git(top, *ident, "commit", "-q", "--allow-empty", "-m", "synthetic base", extra_env=fixed)
    _git(top, "checkout", "-q", "main")
    _git(top, "checkout", "-q", "-b", f"freeze/{name}")
    _git(top, "add", "--", rel)
    _git(top, *ident, "commit", "-q", "-m", f"Freeze {name}", extra_env=fixed)
    _git(top, "checkout", "-q", "main")
    n = pr_number if pr_number is not None else 1000 + batch_number
    _git(top, *ident, "merge", "-q", "--no-ff", f"freeze/{name}", "-m", f"Merge pull request #{n} (synthetic)",
         extra_env=fixed)
    sha = _git(top, "rev-parse", "HEAD").stdout.strip()
    return {"number": n, "merged": True, "merged_at": merged_at, "merge_commit_sha": sha,
            "base": {"ref": "main", "repo": {"full_name": repository}}}
