# Review: chat 03's C9 start-up window proposal (claude/m03-data-fills @ e549a0a)

Chat 04, 22 December 2026, at master's request. Scope: `manhattan/ops/startup_state.py` (`ENABLED = False`),
`docs/manhattan/ops/drafts/access-startup-state.patch` (access.py, runner.py; unapplied), the rebased
`runner-eprocess-step.patch`, and `tests/test_manhattan_ops_startup_state.py`. Checked against v4.0 C9 (chat 01's
`PROTOCOL_v4.0_DRAFT.md` @ 8f9c2ec) and Protocol 3.1 §2.2, §2.4, §6.6, §6.7. Synthetic data only. Nothing was run
on held-out data. No protected path was touched.

Tests: `tests/test_manhattan_ops_startup_state_review.py` has five strict xfails (U1, U2, U4, U6, U7) and one
control. They need `manhattan.ops.startup_state`, so they skip on this branch. On e549a0a each test fails on its
own assertion: checked with `--runxfail`, with the right message each time. When a finding is fixed, its test
passes, and the strict mark then fails the run until the mark is removed.

How it was checked:
- Both patches were applied in a scratch worktree, in order. They apply cleanly. With them applied, the start-up,
  e-process step, runner and blinding tests give 78 passed and 2 failed; the 2 failures are U9.
- Probes went through the real runner fixture with the flag off and with it on.
- The window was scanned on every calendar in `ops.timing`: the 15th of each month from 2024 to 2028.

## Verdict

**Not ready to enable.** Several parts are sound:
- With the access patch applied and the flag off, attempts declare and open exactly what they do today.
- D-3 fails closed for the start-up window.
- No start-up value reaches a public payload or a health counter.
- The two patches apply in the stated order.

Two defects must be fixed before `ENABLED` can flip:
- **U1:** the window is anchored to the first observation, not to the freeze.
- **U2:** the e-process series ignores the flag.

One decision is needed: **U3**, the hedge window. And U4 constrains chat 03's E1 fix.

## Findings

**U1 (major). The start-up window is anchored to the first observation, not to the freeze.**
`bounds(first_observation)` ends the day before the first observation. Two things let the first observation fall
after the freeze day (the registration day):
- `timing.assess` accepts a `declared_first_observation` with no upper limit;
- `execution_lag.sessions > 0` moves it forward too.

The e-process's first test week, though, is the first ISO week whose first trading day is after the enrolment day
(`first_test_week`). Take a first observation declared a month after the freeze. The window then holds about 20
post-freeze sessions:
- (a) They are not known at the freeze, so the freeze record's sealed `startup` cannot contain them, and
  `matches_freeze` can never be true.
- (b) They lie in e-process test weeks, so they enter wealth, the guard and the tail record. That breaks C9
  rule 2 ("never enter the test wealth"), even though the access layer declared them as `startup_state`.
- (c) They are not observations either: `forward.plan` starts the session after the first observation.

**Fix:** pick one of the following.
- End the window at the freeze: the last session on or before the enrolment day. Say what the days between the
  freeze and the first observation are.
- Refuse the start-up window for predictions whose first observation is not the first session after the freeze.

Test: `test_u1_startup_days_are_pre_freeze_and_never_test_days`. It is written against today's signatures; a fix
that changes `bounds`/`split` should keep its two assertions.

**U2 (major for "flag off = today"). `startup_state.series` ignores `ENABLED`.** The runner patch builds the
e-process series with `SS.series(res, start)`. That function always starts 380 days before the first observation,
and `run_bound`'s result starts at the warm-up start, because `signal_start` does not trim `res`.

Probe: the runner fixture with both patches applied and the flag off (`warmup_days` 114). The series took 79
warm-up days, all counted as recorded, 61 of them zero-position days. So with the flag off:
- the declared signal warm-up's returns become C9 start-up state, although the module calls them "computed and
  discarded";
- zero-position days count towards the 252 recorded days.

**Fix:** pick one of the following.
- `series` starts at `signal_start(first_observation)`.
- `series` refuses while the flag is off.

Also, the runner hook should not run the e-process step while the flag is off. That is E4: no records without the
start-up window.

Test: `test_u2_flag_off_series_takes_no_day_before_the_first_observation`.

**U3 (decision for master and chat 01). The hedge window.** §2.2 sets `L_β = 756`, at least 252. The β
regression puts the executable's own `r_x` on `C` over the same days. So the hedge needs 756 days of the
**executable's** returns, not only the factors'.

The READINESS note, "Not covered: the core factors' 756-day hedge window (factor returns, not executables)", is
therefore not right. With a 380-day window:
- `eprocess_record.hedged` fits β on about 258 sessions at the first test week;
- it reaches 756 only about two years into the forward period.

The simulations behave differently. `sim/pipeline_v2` hedges the full contiguous history with the rolling
756-day β, so C9's sentence "C9 is therefore what the simulations did" does not hold for the hedge.

Validity is unaffected, because β is predictable. Power and attribution are affected: §2.2 "how it fails" (3), a
ridge β on fewer days shrinks more, so factor premia leak more in the first forward years. That is the
CORE_FACTORS concern again, in a weaker form.

**Decide one of:**
- (a) a start-up window of 756 sessions for the hedge (about 1,100 calendar days; EWMA and VR still need only
  252);
- (b) state in C9 that β grows from 252 to 756 days, and that the simulations did not model it.

No test: this is a decision.

**U4 (E1 inside a family; constrains the E1 fix; fixed at 6d07f1b, see the last section).** nyse and us_fed_fx differ on 3 or 4 sessions a year (Columbus
Day and Veterans Day on one; Good Friday and 3 July 2026 on the other). On a family's day list, each member is
missing on the other's sessions, so every 252-day VR window holds a missing day.

Probe: a two-member family with a positive drift, one member on each calendar, over 52 test weeks. It placed
**0 bets in every component**: h1, h2 and the portfolio. The control, with both members on nyse, bets in most
weeks.

So the E1 fix must hold within a family, not only across families. Under the rule "VR over the last 252 recorded
days":
- the portfolio component's recorded days are the sessions all members share, about 255 in the 380-day window;
- that leaves a margin of about 3 missing captures before the first weeks fail closed (see U5).

Tests: `test_u4_a_family_whose_members_use_two_calendars_still_bets`, plus the control
`test_u4_control_one_calendar_family_bets`, which passes.

**U5 (low). The margin of 380 calendar days.** The scan of every calendar in `ops.timing`, first observations on
the 15th of each month from 2024 to 2028, gives a minimum of 258 sessions in the window on nyse, synthetic and
us_fed_fx. That leaves 6 sessions of slack before the per-member burn-in fallback costs a year of no bets.

A calendar with about 244 sessions a year (Chinese exchanges, for example) would get about 254 or fewer. **Fix:**
define the window as 252 sessions of the executable's calendar plus a stated margin, and derive the calendar days
from that. Or assert at freeze that every member has at least 252 + margin sessions. No test.

**U6 (low). The public-payload check misses small values.** `assert_not_public` looks for `repr(v)`. For
|v| < 1e-4 that is scientific notation (`1.5e-05`), while the Store writes fixed point (`"0.000015"`). About 1% of
daily returns are that small, so the detector would not see them leak.

The end-to-end non-vacuity check passes only because the one forward value in the fixture is larger. **Fix:**
also search for the Store's own formatting (`spec.canonical_bytes`). Test:
`test_u6_the_public_check_sees_small_values_as_the_store_writes_them`.

**U7 (low). `matches_freeze` is sensitive to the last bit.** `split` keeps unrounded floats, and the digest
hashes their repr. A one-ulp difference between the freeze night and a later night (a numpy or BLAS change)
reads as a mismatch, even though observations, which are rounded to 12 decimals, would compare equal. **Fix:**
round as `observation_values` does before digesting. Test: `test_u7_a_last_bit_difference_still_matches_the_freeze`.

**U8 (open; must be wired before enabling). Nothing builds the freeze startup, and nothing checks it.**
- `split` and `matches_freeze` are called only by tests. No production code writes `eprocess_freeze` with a
  `startup`.
- The runner patch never compares the nightly series with the frozen digest.
- With the flag on, `observation_intents` returns before computing whenever `asof <= first_observation`, so no
  attempt computes the start-up on the freeze night.

Before `ENABLED` flips, say which computation produces the frozen `startup` and when, and call `matches_freeze`
each night. A mismatch should fail closed, with no week written. No test, because this is wiring.

**U9 (low). The "patch still applies" tests fail in the final state.** With both patches applied, which is N1's
end state, two tests fail:
- `test_the_access_patch_still_applies_cleanly`: its `--reverse` check fails because the runner patch adds a line
  inside its hunk's context;
- `test_the_runner_hook_patch_still_applies_cleanly`: it re-applies both patches to an already patched copy.

The READINESS count of 86 passing with both patches applied must have left these two out. **Fix:** when applied,
reverse-check both patches in reverse order. Otherwise drop both tests in the commit that applies the patches.

## The points master asked about

- **Window bounds against C9 and §2.2.**
  - At least 252 trading days: met on today's calendars, with a margin of 6 sessions (U5).
  - Fixed per prediction: yes, from `first_observation`, but on the wrong anchor (U1). It is also fixed only once
    the registration is witnessed. A provisional registration takes `R` = merge time, and the witnessed one takes
    `max(merge, witness)`, which can move `first_observation`. The freeze must use the witnessed one.
  - The hedge: U3.
- **D-3.** `_role_now` treats `startup_state` like the warm-up: any day in, or within the embargo of, a configured
  reserve window raises, and nothing is written. That matches 03's end-to-end test. The error message still says
  "signal warm-up" for a start-up window (cosmetic).
- **Public payloads and health counters.**
  - Flag on, sealing off: after the commit, no public record had a float field (observations are fixed-point
    strings), and no start-up value appeared in any payload.
  - The new health counters are `eprocess_weeks_due`, `eprocess_weeks_pending` and `eprocess_elond_due`. They
    depend on dates and on whether data are present, never on values.
  - The freeze record publishes HMAC digests and day counts.
  - The non-vacuity check is live in the fixture, because sealing is off there. It has a blind spot for small
    values (U6).
- **Flag off = today.** True for the access patch: with the flag off, `check_declaration`, `forward_window` and
  `forward_attempt` reduce to today's code, and 03's end-to-end tests confirm it. Not true once the runner patch is
  applied (U2).
- **`matches_freeze`.** The logic is right: the HMAC digest of `split` is compared, and an unknown executable is
  refused. But it is last-bit sensitive (U7) and never called (U8).
- **Patch ordering.** The access patch, then the runner patch, both apply cleanly on e549a0a. The reverse order
  fails loudly, because the runner patch uses `SS` and `first`. The applies-cleanly tests break in the end state
  (U9).
- **E1 and E4.**
  - E1: U4.
  - E4: with the flag off, the runner patch still runs the step on a warm-up-only series (U2). Gate the step on the
    flag.
  - With the flag on and the VR window defined as the last 252 recorded days, 380 days leaves about 6 sessions of
    slack per member and about 3 for a mixed-calendar portfolio (U4, U5).

## Notes (no finding)

- The runner patch keys the series by `exe.id`. If one executable were registered in two predictions with
  different first observations, the later series would overwrite the earlier one. That is worth an assertion.
- `startup_state.warmup_end` is unused.

## E1-E5 fix (claude/m03-data-fills @ 6d07f1b, fixes in c31a8ea): master's four questions

Added on 22 December 2026 at master's request, because the fix is on the same code path. Status of the earlier
findings:
- U3 was decided by master as option (a): 756 sessions for the hedge β. Chat 01 updates the C9 text.
- U4 is **fixed** at 6d07f1b. Re-run of the probe:
  - one member on nyse and one on us_fed_fx: h1 52 bets, h2 48 and the portfolio 52, over 52 weeks;
  - control, both on nyse: 52, 51 and 52.

  Its test passes, and its strict xfail mark is removed in this commit.
- U1, U2, U6 and U7 still fail at 6d07f1b, as expected.

New tests: `tests/test_manhattan_ops_eprocess_fix_review.py`, with one control and three strict xfails (G1 to G3).
They skip without the fix. At 6d07f1b each fails on its own assertion (checked with `--runxfail`).

**Q1. The E2 test now gets per-day first-seen days. Verdict: fair, and the test still catches the bug.**
- Lateness can only be known from first-seen metadata. `seen_days` takes it from `fs.available`, the same source
  as `forward.plan`'s `pit_available`, and the runner patch passes it.
- The control `test_g0_control_the_e2_test_still_catches_the_original_bug` shows the difference. Without the
  first-seen days (the old interface), the same nights rewrite the due week. With them, they do not. So the test
  fails if the step ignores them.

Two caveats for chat 03:
- `seen_days` returns `None` when a series has no first-seen entry for a day, and `late_shift` reads `None` as
  "on time". A finite value with an unknown first-seen day should be treated as late (seen tonight), not on time.
- The rule depends on the runner always passing `seen`. A test on the patched runner should check that it does.

**Q2. `s_w = s_d · √(recorded days) · √(weeks spanned)`. Verdict: it double-counts when an open week is made
open by late values (G1).**
- The plain gap case is right. For a week with no value at all, followed by a complete week,
  `s_d·√5·√2 = s_d·√10`, which is 3.1 §6.6's `s·√k` for the ten days.
- The late case is wrong. If the week's values exist but are first seen after it was due:
  - `late_shift` moves them into the next week's first day, so `mult` = 6 and the recorded day count is 10;
  - the emptied week is also open, so `weeks_spanned` = 2;
  - so `s_w = s_d·√10·√2`.
- Probe: `s_w` is 2.05 times the on-time value, where √2 = 1.41 is right. Z is understated by about 30%. That is
  conservative for validity, but it costs power.

**Fix:** count the days a slot covers once. Either the open-week multiplier only for weeks whose days are not
carried by `mult`, or `s_w = s_d·√(trading days covered since the last recorded week)`. The second is 3.1's
reading and also covers a partly recorded receiving week, where `√(recorded)·√k` and `√(days covered)` differ.

Test: `test_g1_a_late_whole_week_is_scaled_once`.

**Q3. Does a differing digest append a conflict, with later weeks built on the STORED week? Verdict: the conflict
is appended and the stored week is kept. But later weeks are not built on it (G2).**
- The Store side is right. `store._append_local`, on an existing key with different content, appends a
  `conflict` record (key, existing hash, rejected content hash) and never replaces the stored record.
- The step side is the problem. The runner holds only the public key, so it never reads a stored week. Every night
  it recomputes the whole path from tonight's series.
- After a conflict at week k, every later week, and every e-LOND step, is computed from the **rejected** week k.
  The ledger then holds the stored k followed by records that build on a different k, and `verify_weeks` cannot
  reproduce the stored chain.
- Probe: one on-time value of a stored week changes between nights. Tonight's run writes 8 later records on top of
  the rejected week.

**Fix:** after a conflict, write nothing more for that family, and no e-LOND step, until the custodian resolves
it. Count it publicly; it is already counted in the health record.

Note: `payload_sha256` digests unrounded floats, so a numpy or BLAS change would cause spurious conflicts (as in
U7). Round before digesting.

Test: `test_g2_no_later_week_is_built_on_a_rejected_week`.

**Q4. E4 blocks every e-LOND step while any family waits. Verdict: yes, indefinitely (G3).**
- A family waits while any member lacks 252 recorded start-up days in tonight's series.
- A member that never appears never stops waiting: its predictions failed or were withdrawn, or its captures
  stopped.
- From then on `weekly_intents` returns before the e-LOND loop, for every freeze.
- Probe: two families, one member never in the series. A year after the freeze, F-XA's weeks are written but there
  is no e-LOND step at all.

**Proposed bound: decide coverage once, at freeze, and never wait after the first test week is due.**
1. With C9 wired (U8), whether a family has its start-up is a freeze-time fact. The freeze record's `startup_days`
   and `burn_in` are set at enrolment and checked each night with `matches_freeze`.
2. Without a frozen start-up, decide by the first-seen data as of the family's first test week's due day (its last
   day + 7). A family still short then gets 3.1 §2.2's burn-in fallback (C9 rule 4), recorded on a public record.
   From then on it is written like any other family, its burn-in weeks place no bet, and it never waits again.
3. A family that waits blocks e-LOND for at most those 7 days. Its weeks enter e-LOND at wealth 1 (no bet), which
   leaves the e-LOND budget and validity unchanged.
4. A nightly mismatch with the frozen start-up (U8) is a conflict-type stop for that family only (G2), not for
   e-LOND.

Test: `test_g3_one_waiting_family_does_not_block_e_lond_for_ever`.

## Confirm review of the U1-U9 and G0-G3 fixes (claude/m03-data-fills @ 21fd6ae, readiness §2e)

Added on 22 December 2026 at master's request. My three test files are synced to chat 03's versions at 21fd6ae, with
every earlier xfail removed. Two new strict xfails are added: H1 and H2. At 21fd6ae, 14 tests pass and the 2 xfails
fail on their own assertions (checked with `--runxfail`).

**The three test edits.**
- **(a) U1. Accepted, with a caveat.** `split(res, freeze_day)` takes the anchor from its caller. A caller that
  passed the first observation would pass this test. The anchor is now in the runner patch, which uses
  `reg["registration_utc"][:10]`, and in the step, which uses `enrolment_time`. See H3. The `bounds` assertions
  keep the declared read honest.
- **(b) U7. Accepted.** `startup_digest` covers dates and net values, canonically rounded. The reconstructed flags
  are not bound by the digest, so only their public count (`startup_reconstructed_days`) depends on them. That is
  acceptable, because the flags feed no computation.
- **(c) E4. Accepted.** It now follows the G3 decision:
  - one public `eprocess_coverage` record with the burn-in components;
  - no bet in a burn-in week;
  - `series` refuses while the flag is off.

**The freeze-to-first-observation days: excluded cleanly.**

Probe: freeze 13 November 2026, first observation 14 December, read from 830 weekdays before the freeze. The read
starts on 8 September 2023 (830 sessions before the freeze). The state is the 756 sessions up to 12 November. No
day in [13 November, 13 December] is in the series, and the first forward day is 14 December.

The left-out days are not on the family's calendar at all, so they are neither returns nor gaps. G1's
"trading days covered" counts only days that are in the series.

One note: the first observation's own day is in the series as the first forward day, although `forward.plan`'s
observations start the session after it. It is a legitimate forward return (its position was decided at the
previous close, and the return is realised after the freeze). It is also consistent across nights. But the
e-process and the observation ledger then differ by that one day, so state it in the readiness document.

**H1 (blocker). A member that drops out after its weeks are stored stalls e-LOND for ever. This is G3 again, by
another route.**
- A member with no series tonight makes its family idle at wealth 1 **from its first test week**. That is right
  for a family that never wrote a week. It is wrong for one whose weeks and e-LOND steps are already stored.
- Every night the recomputed path differs from the stored steps, the first stored step conflicts, and the loop
  stops.
- Probe: F-XA and F-XB are stored over 20 weeks, then XB has no series. On nights +30, +60 and +90, F-XA's weeks
  are written, but every night e-LOND re-writes one conflicting stored step and **never writes a new one**.
- A transient failure is milder: one night of a member missing records a spurious conflict and skips that night's
  e-LOND.
- The runner cannot idle the family "from where it was", because its earlier wealth is in sealed records, and the
  missing member's past series is not computed tonight.

**Fix:** compute every **enrolled** member's e-process series every night from the first-seen captures, whether or
not its forward attempt ran tonight. The series is a deterministic function of the captures and the frozen
executable, and §6.6 never drops a member's observations. An instrument that stops trading enters at its final
value. Then a missing series means only that the computation failed tonight. In that case:
- skip that night's e-LOND step and raise the alarm (a bounded, operator-visible pause);
- keep idle-at-1 for families with **no** stored week.

Test: `test_h1_a_member_that_drops_out_later_does_not_stall_e_lond`.

**H2 (G2's stop is global). Yes, one conflict stops e-LOND for every family until resolved.**
`weekly_intents` returns before the e-LOND loop when `families_stopped > 0`. A coverage-record conflict does the
same.

**Narrowest safe alternative.** It can be done without opening a sealed value:
- When family F conflicts at week k, every earlier week of F was recomputed tonight and **matched its stored
  digest**. So the recomputed state at week k−1 equals the stored one: the digest certifies it.
- Freeze F at that state from week k on: wealth constant, no bet. Write a **public `eprocess_stop` record**
  (family, week k).
- `elond_path` reads the stop records from the ledger, so every later night reproduces the same idle path even if
  the recomputation later matches again. e-LOND continues for everyone.
- While F is stopped, allow no new claim for F. Its frozen e-value is still valid, because a stopped
  supermartingale stays one, but the conflict needs the custodian first.
- Resuming F is a custodian decision on a later public record. It never rewrites what was written.
- Only a conflict in an **e-LOND step itself** while every family's weeks matched means a global fault, such as the
  code or the freeze order changing. That case should keep the global stop.

The same freeze-at-k−1 mechanism also gives a better H1 fallback than wealth 1, for a family whose earlier weeks
still recompute.

Test: `test_h2_one_familys_conflict_does_not_stop_e_lond_for_the_others` (strict xfail, pending master's decision).

**H3 (condition for U8). One anchor day.**
- The runner anchors a prediction's state to its registration day (`registration_utc`, the later of the merge and
  the witness).
- The step checks the state, and starts the test weeks, from the family's `enrolment_time` in the freeze record.
- If the freeze-night computation (U8) ever writes an `enrolment_time` on a different day from a member's witnessed
  registration day, `matches_freeze` fails for good, and the member's family is idle. That could happen with a late
  witness, or with a batch frozen on another day.

Build U8 so that the freeze record takes each member's registration day and refuses a batch whose members disagree.
Test that in U8's own tests.

**U8 (open).** The freeze-night computation is not built: it needs the core-factor captures. Until it exists,
nothing writes the sealed start-up or the factors. The nightly U8 check is wired and fails closed per family.

**Verdict: not yet READY TO ENABLE.**
- **H1 is a blocker:** a single enrolled member losing its series stalls e-LOND for every family, permanently.
- **H2 needs master's decision:** global stop versus the frozen-family alternative.

Once H1 is fixed and H2 is decided: READY TO ENABLE once N1 is merged, the core factors are frozen, and the U8
freeze-night computation is built with H3's single anchor.

## Confirm review of Z2 and H1/H2 (claude/m03-data-fills @ 8e9b794; Z2 07930dc, readiness §2f)

Added on 22 December 2026 at master's request. My test files are synced to chat 03's versions at 8e9b794. At
8e9b794, 21 of my tests pass and 1 skips (Z1, which runs on chat 02's branch). Those are the e-process fix review,
the start-up review, the step review, the consistency audit and the look-ahead audit.

**H1, as changed: covered on one condition.**
- The rewritten test models a dropped-out member as captures that stop: the member stays in the series with NaN days
  (3.1 §6.6). e-LOND keeps writing new steps. That is the right model for an instrument that stops trading.
- The new test covers a series that is **absent** tonight although its family has stored weeks. That night's e-LOND
  step is skipped with an alarm (`series_missing`, `elond_skipped`), nothing conflicts, and the next night with the
  series resumes.
- My original H1 case was a member with no series after its weeks are stored. Its stall is now a **pause with an
  alarm**, never a conflict. It lasts only as long as the series stays absent.
- The runner patch says "every enrolled member's prediction is registered for life, so its forward attempt runs every
  night". But `nightly` skips a registration whose executable is not found in the batch manifests, or whose
  universe's sources are not all in `cfg.sources`. Either of those, if persistent (a source dropped from the night's
  configuration), would pause e-LOND for every family until the configuration is fixed.

**Condition (H1b, not a blocker):** the nightly run should refuse a configuration that omits a source an enrolled
member needs, or compute enrolled members' series independently of that filter. The alarm already makes it visible.

**H2/G2: correct.**
- The test's new form is right:
  - one public `eprocess_stop` record (family, week, reason `conflict`, both digests);
  - no later week of the family is written;
  - e-LOND continues with that family's guard false and its wealth constant.
- My probe adds the check the test lacks: the held wealth equals the **stored** week k−1 value (1.06622195316, where
  the stored week k is 1.06214219561), not 1.
- The family's own e-LOND step at week k stays as stored: no e-LOND conflict is counted.
- Suggestion: assert the held value against the stored k−1 step in the test as well, so a regression to wealth 1
  would be caught.

**Z2: correct.**
- `unscheduled_moves` now reads the FOMC calendar and the BoC's meetings. My Z2 test passes unchanged in substance
  (chat 03 removed the xfail mark).
- The BoC list is right: 153 scheduled fixed announcement dates, one in December 2000 and then 8 a year for
  2001-2019. Each is known from its schedule's publication, 36 to 516 days ahead and never after the date. The two
  unscheduled cuts (17 September 2001, 8 October 2008) are known on their day.
- Dates I can confirm from the public record (2001: 23 January, 17 September; 2008: 21 October, 9 December; 2015:
  21 January, 15 July; 2019: 30 October, 4 December) all match.

**Verdict: READY TO ENABLE once N1 is merged, the core factors are frozen (with C1-C3 fixed), and U8's freeze-night
computation is built (with H3's single anchor).** One condition: H1b's configuration guard.
