# The million: what it is, and how it is counted

Chat 02 (Families), 21 December 2026. Draft for review. Nothing here is frozen, pre-registered, registered or run.
No outcome was seen: no backtest was run, no `results/` performance file or exploration result was read, and nothing
was ranked by a return statistic. Synthetic fixtures were used only to test code.

Code: `manhattan/families/` (catalogue, census, signal kinds). Batch 1: `manhattan/families/batch_01.yaml`, cards in
[BATCH_01.md](BATCH_01.md), counts in [BATCH_01_CENSUS.md](BATCH_01_CENSUS.md) (both generated; a test fails if they
are stale). Open decisions: [README.md](README.md).

## 1. Definition

**The million is a compute target of one million unique executables.** It is not a count of tests, hypotheses or
discoveries. Evidence is counted per family (screening, forward e-process) and per variant inside a family (SPA,
Romano-Wolf), exactly as the protocol says: [PROTOCOL_v3.1](../PROTOCOL_v3.1.md) today, v4.0 on adoption. Nothing in this document changes a level, a
denominator or a correction.

| level | identity | what it is | role in evidence |
|---|---|---|---|
| mechanism class | `mechanism_class` (6 values) | the economic channel: flow, structural, risk premium, informational, behavioural, other | none (descriptive; the hierarchical model's retention is per class) |
| family | `AF-` | one mechanism, one predicted sign, one named counterparty | **the unit of screening and of forward support** |
| scientific class | smallest `AF-` of the class | families merged when they trade the same economics, or are exact mirror images (S13 section 2) | the unit a procedure should be shown (S13 E4) |
| hypothesis | `AH-` | the family in one domain and universe, with its declared grid | the family portfolio averages its hypotheses |
| variant | `AV-` | one grid point (`channel: adaptive` for everything chat 02 writes) | the SPA test's `m` |
| primary executable | `XB-`, the hypothesis's `primary_binding` | the variant bound to its declared universe, cost model and sizing | the family portfolio's input |
| executable | `XB-` = hash of {variant, universe, cost model, sizing} | every binding of every variant | **compute only**: cost stress, sizing, liquid-core universe |
| executable at a code version | `AX-` (`manhattan.spec.executable`) | an `XB-` plus a code version | attempts and reruns; a new code version is a repeated look of the same `XB-` (S13 section 3) |

"Unique executables" counts distinct `XB-` identities. `XB-` leaves the code version out on purpose (S13 section 3):
otherwise every bug fix would mint a new million.

## 2. The versioned mapping

- **Source**: `manhattan/families/batch_NN.yaml`, human-authored. Families, hypotheses, grids, universes, data
  contracts.
- **Mapping**: `manhattan/families/batch_NN.mapping.json`, generated. For every catalogue key (`B1-F01`): the family
  ID and full hash, and for every hypothesis its ID, variant count, bindings per variant, executable count and the
  SHA-256 of its sorted `XB-` list. It carries `mapping_version` (`m02-map/1`) and the catalogue's SHA-256.
- **Stability**: IDs are content hashes (`manhattan.spec`). Reordering families, re-indenting the YAML or editing a
  comment changes no ID (tested). Editing identity prose (mechanism, counterparty, sign, kill condition, tail
  exposure, title, why it persists) makes a new family, and all its children follow (tested). The committed mapping
  must equal what the catalogue produces (tested), so no ID changes silently.
- **Versions**: a change to how specs are built (not to a catalogue) is a new `MAPPING_VERSION`. Old mappings stay
  committed and verifiable; nothing is renumbered.
- **Accounting states.** The census counts what is *registered*. The states submitted, duplicate, rejected,
  completed, failed and retried belong to the attempt ledger (PR #86, HTE's log) and are not invented here. The
  census reports the two duplicate kinds it can know without data: identity duplicates (one `XB-` twice) and
  economic duplicates (two families that would trade the same thing), plus mirror pairs.

## 3. Census: where a million comes from

Batch 1 is counted. The rest is a plan (`manhattan/families/campaign_plan.yaml`, `m02-plan/1`).

| | families | hypotheses | variants = primary executables | executables |
|---|---|---|---|---|
| batch 1 (counted) | 50 | 74 | 1,962 | 18,882 |
| batch 2 (counted, coarse / dense grids, 02-D1 open) | 70 | 79 | 1,863 / 5,005 | 13,344 / 34,812 |
| batch 3 (counted, coarse / dense) | 79 | 100 | 2,319 / 7,250 | 15,030 / 45,972 |
| batch 4 (counted, coarse / dense) | 34 | 36 | 864 / 1,926 | 7,920 / 17,280 |
| batch 5 (counted; executables under the campaign bindings) | 16 | 17 | 382 / 723 | 23,904 / 44,496 |
| batches 1 to 5, dense, campaign bindings `m02-bind/1` | 249 | 306 | 16,866 | 980,064 |
| batch 6 (counted; campaign bindings) | 10 | 10 | 217 / 339 | 12,720 / 20,016 |
| batches 1 to 6, dense, campaign bindings `m02-bind/1` | 259 | 316 | 17,205 | 1,000,080 |
| with the SR/1 restricted hypotheses (02-D19) | 259 | 323 | 17,503 | 1,014,384 |
| with batch 7, the back-fill (02-D20), B1-F25 gold retired | 289 | 368 | 19,648 | 1,137,024 |
| with batch 8, the CF/1 replacements (02-D25) | 297 | 386 | 20,473 | 1,176,624 |
| registered (B7-F266 split) | 297 | 387 | 20,518 | 1,178,784 |
| **registered (R4 look-backs cut, B8-1)** | **297** | 387 | **20,470** | **1,176,480** |
| **screened by HTE** (B7-F270 out, 02-D24) | **296** | 384 | **20,326** | **1,169,568** |
| plan, all batches | 410 | 985 | 98,500 | **985,000** |

Per domain (plan): FX 110 families, DM rates 70, EM rates 60, commodities 110, gold 20, equities 40 (the TE and NT
catalogues already in `docs/manhattan/equities/`, authored elsewhere and not re-authored here). Each with about 2.5
hypotheses per family (1.5 for equities), 100 variants per hypothesis (cap 200) and 10 bindings per variant (two
universes, three cost models, two sizing rules; 6 where a hypothesis has no liquid-core universe). The full table
with batch-1 contributions per domain is in [BATCH_01_CENSUS.md](BATCH_01_CENSUS.md).

**As decided (21 December 2026).** Ethan set the scale (02-D15): about 1,000,000 executables, from as many good
families as can be written, with variants and bindings filling the rest. 02-D1 set dense grids, and 02-D2 made the
bindings compute-only. The campaign binding policy `m02-bind/1` (`catalogue.BINDING_POLICY`) extends each
hypothesis's declared bindings with a 20 bp cost stress, VT5 and VT20 sizing, and execution lags of 2 and 3 sessions.
Batches 1 to 4 then give **935,568 executables** from 233 families and 16,143 variants. The live table is
[README.md](README.md) section 1.

### What the counts honestly are

1. **Ninety per cent of the million is robustness compute.** 985,000 executables are 98,500 variants under ten
   bindings each. Only the primary binding enters a family portfolio.
2. **The evidential units are at most about 410 families**, fewer after merging scientific classes. In batch 1, 50
   families are 50 classes: no exact economic duplicate and no exact mirror. Near relations that are not exact
   (shared drivers or anchors on different instruments) are listed for the critic in each family's "near existing
   work" and in [README.md](README.md).
3. **Behavioural aliases are not counted yet.** Two grid points can produce identical positions on data (for example a
   threshold that is never reached). They can only be found with data; HTE detects them at run time and reports them
   per family (about 24% of its dense synthetic workload; batch-1 grids are coarser, so the share should be lower).
   The census says "unique by identity", never "unique by behaviour".
4. **Batch 1 is coarser than the plan.** Its grids average about 26 variants per hypothesis. At that density a
   million would take about 2,650 families (53 batches of 50). The plan assumes about 100. Which density to use is
   decision 02-D1: denser grids raise the bar a single variant must clear inside its family (S13 E1b: `√(2 ln m)`),
   while family portfolios of dense effects are unaffected; more families cost authoring time and more screening
   units.
5. **Everything chat 02 writes is adaptive.** It was prepared outside the isolated blind environment, so it carries
   zero evidential weight on reserve history. Its forward observations after its own freeze carry weight. A blind
   batch can only come from the isolated generator; relabelling is impossible (`catalogue.build` refuses any other
   channel).

## 4. What batch 1 needs from the engine

| need | status | where |
|---|---|---|
| `series_ts`, `series_xs`, `spread_ts`, `signed_window` | written and tested on synthetic data; not yet in `manhattan.ops.compiler` | `manhattan/families/kinds.py` |
| rule anchors quarter end, year end, March end, 5th session, mid-month, third Friday | written and tested; to be registered in PR #115's `scheduled_window` | `kinds.ANCHORS` |
| `scheduled_window`, `event_window` | PR #115 (draft) | 27 of 74 hypotheses |
| record-source anchors (`record:<source>`) and event sources | PR #115's record tables; sources are chat 03's | 17 hypotheses |
| real universes, declared series, record sources | chat 03 (loader); list in [README.md](README.md) section 3 | all |

The kinds follow PR #115's conventions: unsigned raw weights (the compiler applies the family sign), no defaults,
point-in-time reads only through `View`, and fail-closed staleness. `signed_window` fixes its direction with the
driver as known at the window's first decision, so later data cannot change a window already decided (tested).
