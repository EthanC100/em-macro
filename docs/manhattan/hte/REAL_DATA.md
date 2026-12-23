# HTE on real data: the data path, lagged execution, and where the real-data screen runs

Version 0.1, 2026-12-21, Project Manhattan worker 03 ("Data + fills"), branch `claude/m03-data-fills`. Code:
`manhattan/hte/{vendor_panel,realdata,execution,contract_stage,bench_execution}.py`,
`manhattan/marketdata/fixture_panels.py`. Tests: `tests/test_manhattan_hte_realdata.py` (synthetic vendor-layout
fixtures only).

**Status: built and tested on synthetic fixtures; real data is OFF.** Nothing on this branch fetches data, reads
em-macro-data, holds a credential, spends money, evaluates a strategy on real returns, pre-registers anything, or
edits a protected path or `config/manhattan.yaml`. The owner switch is designed here (section 5) and left off.

## 1. What changed, in one table

| before (main) | now (this branch) |
|---|---|
| HTE ran only on `data.generate` panels; `verify_synthetic` refused anything else (LIMITATIONS A6) | `vendor_panel.build` makes an HTE panel from `manhattan.marketdata` (Norgate export layout, Databento statistics layout) through sealed PIT windows; `realdata.verify_panel` admits it only when it is a verified synthetic vendor-layout fixture, or when the owner switch is on with an authorization |
| positions filled **at the close they were decided from** (`same_close_fill_next_day_return/v1`, S10 F8, A10) | default `Policy.execution_lag = 1`: fill at the settlement of the lag-th close **strictly after the decision**, decision-time vol scale; same-close kept only as a labelled `benchmark_only` run |
| one cost coefficient per domain, no rolls | on vendor panels: per row and asset cost coefficients derived from a per-root execution-realism `CostModel` at the price, ADV and volatility known at the decision; **both legs** charged on every roll |
| PR #85/#93 contract execution unreachable from HTE (E1-E4, C2, C4, C11) | `contract_stage.evaluate` runs a candidate in whole contracts on the vendor panel's real held months through `execution_realism.adapter.execute`; measured per candidate (section 4) |
| data identity = synthetic generator hash | vendor panel identity = builder code + spec + dataset ids + each PIT store hash + clock + timing + arrays; in the run identity with the execution offsets and the contract cost model id |

## 2. The real-data path

```
vendor bytes (private store, outside the repo)
  └─ marketdata adapters (Norgate export / Databento statistics; fence at parse time; licence check)
       └─ DatasetStore (immutable, hash-chained) ── VintageSet (first-seen history, revisions)
            └─ Reader(caller, domain, fence=config/manhattan.yaml) ── Window (sealed, metered, check_read)
                 └─ vendor_panel.build ── VendorPanel ── realdata.verify_panel ── HTE Runner
```

**Only through PIT windows.** The builder opens one exploration `Window` per fence domain with
`VintageSet.reader(...)`, so `manhattan.roles.check_read` decides what may be read (main's config: nothing after
2019-12-31; tested), every read is counted (`provenance.reads`), and each window's `PitStore.data_hash()` enters
the panel identity. This is owner decision A-3 alternative (b), the one the accounting memo requires before any real
data ([DECISIONS.md](../hte_accounting/DECISIONS.md) A-3; 03-D5).

**Two views of every value.**

| view | what it is | who reads it |
|---|---|---|
| feature view | the value of session `s` as known at the decision time of row `s + a`; `a` (the domain's *feature shift*) is the smallest whole number of rows by which every session's value is known (declared publication delay, vendor receipt times, late values) | templates: `returns()`, `carry()`; sizing and cost estimates (`known_level`, `adv`, `vol_points`) |
| mark view | the latest value known at the window's end (`Window.final`) | P&L: `pnl_returns()`; the settlement panel of the contract stage |

A later revision is never seen by the features (staler than reality, never ahead of it). The mark shift `m` (rows
until a mark is known) moves the vol scale back so it never uses an unpublished final (tested on the receipt-time
layout: preliminary one minute after the close, final eleven hours later, `m = 1`).

**Futures.** The contract held over session `t` is `marketdata.continuous.front_contract` (reference data only,
`roll_sessions` weekdays before notice). Returns are same-contract settlement changes; the calendar gap at a roll is
never a return; a roll is marked at the close where the held month changes; a roll whose two prices are not both
known stops the build (never filled; tested). An exchange holiday on the weekday calendar is a zero return and the
next return spans it; more than `max_gap` consecutive missing settlements stop the build. Carry is
`(ln S_front − ln S_next) × 12 / months apart` on feature-view settlements. Prices are unadjusted in exchange units
and are checked against the tick grid.

**Point-in-time, tested.** Values after a date `T` (sessions after `T`, and later deliveries) change nothing in
any array at or before `T`, and change no candidate's net series on window rows that earn sessions up to `T`, with
contract costs, rolls and the vol scale included (`test_values_after_t_never_change_anything_before_t`).

## 3. Execution of the screen

A position computed from data through session `t` is filled at the close of row `t + k` and earns from the session
after (`execution.py`, `kernels.align(..., offset=k)`):

| panel | `k` |
|---|---|
| synthetic generator | `lag` (data through close `t` is known at that close; PR #85's rule from there) |
| vendor | `a + lag − 1 + e`: decision `a` rows later at the research clock (17:00 New York in the fixtures), then the `lag`-th close strictly after it; `e = 1` when any close of the decision row precedes the decision time, so no fill is ever at a close before its decision |

With the fixtures' test assumption of a 10-hour publication delay, `a = 1`, `e = 1`, so `k = 2` at lag 1: a
settlement of Monday is used Tuesday at 17:00 New York and filled at Wednesday's settlement.

- **Vol scale at decision time** (EXECUTION_REALISM.md I7): period `i` uses the scale of `i − (k − a + m)`
  (`kernels.shift_scales`); the reference loop (`ref_stage3_series`) does the same and agrees to rounding.
- **Costs.** Synthetic panels keep the domain constants. Vendor panels with a `contract_costs` model get
  `c, k` per row and asset from `execution_realism.costs.hte_equivalent_coefficients` (spread and slippage ticks
  over price, fees over notional, square-root impact at `Policy.capital` over ADV), at values known at the decision,
  times the candidate's cost multiplier. `Policy.capital` is in the policy hash, so HTE's hidden capital-to-ADV
  ratio (I4) is now stated.
- **Rolls.** A fill row on which the held month changes is charged `|P[t−1]| + |P[t]|` (and two impact legs)
  instead of `|P[t] − P[t−1]|`, in stages 1-3 and the stage-4 M_eff recomputation.
- **Identity.** `run_identity["execution"]` is `next_available_settlement_fill/v1` (or the old label at lag 0);
  `execution_detail` holds each domain's `offset`, `scale_shift`, cost basis and the contract cost model id; the lag
  and capital are policy fields. Each change is a new run (tested).
- **Same close** survives only as `Policy(execution_lag=0, benchmark_only=True)`, labelled as before. A fixture with
  a planted lag-1 reversal shows why: the same-close fade earns it, the lagged one does not (tested).

Every HTE package still says `realistic_return_claims: false`; the use restriction and warnings now say
"lagged execution with screening-grade costs" (or "same-close" for the benchmark), and `data_class` says
`synthetic`, `synthetic_vendor_layout` or `vendor_historical_reconstructed`.

## 4. The contract-level stage and its cost

`contract_stage.evaluate(runner, i, market, costs)` takes the screen's own positions, offset and decision-time scale,
sizes **whole contracts** at the level known at each decision, places each on adapter decision row `fill − lag`,
and runs `execution_realism.adapter.execute` on `settlement_panel(panel, domain)`: the vendor panel's real held
months, both roll legs, tick-adverse fills, fees, impact and the participation cap (ADV and volatility shifted to
the true decision). Its output is labelled by `realism.assess` (`screening_net` with scenario costs).

### 4.1 Measured (this container: 4 vCPU Xeon 2.3 GHz, AVX-512, Python 3.13, NumPy 2.5.3, `OPENBLAS_NUM_THREADS=1`)

Command: `python -m manhattan.hte.bench_execution --target 100000 --workers 4 --contract-sample 120`. Raw record:
[`results/manhattan_hte/execution_bench_100k.json`](../../../results/manhattan_hte/execution_bench_100k.json).
Fixture: 30 fictitious roots (12 commodity, 8 rates, 10 FX) in the Norgate export layout, 2010-2019, through the PIT
windows; the synthetic comparison panel has the same number of evaluated days.

Screen runs: workload `workload.build(100000)` = 99,552 candidates, 4 workers, chunk 512, 2,306 evaluated days.
Fixture build (not per candidate): store 147 s, vendor panel 40 s (695,280 metered window reads), rolls 480 / 320 /
400 per domain, feature shift 1, mark shift 1, so `k = 2`.

| run | wall s | CPU ms per candidate | pass A s | pass B s | computed simulations | state |
|---|---|---|---|---|---|---|
| synthetic, same close (lag 0, benchmark) | 76.4 | 2.80 | 29.1 | 33.8 | 75,492 | closed |
| synthetic, lag 1 | 51.5 | 1.80 | 19.6 | 22.0 | 75,492 | closed |
| vendor fixture, lag 1, domain costs, roll legs | 95.7 | 3.41 | 33.3 | 42.5 | 73,932 | closed |
| **vendor fixture, lag 1, contract costs, roll legs** | 102.1 | **3.64** | 34.5 | 46.3 | 73,932 | closed |
| repeat: synthetic, same close | 64.6 | 2.35 | 23.7 | 29.6 | 75,492 | closed |
| repeat: synthetic, lag 1 | 76.8 | 2.83 | 28.9 | 34.4 | 75,492 | closed |

Host noise between identical runs is about ±30% (same close 2.35-2.80 ms, lag 1 1.80-2.83 ms; BENCHMARKS.md
measured 1.93 ms at 100k). **The lag itself costs nothing measurable.** The roll-aware, contract-cost path on the
vendor panel costs about 1.3-2x the synthetic screen.

**Contract stage** (`contract_stage.evaluate`, one process, 120 representatives on an outcome-blind stride over the
canonical order of the last run's computed representatives; the settlement panels are built once, 5.9 s):

| | seconds per representative |
|---|---|
| mean | **0.335** |
| median | 0.322 |
| max | 0.713 |
| labels | `screening_net` 120 / 120 |

That is **about 120-190 times** the same-close screen's CPU per candidate (0.335 s against 1.8-2.8 ms): inside the
100-1000x the docs estimated (LIMITATIONS section 3), at the low end.

### 4.2 Projection for one million executables on an 8-core machine

Arithmetic on the measured CPU per candidate, not a measurement: 1,024,272 executables, the 10^6 reference
representative share (617,584 computed simulations, BENCHMARKS.md section 2), 8 cores at an assumed 85% parallel
efficiency (this container measured about 83% at 4 workers for HTE).

| quantity | 1M executables, 8 cores, 85% |
|---|---|
| lagged screen, contract costs and rolls (passes A + B + stage 4): 1,024,272 × 3.64 ms | **0.15 h** (CPU 1.0 h) |
| old same-close screen, for comparison | 0.1-0.12 h |
| contract stage on every representative: 617,584 × 0.335 s | **8.4 h** (CPU 57 h) |
| the same at this run's representative share (74%) | 10.4 h |
| registration (stage 0; BENCHMARKS.md: 26 s at 10^6) | under a minute |
| one-off: ingest and panel build of a 30-root, 10-year store | minutes (fixture: 3 min) |

Memory: the screen's footprint is the one BENCHMARKS.md measured (positions are recomputed, not stored); the contract
stage holds one candidate's adapter state at a time per process.

**Reading.** The lagged, contract-cost, roll-aware screen costs about 1.3-2x the old same-close screen per
candidate; a full 10^6 screen stays well under an hour on 8 cores. The whole-contract stage is about 120-190x
the same-close cost per candidate, inside the 100-1000x the docs estimated, at the low end. Running it on **every**
representative (no outcome-based subset, so C11 needs no selection rule) is about 8-10 hours on an 8-core
machine: one night on the iMac. The adapter's day-by-day Python loop is the cost; a vectorised contract stage
validated against it is the speed-up if one is ever needed.

## 5. The owner switch (designed here, not flipped)

Real data runs only when **both** keys are present (`realdata.verify_panel`):

1. **`realdata.REAL_DATA_ENABLED`**, `False` in the source (a test pins it). Ethan flips it in a reviewed commit on
   main. Recommended: add `manhattan/hte/realdata.py` to the protected block of `.github/CODEOWNERS` (this branch
   cannot: CODEOWNERS is protected).
2. **`RealDataAuthorization`**, passed as `Runner(..., real_data=auth)`: `approval_ref` (where Ethan recorded the
   decision), `publication_delay_minutes` and its reference (03-D1), `instrument_file_sha256` (03-D2), `host`
   (03-D3: `imac` or `private_runner`), `store_root` and `workspace_root` (both outside this repository),
   `data_identity = pit_window_reads` (03-D5). It is refused when any field is blank or malformed, when a path is
   inside the repository (hard rule 7), or when `GITHUB_ACTIONS=true` (licensed values never reach public runners
   or their logs).

Without the switch, a vendor panel is accepted only if `fixture_verified`: every instrument is fictitious (`SYN_`
id, `SYN` exchange) and every settlement it holds regenerates bit for bit from the synthetic vendor-layout
generator at the spec's seed (at most 1% of marks may differ, for a revised final). Real data relabelled as a
fixture fails; a panel whose arrays changed after building fails its hash. Turning the switch on changes nothing
else: the market-data fence still limits reads to exploration dates, stage 5 stays disabled, packages stay
descriptive, and the accounting bridge still refuses non-synthetic panels (A-3, D-10).

## 6. Run plan: where the real-data screen executes

**Constraint.** Licensed values (Norgate, Databento) and row-level data derived from them never touch the public
repository, its pull requests, or its Actions logs (hard rule 7). The cloud sessions that write this repository
must not hold them either. So the real-data screen runs on a machine Ethan controls, and only digests, counts and
aggregates come back.

| option | verdict |
|---|---|
| **the iMac (recommended, 03-D3)** | already planned for licensed-data evaluations (ETHAN_ACTIONS item 4); 8 cores fit the projection; data never leaves Ethan's machine |
| a private Linux VM in Ethan's AWS account | equivalent; use only if the iMac is busy with the simulation run (ETHAN_ACTIONS item 16) |
| GitHub-hosted runners of this public repository | **never**: logs and artifacts are public |
| Actions of a private repository (e.g. em-macro-data) | not recommended: a second place licensed data and logs live, under GitHub's terms; sessions attached to that repository could read outputs |
| a Claude Code cloud session with em-macro-data attached | **no** for the screen: the session's transcript and the public repo's branches are one step away from the values |

**What Ethan sets up on the iMac (once).**

1. A pinned environment: `python3 -m venv ~/venvs/em-macro && ~/venvs/em-macro/bin/pip install -r
   requirements-manhattan-runner.lock` (the HTE needs only NumPy and the standard library beyond that).
2. Clones: `~/code/em-macro` (main) and a **read-only** clone of em-macro-data (`~/data/em-macro-data`, pulled by
   hand; no push credentials on the screen account).
3. Private directories outside both clones: `~/manhattan-private/marketdata-store` (the `DatasetStore`, created with
   `allow_licensed=True`) and `~/manhattan-private/hte-workspaces`. Back them up; never commit them.
4. Answers to 03-D1 to 03-D5 (section 7), recorded where Ethan keeps decisions (an issue or a commit message on main),
   and the reviewed instrument file (03-D2) with its SHA-256.
5. The switch commit on main (03-D6) and the CODEOWNERS line for `manhattan/hte/realdata.py`.
6. Before any run whose numbers will be looked at: the pre-registration of the screen (Ethan only, hard rule 4;
   FORWARD_RECORDING_CAMPAIGN.md section 3; C9): lag, research clock, roll rule, cost sources, window, workload.

**The engineering pilot (after 1-5; timing and accounting only).**

```
cd ~/code/em-macro && git pull
python -m manhattan.marketdata ingest-norgate --snapshot ~/data/em-macro-data/norgate/<snapshot> \
    --store ~/manhattan-private/marketdata-store --instruments <instrument file> \
    --retrieved "$(git -C ~/data/em-macro-data log -1 --format=%cI -- norgate/<snapshot>)" \
    --delay-minutes <03-D1> --delay-reference "<03-D1 reference>" --owner-approval "<approval ref>"
python - <<'PY'   # build the vendor panel (exploration dates only) and print its identity and counts only
...  # vendor_panel.build(...) -> print(panel.data_hash, panel.fence, panel.timing, panel.provenance["reads"])
PY
OPENBLAS_NUM_THREADS=1 python -m manhattan.hte.bench_execution ...   # the same harness on the real panel: CPU
                                                                      # per candidate only, results not opened
```

Outputs that may come back to the public repository: panel and run identities (hashes), counts, timings, the
validation report's codes, and reconciliation states. Never: values, returns, statistics per candidate,
packages of a real-data run, or files from the private directories.

### 6.1 Runbook: one command, rehearsed first

`scripts/manhattan_real_screen.py` is the whole run: preflight, snapshot, ingest, panel, register, screen, contract
stage and report. Rehearsal and real mode run the same code. The only differences are where the snapshot comes from
and the owner switch.

**1. Rehearse on the iMac (no licensed byte, nothing to approve):**

```
cd ~/code/em-macro && git pull && OPENBLAS_NUM_THREADS=1 \
  python scripts/manhattan_real_screen.py --rehearsal --root ~/manhattan-private/rehearsal --target 20000 --workers 7
```

What it does:
- writes a 30-root synthetic snapshot in the vendor export layout;
- ingests it with `python -m manhattan.marketdata ingest-norgate`, the same command as a real ingest;
- builds the panel through the PIT windows, and the guard must accept it as a fixture;
- registers `workload.build(20000)`;
- starts the screen in a child process, **kills it with SIGKILL after a third of pass A**, then resumes it;
- requires `reconcile` to report `closed` with no violation;
- runs the contract stage on every representative;
- writes `<root>/report/report.md` and `report.json`.

Any failed check stops the run with a message.

**2. Real run (after 03-D1, D2, D3, D5, D6 and D7):**

```
D=~/data/em-macro-data/norgate
OPENBLAS_NUM_THREADS=1 python scripts/manhattan_real_screen.py --root ~/manhattan-private/screen-<date> \
  --snapshot $D/2026-11_futures --retrieved <commit time of that folder> \
  --snapshot $D/2026-11_financials --retrieved <commit time of that folder> \
  --snapshot $D/2026-12_additions --retrieved <commit time of that folder> \
  --metadata $D/2026-11_metadata/metadata.csv --metadata $D/2026-12_additions_metadata/metadata.csv \
  --instruments <reviewed instrument file> --bundles <frozen families folder> \
  --authorization ~/manhattan-private/authorization.json \
  --delay-minutes <03-D1> --delay-reference "<03-D1 reference>" --owner-approval "<approval ref>" \
  --target <N> --workers 7
```

- `authorization.json` holds the fields of `RealDataAuthorization` (section 5). Preflight refuses if the instrument
  file's SHA-256 is not the authorization's, if a folder has no `--retrieved`, or if there is no contract
  metadata.
- With the switch off, real mode stops at preflight and creates nothing (tested).
- Real mode (03-D22, built):
  - `reference.norgate_plan` turns the reviewed instrument file into instruments and domains. It finds each
    root's Norgate market in whichever folder delivers it, and lists every root left out with its reason.
  - Each folder is ingested with `ingest-norgate --markets ... --metadata ...`, and all the datasets form one
    vintage set and one panel.
  - Contracts come from Norgate's per-contract metadata, never generated.
  - Only the panel's domains are registered.
  - Tested on synthetic split folders (`fixture_panels.split_norgate_snapshots`).
- `--bundles DIR` (required in real mode) reads the frozen families as chat 02's converter writes them
  (`manhattan.families.hte_bundles`, PR #122). `bundles.json` and `manifest.json`:
  - The manifest must carry `layout` (domain -> roots in column order), and it must equal the panel's. Bundles
    address roots by column, so any other layout is refused.
  - The manifest must also carry `template_modules`, which every process imports: the parent, the screen child and
    each contract worker.
  - Rehearsed end to end with chat 02's converter output on the synthetic panel: 3,100 candidates; kill and
    resume; reconcile closed with 0 violations.
- `--spot DIR` adds the fx domain from free spot fixings:
  - `python -m manhattan.marketdata capture-spot` downloads the 19 H.10 series through FRED, bounded to the
    window by `cosd`/`coed`, and the CBRT daily bulletins. It writes them into DIR with an append-only first-seen
    log (`capture.jsonl`) and never downloads a file twice.
  - The real run checks every file against the log. It then ingests each source with its adapter, and builds one
    `fx` domain whose pairs read their own source (`DomainSpec.instrument_sources`: TRY from the CBRT beside the
    H.10 pairs).
  - Delays (03-D24): H.10 11,520 minutes (weekly publication, 8 days); CBRT 960 minutes.
  - Spot representatives skip the contract stage (`spot_no_contracts`): spot FX has no contracts, so its costs are
    the screen's domain constants.
- Registry records keep `synthetic: true`. It is HTE's record schema, part of every HF/HH/HS hash. The data claim is
  the run identity's `data_class` (`vendor_historical_reconstructed`).
- Coverage: the November 2026 export holds only 28 of the draft's futures. The December additions (03-D23,
  `2026-12_additions` with `2026-12_additions_metadata`) bring the rest; `--snapshot` and `--metadata` repeat.
- Copy back only `report.md`: it holds counts, hashes, states and timings. Never copy the store, the snapshot, the
  workspace or the contract results.

**Measured rehearsal (this 4-vCPU container, 4 workers):** measured on 21 December 2026, 20,000-executable workload (19,968 candidates), every
representative through the contract stage:

| step | seconds | facts |
|---|---|---|
| preflight | 0.01 | no problem |
| synthetic snapshot (30 roots, 1,443 files) | 8.9 | |
| ingest through the CLI | 82.9 | 2,823,480 rows, one dataset |
| panel through PIT windows | 87.8 | 2,607 rows; feature shift 1, mark shift 1; guard: `synthetic_vendor_layout` |
| register and freeze | 1.2 | 19,968 candidates |
| screen until SIGKILL | 7.0 | 29 chunks completed, then the process group was killed |
| screen resumed to the close | 29.0 | 8 attempts marked `attempt_interrupted`; `reconcile`: closed, 0 violations |
| contract stage, every representative | 1,999.2 | 16,996 representatives; all ok; all `screening_net`; 0.46 s each with 4 processes |
| **total** | **2,218 (37 min)** | |

On an 8-core iMac with 7 workers, the same run would take about 20 minutes, almost all of it the contract stage
(16,996 × 0.46 s / 7). At 10^6 executables the contract stage is about 617,584 × 0.46 s / (8 × 0.85), which is
about 12 hours. That is a little above section 4.2's single-process figure, because four processes share the
container's caches.

## 7. Decisions for Ethan (worker 03)

| id | question | recommendation | blocks |
|---|---|---|---|
| **03-D1** | Norgate publication-delay assumption: when is a session's settlement assumed available? | State a conservative fixed delay after the exchange close, for example **960 minutes (the next exchange-local morning)**, and who accepts it. A Norgate snapshot is backfill, so a conservative delay costs one row of lag, never a look-ahead. This session does not know Norgate's real update time and does not guess it (marketdata DESIGN 9.1.1) | every Norgate panel (`VintageSet` refuses a source without it) |
| **03-D2** | The instrument reference file (exchange zone, settlement time, multiplier, tick, fence domain, HTE domain per market) | A session drafts it from public contract specifications (`ledger/settlements.CONTRACTS`, `em_macro/commod_data.MARKETS`, exchange specs) as a public file; Ethan reviews it and its SHA-256 goes into the authorization | building any real panel |
| **03-D3** | Runner host for licensed data | **The iMac**; a private AWS VM only as overflow; never public GitHub runners | the pilot and the screen |
| **03-D4** | Databento history purchase (spend) | **No for now.** Norgate is enough for an exploration-grade, reconstructed screen. Revisit only for genuine receipt-time history (from 2010-06) once a screen exists that needs it | genuine (non-reconstructed) availability; nothing in the pilot |
| **03-D5** | Data identity for real data (A-3) | **(b) reads through PIT windows**, as built: the panel binds each window's PIT store hash and its own arrays. Binding by hash alone (A-3 (a)) stays synthetic-only | connecting real-data HTE to the accounting bridge |
| **03-D6** | The owner switch | Keep **off** until 03-D1, D2, D3, D5 and D7 are answered; then flip it on main in one reviewed commit and add `manhattan/hte/realdata.py` to CODEOWNERS | any real-data run |
| **03-D7** | Pre-register the execution methodology of the screen (lag 1, research clock 17:00 New York, front contract until 5 weekdays before notice, cost model and sources, window, capital) | Pre-register before any real-data run whose returns are read; the engineering pilot (timing only, nothing opened) can precede it | using any real-data result (hard rule 4, C9) |
| **03-D9** | A source for EM interest-rate swaps (2y/5y/10y, 9 currencies) used by batch 1 | Defer: run batch 1's other families first; if needed, price a vendor curve history separately (a spend, like 03-D4) | every swap family in batch 1 |
| **03-D10** | Build order for free sources (section 8) | First the H.10/FRED spot FX adapter and FX-spot domain, then per-vintage capture (CFTC, EIA, CPI, policy rates), then the event table | the FX-spot, positioning, macro and calendar families |
| **03-D11** | Aluminium: LME (3-month rolling prompt, or the third-Wednesday monthly prompts) or COMEX ALI (monthly, thin) | The LME third-Wednesday monthly prompt, if the snapshot carries it; otherwise drop aluminium from batch 1 | the aluminium families |
| **03-D12** | Licensed non-price series (SGE/LBMA premium, IG issuance, BCOM weights) | Defer, as with 03-D9; run the public-source families first | the families that use them |
| **03-D13** | Accept the instrument draft (`INSTRUMENTS_AND_COSTS_DRAFT.md`, `reference/instruments_draft.json`) as the 03-D2 file after checking its unverified fields | Accept the verified rows now; have a person read CME's fee PDFs, LME's specs and the JGB/ASX settlement times | building real panels; the SHA-256 in the authorization |
| **03-D14** | Declared release lags for sources whose rows carry no release date: Bundesbank 10y 1 day, SNB sight deposits 3 days, GPR 7 days (`source_catalogue.py`) | Approve them as conservative assumptions, as with 03-D1. Each value is then usable only after the lag, never earlier | us_de_10y, snb_sight_deposits, gpr_index |
| **03-D15** | The 25 `manual_capture` keys (section 8b): no machine-readable free source was found | Record them by hand in the canonical layouts (first-seen, so reconstructed), or drop the 25 families that need them from the first screen | those families |
| **03-D16** | Contract stage: every representative or a subset | **Every representative** (about 8-10 hours on 8 cores at 10^6; section 4.2). No outcome-based subset, so C11 needs no rule | the compute plan; prereg item E13 |
| **03-D17** | The real run registers chat 02's frozen families, not `workload.build`. Who writes the family-to-HTE-template mapping (`--bundles`)? | Chat 02 owns the families. The mapping is a small converter from its catalogue to `registry.Bundle`s, reviewed by both | the first real screen |
| **03-D18** | Batch 3's `norgate_logpx` is declared as a "back-adjusted continuous front contract" log price (39 families). A back-adjusted series computed once over the full sample is look-ahead (marketdata DESIGN 2.4) | Serve it from the vendor panel as the cumulative same-contract log return known at each decision (a point-in-time back-adjustment); chat 02's contract should say so | 39 batch-3 families |
| **03-D19** | Runner-side derived columns (02-D13): accept `manhattan/hte/derived.py` (realised vol, abnormal-volume return, OI growth, limit move, named log spreads, crush and crack), with its code hash in each data contract | Accept as drafts. The crush and crack unit weights and the daily limits per root are reviewed with the instrument file | the families using derived columns |
| **03-D20** | The outcome-blind collection rule for export bans and mine disruptions (`EVENT_COLLECTION_RULES_DRAFT.md`): thresholds, dated reference tables, sources, collectors | Fix the [ETHAN] items before anyone collects. Unscheduled CB moves need no rule: they are flagged from the meeting calendar | export_bans, mine_disruptions |
| **03-D21** | Derived columns chat 02 named without a definition: volbeta's FX-volatility innovation, oilshare, cattle_feeding_margin, CC_minus_LCC_usd (needs GBPUSD), partners, holiday_ret, ZQ2 (second-month level), and the 'world' and 'cmdty' baskets in the MTD/QTD differentials | Chat 02 writes each as a formula on panel columns. `derived.COLUMN_RULES` lists what is built and what is missing | the families using those columns |
| **03-D22** | Real mode of `scripts/manhattan_real_screen.py` still uses the rehearsal root set and synthetic contract lists, and one snapshot folder (Norgate is split into `2026-11_futures` and `2026-11_financials`) | Build next: roots and contracts from the reviewed instrument file and the snapshot; two ingests into one panel. Tested on synthetic vendor layouts only | the real run (step 7 of IMAC_SETUP.md) |
| **03-D23** | The November 2026 Norgate export holds 28 of the draft's futures: 24 commodity roots, plus the Bund, OAT, BTP and gilt. It does not hold ZT, ZF, ZN, ZB, ZQ, CGB, FGBS, ALI, C, W, DC, LBR, OJ, RC or ZO | Ethan exports them on the Windows server while the subscription runs (to about May 2027), after adding the codes to `scripts/norgate_export.py`; or the first screen runs with four European bonds as its rates domain | rates-domain families; US curve families |
| **03-D24** | Publication delays of the spot sources: H.10 (FRED DEX series) and the CBRT bulletin | Proposed by worker 03: H.10 **11,520 minutes** (the Fed publishes H.10 weekly, on Monday for the previous week, so a rate is public up to about 8 days later; adapters.fred_h10); CBRT **960 minutes** after its 15:30 Istanbul publication (03-D1's end-of-day delay). Both are script defaults (`--h10-delay-minutes`, `--cbrt-delay-minutes`) | the fx domain's feature shift; FX families |
| **03-D8** | Cost terms for real roots (C5): published exchange fee schedules and the broker's commission, with dates | Record them as `published_schedule` sources; spread, slippage and impact stay `scenario` until estimated | any label above `screening_net` |

Ethan's two documents: [ETHAN_CHECKLIST_03.md](ETHAN_CHECKLIST_03.md) (03-D13) and [IMAC_SETUP.md](IMAC_SETUP.md) (plain-language §6).

### 7.1 Answers recorded

Unless marked otherwise, each answer was **decided by master under Ethan's delegation, 2026-12-21**. Ethan kept
four things for himself: flipping the real-data switch (the reviewed commit and the CODEOWNERS line), freezing the
execution rules, any spending, and reading the documents agents cannot fetch.

| id | answer |
|---|---|
| 03-D1 | 960 minutes after the exchange close (the next exchange morning), conservative |
| 03-D2 | worker 03 drafts; a person verifies the unread fields (03-D13) |
| 03-D3 | the iMac; an AWS VM as overflow |
| 03-D4 | no Databento spend for now |
| 03-D5 | (b) reads through PIT windows, as built |
| 03-D6 | off until Ethan's reviewed commit (**Ethan**) |
| 03-D7 | worker 03 drafts; Ethan freezes (**Ethan**) |
| 03-D8 | yes |
| 03-D9 | EM swaps deferred |
| 03-D10 | worker 03's order |
| 03-D11 | LME monthly if the snapshot has it, else drop aluminium |
| 03-D12 | licensed non-price series deferred |
| 03-D13 | Ethan reads the CME fee PDFs, the LME specs and the JGB/ASX settlement times (**Ethan**; checklist: `ETHAN_CHECKLIST_03.md`) |
| 03-D14 | the declared lags are approved |
| 03-D15 | the 26 manual-capture families are left out of the first screen and added later |
| 03-D16 | the contract stage runs on every representative |
| 03-D17 | chat 02 builds the converter; worker 03 reviews its PR |
| 03-D18 | sent to chat 02 as a fix |
| 03-D19 | `derived.py` accepted as a draft |
| 02-D14 | TRY from the CBRT: built (`marketdata.adapters.cbrt`) |
| 03-D20 | concrete, conservative, outcome-blind defaults filled in (`EVENT_COLLECTION_RULES_DRAFT.md`, rule version 1), each cited and dated; Ethan may revise before freeze |
| 03-D21 | passed to chat 02 to define |
| 03-D22 | built: real mode reads the reviewed instrument file, both Norgate folders and the metadata file (tested on synthetic layouts; the switch stays off) |
| 03-D23 | (a), decided by master under Ethan's delegation, 2026-12-21: `scripts/norgate_export.py` targets every draft future Norgate carries (group `additions`, Norgate's symbols; JB, ALI, AH and LBS not in the subscription, skipped); Ethan runs [ETHAN_NORGATE_REEXPORT.md](ETHAN_NORGATE_REEXPORT.md) before the licence ends (about 5 May 2027); real mode takes the third folder and its metadata |
| 03-D24 | both conservative delays accepted, decided by master under Ethan's delegation, 2026-12-21: H.10 11,520 minutes; CBRT 960 minutes after 15:30 Istanbul |
| 03-D25 | keep `public_from` 2015-01-01 for the Cleveland nowcast as a conservative placeholder; the launch date is a line in [ETHAN_CHECKLIST_03.md](ETHAN_CHECKLIST_03.md) section E (decided by master under Ethan's delegation, 2026-12-21) |

## 8. Coverage against batch 1's data needs (chat 02, draft PR #122, families README section 3)

The table sorts what batch 1's 50 families declare into what this path reads today, what needs new capture, and the licence. **Covered** means an adapter exists and the HTE panel can be built from it. **Schema only** means the market-data schema holds the series but no adapter exists yet. **New capture** means neither exists.

| need | count | source | licence | this path today |
|---|---|---|---|---|
| Treasury futures TU FV TY US; Bund, Gilt, JGB, ACGB, CGB futures | 9 | Norgate futures (em-macro-data) or Databento | licensed | **covered** (futures roots in an HTE domain; 03-D1, D2) |
| commodity futures (20 named + aluminium) | 21 | Norgate (LME aluminium: check that Norgate carries it) | licensed | **covered** for exchange-traded roots; aluminium unverified |
| M1-M2 spread instruments (CL CO NG HO ZC ZS ZW HG) | 8 | derived from the same contracts | licensed (derived) | **partly**: the panel builds front and next per root (carry uses them). A spread as its own tradable column, with two-leg costs, is a small extension. Derived values stay runner-side (02-D9) |
| G10 FX spot (9) and EM FX spot (16) | 25 | FRED H.10 (free; daily, posted weekly), plus a fixing source for EM pairs H.10 lacks (COP, PEN, CLP, TRY, HUF, CZK, PHP, IDR); BCB PTAX for BRL (free) | public / free | **schema only**: no FX-spot HTE domain and no H.10 adapter to the schema (`manhattan.ops.data` captures H.10 for three pairs). FX futures roots via Norgate are the covered alternative for the G10 pairs |
| EM swaps 2y/5y (9 ccys) and 10y (MXN, ZAR) | 20 | no free daily point-in-time source in the project; vendor curves (Bloomberg, Refinitiv) or a paid feed | licensed, not held | **new capture and a data decision**: no source, no adapter |
| daily declared series: equity indices, 2y differentials, H.15 10y and TIPS, PTAX, foreign net buying, ETF gold holdings, exchange stocks, Treasury returns at foreign closes | about 10 | H.15 and FRED (free); exchanges and ETF sponsors (free, scraping terms vary); equity indices (licensed for history) | mixed | **schema only** (an observation per session with `published_at`); one thin adapter per source. Derived settlement series (margins, ratios) are computed runner-side from covered futures (02-D9) |
| weekly or slower per-vintage series: CFTC TFF and Disaggregated, EIA storage, MBA, USDA Crop Progress, NOAA degree days, TIC holdings, FX reserves, CPI, policy rates, fiscal, coupon sizes, IMF gold, ONI, dividends | 15 | agency releases; ALFRED for revisions where it exists | public / free (MBA: licensed) | **new capture**. The market-data layer already models vintages (a revision is a new version with its own availability), so these need adapters plus release-date tables per source. HTE's panel has no non-daily input today; such series would enter as feature-view columns forward-filled from their availability day |
| record sources: auction calendars (Treasury, DMO, EM), release calendars, WASDE, OPEC, purchase operations, pension dates, index inclusions, rating actions, festivals and Lunar New Year, RVP dates, first notice days | 12 | agencies, exchanges and public calendars; rating actions and index inclusions are often licensed | mostly free | **new capture**, except first notice days: they come from contract reference data (03-D2). They need an event table (date, announced-at, source), which the schema does not have yet (`AdjustmentEvent` is the closest model) |


**Batch 2 additions** (chat 02, families README section 3 item 4):

| need | source | licence | Norgate | this path |
|---|---|---|---|---|
| Schatz (FGBS), OAT (FOAT), BTP (FBTP) futures | Eurex specs fully verified (instrument draft) | licensed prices | expected in Norgate's Eurex set; **check** the snapshot's market list (em-macro-data `COVERAGE.md`) | covered once in the snapshot |
| platinum (PL), palladium (PA) futures | NYMEX specs (search text; fees unknown) | licensed prices | expected (NYMEX metals); **check** | covered once in the snapshot |
| H.4.1, CP rates, H.15 2y/5y/10y, TIC, MTS, jobless claims, Treasury bill announcements | Federal Reserve, Treasury, DoL (ALFRED where it has vintages) | public | no | `vintages` (`fred_realtime` or `canonical_vintage`) + calendar |
| Bundesbank 10y, SNB sight deposits, Norges Bank FX announcements, MoF weekly flows, PBoC parity, BCRA rate, reserve requirements, published intervention, current accounts, IP, external debt service | central banks and ministries | public | no | `canonical_vintage` adapters per source (new) |
| EIA daily WTI spot and weekly petroleum items, rig counts, SPR notices, BSEE shut-ins | EIA, Baker Hughes (rig counts: free to view, terms to check), DoE, BSEE | public (rig counts: check) | no | `weekly_table` / `canonical_vintage` + release calendars |
| USDA exports, flash sales, cattle on feed, hogs and pigs, crop condition and planting progress | USDA FAS/NASS | public | no | `canonical_vintage` + `commodity_calendar` |
| NBS PMI, China customs, China cotton auctions, cocoa arrivals, UNICA, southern-hemisphere harvest, load-shedding stages, US Mint sales, GPR index, ICE certified stocks | agencies and publishers | mostly public; ICE stocks: free reports, terms to check | no | `canonical_vintage` adapters (new) |
| SGE premium (LBMA prices), IG issuance, BCOM weights | SGE/LBMA, dealers or data vendors, Bloomberg | **licensed** | no | not without a licence decision (03-D12) |
| PGM settlements | derived from the PL/PA futures above | licensed (derived) | yes (derived) | runner-side only (02-D9) |
| record sources: buybacks, syndications, lifer plans, Eurobond pricings, IG upgrades, remittance peaks, mining tax dates, tourism seasons, MSCI reviews, weather windows, EIA gas report dates, `mx_tax_deadlines` | issuers, debt offices, agencies; MSCI review dates are public, constituents licensed; `mx_tax_deadlines` is PR #115's | mostly public | no | `canonical_event` (event table); `mx_tax_deadlines` stays PR #115's |

**Build order (03-D10, as the master relayed):**
1. H.10 spot FX adapter and FX-spot HTE domain: **done**. `marketdata.adapters.fred_h10`, `fx_spot` domains in
   `vendor_panel`, spot returns from fixings, domain costs. H.10's weekly publication gives a feature shift of 6
   rows under the test assumption.
2. Rule calendars (02-D12): **done for TARGET, Tokyo and EM listed calendars, and gotobi**
   (`manhattan/ops/rule_calendars.py`). They follow PR #115's `BusinessDays` convention without touching #115's
   branch. Japan and EM holiday lists still need capturing, as published lists with their publication dates.
3. Release-dated capture (CFTC, EIA, CPI vintages): **done** (section 9). Next come per-source adapters for the
   central-bank and agency series above.
4. Event table: **done** (section 9). Next come the record-source captures.

**What this means for the plan.**

- The licensed futures half of batch 1 (38 instruments) is the part this branch makes runnable once 03-D1 to D3 are answered. Everything licensed stays on the iMac (section 6).
- The free sources are the larger build:
  - an H.10/FRED spot adapter and an FX-spot HTE domain;
  - adapters for the daily declared series;
  - per-vintage capture for the 15 non-daily series;
  - an event-table type for the record sources.

  These can be built and tested on synthetic fixtures in the public repo, like this branch.
- EM swaps have no source at all: a new decision (03-D9) is needed before any family that uses them can run.
- Settlement-derived series stay runner-side, in line with chat 02's 02-D9. Nothing in this path writes them to the repository.

### 8b. Every declared data key, by capture status (`manhattan/ops/source_catalogue.py`)

Chat 02's batch 1-6 families declare 150 data keys (branch `claude/m02-families` at `c8c485d`; batches 1-4 as of `2cd6f13`, after the kill-condition rewrites; `data` blocks only, keyed by data key, never by family ID). The **families** column counts each family once per key, and one family can need several keys. Statuses are defined in the module docstring.

| status | keys | family references |
|---|---|---|
| capture | 82 | 98 |
| manual_capture | 29 | 29 |
| rule_calendar | 11 | 11 |
| derived_runner | 9 | 14 |
| licensed_deferred | 8 | 8 |
| derived_public | 6 | 7 |
| panel | 5 | 56 |

Adapters added in this round, in the order the master set, with the families each unblocks:

| adapter (source ids) | layout | keys (families) |
|---|---|---|
| H.15 curve and CP rates (`fred_dgs2/5/10`, `fred_dfii10`, `fred_dtb3`, `fred_dcpf3m`) | `fred_realtime` (ALFRED vintages) | ust10_yield (1), tips10_yield (1), ust_fly_h15 (1), cp_spread (1), us_de_10y (1, with Bundesbank), fomc_2y_change and rate_diff_2y (derived, 2) |
| H.4.1 (`fred_wresbal`, `fred_swpt`, `fred_wshosho`, `fred_wmtsecl1`) | `fred_realtime` | h41 (4) |
| EIA daily and weekly (`fred_dcoilwtico`, `eia_wpsr` + `eia_wpsr_release`) | `fred_realtime`, `weekly_table` | wti_spot (2), eia_weekly (4) |
| USDA (`nass_crop_progress`, `nass_cattle_on_feed`, `nass_hogs_pigs`, `usda_esr`) | `nass_quickstats` (new), `canonical_vintage` | crop_condition, planting_progress, harvest_active, cattle_on_feed, hogs_pigs, usda_exports, usda_flash_sales (7) |
| Bundesbank 10y (`buba_10y`) | `sdmx_csv` (new), declared lag | us_de_10y (1) |
| SNB (`snb_sight`) | `snb_csv` (new), declared lag | snb_sight_deposits (1) |
| Norges Bank (`norges_fx`) | `canonical_vintage` | norges_fx (1) |
| MoF flows (`jp_mof_flows` + `jp_mof_release`) | `wide_table` (new) | jp_mof_flows (1) |
| NBS PMI (`nbs_pmi`) | `canonical_vintage` | nbs_pmi (1) |
| GPR (`gpr_daily`) | `wide_table`, declared lag | gpr_index (1) |
| jobless claims (`fred_icsa`) | `fred_realtime` | jobless_claims (1) |
| batch 3: STLFSI and Baa (`fred_stlfsi4`, `fred_baa10y`), housing (`fred_houst`, `fred_mortgage30us`), Drought Monitor (`usdm_drought`), CME margins (`cme_margins`), ECB/BoE meetings and Eurosystem purchase calendars (`cb_decisions`), refunding and WPSR dates | `fred_realtime`, `wide_table`, `canonical_event` | fred_stress (1), fred_housing (2), drought_monitor (1), cme_margin_changes (1), cb_meeting_dates (1), ecb_purchase_dates (1), ust_refunding_dates (1), eia_wpsr_dates (1) |
| batch 4: ACM term premium (`nyfed_acm`, declared lag), T10YIE, SOFR, IORB, payrolls, Philly, Empire, SLOOS, Fed/ECB/BoJ assets (FRED), USDA AMS cutouts and cash bids (`usda_ams`), EIA storage level, export bans and mine disruptions (`commodity_policy_events`, collection rule draft) | `fred_realtime`, `wide_table`, `canonical_vintage`, `canonical_event` | fred_macro_daily (2), us_surveys (3), cb_balance_sheets (2), acm_term_premium (1), usda_meat_cutout (1), usda_cash_basis (1), eia_gas_storage_level (1), unscheduled_cb_moves (1), export_bans (1), mine_disruptions (1) |
| record sources (`treasury_ops`, `dmo_calendars`, `cb_decisions`, `agency_ratings`, `index_events`, `issuance_events`, `energy_events`, `china_events`, plus the earlier calendars) | `canonical_event` | 26 keys (26) |
| batch 5-6: as-published nowcasts (`cleveland_nowcast`, `atl_gdpnow`, both with a `public_from` guard), real-time Sahm rule (`alfred_unrate` → `vintages.sahm_realtime`), primary dealers (`nyfed_pd`), MoF intervention (`jp_mof_intervention`), SNOTEL (`nrcs_snotel`), IIP (`imf_iip`), SEP dots (`fed_sep`), WASDE vintages (`usda_wasde`), landfalls (`nhc_events`), policy events (`commodity_policy_events`: LNG trains, gold duty, farmgate, OPEC targets, tariffs) | `canonical_vintage`, `fred_realtime`, `wide_table`, `canonical_event` | cleveland_nowcast, gdpnow, h15_curve (2), primary_dealer_positions, jp_intervention, snowpack, nfa_gdp, sahm_realtime, wasde_stocks_revision, hurricane_landfalls, lng_train_starts, india_gold_duty, ci_farmgate, opec_quota_change, tariff_events (1 each unless stated); runner-side: norgate_cumret (5), sep_dots_gap; deferred: tfx_retail_fx (manual, licence), levetf_rebalance (licence) |

Full table, most families first:

| key | families | status | sources |
|---|---|---|---|
| norgate_logpx | 39 | panel | vendor panel feature view: cumulative same-contract log returns as known at each decision (a PIT back-adjustment). A back-adjusted series computed once over the full sample would be look-ahead (marketdata DESIGN 2.4): 03-D18 |
| h10_logfx | 8 | panel | fx_spot domain from fred_h10 |
| calendar_only | 7 | panel | no input beyond the universe's prices |
| norgate_cumret | 5 | derived_runner | panel feature view: derived.basket_beta, downside_beta on ES, mean_turnover, cover_ret (draft definition), streak |
| eia_weekly | 4 | capture | eia_wpsr + eia_wpsr_release |
| h41 | 4 | capture | fred_wresbal fred_swpt fred_wshosho fred_wmtsecl1 |
| fred_macro_daily | 3 | capture | fred_t10yie fred_sofr fred_iorb |
| us_surveys | 3 | capture | fred_payems fred_philly fred_empire fred_sloos |
| cb_balance_sheets | 2 | capture | fred_walcl fred_ecbassetsw fred_jpnassets (BoE, SNB: manual) |
| cot_disagg | 2 | capture | cftc_disagg + cftc_release |
| cpi_yoy | 2 | capture | alfred_cpi (US), cpi_vintages (others) |
| fred_housing | 2 | capture | fred_houst fred_mortgage30us |
| h15_curve | 2 | capture | fred_dgs10 fred_dgs2 fred_dfii10 (slope_10y_2y = DGS10 - DGS2; tips10 = DFII10) |
| wti_spot | 2 | capture | fred_dcoilwtico |
| fomc_2y_change | 2 | derived_public | fred_dgs2 + us_release_calendar |
| fx_risk_betas | 2 | derived_runner | derived.downside_beta (H.10 on ES) and volbeta (definition needed) |
| acm_term_premium | 1 | capture | nyfed_acm |
| bill_supply | 1 | capture | treasury_ops |
| buyback_dates | 1 | capture | treasury_ops |
| cattle_on_feed | 1 | capture | nass_cattle_on_feed |
| cb_meeting_dates | 1 | capture | cb_decisions (meeting) |
| cb_policy_rate | 1 | capture | cb_decisions |
| china_imports | 1 | capture | china_events + cpi-style canonical_vintage values |
| ci_farmgate | 1 | capture | commodity_policy_events (farmgate_price; collection rule v1) |
| cleveland_nowcast | 1 | capture | cleveland_nowcast (as published; public_from guard) |
| cme_margin_changes | 1 | capture | cme_margins |
| cn_cotton_auctions | 1 | capture | china_events |
| cot_tff | 1 | capture | cftc_tff + cftc_release |
| cp_spread | 1 | capture | fred_dcpf3m - fred_dtb3 |
| crop_condition | 1 | capture | nass_crop_progress |
| dm_auction_dates | 1 | capture | dmo_calendars |
| drought_monitor | 1 | capture | usdm_drought |
| ecb_purchase_dates | 1 | capture | cb_decisions (purchase_calendar) |
| eia_gas_report_dates | 1 | capture | eia_storage_release |
| eia_gas_storage_level | 1 | capture | eia_storage + eia_storage_release |
| eia_storage | 1 | capture | eia_storage + eia_storage_release |
| eia_wpsr_dates | 1 | capture | eia_wpsr_release |
| em_auction_dates | 1 | capture | dmo_calendars |
| em_eurobond_dates | 1 | capture | issuance_events |
| equity_index_review_dates | 1 | capture | index_events |
| export_bans | 1 | capture | commodity_policy_events (collection rule v1, 03-D20 defaults) |
| fred_stress | 1 | capture | fred_stlfsi4 fred_baa10y |
| fx_intervention | 1 | capture | cb_decisions |
| gdpnow | 1 | capture | atl_gdpnow (as published from 10 July 2014; the unpublished deep archive is dropped) |
| gpr_index | 1 | capture | gpr_daily |
| gulf_shutins | 1 | capture | energy_events (BSEE reports as events with a share attribute) |
| harvest_active | 1 | capture | nass_crop_progress |
| hogs_pigs | 1 | capture | nass_hogs_pigs |
| hurricane_landfalls | 1 | capture | nhc_events (collection rule v1) |
| index_inclusion_dates | 1 | capture | index_events |
| india_gold_duty | 1 | capture | commodity_policy_events (import_duty_change; collection rule v1) |
| jobless_claims | 1 | capture | fred_icsa |
| jp_intervention | 1 | capture | jp_mof_intervention (daily amounts known from the quarterly release) |
| jp_lifer_plan_dates | 1 | capture | issuance_events |
| jp_mof_flows | 1 | capture | jp_mof_flows + jp_mof_release |
| lng_train_starts | 1 | capture | commodity_policy_events (lng_train_start; collection rule v1) |
| mine_disruptions | 1 | capture | commodity_policy_events (collection rule v1, 03-D20 defaults) |
| nbs_pmi | 1 | capture | nbs_pmi |
| nfa_gdp | 1 | capture | imf_iip (backfill is revised data: reconstructed) |
| norges_fx | 1 | capture | norges_fx |
| opec_dates | 1 | capture | commodity_calendar |
| opec_quota_change | 1 | capture | commodity_policy_events (production_target; collection rule v1) |
| planting_progress | 1 | capture | nass_crop_progress |
| primary_dealer_positions | 1 | capture | nyfed_pd |
| purchase_ops_dates | 1 | capture | cb_decisions |
| rating_actions | 1 | capture | agency_ratings |
| rating_upgrades_ig | 1 | capture | agency_ratings |
| rrr_changes | 1 | capture | cb_decisions |
| snb_sight_deposits | 1 | capture | snb_sight |
| snowpack | 1 | capture | nrcs_snotel |
| spr_sales | 1 | capture | energy_events |
| syndication_dates | 1 | capture | dmo_calendars |
| tariff_events | 1 | capture | commodity_policy_events (tariff; collection rule v1) |
| tips10_yield | 1 | capture | fred_dfii10 |
| unscheduled_cb_moves | 1 | capture | cb_decisions (vintages.unscheduled_moves flags policy_rate events not on the meeting calendar known the day before) |
| us_de_10y | 1 | capture | fred_dgs10 - buba_10y |
| usda_cash_basis | 1 | capture | usda_ams |
| usda_exports | 1 | capture | usda_esr |
| usda_flash_sales | 1 | capture | usda_esr |
| usda_meat_cutout | 1 | capture | usda_ams |
| ust10_yield | 1 | capture | fred_dgs10 |
| ust_announcements | 1 | capture | us_release_calendar |
| ust_auction_dates | 1 | capture | treasury_ops |
| ust_coupon_sizes | 1 | capture | treasury_ops (refunding) |
| ust_fly_h15 | 1 | capture | fred_dgs2 fred_dgs5 fred_dgs10 |
| ust_refunding_dates | 1 | capture | treasury_ops |
| wasde_dates | 1 | capture | commodity_calendar |
| wasde_stocks_revision | 1 | capture | usda_wasde (report minus the previous report, over use) |
| em_real_5y | 1 | derived_public | local 5y yield + cpi_vintages |
| fx_exporter_basket | 1 | derived_public | H.10 spot pairs |
| rate_diff_2y | 1 | derived_public | fred_dgs2 + foreign 2y (Bundesbank-style SDMX per country) |
| sahm_realtime | 1 | derived_public | alfred_unrate -> vintages.vintage_snapshots -> vintages.sahm_realtime, as published each month; FRED's SAHMREALTIME has vintages only from 2019-09-06 and is a cross-check |
| tot_index | 1 | derived_public | public commodity prices and Comtrade weights |
| crack_margin | 1 | derived_runner | CL RB HO |
| crush_margin | 1 | derived_runner | ZS ZM ZL settlements |
| gold_silver_ratio | 1 | derived_runner | GC SI |
| pgm_ratio | 1 | derived_runner | PA PL |
| sep_dots_gap | 1 | derived_runner | fed_sep median dot minus the ZQ-implied rate (runner-side; ZQ in the December additions, 03-D23) |
| ust_ret_since_foreign_close | 1 | derived_runner | TY intraday |
| wheat_corn_ratio | 1 | derived_runner | ZW ZC |
| bcom_weight_change | 1 | licensed_deferred | Bloomberg (target weights) |
| eq_bond_qtd | 1 | licensed_deferred | index levels |
| eq_index_ret | 1 | licensed_deferred | index levels |
| eq_us_vs_world_mtd | 1 | licensed_deferred | index levels: licence unknown |
| ig_issuance | 1 | licensed_deferred | vendors |
| levetf_rebalance | 1 | licensed_deferred | issuer daily holdings of leveraged and inverse commodity ETFs: licence and 2010-2019 history unverified (03-D12); the formula is runner-side |
| mba_refi | 1 | licensed_deferred | MBA history licence unknown |
| sge_premium | 1 | licensed_deferred | SGE and LBMA (03-D12) |
| afp_forwards | 1 | manual_capture | canonical_vintage rows with release dates (agency or publisher files; a thin adapter per source is optional) |
| ars_official | 1 | manual_capture | canonical_vintage rows with release dates (agency or publisher files; a thin adapter per source is optional) |
| cb_gold_holdings | 1 | manual_capture | canonical_vintage rows with release dates (agency or publisher files; a thin adapter per source is optional) |
| certified_stocks | 1 | manual_capture | canonical_vintage rows with release dates (agency or publisher files; a thin adapter per source is optional) |
| china_tsf | 1 | manual_capture | PBoC aggregate financing releases |
| cny_fix_gap | 1 | manual_capture | PBoC parity (CFETS publication) |
| cocoa_arrivals | 1 | manual_capture | canonical_vintage rows with release dates (agency or publisher files; a thin adapter per source is optional) |
| current_account | 1 | manual_capture | canonical_vintage rows with release dates (agency or publisher files; a thin adapter per source is optional) |
| dividend_calendar | 1 | manual_capture | canonical_vintage rows with release dates (agency or publisher files; a thin adapter per source is optional) |
| exchange_stocks | 1 | manual_capture | canonical_vintage rows with release dates (agency or publisher files; a thin adapter per source is optional) |
| ext_debt_service | 1 | manual_capture | canonical_vintage rows with release dates (agency or publisher files; a thin adapter per source is optional) |
| fiscal_balance | 1 | manual_capture | canonical_vintage rows with release dates (agency or publisher files; a thin adapter per source is optional) |
| foreign_bond_holdings | 1 | manual_capture | canonical_vintage rows with release dates (agency or publisher files; a thin adapter per source is optional) |
| foreign_equity_netbuy | 1 | manual_capture | canonical_vintage rows with release dates (agency or publisher files; a thin adapter per source is optional) |
| fx_reserves | 1 | manual_capture | canonical_vintage rows with release dates (agency or publisher files; a thin adapter per source is optional) |
| gold_etf_holdings | 1 | manual_capture | canonical_vintage rows with release dates (agency or publisher files; a thin adapter per source is optional) |
| hdd_anomaly | 1 | manual_capture | canonical_vintage rows with release dates (agency or publisher files; a thin adapter per source is optional) |
| imd_monsoon | 1 | manual_capture | IMD weekly rainfall statements |
| industrial_production | 1 | manual_capture | canonical_vintage rows with release dates (agency or publisher files; a thin adapter per source is optional) |
| loadshedding | 1 | manual_capture | canonical_vintage rows with release dates (agency or publisher files; a thin adapter per source is optional) |
| oni_index | 1 | manual_capture | canonical_vintage rows with release dates (agency or publisher files; a thin adapter per source is optional) |
| pboc_gold | 1 | manual_capture | PBoC monthly reserve template |
| rig_counts | 1 | manual_capture | canonical_vintage rows with release dates (agency or publisher files; a thin adapter per source is optional) |
| south_harvest | 1 | manual_capture | canonical_vintage rows with release dates (agency or publisher files; a thin adapter per source is optional) |
| tfx_retail_fx | 1 | manual_capture | TFX Click 365 open positions by currency (weekly); licence of the history to check before capture (03-D12) |
| tic_official | 1 | manual_capture | canonical_vintage rows with release dates (agency or publisher files; a thin adapter per source is optional) |
| unica_mix | 1 | manual_capture | canonical_vintage rows with release dates (agency or publisher files; a thin adapter per source is optional) |
| us_fiscal | 1 | manual_capture | canonical_vintage rows with release dates (agency or publisher files; a thin adapter per source is optional) |
| us_mint_sales | 1 | manual_capture | canonical_vintage rows with release dates (agency or publisher files; a thin adapter per source is optional) |
| brl_usd | 1 | panel | PTAX (BCB): an adapter like fred_h10 is the next step |
| em_fx_spot | 1 | panel | H.10 spot (fred_h10) where covered; TRY from the CBRT fixing (adapters.cbrt, 02-D14); others need a fixing (see instrument draft) |
| commodity_spread_calendar | 1 | rule_calendar | index methodology business-day windows (rule_calendars) |
| first_notice_dates | 1 | rule_calendar | contract reference data (instrument draft, 03-D2) |
| gold_festival_dates | 1 | rule_calendar | published lunisolar dates as listed calendars |
| lunar_new_year_dates | 1 | rule_calendar | published lunisolar dates as listed calendars |
| mining_tax_dates | 1 | rule_calendar | statute |
| mx_tax_deadlines | 1 | rule_calendar | PR #115's record source (not duplicated here) |
| pension_contribution_dates | 1 | rule_calendar | regulator rules |
| remittance_peak_dates | 1 | rule_calendar | fixed holidays |
| rvp_transition_dates | 1 | rule_calendar | NYMEX RBOB specification rule |
| tourism_season_dates | 1 | rule_calendar | fixed |
| weather_windows | 1 | rule_calendar | fixed agronomic dates |

## 9. Capturing non-daily and calendar sources (`manhattan/ops/vintages.py`)

`manhattan.ops.data` captures only daily sources with a fixed lag, and it refuses any other availability kind.
Batch 1 needs weekly and monthly releases and date lists, so a sibling module now captures them under the same
first-seen rules and into the same private ledger:

| | release-dated series (`capture_vintage`) | events and calendars (`capture_event`) |
|---|---|---|
| raw bytes | `raw/<sha256>.bin` before any use; identical bytes add nothing | same |
| when known | the vintage's release (the row's own release date, or the source's captured release calendar) at the declared local release time, mapped to the calendar's close | the announcement date when given (usable the session after), else when first seen |
| backfill | released before the source's first capture: available on its release day, reconstructed | announced before monitoring: reconstructed |
| late | seen more than `grace_days` after release: available when seen, reconstructed | an event first seen after it happened: reconstructed |
| revisions | `first_seen_only`: counted, never applied (as `ops.data`); `versioned` (FRED real-time vintages): a PIT revision from its own release | a reschedule is a new version, known from when it was seen |
| refusals | a release before its period; a missing release date; a changed source definition; a tampered raw file; a naive retrieval time | an undeclared event type; duplicate ids with different content |

Layouts with adapters:
- `canonical_vintage` (series, period, value, release_date);
- `fred_realtime` (FRED/ALFRED real-time observations);
- `cftc_cot` (CFTC report columns);
- `weekly_table` (EIA-style);
- `canonical_event`.

Declared sources: CFTC TFF and Disaggregated, EIA storage, CPI via ALFRED, plus release and event calendars (CFTC,
EIA, US agencies, auctions, USDA/OPEC/EPA, market calendars). Their agency column names are this module's
declarations and stay `layout_verified: false` until checked against a real file. Nothing fetches. A fetcher per
source, run on the iMac or by an owner-approved capture job, is the next step; every source named here is
public and free except where the table in section 8 says otherwise.

Tests: `tests/test_manhattan_ops_vintages.py` (8). They use synthetic agency-layout fixtures on a throwaway git
ledger.

## 10. Limitations and next steps

- **Reconstructed history.** A Norgate snapshot is all backfill: exploration material with evidential weight 0
  (`PitStore.require_historical_evidence` refuses it). The vendor panel records `reconstructed: true`.
- **One weekday calendar.** Exchange holidays appear as missing sessions (zero returns, gaps checked). Exchange
  calendars per market would remove them (marketdata DESIGN 9.1.6).
- **One domain clock.** Each domain uses its worst-case offset over instruments and rows (conservative for markets
  that close earlier).
- **FX spot and cash bonds** are not HTE domains here: FX and bond exposure come from futures roots (Norgate
  currency and bond futures); an FX series (`VendorPanelSpec.fx`) converts non-base-currency roots in the contract
  stage. A FRED H.10 adapter to the market-data schema remains a follow-up (marketdata DESIGN 9.3).
- **The contract stage is not in the attempt log yet.** Next step: a pass C over a closed run's representatives,
  with the same attempt protocol as passes A and B, results bound to the run; then the vectorised-versus-contract
  comparison per family.
- **The vendor screen is ~2x the synthetic screen's CPU** (roll-aware cost path); fine at 10^6, optimisable.
- **Fixture prices** are SHA-256 noise on a sinusoid; they test plumbing and timing, never returns.

## 11. Tests

`python -m pytest -q tests/test_manhattan_hte_realdata.py` (19 tests, about 40 s): panel identity and tamper
detection; same-contract returns and roll marks; feature shift from the declared delay; preliminary-then-final
receipt times; nothing after `T` changes anything before `T` (arrays and net series); the fence refuses 2020;
a missing roll price stops the build; the guard (fixtures accepted, non-regenerating values refused, switch off
refuses even with an authorization, every authorization field checked, GitHub Actions refused, the switch is
`False` in the source); array costs, roll legs and the scale shift against the reference loops; lag moves positions
and lag 0 is the old convention; a same-close edge disappears under the lag; the runner closes a vendor-fixture run
with contract costs (reconciled, labelled), deterministic across workers and chunks; new identities for lag, capital
and cost model; the contract stage in whole contracts, deterministic, `screening_net`; both roll legs charged.
The existing HTE suites were updated where they encoded same-close as the default (`test_f8_*`, the policy field
list, the alias recomputation).

**S16 acceptance (DEX93).** The delayed-execution adapter of the S16 suite is now bound to HTE's real API
(`execution.evaluate_candidate` and `execution.candidate_identity`, in `tests/acceptance/s16_drivers.py`), and
DEX93-01 to 06 pass for the adapter as well as the oracle: lag 0 reproduces HTE's same-close reference kernel bit for
bit, lag 1 reproduces HTE's (now lagged) run of record within 1e-12, lag and costs are in the executable identity,
results never see the future, the planted effect survives the lag, delayed evaluations are separate looks that
retry only identically. Two assertions whose premise was "HTE's run of record is same-close" now state the
same-close executable explicitly (DEX93-01, DEX93-02), and HARNESS-03 still proves that an unbound adapter fails.
`tests/test_manhattan_execution_realism.py` names the four HTE files allowed to import the adapter.

## 12. Spread columns and declared series (interfaces for chat 02's converter)

### 12.1 Spread columns: M1-M2 and inter-commodity spreads

- **Declaring a spread:** `vendor_panel.DomainSpec(..., spreads=(SpreadSpec(name, legs), ...))`.
  - Each leg is `(instrument id, rank, sign)`: rank 0 is the held front contract, rank 1 the next contract (the
    second, rolled with the front). Sign +1 is the long leg, -1 the short leg.
  - Spread columns follow the domain's roots, and the panel root is the spread's name.
  - In real mode the names come from the instrument draft's `spread` records with `SPR_` dropped, so they are
    chat 02's labels: `CL_M1M2`, `TY_M1M2`, `HO_RB`, `RB_CL` (`reference.norgate_plan`). A spread whose legs are not
    in the run is left out with its reason.
- **Return:** the equal-notional long-short return, long-leg same-contract return minus short-leg same-contract
  return. Both views (feature and mark) are computed this way. A spread rolls when either leg's contract changes,
  and it has no carry signal (0).
- **Cost:** the sum of both legs' contract coefficients (`execution.contract_coefficients`). Each leg is priced at
  its own contract's known level, ADV and volatility; the short leg's are in the market arrays `level2`,
  `known_level2`, `adv2`, `vol_points2` and `held2`. A thin second contract is therefore never priced as the front.
  `InstrumentMeta.legs` records each leg's root, rank, sign, currency, tick and multiplier.
- **Contract stage:** it executes the outright roots of a domain (`contract_stage.settlement_columns`). A
  representative that holds a spread is recorded as `spread_no_contracts`, so its costs stay the screen's
  two-leg costs.
- **Tests:** synthetic vendor-layout data in `tests/test_manhattan_hte_realdata.py`. They check that the short leg
  is the next contract, that the return is front minus second on the same contracts, that both legs are costed,
  and that a full runner run closes. Real mode plans spreads in `tests/test_manhattan_real_screen_script.py`.

### 12.2 Declared series and events: `manhattan.hte.declared`

```
store = ops.vintages.vintages(ledger, sources, events).pit_store()        # or any PitStore
dec = declared.build(panel, store, declared.DeclaredSpec(series=("us_cpi",),
                     events=(("treasury_ops", "auction", "size"),)), events=event_table)
panel = panel.with_declared(dec)        # a new panel: identity["declared"], data hash covers the arrays
panel.declared("us_cpi")                # {"value", "age_days", "period"}: (fence,) arrays
panel.declared("event:treasury_ops:auction:size")   # {"value", "age_days", "rows_since", "rows_to_next"}
```

- **Point in time:**
  - Row t's decision is 17:00 New York on the panel's date t. The `us_fed_fx` close is also 17:00, so a value is
    known at row t when its availability day is on or before date t.
  - Series are read through the sealed, fence-checked PIT `Reader` (exploration dates only), with one `as_of` per
    row, so a later revision never reaches an earlier row.
  - An event is known from its `EventTable` known day. An announcement with no time is usable from the next
    session.
  - `rows_to_next` counts only events already known at the row (a scheduled auction).
- **Templates** read declared arrays through `cache.panel.declared(name)`. A synthetic `FencedPanel` serves
  deterministic declared arrays for any name, and the PIT probe perturbs them after tau like returns and carry. So
  a declared-reading template gets the same look-ahead check at registration as every other template.
- **Which names a key gives:** `ops.source_catalogue.serving(key)` maps a captured key to its PIT series names
  (from `series_map`, or `"<source>:*"` when the names are the file's columns) and its (source, event type) pairs.
  Every one of the 85 captured keys resolves to series or events.
- **End-to-end test:** `tests/test_manhattan_hte_declared.py`. It runs synthetic captures in the ops ledger, then
  vintages and the event table, `declared.build`, `with_declared`, a template that reads a declared series (PIT
  probe passed), and a runner run that reconciles closed.

## 13. Capture plan for manual_capture and not_captured references (master items 9 and 10)

Free automatable sources with point-in-time history, built in order of executables unblocked. All tests use
synthetic files in the layouts checked against the live sources on 21 December 2026
(`tests/test_manhattan_free_adapters.py`). No real values are in the repository, and nothing here needs spending.

**Effect on chat 02's 354 declared references** (`source_catalogue.panel_name`, before → after this change):

| answer | before | after |
|---|---|---|
| series | 117 | 143 |
| derived | 3 | 10 |
| unserved: manual_capture | 91 | 63 |
| unserved: not_captured | 46 | 41 |

The executable counts per key come from master's tally (7.7% of executables blocked by manual_capture alone). I
count references, not executables: a key's executables unblock in proportion to its served references only if they
spread evenly over the entities, which I have not checked.

### 13.1 Built (adapters and derivations)

| key (master's blocked executables) | source and layout | history | point-in-time rule | refs served |
|---|---|---|---|---|
| current_account (11.5k) | OECD MEI Original Release Data and Revisions, SDMX-CSV (`oecd_mei_revisions`, layout `oecd_revisions`): four-quarter CA over four-quarter nominal GDP, per cent | **vintages**: monthly editions from 1999 | each value is known at its edition month's end (`release` = last day of the edition month; editions appear during the month) | 17 of 19 (CO and TH are not in the database; CL starts about 2011) |
| industrial_production (7.7k) | same dataflow, PRVM (ACTIVITY BTE), year on year within one edition | vintages | as above | 8 of 10 (CO, TH missing) |
| hdd_anomaly (3.9k) | NOAA CPC weekly degree-day summaries, `cpc_hdd` + `cpc_cdd` (layout `cpc_degree_days`); derived `sum` of the national week deviations | **as issued**: the weekly archive files are the original issues | the Wednesday after the Saturday week end (lag 4 days) | 1 of 1 |
| oni_index | NOAA CPC `oni.ascii.txt` (`cpc_oni`) | **latest only**: revised up to two months after posting, no archive | conservative: the season's middle month + 150 days (two months after the season ends, plus the revision window); history is reconstructed | 1 of 1 |
| rate_diff_2y | Bank of Canada Valet (`boc_2y`), Riksbank SWEA (`riksbank_2y`), ECB AAA curve 2-year (`ecb_yc_2y`); derived `diff` against H.15 `ust_2y` | market yields, not revised | next day (lag 1) | CA, SE, EU (3 of 19); JP, CH, AU, GB added in section 19 (7 of 19) |
| cb_balance_sheets | Fed share: WALCL (millions) over ALFRED GDP (`alfred_gdp`, billions SAAR), `ratio_asof`. ECB and BoJ: assets over OECD `gdp_4q` (national currency units), minus the Fed share (chained derivation, `requires`) | vintages (ALFRED, OECD editions) | the latest GDP known when the asset value was released | fed, ecb_rel, boj_rel (3 of 6) |

New serving ops in `hte.declared.derive`:
- `sum`: per period, as `diff`. Both inputs must exist, so a week with only one degree-day summary is missing.
  CPC is expected to issue both summaries every week; this is unverified, and the first real capture will show it.
- `ratio_asof`: 100 × scale × a(p) / b, with b the latest value known when a(p) was released.
- **Chaining.** An input may be a name derived earlier in the same call. `panel_name` returns the intermediates
  under `requires`, in order.
- **Fix.** An `event_change` derivation used to rebind the vintage store's name, which broke any later derivation
  in the same call. There is now a regression test.

Owner checks before a real capture:
- The Bank of Canada series names CanDeal as its source, so read the Bank of Canada's terms.
- OECD: stay within 60 requests an hour.

### 13.2 Planned, not built (typed in `panel_name`)

| key | free source found | vintages? | lag rule when built | blocker |
|---|---|---|---|---|
| fx_reserves (3.1k) | IMF International Liquidity (`imf_il_reserves`: IMF.STA,IL `<ISO3>.TRGMV_REVS.USD.M`, total reserves with gold at market value, all 11 from 1999, Taiwan included) | latest only, flagged `latest-only: low-revision (stock)` | month end + 2 months + 1 session (master's L2) | **served** (23 December 2026) |
| rate_diff_2y, other 12 (after section 19) | NZ RBNZ (site refuses automated fetches), NO Norges Bank (no 2-year tenor), KR BOK ECOS, TH BOT, CL BCCh, MX Banxico, CZ CNB ARAD (free key or registration), HU AKK (page moved) | market yields | next day | BR, CO, PL, ZA: no free official daily 2-year source found |
| current_account CO, TH | IMF data API (section 20) | latest only | quarter end + 120 days (CA, GDP, FX) | unserved: `no_pit_source` (master, 23 December 2026; chain kept for a later pass) |
| industrial_production CO, TH | none built (section 20) | - | - | unserved: not in the IMF production indexes; DANE (CO) latest-only xlsx; OIE (TH) refuses automated downloads, BOT needs a key |
| tot_index, h10_logfx partners | UN Comtrade API | latest only | year-t weights usable from 1 July of t+2 | **Ethan:** a free Comtrade key (about 500 calls a day); no spending |
| cb_balance_sheets boe_rel, snb_rel, riks_rel | BoE, SNB and Riksbank balance-sheet files | as issued, per agency | per release | manual capture |

### 13.3 Needs a licence or Ethan's manual work

| key (blocked executables) | why | proposed handling |
|---|---|---|
| rig_counts (5.8k) | Baker Hughes refuses automated fetches (HTTP 403), and its terms were only partly read | **Ethan:** a manual download of the weekly archive workbook, captured as `canonical_vintage` rows; use from the next trading day after Friday 13:00 ET |
| certified_stocks (4.3k) | ICE certified stocks need a login (paid data) | licensed: deferred; the CME warehouse reports are free for CME products only (no adapter yet) |
| us_mint_sales, unica_mix | no machine-readable history found | manual capture |
| gold_etf_holdings | the GLD archive is free, but its terms are unchecked | **Ethan:** read the terms before a capture |
| pboc_gold | via IMF IRFCL (see fx_reserves) | release + 15 days |
| rating_actions, rating_upgrades_ig (34 refs) | **licence check.** Rating agencies restrict redistribution of their rating histories (master, 22 December 2026) | event names are served (`event:agency_ratings:...`, `capture: manual`), but **nothing is captured** until the licence is checked |

## 14. Stages (a)-(c) in the real screen (master item 11)

- **Module.** Chat 01's `manhattan/screen/stages.py` (and its `__init__.py` and tests) is picked up
  **byte-identical** from `claude/m01-sim-recovery` at `6f52767c` (updated to `ee3177d9`, m01-stages/2), with `git checkout 6f52767c -- <files>`. It was
  not cherry-picked and not edited. When chat 01's branch merges, the files are identical and the merge is clean;
  a later change there supersedes this copy.
- **The bridge** (`manhattan/hte/screen_stages.py`) builds one `Executable` per HTE candidate and one `Series` per
  executable from the closed run's own arrays (positions, mark-view returns, vol-scaled gross P&L, cost, known
  dates). It calls `stages.run` once per family and writes every `Terminal` (`stages.to_ledger`) to the run's
  hash-chained attempt log as `screen_terminal`.
  - The pass is bracketed by `screen_stages_started` and `screen_stages_completed`.
  - An interrupted pass is marked `screen_stages_interrupted` and redone, and no record is deleted.
  - A completed pass is reused.
- **What it replaces.** HTE's stage-1 codes are no longer gates in the real screen. `failed` becomes `run_ok =
  False` and `dominated` becomes `dominated = True`, both inputs to stage (a). The contract stage now runs on the
  primary executables that passed, not on every stage-3 representative. HTE's stage 2-4 statistics are still
  computed and are descriptive only.
- **Primary versus robustness** (R2, R3): the primary executable of a variant is its `c1` × `equal` binding under
  the 10% volatility target; `c2` and `unit_risk` bindings are robustness. A variant registered without its
  primary binding has all its bindings retired at stage (a), `no_primary_binding` (stages m01-stages/2, picked up
  byte-identical from `ee3177d9`, blob `ca95f33d`).
- **Script:** `scripts/manhattan_real_screen.py` step `6c_screen_stages` (census, families passed, terminals hash in
  the report).
- **Cost:** about 9 ms per executable in one process (rehearsal, 1,632 executables in 15 s), so about 2.6 hours at
  10^6. One fsynced log record per executable; one family in memory at a time, with the position arrays
  recomputed on read (`LazySeries`).
- **Tests:** `tests/test_manhattan_hte_screen_stages.py` (synthetic run) and chat 01's
  `tests/test_manhattan_screen_stages.py`.

## 15. Chat 02's column definitions served (master item 12; `columns.py` at b4254ee)

| ref | served as | source and point-in-time rule |
|---|---|---|
| `bill_supply` | series | Fiscal Data `auctions_query` (free, no key; `fiscal_auctions`, layout `fiscaldata_auctions`). Per announcement day: bills offered (CMBs included) minus the public-held bills maturing on their issue dates (`est_pub_held_mat_by_type_amt`). Each issue date's maturities count once, on the first announcement that names it, so a 4-week and a 13-week auction settling on the same Thursday do not subtract it twice. Released on the announcement day with a late time, so it is used from the next close: one day conservative, as the announcement times are not checked |
| `ust_coupon_sizes` | **manual_capture** (item 18: chat 02 rejected the proxy below; the refunding statements are prose whose wording changes across 2000-2019 and often gives no size for the monthly tenors, so they are not reliably parsable per tenor). Offered instead: series `ust_refunding_size_change`, the sizes of the new 3y, 10y and 30y refunding auctions announced on the statement day minus the previous refunding's, exact and known on the statement day | was: same file. On each refunding day (the announcement of a new 10-year note auctioned in Feb, May, Aug or Nov): Σ over 2y, 3y, 5y, 7y, 10y, 20y and 30y nominal coupons (TIPS and FRNs excluded) of the latest announced size × the number of the tenor's auctions in the previous three months. **A proxy** for "the sizes planned for the coming quarter": a size change stated only in the refunding statement's text enters at the tenor's next announcement. The exact version needs the statements captured by hand |
| `sahm_realtime` | derived (`sahm_rule` on ALFRED `unrate`) | FRED's rule, computed within each UNRATE vintage, keeping the first value per month (never a revision). FRED's own SAHMREALTIME has vintages only from 2019-09-06, so before that date "as first published" is reproduced from UNRATE's vintages. `alfred_sahm` (first-seen) cross-checks from 2019-09-06 |
| `sep_dots_gap` | runner_derived (rates) | `fed_sep` rows `fed_funds_dot:next_year` (the SEP day, 14:00 ET) and the settlement of ZQ for December of next year. That contract is a new vendor-panel column, `DomainSpec.fixed_months` (`fixed_settle:ZQ_dec_next`, feature view; the script adds it to the rates domain when ZQ is in it). The value applies from the row at which the SEP day's settlement is known, until the next SEP. ZQ is in the re-export (`additions`, ETHAN_NORGATE_REEXPORT) |
| `ust_ret_since_foreign_close[:X]` | runner_derived (rates) | ZN's same-contract feature-view return on every root of the domain. The screen's decision after the US settlement plus lag 1 applies it at each foreign root's next close. JB is not in the Norgate subscription, so its column cannot trade |

## 16. Master items 14-16 (22 December 2026)

**14. volbeta (fx domain).** `derived.volbeta` follows chat 02's `columns.py`:
- `v(t)` is the mean of `|dh_k(t)|` over the G9, NaN unless all nine are present.
- `u(t) = v(t) − mean(v(t−21) .. v(t−1))`, with all 21 present.
- `volbeta_k = cov(dh_k, u) / var(u)` over the last 252 rows, NaN if fewer than 200 pairs.
- `dh` is the feature-view log change of each pair's H.10 fixing, signed as the return to holding the foreign
  currency. A missing fixing is NaN; it is never read as a zero return.
- Served as the panel view `volbeta` for `fx_risk_betas:volbeta:<pair>`.

**15. A minimal equity domain.** `equity` is a vendor-panel domain (`vendor_panel.HTE_DOMAINS`,
`reference.PANEL_DOMAINS`), registered through `data.VENDOR_ONLY_DOMAINS`; the synthetic generator and its hashes
are unchanged, and the PIT probe needs no equity class because templates are domain-agnostic.
- It holds ES only. NQ, RTY and YM are neither in the instrument draft nor in the Norgate export (add them to both
  first).
- It has a feature view, a mark view, rolls and contract costs, like the other futures domains.
- `fx_risk_betas:downbeta:<pair>` is served as the fx view `downbeta`: `derived.fx_downbeta`, the `downside_beta` of
  `dh` on ES returns, using only days when ES fell. ES is delayed by the difference in feature shift when its values
  become known later than the fx domain's.
- `eq_index_ret` (chat 02's substitute) is the equity domain's ES `cum` view.
- Cost: about half a day.

**16. Remaining blockers.**

| blocker | finding | state |
|---|---|---|
| "record calendars" | Every event window resolves to an event name. What remains is recording the event sources, all `canonical_event`. Automatable from free official sources: policy-rate changes from the BIS central bank policy rates dataset (`stats.bis.org` API, CSV, free; checked). It gives **effective** dates, so it suits a known-day rule but not announcement timing, and is usable as a check of the recorded decisions. FOMC dates come from the Fed's historical FOMC pages (free). NHC landfalls come from the NHC advisory archive (as issued). Auctions come from Fiscal Data (built, item 12). Not automatable: agency rating actions (no free history), commodity policy events and EM eurobond pricings (judgement rules, EVENT_COLLECTION_RULES) | **built** (`ops.calendar_adapters`, decided by master 2026-12-22): `fomc_events` (scheduled meetings known from 1 January of their year, unscheduled ones on their day), `nhc_landfalls` (rule v2 below), `bis_policy_rate_changes` with `check_cb_decisions`; they write `canonical_event` CSV for the existing capture path. Sanity-checked on the live 2001, 2008 and 2019 FOMC pages, Barry 2019 (category 1, 13 July, advisory 13A) and BIS Brazil 2019 |
| EM swaps | No free point-in-time daily history of EM swap rates found: vendors (Bloomberg, LSEG, ICE) and CME's historical settlements are paid | typed **licensed** in the instrument draft (`data_access` on the 20 `irs` records) |
| bcom_weight_change | BCOM target weights are announced each year in a public Bloomberg press release (October or November). That is one capture a year, about 8 for 2012-2019. Terms for automated collection of bloomberg.com are unchecked | retyped from licensed to **manual_capture** (one capture a year; not on Ethan's list, decided by master) |
| rig_counts | EIA republishes the Baker Hughes count, free, but only **monthly** (averages of the weekly counts, from 1973; `eia.gov/dnav/ng/ng_enr_drill_s1_m.htm`, reachable from here) and latest-only. Conservative lag: month end + 45 days. Baker Hughes' own site refuses automated fetches (403) | needs chat 02's acceptance of monthly granularity; with it, a small adapter replaces the weekly manual download |

## 17. Chat 02's record calendars and EM swaps (master items 17 and 18, 22 December 2026)

From `docs/manhattan/families/NEEDS_CALENDARS_SWAPS.md` (claude/m02-families @ c8e97ff), in order of executables:
`ops.record_calendars.calendar_name` gives each calendar's typed answer, and `events` generates the rule calendars
(event source `rule_calendars`, known from the rule's publication, so `rows_to_next` works before the anchor).

| calendar | executables (chat 02) | answer | how |
|---|---|---|---|
| `record:remittance_peak_dates` | 4,608 | event:rule_calendars:remittance_peak_dates | rule calendar (ops.record_calendars.events), known from the rule's publication |
| `record:mining_tax_dates` | 4,608 | event:rule_calendars:mining_tax_dates | rule calendar (ops.record_calendars.events), known from the rule's publication |
| `record:equity_index_review_dates` | 4,608 | event:rule_calendars:equity_index_review_dates | rule calendar (ops.record_calendars.events), known from the rule's publication |
| `record:weather_windows` | 4,608 | event:rule_calendars:weather_windows | rule calendar (ops.record_calendars.events), known from the rule's publication |
| `record:ecb_purchase_dates` | 4,608 | manual_capture | Eurosystem APP/PSPP and PEPP periods: a few dated ECB decisions (a short reviewed table) |
| `record:index_inclusion_dates` | 3,456 | manual_capture | index providers' announcements (JPM GBI-EM, FTSE WGBI, Bloomberg): press releases, licence of the history unchecked |
| `record:tourism_season_dates` | 3,456 | event:rule_calendars:tourism_season_dates | rule calendar (ops.record_calendars.events), known from the rule's publication |
| `record:first_notice_dates` | 2,880 | panel `rows_to_notice` / `rows_since_notice` | each contract's first notice day from the contract data the vendor panel already reads (fixed at listing, known in advance); cash-settled roots have none; a spread takes its long leg |
| `record:ust_announcements` | 2,592 | event:us_release_calendar:fomc | us_release_calendar (fomc: built, ops.calendar_adapters.fomc_events; cpi and employment: BLS yearly release schedules, free, adapter not built) |
| `record:cb_meeting_dates` | 2,592 | no_adapter | ECB and Bank of England meeting calendars (free official pages, published in advance); event source cb_decisions type meeting, adapter not built |
| `record:gold_festival_dates` | 1,728 | manual_capture | Akshaya Tritiya, Dhanteras and Lunar New Year: a published lunisolar table (one-time list for 2000-2019) |
| `holiday_eve` | 1,296 | event:rule_calendars:holiday_eve | rule calendar (ops.record_calendars.events), known from the rule's publication |
| `record:eia_wpsr_dates` | 1,296 | no_adapter | EIA Weekly Petroleum Status Report release dates (EIA archive, free) |
| `record:syndication_dates` | 1,200 | manual_capture | euro-area DMO mandate announcements (press releases per agency) |
| `record:rvp_transition_dates` | 960 | event:rule_calendars:rvp_transition_dates | rule calendar (ops.record_calendars.events), known from the rule's publication |
| `record:wasde_dates` | 576 | no_adapter | USDA WASDE release dates (ESMIS archive and yearly schedules, free) |
| `record:opec_dates` | 576 | manual_capture | OPEC and OPEC+ meeting announcements (irregular, press releases) |
| `record:eia_gas_report_dates` | 576 | no_adapter | EIA Weekly Natural Gas Storage Report release dates (EIA archive, free) |

Notes:
- Remittance peaks: the school-year starts are not a fixed rule (Mexico's SEP calendar moves every year), so they
  are left out.
- Mining tax: Peru follows SUNAT's yearly schedule by taxpayer number, so only Chile's 30 April date is generated.
- MSCI reviews: the review dates are served. Which countries had announced weight changes is MSCI's content, so
  the country filter is not served.
- `ust_announcements`: only the FOMC part is served (built today). The CPI and employment dates need BLS's yearly
  schedules (adapter not built).
- Holiday eves: NYSE's rule holidays, plus the unscheduled closures, which count as known from their announcement.
  CME's own holiday calendars are published per year on cmegroup.com without a free history. For CL and HG, CME's
  full closures are the NYSE full-day holidays (Good Friday included), so the NYSE rule stands in for them.
- **EM swaps** (19 hypothesis-universes in chat 02's table) stay **licensed** (`data_access` on the 20 IRS records
  of the instrument draft): no free point-in-time daily swap history exists.
- **ust_coupon_sizes** (item 18) is manual_capture; see section 15. `ust_refunding_size_change` is offered instead.

## 18. The no_adapter calendars built (master item 20, 22 December 2026)

Every calendar key (bare, `record:<name>`, or `<key>:<column>`) resolves through `panel_name` →
`ops.record_calendars.calendar_name`.

| calendar | served as | source and point-in-time rule |
|---|---|---|
| `first_notice_dates` | panel `rows_to_notice` / `rows_since_notice` | the contracts' first notice days (section 17) |
| `ust_announcements` | `event:us_release_calendar:ust_announcement` (attribute `kind`) | `calendar_adapters.ust_announcement_events` combining FOMC (`fomc_events`), CPI and employment (`alfred_release_events`). BLS's schedule pages refuse automated reads (403), so the release dates come from the ALFRED vintages already captured. Each release names the next one's date, so it is known from the previous release; after a disruption (a gap over 38 days: the 2013 shutdown) it is known only on its own day |
| `cb_meeting_dates` (columns `ecb`, `boe`) | `event:cb_decisions:meeting@bank=ecb` / `@bank=boe` | ECB yearly decision lists (`ecb_meetings`); Bank of England MPC pages (`boe_meeting`, `boe_page_urls`: minutes titles before 2015, "Published on" after). Scheduled meetings are known from 1 January (calendars published the year before); the unscheduled decisions (ECB 17 Sep 2001 and 8 Oct 2008, BoE 18 Sep 2001 and 8 Oct 2008) are known on their day |
| `wasde_dates` | `event:commodity_calendar:wasde` | USDA ESMIS release table (`wasde_events`; history from 1980), known from the previous release, with the same disruption rule (January 2019) |
| `eia_wpsr_dates`, `eia_gas_report_dates` | `event:rule_calendars:<name>` | standard Wednesdays and Thursdays only. EIA's holiday-week shifts are irregular and their history cannot be read here (eia.gov answers 403), so weeks containing a US federal holiday are left out rather than guessed |
| `ust_auction_dates`, `ust_refunding_dates`, `buyback_dates` | `event:treasury_ops:auction` / `refunding` / `buyback` | Fiscal Data (`treasury_events`): an auction is known from its announcement; a refunding from the previous statement, which names it; a buyback on its day (announcement dates are not in the dataset) |
| `lunar_new_year_dates` | rule calendar | a published lunisolar table, checked against several sources; known years ahead |
| `mx_tax_deadlines` | rule calendar | statute: monthly payments on the 17th, companies' annual return 31 March, individuals' 30 April, each moved to the next business day (CFF art. 12; Mexican rest days from LFT art. 74, plus the bank holidays) |
| `pension_contribution_dates` | rule calendar | Mexico: bimonthly by the 17th of January, March, May, July, September and November. Chile: AFP contributions within the first 10 days of the month. Colombia (PILA dates by the employer's NIT digit, set by decree): manual |
| `mining_tax_dates` | rule calendar | Chile only. Peru's deadlines are set each December by a SUNAT resolution (a PDF schedule by RUC digit), which is not reliably parsable: manual, as a 20-row table for 2000-2019 |
| `jp_lifer_plan_dates`, `gold_festival_dates` (Hindu festivals), `index_inclusion_dates`, `syndication_dates`, `opec_dates`, `ecb_purchase_dates` | manual_capture | judgement rules or one-time tables (not on Ethan's list) |
| `equity_index_review_dates`, country weights | licensed | MSCI's announcement content; the review dates themselves are served |

## 19. More 2-year yields for rate_diff_2y (master's queue (a), 22 December 2026)

Chat 02's B1-F11 uses `rate_diff_2y:<cc>` for 19 economies: the foreign 2-year government yield minus the US 2-year
(H.15 `ust_2y`, ALFRED), as a point-in-time `diff`. Four more are served, so 7 of 19. Layouts were checked against
the live files on 22 December 2026; the tests use synthetic files in the same layouts.

| cc | source (`ops.vintages`) | layout | history |
|---|---|---|---|
| JP | Ministry of Finance JGB yields, 2Y: `mof_jgb_2y_hist` (jgbcme_all.csv) and `mof_jgb_2y` (jgbcme.csv, the current month) | `mof_jgb_csv` (Shift-JIS footnote) | daily from 1974 |
| CH | SNB data portal, cube `rendeiduebd`, Confederation bonds, 2 years (`CHF:2J`): `snb_2y` | `snb_csv` (now keyed on every D dimension) | weekly from 1988, then daily; the older cubes stopped in July 2025 |
| AU | RBA table F2 daily, `FCMYGBAG2D`: `rba_2y` | `rba_csv` | daily from September 2013 only (see below) |
| GB | Bank of England fitted nominal spot curve, 2 years: `boe_glc_2y` (glcnominalddata.zip for history, latest-yield-curve-data.zip for the month) | `boe_glc_zip` (xlsx, openpyxl) | daily from 1979 |

All four are market yields (`first_seen_only`). JP and GB are used from the next day (`release_lag_days=1`), as for
CA, SE and EU: MoF publishes at 9:30 Tokyo the next business day, and the BoE by noon the next business day.
**After chat 04's look-ahead audit (LOOKAHEAD_AUDIT_03, A1, A2):**
- AU uses a lag of 12 calendar days, at least 8 business days, because RBA F2 is updated weekly (Fridays, for
  yields up to 2 business days earlier).
- CH uses the same lag until the SNB portal's update timing is confirmed. The cube's history was also recomputed in
  2025 (a methodology vintage, a per-day fit).

**Gaps:**
- **AU before September 2013** comes from `xls-hist/f02dhist.xls` (source `rba_2y_hist`, layout `rba_xls`): daily
  from 1995-01-03 to 2013-05-17. **History as revised 2023, not as issued** (the RBA's 2023 changes log), and no
  RBA source confirms its 1995-2013 publication frequency, so a value is known at the end of its month plus 10
  business days, 18:00 New York (master's K3; `vintages.MONTH_END_SESSIONS`). It needs `xlrd`, a pinned optional dependency in
  `requirements-manhattan-data.txt` (approved by master), imported only in that adapter. The RBA has no 2-year value
  from 2013-05-20 to 2013-08-30.
- **GB** is the Bank's fitted curve, not a traded bond's yield. The Bank's database (IADB) has 5, 10 and 20 years
  only.
- **Still unserved (12):** NZ (RBNZ refuses automated downloads), NO (Norges Bank publishes 3, 5 and 10 years and
  bills, no 2-year: a proxy is chat 02's choice), KR, TH, CL, MX, CZ (free API keys or registrations that the
  owner would hold), HU (the AKK page has moved), and BR, CO, PL, ZA (no free official daily 2-year series found).
  The catalogue gives each its reason (`panel_name` → `unserved`, `not_captured`).

Sources used for the checks: mof.go.jp, data.snb.ch, rba.gov.au, bankofengland.co.uk and data.norges-bank.no (read
22 December 2026).

## 20. Current account for CO and TH (master's queue (b), 22 December 2026)

Neither economy is in the OECD revisions database, so there are no vintages. The IMF data API (`api.imf.org`, no key)
has all three inputs. Its responses are latest-only, so history is reconstructed, never as issued.

| series | IMF dataflow and key (SDMX-CSV) | source id |
|---|---|---|
| `ca_usd:<cc>` | `BOP` `{THA,COL}.NETCD_T.CAB.USD.Q`: current account balance, US dollars | `imf_bop_ca` |
| `gdp_xdc:<cc>` | `QNEA` `{THA,COL}.B1GQ.V.NSA.XDC.Q`: nominal GDP, domestic currency | `imf_qnea_gdp` |
| `fx_xdc_usd:<cc>` | `ER` `{THA,COL}.XDC_USD.PA_RT.Q`: domestic currency per US dollar, quarterly average | `imf_er_q` |

`current_account:<cc>` uses the definition the OECD economies use (four-quarter CA over four-quarter GDP, per cent),
as a derivation chain served by `hte.declared.derive`:
`gdp_usd = gdp_xdc / fx` → `ca_4q = sum4q(ca_usd)` and `gdp_usd_4q = sum4q(gdp_usd)` → `100 × ca_4q / gdp_usd_4q`.
`sum4q` is a new derive op: the four quarters as known at the same time, available once the last of them is known.
`ratio` gained an optional `scale`.

**Publication-lag rule (conservative, since the files are latest-only):** every input quarter is used from its
quarter end + 120 days (`release_lag_days=213` from the quarter's first day). The Bank of Thailand and Banco de la
República publish a quarter's balance of payments within about 90 days, and the IMF later. GDP (NESDC, DANE: about
45-60 days) and the exchange rate are earlier, so the current account's lag decides.

**Coverage:** on the live data (22 December 2026) the chain gives TH from 1993-Q4 (GDP starts in 1993) and CO from
2005-Q4 (GDP starts in 2005), to 2026-Q2. A check run printed plausible levels (TH about +1 to +6 per cent, CO about
-2 to -2.5 per cent).

**Latest-only, flagged (chat 04's look-ahead audit A4).** The lag fixes timing, not vintage: the values are today's
(BPM6 restatements, GDP rebasings). Both are now `no_pit_source` (see the end of this file); the chain stays defined for a later pass.
A first-release hypothesis (B2-F53, `U_EMFX_IT10`) should exclude them, or report with and without them.

**Industrial production for CO and TH stays unserved:**
- the IMF production indexes (`PI`) have no CO or TH data;
- CO: DANE's EMMET files are latest-only xlsx (not built). ALFRED `COLPRMNTO01IXOBM` has true vintages, but it is
  manufacturing, not total industry, and ends in February 2024. A proxy is chat 02's choice;
- TH: OIE's MPI site refuses automated downloads, and the BOT API needs a free key that the owner would hold.

IMF terms of use apply (imf.org/external/terms.htm); the owner checks them before a real capture.

## 21. Commodity feature views: limit, inflbeta, downbeta (master's queue (c), 22 December 2026)

Chat 02's refs `norgate_cumret:<view>:<root>` now resolve (`panel_name` → `kind: panel`, domain `commodity`). Each
result names the declared inputs the panel must carry (`declared`). The views are computed in `hte.features`.

| view | refs | definition | inputs |
|---|---|---|---|
| `limit` (B3-F186) | `norgate_cumret:limit:{HE,LE,ZC,ZS,ZW}` | `derived.limit_sign`: +1 where the same-contract settlement change reaches the daily limit in force that row, -1 downward, 0 otherwise; NaN where either is unknown. The point change is `S(t)·r/(1+r)` from the feature-view settlement and same-contract return (the panel's own point change is not stored, and adding it would change every panel hash) | event `cme_price_limits` (`limit_reset`, attributes `root`, `limit_points`; event date = effective day), read as `value`: the latest schedule entry already known and in effect |
| `inflbeta` (B4-F204) | `norgate_cumret:inflbeta:<16 roots>` | `rolling_beta` (252 rows) of root returns on the daily change of the declared `breakeven_10y` (T10YIE, ALFRED), the value known at each row | `breakeven_10y` |
| `downbeta` (B5-F244) | `norgate_cumret:downbeta:<16 roots>` | `fx_downbeta` on the commodity domain: `downside_beta` (252) of root returns on ES returns over ES-down rows, ES delayed by the difference in feature shifts | ES in the vendor panel's equity domain (the December additions, 03-D23) |

**The limit schedule is the gap.** The instrument draft has `daily_limit: null` for all five roots, and the
limits move: CBOT grain limits have been reset twice a year (May, November) from prices since 2014, and the livestock
limits changed by notice. The view therefore reads a dated schedule, `cme_price_limits`, a public canonical_event
source of CME notices. The 2010-2019 schedule is collected in section 23. Where a reset's value is unknown, `limit` is NaN, never 0.

**Calendars, chat 04's look-ahead audit C3.** `boe_meeting`'s "Published on" fallback (pages with no "held on" date)
is accepted only from 2015. Before then the minutes came about two weeks after the decision, so the fallback is
refused rather than dated late.

## 22. Back-fill calendars for chat 02 (master's order, 22 December 2026)

- **`record:cb_meeting_dates:fed`** → `event:cb_decisions:meeting@bank=fed`. `calendar_adapters.fed_meetings` turns
  the FOMC decisions already parsed from the Fed's historical pages (`fomc_events`) into `cb_decisions` meetings with
  `bank=fed`, on the same days and known days: scheduled meetings from 1 January, unscheduled ones on their day. The
  ECB and BoE columns are unchanged.
- **`record:payout_months`** (A7, B1-F07): Korea April, Taiwan July-August.
- **`record:southern_harvest_months`** (A8, B2-F95): Brazil February-April, Argentina April-June.
- Both are rule calendars (`ops.record_calendars.events`): the window's start (the 1st) and end (the month's last day)
  per country, attributes `country` and `edge`, known from the rule. A column names one country
  (`record:payout_months:kr` → `event:rule_calendars:payout_months@country=KR`). The bare name serves both countries.

## 23. The CME daily price-limit schedule, 2010-2019 (master's queue item 3, 22 December 2026)

`calendar_adapters.CME_PRICE_LIMITS` holds 44 entries for ZC, ZS, ZW, HE and LE. Each entry has an effective day, an
announcement day, the initial and expanded limits (cents per bushel, cents per pound), a source and a confidence
tag. `cme_price_limit_events()` turns them into the `cme_price_limits` / `limit_reset` events the `limit` view
reads. The event date is the effective day. An event is known from its announcement, or from its effective day when
no announcement day was found.

- **Grains.**
  - Fixed limits until April 2014: corn 30c, then 40c from 22 August 2011; soybeans 70c; wheat 60c.
  - From May 2014, semi-annual resets (7 % of the average settlement, rounded to 5c, with floors), effective the
    first trading day of May and of November. Values come from CME Special Executive Reports and press quoting
    CME.
- **Livestock.**
  - Lean hogs: 3c, with an expanded 4.5c from 31 August 2015.
  - Live cattle: 3c, with an expanded 4.5c from 19 December 2014 (CME emergency action).
  - No change in 2016-2019 for either.
- **Gaps, not guessed:** the grain resets of 1 November 2016 (SER-7766), 1 May 2017 (SER-7900) and 1 November 2017
  (SER not found). Each is an entry with an empty limit, so `limit` is NaN for ZC, ZS and ZW from 1 November 2016 to
  30 April 2018. A person reading those three SERs in a browser closes it (cmegroup.com refuses automated
  downloads).
- **How the sources were read.** cmegroup.com refused automated fetches. CME documents were read from CFTC-hosted
  filings, from full CME releases, and from search extracts of SER PDFs. For the extracts, the column order was
  checked against the 1.5x expansion rule and against the next SER's "current" column. Rows tagged "by rule" give
  the expanded limit from that rule.
- **Known simplification of the view.** The view compares the change with the initial limit. On the day after a
  limit settlement, when the expanded limit applies, a move between the two limits counts as a limit move.

## 24. Unscheduled central-bank moves: Fed and BoC meeting calendars (chat 04's consistency audit Z2, 22 December 2026)

`vintages.unscheduled_moves` flags a `policy_rate` decision when its date is not among the bank's meetings known the
day before. Two changes stop it flagging every Fed and BoC decision:

- **Fed.** The FOMC calendar captured as `us_release_calendar` / `fomc` (Fed historical pages) is read as the Fed's
  meeting set. `record:cb_meeting_dates:fed` also serves it as `cb_decisions` meetings (`fed_meetings`, section 22).
- **BoC.** `calendar_adapters.BOC_FADS` lists the Bank of Canada's fixed announcement dates from 5 December 2000 to
  2019 (8 a year), each year known from the day its schedule was published. It also lists the two unscheduled cuts
  (17 September 2001, 8 October 2008), known on their day. They come from the Bank's own press-release feed: the HTML
  pages refuse automated fetches, the feed does not. Every target change in 2001-2019 falls on a FAD except those two.
  `boc_meetings()` writes them as `cb_decisions` meetings with `bank=boc`; `record:cb_meeting_dates:boc`.
- **Capture contract.** A `policy_rate` decision carries both `bank` (lower case) and `country`. `cb_policy_rate`
  filters on `country` and `unscheduled_cb_moves` on `bank`. `vintages.decision_bank` lower-cases the bank, or
  fills it from the country (US→fed, CA→boc, GB→boe, EA→ecb, ...).

## 25. FX characteristic refs, Z3 and Z5 (master's item 3, 22 December 2026)

- **`h10_logfx:<characteristic>:<pair>`** (`w52`, `streak`, `skew252`, `skew126`, `seas`, `beta252`, `rvol20`) now
  resolve as the pair's fx-panel `cum` view with a `characteristic` field. Chat 02's `hte_bundles` computes the
  characteristic from that view, so no other data is needed (`source_catalogue.FX_CHARACTERISTICS`). Before, they
  resolved to a root such as `w52:FX_EURUSD`. `partners` stays unserved: it needs Comtrade weights.
- **`h10_logfx:<CCY>`** (CNY, JPY, GBP, ...) is the currency's H.10 pair against the dollar (`FX_USDCNY`,
  `FX_GBPUSD`), with a `currency` field.
- **Z3.** `ust_refunding_sizes` is catalogued as a `capture` of `fiscal_auctions`. It is released on the refunding
  statement day, and it is chat 02's declared substitute for `ust_coupon_sizes`.
- **Z5.** `rba_2y` values dated 20 December to 2 January use a lag of 16 days, in case RBA F2 skips its Christmas
  Friday release; all other dates keep 12 (`vintages.YEAR_END_LAG`, `lag_days`).

## 26. Purchase-operation days, the Fed leg (master's queue (d), 22 December 2026)

`record:purchase_ops_dates` (chat 02's B1-F24) → `event:cb_decisions:purchase_operation@bank=fed`.
`calendar_adapters.fed_purchase_events` reads the New York Fed markets API
(`markets.newyorkfed.org/api/tsy/all/results/summary/search.json`, no key; Treasury operations from 2008). It keeps
every outright Treasury purchase (coupon, TIPS, bill, FRN; direction P) and leaves out sales and agency-debt
purchases. The operations followed tentative schedules published in advance, but the API keeps no publication
dates, so each operation is taken as **known on the previous weekday** (approved by master): never before it was
public. Attributes are `bank`, `operation_type` and the maturity range. The BoJ leg (`record:purchase_ops_dates:boj`)
is not built, because JB is not in the subscription.

## 27. Norway's 2-year yield (chat 04's Z4, master's decision (b) and best-effort (c), 22 December 2026)

- **`rate_diff_2y:NO`** is served from Norges Bank's zero-coupon 2-year yield
  (`data.norges-bank.no/api/data/GOVT_ZEROCOUPON/B.2Y`, SDMX-CSV, no key), source `norges_zc_2y`. The history starts
  on 2015-01-02. Norges Bank publishes each business day after 9:00 Oslo, so it is used from the next day at 18:00
  New York (lag 1). This direct 2-year supersedes 02-D23's interpolation.
- **Before 2015: none.** The API serves the generic 12-month bill and 3-year bond yields only from 2019. Norges Bank's
  generic-yield page has no history download: one attempt on 22 December 2026 found only a JavaScript-rendered table
  and monthly or annual averages. So `rate_diff_2y:NO` starts in 2015, and the interpolation op is not built
  (master's rule).
- `sdmx_csv` now accepts Norges Bank's labelled headers (`TIME_PERIOD:Time Period`).
- 8 of 19 economies are served.


## 28. Coverage of chat 02's needs_definition refs, U8 review, COT sources (master, 22 December 2026)

- **Coverage** (`docs/manhattan/hte/COVERAGE_NEEDS_DEFINITION.md`): 573 of 574 refs served or typed; norgate_cumret
  views follow chat 02's hte_bundles / columns.py; `LABEL_ROOTS` (03-D2). `SPR_KC_M1M2` added to the instrument
  draft for basis momentum on KC.
- **Hurricane landfalls** need no HURDAT2: `calendar_adapters.nhc_landfalls` reads NHC's public advisories as
  issued (dated when the landfall was announced). HURDAT2 is a post-season reanalysis with revised intensities, so
  it would date and grade landfalls with hindsight.
- **COT** (A2): `cftc_disagg` and `cftc_tff` map CFTC contract codes (checked on CFTC's public reporting API,
  weekly from 2006-06-13) to chat 02's names as net position / open interest. CFTC carries no ICE Futures Europe
  Brent, so `ice_cot` reads ICE's free yearly COT files (from 2011) for `cot_disagg:{mm,pm}:B`, declared known 7
  days after the Tuesday (the next Tuesday, 18:00 New York; chat 04's D1). A file with no mapped market is refused
  (D3). No TFF report exists for SEK or NOK futures (not_captured).
- **Ratings:** licence check (section 13.3); nothing captured.
- **em_real_5y:** not_captured (no free official daily EM 5-year yield found).
- **CFTC release timing:** `cftc_disagg` and `cftc_tff` take each week's release from the `cftc_release`
  calendar (normally Friday 15:30 ET, later after federal holidays). A week the calendar does not hold is known 7
  days after the Tuesday at 18:00 New York (`release_lag_days=7`), the same rule as ICE's (D1).
- **Reconstructed start-up days (U8-3, master's rule):** a start-up day is reconstructed when its value's first-seen
  day is after that day's next session on the family calendar (or unknown); the freeze record counts them publicly.
- **DM auction calendars** (`record:dm_auction_dates` -> `event:dmo_calendars:auction`, attribute country):
  `calendar_adapters.finanzagentur_auctions` (Finanzagentur `emissionshistorie_en.xlsx`, auctions only, from Q4 2001:
  known on the later of the previous quarter's last weekday and 7 days before the auction, chat 04's F3 floor, since
  an auction added or moved mid-quarter would otherwise be dated from the quarter's calendar),
  `dmo_auctions` (UK DMO report D2.1A, from April 1998: known on the Tuesday of the preceding week, when the DMO
  announces auction details; this also covers auctions added mid-quarter) and `mof_auctions` (MoF
  `Auction_Results_for_JGBs.xls`, all maturities: known on the previous weekday, since no calendar publication dates
  exist before 2023). Never known on the auction day. Readers use the pinned optional openpyxl and xlrd. Up to 2019
  the files hold 996 German, 720 UK and 1,687 Japanese auctions. Terms: the Finanzagentur permits reproduction with
  the source stated; MoF is under Japan's Public Data License 1.0 (attribution); the DMO's terms page is behind a bot
  check, so **Ethan: read the DMO terms before a capture** (likely the Open Government Licence, unconfirmed).
- **cot_tff sign against the panel** (chat 04's D2): each FX answer carries `sign_vs_panel`, derived from the panel's
  return convention. `vendor_panel`'s fx_spot domain returns the value of one unit of the non-USD currency for every
  pair (it inverts USD-based quotes: `last / px - 1`), and CME's FX futures are long the currency, so the sign is +1
  for all seven currencies, FX_USDJPY, FX_USDCHF and FX_USDCAD included.
- **h10_logfx:partners** (blocker item B, master: BIS instead of Comtrade): source `bis_eer_weights`
  (bis.org/statistics/eer/weightsb.xlsx, free; layout `bis_eer_weights`, openpyxl). Series `eer_weight:<k>:<j>`:
  economy k's broad BIS weight on partner j, renormalised over the full H.10 set the BIS matrix holds
  (`vintages.EER_PARTNERS`: 21 currency areas and the US, the euro area as XM, its members dropped; Sri Lanka and
  Venezuela are not in the matrix; chat 04's H1: dropping China inflated the others), dated at the trade period's first
  year and released on the vintage's publication date (`BIS_EER_PUBLISHED`, upper bounds from dated notices: March
  2006 for the broad indices' launch with 1993-95 to 1999-2001, late 2011 for 2008-10, 20 November 2015 for 2011-13,
  26 January 2023 for 2017-19; undated vintages ride with the next dated one and are never the latest; 2020-22 is not
  used). Before March 2006 the first published set (1999-2001) is served as `eer_weight_first:<k>:<j>`, flagged
  pre-publication (master's rule). The file holds every vintage as revised since: weights as revised, not as issued.
  `panel_name("h10_logfx:partners:<ccy>")` gives view `partners` with its declared weight names.
- **Derived events on the serving path** (chat 04's C3): `vintages.serving_events(ledger)` builds the event table
  and runs every `DERIVED_EVENT_PRODUCERS` entry (`unscheduled_cb_moves` via `with_unscheduled`). The real-screen
  draft `docs/manhattan/ops/drafts/real-screen-serving-events.patch` (unapplied) adds `serving_event_table(ledger)`
  for the real-mode declared build.
- **record:ecb_purchase_dates** (blocker item C): `calendar_adapters.ecb_purchase_events` ->
  `event:cb_decisions:purchase_calendar@bank=ecb`. The table `ECB_PSPP_DECISIONS` holds the seven Governing Council
  decisions of 2015-2019 that set the PSPP horizon and pace, each verified on its ECB page (URL per row, facts only).
  One event per month with net purchases (March 2015 to December 2018, November and December 2019: 48 months, as the
  ECB's monthly net purchase history confirms), dated on the month's first weekday (9 March 2015 for the first),
  known from the first decision whose stated horizon covered the month; under the open-ended restart (12 September
  2019) later months are known on the last weekday of the month before.
- **Item E, sources found, adapters not built:** `tot_index` -> the IMF Commodity Terms of Trade database (monthly
  from 1980, lagged rolling trade weights; latest-only); `industrial_production:CO` -> DANE's monthly survey archive
  (dated releases with workbooks 2006-2018: vintages; 2000-2005 latest-only); `industrial_production:TH` -> OIE's MPI
  via the Bank of Thailand (latest-only, rebased; no early vintages found). Details in the catalogue answers.
- **Item D, fact tables: not built; a decision is needed** (research of 22 December 2026, facts only):
  - *opec_dates:* the only free compilable list is Känzig (2021, AER) appendix B (MPRA 106249): every OPEC
    Conference and ministerial meeting 1983-2017 with the day its decision was announced. When each meeting was
    *called* is in no free table (extraordinary meetings are usually called 3-5 days ahead). opec.org refuses
    automated access (HTTP 402); 2018-2019 rows would come from dated news coverage. Proposal: ordinary Conferences
    known from the previous Conference's communiqué (it sets the next date), extraordinary ones known 3 weekdays
    before; or anchor windows that only start on the meeting day.
  - *index_inclusion_dates (FX part):* no provider archive is free (J.P. Morgan none; Bloomberg 403). Rows would be
    compiled one by one from issuers' and central banks' statements and dated press coverage (verified examples:
    Mexico WGBI 2010, Nigeria GBI-EM 2012 and its 2015 phase-out, China WGBI watch list 2018-09-26, China GBI-EM
    2019-09-04). Malaysia, South Africa and Poland WGBI dates are unconfirmed.
  - *syndication_dates:* mandate (announcement) dates are recoverable only for Ireland (NTMA news archive); Belgium
    (BDA historical PDF, pricing dates, readable from 2014), Germany (5 syndications 2000-2019) and France (AFT page
    403; pricing dates via a mirror) give pricing dates only; Italy, Spain and Portugal need press releases one by
    one. With pricing dates only, the known-at must be the pricing day itself.
- **CFTC shutdown windows** (chat 04's F1): the fallback lag is refused for report periods whose release a federal
  shutdown delayed (`vintages.NO_FALLBACK_WINDOWS`: 25 December 2018 - 26 February 2019, from CFTC's catch-up plan of
  29 January 2019, two reports a week from 1 February; 1 October - 5 November 2013, conservative); such a week needs
  its actual date in `cftc_release`.
- **Structural reasons** (master's 02-D26/02-D27): `cot_tff:SEK`/`NOK` are `not_published`;
  `industrial_production:TH` is `no_pit_source` (published, but no vintage-safe history; proxy rejected).
- **tot_index** (item E, built): source `imf_ctot` (IMF Commodity Terms of Trade, `api.imf.org` SDMX-CSV, free with
  attribution): `<ISO3>.CEMPI_CTOTNX_TT.R_RW_IX.M`, the net-export commodity terms of trade with rolling lagged 3-year
  trade weights, monthly, complete 2000-2019 for AU, BR, CA, CL, NO, NZ, ZA. Known one month after the reference
  month's end + 5 business days (`MONTH_END_SESSIONS["imf_ctot"] = (1, 5)`). Answers carry
  `vintage = "latest-only: price-based, low-revision"` (`SERIES_VINTAGE_FLAGS`).
- **record:gold_festival_dates** (B1-F39, chat 02's spec): rule calendar `gold_festival_dates`, one pooled event set
  with attribute festival (lunar_new_year, akshaya_tritiya, dhanteras), 1990-2026, each known from 1 January of the
  year before. Akshaya Tritiya and Dhanteras come from `docs/manhattan/hte/reference/gold_festivals.csv` (one
  source URL per row; 42 of 74 rows confirmed by a second source; three disagreements resolved to the observance day
  reported in dated news: Akshaya Tritiya 2013, Dhanteras 2015 and 2016; Akshaya Tritiya 2005 noted unresolved).
  Drik Panchang and timeanddate refuse automated access, so they were not used.
- **Item D decisions applied:** syndications (B2-F75) stay blocked: its mechanism is the window between mandate and
  pricing, and mandate dates exist only for Ireland. Index inclusions (B1-F06) stay blocked: no free provider archive,
  so a complete 2003-2019 table cannot be shown from issuer statements.
- **record:opec_dates** (item D, built): `calendar_adapters.opec_events` -> `event:commodity_calendar:opec_meeting`,
  80 meetings 2000-2019 (41 ordinary, 24 extraordinary, 3 consultative, 7 OPEC/non-OPEC ministerial) from
  `docs/manhattan/hte/reference/opec_meetings.csv` (one URL per row; Kanzig 2021 appendix B for 2000-2017 event
  days; dated news for the scheduling and 2018-2019; opec.org refuses automated access). Known-at (master): an
  ordinary Conference from the verified earlier communique that set its date (22 meetings), a verified move from its
  announcement (3), every other meeting one weekday before (55, including 16 ordinary ones whose scheduling could not
  be verified).
- **Peru in record:mining_tax_dates** (B2-F56): country=PE events from SUNAT's annual-return calendars (filing years
  1999-2020, `docs/manhattan/hte/reference/sunat_annual_return.csv`, one URL per row): the latest due date by RUC
  digit, known from the resolution's gazette publication; for filing years 2010, 2012 and 2017 the gazette date was
  not found and a documented upper bound is used (filing opening; El Peruano coverage; the amending resolution).
  Calendars changed after publication (2005, 2018, 2020) did not move the latest due date for large taxpayers.
- **industrial_production:CO** (item E, built): source `dane_emm` (canonical_vintage, versioned) fed by
  `manhattan/ops/dane_emm.py`: each DANE monthly survey release's annex workbook (MMM 2006-2014, EMM 2015-2018,
  EMMET 2019; 168 releases in `docs/manhattan/hte/reference/dane_emm_releases.csv`, release dates read from the
  dated bulletins, 163 verified) gives the real production index of total industry, turned into the year-on-year
  change within that release (so the 2001, 2014 and 2018 rebasings never enter), released on its release day,
  served from January 2006. DANE's Año column drifts in some 2008 files, so dates run on from the first row and are
  checked against Mes. Two misprinted release dates (February 2007, January 2008) fall before the previous month's
  release and are replaced by the reference month's start + 88 days (the longest gap observed). Six releases hold
  variation tables only and five 2006 annexes are PDFs: those months enter through the next workbook release.
  The sealed runner captures the workbooks; nothing is committed.
- **Partners without a panel root:** DKK (pegged to the euro) and HKD (pegged to the dollar) are in the weights but
  not in the fx_spot panel; `panel_name` lists them (`partners_without_panel_root`), so chat 02 reads their H.10
  series (DEXDNUS, DEXHKUS) or states how it treats them.
- **ECB pace** (chat 04's H2): each purchase month carries the pace of the latest covering decision announced before
  it (`pace_decision`), while its known-at stays the first decision that covered it.
- **current_account:CO** -> `no_pit_source` (master's rule, 23 December 2026): Banco de la Republica's
  balance-of-payments releases are archived for 2001-2005 (dated press releases, cumulative before 2004) and
  2014-2019 (quarterly reports `ibp_<q>_<yyyy>.pdf`); 2006-2013 was not found, and banrep.gov.co sends scripted
  requests to a bot challenge, so a complete vintage capture is not possible. BPM5 before June 2014, BPM6 after.
- **current_account:TH** -> served as Bank of Thailand first-release vintages from 2006 (`bot_ca`,
  `manhattan/ops/bot_ca.py`; master's L1, 23 December 2026, after chat 04's review of the first guard).
  - Source: the quarter-end monthly report tables (`macro-<Buddhist year>-<MM>-table_m.pdf`, June 2006 to December
    2019; the March 2006 table is missing). Release dates: the printed date, never earlier than the last weekday of
    the following month (June 2006's printed 24 July is not trusted), + 7 days where none is printed
    (`reference/bot_monthly_releases.csv`).
  - Guard: (a) exports - imports = trade balance in every release; (b) release-to-release steps at most 1,069m a
    month (none larger, so nothing flagged); (c) the December 2019 release against BOT's current series (the IMF
    BOP API carries BOT's own data): Q3 -572m and Q4 -394m a month, within 1,069m.
  - The first guard, first release against today's values, failed on accumulated benchmark revisions (7 per cent of
    quarters). Master and chat 04 judged that the wrong test.
  - Each release gives every quarter it covers fully, summed from its months, in dollars. A later release that covers
    the quarter again adds a version.
  - The GDP denominator (IMF QNEA in baht over IMF's quarterly average rate) is latest-only. It is flagged
    `latest-only denominator: low-revision (GDP)` and lagged quarter end + 120 days.
- **rate_diff_2y:NZ**: no free automated route (every mirror carries 10-year or 90-day rates only; RBNZ and NZDM
  refuse scripted access). Ethan-actionable: a manual download of RBNZ table B2 `hb2-daily.xlsx` (BLOCKER_LEDGER).
