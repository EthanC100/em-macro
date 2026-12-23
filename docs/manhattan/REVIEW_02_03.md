# Adversarial review: chat 03's screen stages and chat 02's converter

Worker chat 01, 2026-12-21, at the master chat's request. Chat 01 wrote neither piece of code. The review covers
look-ahead, point-in-time (PIT) breaches and holes in ledger integrity. **No branch of another chat was edited.** The
tests are executable and live on chat 01's branch:

- `scripts/manhattan_dev/review/review_03_screen_stages.py` runs against `claude/m03-data-fills` @ `268684f`;
- `scripts/manhattan_dev/review/review_02_converter.py` runs against `claude/m02-families` @ `544948e`.

Run each from a checkout of its branch: `python -m pytest -q -p no:cacheprovider <file>`. The file names do not
start with `test_`, so em-macro's own suite does not collect them. A failing test is a finding. A passing test is a
property checked, and recorded below as such. Fixture data only: chat 03's seeded vendor fixture and synthetic stubs.

## Findings, by severity

| # | severity | where | finding | failure scenario | proposed fix | test (fails today) |
|---|---|---|---|---|---|---|
| 1 | **medium (ledger integrity)** | 03 `manhattan/hte/screen_stages.py:196-198, 202` | `terminals_sha256` is computed over the in-memory records. The attempt log stores the same records canonically, with floats as strings (`"annual_cost": "0.0572…"`). **The digest cannot be recomputed from the records it covers**, even after a clean pass. | An auditor, or chat 03's own `terminals()`, cannot show that the logged terminals are the set the summary describes. A silently altered or missing terminal would go unnoticed by the digest. | Hash what is stored: the canonical bytes the log writes, or the chain hashes of the `screen_terminal` records in order. Add a `verify(run_id)` that recomputes the digest from `terminals()` and checks the count against `screen_stages_started.executables`. | `test_the_summary_digest_of_the_terminals_can_be_recomputed_from_the_log` |
| 2 | **medium** | 03 `screen_stages.py:175-177` | `screen()` returns the last completed summary for the run **whatever `rules` it is given**. | After an amendment of stages (a)–(c), for example a new `Rules` digest, a call returns the old pass's decisions under the new rules, with no record and no error. | Compare the `rules.digest()` and `ST.VERSION` stored in the completed pass's `screen_stages_started`. If they differ, either refuse (`StageInputError`) or run a new pass that supersedes the old one, recorded and counted as another look. | `test_a_finished_pass_is_not_reused_under_different_rules` |
| 3 | **medium (fails open)** | 03 `screen_stages.py:64-66` (`_mark_shift`) | With no timing for the domain, the mark shift silently becomes 0. Every `known` date then moves earlier than the truth, so the fence check passes data it should not. | A vendor panel whose `timing` lacks a domain, through a builder change or a new domain, yields known dates one or more rows early. The 2019-12-31 check then under-tests. | Fail closed, as chat 02's `driver_shift` already does: raise if the panel is a vendor panel (it has `meta`) without timing for the domain, and return 0 only for HTE's synthetic panels. | `test_a_vendor_panel_without_timing_for_the_domain_is_refused_not_given_mark_shift_zero` |
| 4 | **medium (spec/implementation mismatch; fails closed)** | 03 `manhattan/hte/vendor_panel.py:528-540` and `:614-615` | The domain's feature shift `a` is computed from **settlement** first-seen rows only. Volume and open interest are then read "as known at row session + a" and are NaN when not yet known. Chat 02's `columns.py` (cover_ret) specifies that the column carries `max(a_price, a_oi)`. | If OI is published a day after settlements, as chat 02's note says, every OI-based column is NaN on every row: cover, turnover, logoi, cgo, and dollar volume where volume is late. The families using them become degenerate and are retired at stage (a) as "never holds a position" or "missing > 5%". There is no look-ahead, but the hypotheses are silently untestable. | Compute an activity shift `a_act` from the volume/OI first-seen rows, serve activity at `max(a, a_act)`, and record it in `DomainTiming` and the run identity. Or refuse to build when a declared activity column is mostly NaN. | reading finding: the fixture serves OI with settlements, so no fixture shows it; a test needs a store with OI first-seen one row later |
| 5 | **medium (ledger integrity)** | 02 `manhattan/families/columns.py:240` and `catalogue.py:345-348` | The comment says batch 1's formulas are "bound to them by this list (name -> family keys) **and its hashes**". `BATCH1_FORMULAS` holds no hash, batch 1's AH ids exclude `derived_columns`, and neither formula's `entry_sha256` appears in any committed file. | `ust_coupon_sizes` or `ust_ret_since_foreign_close` is edited after batch 1's freeze. No id changes and no check fails: the same frozen hypothesis now runs a different formula. | Pin the hashes: `BATCH1_FORMULAS = {name: (keys, sha256)}`, plus a test that `entry_sha256(name)` equals the pinned value. Or write the hashes into batch 1's committed mapping and check them there. | `test_batch_1_formulas_are_pinned_by_a_recorded_hash`, `test_editing_a_batch_1_formula_is_caught` |
| 6 | **low–medium (design: mixed vintages)** | 02 `manhattan/families/hte_bundles.py:716, 725` (`obs_transform`) | Earlier observations enter with their **first-published** values (`first = value[new]`). The current one enters with its latest revision (`cur = value`). This is PIT-safe, but at each row the history and the current value come from different vintages. | A series revised by a constant +1.0 five rows after each release: the z-score jumps by the revision itself (0.66 to 1.66 in the test) and trades on it, although a constant revision carries no news. | Use one vintage. The simplest is first-published for the current observation too (`cur = first[kk]`). Alternatively, chat 03 serves per-row vintages of the history so that all values can be "latest known at the row". Either way, state it in the family's data contract. | `test_history_and_current_observation_use_one_vintage` |
| 7 | **low (defensive)** | 02 `hte_bundles.py:714` | `period[1:] != period[:-1]` is True across a NaN, so a period seen again after a row with nothing known is counted as a **second observation** (its revised value becomes a new "first" value). | Only if `panel.declared` can return NaN after a value was known. Chat 03's `declared.py` carries the latest value forward, so this should not happen today. | Compare each known row with the last **known** period (forward-filled), not with the previous row. | `test_a_row_with_an_unknown_period_does_not_start_a_new_observation` |
| 8 | **low (availability)** | 03 `screen_stages.py:194`, with `manhattan/screen/stages.py` (chat 01) | One variant whose bindings lack the `c1`/`equal` primary makes `stages.run` raise. `screen()` then fails **for the whole run**, every family included. Chat 03's own vendor fixture (unit_risk sizing only) cannot be screened at all. | A bundle or template that declares only `unit_risk`, or a registry edit, stops the entire pre-screen. | Retire such bindings with an explicit terminal, stage (a), reason "no primary binding registered", and screen the rest. Chat 01 can add this to `stages.run` (its module) if master prefers it there. | `test_a_vendor_run_without_equal_sizing_cannot_be_screened_at_all` |

## Checked and found sound (tests pass)

- **03, `known`:** on chat 03's vendor fixture (a real mark shift ≥ 1), `known[i]` equals the date row `i`'s return
  (`pnl[warmup + i]`) is marked: the row plus the mark shift, capped at the panel's last date. That cap is correct:
  the fence is the first row whose mark is not known at the window's end. Every date is on or before 2019-12-31.
- **03, causality probe:** the mark-view returns were changed from row `j` on. No Series row whose `known` date is
  before row `j`'s mark date changed, neither `forward_return` nor the vol-scaled gross return (whose scale reads
  only marked P&L).
- **03, `forward_return` against E4–E5:** `kernels.align` fills the position computed from session
  `warmup − 1 − offset + i` at row `warmup − 1 + i` and earns `pnl[warmup + i]`, with
  `offset = a + lag − 1 + exec_after_decision`. That is E5's `k = a + L − 1 + e` (read, and implied by the probe).
- **03, `annual_cost`:** it is costs only. Recomputing with zero cost coefficients returns the gross series
  exactly. It covers the evaluation window `[warmup, fence)` and nothing else.
- **03, exploration fence:** enforced by `stages.run` on every series. A later `exploration_end` breach raises
  (chat 03's own test, and finding 3's caveat).
- **03, crash safety:** a crash injected before the 1st, 2nd, 8th and 24th `screen_terminal` record, then a rerun,
  gives exactly one terminal per executable in `terminals()`, one `screen_stages_interrupted` and one completed pass.
- **02, `fam_lead`:** a driver change at session `t` alters no traded position before row `t + driver_shift`
  (a driver known 4 rows late, traded domain 1).
- **02, `fam_xsd`:** it is long the top and short the bottom on the fully known cross-section, flat when any root
  is unknown or the legs tie, and changes nothing before a later change.
- **02, `obs_transform`:** it is point-in-time for the level, change and z-score transforms (changing values known
  after row `t` changes nothing at or before `t`), and it counts each period once on a carried-forward series.
- **02, `cover_ret`:** NaN on the row after a roll (OI of two different months), finite on the roll row itself,
  other roots untouched.

## Not covered

- HTE's own `signed_positions` (whether positions use only features known at the decision). HTE has its own
  causality probes; this review perturbed returns, not features.
- Chat 03's `declared.py` derivations (diff, ratio_asof, yoy) and the event table.
- The contract stage (E13) and the sensitivity rows (E17).
