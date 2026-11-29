# N3 — Manhattan Genesis specifications

Handoff from strategy-author session **N3** (2026-11-29) to the coordinator, for engineering validation, and then to
Ethan, for approvals and the freeze. Everything here is a **draft**. Nothing was frozen, registered, dispatched or run
on market data.

Branch: `claude/manhattan-genesis-n3-1xkz4i`. Base: `main` at `8d5b1d857d1ce7fff59d4b486b40e132b1efe9ea`.

## 0. The input did not arrive

The G01–G12 draft that was to be pasted into N3 was not in the message. I searched the repository, its branches and
the owner's other sessions, and found no copy. As a result:

- **G02** is authored here in full: mechanism, sign, orientation, timing and grid were the author's to resolve. Its
  exposure record says the original draft's record has not been seen and must be appended verbatim.
- **G03** is specified as far as it can be without the draft: the adapter, input schema, trigger rule, tests and
  skeleton. The four hypothesis parameters that only the draft can supply are listed in G03 spec section 6.
- **G01 and G04–G12** cannot be preserved, because their hypotheses are not here. The gap analysis instead uses the
  repository's only record of the Genesis hypotheses (F01–F10 in `genesis_data_readiness.json`), unchanged, and
  leaves the F-to-G crosswalk blank. Inferring it would be guessing.

## 1. Deliverables

| File | What it is |
|---|---|
| [G02/G02.reply.draft.json](G02/G02.reply.draft.json) | G02 in `manhattan.generate.parse_reply` format (channel `adaptive`): 1 family, 1 hypothesis, grid `end_day` ∈ {4, 7, 10}. The two owner fields are `null` |
| [G02/G02_OWNER_PACKET.md](G02/G02_OWNER_PACKET.md) | Decisions needed to freeze, to record and to evaluate, with consequences |
| [G02/validation_report.json](G02/validation_report.json) | Output of `python scripts/manhattan_genesis_check.py --write` |
| [G03/G03_EVENT_ADAPTER_SPEC.md](G03/G03_EVENT_ADAPTER_SPEC.md) | Meeting-calendar adapter interface: inputs, timestamps, revisions, reschedules, unscheduled meetings, time zones, the known-as-of rule, and what has to be built |
| [G03/meeting_calendar.schema.json](G03/meeting_calendar.schema.json) | JSON Schema of the adapter's input rows |
| [G03/G03.reply.skeleton.json](G03/G03.reply.skeleton.json) | G03 record skeleton (not valid until the draft's parameters arrive) |
| [FAMILIES_GAP_ANALYSIS.md](FAMILIES_GAP_ANALYSIS.md) | F01–F10 (G01, G04–G12 unmapped): fillable fields, missing data contracts, compiler support, owner decisions, overlaps, counts |
| `scripts/manhattan_genesis_check.py` | The G02 checks, using the repository's own code; synthetic fixtures only |
| `scripts/manhattan_genesis_g03_reference.py` | Executable reference of the G03 trigger rule |
| `tests/test_manhattan_genesis_drafts.py`, `tests/test_manhattan_genesis_g03_reference.py` | 7 + 12 tests pinning the above |

SHA-256 of the record files as committed:
- `G02.reply.draft.json`: `a6e55407eb1f0df63299ff1db56283974380325fb3ebe85ef5039b41530a8aa1`
- `meeting_calendar.schema.json`: `5dfb036b11086c6f03538c9cd695f27d10d0aa1f551ad865175436f933697b74`
- `G03.reply.skeleton.json`: `b3da7700ea72a32134dae8a1826b3c9b350cdeb32f992f72c530e2bf354baee3`

## 2. G02 in one paragraph

G02 is the month-boundary dollar liquidity cycle. Month-end dollar demand around the benchmark fixes reverses in the
first business days of the new month, as dealers unwind and new-month allocations are deployed.

- **Sign:** `+`, long BRL, MXN and ZAR against USD in equal weight.
- **Quote orientation:** H.10 quotes local currency per USD. The engine uses 1/rate, the USD value of one unit, so a
  positive weight is long the local currency.
- **Decision:** at the 17:00 New York close of each H.10 date. The signal reads only the date's day of month.
- **Fill:** at the next H.10 noon rate. The lag is fixed by the compiler; `timing.execution_lag` affects only
  registration eligibility.
- **Exposure:** from the noon rate of the H.10 date after the first in-window decision, to two H.10 dates after the
  last. The first exposure is therefore never before the second H.10 date of the month.
- **Window and grid:** anchored at day 1 with `end_day` ≤ 10, so months shorter than 31 days are identical by
  construction. `end_day` 4 is the shortest window with a decision in every month (1990–2060: `end_day` 3 leaves 20
  months empty). 7 is about one business week. 10 is the outer edge of the mechanism.
- **Holding:** at most 8 intervals (`holding_periods: 8`).

The overnight turn itself would need a business-day calendar kind that can wrap across the month boundary. That is
recorded as a compiler request below, not as an extra hypothesis.

**IDs.** The family's current ID is `AF-beee37fc7f9b258c`. It changes when the original exposure record is appended.
The real hypothesis, variant and executable IDs do not exist until A1 and A2 are set. The fixture IDs in
`validation_report.json` are labelled FIXTURE ONLY and are not proposals.

## 3. Validation evidence (what actually ran)

Environment: Python 3.13.18, repository requirements, offline and synthetic only.

| Check | Command | Result |
|---|---|---|
| Proposed G02 record against the schema | `manhattan.spec.validate_family` / `validate_hypothesis` (inside the check script) | Family **valid**. Hypothesis **invalid only on** `primary_binding.cost_model_id` and `sizing_id` (owner fields left null on purpose); timing valid |
| Source contracts | equal to `manhattan.ops.data.SOURCES[...].publication_contract()` | **match** for all three FRED H.10 sources |
| Parse as adaptive | `manhattan.generate.parse_reply(..., "adaptive")` | parses; `channel: adaptive` kept on family and hypothesis |
| Compile against the existing `U_FX_H10` binding | `compiler.check_hypothesis`, `iter_batch`, for **every** registered cost model × sizing (8 fixture combinations) | 0 problems; 3 executables each; warm-up 30 days (EW) or 156 (VT10) |
| Mechanical critic | `critic_rules.review` | no block, no warning, 3 raw variants (budget 16) |
| Outcome-key refusal | `critic.review_input` | passes (no outcome key in any spec) |
| Freeze assembly (in memory only) | `freeze.prepare(channel="adaptive")` | manifest channel `adaptive`; counts 1 family, 1 hypothesis, 3 variants; 8 spec hashes |
| Timing on synthetic prices | engine run on flat synthetic prices, 2019 `us_fed_fx` sessions, one +1 % step | the decision on 07-01 holds (07-02, 07-03] and books the step at 1/3 weight; a decision in all 12 months for each variant; at most 4, 5 and 8 held intervals in a month for `end_day` 4, 7 and 10 |
| Calendar arithmetic 1990–2060 | `us_fed_fx` rule calendar | sessions in window: `end_day` 4 gives 1–4, 7 gives 4–5, 10 gives 5–8; no month without a decision |
| G03 trigger rule | `pytest tests/test_manhattan_genesis_g03_reference.py` | 12 passed: anchors before and after noon, known-as-of at 16:59 and 18:00, reschedule before and after a trigger, cancellation, unscheduled meeting (offset 1 refused for a morning announcement, offset 2 allowed), DST, Veterans Day, conservative rows reconstructed, schema conformance, end to end through the compiler's `event` kind |
| G02 tests | `pytest tests/test_manhattan_genesis_drafts.py` | 7 passed |
| Readiness inventory (unchanged) | `python -m manhattan.ops.readiness docs/manhattan/ops/genesis_data_readiness.json` | valid; 10 families, 20 datasets unverified, `research_execution_authorized: false` |
| Full test suite | `python -m pytest -q -x`, then the 23 files after the stop | 4,173 passed and 165 skipped. 1 error, which is **pre-existing and environmental**: `tests/test_q019_explorer_data_loader.py::test_q019_collect_refuses_late_dated_oversized_or_binary_tables[big.csv-...]` raises `OSError: [Errno 7] Argument list too long: 'git'`, and fails identically on unmodified `origin/main` `8d5b1d8` in this container. The huge parametrised test id probably exceeds the per-string limit through `PYTEST_CURRENT_TEST` when the test spawns `git`. N3 touches no file it uses |

**What does not compile today, and is deferred:**
- G03: no universe has an events mapping, and release-dates sources cannot be captured.
- F01–F10: see the gap analysis.

**Checks the coordinator must run:**

```bash
python scripts/manhattan_genesis_check.py
python -m pytest -q tests/test_manhattan_genesis_drafts.py tests/test_manhattan_genesis_g03_reference.py
```

After Ethan sets A1 and A2, write the values into the draft and rerun. Then build the batch with
`manhattan.freeze.prepare(..., channel="adaptive")`, **not** `python -m manhattan.ops.freeze_pr`, until finding E1 is
fixed.

## 4. Engineering findings (for the coordinator; none changed by N3)

| # | Finding | Where | Effect |
|---|---|---|---|
| E1 | `freeze_pr` hard-codes `parse_reply(..., "blind")` and `F.prepare(channel="blind")` | `manhattan/ops/freeze_pr.py` | Drops the family's `channel` and labels an adaptive batch blind. The runner then copies that label into every registration and attempt |
| E2 | `timing.execution_lag` is not passed to the engine; `Executable.strategy(lag=1)` is fixed | `ops/compiler.py`, `ops/runner.py`, `access.py` | The fill lag is always one step on the price calendar. The timing field affects only eligibility |
| E3 | H.10 is published weekly (Mondays 16:15 New York, per the Fed's H.10 pages), but the registered contract says lag 1 day plus grace 10, and the calendar models next-session 16:15 | `ops/data.py`, `ops/timing.py` | Conservative for eligibility. First-seen capture records the truth. The contract text should state weekly publication |
| E4 | `VT10` measures volatility including flat days, so an intermittent strategy is scaled towards `max_scale` 4 | `engine/backtest.py` | A sizing consequence for calendar and event families (G02 packet A2) |
| E5 | One cost rate per executable; there is no per-instrument cost model | `ops/compiler.py` | BRL, MXN and ZAR all get one rate (G02 packet A1) |
| E6 | `Source.publication_contract()` always emits `publication_lag_days`, so a `release_dates` source fails `validate_source`. `validate_capture_source` also allows only `daily_lag` | `ops/data.py` | No event calendar or monthly vintage source can be captured (G03, F01, F03, F05, F06, F08, F10) |
| E7 | The `event` kind divides by the number of instruments, and its entry offset is not a parameter | `ops/compiler.py` | Single-currency events trade at 1/3; varying the offset needs one universe per offset or a new kind |
| E8 | The `calendar` kind uses day of month, calendar days and no wrap | `ops/compiler.py` | Business-day-relative windows and month-boundary windows cannot be expressed. Request: a `calendar_bd` kind with offsets relative to month end, on the universe calendar |
| E9 | Grid variants of an adaptive family are built in blind-variant form (`spec.variant` holds only the hypothesis hash and the point) | `manhattan/spec.py` | The channel reaches variants and executables only through the hypothesis hash. That is why N3 also put `channel` in the hypothesis |
| E10 | The readiness inventory validates exactly ten F-ids | `ops/readiness.py` | Twelve G families need a schema version |
| E11 | `trials.csv` uses `G01`–`G22` as group ids | `trials.csv` | A collision with the Genesis labels; the records use `MANHATTAN-GENESIS-Gnn` |
| E12 | FX is in no track | `manhattan/tracks.py` | `tally()` would refuse G02 (G02 packet C4) |

## 5. Shortest owner decision list to start G02 (details in the packet)

1. **Cost model** (`cost_model_id`): no default exists. Author's recommendation: `C10BP`.
2. **Sizing** (`sizing_id`): no default exists. Author's recommendation: `EW`.
3. **Protocol file** recorded in the manifest: v3.0.0 or the unadopted v3.1.0.
4. **Spot-only outcome**: accept, or require carry, which blocks G02 until a new universe is built.
5. **Freeze G02 now as its own adaptive batch**, and whether the mechanical critic alone is enough.
6. **Approve the `freeze_pr` channel fix (E1)**, or freeze through `freeze.prepare(channel="adaptive")`.
7. **Operations**: ledger and runner setup with the first dispatch from main (ETHAN_OPS_ACTIONS 1–4 and 9), and an
   OpenTimestamps witness of the manifest.

Kept undecided: NT-8/D-1 (no counting unit, split or merge rule, denominator or error budget is proposed anywhere),
core factors, reserve, claims.

## 6. Provenance: contract versions consulted

All files were read at commit `8d5b1d8`. Git blob ids (first 12 hex):

| File | Blob |
|---|---|
| `manhattan/spec.py` | `f21beea38f11` |
| `manhattan/availability.py` | `a15e4809355e` |
| `manhattan/ops/compiler.py` | `8fbafd6921c2` |
| `manhattan/ops/data.py` | `17dde1dbcf93` |
| `manhattan/ops/timing.py` | `f264734cd38f` |
| `manhattan/ops/forward.py` | `4f08603a19d1` |
| `manhattan/ops/freeze_pr.py` | `46fd2df50a8e` |
| `manhattan/ops/critic_rules.py` | `34030b87ab8d` |
| `manhattan/ops/justify.py` | `f2ec2129d141` |
| `manhattan/ops/runner.py` | `b70d59ec6da5` |
| `manhattan/ops/promotion.py` | `d7aa2226e50f` |
| `manhattan/freeze.py` | `2a7b9d4b5c11` |
| `manhattan/generate/__init__.py` | `735b6213af16` |
| `manhattan/critic.py` | `74cfff8ffc5f` |
| `manhattan/ledger.py` | `37c470026763` |
| `manhattan/engine/backtest.py` | `d202f6c2ac65` |
| `manhattan/engine/events.py` | `a1d2b6dc1c1e` |
| `manhattan/engine/accounting.py` | `5a94e7b460f7` |
| `manhattan/evidence.py` | `65cef78b6b9a` |
| `manhattan/roles.py` | `269f19afc064` |
| `manhattan/tracks.py` | `8bd6c90bca4c` |
| `config/manhattan.yaml` | `ea5e7a87fa49` |
| `docs/manhattan/PROTOCOL_v3.1.md` (sha256 `c4ce79d2…`) | `10e30363ff31` |
| `docs/manhattan/PROTOCOL_v3.md` (sha256 `4fbb5c72…`) | `cb738438d517` |
| `docs/manhattan/FORWARD_RECORDING_CAMPAIGN.md` | `b7f2e36286ac` |
| `docs/manhattan/CORE_FACTORS_PROPOSAL.md` | `d8788b5591d0` |
| `docs/manhattan/ops/genesis_data_readiness.json` | `c1e97bbe15de` |
| `docs/manhattan/ops/EVIDENCE_CLASSIFICATION.md` | `6ad139ed2e93` |
| `docs/manhattan/ops/ETHAN_OPS_ACTIONS.md` | `00d03a6470e9` |
| `results/cost_audit/cost_estimates.csv` | `39910cd5bb78` |
| `em_macro/events.py` | `740f994b8d04` |
| `data/events/rate_decisions.csv` (header and row counts only) | `7541c1bd0e02` |

Public documentation, fetched 2026-11-29 with no values loaded:
- `federalreserve.gov/releases/h10/about.htm`: noon buying rates in New York, certified by the FRBNY for customs
  purposes; country data updated weekly on Mondays at 4:15 p.m.; past releases not revised.
- `federalreserve.gov/releases/h10/current/`: "H.10 Weekly"; "ND = No data for this date". The page carries rate
  values; the fetch tool returned none of them.

**Exposure.** N3 is adaptive. It loaded no prices, returns or backtests. It did see some prior outcome statements in
the repository, namely the README's rate-decision event-study findings and the T02 in-sample statistics. Both are
recorded in the exposure records, and the README findings matter for any G03 review.

## 7. Queue note (for the night shift; `docs/queue.md` not edited)

Found, for the queue if wanted:
- E1, the `freeze_pr` channel argument;
- E6, a capture adapter for `release_dates` sources;
- E8, a `calendar_bd` compiler kind;
- E10, a readiness inventory schema for twelve families.
