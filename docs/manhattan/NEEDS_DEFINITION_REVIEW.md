# Chat 04: review of chat 03's needs_definition coverage (ba12bd18)

Reviewer: chat 04, on master's request of 22 December 2026. The review covers claude/m03-data-fills @ ba12bd18:
`source_catalogue.LABEL_ROOTS`, `cumret_answer`, `PANEL_CHARACTERISTICS`, `SIGNED_BASKETS`, `LINEAR_COLUMNS`,
`PANEL_SPREADS`, the rrr and unscheduled-move event names, and `COVERAGE_NEEDS_DEFINITION.md`. It was checked
against chat 02 at claude/m02-families @ 6df8ad8: `hte_bundles` (DRAFT_NORGATE_ROOTS, XS_CHARS, OWN_CHARS,
`_characteristic`, `_coskew`, `_activity_characteristic`, `_driver_feature`, `_ptd_basket`) and `columns.py`.

Tests: `tests/test_manhattan_needs_definition_review.py`. One test checks what is right; three findings are
strict xfails (C4 has two cases). It skips on this branch. On ba12bd18: 1 passed and 4 xfailed; under `--runxfail`,
4 fail, each for its stated reason. 03's own tests pass there: `test_manhattan_cumret_coverage.py`,
`..._cumret_views.py` and `..._coverage_table.py`, 17 passed.

| # | severity | finding | test |
|---|---|---|---|
| C1 | medium (latent) | "G" is the gilt label and the gasoil root; the draft-root form of a gasoil ref reads as the gilt | strict xfail |
| C2 | medium | `rrr_changes` is a ratio series for chat 02, an event of ±1 for chat 03 | strict xfail |
| C3 | low (latent) | `unscheduled_cb_moves` events exist only through `with_unscheduled`, which nothing on the serving path calls | note |
| C4 | low | answers on roots outside the subscription (ALI, JB) do not say so, though the doc says they do | strict xfail |

## Checked and correct

- **LABEL_ROOTS** equals chat 02's `DRAFT_NORGATE_ROOTS` key for key, apart from the FX entries (03 maps those by
  `fx_pair`; all 28 agree) and the spreads. Master's ten were each checked against `instruments_draft.json`:

  | label | root | draft contract |
  |---|---|---|
  | G | R | ICE Long Gilt |
  | LGO | G | ICE Low Sulphur Gasoil |
  | CO | B | ICE Brent |
  | TY | ZN | CBOT 10-year note |
  | RX | FGBL | Eurex Bund |
  | DU | FGBS | Eurex Schatz |
  | XM | XT | ASX 10-year bond |
  | LCC | C | ICE London Cocoa |
  | LSU | W | ICE White Sugar No. 5 |
  | CN | CGB | Montreal Exchange 10-year Canada bond |
- **Sample against chat 02's converter.** All 35 non-characteristic `norgate_cumret` refs were compared, more than the
  ~30 master asked for: roots, legs and weights against `_driver_feature(col, DRAFT_NORGATE_ROOTS)`. They agree
  wherever 02 defines a feature:
  - `CC_minus_LCC_usd` = CC +1, C −1, FX_GBPUSD −1 (02's `feat:mlin`);
  - `cattle_feeding_margin` = LE 1, GF −0.6, ZC −0.4;
  - `HO_minus_LGO` = HO − G (gasoil), `RX_minus_G` = FGBL − R (gilt), `LSU_minus_SB` = W − SB, `CO` = B,
    `ZQ2` = ZQ2.

  Where 02 returns None, 03's answer matches `columns.py`: the ptd baskets, `oilshare` (SPREAD_ALIASES), and
  `HG_minus_ALI` (not in the subscription, see C4).
- **Characteristic roots.** All 497 characteristic refs resolve to the same root as 02's label map, and
  `basismom:<X>` resolves to `<X>_M1M2`, as 02's `fam_bxs` locates it.
- **Characteristic definitions** match 02's kernels, not only the names:
  - `w52`, `skew252/126` (population, all present), `beta252` (equal-weight basket, full rows), `rvol20`
    (annualised, ddof 1), `streak`, `ret5`;
  - `resmom` (W = 252: last 126 rows, slope from the 126 before), `idvol63` (ddof 1);
  - `coskew252`: ES moved by `driver_shift`, E[(r−μ)(m−μ_m)²]/(sd_r·var_m);
  - `turnover63`, `logoi`, `cgo` (Grinblatt–Han), `amihud` (×1e6, 21);
  - `abvol_ret` / `lowvol_ret` (2× / 0.5× of the mean over the 20 rows before);
  - `cover_ret` (NaN on the row after a roll).

  `inflbeta` and `downbeta` remain the queued views; `seas` is flagged `long_history`.
- **ptd_basket.** It matches 02's `_ptd_basket` and `fam_signed`: each leg's period-to-date log return from the last
  row of the previous month or quarter, an equal-weight mean per side, plus minus minus, and NaN if any leg is NaN.
  Each side is read with the traded domain's `driver_shift`.
- **Multi-leg availability.** The answer declares "known at the latest leg's settlement; each leg read at the traded
  domain's decision; never earlier than any input". That is 02's `driver_shift` rule. No value is computed here
  (runner-side), so there is nothing here that could look ahead.
- **unscheduled_cb_moves.** `event:unscheduled_cb_moves:move:direction@bank=<fed|ecb|boe|boc>` matches 02's
  event_window keys (`instruments: {fed: TY, ecb: RX, boe: G, boc: CGB}`). `vintages.unscheduled_moves` uses the
  meeting calendar as known the day before each decision. That is point-in-time.

## C1 (medium, latent): "G" is both the gilt label and the gasoil root

`LABEL_ROOTS["G"] = "R"` (the gilt), while the draft root of ICE gasoil is `G` (`LABEL_ROOTS["LGO"] = "G"`). It is
the only such clash. `panel_root` reads every string through LABEL_ROOTS before the draft:
- `norgate_cumret:ret5:LGO` → G (gasoil), which is correct;
- `norgate_cumret:ret5:G` → R (gilt), whether it was meant as 02's gilt label or as gasoil's draft root.

Chat 02 does send draft-root forms in instrument-keyed namespaces: `panel_ref` and `served_key`, as in
`ust_ret_since_foreign_close:R` in declared_series.json today. `write_served_snapshot` asks 03 for the panel_ref form
of every declared key. If the `norgate_cumret` characteristics enter declared_series.json, as this push prepares,
gasoil's refs would be sent as `...:G` and answered as the gilt. The family would be ranked on the wrong instrument,
in a different domain, without any error.

Latent: declared_series.json has no `norgate_cumret` key today (558 keys, none `norgate_cumret`).

Fix, one of:
- 02 renames the gilt label (for example `GILT`); or
- both sides fix instrument-keyed refs to label space only (02 never applies `panel_ref` to them); or
- 03 marks an ambiguous string and refuses it.

Test: `test_c1_no_label_is_also_another_instruments_root_unless_flagged`.

## C2 (medium): rrr_changes is a ratio series in 02 and a ±1 event in 03

Chat 02's batch_02 declares `rrr_changes` as "required reserve ratio of commercial banks per country (level after
each decision)". The hypothesis is `series_ts`, `transform: change`, thresholds 0.25/0.5/1.0 (ratio points),
`max_age_days`. 03 answers `event:cb_decisions:rrr_change:direction@country=XX`, whose value is the decision's
direction (±1).

02's converter puts every served name of kind series, derived or event into `DECLARED_NAMES` (hte_bundles l.78). So
the fam_series template would read the direction array as if it were the ratio:
- the "change" would be the difference of two directions (0 or ±2);
- thresholds meant for ratio points would apply to ±1 values.

The cb_decisions capture contract also declares attributes only for `policy_rate` and `meeting`. Neither `country`
nor `direction` is promised for `rrr_change`, so the filter `@country=XX` may match nothing.

Fix:
- serve the ratio level, either as a series from the decisions (`rrr_change` with a `ratio` attribute, served as
  a stepped series) or as captured series;
- or have 02 restate the hypothesis as an event_window;
- and add `rrr_change`'s attributes to the capture contract.

Test: `test_c2_rrr_changes_is_served_as_the_ratio_series_02_declares`.

## C3 (low, latent; note): derived events need a producer on the serving path

`unscheduled_cb_moves` events are derived (`vintages.with_unscheduled`), but nothing calls `with_unscheduled`.
`hte.declared.build` reads the EventTable it is given, so the name resolves but every row would be NaN, and the
family would never trade. The real screen does not wire `declared.build` yet (it refuses declared bundles), so
nothing is wrong today. The rule to write down is that the caller builds the table as
`with_unscheduled(event_table(...))` for every source in `DERIVED_EVENT_SOURCES`. There is no test because nothing
calls it yet.

## C4 (low): blocked legs are not named in the answers

COVERAGE_NEEDS_DEFINITION.md says roots outside the subscription (JB, ALI) and those awaiting the re-export are
named in the answers. They are not:
- `norgate_cumret:HG_minus_ALI` is a plain `panel` `diff` with an ALI leg;
- `TY_vs_world_mtd` has a JB leg, and nothing says either cannot be served.

The coverage table then counts them as resolved. Fix: add a `blocked` note per leg from 02's `NOT_IN_SUBSCRIPTION`
and `AWAITING_REEXPORT`. Test: `test_c4_an_answer_names_a_leg_outside_the_subscription` (2 cases).

## Nits (no test)

- COVERAGE_NEEDS_DEFINITION.md, basismom row: "(9 roots) | 9 | (i) for CL, ..., GC; KC is (ii)". The nine refs are
  02's U_CARRY9, which has no KC. The KC remark is about a root 02 does not declare.
- `corr63_ES_TY` is left to chat 02 to define, which is correct; columns.py has no definition.

## Confirm of 8aae75a8 (at 5fcf7140)

I ran my tests on 5fcf7140 with every xfail mark removed, and all pass.
- C1: `norgate_cumret:<char>:G` is read as the gilt label and carries `ambiguous`, which names the clash with
  gasoil's root.
- C2: `rrr_changes:XX` is unserved `not_captured`. The ratio level is declared and no free history is captured. The
  decisions remain the separate event, never mapped to this series.
- C4: a leg outside the subscription carries `blocked` (`NOT_IN_SUBSCRIPTION:ALI`) and a `blocked_detail`.

The test file here now follows 03's copy, with no marks.
