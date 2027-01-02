# Coverage: chat 02's needs_definition references (chat 03, 22 December 2026)

Master's item: of chat 02's 1,462 references (snapshot `tests/data/chat02_refs_601d746.json`), 574 were answered
`needs_definition`. Grouped by key, then classified: (i) derivable now from what chat 03 serves, (ii) needs a new
free source, (iii) licensed or impossible. Regenerate the table with `python scripts/manhattan_coverage_table.py`.

| key | refs | class | now |
|---|---:|---|---|
| norgate_cumret (characteristics, 13 kinds) | 455 | (i) | panel: the root's cum view + `characteristic` (chat 02's XS_CHARS / OWN_CHARS definitions, `PANEL_CHARACTERISTICS`); coskew252 needs ES (equity domain); activity characteristics need volume and open interest; seas is long-history only (B7-F270) |
| norgate_cumret (two-root spreads `A_minus_B`) | 18 | (i) | panel view `diff`, legs +1 / -1 |
| norgate_cumret (single roots) | 11 | (i) | panel view `cum` |
| norgate_cumret (columns.py indices) | 3 | (i) | view `linear`: cattle_feeding_margin, oilshare, CC_minus_LCC_usd (GBP leg from H.10) |
| norgate_cumret (period-to-date baskets) | 3 | (i) | view `ptd_basket`: TY_vs_world_mtd, cmdty_vs_ty_qtd, ES_vs_TY_mtd |
| norgate_cumret:ZQ2 | 1 | (i) | the panel's ZQ2 spread root |
| norgate_cumret:basismom (9 roots) | 9 | (i) | the root's M1M2 spread column |
| norgate_cumret:corr63_ES_TY | 1 | (i) | view `corr` (63-row correlation of ES and ZN daily returns, each leg at its driver_shift), defined by chat 02 after this table was first written |
| em_fx_spot | 9 | (i) | panel fx_spot root (FX_USDxxx) |
| rrr_changes | 9 | not_captured | chat 02 declares the reserve-ratio LEVEL (a series); the decisions stay the separate event `cb_decisions:rrr_change` (country, direction), never mapped to the series (chat 04's C2); read only by EM-swap hypotheses |
| unscheduled_cb_moves | 4 | (i) | derived event (`vintages.with_unscheduled`) |
| rating_actions, rating_upgrades_ig | 34 | event name ready; history a manual capture (licence unchecked) | event, `capture: manual` |
| em_eurobond_dates | 5 | event name ready; manual capture (issuer press releases) | event, `capture: manual` |
| export_bans, mine_disruptions, tariff_events, lng_train_starts | 6 | event name ready; manual capture (outcome-blind collection rule, for Ethan) | event, `capture: manual` |
| hurricane_landfalls | 1 | (i) | event from NHC's as-issued public advisories (`calendar_adapters.nhc_landfalls`); HURDAT2 not used (revised best track) |
| record:dm_auction_dates | 1 | (i) since built | event `dmo_calendars:auction` from the Finanzagentur, UK DMO and MoF results files (REAL_DATA section 28) |
| record:em_auction_dates | 1 | manual capture (one site per country) | unserved `manual_capture` |
| em_real_5y | 9 | (ii)/(iii): no free official daily EM 5-year yield found | unserved `not_captured` |

Labels map to the vendor panel's roots by `source_catalogue.LABEL_ROOTS` (03-D2), adopted from chat 02's
`DRAFT_NORGATE_ROOTS` after checking each root against `instruments_draft.json`: G is the gilt (R), LGO is ICE
gasoil (G), CO is Brent (B), TY is ZN, RX is FGBL, DU is FGBS, XM is XT, LCC is C, LSU is W.

**Availability (no look-ahead).** Every panel value is computed runner-side from licensed settlements as known at
the decision; a multi-leg view is known only when its latest leg is, each leg read at the traded domain's decision
(hte_bundles.driver_shift). Each multi-leg answer lists its legs with their domains and says whether they cross
domains. Values never enter this repository.

**Still blocked by the panel, not by a definition:** roots awaiting the re-export (ZT, ZF, ZN, ZB, ZQ, CGB, FGBS, C,
W, RC, XT, ZO, DC, OJ) and roots outside the subscription (JB, ALI). The answers name them; chat 02's executable
counts decide what is servable today.

**Chat 02's path column** (its README, "Chat 03's coverage table"): the table's `path` column classifies each ref the
way chat 02's converter reaches it: runner characteristic, panel (one root or multi-leg), event, record calendar,
series, or `no HTE domain (03-D9)` for keys read only by EM-swap hypotheses (em_fx_spot, em_real_5y, rrr_changes,
and the EM-rates entities of ratings and eurobond dates). No ref on the servable path needs a definition.

**Chat 04's review (987e6985).** C1: refs travel in chat 02's label space; `AMBIGUOUS_LABELS` ({G}: the gilt label,
and ICE gasoil's draft root, reached by LGO) are read as labels and their answers carry `ambiguous`. C4: an answer
with a leg outside the subscription (JB, ALI) carries `blocked = NOT_IN_SUBSCRIPTION:<root>`, and the table's path
counts it as blocked. C3 (note): `unscheduled_cb_moves` events exist only through `vintages.with_unscheduled`, which
the serving path must call when it builds the event table.
