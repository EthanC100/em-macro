# Review: chat 02's batch 8 (claude/m02-families @ 94eb0f7: B8-F290 to F297, R1 to R7)

Chat 04, 22 December 2026, at master's request. Structural checks only: no data and no returns were read.

Tests: `tests/test_manhattan_families_batch8_review.py`, three strict xfails (B8-1, B8-2, B8-7). They skip without
chat 02's modules. At 94eb0f7 each fails on its own assertion (checked with `--runxfail`). In
`tests/test_manhattan_families_batch7_review.py`, N2's mark is removed: it passes at 94eb0f7.

**Census at 94eb0f7:** 297 families, 386 hypotheses, 20,473 variants and 1,176,624 executables, unique, with no
identity duplicate. That is 1,137,024 plus batch 8's 39,600.

## Verdict

Batch 8 is mostly clean:
- every reference resolves;
- R2 (idiosyncratic volatility), R3 (coskewness), R5/R6 (position changes) and R7 (spread windows) are sound;
- R1 is distinct by construction.

Two findings should be fixed before freezing:
- **B8-1:** half of R4's grid is the trend horizon;
- **B8-2:** two cards cite a 2020 paper.

B8-7 is a latent lookup defect. Also: of the review's earlier findings, N2 is applied, but N1 (the overlap rule) and
N3 (the phantom guard) are **not yet**.

## Findings

**B8-1 (medium-high). R4 is short-term reversal only for the shorter look-backs.**
- B8-F293 ranks on `ret5`, the 5-row return. Its grid takes `lookback` in {1, 5, 10, 21, 42, 63} with the `level`
  transform. For fam_xs that transform is the **mean of the characteristic over the last `lookback` rows**.
- The mean of overlapping 5-row returns over L rows ranks like the (5 + L − 1)-row return. For L = 21, 42 and 63 the
  converted grid ranks markets on 25-, 46- and 67-row returns: one to three months, which is CF/1's trend class.
- With the family's sign "−", those grid points are a cross-sectional anti-momentum: a mirror of the trend factor.
  The forward hedge would remove most of it, so those executables mostly spend multiplicity.
- CF/1's new `ret(\d+)` rule checks only the characteristic's window (5), not the effective horizon after the
  transform.

**Fix:** pick one of:
- limit R4's look-backs to `5 + L − 1 < 21`, that is L ≤ 16 (for example {1, 2, 3, 5, 10});
- have CF/1 compute the effective horizon `window + lookback − 1` for return characteristics.

Test: `test_b8_1_short_term_reversal_stays_below_the_trend_horizon`.

**B8-2 (medium, rule). Two cards cite a post-2019 result.**
- B8-F294 and B8-F295, in both `batch_08.yaml` and BATCH_08.md, cite Kang, Rouwenhorst and Tang (2020, JF).
- The rule for economic cards is no post-2019 evidence. The mechanism (hedging pressure and the price of
  immediacy) has pre-2020 support:
  - De Roon, Nijman and Veld (2000, JF) on hedging pressure;
  - Bessembinder (1992, RFS);
  - the paper's own working-paper version (2014).

**Fix:** cite those, or drop the 2020 citation.

Test: `test_b8_2_no_card_cites_a_post_2019_result`.

**B8-3 (judgement). R1 residual momentum against trend after hedging.**
- `resmom` sums the last 126 rows of returns net of the equal-weight basket, with the slope estimated on the 126
  rows before. The converted grid keeps look-backs {1, 5}, so the signal is about 6-month residual momentum.
- The core trend factor is T01: time-series, per market, 1-12 months. Time-series momentum is cross-sectional
  momentum plus a market-timing part:
  - the basket residual removes the timing part;
  - the cross-sectional part remains.
- So R1 will load on the trend factor partly. After the ridge hedge that loading is removed, and what is tested is
  R1's residualisation on top of it.
- That is distinct enough for validity, and CF/1 is right not to exclude it, being structural. Expect R1's hedged
  signal to be weaker than its raw one. The card's kill condition ("after the core-factor hedge") states it
  correctly.
- No change asked. If master wants a number, it is measurable on synthetic data only: the correlation of resmom
  returns with a simulated T01 factor.

**B8-4 (fine). R3 coskewness.**
- `_coskew` computes the standardised coskewness `E[(r−μr)(m−μm)²] / (sd_r · var_m)` (Harvey and Siddique), which
  is not ES beta.
- ES comes from the equity domain, moved by `driver_shift(cache, "equity", dom)`: the same cross-domain timing rule
  as every other cross-domain driver. A window with a missing row on either side is NaN.
- The sign "−" (long low coskewness) matches the mechanism.
- One assumption: `cum[:, 0]` of the equity domain is ES, the domain's only root.

**B8-5 (fine). R5 and R6 against B1-F09.**
- B1-F09 is a series_ts **z-score** of the positions over 26-156 weeks, entering at |z| ≥ 1-2: crowding in the level
  class.
- R5 and R6 are 1-4-week **changes** with thresholds 0-0.2: flow, in the change class.
- NA/1 separates the classes, and the horizons do not overlap. Same sign ("−"), not mirrors, not near-aliases.
- Minor: confirm that the thresholds 0.02-0.2 are in the served series' unit (a share of open interest, not
  contracts). Otherwise every non-zero change passes.

**B8-6 (fine). R7's sign split.**
- The panel's `<root>_M1M2` columns are the same-contract returns of M1 minus M2, so long means front against next.
- B8-F296 is long into the heating season ("+", the spread strengthens). B8-F297 is short around the crop switch
  ("−", the old-crop premium collapses).
- Each sign follows from its card's mechanism, fixed before any data. The two cover different markets and anchors,
  so they are not mirrors.
- The anchors (`september_end_last_session`, `october_end_last_session`, `august_end_last_session`) convert.

**B8-7 (latent). `panel_ref` rewrites country-keyed refs.**
- `panel_ref` replaces a ref's last part with the label's Norgate root whenever that last part equals the label. It
  does this in every namespace, so `cb_policy_rate:US` for the T-bond (label US) becomes `cb_policy_rate:ZB`.
- Today that is harmless: `served_key` finds `:ZB` unserved and falls back to `:US`, which is right.
- **Census today:** I traced every reference.
  - 11 references take the fallback, all correct: `cot_tff` UST labels, `ust_ret_since_foreign_close` XM and CN,
    `cb_policy_rate:US`.
  - 423 take the root form, all correct: the last part is the instrument.
  - No reference resolves to another instrument's or entity's series.
- But the rule cannot tell an instrument code from a country code. In a country-keyed namespace, a label that is
  also a country code (US, CN for Canada's bond against China, CO for Brent against Colombia) is rewritten. If both
  forms were ever served, the root form would win and read the wrong entity. An instrument-keyed fallback could
  likewise land on a country's series.

**Fix:** a per-namespace rule: instrument-keyed (rewrite and fall back) or entity-keyed (never rewrite), taken from
chat 03's catalogue entry (`kind`, the `@country=` or `@root=` filter).

Test: `test_b8_7_a_country_keyed_ref_is_never_rewritten_to_a_root`.

## Master's checklist

- **CF/1 and NA/1:** no NA/1 pair and no CF/1 flag on the census at 94eb0f7.
  - N2 (FX own spot momentum through `h10_logfx`) is applied: its test passes.
  - **N1's overlap rule is not applied** (`na1_pairs` still uses Jaccard only), and N3's guard is not applied
    (`_characteristic` still falls through to skewness). Both tests still fail as expected at 94eb0f7.
  - B8-1 is a CF/1 gap of the same kind as N2: it reads the characteristic name, not the effective horizon.
- **R1:** see B8-3. Net of the domain basket, not of the core factors. Distinct by construction, partly exposed to
  trend, and the hedge removes that part.
- **R3:** correct timing (B8-4).
- **R4:** see B8-1. The window (5) is below the threshold, but the grid's look-backs are not.
- **R5 and R6 against B1-F09:** distinct (B8-5).
- **R7's sign split:** consistent (B8-6).
- **No post-2019 citations:** two, in B8-F294 and B8-F295 (B8-2). Every other card cites 2016 or earlier.
- **Every reference resolves:**
  - every row of batch 8 converts after the re-export, 15 of its 18 today (the rest await ZT and C);
  - every declared name batch 8 reads is served: 25 today, 29 after the re-export;
  - its characteristics (resmom, idvol, coskew, ret) are implemented.
- **`served_key()`:** never resolves the wrong root in the current census. Latent risk: B8-7.
