# Registration of owner-frozen batches (readiness item R04): review packet

Session N1 (continuation), 29 November 2026. Paper only; synthetic data only; nothing installed, dispatched or
enabled. Code: `manhattan/ops/registration.py`, `runner.register`. Draft workflow:
[drafts/manhattan-ops-register.yml](drafts/manhattan-ops-register.yml). Install diff:
[patches/install-register-workflow.patch](patches/install-register-workflow.patch). The witness inside it (R05):
[WITNESS.md](WITNESS.md).

## 1. The real entry point

`python -m manhattan.ops.runner register --batch N --pr-json F [--witness-json E --witness-policy P] --repository
OWNER/NAME --commit SHA --ledger-dir D --remote R --batches data/manhattan/batches` (`runner.main` → `_run_cli` →
`register`). In order, **before the private ledger is opened**:

1. `load_batch`: the manifest is canonical JSON; every spec under `specs/` hashes to a name in `spec_hashes`; the
   Merkle root matches.
2. A synthetic witness policy outside a rehearsal is refused (also at the entry point, before any clone).
3. `registration.bind` (new; N2 finding 1): the pull request JSON from the GitHub API is bound to the batch
   (section 2). A pull request that did not freeze this batch fails here: **nothing is recorded**, the health record
   says `failed`, `error_class: BindingError`.
4. `witness.verify` (new; R05): the verdict is computed by the runner.

Then: open (verify the chain), lock, one `registration` record per executable, unlock, private log, mirror. The
health record gains `binding: bound`, `witness: accepted|absent|rejected`, `witness_reason`,
`predictions_witnessed`.

## 2. What the binding verifies (and records)

| rule | check | refusal |
|---|---|---|
| merged | `merged`, `merged_at`, `merge_commit_sha` present (GitHub's server-side record) | not merged |
| target | `base.ref == "main"`; `base.repo.full_name == --repository` (production: `GITHUB_REPOSITORY`; required outside a rehearsal) | not merged into main / another repository |
| commit | `merge_commit_sha` is a full commit id present in the checkout | not in the checkout |
| checkout | production: the batch checkout's HEAD is the runner's own commit (`--commit`, `GITHUB_SHA`); the batch folder is clean (no edits, no untracked files) | not at the runner's commit / uncommitted changes |
| first parent | the merge commit is on the first-parent chain of HEAD (it reached main by that merge) | not on main's first-parent history |
| same bytes | the batch folder's git tree at HEAD equals its tree at the merge commit: manifest, every spec, everything in the folder | differs from the one the pull request merged |
| introduced | the batch folder does not exist in the merge commit's first parent: this merge froze it | the batch existed before this merge |

Recorded in every registration as `binding`: `method` (`first_parent_introduction`), `repository`,
`pull_request`, `base_ref`, `merge_commit`, `merge_parent`, `batch_path`, `batch_tree`, `manifest_blob`,
`checkout_head`, `checkout_pinned_to_runner_commit`; plus `merkle_root`, `manifest_hash`, `spec_hash` and
`sources.merge_commit` as before. These are immutable identities: a git tree id fixes every byte of the batch, the
manifest hash fixes the canonical manifest, and the prediction id is derived from manifest hash + executable spec
hash.

Merge method: freeze pull requests must be merged with a merge commit (the repository's current practice) or a
squash. A rebase merge of several commits puts the batch in an intermediate commit and is refused by "introduced";
the batch would be re-frozen.

## 3. Tests (synthetic repositories; every pull request JSON points at a real local merge)

`tests/test_manhattan_ops_registration.py` (13): the freeze merge binds and its identities are recorded; an earlier
unrelated pull request (or the base commit with an earlier `merged_at`) cannot set the time (N2 finding 1); a later
pull request that edits the batch is refused, and the original merge stops binding once the batch differs;
uncommitted or untracked changes are refused; six malformed pull-request shapes; a commit off the first-parent
chain; production pins the checkout to the runner's commit; `register` records the binding and records nothing for
an unbound pull request.

Through the real CLI (separate processes, `tests/test_manhattan_ops_entrypoint.py`): a registration bound and
witnessed; a pull request that did not freeze the batch refused before the ledger is opened (ledger unchanged); a
synthetic policy refused outside a rehearsal by the entry-point guard. Every pre-existing entry-point test now runs
with a bound registration and a verified witness.

`tests/test_manhattan_ops_register_workflow.py` (4): the draft is dispatch-only, main-only, in the
`manhattan-ledger` environment and the ledger's concurrency group; checkout at the run's commit with full history;
hash-locked install; repository, commit and policy passed; inputs reach the shell only through `env` and are
checked as numbers; an installed copy must equal the reviewed draft; the install patch carries the draft.

## 4. The synthetic lifecycle (registration, first prediction, restart, rerun, reconciliation)

`python -m manhattan.ops.paper_readiness --families 20 --rehearse` (each step a separate
`python -m manhattan.ops.runner` process, `--rehearsal`: synthetic source, local bare ledger, synthetic freeze
repository, synthetic TSA):

| step | exit | result |
|---|---|---|
| nightly 2026-11-12 (capture only) | 0 | 5 records |
| register (merged 15:00Z, stamped 16:30:00Z ±1 s) | 0 | 54 predictions, `binding: bound`, `witness: accepted`, 54 witnessed |
| nightly 2026-11-16 (first predictions observed) | 0 | 54 attempts registered before their reads, 54 observations |
| nightly 2026-11-17 | 0 | 54 attempts, 54 observations |
| nightly 2026-11-18, hard kill after a protected read | 137 | |
| nightly 2026-11-18 restart (same run id, attempt 2) | 0 | 54 interrupted attempts recovered and retried |
| reconciliation | | 216 attempts = 162 completed + 54 aborted, 0 failed, 0 violations, `access_reconciled: true`; `independent_statistical_tests: null` |

At 10 families: 27 predictions, 108 attempts (81 completed, 27 aborted), 0 violations. Same-day rerun (a second
execution whose results are all duplicates) and concurrent lockout: `test_same_day_rerun_is_a_second_execution_with_duplicate_results_only`,
`test_a_second_process_during_a_live_run_is_locked_out_and_registers_nothing`.

## 5. Installing it (Ethan) and activation conditions

The exact diff is [patches/install-register-workflow.patch](patches/install-register-workflow.patch)
(sha256 recorded in the N1 handoff): a new `.github/workflows/manhattan-ops-register.yml` (the draft below its
header) and CODEOWNERS lines for the workflow, `config/manhattan_witness_policy.json`,
`manhattan/ops/registration.py` and `manhattan/ops/witness.py`. `git apply --check` passes on this branch.

Activation conditions, in order:

1. this branch (or its PR) is reviewed and merged to main by Ethan;
2. the private ledger, its deploy key in the main-only `manhattan-ledger` environment, and the mirror exist
   (ETHAN_OPS_ACTIONS steps 1-4; R09, R10); the hash-locked environment is adopted (R06);
3. Ethan chooses the TSA and commits `config/manhattan_witness_policy.json` (WITNESS.md section 4); without it
   registrations are recorded `provisional` (weight 0) - acceptable for recording, not for evidence;
4. Ethan applies the install patch on main (a protected-path edit: his);
5. Ethan freezes a batch by merging its freeze pull request (merge commit or squash), with route A's
   `AB-NNNN/witness.json` in it, or route B's `MANHATTAN_TSA_URL` variable set;
6. Ethan dispatches `manhattan-ops-register` from main with `batch` and `pr`, and reads the public health record:
   `status: ok`, `binding: bound`, `witness: accepted` (or `absent`/`rejected` with its reason);
7. the anchor custodian retains `python -m manhattan.ops.audit --remote … --print-anchor` (R11) and the auditor
   runs the audit with `--witness-policy` (re-verifies every stored witness).

No session dispatches it, installs it or creates a branch to run it (CLAUDE.md rules 2, 11, 16).

## 6. Limits

- The rehearsal's batch repository is a local synthetic repository and its pull request JSON is synthesised from a
  real local merge; the GitHub API call, the SSH remote, the deploy key and the mirror are not exercised.
- The binding trusts GitHub for `merged_at` and the merge commit id (both server-side); the witness is the
  independent source.
- `--rehearsal` relaxes exactly two things: the checkout need not be at `--commit` (the synthetic batch repository
  is not em-macro), and `--repository` may be absent.
