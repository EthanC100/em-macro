# G02 deployment packet: the smallest viable start of paper recording

Session N1 (continuation), 29 November 2026. Paper only. Engineering side of starting to record the first Genesis
family, G02, on the always-on paper runner. **G02's strategy (mechanism, prediction, grid, timing values) is N3's**
and goes through the coordinator to Ethan; nothing here designs or chooses it. Ethan owns the freeze, credentials,
private infrastructure, workflow activation and any real-data authorization.

**Coordination status.** N3 pushed its G02 records at `c72bdeb` on `claude/manhattan-genesis-n3-1xkz4i`
(`docs/manhattan/genesis/G02/G02.reply.draft.json`, owner packet `G02_OWNER_PACKET.md`) while this packet was being
written; they are not merged into this branch (they are N3's). Section 4b runs them through the runner. No
coordinator session was reachable from this session, so this packet is the N1 input for the coordinator. Two
points to reconcile there: N3's A5 (the `freeze_pr` channel blocker) is fixed on this branch (`--channel
adaptive`); N3's B2 assumes an OpenTimestamps witness, while the verifier built here (R05) is RFC 3161 because
OpenTimestamps needs a Bitcoin block-header source (WITNESS.md section 2). Either way the choice is Ethan's.

## 1. Status at a glance

| requirement | implemented and tested (this branch) | owner setup (Ethan) | owner decision (Ethan) |
|---|---|---|---|
| G02 records compile and run on the runner | H.10 universe `U_FX_H10`, `calendar` signal kind, `us_fed_fx` calendar, FRED capture, weekly-release handling; rehearsal through the real CLI on synthetic H.10-shaped data (`manhattan.ops.h10_rehearsal`) | | approve G02's binding: cost model and sizing (`C0`/`EW` exist only as test fixtures) |
| actual channel recorded | `freeze_pr --channel adaptive`; an adaptive family cannot be frozen as blind; channel carried into every registration | | |
| freeze | `freeze_pr.prepare` (manifest, Merkle root, PR body); mechanical critic runs in code | | merge the freeze PR (merge commit or squash) |
| registration bound to the freeze | R04: `registration.bind` (13 + 1 tests, CLI tests) | install the registration workflow (exact diff: `patches/install-register-workflow.patch`) | authorize installing it |
| verified timing witness | R05: `witness.verify` (RFC 3161, OpenSSL, pinned CA; 16 tests, CLI tests, auditor re-verification) | commit `config/manhattan_witness_policy.json` and its CODEOWNERS line | choose the TSA and route A or B (WITNESS.md §4) |
| private ledger | `store` (hash chain, journal, lock, recovery), mirror verification | create `manhattan-ledger`, deploy key, `manhattan-ledger` environment limited to main (ETHAN_OPS_ACTIONS 1-3) | |
| writer key and environment | workflows read the key from the environment secret only; never printed | as above | |
| independent anchor custody | `audit --print-anchor` and `audit --anchor … --witness-policy …` | a custodian other than the writer retains each night's anchor | who the custodian is (D-7, R11) |
| mirror | `--mirror`, `verify_mirror` | create it (step 4) | provider |
| access controls (blinding) | public output is the health record only; app outcome-blind (release gates in force) | sessions kept out of the ledger (step 3) | whether the owner should be technically unable to read forward values (PAPER_RUNNER_READINESS §5) |
| hash-locked environment | `requirements-manhattan-runner.lock`; the registration draft installs it | adopt it in `manhattan-ops-runner.yml` (R06) | |
| authorized recording start | nightly runner (dispatch-only, main-only, schedule off) | first run by hand, then the schedule (step 9) | authorize the recording start |

**Not needed to start recording G02** (they gate other things): the blind-generator environment and its isolation
kit (R12; G02 is adaptive), the critic *agent* (R08; the mechanical critic in `freeze_pr` produces the required
critic records, and whether a model review is also required is Ethan's call), reserve, promotion and claims (stay
off, R13), the evidence gates G-1..G-6 and B-1..B-3 (R14: recording proceeds, evidence does not count), and the
10-family threshold of R01 (a one-family batch records; the readiness tool's threshold is a target, not a gate in
code).

## 2. What G02 must satisfy to run on the runner (interface for N3, through the coordinator)

From the code at this branch (file references):

- **Universe and binding.** `primary_binding.universe_id = "U_FX_H10"` (`manhattan/ops/compiler.py` `UNIVERSES`):
  BRL, MXN, ZAR, each the dollar value of one unit (`1 / DEX*`, `data.parse`), **spot only** (no carry or event
  series, so `carry`/`event` kinds cannot compile on it). Cost models: `C0`, `C2BP`, `C5BP`, `C10BP`; sizing `EW`,
  `VT10` (`COST_MODELS`, `SIZING`). Which one is G02's real binding is an owner decision; tests use `C0`/`EW` as
  fixtures only.
- **Signal.** The `calendar` kind takes `start_day` and `end_day` (1-31, `start_day <= end_day`; `KINDS`). How a
  month shorter than `end_day` is handled is the compiler's behaviour, which N3 must state against
  `compiler.py` (this packet does not reinterpret it).
- **Domain and sources.** `domain: "fx_daily"`; `data_sources` validated by `manhattan.availability`
  (`frequency: daily`, `period_label: observation_date`, `availability.kind: daily_lag` with a reference and an
  explicit day mapping). The fixture in `h10_rehearsal.fixture_reply()` is a schema-valid example, not a proposal.
- **Timing.** `timing.calendar: "us_fed_fx"`, `horizon_sessions >= 1`, `execution_lag {minutes, sessions}`,
  `data_cutoff` before registration and before the first observation, optional `declared_first_observation`
  (`timing.validate_timing`, `assess`). The registration time R is the later of the merge and the verified stamp;
  the first observation is the first `us_fed_fx` close (17:00 New York) after R plus the lag.
- **H.10 cadence (checked by N3 against the Federal Reserve's H.10 page).** Released weekly, Mondays 16:15 New
  York, holding the previous week's dailies; no revisions. The runner handles it: each night captures the FRED CSV;
  a value is available on its day + 1 at the earliest and is late only if first seen more than 10 days after
  (`SOURCES` grace); a session is `missed` only after lag + grace (11 days). Consequence for G02: forward
  observations arrive once a week, on the Monday-night run, for the whole previous week (rehearsed: section 4). A
  signal that needs an H.10 value of the day before its decision cannot have it in real time; a date-only calendar
  signal is unaffected. The registration-time eligibility rule assumes next-day publication, which is conservative
  (it can only mark a window as begun earlier).
- **Channel.** G02 is written outside the isolated blind environment: freeze it with `--channel adaptive`. Its
  forward observations still carry weight when eligible, witnessed and not reconstructed
  (`ledger.forward_observation_weight`); its reserve weight is 0.
- **Exposure.** H.10 history is *previously examined, every segment* ([EXPOSURE_AUDIT_FRED_H10.md](EXPOSURE_AUDIT_FRED_H10.md),
  completed on a full clone in this session; unchanged). Only post-freeze forward observations bear evidence.

## 3. The smallest viable sequence (owner steps in **bold**)

1. Engineering review and merge of this branch (R04, R05, H.10 rehearsal, channel flag). **Ethan merges.**
2. **Create the private ledger, deploy key, `manhattan-ledger` environment (main only), mirror; keep sessions out**
   (ETHAN_OPS_ACTIONS 1-4). **Adopt the hash-locked environment in the runner workflow** (R06). **Protect the ops
   switches** (step 8, R07).
3. **Choose the TSA; commit `config/manhattan_witness_policy.json` and its CODEOWNERS line** (WITNESS.md §4).
   Without it, registrations are provisional (weight 0): recording works, evidence cannot.
4. **Apply `docs/manhattan/ops/patches/install-register-workflow.patch` on main** (REGISTRATION.md §5).
5. **Choose the anchor custodian** (not the writer, D-7) and the owner-blinding custody (PAPER_RUNNER_READINESS §5).
6. N3's G02 records, validated by the coordinator (section 5), go into a freeze PR made with
   `python -m manhattan.ops.freeze_pr --channel adaptive …`; route A stamps the manifest hash and commits
   `AB-0001/witness.json` in the same PR. **Ethan decides G02's open choices (binding, cost, sizing, protocol
   version: N3's decision packet) and merges the freeze PR.** Merging authorizes the freeze; it does not certify
   timing.
7. **Ethan dispatches `manhattan-ops-register` from main** (`batch`, `pr`); the health record must read `status: ok`,
   `binding: bound`, `witness: accepted`.
8. **Ethan runs `manhattan-ops-runner` once by hand from main, then enables the schedule** (step 9). That is the
   authorized recording start. The custodian retains the anchor after each run; the auditor runs
   `python -m manhattan.ops.audit --remote … --anchor … --witness-policy …`.

## 4. Rehearsal evidence on this branch (synthetic; real CLI; separate processes)

`python -m manhattan.ops.h10_rehearsal` (fixture; the same path takes `--reply G02.json`): one adaptive family, one
calendar hypothesis on `U_FX_H10`, two executables; H.10 sources served synthetic FRED-shaped bytes with the weekly
release (`--rehearsal-h10`, only under `--rehearsal`):

| step | exit | captures | attempts | observations |
|---|---|---|---|---|
| Thu 12 Nov nightly | 0 | 3 | 0 | 0 |
| Fri 13 Nov register (merged 15:00Z, stamped 16:30Z) | 0 | | | 2 witnessed, bound, channel adaptive |
| Mon 16 Nov nightly (release through 13 Nov) | 0 | 3 | 2 | 0 |
| Tue 17 Nov nightly | 0 | 0 | 2 | 0 |
| Wed 18 Nov killed after a protected read | 137 | | | |
| Wed 18 Nov restart | 0 | 0 | 2 (2 recovered) | 0 |
| Mon 23 Nov nightly (release through 20 Nov) | 0 | 3 | 2 | 10 (16-20 Nov × 2), none reconstructed |
| Mon 23 Nov rerun | 0 | 0 | 2 | 0 |

Reconciliation: 12 attempts = 10 completed + 2 aborted, 0 failed, 0 missed observations, 0 violations,
`access_reconciled: true`, `independent_statistical_tests: null`. Test:
`tests/test_manhattan_ops_h10_rehearsal.py`.

**Limits.** The bytes are synthetic (a random walk around 100, never a real rate); FRED, the network, the SSH
remote, the deploy key, the mirror, the real calendar's special closures and the GitHub API are not exercised. A
real-data engineering pilot (REAL_DATA_PILOT_PLAN.md) needs Ethan's authorization and is not run.

### 4b. N3's G02 draft through the same path

N3's `G02.reply.draft.json` at `c72bdeb` leaves `cost_model_id` and `sizing_id` null (owner decisions A1, A2), so
`parse_reply` refuses it as it stands (correctly). With `C0` / `EW` filled in as **fixture-only** values (N3's own
fixture convention, not a proposed binding), the section 5 checks give: parse OK; compiler errors `[]`; critic
blocks `[]`; **3 executables**. `python -m manhattan.ops.h10_rehearsal --reply G02.fixture-binding.json --channel
adaptive --shift-weeks 3` (its `data_cutoff` is 2026-11-29, so the sequence moves three weeks: capture Thu 3 Dec,
merge 15:00Z and stamp 16:30Z Fri 4 Dec, nights 7, 8, 9 (killed, restarted) and 14 Dec, rerun):

| result | value |
|---|---|
| exits | 0, 0, 0, 0, 137, 0, 0, 0 (`passed: true`) |
| registrations | 3, all `adaptive`, `witnessed` (verified by the runner), `bound`, **eligible** |
| first observation | 7 Dec (first close after R plus the declared 1-session lag) |
| observations | 12 = 8-11 Dec × 3, all recorded on the 14 Dec run (H.10 release of 14 Dec), 0 reconstructed, 0 missed |
| attempts | 15 = 12 completed + 3 aborted (the killed night, retried), 0 failed; `access_reconciled: true`; 0 violations |

So N3's G02 compiles and records on the runner as built, once Ethan fills A1 and A2. Counts only, in
[rehearsals_n1c.json](rehearsals_n1c.json); no market data.

## 5. The check for the coordinator to run on N3's G02 records

With N3's records as one reply file `g02.json` (`{"families": [{"family": {...}, "hypotheses": [...]}]}`):

    python -c "import sys; from manhattan.generate import parse_reply; parse_reply(open(sys.argv[1]).read(), 'adaptive')" g02.json
    python -c "import sys, json; from manhattan.generate import parse_reply; from manhattan.ops import compiler as CP, critic_rules as C; f, h = parse_reply(open(sys.argv[1]).read(), 'adaptive'); print([e for x in h for e in CP.check_hypothesis(x)]); print([r['blocks'] for r in C.review(f, h) if r['block']]); print(sum(1 for _ in CP.iter_batch(f, h, 'c' * 40)))" g02.json
    python -m manhattan.ops.h10_rehearsal --reply g02.json --channel adaptive --json g02-rehearsal.json

Pass: the first prints nothing, the second prints `[]`, `[]` and the executable count, the third exits 0 with
`passed: true`. This checks that G02 parses, compiles against `U_FX_H10` with the binding it names, passes the
mechanical critic and runs the full registration-to-reconciliation path. It does not approve the binding (an
owner decision) and uses no market data.

## 6. Decisions that are Ethan's (G02 start only)

1. Authorize the recording start for G02 alone (one adaptive family), or wait for more Genesis families.
2. The TSA and its trust policy, and route A (stamp in the freeze PR) or B (stamp at registration).
3. The anchor custodian (not the writer) and whether the owner must be technically unable to read forward values.
4. G02's binding, cost model, sizing and protocol version, and the other choices in N3's G02 decision packet.
5. Installing the registration workflow and enabling the runner's schedule.
