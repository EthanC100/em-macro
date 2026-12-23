# The HTE forward evaluator: what you adopt, in what order

For Ethan. Written 23 December 2026 by worker chat 01; the design is
[HTE_FORWARD_EVALUATOR.md](HTE_FORWARD_EVALUATOR.md). Merges, patches, switches and workflows are yours; no session
applies or flips any of them.

## What the branch adds (`claude/m01-hte-forward`)

- `manhattan/ops/hte_forward.py`. Each night it computes every enrolled screen executable's new observations, with
  the screen's own code, on what was known by that night. It recomputes from the backtest's start, records each date
  once, and fails closed per member.
  - Its registrations and attempts go through chat 03's sealed `hte_forward_observation` access kind.
  - `plan()` is what the access layer recomputes at completion.
  - `load_frozen()` checks each member against the frozen registry view it was screened in.
- **Tests (synthetic only):**
  - parity is bit-identical to the backtest on three engines: same-close, lagged at lags 1 and 2, and the vendor
    panel;
  - look-ahead probes;
  - write once, missed after grace, H1b refusal;
  - an end-to-end run over the real Store and access layer: five nights, with the reconciler clean;
  - the frozen-view checks.
- **Two unapplied patches** in `docs/manhattan/ops/drafts/`:
  - `runner-hte-forward.patch`: the `evaluate_hte` stage and `runner.hte_run_night`;
  - `eprocess-step-hte-config.patch`: H1b for HTE members.

It needs, merged first: chat 03's `claude/m03-data-fills` (`forward_capture`, `forward_night`, `hte.execution`,
`vendor_panel`, `declared`) and chat 02's `claude/m02-families` (`hte_bundles` with `write_members`, bc7cd86 or
later). Chat 04's MERGE_ORDER.md puts this branch last.

## Patch order, each with the test that proves it

Apply in a clean tree with `git apply docs/manhattan/ops/drafts/<name>.patch`, then run the command before the
next one.

| # | patch (owner) | then run |
|---|---|---|
| 1 | `access-startup-state.patch` (03) | `python -m pytest -q tests/test_manhattan_access_hte_patch.py tests/test_manhattan_ops_runner.py` |
| 2 | `runner-eprocess-step.patch` (03) | `python -m pytest -q tests/test_manhattan_ops_eprocess_step.py tests/test_manhattan_ops_runner.py` |
| 3 | `runner-forward-capture.patch` (03) | `python -m pytest -q tests/test_manhattan_ops_runner.py tests/test_manhattan_ops_blinding.py tests/test_manhattan_ops_e2e.py` |
| 4 | `access-hte-observation.patch` (03; requires `started_utc`, as regenerated at chat 03's 27ad4231) | `python -m pytest -q tests/test_manhattan_access_hte.py tests/test_manhattan_binding_access.py` |
| 5 | `runner-hte-forward.patch` (01) | `python -m pytest -q tests/test_manhattan_ops_runner.py tests/test_manhattan_ops_hte_forward.py tests/test_manhattan_ops_hte_forward_access.py tests/test_manhattan_binding_access.py` |
| 6 | `eprocess-step-hte-config.patch` (01) | `python -m pytest -q tests/test_manhattan_ops_eprocess_step.py tests/test_manhattan_ops_hte_forward_e2e.py` |

Notes on the table:
- After step 6, run the full suite (`python -m pytest -q`; check pytest's own exit code, hard rule 15).
- `test_manhattan_access_hte_patch.py` and the eprocess test "runner hook patch still applies cleanly" check that
  patches apply to an **unpatched** tree. They fail once the patches are applied, which is expected. Chat 03 can
  retire them when the patches are committed.
- With all six applied, 231 related tests passed in a scratch worktree, apart from those two checks.

## The switches, in this order

Each one is yours. Every step before the last leaves HTE evaluation refusing, never guessing.

1. **Network hosts** for the forward captures (the workflow's network policy, from chat 03's audit §6):
   - fred.stlouisfed.org, www.cftc.gov, www.ice.com, api.imf.org, sdmx.oecd.org, www.bis.org,
     www.cpc.ncep.noaa.gov;
   - www.bankofcanada.ca, api.riksbank.se, data-api.ecb.europa.eu, www.mof.go.jp, data.snb.ch,
     data.norges-bank.no, www.rba.gov.au, www.bankofengland.co.uk;
   - plus any hosts chat 03 has added since.
2. **`--forward-sources auto`** in the runner workflow (the flag comes from patch 3). The nightly captures start.
   Nothing is evaluated yet.
3. **The iMac's nightly captures**: the Norgate export and `marketdata.spot_capture`, with first-seen stamps.
   Without them every HTE observation would be reconstructed, with no evidential weight. This is the binding
   blocker.
4. **The C9 start-up flag**: `manhattan/ops/startup_state.py`, `ENABLED = True`. It is flipped only by the
   reviewed change with N1, never at run time. It needs the core factors frozen first (v4.0 C9 rule 5).
5. **`manhattan/hte/realdata.py`, `REAL_DATA_ENABLED = True`.** Then run the real-data screen. Its run record (the
   frozen registry root, the vendor panel spec, the code identity, policy and fence) is what the nightly jobs bind
   to.
6. **Enrol:** chat 02's `write_members` writes `<batches_dir>/<batch>/hte_members.json` at the freeze, and the
   registrations are written (`hte_forward.registration_intents`). Do this last. **As soon as a batch carries
   `hte_members.json`, every night refuses loudly until steps 1 to 5 are done.**

## The night's scheduled start (chat 04's V1)

The HTE stage reads rows dated on the night. So the runner must start after every enrolled root's settlement and
every declared series' release for that night are final:
- **Earliest start:** `manhattan.hte.settlement.latest_cutoff(<the enrolled members' instruments>, <night>,
  source_cutoffs(<their declared sources>))`. Each root's cut-off is its session close in the exchange's time zone
  plus the exchange's settlement delay: CME, CBOT, NYMEX, COMEX and ICE 90 minutes; Eurex and ASX 60; otherwise
  120; or a `ROOT_CUTOFF` override.
- **The schedule:** set the runner workflow's nightly start to that latest cut-off **plus a 30-minute margin**,
  taking the latest over the calendar year (time-zone changes move it), in UTC. Recompute it whenever a batch adds
  a root or a declared source.
- **What a late start does:** nothing unsafe. Each attempt records its actual start (`started_utc`, a required
  subject key), and `build_night` uses the same instant. That instant is required in `night_jobs` and
  `hte_run_night`, with no default and no fallback, and must be an aware time. `plan` refuses (`StartMismatch`,
  nothing recorded) when the engine's instant is missing or differs from the attempt's (chat 04's V2). A root not yet settled withholds the night: the panel ends
  at the previous session, and `NightPanel.late` names the roots. The night's date stays pending, is recorded the
  next night with its final value, and is missed only after lag + grace. It is never read early or stale (tested:
  `tests/test_manhattan_ops_hte_forward_vendor.py`, the late-root case).
- So a start that is too early costs a day of delay, never a wrong value. A start well after the cut-off is the
  intended case.

## What stays blocked (`EngineBlocked`) until the real-data screen run exists

- `hte_forward.default_engine()`: until `REAL_DATA_ENABLED`.
- `hte_forward.night_jobs()`: until the real-data screen run's record exists. One small binding remains to write
  then: per member, `load_frozen` plus that record's vendor spec, code identity, policy and fence, giving
  `AccessEngine` and `HteMember`.
- So `evaluate_hte` refuses any night with enrolled HTE members rather than skipping them. Route A is unaffected:
  without `hte_members.json` the stage does nothing.
