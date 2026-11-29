# N1 handoff: the paper runner after R04 and R05 (session "N1 — continuation", 29 November 2026)

Branch `claude/manhattan-runner-n1-continuation-6it28z`. Paper only. Synthetic data only. Nothing was dispatched,
installed, enabled or changed in settings, secrets, protected paths, the protocol, thresholds or
`config/manhattan.yaml`. No pull request was opened.

## 1. Starting point and ancestry

| ref | SHA | note |
|---|---|---|
| `origin/main` (base) | `8d5b1d857d1ce7fff59d4b486b40e132b1efe9ea` | Janus quick check 03:17 UTC |
| `origin/claude/manhattan-operational-path-7zaf0s` (previous N1 work) | `18d7387a82685bfb32b83196d01e7c0091fec42b` | 4 commits on merge-base `b41ed81`; not in main, no PR |
| this branch, merge of the two | `296f923` | clean merge; baseline 326 passed, 1 skipped (ops + app suites), as N2 found |

**The ZIP's R05 commit `2e1f8e3a9d8b50d3275a42a47e517e2b34421a82` is not in the live repository.** After
unshallowing, every ref was fetched (1,648 commits); `git cat-file` does not find the object and no branch contains
it. The ZIP (`claude-manhattan-ops-verify.bundle`, `manhattan-ops-r05.patch`) is not in this container, so its refs
and patch base could not be read. R05 was therefore re-implemented here independently (section 2). To reconcile
when the ZIP is available (read-only, in a scratch clone):

    git bundle verify claude-manhattan-ops-verify.bundle && git bundle list-heads claude-manhattan-ops-verify.bundle
    git fetch claude-manhattan-ops-verify.bundle '+refs/heads/*:refs/n1zip/*'
    git merge-base --is-ancestor 18d7387 2e1f8e3 && echo "R05 builds on the operational path"
    git diff 18d7387 2e1f8e3 --stat; git apply --check --3way manhattan-ops-r05.patch
    git diff 2e1f8e3 claude/manhattan-runner-n1-continuation-6it28z -- manhattan/ops/runner.py manhattan/ops/timing.py

## 2. What was built

| item | result | read |
|---|---|---|
| **R05** witness verified by code | `manhattan/ops/witness.py`: RFC 3161 verification (OpenSSL `ts -verify` against a pinned CA only, validated at genTime; SHA-256 imprint of the manifest hash; policy OID, accuracy, clock bounds). Verdicts accepted / absent / rejected (reason recorded); a supplied `verified` flag is refused; responses stored and re-verified by `audit --witness-policy`; synthetic trust policies refused outside a rehearsal | [WITNESS.md](WITNESS.md) |
| **R04** registration bound to the freeze | `manhattan/ops/registration.py`: the PR must be the merge that introduced the batch on main's first-parent chain, byte-identical (git tree) at the runner's commit, into main of the named repository; otherwise nothing is recorded (N2 finding 1). Binding stored in every registration. Draft workflow updated; exact install diff | [REGISTRATION.md](REGISTRATION.md), [patches/install-register-workflow.patch](patches/install-register-workflow.patch) (sha256 `ff7f245c…0d0f4a`) |
| channel | `freeze_pr --channel adaptive`; an adaptive family cannot be frozen as blind; the label reaches every registration | G02 packet §2 |
| H.10 path | `data.synthetic_h10_csv` (FRED shape, H.10's weekly Monday release) served only under `--rehearsal --rehearsal-h10`; `manhattan.ops.h10_rehearsal` runs any reply JSON (N3's G02 records) through freeze, binding, witness, nights, kill, restart, rerun and reconciliation | [G02_DEPLOYMENT_PACKET.md](G02_DEPLOYMENT_PACKET.md) |
| app | shows the runner's own witness verdict (and "synthetic CA"), the bound freeze PR and batch tree; outcome release gates unchanged (allow-list, float/decimal refusal, deny-key walk) | [APP.md](APP.md) |
| readiness | R04, R05 now `blocked_owner` (built); no item `blocked_build` | [PAPER_RUNNER_READINESS.md](PAPER_RUNNER_READINESS.md) |
| H.10 exposure | git evidence completed on a full clone; designation unchanged: previously examined, every segment | [EXPOSURE_AUDIT_FRED_H10.md](EXPOSURE_AUDIT_FRED_H10.md) addendum |
| G02 deployment packet | implemented vs owner setup vs owner decision; minimal sequence; the coordinator's check on N3's records | [G02_DEPLOYMENT_PACKET.md](G02_DEPLOYMENT_PACKET.md) |

## 3. Verification

Rehearsals through the real CLI (separate processes; counts in [rehearsals_n1c.json](rehearsals_n1c.json)):

| rehearsal | registration | attempts | completed / aborted / failed | violations |
|---|---|---|---|---|
| `paper_readiness --families 10 --rehearse` | 27 predictions, bound, witness accepted | 108 | 81 / 27 / 0 | none |
| `paper_readiness --families 20 --rehearse` | 54, bound, accepted | 216 | 162 / 54 / 0 | none |
| `h10_rehearsal` (fixture on `U_FX_H10`, adaptive) | 2, bound, accepted | 12 | 10 / 2 / 0 | none; 10 observations, all on the Monday after their week, 0 reconstructed, 0 missed |
| `h10_rehearsal --reply` **N3's G02 draft** (`c72bdeb`, C0/EW filled as fixture-only values), `--shift-weeks 3` | 3, adaptive, bound, accepted, all eligible | 15 | 12 / 3 / 0 | none; 12 observations (8-11 Dec × 3) on the 14 Dec release, 0 reconstructed, 0 missed |

App demo: `python -m manhattan.app demo --out OUT --workdir WORK`, exit 0: 10 families, 14 hypotheses, 27
executables, 27 registered predictions (23 eligible, 4 ineligible by design), all `witnessed` / `accepted
(synthetic CA)`, bound to synthetic PR #1001; 54 forward attempts completed, 27 screening attempts; runner
projection: 290 records, chain ok, 0 unfinished attempts, 1 missed run (13 November, by design); no float in the
view.

Mutation checks (each guarantee broken in turn; a test fails each time): binding "introduced by this merge",
binding "first-parent", OpenSSL signature check, supplied-verdict refusal.

Tests: see section 5 of this handoff's final report (the session's chat reply) for exact commands, counts and exit
codes at the reviewed head.

## 4. What the synthetic rehearsals do not show

The real FRED fetch, the network, the real calendar's special closures, the GitHub API, the SSH remote, deploy key
and mirror, the hash-locked environment on a GitHub runner, and a real TSA. The batch repositories are local and
synthetic; the TSA is a throwaway CA.

## 5. For Ethan (only what needs him)

1. Review and merge this branch (or ask for a PR); the queue items go in its description (CLAUDE.md: night-shift
   files are not edited on main).
2. Private ledger, deploy key, `manhattan-ledger` environment, mirror; keep sessions out (ETHAN_OPS_ACTIONS 1-4).
3. Choose the TSA and commit `config/manhattan_witness_policy.json` with its CODEOWNERS line (WITNESS.md §4).
4. Apply the registration workflow's install patch on main (REGISTRATION.md §5).
5. Choose the anchor custodian (not the writer) and the owner-blinding custody.
6. Decide G02's open choices from N3's packet; freeze it (`--channel adaptive`); dispatch registration; authorize
   the recording start (first manual run, then the schedule).

Queue items for the night shift (record on dev; not edited here): R04 and R05 engineering done, owner steps remain;
`freeze_pr --channel`; `--rehearsal-h10` and `h10_rehearsal`; the ZIP's R05 commit to be reconciled when supplied;
S16 acceptance probe GAP-03 no longer counts the app as an HTE evidence producer (a false failure introduced with the
app on the operational-path branch).

Coordinator notes (N3's G02 at `c72bdeb`): its A5 blocker (`freeze_pr` hard-coded blind) is fixed here; its B2
assumes OpenTimestamps while R05 here verifies RFC 3161; its draft runs end to end on the runner with A1/A2 filled
([G02_DEPLOYMENT_PACKET.md](G02_DEPLOYMENT_PACKET.md) section 4b).
