#!/usr/bin/env python3
"""Ethan's Norgate re-export as ONE command (master, 23 December 2026).

Run it on the machine where Norgate Data Updater (NDU) is open and signed in (the horizons-norgate Windows server
today, or any machine running NDU), from a folder holding this script, norgate_export.py and
norgate_export_check.py:

    python norgate_reexport.py                    # the additions group, folder name <YYYY-MM>_additions
    python norgate_reexport.py --dry-run          # preflight only, then print what it would do
    python norgate_reexport.py --markets additions --name 2026-12_additions --data-repo C:\\horizons-norgate\\em-macro-data

In order, and stopping at the first failure with a plain-English message saying what to do:
1. preflight: norgatedata installed, NDU reachable, the Futures database updated recently, enough free disk, the
   em-macro-data clone present, on main, clean and up to date, its target folders new, and no output inside the
   public em-macro repository;
2. export: ``norgate_export.py all --markets <group> --out <root>/<name>`` (the settings norgate_export_check.py
   expects);
3. metadata: ``norgate_export.py metadata --markets <group> --out <root>/<name>_metadata``;
4. check: ``norgate_export_check.py`` on both folders, PASS or FAIL with its reasons;
5. on PASS only: copy both folders into em-macro-data/norgate/, show the git summary, and ask
   "push to em-macro-data? [y/N]". Only "y" commits and pushes; anything else removes the copies and leaves the
   clone as it was. It never pushes without that y, and never overwrites an existing folder (the November
   folders feed T20-T26).

Everything it prints also goes to a run log (``<root>/<name>_reexport_log.txt``) to paste back to the master chat.
The log holds statuses, counts and file names only, never a price. Exit code 0 on success (or a declined push),
1 on any failure.

Licence: the export is licensed data. It stays on this machine and in the private em-macro-data repository; it is
never written inside the public em-macro repository (the preflight refuses), and nothing here sends it anywhere
else.
"""
from __future__ import annotations

import argparse
import datetime as dt
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
GROUPS = ("additions", "commodities", "financials")
PROTECTED = ("2026-11_futures", "2026-11_financials", "2026-11_metadata")   # T20-T26 read these: never touched
MIN_FREE_GB = 5.0
MAX_DB_AGE_DAYS = 4                        # a weekend plus a holiday


class Stop(Exception):
    """A step failed: the message says what to do."""


class Log:
    def __init__(self, path: Path | None):
        self.path, self.lines = path, []

    def __call__(self, msg: str = "") -> None:
        print(msg, flush=True)
        self.lines.append(msg)
        if self.path is not None:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.path, "a", encoding="utf-8") as f:
                f.write(msg + "\n")


def default_paths() -> tuple[Path, Path]:
    """(export root, em-macro-data clone) for this machine."""
    if os.name == "nt":
        return Path(r"C:\norgate-export"), Path(r"C:\horizons-norgate\em-macro-data")
    return Path.home() / "norgate-export", Path.home() / "data" / "em-macro-data"


NAME_RE = re.compile(r"^\d{4}-\d{2}_[a-z0-9_]+$")     # chat 04's R2: e.g. 2026-12_additions
WINDOWS_GIT = Path(r"C:\Program Files\Git\cmd\git.exe")
_GIT: list = []                                     # the resolved git executable (chat 04's R4)


def git_exe() -> str:
    """git, resolved explicitly: on PATH, else Git for Windows' default install; STOPPED when neither exists."""
    if not _GIT:
        found = shutil.which("git") or (str(WINDOWS_GIT) if WINDOWS_GIT.exists() else None)
        if found is None:
            raise Stop("git is not installed here (not on PATH, and not at C:\\Program Files\\Git\\cmd\\git.exe). "
                       "Install Git for Windows (git-scm.com) or add git to PATH, then run this again.")
        _GIT.append(found)
    return _GIT[0]


def git(repo: Path, *args: str, check: bool = True) -> str:
    r = subprocess.run([git_exe(), "-C", str(repo), *args], capture_output=True, text=True)
    if check and r.returncode != 0:
        raise Stop(f"git {' '.join(args)} failed in {repo}: {r.stderr.strip()[:300]}")
    return r.stdout


def git_remote(repo: Path, *args: str):
    """A git call that talks to the remote (pull, push, fetch, ls-remote): always with ``-c credential.helper=``,
    so Git for Windows' credential manager never stores the askpass token (docs/infra/norgate_pipeline.md; chat
    04's R1)."""
    return subprocess.run([git_exe(), "-C", str(repo), "-c", "credential.helper=", *args], capture_output=True,
                          text=True)


def safe_rmtree(path: Path, inside: Path) -> None:
    """Remove ``path`` only if its resolved form is strictly inside the resolved ``inside`` (chat 04's R2)."""
    p, root = Path(path).resolve(), Path(inside).resolve()
    if p == root or root not in p.parents:
        raise Stop(f"Refusing to delete {p}: it is not inside {root}. Nothing was deleted; check --out-root and "
                   "--name.")
    shutil.rmtree(p)


def _remote_url(repo: Path) -> str:
    return git(repo, "remote", "get-url", "origin", check=False).strip()


def _public_checkout(path: Path) -> Path | None:
    """The em-macro (public) checkout containing ``path``, if any."""
    for p in [path.resolve(), *path.resolve().parents]:
        if (p / ".git").exists():
            url = _remote_url(p)
            if url.rstrip("/").removesuffix(".git").endswith("em-macro"):
                return p
            return None
    return None


# ---------------------------------------------------------------------------------------------------- 1. preflight

def preflight(nd, out_root: Path, name: str, data_repo: Path, log: Log, today: dt.date | None = None,
              free_gb=None) -> None:
    today = today or dt.date.today()
    log("1. Preflight")
    if nd is None:
        raise Stop("norgatedata is not installed here. Install it with:  python -m pip install norgatedata")
    try:
        up = nd.status()
    except BaseException:                                                        # noqa: BLE001  (it sys.exits)
        up = False
    if not up:
        raise Stop("Norgate Data Updater is not reachable. Open NDU, sign in, wait until its update finishes, "
                   "then run this again.")
    log("   ok  NDU is reachable")
    try:
        stamp = dt.date.fromisoformat(str(nd.last_database_update_time("Futures"))[:10])
    except BaseException:                                                        # noqa: BLE001
        raise Stop("NDU did not report when the Futures database was last updated. Let NDU finish its update, "
                   "then run this again.") from None
    if (today - stamp).days > MAX_DB_AGE_DAYS:
        raise Stop(f"The Futures database was last updated on {stamp}, more than {MAX_DB_AGE_DAYS} days ago. In NDU, "
                   "run an update (or wait for the scheduled one), then run this again.")
    log(f"   ok  Futures database updated {stamp}")
    out_root.mkdir(parents=True, exist_ok=True)
    gb = free_gb(out_root) if free_gb else shutil.disk_usage(out_root).free / 1e9
    if gb < MIN_FREE_GB:
        raise Stop(f"Only {gb:.1f} GB free under {out_root}; the export needs at least {MIN_FREE_GB:.0f} GB. Free some "
                   "space (old folders under the export root can go once they are in em-macro-data), then run again.")
    log(f"   ok  {gb:.0f} GB free under {out_root}")
    log(f"   ok  git at {git_exe()}")
    for p in (out_root, data_repo):
        pub = _public_checkout(p)
        if pub is not None:
            raise Stop(f"{p} is inside the public em-macro repository ({pub}). Licensed Norgate data must never go "
                       "there. Use a folder outside it (the default export root) and the private em-macro-data clone.")
    if not (data_repo / ".git").exists():
        raise Stop(f"No em-macro-data clone at {data_repo}. Clone the private repository there (docs/infra/"
                   "norgate_pipeline.md, Rerunning step 4), or pass --data-repo with its path.")
    url = _remote_url(data_repo)
    if "em-macro-data" not in url:
        raise Stop(f"{data_repo} is not the em-macro-data clone (its origin is '{url or 'missing'}'). Pass --data-repo "
                   "with the right folder.")
    branch = git(data_repo, "rev-parse", "--abbrev-ref", "HEAD").strip()
    if branch != "main":
        raise Stop(f"The em-macro-data clone is on '{branch}', not main. Run:  git -C {data_repo} checkout main")
    if git(data_repo, "status", "--porcelain").strip():
        raise Stop(f"The em-macro-data clone has uncommitted changes. Look at them with  git -C {data_repo} status  "
                   "and commit or discard them first; this script only pushes its own new folders.")
    r = git_remote(data_repo, "pull", "--ff-only", "--quiet", "origin", "main")
    if r.returncode != 0:
        raise Stop("Could not update the em-macro-data clone (git pull). Check the network and your GitHub access to "
                   f"em-macro-data, then run again. git said: {r.stderr.strip()[:200]}")
    log(f"   ok  em-macro-data clone at {data_repo}: main, clean, up to date")
    for folder in (name, f"{name}_metadata"):
        if folder in PROTECTED or folder.split("_")[0] == "2026-11":
            raise Stop(f"'{folder}' is a November folder that T20-T26 depend on; pick another --name.")
        if (data_repo / "norgate" / folder).exists():
            raise Stop(f"em-macro-data already has norgate/{folder}. Pick a new --name (for example with a "
                       "suffix _2); this script never overwrites an export.")
    log(f"   ok  norgate/{name} and norgate/{name}_metadata are new in em-macro-data")


# ---------------------------------------------------------------------------------------------- 2-3. export, metadata

def run_export(command: str, markets: str, out: Path, log: Log, runner=None, out_root: Path | None = None) -> None:
    """``norgate_export.py <command> --markets <group> --out <out>`` in a fresh interpreter (-I, as the documented
    steps run it). Its stdout (market statuses, file counts; no prices) goes to the log."""
    cmd = [sys.executable, "-I", str(HERE / "norgate_export.py"), command, "--markets", markets, "--out", str(out)]
    if out.exists():                             # a half-written folder from an earlier attempt, on this machine only
        safe_rmtree(out, out_root if out_root is not None else out.parent)
    r = (runner or _subprocess)(cmd)
    for line in (r.stdout or "").splitlines():
        log(f"     {line}")
    if r.returncode != 0:
        raise Stop(f"norgate_export.py {command} stopped with an error (shown above). Check that NDU is still open "
                   "and finished updating, then run this script again.")


def _subprocess(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


# ------------------------------------------------------------------------------------------------------- 4. check

def run_check(out: Path, meta: Path, markets: str, log: Log, checker=None) -> None:
    log("4. Check (norgate_export_check.py)")
    if checker is None:
        sys.path.insert(0, str(HERE))
        import norgate_export_check as NC                                          # noqa: PLC0415
        res = NC.check(out, meta, NC.group(markets))
    else:
        res = checker(out, meta, markets)
    for x in res["fix"]:
        log(f"   FIX   {x}")
    for x in res["note"]:
        log(f"   NOTE  {x}")
    for x in res["ok"]:
        log(f"   ok    {x}")
    if not res["passed"]:
        raise Stop(f"FAIL: {len(res['fix'])} thing(s) to fix, listed above as FIX. Nothing was pushed. Fix them (each "
                   "FIX line says what to re-run), then run this script again.")
    log("   PASS")


# -------------------------------------------------------------------------------------------------------- 5. push

def offer_push(out: Path, meta: Path, name: str, data_repo: Path, log: Log, ask=input) -> bool:
    log("5. Push to em-macro-data")
    dests = [data_repo / "norgate" / name, data_repo / "norgate" / f"{name}_metadata"]
    for src, dst in zip((out, meta), dests):
        shutil.copytree(src, dst)
    git(data_repo, "add", "--", *[str(d.relative_to(data_repo)) for d in dests])
    stat = git(data_repo, "diff", "--cached", "--shortstat").strip()
    files = len(git(data_repo, "diff", "--cached", "--name-only").splitlines())
    log(f"   staged: {files} files in norgate/{name} and norgate/{name}_metadata ({stat})")
    try:
        answer = (ask("   push to em-macro-data? [y/N] ") or "").strip().lower()
    except (EOFError, KeyboardInterrupt):                    # chat 04's R3: no answer is N, with full clean-up
        answer = ""
    log(f"   answer: {answer or '(none)'}")
    if answer != "y":
        git(data_repo, "reset", "--quiet", "--", *[str(d.relative_to(data_repo)) for d in dests])
        for d in dests:
            safe_rmtree(d, data_repo / "norgate")
        log("   Not pushed. The em-macro-data clone is back as it was; the export folders stay under the export "
            "root, and you can run this again later.")
        return False
    git(data_repo, "commit", "--quiet", "-m", f"Norgate export {name} (+ metadata), checked PASS")
    r = git_remote(data_repo, "push", "--quiet", "origin", "main")
    if r.returncode != 0:
        raise Stop("The commit is made locally but the push failed. Check your GitHub access to em-macro-data, then "
                   f"run:  git -C {data_repo} push origin main   (git said: {r.stderr.strip()[:200]})")
    log(f"   pushed: {git(data_repo, 'rev-parse', '--short', 'HEAD').strip()} on em-macro-data main")
    return True


# ---------------------------------------------------------------------------------------------------------- main

def _norgatedata():
    try:
        import norgatedata                                                      # noqa: PLC0415
        return norgatedata
    except ImportError:
        return None


def main(argv=None, nd=None, runner=None, checker=None, ask=input, today=None, free_gb=None) -> int:
    root0, repo0 = default_paths()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--markets", default="additions", choices=GROUPS)
    ap.add_argument("--name", help="folder name (default <YYYY-MM>_<markets>)")
    ap.add_argument("--out-root", type=Path, default=root0)
    ap.add_argument("--data-repo", type=Path, default=repo0)
    ap.add_argument("--dry-run", action="store_true", help="preflight, then print the steps without running them")
    a = ap.parse_args(argv)
    today = today or dt.date.today()
    name = a.name if a.name is not None else f"{today:%Y-%m}_{a.markets}"
    if not NAME_RE.fullmatch(name):                         # chat 04's R2: before anything touches a path
        print(f"STOPPED: --name '{name}' is not a folder name like 2026-12_additions (YYYY-MM_ then lower-case "
              "letters, digits or _). Nothing was done.")
        return 1
    out, meta = a.out_root / name, a.out_root / f"{name}_metadata"
    log = Log(None if a.dry_run else a.out_root / f"{name}_reexport_log.txt")
    log(f"Norgate re-export {name}  ({dt.datetime.now():%Y-%m-%d %H:%M}; markets: {a.markets}"
        f"{'; DRY RUN' if a.dry_run else ''})")
    log("Paste this whole log back to the master chat. It holds statuses and counts only, no prices.")
    try:
        preflight(nd if nd is not None else _norgatedata(), a.out_root, name, a.data_repo, log, today, free_gb)
        if a.dry_run:
            log("Dry run: preflight passed. The real run would now:")
            log(f"   2. export    norgate_export.py all --markets {a.markets} --out {out}")
            log(f"   3. metadata  norgate_export.py metadata --markets {a.markets} --out {meta}")
            log(f"   4. check     norgate_export_check.py {out} --metadata {meta} --markets {a.markets}")
            log(f"   5. on PASS   copy to {a.data_repo / 'norgate' / name} (+ _metadata), ask [y/N], then commit "
                "and push")
            return 0
        log("2. Export (about 20-40 minutes)")
        run_export("all", a.markets, out, log, runner, a.out_root)
        log("3. Metadata (about 5-10 minutes)")
        run_export("metadata", a.markets, meta, log, runner, a.out_root)
        run_check(out, meta, a.markets, log, checker)
        pushed = offer_push(out, meta, name, a.data_repo, log, ask)
        log("Done." + (" Tell the master chat the push is in, and stop the server if this is the AWS one."
                       if pushed else ""))
        return 0
    except Stop as e:
        log(f"STOPPED: {e}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
