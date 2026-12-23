# Review: chat 02's batch 7 and the NA/1 / CF/1 checks (claude/m02-families @ fb4a3ec)

Chat 04, 22 December 2026, at master's request. Scope:
- `batch_07.yaml`, `BATCH_07.md` and `BACKFILL_PROPOSAL.md` §9;
- `manhattan/families/distinct.py` (NA/1, CF/1), from e7ef4f7;
- the converter changes for batch 7.

Served names were checked against chat 03's tip, claude/m03-data-fills @ 0a35963. Structural checks only: no data and
no returns were read.

Tests: `tests/test_manhattan_families_batch7_review.py`, three strict xfails (N1-N3). They skip without chat 02's
modules. At fb4a3ec each fails on its own assertion (checked with `--runxfail`).

## Verdict

**Batch 7 is clean:**
- no post-2019 evidence;
- every parent resolves;
- B7-F270 is out of the screen;
- every new reference resolves to a served name or an implemented characteristic.

**NA/1 and CF/1 are structural**: they read only the catalogue, with no data. Each has a gap that lets a
near-alias or a core-factor replica through: N1 and N2. Neither is used by anything in batch 7 today.

## Findings

**N1 (medium). NA/1 misses nested universes.**
- NA/1 flags a pair when the instrument sets have Jaccard ≥ 0.5. A hypothesis whose universe sits inside a larger
  one with the same driver scores below that as soon as the larger set is more than twice the size. Four bonds
  inside nine: 0.44.
- For a per-market signal (series_ts and windows), the larger hypothesis holds every position of the smaller one,
  which makes them near-aliases.
- Probe: a copy of B3-F185's abnormal-volume hypothesis on nine bonds, containing all of U_UST4, is not paired with
  B3-F185.
- Today's census has partial cases below the threshold, with one root shared out of two:
  - B7-F261 (child of B1-F46);
  - B7-F262 (child of B2-F99);
  - B7-F287 (child of B3-F185), which also trades TY, a market of its parent.

**Fix:** flag on the overlap coefficient `|A ∩ B| / min(|A|, |B|) ≥ 0.5`, as well as on Jaccard.

Test: `test_n1_a_nested_universe_with_the_same_driver_is_a_near_alias`.

**N2 (medium, latent). CF/1 sees trend only in `norgate_cumret` references whose label is the root.**
- The rule looks for core-factor characteristic names in the middle of `norgate_cumret:<char>:<root>`, and for
  own-return trend in `norgate_cumret:<label>`.
- FX hypotheses read spot through `h10_logfx:<ccy>` and `h10_logfx:<char>:<ccy>`. Neither is checked. An FX series_ts
  on each currency's own H.10 change over 21-126 sessions is FX trend (T01 on spot), and it passes. So would a
  `h10_logfx:lhr:<ccy>` (FX value).
- Nothing in the census uses these today. B3-F170 reads its own H.10 change at 1-5 sessions, which is reversal,
  correctly not trend.

**Fix:** apply the same checks to `h10_logfx` references (own change; characteristic names), and treat "own" as
"the reference names the traded instrument" rather than "the label equals the root".

Test: `test_n2_fx_own_spot_momentum_is_a_trend_replica`.

**N3 (low, phantom guard). `_characteristic` computes skewness for any name it does not know.**
- After the activity names, `streak`, `rvol`/`beta` and `w52`, the function falls through to the skewness code
  whatever `char` is.
- Every name in use today has its own branch: skew, w52, beta, turnover, logoi, cgo, amihud, rvol, streak,
  abvol/lowvol and cover, all checked. But a new or misspelt name would silently be skewness. That is B4-F200's
  phantom, in another form.

**Fix:** raise on an unknown name.

Test: `test_n3_an_unknown_characteristic_is_refused_not_computed_as_skew`.

**N4 (judgement, for master). `em_real_5y` as a cross-sectional level in EM rates (B2-F85, registered).**
- Ranking EM bonds on their real 5-year yield is close to EM rates carry, which CF/1 lists as a core-factor class
  for `em_rates_daily`.
- CF/1's carry-level list has only `cb_policy_rate`, `rate_diff_2y` and `short_rate_diff`.
- Decide whether a real-yield level belongs to it. If it does, B2-F85 is a registered replica, to report and not
  to drop (as 02-D21 does for NA/1).

**N5 (judgement, low). NA/1 compares only signals of the same kind.**
- A series_ts and a series_xs on the same driver and the same universe are never compared. Example: B1-F33's two
  hypotheses on `cot_disagg:pm:<own>`, registered.
- The cross-sectional rank removes the common component, so the pair is less close than two series_ts. Listing such
  pairs for a look costs nothing.

## Master's checklist

- **CF/1 and NA/1 are structural:** yes. They read the catalogue only: signal kind, references, transform, grid
  look-backs and universes. No data or returns. Gaps: N1, N2, and N5 as an option.
- **No economic card relies on a post-2019 result:** confirmed.
  - `BATCH_07.md` and `batch_07.yaml` contain no year after 2019.
  - The latest citation in the cards is from 2016: Keloharju, Linnainmaa and Nyberg in the JF, and Malkhozov et al.
    in the JFE.
  - The only post-2019 years in BACKFILL_PROPOSAL are this month's dates and the data note.
- **`parent:` families:** every parent resolves to a family of an inherited batch, a check that
  `catalogue.validate` enforces. Parts A and C have parents; part B has none.
  - The parents of B7-F261 and B7-F262 are B1-F46 and B2-F99. Both are SR/1-refused, so they never run, and their
    children share only HG with them.
  - B7-F287 ports B3-F185's characteristic to new bonds but keeps TY, one of the parent's markets (see N1). Dropping
    TY from U_DM10Y7 for this family would make it a clean port.
  - A note for accounting: a parented family is still a separate family for e-LOND (its own γ). That is right for
    validity. A reported claim about "the mechanism" should count parent and child once.
- **B7-F270 is excluded from the HTE screen input:** yes, but only incidentally. Its rows are unconverted because
  `seas` is not a served characteristic on any of its three universes. The decision (02-D24: keep it in the census
  as "long-history engine", not HTE-servable) is in the README, not in the converter. If `seas` were ever added to
  `XS_CHARS`, it would convert, and through N3 it would compute skewness.

  **Fix:** a converter exclusion keyed on 02-D24, such as a `LONG_HISTORY = {"B7-F270"}` set with that reason.
- **Every new reference resolves:**
  - All 24 declared names that batch 7's converted bundles read are served at 0a35963, under the same names: 22
    series and events before the re-export, 24 after.
  - Every characteristic is an implemented one.
  - The FX spot characteristics (w52, skew252, beta252 on `U_H10_14`) are computed on 03's fx panel, whose returns
    are oriented long the foreign currency for every pair (`vendor_panel`: `usd_quote`). So `FX_USDJPY` and
    `FX_EURUSD` rank consistently.
  - No phantom today. N3 guards the next one.
