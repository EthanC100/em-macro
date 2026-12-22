# Core factors: the build (code only, not frozen)

Written 2026-12-22 by worker chat 01, at the master chat's request, for the forward recorder's freeze-night step
(U8). **Code only.** The definitions are the draft's ([drafts/CORE_FACTORS_DRAFT.md](drafts/CORE_FACTORS_DRAFT.md),
revised at f10cfbca, plus pending amendment C9-A1 in
[drafts/PROTOCOL_v4.0_NOTES.md](drafts/PROTOCOL_v4.0_NOTES.md)). Freezing them, and running them on real data, are
Ethan's decisions and are not done here. Nothing was read from real data, and no file guarded by the adoption
record was touched.

- **Code:** `manhattan/factors/core.py`.
- **Tests:** `tests/test_manhattan_core_factors.py`, on synthetic panels only.
- **The capture spec:** `python -m manhattan.factors.core spec` prints it as JSON.

## What it does

`factor_returns(window, spec, start, end)` returns one factor's daily net returns on the union of its markets'
sessions. Every input is read through a `manhattan.engine.pit.Window`, so the fence, or a sealed attempt, decides
what may be read. Nothing reads a file. `domain_specs(domain, markets, equity=...)` builds a domain's factors:
carry, trend, value, buy-and-hold, and `equity.bh` (ES) if the fifth factor is adopted. `hedge_names("em_rates")`
gives K2's four: FX carry, FX buy-and-hold, DM-rates carry, DM-rates buy-and-hold.

| draft rule | where |
|---|---|
| carry: front against next (futures), short-rate differential (FX); top third long, bottom third short, inverse volatility | `raw_weights`, `carry_signal` |
| trend: T01 (1, 3, 6 and 12 months, clipped and volatility-scaled), on complete months known at the decision | `raw_weights` (same formula as `factors.reproduce.trend_weights`), `monthly_returns` |
| value: AMP (2013): price `ln(mean 4.5–5.5y ago / now)`; yield, the 5-year change; PPP, minus relative CPI inflation; 66 months of history | `value_signal` |
| buy-and-hold: equal risk (commodities, DM rates); equal weight against the dollar (FX) | `raw_weights` (`bh_risk`, `bh_equal`) |
| decided at month end, filled at the first session after it that has a mark (E5) | `factor_returns` |
| each factor at 10% volatility on its own past net returns (E7's estimator) | `factor_scale` |
| K = 3 before value exists (no column of zeros) | `live_factors`; status `not_live` |
| a closed exchange is not held, and its change enters with its next mark (K4) | `factor_returns` |
| a missing mark leaves the day open, and the gap enters on the closing day; never moved or filled (K6, 3.1 §6.6) | `factor_returns`, `hedge_matrix` |

## What the tests check

- **Definitions.** For each one, a hand computation at a decision: carry terciles and their weights, value by
  price, PPP and yield, trend on complete months, buy-and-hold, and each live factor at about 10% volatility.
- **No look-ahead.** The point-in-time probe changes every stored value published after a cut-off and recomputes
  every factor. Every observation known by the cut-off stays bit-identical, and so do the decisions made by it. The
  observations published after the cut-off do change, which shows the tampering reached them. A positive control (a
  sizing rule that reads 10 days ahead) is caught by the same probe.
- **K = 3 to 4.** Value goes live after 66 months; before that it is `not_live` with no values. The live count goes
  from 3 to 4 on value's first live day.
- **Calendars.**
  - A market whose exchange is closed leaves the day closed.
  - A missing mark leaves the day open. The next day closes with span 2, and its value equals the sum of the two
    days of a panel without the gap.
  - The hedge matrix places each factor's observation on its own closing day, and has no value on a day without a
    session.

## Choices made in the code (for chat 04's review)

1. **Weights are held constant between fills**: no drift with prices. Within an open span, market contributions
   `w × r` are summed (additive accounting).
2. **E7's estimator** (half-life 20, at least 20 returns, cap 5) is applied at each monthly decision, not daily.
   This keeps factor turnover at one rebalance a month.
3. **Per-market sizing:** an EWMA with a centre of mass of 60 sessions (T01's 60/21 months, in days), at least 60
   returns.
4. **DM-rates buy-and-hold:** "equal duration-risk" is implemented as equal risk (inverse return volatility), which
   it approximates.
5. **FX buy-and-hold:** "equal weight long every currency against the dollar". Every FX market is expressed as long
   the foreign currency, so this is the dollar factor with its sign reversed.
6. **History:** value needs 66 months for every kind, yield included, so all markets enter value under the same
   rule. A cross-sectional factor needs at least 3 markets with a signal; each third holds `max(1, n // 3)` markets.
7. **Carry staleness:** a carry signal more than 92 days old at the decision is not used (monthly rates plus their
   publication lag).
8. **Costs:** `|Δw| × cost` at a fill, and `2 × |w| × cost` at a roll (both legs). The per-market `cost` is an input
   (the factor's average one-way cost, §2.5). FX defaults are 1.5 bp for G10 and 7.5 bp for EM. E11's impact
   model is not wired in here.
9. **The recorder's part.** Stopping a hedged series after more than 5 consecutive open days, and aligning the
   hedge across domains, belong to the recorder (chat 03). This module gives each factor's status, availability
   and span per day, and `hedge_matrix` for the alignment.

## For chat 03 (capture, C9 and C9-A1)

Inputs from 2020-01-01 onwards are captured by the sealed runner. Earlier history comes from the exploration-role
store.

| series | what to capture |
|---|---|
| `ret.{m}` | the excess return over the market's session, previous mark to mark (E9). A mark after a gap covers the gap. For FX: spot plus accrued carry, less dollar interest |
| `px.{m}` | nearest-contract settlement (futures); spot in USD per foreign unit (FX) |
| `carry.{m}` | futures: `(ln F1 − ln F2) × 12 / months apart`. FX: the short-rate differential, foreign minus US, with its publication lag |
| `y10.{m}` | the daily 10-year yield, where a free source exists |
| `cpi.{code}` | monthly CPI, one availability per vintage, including `cpi.US` |
| `roll.{m}` | optional: present on a roll session |

At a freeze, the hedge needs the last 756 sessions of factor returns on the family's calendar, ending at the last
pre-freeze session (at least 252). Before the first factor day, the inputs need:
- 66 months of levels for value;
- 12 complete months of returns for trend;
- 60 sessions of returns for sizing;
- 20 factor returns before a factor is live.
