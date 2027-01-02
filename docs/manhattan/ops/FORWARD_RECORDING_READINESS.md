# Forward recording: readiness (route A)

**Status:** 21 December 2026, worker 03. Route A ends in live forward recording: the frozen families' predictions are
observed every night on public data, and the observations are timestamped, anchored and sealed until evaluation
under the validated protocol (FORWARD_RECORDING_CAMPAIGN.md section 2, "Prepare early forward recording"). This page
covers four things:
- what exists on main;
- what session N1 left on its unmerged branch `claude/manhattan-runner-n1-continuation-6it28z`;
- what this round built;
- what only Ethan can do. That part is one checklist (section 4), with recommended defaults.

## 1. What exists on main, and works (tested on synthetic data)

| piece | where | what it does |
|---|---|---|
| nightly runner | `manhattan/ops/runner.py` (`nightly`, `register`, `issue-body`) | in order: open and verify the chain, reconcile, lock, recover attempts, missed runs, capture before evaluate, one registered forward attempt per prediction per night, observations and terminals in one journalled write, heartbeat, unlock, mirror and verify |
| observation plan | `manhattan/ops/forward.py` `plan` | `observation` and `missed_observation` records with eligibility, reconstruction and weight flags; `manhattan.access` recomputes and refuses anything else |
| private ledger | `manhattan/ops/store.py` | hash-chained records with nonces and provenance, a write-ahead journal, a lock, a mirror; crash-tested at every stage |
| registration timing | `manhattan/ops/timing.py` | registration time is the later of GitHub's `merged_at` and the witness time; `provisional` without a verified witness; weight 1 only if eligible and witnessed |
| blinding | `manhattan/ops/blinding.py` | public output is one fixed-schema health record; stdout and stderr are redirected to the private log |
| workflow | `.github/workflows/manhattan-ops-runner.yml` | dispatch-only from main, environment `manhattan-ledger`, `contents: read`, no artifacts; the schedule is commented out |
| owner steps | `docs/manhattan/ops/ETHAN_OPS_ACTIONS.md` | ledger repository, deploy keys, environment, mirror, blind repository, CODEOWNERS, first run |

## 2. What is missing, and what this round built

| gap (survey, 21 December) | state now |
|---|---|
| **Performance sealed from the owner in the freeze role.** Today the separation is only procedural ("Ethan can read everything", `blinding.py`), and the campaign's required test did not exist | **Built:** `manhattan/ops/seal.py`. Forward outcome values are encrypted to the outcome custodian's X25519 key before they exist anywhere in the ledger: records, journal, mirror and git history. The writer holds only the public key and a pepper. Sealing is deterministic, so nightly re-planning dedupes and `access` checks still compare equal. With `MANHATTAN_REQUIRE_SEAL=1` the runner refuses to record in the clear. Tests: a sealed run holds no value anywhere in the ledger repository's history, only the custodian opens it, a wrong key or a forged record is refused, and opened values equal an unsealed run's |
| **External anchoring.** The OpenTimestamps head anchor was "not built" (LEDGER.md) | **Built:** `manhattan/ops/anchor.py`. A nightly statement `{records, head}` holds no outcome; it is stamped with OpenTimestamps (`ots`), and `verify` proves every anchored head is still a prefix of the chain. Tests: removed or rewritten history is detected. CLI: `python -m manhattan.ops.anchor` |
| **Recording at freeze for every enrolled family.** The runner skips, without a record, a prediction that is unregistered or whose sources are not served | **Built:** `manhattan/ops/enrol.py`. Every frozen prediction is `recording`, `awaiting_first_session`, `not_registered`, `source_not_served`, `late_start` (not started at its first eligible session) or `gap` (sessions due without a record). Counts only. Tests cover each status |
| registration witness verification (RFC 3161), the registration workflow, the anchor audit, the paper-runner readiness table R01-R14 | on N1's branch (`witness.py`, `registration.py`, `audit.py`, `paper_readiness.py`, `patches/install-register-workflow.patch`), **not merged**. Merging it is a review step (section 4, step 1) |
| workflow wiring for sealing, enrolment and anchors | drafted in `docs/manhattan/ops/drafts/manhattan-ops-runner.forward-steps.yml` (environment values, installs, two steps). Ethan applies it; no session edits the workflow |
| frozen batches | none yet (`data/manhattan/batches` is absent). The first 10-20 families come from chat 02's catalogue, frozen by Ethan |

**What a frozen prediction is (R5, aligned with chat 01's stages module and the million-screen pre-registration).**
- **A frozen prediction** is one surviving **primary executable** of an enrolled family. It is a `passed` Terminal
  of `manhattan.screen.stages`, written to the attempt log by `manhattan.hte.screen_stages`. Robustness bindings
  are never predictions.
- **A family's portfolio `P_f`** is `stages.portfolio_members(...)[family]`. It is fixed at freeze and never
  changes afterwards.
- **Retired executables** appear in the freeze manifest with their terminal stage and reason (`a`, `b` or `c`).
  They are never in `P_f` and are never recorded forward.

**Batch size and N_F (R7).**
- The first forward batch may be small, for example 15 families.
- `N_F = 300` is fixed before the first freeze and never refitted (v4.0 C2).
- The equal γ split applies within each enrolment time: the families enrolled at one freeze share that time's γ
  equally. A later, larger batch does not change an earlier batch's split.

The agent side of recording is ready on synthetic data. What remains is custody, credentials and switches.

## 2b. What the weekly e-process needs, and where the recorder keeps it (master item 13)

Checked against chat 01's specification: Protocol v3.1 sections 2.2-2.4 and 6, and `manhattan.stats.eprocess`,
`elond` and `tailrisk`. The weekly process stays; the daily one was rejected. Before this round the recorder kept
only the daily observations. `manhattan/ops/eprocess_record.py` fills the gaps; it reuses chat 01's functions and
does not re-implement them.

| need | record | sealed or public | state |
|---|---|---|---|
| per enrolled family: id, enrolment time, γ position | `eprocess_freeze`: `(j_first, n, r)`, γ = the batch's Σ γ(j; 300) / n (R7) | public | **built** |
| `P_f` members (XB- id and hypothesis of each surviving primary executable) and their weights `1/(m_h H_f)` | `eprocess_freeze` | public | **built** |
| start-up history: at least 252 days of each component's daily returns before the freeze, plus the 756-day hedge window of factor returns | `eprocess_freeze` (`startup`, `factors`), with their hashes and day counts public | **sealed**: these days are after the exploration fence | **built; needs a decision, see below** |
| daily: net return after costs and its value date | the existing `observation` (`net`, `date`) | sealed | existing |
| daily: PIT timestamp | `observation.pit_available`, the latest first-seen day of the session's inputs | public | **built** (`ops.forward`) |
| daily: eligibility, reconstruction and weight flags | `observation` (`eligible`, `reconstructed`, `evidential_weight`); the `P_f` weight is fixed in the freeze record | public | existing |
| daily: core factor returns (to re-estimate β from the past) | `eprocess_day` | sealed (licensed market data; with `P_f` they would undo the hedge) | **built**. The core factors themselves are not frozen yet (Protocol §2.2: "not yet built"). Until they are, β = 0 and X = r |
| weekly, per component: hedged `P_d`, EWMA state (the two sums), `P_w`, `s_w`, `Z_w`, `Y_w = max(Z_w, −6)`, the bet decision (`VR̂` over the prior 252 standardised days), the six log-wealths | `eprocess_week`, with `input_sha256` (a hash chain over the input days) per component | sealed; the hashes are public | **built**; equal to `stats.eprocess` on 5-day weeks (tested) |
| weekly guard (`t`, `ΣZ`, `ΣZ²`, the variance at `m = 52`) and tail state (`ΣY`, `ΣZ`, `N_trunc`, worst week) | `eprocess_week` | sealed | **built** |
| e-LOND: family wealth and guard at each week's end, the running `R`, every rejection with its week | `eprocess_elond` | sealed; the week and the payload hash are public | **built**; equal to `stats.elond.run` (tested) |

**How it runs without Ethan seeing outcomes.**
- The nightly runner already holds each executable's daily net return in the clear, in memory, from the
  first-seen captures and the frozen executables. It seals the value before writing it.
- The weekly step runs in the same job. It recomputes every component's daily series from the captures (first-seen
  values only, so a revision never rewrites the process), hedges them, evaluates the weeks that are due (7 days
  after each week ends, §6.6), and runs e-LOND.
- It writes sealed payloads and public hashes only, and prints nothing but counts.
- The runner holds only the custodian's **public** key and never opens an earlier record. The process is a
  deterministic function of the captures, so sealing never delays it, whichever custody route 03-D26 chooses
  (custodian, time-lock or hybrid).
- Rejections stay sealed but are timestamped: the nightly OpenTimestamps anchor covers the ledger head, so when a
  rejection happened is provable later.
- At evaluation the custodian opens the records. `eprocess_record.verify_weeks` recomputes every snapshot and the
  e-LOND path from the opened daily values and checks the hash chains.
- **Limit (procedural):** someone who can read the captures and run the frozen executables could recompute the
  returns. The ledger never holds them in the clear, and Ethan's freeze-role rule is not to run that computation.

**Open points for master and Ethan:**
1. **Start-up history: option A (decided by master, 2026-12-22; chat 01 writes it as v4.0 C9).**
   - Only the sealed runner computes the post-2019 days before the freeze, from captures. Reconstructed days are
     labelled, and the freeze record counts them publicly (`startup_reconstructed_days`).
   - These days feed only the start-up state: the EWMA scale, the VR window and the hedge β/κ. They are never
     displayed, and never enter wealth, the guard, the tail record or any statistic (`component_weeks`, tested).
   - **Burn-in fallback, per component:** when a member has fewer than 252 recorded start-up days, the freeze
     record sets `burn_in` for its hypothesis component and the family portfolio. Weeks starting within the first
     252 forward trading days then place no bet and enter no statistic. There is no burn-in-only path otherwise.
   - **VR fail-closed:** a week whose VR window (the 252 trading days before it) holds fewer than 252 recorded
     standardised days places no bet and records `vr: null`. `stats.eprocess.weekly_variance_ratio` would return
     VR = 1 there; the wrapper does not, and `manhattan/stats/eprocess.py` is unchanged.
   - **Missing days:** a day with no capture is not a return. The EWMA runs over recorded days. A week with none
     stays open and joins the next recorded week with scale `s·√(weeks)` (§6.6).
2. **Calendar weeks.** The recorder uses ISO calendar weeks with `s_w = √(days in the week) · s_d`, as §6.1 says.
   `stats.eprocess` uses 5-day blocks (for the simulation). The two are identical when every week has 5 trading
   days, which is how the test checks them. A holiday week differs only in the number of days.
3. **Wiring (built, 22 December 2026).** `manhattan/ops/eprocess_step.py` is the nightly weekly step:
   - `weekly_intents(freezes, series, asof, have=store.get)` returns the sealed `eprocess_week` and
     `eprocess_elond` intents of the weeks that are due (7 days after they end). Replays are idempotent: same keys,
     same deterministic bytes.
   - The health record gets counts only.
   - Rehearsed end to end through the ops Store with sealing on (`tests/test_manhattan_ops_eprocess_step.py`):
     freeze, nightly runs, a replay that appends nothing, the custodian opens every record, and `verify_weeks`
     recomputes them.
   - The runner hook is `docs/manhattan/ops/drafts/runner-eprocess-step.patch`, unapplied (03-D27; a test keeps it
     applying cleanly). It touches `runner.py` (collect each prediction's daily net, call the step after the
     observations, under the lock) and `blinding.py` (three health counters). Applied in a scratch worktree, the
     runner, forward-recording and blinding tests pass.
   - **Start-up window: drafted as a proposal behind a disabled flag** (decided by master under Ethan's
     delegation, 2026-12-22; for review with N1's merge). The live access rules are unchanged. See the note for N1
     below.

**Note for N1: the C9 start-up window (`manhattan/ops/startup_state.py`, `ENABLED = False`).**
- **What.** A forward attempt declares a third window, `startup_state`: role forward, the evaluation window's
  domain and data identity, read from 830 weekdays before the freeze day to the day before the first observation.
  The state taken from it is the executable's last 756 sessions strictly before the freeze day (C9-A1 rule 6;
  revised after chat 04's U1, U3 and U5, section 2e), so the e-process series never moves between nights. The
  signal warm-up then ends the day before the start-up window. Like the warm-up, the window fails closed on any
  configured reserve window (D-3).
- **Never displayed, never public.** The window's dates are public (part of the declaration); its values never are.
  `forward.plan` emits observations only from the first observation, and `access.result_fits` refuses any result
  dated before the evaluation window. The start-up net returns go only to the sealed `startup` of the
  `eprocess_freeze` record (public: digest and day counts) and, in memory, to the nightly e-process step, whose
  records are sealed. `startup_state.matches_freeze` checks each night's recomputation against the frozen digest.
- **The change, unapplied:** `docs/manhattan/ops/drafts/access-startup-state.patch` (`access.py`: the purpose,
  the declaration rules via `startup_state.check_declaration`, D-3 for the window, and `forward_window` opening
  from the warm-up with `signal_start` at the start-up start; `runner.py`: `forward_attempt` declares the window
  when enabled). `runner-eprocess-step.patch` applies after it and takes the series from the start-up start
  (`startup_state.series`). A test keeps both applying in that order.
- **With the patch applied and the flag off,** every attempt declares and opens exactly what it does today, and a
  declared start-up window is refused ("disabled flag"). In a scratch worktree with the patch applied, the access,
  attempts and runner tests pass unchanged (209). With both patches applied, the start-up, e-process step,
  runner, forward-recording and blinding tests pass (86).
- **Tests** (`tests/test_manhattan_ops_startup_state.py`): the declaration rules, the split, the flag shipped off,
  and the patch applying run always. Four end-to-end tests run only with the patch applied: flag off changes
  nothing; flag off refuses a declared window; flag on, 252+ start-up days are computed and none of their values
  appears in any public Store payload (while forward values, unsealed, are detected); a reserve day inside the
  window is refused (D-3) and nothing is written.
- **Not covered:** the core factors' 756-day hedge window (factor returns, not executables), which the freeze
  record also seals. It comes from the factor captures, not from an attempt window.

## 2f. Chat 04's confirm review (H1, H2), fixed on this branch with master's decisions (22 December 2026)

Chat 04's `STARTUP_STATE_REVIEW.md`, section "Confirm review" (claude/m04-hb-model @ cfe2cb2); its synced test files
are in this suite with H1 and H2 unmarked.

| finding | fix (decided by master) |
|---|---|
| H1: a member that drops out after its weeks are stored stalls e-LOND for ever | The runner computes every enrolled member's series every night from the first-seen captures: each enrolled prediction is registered for life, so its forward attempt runs nightly, and an instrument that stops trading has missing days, not a missing series. A series absent tonight is therefore a failed computation: if its family has a stored week, nothing of the family is written, that night's e-LOND step is skipped, and `eprocess_series_missing` / `eprocess_elond_skipped` raise the alarm. A family with no stored week stays idle at wealth 1 (G3). Chat 04's H1 test now gives the member a series whose captures stop; a second test checks the pause and alarm |
| H2: one conflict stops e-LOND for every family | A differing digest at week k is written once (the store records the conflict) and a public `eprocess_stop` record (family, week, reason, both digests) holds the family at week k-1's state: wealth constant, no guard, no new claim. The ledger's stop records are read every night (`stops_from`), so the path is reproducible. e-LOND continues; steps stored at or after a stop are kept as written. Only an e-LOND step conflict while no family is stopped is a global fault: recorded once, e-LOND stops (`eprocess_elond_stopped`). Chat 04's G2 test now checks that no later week of the family is written and that e-LOND runs on the held state |
| H1b: a configuration omission silently skips an enrolled member every night | `eprocess_step.config_problems` names each enrolled member missing from the batch manifests or needing a source the run does not configure. With C9 on, the runner patch refuses the night before any capture: the members go in the public health field `eprocess_config_missing`, and the run fails loudly. The freeze-night computation (U8) must call the same check and refuse the freeze. Chat 04's G2 test also asserts that the held wealth is the stored week k-1 value, not 1 |
| note (master) | the first observation's own day is the first e-process day (a legitimate forward return: its position was set at the previous close and it is realised after the freeze), while `forward.plan`'s observations start the session after it. So the e-process and the observation ledger differ by that one day, consistently every night |
| H3 / U8 | **built** (`manhattan/ops/eprocess_freeze.py`, behind the C9 flag; tests `test_manhattan_ops_eprocess_freeze.py`, synthetic, with a stub of chat 01's core-factor API). `freeze_night` refuses with the flag off; refuses unless every member's registration is witnessed on one day (H3: that day is the anchor); refuses on `config_problems` (H1b); refuses before the core factors unless `unhedged_for_life` (freeze order); seals each member's last 756 sessions before the freeze (`state_of`); fills one factors slot **per family** on its own calendar (U8-2: its last 756 sessions before the freeze, its domain's `hedge_names`) through chat 01's 5a7003a2 API: `regression_set(series, names, days, min_rows=252)`, `hedge_matrix -> (C, closed, live)`, `X = C[rows]`; fewer than 252 rows or a missing value refuses the freeze (never filled). `core_api` is the one adapter: an older module is a `FreezeError` (U8-1). Every refusal, the core-factor hash and the core-factors-with-unhedged conflict included, is a `FreezeError` raised before any computation (U8-4); registration stamps need a full time with an offset and are anchored on their UTC date (U8-5); start-up days are labelled reconstructed by master's U8-3 rule, derived from each series' first-seen days (`reconstructed_from_seen`: a day whose value was first seen after that day's next session on the family calendar, or whose first-seen day is unknown), counted publicly as `startup_reconstructed_days`; an explicit `reconstructed` override exists for tests. An empty regression set, or core factors with fewer than 252 factor days, refuse the freeze (`freeze_record` too): never hedged on nothing. Chat 04's review tests (`test_manhattan_freeze_night_review.py`) run without xfails. A test runs the frozen record through the nightly step with the check on: no mismatch, and a changed start-up value is caught. **Still to wire:** the runner hook that calls it on the first night after a batch's witnessed registration needs the batch's surviving-primary list (chat 01's screen), the frozen core-factor record and chat 01's provider (after #123 merges); and the nightly factor returns for the hedge after the freeze |

## 2e. Chat 04's start-up window review (U1-U9) and E1-E5 fix review (G0-G3), fixed on this branch

Chat 04's `docs/manhattan/STARTUP_STATE_REVIEW.md` (claude/m04-hb-model @ a24557f, last section @ 45188ee). Decisions
by master under Ethan's delegation, 22 December 2026: U3 option (a), 756 sessions for the hedge, as in C9-A1 (chat
01's PROTOCOL_v4.0_NOTES @ b29cbefa); G0-G3 as below. Chat 04's two test files are in this suite with every xfail
removed (`test_manhattan_ops_startup_state_review.py`, `test_manhattan_ops_eprocess_fix_review.py`).

| finding | fix |
|---|---|
| U1 window anchored to the first observation | C9-A1 rule 6: the state is the executable's last 756 sessions strictly before the freeze day (`startup_state.split(res, freeze_day)`); the declared read runs from 830 weekdays before the freeze day to the day before the first observation, so every day read is declared; days from the freeze to the first observation are neither state nor observations (left out of the e-process series). U1's test now calls `split` with the freeze day and keeps both assertions |
| U2 series ignored the flag | `series` refuses while `ENABLED` is off, and the runner hook runs the step only with the flag on |
| U3 hedge window | 756 sessions (C9-A1); the freeze record lists members below 756 (`hedge_window_short`) |
| U4 | fixed earlier (E1) |
| U5 margin | 830 weekdays hold 756 sessions on any calendar with 237 or more sessions a year; the state counts sessions, not calendar days |
| U6 small values | `assert_not_public` also looks for the Store's fixed-point form (`spec.canonical_bytes`) |
| U7 last-bit sensitivity | `eprocess_record.canonical` (12 significant digits) before every digest and seal; one `startup_digest` (dates and net) for the freeze record and the nightly check. U7's test digests with `startup_digest` (the freeze record's own function) |
| U8 wiring | the nightly step checks every member's start-up state against the frozen digest (`matches_freeze`) when C9 is on; a mismatch stops that family only (idle in e-LOND, `eprocess_startup_mismatch`). **Still open:** the computation that writes the `eprocess_freeze` record (with its sealed start-up and the factors) on the freeze night needs the core-factor captures, which are not built |
| verified | in a scratch worktree with both patches applied: the start-up, e-process (record, step, chat 04's three review files), runner, forward-recording, blinding, attempts and binding-access tests pass (298) |
| U9 patch tests in the applied state | both tests apply the drafts in order on copies of the files, or reverse them in reverse order once applied |
| G0 unknown first-seen day | a value with no first-seen day is taken as seen tonight |
| G1 late whole week scaled twice | `s_w = s_d·√(trading days covered since the last recorded week)` |
| G2 later weeks built on a rejected week | a differing digest is written once (the store records the conflict), then that family writes nothing more and no e-LOND step is written, until the custodian resolves it (`eprocess_families_stopped`, the health alarm); digests use canonical rounding |
| G3 one waiting family blocks e-LOND for ever | coverage is decided once: a freeze fact under C9, otherwise by the values first seen by the first test week's due day, with the burn-in fallback (C9 rule 4) on a public `eprocess_coverage` record. A family whose member has no series tonight writes nothing and enters e-LOND idle (wealth 1, no guard). E4's test (chat 04's file) is updated to this decision |

## 2d. Chat 04's e-process step review (E1-E5), fixed on this branch (22 December 2026)

All five findings were accepted by master. Tests: `tests/test_manhattan_ops_eprocess_step.py` (E1-E5 section);
chat 04's `tests/test_manhattan_ops_eprocess_step_review.py` is brought in with its four xfails removed (the E2 test passes first-seen days, the interface of the fix).

| finding | fix |
|---|---|
| E1 (high) union calendar: another market's holidays were NaN days, the VR window never filled, and a later batch changed earlier records | each family runs on its own members' calendar (`family_days`); a day's component is the mean over the members trading that day with a recorded value; the VR window is the last 252 **recorded** standardised days; `s_w` uses the recorded days of the week; `week` is an absolute calendar-week id (`week_id`), so adding a batch never renumbers or rewrites another family's records (tested) |
| E2 (high) a late value silently rewrote a due week | the runner passes each day's first-seen day (`seen_days`, as `pit_available`); a forward value first seen after its week was due is missing on its day and enters the next week due on or after it was seen, as a gap return (`late_shift`; start-up days are never moved); an existing key is compared by its public digest, and a different digest is written again so the store records a `conflict` (counted as `eprocess_conflicts`), never skipped |
| E3 a member absent from the series raised KeyError after the observations were written | an absent member is missing on every day |
| E4 weeks were written before the start-up history was there | nothing is written for a family until every member has 252 recorded start-up days or its component declared a burn-in (`startup_covered`); while any family waits, no e-LOND step is written (`eprocess_families_waiting`); the runner patch applies only after `access-startup-state.patch` |
| E5 `freezes_from` sorted by the batch id string | sorted by freeze time, then `j_first`, then batch |

## 2c. Chat 04's recorder review (R1-R14), fixed on this branch (22 December 2026)

Write-up and tests: `docs/manhattan/RECORDER_REVIEW.md` and `tests/test_manhattan_ops_recorder_review.py` on
`claude/m04-hb-model` (PR #126). The test file is copied into this suite. Its nine strict xfails are now plain
tests and pass.

| # | fix |
|---|---|
| R1 | VR fail-closed (2064c0c): no bet without 252 recorded standardised days, `vr: null` |
| R2 | `week_records` derives each family's first test week from its `enrolment_time` (`first_test_week`: the first ISO week whose first trading day is after the freeze day) and refuses any other `first_week`. A mid-week freeze's own week is never a test week |
| R3 | `sealed_payload` refuses to write unsealed (`seal.SealError`) unless the code runs inside `eprocess_record.rehearsal()`. The environment variable alone no longer decides |
| R4 | `seal.seal_values` pads the canonical plaintext with trailing spaces to a multiple of `pad_to` bytes (256 by default, 4,096 for e-process records). Ciphertext length no longer reveals a rejection; JSON ignores the padding, so openings are unchanged |
| R5 | every public digest of sealed content (`payload_sha256`, `input_sha256`, `startup_sha256`, `factors_sha256`) is `seal.digest`, an HMAC-SHA256 under the pepper |
| R6 | `elond_path` takes every freeze record, in enrolment order, on one calendar-week clock. Each family is enrolled from its own first test week, and `R(t−)` counts every enrolled family's rejections |
| R7 | `verify_weeks` compares decisions exactly (bets, open and burn-in weeks, guard verdicts, rejections, `R`, hash chains) and floats within `RTOL = 1e-9`, `ATOL = 1e-12`. The tolerance covers another machine's BLAS and summation order |
| R8 | `anchor.check` (and `--check --custodian DIR`) needs an `.ots` proof per statement. It fails when `ots verify` reports a failed proof or no client is available ('pending' is reported). It reads the custodian's copies and fails when the writer's copy differs |
| R9 | `TleProvider.lock` passes the private key to `tle` on stdin; only the ciphertext is written |
| R10 | `round_at` refuses a naive time. The ceremony fetches the chain's `/info` and refuses a genesis, period or hash that differs from the constants |
| R11 | an anchor with `records < 1` is broken |
| R12 | a replayed nightly `stamp` returns the existing anchor when the statement and its proof exist |
| R13 | noted: short ISO weeks use `√(days)` scaling, per §6.1. The simulation tested only 5-day blocks; chat 01 may add a holiday-week check to the simulation side |
| R14 | the leading component's ties are broken by component order (hypotheses, then the portfolio), as in the reference |

**Freeze order (adopted 22 December 2026, chat 01's CORE_FACTORS_DRAFT).** `eprocess_record.freeze_record`
refuses a batch unless `core_factors` is a frozen core-factor record (`core_factor_record`: definitions and their
SHA-256, stored as `core_factors_sha256`). A family enrolled with β = 0 would stay unhedged for life. The only
override is an explicit `unhedged_for_life=True`. It is recorded on the freeze record, on each of its families and
on every weekly snapshot and sealed week record of those families. The β window stays the protocol's literal
`t − 1` (master's correction: β is `F_{t−1}`-measurable and the recorder evaluates after the fact).

## 3. Recommended defaults

| choice | recommendation | why |
|---|---|---|
| host of the writer | **the existing GitHub Actions runner** (`manhattan-ops-runner`, private ledger by deploy key) | The data is public (H.10), and the job is scheduled, restartable and logged. With sealing on, the VM holds no key that opens an outcome. The iMac and AWS add a machine to keep up and change no guarantee. Keep the iMac for the custodian's offline checks |
| timestamping | **OpenTimestamps** for the nightly ledger head | Free, no account, anchored in Bitcoin, and verifiable by anyone with `ots verify` |
| registration witness | **RFC 3161 via N1's `witness.py`**, with DigiCert's public TSA (`http://timestamp.digicert.com`) as the TSA. Or route A: an OpenTimestamps stamp of the batch manifest in the freeze PR | Either dates the freeze independently of GitHub. Pin the CA in `config/manhattan_witness_policy.json` (N1) |
| outcome custodian (holds the private key) | **a named person who is not Ethan and not an agent**, for example a trusted friend or an accountant. The default if nobody is available: Ethan keeps the private key in an envelope or offline USB with a co-signed seal, opened only at evaluation, and records that in the ledger | The campaign requires that the owner in the freeze role cannot read outcomes |
| anchor custodian | **Ethan, or anyone, plus a public copy.** Statements hold lengths and hashes only, and OpenTimestamps makes their time trustless. A public repository `EthanC100/manhattan-anchors` written by its own deploy key is enough | The custodian only needs to keep copies the writer cannot later remove |
| G02's cost mode | the packet's conservative cost model and sizing, not the C0 or EW fixtures (`G02_DEPLOYMENT_PACKET.md` on N1's branch) | Fixtures are for tests; recorded observations need the declared model |

## 3b. Outcome custody: named custodian, time-lock, or hybrid (03-D26)

Ethan may have no suitable second person to hold the outcome key. The alternative evaluated here is **time-lock
encryption** with drand's tlock (`manhattan/ops/timelock.py`, a prototype tested with a fake beacon, no network).

**How it fits the seal.** Per-value sealing does not change: values are still sealed deterministically to one
X25519 public key, so dedupe and the `access` checks are unaffected. Only custody of the private key changes. A
one-off key ceremony does four things:
1. generates the recording keypair;
2. time-locks the private key with tlock to drand round R, the first round after the evaluation date;
3. optionally escrows a copy to a custodian (the hybrid);
4. publishes the public key and the envelope (`timelock.Envelope`), then wipes the private key.

After R, anyone holding the ledger and the envelope fetches R's beacon signature, unlocks the key and opens the
outcomes (`unlock_private_key`, `seal.open_values`). Before R, nobody can, Ethan included.

**Security assumptions.**
- **Threshold honesty of the League of Entropy (drand quicknet).** Round R's signature is a threshold BLS signature;
  producing it early needs a threshold of independent operators to collude in secret. For this use that is a
  remote risk.
- **Cryptography.** BLS12-381 pairings and Boneh-Franklin identity-based encryption with an FO transform (tlock:
  Gailly, Melissaris and Romailler 2023, presented at Real World Crypto 2023).
- **The key ceremony.** Whoever runs it sees the private key for a moment. For Ethan to be credibly excluded,
  the ceremony runs as a reviewed one-off script on a clean machine (for example, a workflow run from main that
  prints only the public key and the envelope), not on Ethan's own computer.

**Dependency and maintenance risk.**
- `tle` (Go, drand/tlock v1.x) or the Rust `dee`, with tlock-js and an age plugin as alternatives. All write the
  same age-format tlock ciphertext.
- They are needed only twice: at the ceremony and at opening. The nightly runner gains no dependency.
- If a client dies, another one, or a pinned build, opens the envelope.

**Failure modes.**
| case | effect | remedy |
|---|---|---|
| the network pauses, then resumes | round R is produced late (the unchained scheme signs any round once it is back): a delay | none needed |
| the network stops for good before R (quicknet retired, the League dissolves) | R is never produced: **the outcomes are lost** | the hybrid's escrow copy |
| the evaluation is needed earlier than R | time-lock alone cannot open early | the hybrid's escrow copy |
| the round is computed wrongly (genesis or period) | opens at the wrong date | check `https://api.drand.sh/<chain>/info` at the ceremony (genesis and period are marked UNVERIFIED in code); `round_time` is tested |
| the envelope is lost | the key is gone | keep copies in the ledger, the anchor repository and with the custodian |

**Comparison.**
| | named custodian | time-lock only | hybrid (time-lock and escrow) |
|---|---|---|---|
| can Ethan in the freeze role open early? | no (trusts the custodian) | no (nobody can) | no (trusts the escrow holder) |
| needs a second person | yes | no | yes, but only as a sleeping escrow |
| outcomes lost if... | the custodian loses the key | drand stops before R | both fail |
| early emergency access | yes | no | yes (escrow) |
| new dependency | none | `tle` at the ceremony and opening | as time-lock |
| opening is public and verifiable | no | yes (anyone after R) | yes |

**Recommendation: the hybrid**, with the escrow holder as a sleeping safeguard. It can be a professional, for example
a solicitor or notary holding a sealed key file; any fee is Ethan's decision. The time-lock carries the routine
case with no one trusted, and the escrow covers a drand shutdown or an early evaluation.

If Ethan has nobody at all: **time-lock only**, with R set one week after the planned evaluation date. He accepts
the small risk that the League stops quicknet before then; for a horizon of one to two years, the network running
since August 2023 and the League's operators make that unlikely but not impossible.

A named custodian alone is the weakest choice when no trusted person exists, because the key then has no backup.

## 4. Ethan's checklist (plain language; about 2.5 hours in total, spread over a week)

1. **Review and merge N1's branch** (`claude/manhattan-runner-n1-continuation-6it28z`) **before or together with** this branch's forward-recording files (03-D27, decided by master under Ethan's delegation, 2026-12-21: the only shared file is `manhattan/ops/runner.py`, two lines in `_run_cli`). About 45 minutes; reviewers can be agents, the merge is yours.
2. **Create the private ledger** `EthanC100/manhattan-ledger`, its deploy keys and the `manhattan-ledger` environment (main only), exactly as `ETHAN_OPS_ACTIONS.md` steps 1-4. About 30 minutes. Keep the Claude GitHub App off that repository.
3. **Outcome key (03-D26): choose a route from section 3b.** For the time-lock or the hybrid: install `tle`, check
   quicknet's `/info`, and run `manhattan.ops.timelock.ceremony` once in a reviewed one-off job, with the escrow
   holder's key for the hybrid. Publish the envelope and set the public key below. About 30 minutes. For a named
   custodian, generate the key on a machine they control, not an agent session. About 15 minutes:
   ```
   python -c "from manhattan.ops import seal; print(seal.generate_keypair())"
   python -c "import os,base64; print(base64.b64encode(os.urandom(32)).decode())"
   ```
   - The custodian keeps the private key (first value) and the pepper.
   - You put the **public** key in the environment variable `MANHATTAN_OUTCOME_PUBLIC_KEY`, and the pepper in the environment secret `MANHATTAN_SEAL_PEPPER`.
   - Never keep the private key yourself while you hold the freeze role.
4. **Set** `MANHATTAN_REQUIRE_SEAL=1` on the `manhattan-ledger` environment. About 2 minutes.
5. **Apply the draft workflow steps** (`docs/manhattan/ops/drafts/manhattan-ops-runner.forward-steps.yml`) on main, and pin `cryptography` and `opentimestamps-client` in the runner lock (R06). About 20 minutes.
6. **Anchor custody:** create `EthanC100/manhattan-anchors` (public or private) with its own deploy key, and add the push step under the anchor step. About 15 minutes. Alternatively, email yourself the weekly `anchor-*.json` and `.ots` files.
7. **Witness:** commit `config/manhattan_witness_policy.json` (N1) with the DigiCert TSA, and add its CODEOWNERS line. About 10 minutes.
8. **Freeze the first batch:** merge the freeze PR of the first batch of families (it may be small, for example 15; `N_F = 300` is already fixed and is not refitted). The manifest lists every executable with its terminal stage. The frozen predictions are the surviving primary executables, and each family's `P_f` is fixed here. Recording then starts at each prediction's first eligible session. Then run the registration workflow once. About 15 minutes.
9. **Start the nightly schedule:** run the workflow once by hand from main, check that the health record shows `status: ok` and the enrolment check shows `passed: true`, then uncomment the schedule (`ETHAN_OPS_ACTIONS.md` step 9). About 10 minutes.
10. **Weekly, 2 minutes:** open the health issue if one appears. Run `python -m manhattan.ops.anchor --check` on the iMac against the anchors.

What you will never see while you hold the freeze role: any forward outcome. The ledger shows sealed records,
the public log shows counts and hashes, and only the custodian can open the values at evaluation.

## 5. Tests

`tests/test_manhattan_ops_forward_recording.py` (synthetic families, local bare repositories):
- the outcomes are sealed everywhere, and only the custodian opens them;
- sealing is off by default, and half a configuration is refused;
- a required seal refuses to record in the clear;
- anchored heads detect a later rewrite;
- every frozen prediction is recording, or its gap is named;
- time-locked outcomes open only after their round, and the escrow covers a network halt (fake beacon, no network).
