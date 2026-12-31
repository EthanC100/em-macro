# Merge order for Ethan (chat 04, simulated 23 December 2026)

This was simulated in a scratch worktree only: merges as local refs, nothing pushed, nothing merged on GitHub. The
base is `origin/main` at 24f01829. The heads are as fetched on 23 December:

| PR | branch @ head |
|---|---|
| #125 | claude/m01-fix-q019 @ 256bf4e5 |
| #106 | claude/manhattan-freeze-holdout @ 7a5876b5 |
| #73 | dev @ f8f51ca9 |
| #123 | claude/m01-sim-recovery @ 8f9c602e |
| #124 | claude/m03-data-fills @ 0b7d10e0 |
| #122 | claude/m02-families @ 9d2aeb6d |
| #126 | claude/m04-hb-model @ b92fd035 (re-checked after the fixes below) |

Two steps could not be simulated because they are not on origin:
- chat 01's restore: revert 8f9c602e, then cherry-pick 5a7003a2 and 7f33de43;
- `claude/m01-hte-forward`.

Each step's suite is the full suite, including q019 once #125 is in.

## One-page table

| step | merge | conflicts | full suite at this step | protected paths | unlocks |
|---|---|---|---|---|---|
| 1 | #125 | none | **green**: 4,183 passed, q019 included | none | the q019 "Argument list too long" error disappears from every session |
| 2 | #106 | none | **green**: 4,229 passed | none | genuine freeze verification (signed tag, OTS) and the single-lock store |
| 3 | #73 | none | **green**: 4,310 passed | none | dev's queue items on main. **Only promote-merge may merge it** (hard rule 1), and its last promote check was refused |
| 4 | #123 @ 8f9c602e | none | **2 failed**: `_git` (see A) | none | sim recovery, criteria, route A fixes; #126's base |
| 4b | chat 01's restore (pending) | not simulated | not run | — | the core-factor API at 5a7003a2 that 03's freeze night requires (`core_api` refuses older modules) |
| 5 | #124 | none | **2 failed**: the same A | none | 03's real-data path (off), vintages, forward capture, freeze night |
| 6 | #122 | none | **3 failed**: A + Z1 (see B) | none | 02's families, the census, the converter |
| 7 | #126 | **11 test files** at b92fd035 → **1** after the fixes below (see C) | 5 failed at b92fd035 → A + Z1 after the fixes | none | 04's reviews (docs and tests only) |
| 8 | claude/m01-hte-forward (pending) | not simulated | not run | — | the HTE forward evaluator |

**Recommended order:** as given (#125, #106, #73, #123, restore, #124, #122, #126, hte-forward), after two small
fixes, A and B. It is already the order with the fewest conflicts:
- steps 1–6 merge without any conflict;
- the alternative of #122 before #124 also merges cleanly and fails only A (4,606 passed);
- moving #126 earlier only moves the same 11 conflicts into #124 (5) and #122 (4).

With A and B fixed and #126's sync (C) applied, every step is expected to be green.

## Details

**A. `_git` name collision (#106 × #123; fails whenever both are in, in either order).**
- `tests/test_manhattan_binding_access.py::test_private_access_paths_are_used_only_where_allowed` and
  `tests/test_manhattan_freeze_verification.py::test_static_no_production_module_references_the_test_seam_or_the_private_trust`
  both flag `manhattan/sim/v3_guard.py`.
- That file defines its own helper named `_git` (`subprocess` around `git -C root`). It is not the store's private
  `_git`. The static scan matches names, so this is a false positive.
- Fix: before step 4, chat 01 renames the helper in `v3_guard.py` (for example `_git_cmd`). Or #106's allowlist
  admits `manhattan/sim/v3_guard.py`; the rename is safer, since it keeps the scan strict.
- No test passes only in another order: the failure needs both PRs.

**B. Z1 in chat 03's copy (#124 × #122).**
- `tests/test_manhattan_consistency_02_03.py` carries a strict xfail for Z1. It is fixed by the two branches
  together, so it XPASSes as soon as both are in, in either order.
- Fix: chat 03 deletes the two decorator lines (`@pytest.mark.xfail(strict=True, reason="Z1: ...")`). Chat 04 has
  made the identical deletion on #126, so the two copies stay byte-identical and do not conflict.

**C. #126 conflicts (fixed on chat 04's branch).** At b92fd035, 11 test files conflicted add/add:
- chat 03's copies: `confirm_03_c198`, `freeze_night_review`, `lookahead_audit_03`, `ops_eprocess_fix_review`,
  `ops_recorder_review`;
- chat 02's copies: `confirm_03_refresh`, `families_batch7_review`, `families_batch8_review`, `families_sr1_review`;
- chat 01's copies: `route_a_gate`, `route_a_review`.

In each, the owner's copy is the newer one, with the strict marks of fixed findings removed. Chat 04 has since:
- taken every owner's copy;
- removed the three marks fixed upstream (H1, Z1, D1), which XPASS once 02 and 03 are in;
- merged #123's head 8f9c602e into its branch, which is its base.

#126 then merges onto step 6 with **one conflict**: `consistency_02_03`, which goes away with B.

**Retarget.** #126's base is `claude/m01-sim-recovery`. After #123 merges, retarget #126 to main.

**Protected paths.** `python -m nightshift.protected` reports none for any of the seven PRs' changed files (checked;
the tool flags `config/manhattan.yaml` correctly). No PR needs Ethan's eyes for a protected path. #73's promote
report lists its own checks: tests and ledger rebuild failed in the promote environment.

**Still to simulate:**
- chat 01's restore commits: revert 8f9c602e, cherry-pick 5a7003a2 and 7f33de43;
- `claude/m01-hte-forward`.

When pushed, rerun this simulation from step 4b. Their interaction with A (`v3_guard.py`) and with 03's `core_api`
check is the thing to look at.

## Update, 23 December 2026 (afternoon): #73 off the critical path; 4b and hte-forward simulated

Master's decisions:
- **#73 is not on the critical path.** Its promote checks fail for structural reasons, and only promote-merge may
  merge it.
- **Fix A** is chat 01's test-only scan patch (step 4b). It makes `binding_access`'s scan precise: a module's own
  top-level names are not private access, and cross-module access is still flagged (a 9-case regression test).
  `v3_guard.py` is not renamed (it is a guarded file), so **no re-record is needed**.
- **Fix B** is done by chat 03 (be137312).

Re-simulated on `origin/main` @ 97987245. The heads:

| PR | branch @ head |
|---|---|
| #125 | 256bf4e5 |
| #106 | 7a5876b5 |
| #123 | 8f9c602e |
| 4b | chat 01's `m01-scan-precise.patch` |
| #124 | be137312 |
| #122 | b0efa0d5 |
| #126 | chat 04's branch with the owners' copies synced |
| hte-forward | `claude/m01-hte-forward` @ 51a5ecb8 |

| step | merge | conflicts | notes |
|---|---|---|---|
| 1 | #125 | none | |
| 2 | #106 | none | |
| 3 | #123 @ 8f9c602e | none | the 2 scan failures of A are **expected** here; step 4b clears them |
| 4b | chat 01's scan patch (test-only; first commit of its post-#123 push) | applies cleanly (`git apply --check`) | `binding_access` + `freeze_verification`: 172 passed |
| 5 | #124 @ be137312 | none | |
| 6 | #122 @ b0efa0d5 | none | |
| 7 | #126 | **none** (the l1l4 test follows 03's copy; P1's mark is removed, as 03 fixed P1 in d6e5d258) | |
| 8 | claude/m01-hte-forward @ 51a5ecb8 | none | |

**#73 is not needed.** Every step merges without it. Full suites at steps 4, 6 and 8: see "Suites" below.

**Still not simulated:** chat 01's core-factor restore, which reverts 8f9c602e and cherry-picks 5a7003a2 and
7f33de43. Those commits are only on chat 01's local branch, and they follow the 4b patch in 01's post-#123 push.

**Adoption after the merges (chat 01's order, HTE_FORWARD_ADOPTION.md on m01-hte-forward).** Apply the patches in
a clean tree with `git apply docs/manhattan/ops/drafts/<name>.patch`, and run the listed tests after each:
1. access-startup-state (03)
2. runner-eprocess-step (03)
3. runner-forward-capture (03)
4. access-hte-observation (03)
5. runner-hte-forward (01)
6. eprocess-step-hte-config (01)

Then run the full suite. Expected after applying: the two "patch still applies to an unpatched tree" tests fail by
design.

Then Ethan's switches, in order:
1. the network hosts for forward captures;
2. `--forward-sources auto`;
3. the iMac's nightly Norgate and spot capture;
4. `startup_state.ENABLED` (C9);
5. `REAL_DATA_ENABLED` and the real-data screen run;
6. enrolment via 02's `write_members`. This one is **last**: once a batch carries `hte_members.json`, every night
   refuses until switches 1–5 are done.

### Suites (without #73)

| step | result |
|---|---|
| 4 (after 4b) | **green**: 4,389 passed, 0 failed. 4b clears A |
| 6 (#124 + #122) | 2 failed: C1 and C2 below |
| 8 (everything, hte-forward included) | 2 failed: the same C1 and C2. 4,995 passed |

Neither failure depends on #73 or on the order.

- **C1, Z1 is out of date after L1 (needs master's decision).**
  `test_manhattan_consistency_02_03.py::test_z1_...` asserts that B2-F53, a first-release hypothesis, reads neither
  current_account:CO nor current_account:TH.
  - At b0efa0d5, chat 02's converter reads **TH** again (not CO).
  - That is by design since L1: TH is served from the BOT's first-release vintages, and only its GDP denominator is
    latest-only (flagged "latest-only denominator: low-revision (GDP)").
  - If master accepts that mixed vintage for B2-F53, Z1's set becomes `{"current_account:CO"}`. The change has to
    be made identically in chat 03's copy and chat 04's copy, so the two do not conflict. If master does not, 02
    drops TH from B2-F53.
- **C2, an environment-dependent test in #124.**
  `test_manhattan_forward_capture.py::test_semicolon_and_gpr_converters_...` fails where `xlrd` is not installed.
  `forward_capture.gpr_xls` imports xlrd bare, so it raises `ModuleNotFoundError` where the test expects
  `VintageError`. It fails on chat 03's branch alone too, in any environment without the optional requirements.
  Fix (03): wrap the import as `read_xls_sheets` does, raising `VintageError` with the requirements message, or have
  the test `importorskip("xlrd")`.

### Step 4b in full: chat 01's restore sequence (reported by chat 01, not reproduced here)

Chat 01's post-#123 push, in order:
1. `1ebdee1e`: the scan-precise patch (simulated here: step 4 green);
2. `2f4786ba`: `git revert 8f9c602e`, which can be reproduced from origin;
3. `a5b4689c`: cherry-pick of 5a7003a2, the core-factor C1–C6 fixes;
4. `e324e9c4`: cherry-pick of 7f33de43, N_S = 10 and census_check.

Commits 3 and 4 exist only in chat 01's container, so they are not simulated here. Chat 01's full suite on
origin/main + #106 + #123 + these four: "4416 passed, 166 skipped, 20 warnings, 1 error in 1424.72s". The error is
the known q019, which #125 fixes. 0 failed. A first figure chat 01 sent before the run had finished (4,421) was
retracted. To simulate them here, chat 01 needs Ethan's OK to push a preview branch (for example
`claude/m01-restore-preview`).

**C1 decision (master, accepted):** Z1's forbidden set becomes `{"current_account:CO"}`. The one-line change is made
in chat 04's copy, and chat 03 makes it byte-identically (blob f0ee53c1). Chat 02 has no copy.

### Re-run after C1 and C2 (main f138676c; #124 @ 27ad4231, #122 @ b0efa0d5, hte-forward @ 51a5ecb8)

Every step merges with zero conflicts. The shared test files are byte-identical in #124 and #126:
`consistency_02_03` is blob f0ee53c1, and `norgate_reexport_review` is cc40003e.

| step | result |
|---|---|
| 6 (#124 + #122) | **green**: 4,976 passed, 0 failed. C1 and C2 cleared |
| 8 (+ #126 + hte-forward) | 2 failed (C3) |

- **C3 (chat 01 × chat 03 interface).** `tests/test_manhattan_ops_hte_forward_vendor.py`:
  - `test_the_window_must_end_at_the_night` fails with
    `TypeError: build_night() missing 1 required keyword-only argument: 'started_utc'`.
  - `test_the_vendor_replay_is_bit_identical_to_the_screens_build` checks 0 nights. It is the same cause: every
    night errors, so none is observed.

  Chat 03's V1 fix (587bf3fe) made `started_utc` a required argument of `forward_night.build_night`. Chat 01's
  evaluator at 51a5ecb8 predates it. Fix (chat 01): pass the attempt's `started_utc`, the runner's clock at
  registration, as the V1 design says, and rerun its vendor tests on 03's head. It is order-independent: it needs
  both branches.

### Final re-run with chat 01's V1 follow-up (main 94ae0630; hte-forward @ e1bc18c4)

Order: #125 → #106 → #123 (8f9c602e) → 4b → #124 (27ad4231) → #122 (b0efa0d5) → #126 → hte-forward (e1bc18c4).

- Every step merges with zero conflicts.
- Step 8, everything merged: **green, 5,021 passed, 168 skipped, 0 failed**. C3 is cleared: the attempt records
  `started_utc` and passes it to `build_night`.
- Step 6 at the same #124/#122 heads was green: 4,976 passed.
- Step 4 after 4b was green: 4,389 passed.

Open, outside this simulation:
- chat 01's core-factor restore commits 3–4 (a5b4689c, e324e9c4) are local to chat 01. Chat 01 reports 0 failed on
  main + #106 + #123 + its four commits. Reproducing it here needs a pushed preview branch (Ethan's OK).
- #73 stays off the critical path: nothing needs it.

## Re-run on 31 December (main f592d820, after #73 was promote-merged on 27 December)

The heads are unchanged:

| PR | head |
|---|---|
| #125 | 256bf4e5 |
| #106 | 7a5876b5 |
| #123 | 8f9c602e |
| 4b | chat 01's scan patch |
| #124 | 27ad4231 |
| #122 | b0efa0d5 |
| #126 | 171e6c41 |
| hte-forward | 6522b9bc |

Every step merges with zero conflicts. Full suites, run locally, where `openpyxl`, `xlrd` and `cryptography` are
installed:

| step | result |
|---|---|
| 4 (after 4b) | green: 4,567 passed |
| 6 | green: 5,154 passed |
| 8 (all) | green: 5,200 passed, 0 failed |

**CI (the "unstable" checks): real failures, not draft noise. They need fixes before merge.**
- **#124 (pytest failure, run 51348525770):** "8 failed, 4592 passed, 4 errors". Every failing test is new in #124.
  - 6 tests fail on `ModuleNotFoundError: openpyxl`, and 6 on `SealError: sealing needs the 'cryptography'
    package`. `tests.yml` installs only `requirements.txt` and `requirements-elections.txt`.
  - `test_manhattan_real_screen_script.py::test_real_mode_plans_...` fails because the script correctly refuses
    inside GitHub Actions ("licensed data never reaches public runners"), and the test does not unset
    `GITHUB_ACTIONS`.
  - Fix (03): skip the optional-dependency tests when the package is absent (`importorskip`), or Ethan adds the
    optional requirements to `tests.yml`. The real-screen test should `monkeypatch.delenv("GITHUB_ACTIONS")`.
- **#122 (pytest cancelled, run 51316441662):** "The job has exceeded the maximum execution time of 30m0s". The
  previous run, on bf008ad2, passed just under the limit.
- **For the merged main:** the combined suite is about 20% larger than #124's (5,200 tests against 4,592 in its CI
  run, which took 19 minutes). Allowing for #122's heavier tests, which alone reached 30 minutes, it will very likely
  exceed `timeout-minutes: 30`. Promote-merge needs the tests workflow green. Decision (Ethan): raise the timeout,
  or split the slow Manhattan tests into their own job.

## Suite timing for the tests workflow (31 December, main 78454b16)

Merged state: #125 → #106 → #123 → 4b → #124 (8b8ad4ae) → #122 (af0658ac) → #126 → hte-forward (6522b9bc). Every
step merges cleanly. CI-like venv (only `requirements.txt`, `requirements-elections.txt` and pytest;
`GITHUB_ACTIONS=true`, Python 3.13 here, 3.12 on CI):

| run | result | local wall time |
|---|---|---|
| merged, full suite | 5,165 passed, 188 skipped, 0 failed | 37m45s |
| #124 alone (8b8ad4ae), calibration | 4,774 passed, 181 skipped | 27m12s |
| merged, `-m slow_census --slow-census`, with the optional packages | passed | 50s |
| merged, the 9 optional-dependency test files, with the optional packages | 111 passed, none skipped | 55s |

GitHub runner speed is measured, not assumed. The tests run on #124's head (run 52895121847) was cancelled at 30
minutes at 97%. Its progress marks against this box: 50% at 539s against 495s, 75% at 1,494s against 1,215s, 97% at
1,772s against about 1,516s. The runner is 1.09-1.23x slower than this box, so the merged suite needs about 44-47
minutes there, plus about 1 minute of setup.

- 60 minutes leaves 22-25% slack, below the 30% asked for. 75 minutes leaves about 37%.
- Runner speed varies: #124's 4,592 tests took 19 minutes in CI on 23 December (run 51348525770).
- #122's run on af0658ac (52898077018) was also cancelled at 30 minutes, at 95%. Its slow-census job passed in under 2
  minutes.
- The tests.yml change: 02 pushed the whole change on #122 (1da0c62f). It has pytest at 75 minutes; slow-census
  installs `cryptography` and the optional requirements, and runs the 9 optional-dependency test files; the pip
  cache uses `requirements*.txt`. The draft patch route is retired.
  - #124 merges first and already times out at 30 on its own. So 03 adds the byte-identical one-line timeout change
    (line 28, same context) to `tests.yml` on claude/m03-data-fills.
  - Simulated on main 686f4edf: #124 (8b8ad4ae plus that line) → #122 (1da0c62f) merges with no conflict. The final
    `tests.yml` is byte-identical to 02's 1da0c62f version.
