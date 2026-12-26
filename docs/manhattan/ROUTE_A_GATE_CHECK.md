# Route A: the gate re-check at chat 01's fix head (worker chat 04)

Written 2026-12-22 by worker chat 04 for the master chat. The object is `claude/m01-sim-recovery` at `487ff815` (code
`22de42e6`, text `487ff815`): chat 01's fixes of the 15 findings of [ROUTE_A_REVIEW.md](ROUTE_A_REVIEW.md). I did not
edit chat 01's branch. No held-out world, parameter set or replication was computed.

## Verdict: **NOT YET SAFE TO SIGN: two small blockers (B1, B2)**

Both are a few lines in `run.py` and one sentence of text. `run.py` is a guarded file, so they should land
**before** step 3 (adoption). Otherwise the first fix after adoption needs Ethan to record the guard again. Once B1
and B2 are fixed and the three text fixes (T1–T3) are made, the route A package is safe to sign as far as this
review can see.

## 1. Tests at 487ff815

- My review tests (`tests/test_manhattan_route_a_review.py`, now on chat 01's branch with the xfails removed) and
  chat 01's `tests/test_manhattan_route_a_fixes.py`, with `tests/test_manhattan_sim_v3.py`: **38 passed**. Their copy
  of my file differs from mine only by the removed marks.
- Each former xfail was then checked for the **right** refusal, not a refusal for another reason such as "not
  adopted". I ran 22 probes of `run_scenario`, with adoption true and false, the tag present and the clean-tree and
  at-HEAD checks passing. They are below.

| attempt (H01 STD) | adopted | result at 487ff815 | right? |
|---|---|---|---|
| set 1 with v1 / v2 / v3b; set 2 with v3; set 3 with v3 | yes | refused, each with the set-route message | yes (F1) |
| set 1 with v1 / v2 | **no** (record does not verify) | **runs** (version 1's and 2's held-out pipelines, with the SPA) | **no: B1** |
| set 1, v3, 2,001 replications | yes | refused: never extended | yes (F2) |
| set 1, v3, pooled re-run of 6,000 with no original run | yes | refused: the original run has 0 of 2,000 | yes (F5) |
| set 1, v3, `--label test` (10, or 2,500) / `--label pilot` (10) | yes | **runs** | **no: B2** |
| anything v3 on a held-out set | no | refused: not adopted | yes |
| the confirmation run itself (v3, 2,000) | yes | runs | yes |

Also checked by reading, and holding:
- **F3/F7 (guard):** the adoption record lists 33 guarded files (the 2 texts, 6 fence, 6 verdict, 19 code). An
  edit of any of them switches adoption off. Both reports print whether the record verifies, and `confirmed`
  requires it. Untracked files now make the tree dirty (`--untracked-files=normal`). A confirmation run requires
  every guarded file tracked and identical at HEAD (`v3_guard.not_at_head`).
- **F2/F6 (counting):** both reports count only replications 0 to count − 1, made after adoption, not under a test
  label. Everything else is listed as a deviation. Every record now carries its label and its adoption state.
- **F4 (`confirmed`):** `report_heldout.confirmed` is true only if adoption verifies, every run is at its count, and
  the component has at least one required row and all of them pass.
- **F5 (pooled re-run):** exactly 3 × the count, only for a confirmation run, only when a required rate criterion
  failed with its estimate between the nominal level (0.20, 0.05, 0.001, 0.01) and its threshold. It is pooled
  automatically, and `complete` accepts a pooled branch only at exactly 3 × the count.
- **F11:** every module route A's files import is in its code identity.
- **The 33 files cover everything that can move a route A verdict.** I checked by listing every manhattan module
  that `run`, `runlog`, `collect`, `report_v3`, `report_heldout`, `pipeline_v3` and `pipeline_heldout` import. The
  remainder is outside route A's paths: the HB route (`hb`, `hb_v2`, `hier*`, `tiers`, `dormancy`), Markdown table
  rendering (`report.py`; the decision reads the summary's JSON), and `stages.py`'s production dependencies (see N2).
  The CODEOWNERS lines of step 4 list exactly the 33 files, plus the record and the three tests.

## 2. Blockers

| # | where | finding | failure scenario | fix | test |
|---|---|---|---|---|---|
| **B1** | `run.py:236` (`if confirm is not None and is_adopted:`) | **The set-route binding fails open.** It applies only while the record verifies. At a tagged commit where it does not, `--prereg v1` or `v2` with `--confirm 1` runs version 1's and 2's held-out pipelines, which compute the SPA on set 1. That is the contamination F1 closed. | A tag is placed without step 7's `verify` (or a checkout whose line endings differ from the record, e.g. a Windows `autocrlf`), and the workflow or a terminal run uses the default pre-registration. | Bind whenever the record **file exists**: then refuse v1/v2 held-out runs outright, and refuse any held-out run while the record does not verify. | `test_binding_holds_when_the_record_does_not_verify[v1,v2]` |
| **B2** | `run.py:259` and the label rule after it; SIM_PREREG v3 draft §3 | **Peek, abandon, revise, re-run on the same set.** A confirmation run may be made under `--label test` (within or beyond the count) or `--label pilot`. Test records are never counted, so the real run then skips those replications, and the set never completes. The text burns a set only on a **failure**. An abandoned or test run is not a failure, so nothing says the set is spent. | Set 1 is run "as a test", looks bad, is abandoned. The forward test is revised (a new code hash and a re-recorded guard) and run again on set 1, which was never "burned". | Runner: refuse `test` and `pilot` labels on any confirmation run (only the run itself and its `part` pieces). Text, SIM_PREREG v3 §3: **"A set is spent for its route by the first held-out run started on it, whatever its label or outcome; an abandoned or incomplete run spends it like a failure."** The run log's start records already prove when a set was first used. | `test_confirmation_runs_take_no_trial_labels[test-10, pilot-10, test-2500]` |

## 3. Text fixes (not blockers, but before signing)

- **T1** `ADOPTION_BRIEF.md:80` still states the old burn rule ("burns it for everything; the next try uses the next
  set"). It contradicts SIM_PREREG v3 §3 rule 1 and the brief's own line 88. Replace it with the new rule.
- **T2** `ROUTE_A_OWNER_STEPS.md:146`: `"confirmed": {{"forward test, E-ALL": true}}` has doubled braces (an f-string
  escape). Ethan's decision step should show the JSON exactly: `"confirmed": {"forward test, E-ALL": true, ...}`.
- **T3** B2's sentence in SIM_PREREG v3 §3, and step 8 of the owner steps: "no test or pilot run on a held-out set".

## 4. Notes (no action needed for signing)

- **N1, C9 rule 3 lives outside the guard.** v4.0 C9 places the fail-closed variance-ratio rule in chat 03's
  `manhattan/ops/eprocess_record.py`. That file is production code, not merged and not guarded. That is right for a
  simulation record. But **recording must not start** until that code is merged with a test of the rule (my recorder
  review's `test_vr_fails_closed_before_252_days`).
- **N2, `stages.py` is guarded, but its behaviour depends on about 15 unguarded modules** (`engine/*`, `ops/*`,
  `access`, `availability`, `spec`, `roles`, `config`). Annex A's "the text governs and the code is corrected" covers
  it. A frozen hash of `stages.py` alone does not freeze the stages' implementation.
- **N3, the environment is not in the record** (Python, NumPy, SciPy). Records name the code that made them, not the
  numeric library. That is fine for verdicts; noted for reproducibility.

## 5. F12's new burn rule: **agree**

"A failure burns its own set; a retry needs a revised component and a new simulation pre-registration that assigns it
an unused set." It removes the order dependence I raised: two routes never share a set, so neither's failure can burn
the other's. Two notes:
- **set 3 is the only unused set.** If both routes fail, they compete for it. SIM_PREREG v1 §8.4 lets an amendment
  add held-out sets, so the new pre-registration can create a set 4 rather than share set 3;
- **with B2's sentence,** "burned" covers abandoned and test runs as well as failures. Without it, the rule has the
  hole described in B2.
