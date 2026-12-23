# Chat 04: safety review of chat 03's norgate_reexport.py (979578b0)

Reviewer: chat 04, 23 December 2026, at claude/m03-data-fills @ be137312. The review covers:
- `scripts/norgate_reexport.py`;
- `docs/manhattan/hte/NORGATE_REEXPORT_ONE_COMMAND.md`;
- the calls into `norgate_export.py` and `norgate_export_check.py`;
- `docs/infra/norgate_pipeline.md` (token handling).

**Verdict at 979578b0: GO for `--dry-run`, NO-GO for the real run. At 167450f6 (chat 03's fix of R1–R4): GO for the
real run** (see the confirm at the end).

Tests: `tests/test_manhattan_norgate_reexport_review.py`, 6 tests. They skip on this branch. All 6 fail on
be137312 and pass on 167450f6; they were strict xfails until the fix landed.

| # | severity | finding |
|---|---|---|
| R1 | blocker (token) | `git pull` (preflight) and `git push` (step 5) run without `-c credential.helper=`. The pipeline doc's guarantee ("credential.helper disabled, so the token is never written to disk") rests on that flag. Git for Windows installs a credential manager by default, which can store the askpass token on the server |
| R2 | high (deletion) | `--name` is not validated, and `run_export` calls `shutil.rmtree(<out-root>/<name>)` if it exists. `..`, `../x`, `<name>/../..` or an absolute path (a pathlib join replaces the root) deletes a directory outside the export root. The default name is safe |
| R3 | low | EOF or Ctrl-C at the `[y/N]` prompt raises out of `offer_push`. Both folders stay copied and staged in the clone; nothing is pushed, but the next run stops on "uncommitted changes" |
| R4 | low (no test) | calls `git` from PATH; the pipeline doc uses `C:\Program Files\Git\cmd\git.exe`. Without git on PATH the user sees a traceback, not a `STOPPED:` line |

Fixes:
- R1: add `-c credential.helper=` to every remote call (pull, push).
- R2: refuse any `--name` not matching `^\d{4}-\d{2}_[a-z0-9_]+$`, before any other step.
- R3: treat `EOFError`/`KeyboardInterrupt` at the prompt as "N", and clean up.
- R4: resolve git once (`shutil.which`, else the standard path), and stop with a plain message if neither exists.

**Checked and safe:**
- **Never overwrites em-macro-data.** The target folders must be new, and the 2026-11 folders that T20–T26 read are
  refused by name.
- **Never pushes without "y".** Only `y` (any case) commits. Anything else resets the index and removes the copies.
  The commit holds only its own folders, because the preflight requires a clean clone. A push failure leaves a local
  commit and says exactly what to run.
- **Licensed data stays out of em-macro.** The preflight refuses an export root or clone inside a checkout whose
  origin ends in `em-macro`, worktrees included. The copy goes only into the em-macro-data clone, which the preflight
  checks by URL.
- **The log holds no data.** Every `print` in `norgate_export.py` emits market, symbol, status, counts, file names
  and sha256 only. The log stays under the export root.
- **Token.** The script never reads or prints it. It reaches git through askpass (the remote URL has the user name
  only), so git's error text, which the script logs, cannot contain it. R1 is the one gap.
- **Export settings.** `norgate_export.py all|metadata --markets additions --out …` and
  `norgate_export_check.check(out, meta, group(markets))` use the same market groups, and the check enforces raw
  individual contracts.

## Confirm of 167450f6 (R1–R4 fixed): GO

- **R1.** Pull and push go through `git_remote()`, which always passes `-c credential.helper=`. No other call
  reaches the remote: the remaining `git()` calls are status, add, commit and remote get-url. The R1 test is now
  behavioural: it records the real push argv.
- **R2.** `NAME_RE` (`^\d{4}-\d{2}_[a-z0-9_]+$`) is checked before any path is touched. Every delete goes through
  `safe_rmtree`, which requires the resolved path to be strictly inside the resolved out-root, or `norgate/` for the
  clean-up.
- **R3.** EOF or Ctrl-C at the prompt counts as "N", with full clean-up.
- **R4.** git is resolved through PATH or `C:\Program Files\Git\cmd\git.exe`; if neither exists, the script stops
  with a STOPPED line.

My 6 tests pass on 167450f6 and fail on be137312. 03's `tests/test_norgate_reexport.py` passes: 25. Ethan can run
`--dry-run`, then the real run.
