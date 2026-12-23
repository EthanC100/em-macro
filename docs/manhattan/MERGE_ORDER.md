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
