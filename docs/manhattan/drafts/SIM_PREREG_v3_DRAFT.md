# Simulation pre-registration, version 3: DRAFT (the gate by component, for Protocol v4.0)

**Status: an unprotected draft, not in force.** Prepared 2026-12-21 by worker chat 01 under decisions 01-D3, 01-D6,
01-D7 and 01-D9 (master chat, Ethan's delegation; [../SIM_DEV_EVALUATION.md](../SIM_DEV_EVALUATION.md) §6). **Ethan
adopts it** by committing the final text as `docs/manhattan/SIM_PREREG_v3.md`, recording its SHA-256 with version
1's and 2's, and protecting it. Until then SIM_PREREG.md (1.0) and SIM_PREREG_v2.md govern, unchanged.

**Written after the full development run and before any held-out run.** No held-out world has been run on any
set. The held-out code exists and is tested only on hand-made parameters (`docs/manhattan/CONFIRMATION_RUN_1.md`).

**Motive, stated openly.** Version 1's §8.1(4) admits held-out runs only "after **all** required criteria are met on
the development scenarios". Seven are not (V3 in D07a; V6 in D08; V8 in D05, D08, D10). The repairs are research,
and the owner's million-executable screen waits on them. This version splits the gate by component so that the
forward test can be confirmed first. The split is chosen knowing which components failed, and that is its integrity
cost. What limits the cost: no threshold, replication count, metric, scenario or criterion is changed or removed;
every component still needs all of its own criteria, development and held-out; the selection rule is unchanged;
and the split is fixed here, before any held-out result exists.

**What stays.** Versions 1.0 and 2 stand for everything this file does not change: worlds, scenarios, metrics,
**every threshold**, replication counts, seeds, held-out parameter sets, the selection rule. The readings fixed by
01-D5 (held-out parameter sets and worlds), 01-D7 ("not evaluated" under the small-groups rule is not a failure) and
01-D8 (the H10/H11 gap rule) are adopted here as written in `manhattan/sim/heldout_params.py`,
`world_heldout.py` and `pipeline_heldout.py`.

---

## 1. Why a version and not an amendment

SIM_PREREG §8.4 lets an amendment add scenarios or tighten thresholds. It may not loosen what gates a run: admitting a
held-out run when not all criteria are met is such a loosening. It therefore needs a new version, which under §8.4
**voids earlier passes**. Unlike at version 2, passes now exist: 407 development checks of run 43467828524. This
version voids them for every criterion it requires again, and section 4 says what is re-run.

## 2. Components and their criteria (closed lists)

The components are Protocol v4.0 C1's. A criterion is required where versions 1.0 and 2 require it; the table says
which component it decides. A criterion not listed decides nothing in this version.

| component | criteria | where |
|---|---|---|
| **F/E**: the forward test with pre-screen enrolment (every family enrolled at freeze; Protocol v4.0 C2) | V2 for enrolment E-ALL; V5; V9; V15 (code) | V2 in every development and held-out scenario run at STD or LONG, H08x excepted (version 1's exemption); V5 where version 1 requires it (D01, D05, D06, D07b, H01, H04); V9 in H08m (V2 on the practical truth) and H08x (M10, reported); plus the new scenario D13 |
| **S(ii)**: screening candidate (ii) | V1 and V4 for (ii); V10(a); V11 for (ii) | as version 1. **On set 1, reported only**: decided on set 2 with S(i) |
| **S(i)**: screening candidate (i) | V1 and V4 for (i); V3 (its input); V10(a); V11 for (i) | as versions 1 and 2, plus D12 |
| **W**: the within-family SPA test and Romano-Wolf | V3; V13 (code) | as versions 1 and 2 (D11, the twins, H12 hedge-aware) |
| **F/S**: the forward test with enrolment by the selected screening candidate | V2 for that candidate's enrolment | as version 1 |
| **M**: model, tiers, dormancy | V6, V7, V8, V12; V14 (code) | **closed under this version** (Protocol v4.0 C7): not decided on any set |

The selection rule of version 1 §7 is unchanged. It decides **once, at set 2**, between S(i) and S(ii).

## 3. Which held-out set serves which component

| set | confirmation run | components decided | held-out runs | not computed on this set |
|---|---|---|---|---|
| 1 | **route A** | F/E (S(ii) reported only) | the 13 at STD and H11 at LONG (`pipeline_heldout.READY`) | **the SPA and everything derived from it** (candidate (i)'s p-values, W, M4, Romano-Wolf): the route A runner does not compute them, so set 1 tells nobody anything about S(i) or W while they are being repaired. No HB run |
| 2 | **route B** | S(i), S(ii), W, F/S; §7 selection | the same 14, every output computed | M |
| 3 | **none** | none: it was the model's, and M is closed (Protocol v4.0 C7). It stays reserved and unused; only a new simulation pre-registration may assign it | – | everything |

**The binding is enforced.** Once this version is adopted, the runner refuses any held-out run on a set other than
its route's: set 1 runs pre-registration `v3` only, set 2 `v3b` only, set 3 nothing (`run.SET_ROUTES`). The
workflow refuses any other pairing before a job starts.

**When a component is confirmed on its set.** Only if **every** held-out run of the set is at its pre-registered
count, the component has at least one required row, and **every** required row of the component reads `pass`. A
FAIL, a pilot, a "not evaluated", a "no data" row or a missing run each mean not confirmed. The held-out report
states this as a boolean per component (`summary["confirmed"]`). Only replications 0 to count − 1 are used (plus
§8.3's pooled re-run where it was allowed). Every other record on file is listed as a deviation and not used.

**Burn rules** (version 1 §8.2, applied by component):

1. A required criterion of the components a run decides that fails on its set **burns that set**. The set becomes
   development material. Under this version **the failing route has no second set**: sets are bound to routes
   (above), so a retry needs a revised component (a new Protocol version) and a new simulation pre-registration
   that assigns it an unused set.
2. **A set is spent for its route by the first held-out run started on it, whatever its label or outcome; an abandoned or incomplete run spends it like a failure.** The runner accepts no test or pilot label on a confirmation run: only the run itself (the whole
   count) and its **fixed pieces**. The pieces are fixed in code before the run (`run.confirmation_pieces`): they
   tile replications 0 to count − 1 exactly, so every piece belongs to one planned run whose pieces add up to the
   count. Route A's only piece is the whole run; route B's are 250 replications (H12: 80), one runner job each.
   A short run, or any other range, is refused and logged. A confirmation run cannot be looked at, abandoned,
   revised and run again on the same set.
3. **One confirmation run per set, and no set is shared.** Route A uses set 1 and route B uses set 2, so the order of
   the two runs never decides what a failure burns. A failure on set 1 does not touch set 2, and the reverse.
4. A component confirmed on its set stays confirmed. F/S (forward test with enrolment by a selected screening
   candidate) is a different enrolment and is decided on set 2.
5. Version 1's one pooled re-run (§8.3) applies per scenario and per run, as written: exactly three times the count,
   once, only when a rate criterion failed with its point estimate above its nominal level and at or below its
   threshold. The runner refuses any other extension, and the report pools it automatically.

## 4. Development runs this version requires

**Route A (before set 1).**
1. Every STD and LONG development scenario of version 1 (D01–D10 where at STD/LONG, P1–P4, D01 and D02 at LONG),
   **and D11 of version 2** (18 runs × 2,000 in all), with the forward test run with **E-ALL enrolment** (Protocol v4.0 C2: equal γ split among families
   enrolled together) and candidate (ii), **without the SPA**. Version 1's records hold E-ALL only for D01, D04 and
   D07a, and keep no per-family weekly record from which to rebuild it. These are new runs, in a new code file that
   leaves version 1's hashed files byte for byte untouched. Without the bootstrap they cost a small fraction of
   the full run.
2. **D13, campaign enrolment** (new; section 5): V2 required; forward power reported.

**Route B (before set 2).** After Protocol v4.0 C6 (the SPA repair) is specified:
1. every V3 scenario (D01–D08, D11, the nine twins) at its count, with the repaired test;
2. every STD and LONG scenario with candidates (i) and (ii) under the refitted `N_S`;
3. **D12, campaign batches** (new; section 5): V1, V4 and V3 required; power reported.

## 5. New development scenarios (adding scenarios is allowed by version 1 §8.4)

| id | scenario | definition | size | count |
|---|---|---|---|---|
| D12 | **campaign batches** | the defaults (π₁ = 0.05, default edge mixture); **3 batches of 300 to 400 families** (uniform), frozen at days 0, 840, 1,680; `N_S = 4` (Protocol v4.0 C5: 1.2 × 3, rounded up); 2 hypotheses × 6 variants. The planned batch count is the campaign's: if it differs at adoption, D12 takes it and `N_S` follows | CAMP | 2,000 |
| D13 | **campaign enrolment** | the defaults; **one batch of 300 families** frozen at day 0, all enrolled at freeze (E-ALL, equal γ split), `N_F = 300`; forward to day 2,520. Also run with π₁ = 0 (D13-null) | CAMP1 | 2,000 each |

They answer the two questions 01-D6 and 01-D9 raised:
- whether the screen's operating characteristics hold at the planned batch size (simulated batches so far held 4–16
  families);
- whether the forward test's error control and power hold with about 300 families enrolled at once. Validity is
  proved for any number (Protocol §6.8), and E-ALL already passes V2 with about 480 enrolled. D13 measures it at the
  campaign's size and schedule.

## 6. Thresholds and counts

Unchanged. Version 1 §5 and version 2 §5 stand, number for number. Counts: 2,000 at STD, LONG, CAMP and CAMP1; 400
at HB; twins as version 2 §6.

## 7. What this version does not show

Versions 1 and 2 §10 stand. In addition:

1. That the forward test confirms anything quickly. With about 300 enrolled, a family needs a hedged Sharpe ratio
   of about 2 to be formally supported within six years (Protocol v4.0 C2).
2. That the pre-screen's stage (b) selects good families. It is a filter on used history; the forward test is
   valid whatever it selects, and only its power depends on it.

---

## 8. Wall-clock estimates (for the owner; not part of the pre-registration's rules)

Anchors: the development workflow made about 2,200 CPU-hours in about 15 hours at 20 jobs. Owner steps (adoption,
tag, dispatch) are counted at days to two weeks each and dominate.

**Route A, to a confirmed forward test with pre-screen enrolment:**

| step | work | owner | compute |
|---|---|---|---|
| finalise Protocol v4.0 C1–C4 and this file's route A text | 2–3 days | adopt both (1–2 weeks) | – |
| route A development runner (E-ALL everywhere, no SPA) and D13 | **built** (`pipeline_v3.py`) | – | – |
| route A development runs: 18 × 2,000 without the bootstrap, plus D13 and D13null | – | dispatch | about 20 core-hours (about 2 s a replication): 1–2 hours on the runners |
| route A held-out runner mode (no SPA) and report | **built** (`pipeline_heldout.py`, `report_heldout.py --route-a`) | – | – |
| confirmation run 1: 14 held-out runs without the bootstrap | – | tag, run | about 5–6 hours on a 4-core machine |
| **total** | | | **about 2–3 weeks**, mostly owner steps ([../ROUTE_A_OWNER_STEPS.md](../ROUTE_A_OWNER_STEPS.md)) |

**Route B, to S(i), W and the selection (set 2):**

| step | work | owner | compute |
|---|---|---|---|
| find an SPA repair that meets V3 on development worlds (C6; the first candidate failed) | 1–3 weeks, may fail | – | days of experiments |
| finalise v4.0 C5–C6 and route B text | 2–3 days | adopt (1–2 weeks) | – |
| route B development runs: V3 scenarios, every STD/LONG with the refitted `N_S`, D12 | – | dispatch | 1.5–2 days |
| confirmation run 2 | – | tag, dispatch | 1–2 days |
| **total** | | | **about 6–10 weeks**, if the repair is found on the first attempt |

**M**: closed (chat 04, 04-D1). Nothing is planned on set 3.

**Years of forward data a family then needs** (route A, about 300 enrolled at once, equal split, no earlier
rejections; Protocol §6.9's arithmetic): hedged Sharpe 0.5: about 68 years; 1.0: about 18; 2.0: about 5.6. "Formally
supported" is the only forward label: M is closed, so Statistically supported, Live-experiment eligible and Scale
eligible are unavailable under this version.
