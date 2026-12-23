# The HTE forward evaluator: design (DRAFT, not built)

Worker chat 01, 23 December 2026, at the master chat's request, following chat 03's forward-capture audit
(`docs/manhattan/hte/FORWARD_CAPTURE_AUDIT.md` §1 item 4 and §5 item 1, on `claude/m03-data-fills` at 2de80919).

**Status: design only.** Nothing is built yet and nothing here is applied. When it is built:
- the module is new and unprotected (`manhattan/ops/hte_forward.py`);
- every change to `ops.runner`, `ops.forward` or a workflow goes as an **unapplied patch** under
  `docs/manhattan/ops/drafts/`, as chat 03's are;
- applying the patches is the runner owners' step, and the workflow is Ethan's.

References below are to `claude/m03-data-fills` at 2de80919 unless another branch is named.

## 1. The gap

- `ops.runner.nightly` evaluates only route-A executables, compiled over `ops.data.SOURCES` (`runner.py:161`
  `forward_attempt`, `:185` `observation_intents`, then `forward.plan`).
- An HTE screen executable is a candidate of a frozen view: `hte.registry.FrozenView` (`registry.py:460`), with
  `describe(i)` giving its template, domain, parameters, cost model, sizing and sign. It is computed from:
  - a **vendor panel** (`hte.vendor_panel.build`, from `marketdata.vintages.VintageSet`: the Norgate export and the
    H.10 spot capture);
  - **declared series** (`hte.declared.build`, from `ops.vintages(...).pit_store()`, which `ops.forward_capture`
    now feeds).
- Nothing computes such an executable after its freeze, so an enrolled screen family receives no observations.
  `eprocess_step.weekly_intents` then pauses e-LOND every night (H1: `series_missing`, `elond_skipped`), and the
  family starves.

## 2. Principle: the forward observation is the backtest's computation, run each night on what was known that night

There is no second implementation. Each night the evaluator runs the **same code path** the screen used:

```
panel  = vendor_panel.build(vintage_set, spec(anchor, night), contracts=..., caller=forward attempt, fence=night)
panel  = panel.with_declared(declared.build(panel, vintages(ledger, sources, events).pit_store(), dspec, ...))
cache  = features.FeatureCache(panel)
P      = runner.signed_positions(cache, domain)                     # templates.positions, sign applied
inputs = ExecutionContext(panel, policy).inputs(P, domain, fence)    # (Pw, Rw, c, k, rollw, scale_shift)
net    = kernels.stage3_series(...)["net"]                          # the same kernel as the backtest
```

This inherits the backtest's timing exactly:
- **Execution offset:** `DomainTiming.execution_offset(lag) = feature_shift + lag − 1 + exec_after_decision`
  (`vendor_panel.py:193`), with lag 1 (`Policy.execution_lag`).
- **Scale shift:** `scale_shift = execution_offset − feature_shift + mark_shift` (`:200`).
- **Alignment:** `kernels.align` (`kernels.py:71`). The position from session `t` fills at the close of
  `t + offset` and earns `R[t + offset + 1]`.
- **Cross-domain leads:** chat 02's `hte_bundles.driver_shift(cache, driver, traded)`
  (`claude/m02-families`, `hte_bundles.py:610`) moves a driver `max(0, a_driver − a_traded)` rows back. It is part
  of the template, so it is inherited, not re-implemented.

**Full recompute from a fixed anchor, every night** (decision 01-F1 below).
- The stage-3 volatility scale is an EWMA of the candidate's own net returns from the window's start. A trailing
  window of a different length would start that EWMA elsewhere and give different numbers.
- So each night the evaluator recomputes every enrolled executable from the **frozen backtest's anchor** (the
  screen's window start, recorded in the batch manifest) to the night.
- The cost is linear in history and small (§6). Parity with the backtest then holds by construction, not by care.

**As-of reads only.**
- The panel and the declared series are built through a forward-role `engine.pit.Window` opened by the night's
  registered attempt (`manhattan.access`), as `ops.runner` does for route A. Every read is "as known at the night's
  close".
- The panel's feature view uses `as_of_with_availability`. Its mark view (`final`) is "latest known at the window's
  end", which is the night.

**Write once.**
- A date's observation is recorded the first night its inputs are all known and past their grace (§4). It is never
  rewritten.
- Later nights recompute the same date; a difference (a revised mark, a versioned source) is counted in health as
  `hte_revised` and logged in the sealed record. It never changes the recorded value, as `forward.plan` already
  does for route A (decision 01-F2).

## 3. First-seen stamps and what an observation carries

Each observation for executable `x` and date `d` carries the fields `forward.plan` writes for route A
(`forward.py:72`; `access.observation_values`):
- `net`, `gross`, `cost`, `turnover` and `exposure`, sealed when sealing is active;
- `pit_available`: the latest first-seen day over every input the date used. That is:
  - the panel rows up to `d`'s mark: the iMac capture's first-seen stamp per row (`capture.jsonl`);
  - the declared series' `available` days: `ops.vintages`, `max(nominal release, first sighting)`
    (`vintages.py:1097–1113`);
  - events' `known_day`;
- `reconstructed`: true when any input was backfill, or was seen later than its nominal release plus grace (the
  `ops.vintages` rule). A reconstructed observation is recorded but carries **no evidential weight** (route-A rule).

For the e-process, the evaluator returns the shape `weekly_intents` and `freeze_night` take:
`series[x] = (dates, net, seen)`, with `seen` the ISO first-seen day per date (`eprocess_step.py:37`, `:143`). This
is the same shape `runner-eprocess-step.patch` builds for route A.

## 4. Missing, stale and failed inputs: fail closed per member

1. **Configuration (H1b, before anything runs).** Every enrolled member's sources must be served.
   - `eprocess_step.config_problems(freezes, executables, sources)` (`:312`) is extended to screen members. Each
     member's sources are the union of `forward_capture.sources_of(row_key)` over its declared rows, plus the
     panel inputs (the Norgate panel, `h10_fx_spot`).
   - A member that reads a source with no automatic plan and no person assigned, or a blocked source (for example
     `agency_ratings`), is a config problem.
   - On any problem the runner refuses the night, and the freeze night refuses the freeze. The members are named in
     `eprocess_config_missing`. This is H1b as decided: loud, never a silent skip.
2. **A date whose inputs are not yet known.** No observation is written. The date stays pending, the
   `weekly_intents` key is simply absent for it, and the H1 pause applies to the family. It is retried next night.
   - A source in `forward_failed` tonight makes the night's new dates of every member reading it pending.
   - The panel's `fence` (the first row whose mark is not known at the night) bounds what can be computed.
3. **After the grace** (`forward.plan`'s `data_not_available_by_grace` rule):
   - a `missed_observation` is written for that member and date;
   - the e-process receives NaN for it, which it never fills;
   - health counts `hte_missed`.
4. **Stale sources.**
   - A source in `forward_stale` is still read as of the night: its age is part of the series (`declared` gives
     `age_days`), and the template's own staleness rule decides, exactly as in the backtest.
   - The evaluator adds no rule of its own, because a different rule would break parity.
   - Health lists `hte_stale_inputs` (member counts per source).
5. **A failed computation** (an exception in a template, or a refused read) for one member:
   - that member's new dates stay pending and are named in `hte_failed` (ids only, never values);
   - the other members are unaffected;
   - two consecutive nights failed for a member is an alarm (`status: degraded`).

The health fields are counts and identifiers only (blinding rules). No value or partial result is ever public.

## 5. Where it plugs in

**Nightly** (unapplied patch to `ops.runner.nightly`). A new stage, `evaluate_hte`, runs after `capture`
(including chat 03's `forward_capture` hook) and before `heartbeat`, under the same lock:
1. Load the enrolled screen members from the batch manifests (`batches_dir`), each with its frozen view identity
   (`FrozenView` id and candidate index, `describe(i)`, `spec_hash`) and its anchor.
2. Run the H1b check (§4, item 1).
3. Build the panel and the declared series once per night. Group members by domain, and compute positions and nets
   with the feature cache on (§6).
4. Write each new observation and `missed_observation` through `forward.plan`'s rules, committed with
   `A.commit_results(..., require_lock=True)` as route A is.
5. Hand `series` (§3) to `eprocess_step.weekly_intents`, in the same run as `runner-eprocess-step.patch`.

**Freeze night (U8).** `eprocess_freeze.freeze_night(..., series=...)` needs each member's series over the start-up
window. That window is the last 756 sessions strictly before the freeze day (C9-A1, `startup_state.HEDGE_SESSIONS`),
read from `READ_WEEKDAYS = 830` weekdays.
- The evaluator's **history mode** computes the same series once, on the sealed captures, and returns
  `(dates, net, seen)` for the start-up window.
- `reconstructed_from_seen` (`eprocess_freeze.py:143`) then marks the rows whose inputs were backfill.
- The core factors come in separately, through `factors_slot` (chat 01's `manhattan/factors/core.py`,
  `regression_set` and `hedge_matrix`).

## 6. Cost at about 3,700 enrolled survivors

Measured figures (`docs/manhattan/hte/REAL_DATA.md:109–118`, `BENCHMARKS.md:127–141`):
- one candidate over about 2,306 days on a vendor fixture with contract costs: **3.6 ms** (±30% host noise);
- panel build: 40 s; store: 147 s (fixed per night).

Nightly estimate:
- **Compute:** 3,700 × about 4.5 ms at about 2,900 days (2028), linear in history, comes to about 17 s of CPU.
  By 2035 (about 4,700 days) it is about 27 s.
- **Fixed:** the panel build (about 40 s, more at full universe) and the declared build. Building the declared
  series per declared spec, not per member, keeps that bounded.
- **Total:** a few minutes on one runner; memory is dominated by the panel.
- **Without the feature cache** it is about 12 times slower (BENCHMARKS.md:127), which is still under 10 minutes.

The contract stage (0.34 s per representative) is a screen-time check, not a nightly cost.

The freeze night's history mode is one computation per member over the start-up window plus the anchor. That is
the same order of cost, once per batch.

## 7. What it needs from the other chats

**From chat 02 (converter and census):**
- `bundle_for(executable_id)`: from a batch manifest, the deterministic reconstruction of the executable's bundle
  and binding, as the screen evaluated it. That is the `FrozenView` id and candidate index, and `describe(i)` with
  `spec_hash`. It is checked against the census's `executables_sha256` (as `manhattan/screen/census_check.py` does
  for the stages).
- Each member's declared row keys, for `forward_capture.sources_of(row_key)`.
- `hte_bundles` (with `driver_shift`) merged where the runner can import it.

**From chat 03 (data, capture, recorder):**
- `forward_capture.capture()` running nightly (the runner hook patch), `FORWARD` and `sources_of()`. Also the
  health fields `forward_failed` and `forward_stale`, which feed §4.
- `ops.vintages(ledger, sources, events).pit_store()` and `event_table(...)` over the ledger's captures, opened
  under the night's forward attempt.
- The **price panels with first-seen stamps**: the Norgate nightly export and `marketdata.spot_capture` run each
  night on the iMac (audit §5 item 2). Until they exist, every panel row is backfill and every observation is
  reconstructed, with no evidential weight. **This is the binding blocker.**
- `vendor_panel.build` and `declared.build` callable under a **forward-role window**. Two things block that today:
  - `realdata.REAL_DATA_ENABLED = False`;
  - the real screen refuses capture-built declared bundles (`scripts/manhattan_real_screen.py:450–472`; the
    `real-screen-serving-events.patch` draft).

  Both stay chat 03's and Ethan's switches. The evaluator only calls through them.
- `eprocess_step.weekly_intents` and `eprocess_freeze.freeze_night` with `series = {id: (dates, net, seen)}`, as
  built (no change needed).

## 8. The parity test (the acceptance test)

`tests/test_manhattan_ops_hte_forward.py`, on synthetic stores only:
1. **Replay equals backtest.** Build a synthetic `VintageSet` and an `ops.vintages` ledger whose every value is
   first seen on its nominal release day.
   - Run the backtest once (`execution.evaluate_candidate`, the reference kernel) to the end.
   - Then run the forward evaluator **night by night** over the last `N = 60` sessions, each night seeing only what
     was first seen by then, and collect each date's first-recorded observation.
   - Assert the two are **bit-identical** for every date and every template kind of the batch (trend, xsmom,
     meanrev, breakout, carry, and the `fam_*` templates), including a cross-domain lead (`driver_shift > 0`).
2. **Late data.** One declared value is first seen 3 days after its release. The affected dates are recorded
   later, are marked `reconstructed`, and carry the late value's `pit_available`. No date before its first sighting
   ever uses it.
3. **Look-ahead probe.** Tamper with every value first seen after night `n`. Every observation recorded by night `n`
   must be unchanged (as in the core-factor probe), plus a positive control that peeks one day.
4. **Write once.** Revise a mark after its observation is recorded. The record is unchanged, and `hte_revised`
   counts it.
5. **Fail closed.**
   - A source in `forward_failed` leaves that member's dates pending.
   - After the grace, a `missed_observation` is written and the e-process gets NaN.
   - A member reading an unserved source fails H1b, and the night is refused with the member named.
6. **Shape.** `series` feeds `weekly_intents` and `freeze_night` unchanged. This uses chat 03's existing fixtures.

## 9. Decisions (01-F)

- **01-F1. Full recompute from the anchor each night** (not incremental kernel state).
  Recommended: it gives parity by construction, at about 20 s of CPU. *Blocks:* the module's structure.
- **01-F2. Write once.** A recorded observation is never changed by a later revision; differences are counted
  (`hte_revised`). Recommended: route A's rule, and no revisionist evidence. *Blocks:* the recording step.
- **01-F3. No staleness rule of the evaluator's own.** Staleness is the template's, as in the backtest; the
  evaluator only reports it. Recommended, because a separate rule would break parity. *Blocks:* §4 item 4.
- **01-F4. Where it lives:** a new `manhattan/ops/hte_forward.py`, plus unapplied runner patches. Recommended.
  *Blocks:* nothing in the runner until the owners apply the patch.

## 10. Order of work after master's go

1. `hte_forward.py` with a history mode and a nightly mode, on synthetic stores, and the parity test (§8).
2. The unapplied patches: `runner-hte-forward.patch` (the stage, health fields and the series hand-off) and a
   `config_problems` extension for screen members.
3. A note to chat 02 and chat 03 with the interface requests of §7.

Nothing in this work touches a protected path, reads real or licensed data, or flips `REAL_DATA_ENABLED` or
`startup_state.ENABLED`.

## 11. Build status (23 December 2026)

Approved by master, with 01-F1 to 01-F4 as recommended.

**Built:**
- `manhattan/ops/hte_forward.py`.
- `tests/test_manhattan_ops_hte_forward.py`: 14 tests, plus one that runs only with the patch applied.
- **Parity (the acceptance test).** A 60-night replay, one night at a time, is **bit-identical** to the screen's
  stage-3 net series for all five of main's templates (trend, xsmom, meanrev, breakout, carry), with both signs,
  both sizings and both cost models.
- **Look-ahead probe** with a peeking control (an engine that earns tomorrow's return).
- **A late row:** recorded later, marked reconstructed, same value.
- **Write once:** a revision is counted once and never applied; a missed date stays missed.
- **Fail closed per member:** a failed source leaves dates pending, then missed after lag and grace; the other
  members are unaffected. H1b refusal. A failing member is named, and two nights in a row degrade the run
  (status `partial`).
- **Resuming from the ledger's payloads gives the same records.** The runner keeps no state between nights.
- `history()` for the freeze night's start-up window.

**The engines:**
- `SyntheticEngine` is main's HTE path (`runner.signed_positions`, `kernels.align`, `kernels.stage3_series`).
- `VendorEngine` is the vendor-panel path, with chat 03's execution offset and scale shift. It raises
  `EngineBlocked` until chat 03's modules (`hte.execution`, `hte.vendor_panel`, `hte.declared`) are on main and
  `realdata.REAL_DATA_ENABLED` is on.
- **On main, the HTE kernel is the earlier same-close one** (`kernels.align` has no offset). Chat 03's lagged
  execution model lives on `claude/m03-data-fills`.
- `LaggedEngine` uses that model: `hte.execution.ExecutionContext.inputs` (offset, cost slices, roll mask, scale
  shift), then `kernels.stage3_series(..., rolls, scale_shift)`.
- Its parity test, `tests/test_manhattan_ops_hte_forward_lagged.py`, **passes against claude/m03-data-fills at
  2de80919**. It was run there from a scratch copy: a 60-night replay is bit-identical to the lagged backtest at
  execution lags 1 and 2 for all five templates. A control shows the lagged series differs from the same-close one.
  On main the test is skipped (the module is absent), so it runs the moment chat 03's modules merge.
- The vendor-panel timing (feature shift, decision offset, mark shift), rolls and contract costs are tested through
  `VendorEngine` once chat 03's `build_night` exists.

**Unapplied patch:** `docs/manhattan/ops/drafts/runner-hte-forward.patch` (`runner.py`, `blinding.py`). It applies
cleanly to main, and the runner, e2e and blinding tests pass with it applied (91).
- A stage `evaluate_hte` after `evaluate`. It loads members from `<batch>/hte_members.json`. Without that file it
  does nothing, so route-A-only nights are unchanged.
- The H1b check (`hte_config_missing`), then the engine and the resumed recorder.
- The health fields are added to `blinding.HEALTH_SCHEMA`, all counts, words or booleans.
- **Writing the members' observations needs one more piece, requested of the runner owners:** an attempt kind for
  HTE forward observations in `manhattan.access`. `observation` and `missed_observation` are protected types:
  only `access` writes them, sealed, inside a registered attempt. Until it exists, the stage **refuses** a night that
  has new HTE observations to write, rather than dropping them.

**Requests sent:**
- **chat 02:** `hte_members.json` per batch, written at the freeze. That is `bundle_for` (id, family, `describe`:
  template, domain, params, cost_model, sizing, sign; and the frozen view's id, index and `spec_hash`), plus
  `sources` (the declared rows' `forward_capture.sources_of(row_key)` and the panel inputs).
- **chat 03:** a forward-window builder for `VendorEngine(build_night)` (panel, fence and first-seen per row, through
  the night's forward attempt), and the `forward_capture` hook's `forward_failed` / `forward_stale` handed to
  `Recorder.night`.

**Cost:** the Python loop over dates per member is O(history) per night. At 3,700 members and about 3,000 dates
that is about 11 million light steps a night, on top of the engine's compute. If it is slow, the revision check can
be vectorised without changing any rule.

**End-to-end check of the members file** (23 December).
- Chat 02's `hte_bundles.write_members` (`claude/m02-families` at bc7cd86, the pin for the vendor engine; fixture
  B1-F09 and B2-F55) writes a file that `load_members` reads: 168 members, with the count and digest checks
  passing.
- **Gap:** chat 02's `row_keys` are served panel refs (`cot_tff:AUD`, `record:<name>`, `event:<src>`), but
  `forward_capture.sources_of` expects census count-row keys and passes unknown keys through unchanged. So H1b
  would refuse every night. That fails closed, so it is safe, but it is unusable.
- **Requested of chat 03:** `sources_of_ref(served_key)`, which raises on an unknown ref. `load_members` switches to
  it once it exists.

**Vendor engine wired** (23 December).
- `VendorEngine(night_panel, sessions, policy)` calls chat 03's `hte.forward_night.build_night` (pushed at 37a89015),
  then the lagged execution model.
- The night's window must **end at the night**, because the vendor panel's mark view is "latest known at the
  window's end".
- Members that share a panel share one build per night.
- Its parity test, `tests/test_manhattan_ops_hte_forward_vendor.py`, uses chat 03's synthetic vendor fixture: three
  commodities and a declared CPI series captured through `ops.vintages`. Over the last nights it is bit-identical
  to the screen's own `VP.build` plus `DC.build` and the lagged stage 3 (trend, meanrev and breakout; both signs and
  both cost models).
- It passes against `claude/m03-data-fills` at 851b1147, run there from a scratch copy, in about 95 s. On main it
  is skipped.
- `default_engine()` stays blocked until real data is enabled and the runner stage builds each member's forward
  window.

**The access path** (23 December, after chat 03's d6e5d258).
- `hte_forward.plan(store, start_payload, res, member)` is what chat 03's `access._check_hte_plan` recomputes at
  completion. It follows route A's `forward.plan` rules and payload fields:
  - registration in force;
  - write once against the Store's records for the prediction;
  - `pit_available` = the later of the Store's `forward_capture.first_seen_by_date` (`ops.vintages` sources) and
    the engine's first-seen day (vendor marks are not in the Store);
  - reconstructed after date + lag + late (or a Store input backfilled or late);
  - weight from `ledger.forward_observation_weight`;
  - missed after date + lag + grace;
  - the engine's `started_utc` must equal the attempt subject's, to the second, or `StartMismatch` and nothing is
    recorded (chat 04's V2). `night_jobs` and `hte_run_night` require it, with no default.
- `AccessEngine` is the `engine(window, member)` for `access.run_bound_hte`. It calls `build_night` through the
  attempt's own window, then the vendor computation.
- Every engine now returns the per-day fields `observation_values` reads (gross, cost, turnover, exposure), rebuilt
  from the kernel's scale with its own cost helpers. `net == gross − cost` is checked bit for bit, and a difference
  fails closed.
- `tests/test_manhattan_ops_hte_forward_access.py` runs once `access-hte-observation.patch` is applied, and is
  skipped otherwise. It passes against chat 03's d6e5d258 with their four patches applied:
  - completion accepts exactly the plan, and refuses it with one observation dropped;
  - a late input makes the date reconstructed, with weight 0;
  - missed only after lag and grace;
  - write once after the commit;
  - no registration in force, no results.
- `load_members` uses `forward_capture.sources_of_ref` and refuses the night on an unknown ref.
- **Patches, in order:** chat 03's four (access-startup-state, runner-eprocess-step, runner-forward-capture,
  access-hte-observation), then:
  - `runner-hte-forward.patch`, rebased onto them. It reads `forward_failed` and `forward_stale` from the health
    record. With the five applied, the runner, e2e, blinding, access, eprocess and HTE tests pass (221), apart from
    chat 03's own patch-order tests, which re-apply patches already applied, and one of their tests that hides a
    module only from `sys.modules` (reported to chat 03, with the fix).
  - `eprocess-step-hte-config.patch`: `config_problems(..., hte_members=)`, which checks an enrolled HTE member
    through `hte_forward.config_problems`, imported lazily.
- **Still to wire (next):** inside the runner stage, one `hte_forward_observation` attempt per member and night
  (registration, a window ending at the night, `run_bound_hte`, `plan`, completion). Until then the stage refuses a
  night with new HTE observations.

**The nightly attempts** (23 December, master's step (1)).
- `hte_forward.registration_intents(...)` writes each member's `registration` at freeze, as route A does
  (`timing.assess`, `runner.prediction_id`, `kind: "hte"`).
- `hte_forward.hte_attempt(...)` declares one night's attempt: the evaluation window from the first observation to
  the night, plus the signal warm-up, and the identity from the lineage.
- In the runner patch, `runner.hte_run_night(...)` registers every due member's attempt before any window opens,
  then `run_bound_hte`, then `plan`, then `completion`, and commits results and terminals together; it fails the
  attempts on any error. It sits in the runner because `commit_results` and `forward_window` are runner, access and
  data paths only (`tests/test_manhattan_binding_access.py`).
- The `evaluate_hte` stage refuses a member with no registration in force, and calls `hte_forward.night_jobs`, which
  fails closed (`EngineBlocked`) until real data and the frozen-view loader are wired.
- `hte_forward.series_from_ledger` hands the recorded observations to `eprocess_step.weekly_intents`.

**End to end:** `tests/test_manhattan_ops_hte_forward_e2e.py` runs once the patches are applied. Against chat 03's
d6e5d258 with their four patches, mine and `eprocess-step-hte-config.patch`, it passes:
- registration at freeze;
- five nights of one attempt per member per night, through the real Store and access layer;
- write once (every prediction and date recorded once), and every attempt completed;
- a missed date only after lag + grace;
- the recorded series consumed by `weekly_intents` with no member missing;
- a night refused on H1b.

The related suites pass (231), apart from chat 03's baseline patch-order test and their two tests that hide a
module only from `sys.modules`.

**The frozen-view loader** (master's item (a)). `hte_forward.load_frozen(members_path, registry,
census_executables_sha256=, candidates_sha256=)` resolves chat 02's `hte_members.json` in the frozen registry view
it names, failing closed (`NightRefused`) on any mismatch:
- the file's count or `members_sha256`;
- a duplicate id;
- the census `executables_sha256` or the bundles manifest's `candidates_sha256`;
- a view root the registry cannot reproduce (`Registry.frozen(root=)`);
- an index outside the view;
- a `describe` that is not exactly `view.describe(index)`.

It returns `FrozenMember(member, view, index)`, which is what `access.HteMember` and `hte.adapters.lineage` take.
`tests/test_manhattan_ops_hte_forward_frozen.py` covers it on a synthetic freeze (`Registry` with
`fixtures.small_bundles()`, frozen): the accepted file, and each of the eight refusals.

The vendor panel spec is per screen run, not per member: the real screen builds it from its ingest configuration,
and the bundles manifest's `layout` must equal the panel's (`scripts/manhattan_real_screen.py`, `read_bundles`). So
`night_jobs` takes it from the screen run's record, with the code identity, policy and fence that the lineage needs.
That last binding needs the real-data run's records, so `night_jobs` stays blocked (`EngineBlocked`) until real
data is enabled.
