# The forward recorder: an independent review (worker chat 04)

Written 2026-12-22 by worker chat 04 at the master chat's request. The object is chat 03's forward recorder on
`claude/m03-data-fills` at `b60e9c5`: `manhattan/ops/eprocess_record.py`, `seal.py`, `anchor.py`, `enrol.py` and
`timelock.py`. I edited nothing on chat 03's branch. **Synthetic data only.**

Tests: `tests/test_manhattan_ops_recorder_review.py`. It **skips where the recorder is absent** (this branch) and was
run against a checkout of `b60e9c5`: **9 checks pass, 9 strict xfails**. Each xfail encodes a fix and fails today
for the reason given (checked with `--runxfail`). Once its fix lands it becomes a failure, and the mark is removed.
Chat 03 can copy the file onto its branch as it stands.

## Findings, by severity

| # | severity | where | finding | failure scenario | proposed fix | test |
|---|---|---|---|---|---|---|
| R1 | **high** (C9) | `eprocess_record.py:196` | **The variance-ratio rule fails open.** With fewer than 252 earlier days the recorder sets `vr = 1.0`, so it **bets** (the simulation's `weekly_variance_ratio` does the same). C9 requires no bet. | An executable with a short start-up history (a new source, a late listing) bets from its first week on serially correlated returns. This is the failure mode that sank the daily design (Protocol v4.0 draft, C8). | With `d0 < 252` recorded days: `bet = False` and record `vr = None` with the reason. | `test_vr_fails_closed_before_252_days` |
| R2 | **high** (C9) | `eprocess_record.py:167-188`, `229-236` | **Nothing ties the first test week to the freeze.** `first_week` is a free argument, and weeks are ISO calendar weeks. With a mid-week freeze, the freeze's own week holds pre-freeze start-up days. Passed as `first_week`, those days enter `P_w`, the wealth, the guard and the tail. No caller exists yet to get it right. | A batch frozen on a Wednesday is recorded with `first_week` = the freeze week. Monday's and Tuesday's start-up returns become evidence. | Derive the first test week inside the recorder from `enrolment_time`: the first ISO week whose first trading day is after the freeze. Refuse any other value. | `test_a_test_week_holding_start_up_days_is_refused` |
| R3 | **high** | `eprocess_record.py:72-76` (`sealed_payload`); `seal.py:103-114` | **Sealing fails open.** With sealing not configured, every e-process record is written with `{"values": …}` **in the clear**. Only `MANHATTAN_REQUIRE_SEAL=1`, an environment variable, prevents it. | The recording environment loses or never gets that variable (a new runner, a renamed secret). Wealth, guard and e-LOND state go into the ledger and its mirror in plaintext, irreversibly. | The recorder refuses to write unsealed unless an explicit rehearsal flag is passed in code (tests, rehearsals). The default is refusal. | `test_recorder_refuses_plaintext_without_an_explicit_rehearsal_flag` |
| R4 | **high** | `seal.py:135-143`; `eprocess_record.py:271-281` | **Ciphertext length leaks outcomes.** ChaCha20-Poly1305 keeps the plaintext's length. A sealed e-LOND step grows by about 9 bytes per rejected family id (base64: 304 → 316 characters for one rejection, measured). Week payloads vary with `true`/`false` bets, `null`/float guards and `1.0` wealths. | Anyone reading the public ledger diffs ciphertext lengths week to week and learns when a rejection happened. That is the information the seal exists to hide, read without any key. | Pad every sealed plaintext to a fixed size per record kind (or to a coarse bucket such as 4 KiB). Encode numbers at fixed width. | `test_ciphertext_length_does_not_reveal_rejections` |
| R5 | medium | `eprocess_record.py:274`, `280`, `119-120`, `126` | **The public `payload_sha256` (and `startup_sha256`, `factors_sha256`) are unpeppered hashes of sealed plaintext.** seal.py's design is that a guess cannot be confirmed without the pepper. These hashes allow it. | Whoever can recompute a payload (the procedural gap the module names) confirms it from the public record, without the runner's secret. Low-entropy fields (`rejected`, `R`, guards) become checkable once the floats are known. | Use HMAC-SHA256 under the pepper, or the hash of the ciphertext, for every public digest of sealed content. | `test_public_hash_needs_the_pepper` |
| R6 | medium | `eprocess_record.py:242-268` | **`elond_path` covers one batch.** `R` and the week index are per freeze record, and `t` is each family's own test-week index, not the calendar week. With a second batch, the protocol's `R(t−)`, counted over **all** enrolled families, is never computed. Families of different batches would be compared at different calendar weeks if passed together. | Batch 2 is enrolled a year later and its e-LOND is run on its own. Its bars ignore batch 1's rejections (conservative, but not the protocol). Combining them through this function would test misaligned weeks. | One `elond_path` over every freeze record, on a calendar week clock, with each family's `start` week (as `elond.run` has). | – |
| R7 | medium | `eprocess_record.py:284-288` (`verify_weeks`) | **Verification needs bit-identical floats.** It compares SHA-256 of whole recomputed structures (hedge via `np.linalg.solve`, EWMA sums, log-wealths at full precision). The custodian recomputes on another machine, where summation order or BLAS changes the last bits (seen across platforms in SIM_DEV_EVALUATION §8). | The evaluation's check returns `False` on honest records, and a real discrepancy then cannot be told from noise. | Compare the e-LOND decisions (rejections, weeks) exactly, and the numeric snapshots with a stated tolerance. Or record and pin the numeric environment. | – |
| R8 | medium | `anchor.py:135-151`, `124-132` | **`anchor --check` never verifies the timestamps.** It checks only that the anchor statements found in `--out` are prefixes of the chain. Statements are plain JSON anyone can write. | History is rewritten, fresh statements consistent with the new chain are written into the folder, and `--check` passes. The `.ots` proofs, which would date the real statements, are never read. | `--check` runs `verify_ots` on every statement, reports each attested time, and fails on missing or failed proofs. Compare against the anchor custodian's own copies, not the writer's folder. | – |
| R9 | medium | `timelock.py:71-78` | **`TleProvider.lock` writes the recording private key to a file** (a temp directory) before calling `tle`. Deletion does not wipe the disk (SSD, swap, snapshots). The ceremony says the key is "wiped". | The ceremony machine's disk, or a backup of it, still holds the key, and the outcomes open before the round. | Pass the secret on stdin (`tle` reads stdin when no file is given). Never write it to disk. | `test_tle_lock_never_writes_the_secret_to_disk` |
| R10 | low | `timelock.py:48-53`, `152-167` | **A naive `opens_at` is read in the local time zone** (`astimezone` on a naive datetime). The genesis is marked "UNVERIFIED". | A ceremony run on a machine set to another zone locks to a round hours away from the intended date. A wrong genesis shifts it by any amount. | Refuse naive datetimes. Make the ceremony fetch `/info` and refuse a genesis or period that differs from the constants. | `test_round_at_refuses_a_naive_datetime` |
| R11 | low | `anchor.py:106-121` | An anchor with `records < 1` indexes `records[-1]` and passes. | A malformed or hostile anchor "verifies" against the current head. | Refuse `records < 1` as broken. | `test_anchor_with_no_length_is_broken` |
| R12 | low (replay) | `anchor.py:77-88` | **A replayed nightly anchor fails.** `stamp` rewrites the statement and calls the stamper again, and `ots stamp` refuses an existing `.ots`. | The nightly job is re-run after a partial failure and goes red although the anchor exists. | If the statement exists with identical bytes and its proof exists, return the existing anchor record. | `test_anchor_stamp_replay_is_idempotent` |
| R13 | low | `eprocess_record.py:155-164`, `192` | Weeks are ISO calendar weeks, with `s_w = √(days) · s_d` for short (holiday) weeks. That is consistent with the protocol's "√(days in the week)", but the simulation only ever tested five-day blocks, so short weeks are untested by V2. A first partial week of the data also forms a short week. | – | State it in the recording spec. A development check with holiday calendars is cheap if wanted. | – |
| R14 | low | `eprocess_record.py:256` | Leading-component ties are broken by sorted component names; the reference uses component order (hypotheses, then the portfolio). They differ only when wealths tie exactly, which in practice is before any bet, when no rejection is possible. | – | Break ties as the reference does, or note it. | – |

## What was checked and holds

- **The weekly e-process equals the reference.** On Monday-aligned five-day weeks, `component_weeks` matches
  `manhattan.stats.eprocess` for first test weeks 52, 60 and 75: `Z_w`, `Y_w` and the bet rule exactly, the
  six-fraction wealth to 1e-12, the guard's lower end to 1e-10, and `N_trunc` and the tail debt.
- **e-LOND equals the reference.** Six families enrolled together give the same rejections, weeks and final `R`
  through `elond_path` as through `stats.elond.run` with the same γ.
- **The γ positions are the equal split:** global positions `j_first … j_first + n − 1`, each family their mean.
- **The hedge equals `stats.hedge`** (ridge, intercept, `κ`, turnover cost) to 1e-14.
- **Replay safety of sealing.** Deterministic sealing gives identical records on recomputation, and they open to the
  plaintext with the custodian's key.
- **Start-up days never enter wealth, guard or tail when `first_week` is right.** Wealth, guard and tail start at
  `first_week`, and the hash chain covers the start-up days as well (R2 is about getting `first_week` right).
- **Anchoring** detects removed and rewritten history. **Time-lock rounds** are right at their boundaries, and a
  round cannot be opened early with the fake beacon.
- **`enrol.py`** prints counts only (no value or identity), fails closed on an empty batch set, and its
  late-start and gap checks compare ISO dates correctly.

## R13, checked (2026-12-22, master's request; a note for chat 01)

`scripts/manhattan_dev/m04_short_weeks.py` imports chat 01's forward-power harness unchanged and runs its **stress
world** (AR(1) +0.2 everywhere, varying volatility, t(4) shocks; seeds 100,000 to 100,099; 100 replications, 18,220
null-family enrolments). It compares 3.1's design on five-day blocks with the same daily returns dated on a trading
calendar with US-style market holidays and grouped into **ISO weeks**: 524 weeks in ten years, of which 425 have
five days, 98 four and 1 three. The weekly scale is `√days · s_d`, the VR rule uses the 252 days before each week,
the guard has `m = 52`, and e-LOND (equal split, `N_F = 300`) runs on that clock.

| arm | false rejections | FDR (mean per replication) | null components reaching tracking wealth 20 (V5 bound 0.06) | reaching 100 (bound 0.015) | rejections in all |
|---|---|---|---|---|---|
| five-day blocks (the simulation) | 0 | 0 | 0.0055 | 0.0004 | 2 |
| ISO weeks with holidays (the recorder) | 0 | 0 | 0.0057 | 0.0006 | 3 |

**The error control is unchanged** within this world's noise. Short weeks neither add false rejections nor move V5
towards its bounds. Power in the stress world is near zero in both arms (the VR rule rightly stops betting on
serially correlated records). Exploratory, decides nothing; numbers in `results/manhattan_sim/v2/m04/short_weeks.json`,
run-log note `note-chat04-short-weeks`. R13 stays "low": a development scenario with holiday calendars is not
needed for validity.

## Notes for routing

R1 and R2 are C9 itself, which chat 03 is adding now: the two xfails are its acceptance tests. R3 and R4 should be
fixed before the first sealed record is written, because a plaintext or length-leaking record cannot be withdrawn
from an append-only ledger. R5–R9 should be fixed before the ceremony and the first anchor. R10–R14 can follow.
