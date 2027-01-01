# Core factors: a definition to freeze (DRAFT, for Ethan's decision)

**Status: an unprotected draft, not in force. Freezing it is Ethan's decision.** Written 2026-12-21 by worker chat 01 at
the master chat's request. It builds on the earlier proposal
[../CORE_FACTORS_PROPOSAL.md](../CORE_FACTORS_PROPOSAL.md) (session 5M, never adopted), keeps its principle, and makes
it concrete for the campaign's domains, data and execution rules. Protocol 3.1 §2.2 is not changed: its window, ridge
and cost term are restated here, not modified.

## In plain words (for Ethan)

- **What the hedge does.** Before each day, from the past only, it estimates how much of a strategy is "just carry,
  trend, value or holding the market". It subtracts that part, and the cost of holding the hedge. A family is then
  judged on what is left: what is new.
- **Why it matters now.** Until the factors are frozen, the forward recorder runs unhedged (`β = 0`, so the tested
  return is the raw return). A synthetic check, below, shows that this is not harmless. Families with no edge of their
  own but steady carry or trend exposure make money from those premia and slowly drift towards "Formally supported".
  With heavy carry-like exposure, **94 of 3,640 no-edge families reached it within ten years unhedged, and none
  hedged** (in a best case for the hedge: the true factors, constant loadings). Hedging also *speeds up* the families that do have an edge, because it removes the factor noise around
  them (Sharpe 2: median about 6.0 years hedged against 7.1–7.8 unhedged).
- **One rule follows.** A family's test is fixed when it is enrolled, so **a family enrolled unhedged stays unhedged
  for life**. The factors must therefore be frozen **before the first batch is frozen**, as 3.1 §2.2 already says.
  The recorder's unhedged running is acceptable only for families that are not yet enrolled.
- **Already decided** (master, under your delegation): the hedge uses factor returns through the day before, as 3.1
  §2.2 is written; no forward batch is frozen before the factors (v4.0 C9, rule 5).
- **What you decide: four questions, each with a recommended default.** You can answer **"accept all defaults"** in
  one line.

  | # | question | default |
  |---|---|---|
  | 1 | the factor set | **four per domain** (carry, trend, value, buy-and-hold; table 1); EM rates on FX and DM-rates carry and buy-and-hold |
  | 2 | value for futures and FX | **Asness, Moskowitz and Pedersen (2013)'s definitions** (§1, checked against the paper); needs 66 months of history |
  | 3 | an equity-market factor (ES buy-and-hold) as a fifth | **yes**: most macro strategies carry some risk-on beta that none of the four removes, and ES is in the export |
  | 4 | build the factor series from 2020 onwards in the sealed runner (start-up history and the live hedge; never displayed) | **yes**, under v4.0 C9 |

## 1. The factor set

3.1 §2.2 hedges against "the vector of core factor returns for the executable's asset class: carry, trend, value and
buy-and-hold". **The principle (kept from the earlier proposal): design no new signal.** Each factor is a sleeve whose
decision rule the repository already has, or a textbook one where none exists. Each is decided monthly and marked
daily. Each family is hedged on the four factors of its domain (`K = 4`, so the ridge stays well conditioned).

| domain (chat 02) | universe of the factors | carry | trend | value | buy-and-hold |
|---|---|---|---|---|---|
| **commodities** (and gold) | the liquid core of the Norgate roots: CL, B, HO, RB, NG, G; HG, AH or ALI, GC, SI, PL; ZC, ZW, KE, ZS, ZM, ZL, KC, SB, CC, CT, LE, HE, GF (24). Not DC, LBR, OJ, ZO (thin) | front against next, annualised: `(ln F₁ − ln F₂) × 12 / months apart` (the vendor panel's carry column); long the top third, short the bottom third | T01's rule: mean over 1, 3, 6 and 12 months of the clipped, volatility-scaled return, per market (the frozen T22 sleeve's commodity part) | **AMP (2013)**: ln( average price 4.5 to 5.5 years ago / price now ), on nearest-contract settlements (the paper says "spot price": the nearest contract is our proxy, a stated deviation); long the top third, short the bottom third | equal risk, long every market |
| **DM rates** | the bond futures ZT, ZF, ZN, ZB, FGBL, FGBS, FOAT, FBTP, R, JB, XT, YT, CGB (13) | front against next, as above (roll-down and financing in one number) | T01's rule | **AMP (2013)**: the 5-year change in the 10-year yield, where a daily 10-year yield exists in a free source (US: FRED DGS10). Elsewhere the price ratio of the 10-year future as for commodities, **a stated deviation** | equal duration-risk, long every market |
| **FX** (G10 and the EM pairs with an H.10 fixing) | EURUSD, USDJPY, GBPUSD, USDCHF, AUDUSD, NZDUSD, USDCAD, USDSEK, USDNOK; USDBRL, USDMXN, USDKRW, USDTWD, USDINR, USDTHB, USDZAR (16; H.10 noon rates, public) | v1.0's carry rule (`em_macro.systematic`, `use=["carry"]`): cross-sectional z-score of the short-rate differential, top/bottom third, inverse volatility; short rates monthly, with their declared publication lag | T01's rule on spot plus accrued carry | **AMP (2013)**: the 5-year change in purchasing power parity, ln( average spot 4.5 to 5.5 years ago / spot now ) minus the log change in foreign CPI relative to US CPI over the same period, CPI with its declared publication lag | equal weight long every currency against the dollar (minus the dollar factor) |
| **EM rates** (12 families) | no EM swap source exists (03-D9) | **FX carry, FX buy-and-hold, DM-rates carry, DM-rates buy-and-hold** (`K = 4`) | | | |

**EM rates: why four and not eight.** Their exposures are a currency leg and a rates leg. Carry and market direction
are the two exposures each leg reliably has, while trend and value of the other domains add little for these
strategies. Eight factors would need far more history for a stable ridge on families with short records. If a
source for EM swaps appears, EM rates gets its own four.

**Value: the paper's definitions, checked against its text** (Asness, Moskowitz and Pedersen, "Value and Momentum
Everywhere", *Journal of Finance* 68(3), 2013, p. 937). Commodities: "the log of the spot price 5 years ago
(actually, the average spot price from 4.5 to 5.5 years ago), divided by the most recent spot price". Currencies:
"the log of the average spot exchange rate from 4.5 to 5.5 years ago divided by the spot exchange rate today minus
the log difference in the change in CPI in the foreign country relative to the U.S. over the same period ... the
5-year change in purchasing power parity". Bonds: "the 5-year change in the yields of 10-year bonds". Their commodity
returns use "the most liquid futures contract, which is typically the nearest- or next nearest-to-delivery contract"
(p. 935–936). Their factors weight by cross-sectional rank (p. 939); here the top and bottom thirds are used, as in
the repository's sleeves. **History needed: 66 months** before a market's first value signal. With 2010 as the
window's start, value exists from mid-2015 on exploration dates, and every market enters value 66 months after its
own first date.

**Before a domain's value factor exists** (the first 66 months of its window, so on exploration dates until mid-2015
with 2010 as the start), the hedge runs with **`K = 3`**: carry, trend and buy-and-hold (and ES, if added), with
the ridge's `κ` computed for those three. Value is **not** entered as a zero column: a column of zeros adds nothing
to the fit but changes `κ = 0.1 · trace(C'C)/K` through `K`, which would make the shrinkage depend on a factor that
does not exist yet. From the first day value exists, `K = 4` and value's past returns enter the window only from that
day (the window does not reach back before it). The same rule holds for a market's own entry into a factor: a market
enters a factor's cross-section from its first signal, never with a filled value. Forward, every domain's value
exists from the start (2020 onward under C9), so the forward hedge always runs with all its factors.

**Default: add an equity-market factor**, E-mini S&P 500 (ES) buy-and-hold, added to every
domain as a fifth factor. Many macro strategies carry risk-on beta that none of the four names. The cost is a fifth
column in every hedge. Recommended: **add it**. ES is in the Norgate export, and the ridge copes with `K = 5`.

## 2. Exact construction (for every factor)

1. **Data.** Futures: unadjusted per-contract settlements through the vendor panel's point-in-time windows
   (SCREEN_EXECUTION_PREREG E2). FX: H.10 noon buying rates (FRED) and monthly short rates, each with a declared
   publication lag. Nothing else.
2. **Decisions.** Month end, on the research clock (E3), from values known at the decision (E4). Sizing: inverse
   60-day EWMA volatility per market, then the factor scaled to **10% annual volatility** on its own past returns
   (E7's rule).
3. **Execution.** As every executable: fill at the settlement of the first close strictly after the decision
   (E5, lag 1).
4. **Contracts and rolls.** E8: hold the contract with the earliest notice date more than 5 weekdays away. Returns
   are same-contract settlement changes (E9). Both legs of a roll are charged.
5. **Costs.** E11's model at multiplier 1 (spread, slippage, fees; impact at the factor's notional). FX: half-spreads
   1.5 bp G10, 7.5 bp EM (chat 03's defaults). `cost_k` in §2.2's formula is the factor's average one-way cost per
   unit of notional traded, frozen with the definitions.
6. **Daily marking.** The factor's return of day `t` is its positions' mark-view return over day `t`. It is
   **known on the day its mark is known**: row `t` plus the domain's mark shift.
7. **Identity.** Each factor is code plus parameters, hashed into the batch manifest. Its daily series is
   recomputable, never edited. A built series from licensed prices is licensed data and stays in em-macro-data or
   on the iMac (hard rule 7); only its hash is public.

## 3. The hedge (3.1 §2.2, as written)

```
β_{x,t−1} = argmin_β Σ_{u = t−L_β}^{t−1} ( r_{x,u} − a − β' C_u )² + κ ‖β‖²,   L_β = 756 (at least 252), κ = 0.1 · trace(C'C)/K
X_{x,t}   = r_{x,t} − β'_{x,t−1} C_t − Σ_k |β_{k,t−1} − β_{k,t−2}| · cost_k
```

**The window ends at `t − 1`, as 3.1 writes it** (decided by master, 2026-12-21, after chat 04's review). `β_{t−1}`
uses only returns through `t − 1`, so it is a function of the past whatever day each return is marked. The forward
recorder evaluates every period after the fact, once its marks are known. This is also what the recorder and the
simulation of D11 already do. (A more conservative window ending at `t − 1 − max(m_factor, m_exec)` was considered.
It is **not adopted**: it costs a few rows of history and changes no validity property.) The start-up history before
a freeze comes from sealed captures (v4.0 C9).

**Days across domains.** Each factor and each executable has its own calendar: futures on their exchanges' sessions,
FX on H.10 fixing days (no fixing on US holidays). The hedge runs on the **union weekday calendar**. On a row where
a factor is not marked (its markets closed, or no H.10 fixing), that factor's return is not yet known: the period
stays open for the executables hedged on it. When the mark arrives, the factor's return over the gap enters with
it, under 3.1 §6.6's gap rule. A factor's return is never moved to another day's row, and never filled.

## 4. Missing data: fail closed

- **An exchange-closed market is not held that day**: zero weight, and its price change enters with its next mark.
  A factor's return for a day exists only if every market it holds that day has its mark. Otherwise the day stays
  **open**, as 3.1 §6.6 does for a strategy's own gap: when the marks return, the return over the gap enters as one
  observation. It is never filled with zero and never dropped.
- Open days are counted on the **union calendar** of the factor's markets.
- More than **5 consecutive** open days for a factor **stop** the hedged series of every executable hedged on it. The
  recorder records the observations as missed. It **never falls back to `β = 0`** or to fewer factors.
- **Restart.** When the factor's data return, its return over the whole gap enters as one observation (3.1 §6.6),
  the stopped hedged series resume from that observation, and the hedge `β` is re-estimated by the usual rule on the
  window that now includes it. No observation of the gap is dropped or imputed, and the test processes continue.
  They are not restarted.
- A market that stops trading leaves the factor at its next rebalance, by the rule in force. No discretion.
- A factor whose definition cannot be computed at a month end (for example, fewer than 60% of its markets with a
  decision value) holds its previous positions. A second consecutive failure stops it, as above.

## 5. Simulation note (exploratory; synthetic; seeds 100,000 and up)

`scripts/manhattan_dev/core_factor_hedge_sim.py`; results in `results/manhattan_sim/exploratory/core_factor_hedge_*.json`.

**Set-up.** About 190 families enrolled at once (the dry run's count) and four factors with premia (annual Sharpe
0.5, 0.4, 0.2, 0.3). Each family loads on the factors (moderate: about 40% of its variance; heavy: twice the loadings,
carry-dominated). Noise: serially correlated (φ from −0.1 to 0.2), varying volatility, t(4) shocks. Eight families
have a true edge on top. The forward test is 3.1's weekly e-process, e-LOND, `N_F = 300`, equal split, ten years,
run on the same families **unhedged** (`β = 0`) and **hedged** (the rule of §3). 20 replications each.

| | moderate, unhedged | moderate, hedged | heavy, unhedged | heavy, hedged |
|---|---|---|---|---|
| no-edge families reaching "Formally supported" in 10 years | 5 of 3,640 | **0** | **94 of 3,640** | **0** |
| V5: no-edge components whose tracking wealth reaches 20 / 100 (limits 6%, 1.5%) | 5.9% / 1.4% | 0.8% / 0.2% | **11.9% / 4.5%** | 0.7% / 0.1% |
| mean forward Sharpe of the no-edge families | 0.21 | 0.02 | 0.29 | 0.06 |
| edge Sharpe 2: confirmed in 10 years (median years) | 28 of 40 (7.1) | **30 of 40 (6.0)** | 24 of 40 (7.8) | **32 of 40 (6.2)** |
| edge Sharpe 1: confirmed in 10 years | 4 of 60 | 6 of 60 | 10 of 60 | 8 of 60 |

**Reading.**
- **Validity.** Unhedged, a family's tested return carries the factor premia, so 3.1's null (mean at most zero) is
  false for families with no edge of their own. The forward test then does what it should: it eventually supports
  them, for the premia. **Hedged, most of the premium is removed:** the residual mean forward Sharpe of the no-edge
  families is 0.02 (moderate) and 0.06 (heavy), not exactly zero, because of the ridge's shrinkage and estimation
  noise. V5 falls back well inside its limits. This is a **best case for the hedge**: it hedges on the true factors,
  with loadings constant over time. Real factors are only approximations of what a strategy loads on, and loadings
  drift, so the real residual will be larger.
- **Power.** Hedging removes factor variance around a true edge, so confirmation comes sooner: about 1 to 1.6 years
  sooner at Sharpe 2.
- **Route A's simulated criteria are not affected.** The simulation worlds generate hedged returns directly, so route
  A's checks already describe the hedged test. Freezing these factors needs no re-run. What it changes is whether
  the real forward test means "new" rather than "made money".

## 6. Decisions

**Decided by master under Ethan's delegation (validity):**
- the hedge window ends at `t − 1`, as 3.1 writes it (§3);
- no forward batch is frozen before the core factors (v4.0 C9, rule 5);
- the missing-data, restart and day-alignment rules of §3 and §4.

**Ethan's freeze decisions** are the four in the summary table at the top, each with its default.
