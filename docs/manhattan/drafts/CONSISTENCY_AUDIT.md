# Consistency audit of the documents Ethan will sign or freeze

**Status: an unprotected working note, not in force.** Written 2026-12-21 by worker chat 01 at the master chat's request,
before Ethan signs anything. It compares chat 01's drafts with the documents of chats 02 and 03 that share numbers or
definitions with them, fixes the mismatches in chat 01's own drafts, and lists the rest for master to route. No
adopted or protected file was changed.

## Documents compared

| owner | document | where |
|---|---|---|
| 01 | Protocol v4.0 draft (C1–C7) | `docs/manhattan/drafts/PROTOCOL_v4.0_DRAFT.md` (this branch, PR #123) |
| 01 | SIM_PREREG v3 draft | `docs/manhattan/drafts/SIM_PREREG_v3_DRAFT.md` |
| 01 | Million-screen pre-registration draft | `docs/manhattan/drafts/MILLION_SCREEN_PREREG_DRAFT.md` |
| 01 | Adoption brief | `docs/manhattan/drafts/ADOPTION_BRIEF.md` |
| 03 | Screen execution pre-registration draft (E1–E20) | `docs/manhattan/hte/SCREEN_EXECUTION_PREREG_DRAFT.md` (PR #124, `claude/m03-data-fills` at `e1b72d0`) |
| 03 | Event collection rules draft (R1–R7, rule version 1) | `docs/manhattan/hte/EVENT_COLLECTION_RULES_DRAFT.md` (same) |
| 03 | Forward recording readiness | `docs/manhattan/ops/FORWARD_RECORDING_READINESS.md` (same) |
| 03 | supporting: REAL_DATA.md, ARCHITECTURE.md, INSTRUMENTS_AND_COSTS_DRAFT.md, `manhattan/hte/policy.py` | same |
| 02 | Families README, THE_MILLION, AX_EXECUTION_LAG, census | `docs/manhattan/families/` (PR #122, `claude/m02-families` at `6075adb`) |
| governing | Protocol 3.1.0 (adopted), `config/manhattan.yaml` (protected) | main |

## 1. Shared numbers and definitions: the result

"Agrees" means every document that states the item states the same value. "Fixed" means chat 01's draft was wrong or
silent and is now corrected on this branch. "Route" means a chat 02 or 03 document differs; the exact list is in §3.

| item | governing value | 01 drafts | 02 | 03 | result |
|---|---|---|---|---|---|
| `α_S`, `α_F` | 0.20, 0.05 (Protocol 3.1, unchanged by v4.0) | same | not stated | not stated (E1 defers to the protocol) | agrees |
| `θ_min` | 0.25 (3.1 Appendix B) | same | not stated | not stated | agrees |
| `ρ_min` per frequency | `θ_min/√(periods per year)`: 0.0157 daily, 0.0347 weekly, 0.0722 monthly (01-D11) | same | cites "the minimum-correlation stage of chat 01's screen" (README) without numbers | not stated | agrees |
| stage (b) return timing | the screen's own offset `k = a + L − 1 + e` | **was `r_{t+1}`** | – | E4–E5 | **fixed (F3)** |
| exploration cap | 2019-12-31 (`config/manhattan.yaml` `exploration.data_end`) | stated as "1,260 days before the reserve" (the simulation's history length) | not stated | E1: 2019-12-31; window start open (2010–2019 proposed); event rules search 2010–2019 | **fixed (F3)**; start is Ethan's (E open item) |
| alias rule | exact aliases: bit-identical positions, earliest registered kept; near-aliases: daily return correlation ≥ 0.98 within a family, earliest registered kept | stated, but no grouping order or tie-break | "HTE detects aliases at run time" | HTE: bit-identical positions and binding, resolved within a family, "aliases enter once" in the SPA; no 0.98 stage | **fixed (F4)**: greedy founder grouping in registration order, tie-break by `XB-` identity, gross returns; 03 needs the 0.98 stage (route R6) |
| degenerate | – | zero variance, > 5% missing | – | HTE: never holds a position | **fixed (F5)**: the union; HTE needs the other two (route R6) |
| sign-blind drops | – | run failure, look-ahead, licence, degenerate, cost cap, exact alias | – | HTE also drops "dominated" (an exact Hölder bound on `\|r\|`, sign-blind) | **fixed (F5)**: dominance added to stage (a) |
| cost cap | – | "fixed numbers in this file", none given | – | – | **fixed (F6)**: 10% of capital a year at the 10% volatility target, proposed as 01-D13 |
| cost model | the screen's execution methodology (03's scope): E11–E15 with multipliers c1 = 1×, c2 = 2× (E14) | silent | binding ids C2, C5, C10 (+ C20 bp) in `XB-` and `m02-bind/1` | E11/E14; HTE bundles use c1/c2 | **route R2**: two cost vocabularies with no mapping |
| sizing | 10% volatility target (E7) is VT10 | silent | primary VT10 (02-D10), EW second; VT5, VT20 robustness | E7 = VT10; HTE bundles use `equal` / `unit_risk` | **route R3**: names differ; no mapping |
| execution lag | `L = 1` for the screen; fill at the `L`-th settlement strictly after the decision | silent | AX draft: same definition; lags 2, 3 robustness | E5 `L = 1`; E17 lag 2 as a sensitivity row | agrees (lag 3 is in 02's bindings but not in E17: harmless, robustness only) |
| release lags | each source's declared delay; end-of-day sources 960 minutes (03-D1) | silent | trade weights lagged two years (one family) | E6: 960 minutes; REAL_DATA fixtures use 10 hours as a test assumption | agrees; see note N2 |
| unit of evidence and enrolment | the family | family | family (`AF-`) | the readiness page records "frozen predictions" per family | **fixed (F7)** for 01; **route R5** for 03's "prediction" |
| what is screened | – | "every executable" | only primary executables enter a portfolio; the rest are compute-only (02-D2) | E13 contract stage on stage-3 representatives | **fixed (F2)**: stages (b)–(d) and enrolment act on primary executables |
| family portfolio | – | silent | "the family portfolio averages its hypotheses" | – | **fixed (F7)**: surviving primary executables, equal weight within a hypothesis, hypotheses averaged, fixed at freeze |
| SPA's variant set | 3.1 §5.3: every variant ever evaluated **on that window** | "every variant evaluated there, dropped ones included" (wrong for stage-retired ones, which are never evaluated on the reserve) | variant = SPA's `m` | aliases enter once | **fixed (F1)** |
| drop/count rule | a dropped executable stays in the ledger and every census; `n_b` counts every frozen family | same | the census counts what is registered; states belong to the attempt ledger | E19: failed and interrupted evaluations stay in every count; HTE: aliases "stay in every denominator" | agrees (with F1's precision on `V`) |
| reserve evaluation of chat 02's families | none: every chat 02 family is adaptive (02-D4) and `reserve.evaluate_adaptive: false` | stage (d) and v4.0 C3 said both candidates are computed for every batch | 02-D4: adaptive, zero reserve weight | E1: exploration dates only | **fixed (F8)**: stage (d) only for blind families with the reserve enabled; v4.0 C3 restricted |
| forward schedule and enrolment count | `N_F = 300`, equal γ split within an enrolment time (v4.0 C2) | about 300 at once | 259 families + 26 equity units ≈ 285; first forward batch of 15 (02-D5) | first batch of 10–20 families | **fixed (F9)**: staged enrolment stated (bars about 2,590 for the first 15, then about 7,130); 285 fits 300 |
| set burn rules | SIM_PREREG v3 §3: sets 1/2/3, a failure burns a set for everything | same in all 01 documents | not stated | not stated | agrees |
| governing protocol cited | Protocol v4.0 with the million-screen pre-registration, once adopted | v4.0 | cites PROTOCOL_v3.1 | E1, intro: SIM_PREREG_v2 / Protocol v3.1 | **route R1, Q1** (on adoption only) |
| `p ≤ 0.01` flag | reported only, with the chance count | same | – | – | agrees |

## 2. What was fixed in chat 01's drafts (this commit)

- **F1. SPA's set.** MILLION_SCREEN §2.3 now follows 3.1 §5.3 literally: `V` is every variant ever evaluated on the
  reserve. A variant retired at stages (a)–(c) is never evaluated there, so it is not in `V`. Bit-identical aliases
  enter once, which changes nothing (identical columns). The earlier text ("dropped ones included") could not be
  carried out and disagreed with HTE.
- **F2. What is screened.** MILLION_SCREEN §1 now defines primary executables and robustness bindings. Stages (b)–(d)
  and enrolment act on the 17,205 primary executables. A robustness binding goes through stage (a)'s run checks for the
  census and takes its variant's outcome at (b) and (c). Before, the draft treated all 1,000,080 executables alike.
  That would have let cost-stress and lag-3 copies decide a family's portfolio, against 02-D2.
- **F3. Stage (b)'s window and timing.** The exploration window is the exploration-role dates up to 2019-12-31, from
  Ethan's start date (2010-01-01 proposed in 03's open items). At least 252 periods are needed. `ρ_e` uses the
  return at the screen's own offset `k` (E4–E5), not `r_{t+1}`. The noise statement is recomputed: about 22% of
  no-skill executables pass on ten years of daily data (29% on five).
- **F4. Alias grouping.** Groups are formed greedily in registration order. The earliest unassigned executable
  founds a group, and later ones at 0.98 or more with the founder join it. Ties are broken by `XB-` byte order, on
  gross returns, so a cost model cannot split or merge a group.
- **F5. Stage (a)'s list.** It is now the union of 01's list and HTE's: never holds a position, zero variance, more
  than 5% missing, and HTE's sign-blind dominance bound.
- **F6. Cost cap (new decision 01-D13).** Drop an executable whose average annual cost is more than 10% of capital,
  under E11/E14 at multiplier 1 and the 10% volatility target (E7). Such an executable needs a gross Sharpe ratio
  above 1 to break even. Recommended: adopt.
- **F7. Enrolment unit and portfolio.** The family is enrolled. Its portfolio is fixed at freeze from its surviving
  primary executables. Retired ones stay in the freeze manifest; recording them is allowed for the census, but they
  never enter `P_f`.
- **F8. No reserve screen for the present catalogue.** MILLION_SCREEN stage (d) and Protocol v4.0 C3 now say that
  both candidates are computed only where families may be evaluated on the reserve (blind channel, reserve enabled).
  Chat 02's catalogue is entirely adaptive, so stage (d) does not run for it. The brief says so in plain words.
- **F9. Enrolment count.** About 285 enrolments are planned, inside `N_F = 300`. Enrolment in two steps (a first
  forward batch of 15, then about 270) is stated with its bars.
- **Brief.** ADOPTION_BRIEF §3 gains rows for the stage (b) window, the cost cap, what is screened and the unit of
  enrolment. §5 states that neither candidate is computed for the present catalogue and that stage (b) passes about
  22% of no-skill signals (29% on five years).

SIM_PREREG v3 needed no change: it defines no real-data number. Its D13 (300 families enrolled at once, `N_F = 300`)
matches the enrolment count above.

## 3. Mismatches in chat 02's and chat 03's documents (for master to route)

Each row gives the document and section, their text or value, the governing value, and the source of the governing
value.

| # | doc, section | their value | governing value | why |
|---|---|---|---|---|
| R1 | 03 SCREEN_EXECUTION_PREREG_DRAFT, intro paragraph and E1 | the screening statistic and threshold are "SIM_PREREG_v2 / Protocol v3.1"; results are screening material "(Protocol v3.1)" | on adoption: Protocol v4.0 (C2–C4) and the million-screen pre-registration; the statistic is that pre-registration's stages (b)–(d), and stage (d) does not run for adaptive families | the execution draft will be frozen together with v4.0 and must not point at the superseded version |
| R2 | 03 SCREEN_EXECUTION_PREREG_DRAFT E11, E14; 02 README "path to the million", 02-D16, `catalogue.BINDING_POLICY` (`m02-bind/1`) | 03: costs are E11's model times c1 = 1× or c2 = 2×. 02: cost-model ids C2, C5, C10, C20 (bp) as `XB-` bindings | one mapping, written in both: the **primary** cost model of every primary executable is E11 at multiplier 1 (c1). E14's c2 and 02's C-levels are robustness bindings, and each `XB-` cost id names one of them | today a primary `XB-` names a cost id that the screen's execution methodology does not define, so the stage (a) cost cap (01-D13) and the portfolio's net returns would be ambiguous |
| R3 | 02 `m02-bind/1` (EW, VT10 + VT5, VT20); 02 README "HTE bundles" (c1/c2 × `equal`/`unit_risk`); 03 E7 | three sizing vocabularies | primary sizing = E7's 10% volatility target, which 02 calls VT10 (02-D10); write the mapping `VT10 ≡ E7`, `EW ≡ equal`, and say which of `unit_risk`/VT5/VT20 are robustness | same as R2: the primary executable must be one exact configuration |
| R4 | 02 README, "HTE bundles" (48 families, 9,588 HTE candidates) against THE_MILLION §3 (1,000,080 executables) | the real-data screen's bundles hold about 1% of the census | no governing number; the million-screen pre-registration counts registered `XB-` identities. The audit asks only that the bundle manifest states which `XB-` each HTE candidate is, so the ledger rule (§2.1: every executable registered before any read) is checkable | not a contradiction, but without the map stage (a)'s census cannot be reconciled |
| R5 | 03 FORWARD_RECORDING_READINESS §2 ("Every frozen prediction is `recording`…") and §4 step 8 | "frozen predictions" with no stated relation to families | the family is the unit of enrolment (Protocol §6.8, v4.0 C2). Its portfolio is its surviving primary executables, fixed at freeze (million screen §4). Define a frozen prediction as one such primary executable. Retired executables are in the manifest with their terminal stage and are recorded optionally, never in `P_f` | the e-process is computed on `P_f`; `enrol.py` must be able to say which predictions make it up |
| R6 | 03 `manhattan/hte/policy.py` (stage 1 gates) and ARCHITECTURE §4 | gates are `degenerate` (never holds a position), bit-identical alias, dominated. No missing-share rule, no cost cap, no `ρ_min` stage, no 0.98 near-alias stage | million screen §3, stages (a)–(c) as fixed in F3–F6 | the stages must be implemented before the screen runs, by HTE or by a step after it. Chat 01 implements them for the synthetic dry run (task 2) and can hand the code over |
| R7 | 03 FORWARD_RECORDING_READINESS §2 and §4 step 8 ("first 10-20 families"); 02-D5 (15 families) | a first forward batch of 10–20 | allowed. γ is split equally within an enrolment time, and `N_F = 300` is fixed before the first freeze and never refitted (v4.0 C2). Freezing the first 15 alone gives each a bar of about 2,590; the rest of the 300 then share about 7,130 | so nobody refits `N_F` after the small first batch, which would break the schedule |
| R8 | 02 README, self-review paragraph ("keeping a weak one costs screening power for every other family in its batch (S13 E4)") | screening power | under route A the cost is **forward** power: each extra enrolment takes γ mass and raises the bar of later enrolments. There is no screening power to lose, because stage (d) does not run for adaptive families | wording only; Ethan reads this paragraph when he decides 02-D15 |
| R9 | 02 THE_MILLION §1 ("exactly as PROTOCOL_v3.1 says") | Protocol 3.1 | Protocol v4.0 on adoption; the counting levels are unchanged | wording only, on adoption |

## 4. Notes (no change needed)

- **N1. Lag 3.** 02's bindings include execution lags 2 and 3; 03's sensitivity rows (E17) include lag 2 only. Both are
  robustness, so nothing conflicts. If Ethan wants lag 3 reported as a sensitivity row too, E17 gains a row.
- **N2. Publication delay.** E6 fixes 960 minutes for end-of-day sources (03-D1). REAL_DATA.md's fixtures use 10 hours
  as a test assumption only. The real run must take E6's value from the frozen file, which it does through the run
  identity (E18).
- **N3. Capital.** HTE's `Policy.capital` defaults to 1e8; E12 leaves the amount to Ethan. The 01-D13 cost cap is
  stated as a share of capital, so it holds whatever he picks. The amount enters the run identity (E18).
- **N4. Event collection rules.** They share no statistical number with chat 01's drafts. Their window (2010–2019) sits
  inside the exploration fence, and R3 (blind collection) is consistent with stage (a)'s sign-blindness. Their
  events feed the record sources of 17 hypotheses. An event table revised after collection is a new rule version
  (R1), and the hypotheses that read it are new executables: consistent with the ledger rule.
- **N5. Burn rules** exist only in SIM_PREREG v3 and concern simulated held-out sets. No real-data document uses them.

## 5. Decision added

| id | question | recommendation | what it blocks |
|---|---|---|---|
| 01-D13 | Stage (a)'s cost cap: drop an executable whose average annual cost, under 03's E11 model at multiplier 1 and the 10% volatility target, is above 10% of capital | adopt (sign-blind; it drops what needs a gross Sharpe ratio above 1 just to break even) | freezing the million-screen pre-registration. **Adopted by master under Ethan's delegation, 2026-12-21.** |

## 6. Later decisions (2026-12-21)

| id | decision | effect on the documents |
|---|---|---|
| 01-D13 | adopted (cost cap) | million screen §3(a), brief §3 |
| `N_F` | 300, fixed before the first freeze, never refitted; staged enrolment allowed | v4.0 C2, brief §3 |
| C9 | forward start-up state from sealed captures: **adopted by master** (Option A). The variance-ratio rule fails closed below 252 recorded days, in the forward recorder's wrapper (chat 03; `eprocess.py` unchanged). The §2.2 burn-in is a fallback only | v4.0 C9, brief §3. Chat 03's recorder: the wrapper's fail-closed rule, and pre-freeze days never in wealth, guard, tail record or tracking wealth. It matches the route A simulations, so no criterion changes |
| M | research closed (chat 04, 04-D1 NO-GO); posterior tiers and dormancy off; set 3 unused | v4.0 C7, M_TIERS_AND_RESEARCH, brief |
| 01-D14 | daily test periods: adopted, suspended by its exploratory D07a pre-check (forward FDP at year 10 0.092 against 0.06), then **formally reversed** | v4.0 C8 kept only as a record; the forward e-process stays 3.1's weekly one everywhere; no other document changes. The forward recorder stores daily inputs either way (DAILY_EPROCESS_PRECHECK.md) |

