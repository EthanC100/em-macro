# Review: chat 01's core-factor code (claude/m01-sim-recovery @ c7046542, code 6846a18d)

Chat 04, 22 December 2026, at master's request. Scope:
- `manhattan/factors/core.py`;
- `tests/test_manhattan_core_factors.py`;
- `docs/manhattan/CORE_FACTORS_BUILD.md`, whose list of choices made in code is the checklist.

Checked against `CORE_FACTORS_DRAFT.md` at f10cfbca, AMP (2013) as the draft quotes it, and C9-A1. The code was read
in a worktree at c7046542, because it is reverted off the branch tip. Synthetic data only.

Tests: `tests/test_manhattan_core_factors_review.py`, three strict xfails (C1-C3). It skips where
`manhattan.factors.core` is absent, which includes this branch. At c7046542 each fails on its own assertion
(checked with `--runxfail`). Chat 01's 16 tests pass.

## Verdict

The definitions match the draft and the paper. The point-in-time probe is real, and the capture spec matches C9-A1.

Three defects should be fixed before the factors are frozen:
- **C1:** a live factor that cannot be computed silently reports zeros;
- **C2:** a market that stops trading keeps its factor open for ever, which stops every hedge on it;
- **C3:** DM-rates value mixes units.

C4 is an interface point for chat 03's recorder. C5 and C6 are small.

## Findings

**C1 (high for the hedge). A factor that cannot be computed goes flat and reports exact zeros.**
- `raw_weights` returns `{}` when fewer than `MIN_MARKETS = 3` markets have a signal. The factor then holds nothing
  for the month, and every day closes at exactly 0.0 as a live, closed observation.
- Probe: four of six markets stop publishing carry after June 2014. Every one of the 544 closed carry days after
  December 2014 is 0.0.
- Those zeros enter the hedge regression as real returns. They flatten β, and the factor's own volatility scaling
  then runs on a stale history.
- The draft (§4) says otherwise:
  - a factor that cannot be computed at a month end ("fewer than 60% of its markets with a decision value")
    **holds its previous positions**;
  - a second consecutive failure **stops** it;
  - it is never filled with zero.
- The code also uses a floor of 3 markets where the draft uses 60%. With 24 commodities, 3 signals make a
  1-long, 1-short "factor".

**Fix:** the draft's rule. Below 60%, hold the previous weights. At the second consecutive failure, stop: the
status the recorder treats as a stop, never zeros.

Test: `test_c1_a_factor_that_cannot_be_computed_never_reports_zeros`.

**C2 (high for the hedge). A market that stops trading never leaves the factor.**
- `market_vol` and `raw_weights` take every return ever known, so a market with no new marks keeps its old
  volatility and its weight at every later rebalance. (`bh_equal` checks only that some return exists.)
- If its sessions continue (the exchange's calendar does not know the contract died), the market is owed a mark on
  every session, and the factor stays **open for ever**.
- Probe: A4's returns stop after June 2014. Every one of the 609 later days is open, and A4 is still in the last
  decisions' weights. Under draft §4 that stops every executable hedged on the factor after 5 open days.
- The draft says "a market that stops trading leaves the factor at its next rebalance".

**Fix:** at a decision, drop a market whose last known mark is older than a stated limit (for example 5 of its
sessions). Its absence then also leaves the day closed.

Test: `test_c2_a_market_that_stops_trading_leaves_at_the_next_rebalance`.

**C3 (medium). DM-rates value ranks a yield change against log price ratios.**
- ZN is valued by the 5-year change in the 10-year yield, and the other 12 bond futures by
  `ln(mean price 4.5–5.5 years ago / price now)`. Both are in one cross-sectional ranking.
- A yield change in decimals (±0.02) and a log price ratio (±0.1) are different units. FRED's DGS10 is in per cent,
  which makes it ±2, and the capture spec does not pin the unit. So ZN sits in the middle third, or always in an
  extreme third, for a units reason.
- The paper ranks bonds by yield change *within* a set where all are yield-valued.
- Probe: rescaling ZN's yield from decimals to per cent changes the factor's weights.

**Fix:** pick one of:
- put both kinds in one unit: the yield change times a stated modified duration, which is about the price ratio;
- rank within each kind;
- value ZN by price ratio as well. That removes the stated deviation's asymmetry.

Also pin `y10`'s unit in the capture spec.

Test: `test_c3_dm_value_does_not_depend_on_the_yield_units`.

**C4 (medium, interface for chat 03). `hedge_matrix` does not tell "not live" from "open".**
- Both give NaN with `closed = False`. Chat 03's `eprocess_record.hedged` treats a row with any non-finite factor as
  unrecorded, and makes the hedged return NaN.
- So if the recorder passes a not-yet-live factor's column (value in the first 66 months, or ES added later), every
  row is "missing": β stays 0 and every executable's day is open. `live_factors` exists, but nothing forces its use.
- At a K change inside the 756-session window (3 to 4), a regression that drops rows with any NaN keeps only the
  rows after the change. β is then 0 until 252 rows with all four exist: about a year unhedged on a K change.
- On forward dates value is live long before any freeze (it starts in mid-2015), so this bites in simulations and
  at a later K change, for example a fifth factor.

**Fix:** `hedge_matrix` should return a live mask, or only the live columns. The recorder's rule for a K change
should be stated: regress on the factors live at `t − 1` over the rows where those are all closed.

No test here: it depends on the recorder's interface.

**C5 (low). The 92-day carry staleness is one rule for two kinds of series.**
- 92 days fits monthly short rates with their publication lag (FX carry).
- Futures carry is a daily settlement series: a 92-day-old futures carry means the capture has broken, and it
  should not be used.

**Fix:** a staleness limit per kind, for example 5 sessions for futures and 92 days for monthly rates. No test.

**C6 (low, disclosure). `FactorSeries.decisions` holds every market's weight and the scale at each decision.**
- The module writes nothing, so nothing is public today.
- But after the fence, those weights are functions of licensed post-fence prices, and they would reveal the
  factor's positions.
- Seal the audit log with the factor series, or keep it out of anything the recorder writes. The draft (§2.7) says
  only the series' hash is public.

## The checklist (BUILD.md's choices, and master's points)

- **Definitions against the draft and AMP (2013): match.**
  - Carry: terciles at inverse volatility. A cross-sectional z-score, as in v1.0's FX rule, gives the same terciles.
  - Trend: T01 on complete months, as `reproduce.trend_weights`.
  - Value:
    - price `ln(mean 54–66 months ago / now)`;
    - PPP subtracts foreign minus US CPI inflation over 60 months of known CPI. The sign is right with spot quoted
      in USD per foreign unit.
    - yield `y_now − y_5y_ago`, positive when the bond is cheap. The sign is right; the units are C3.
  - Buy-and-hold: equal risk (commodities, DM rates) and equal weight (FX). DM-rates "equal duration-risk"
    approximated as equal return risk: stated choice 4, acceptable.
  - The 66-month entry for every value kind is stated choice 6, conservative for yield.
- **PIT probe: non-vacuous.**
  - It tampers with every value published after the cut-off.
  - It requires bit-identical closed values known by the cut-off, and identical decisions up to it, and it checks
    more than 500 values.
  - It asserts that the tampering reached later values.
  - It has a positive control: a sizing rule that reads 10 days ahead is caught.
- **K = 3 to 4: no zero column in this module.** Value is `not_live`, with NaN, until it is live, and
  `live_factors` counts 3 and then 4. Zeros do appear through C1, and the recorder must use the live set (C4).
- **K4 and K6: correct.**
  - A closed exchange is not held, and its move enters with its next mark.
  - A missing mark leaves the day open. The closing day carries the sum, with `span = 2`; nothing is moved or
    filled (tested).
  - The fill waits for the market's own mark (E5, lag 1).
  - C2 is the one gap: a market that never marks again.
- **E7 scaling: correct as stated** (choice 2).
  - 10% over the EWMA volatility of the factor's own unscaled net returns, half-life 20, at least 20 returns, cap 5.
  - Only days with a position count.
  - It is applied at each monthly decision, from returns known at it.
- **Stale carry, 92 days:** implemented on the period date (`t − p[-1]`). See C5.
- **Capture spec against C9-A1: matches.** 756 sessions, at least 252, on the family's calendar, ending at the last
  session strictly before the freeze day. Captured from 2020-01-01. The input history before the first factor day
  is listed: value 66 months, trend 12 months, sizing 60 sessions, scale 20 returns.
- **Leak to anything public: none in this module.** It reads only through a `pit.Window` and writes nothing. The
  `spec` command prints only the capture spec. Keep the decisions log sealed (C6). The factor series themselves are
  licensed-derived and post-fence: only their HMAC digest belongs in the freeze record, as chat 03's `factors_sha256`
  already does.
