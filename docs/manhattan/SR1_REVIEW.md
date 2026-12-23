# Review: chat 02's served-subset rule SR/1 (claude/m02-families @ 8d790f2)

Chat 04, 22 December 2026, at master's request. Master asked whether the rule could read returns or create near-aliases.

Scope:
- `manhattan/families/hte_bundles.py`: `_sr1_subset` and `convert(..., served_subset=True)`;
- the `series_sets` hook;
- the README section on SR/1;
- `test_served_subset_rule_sr1`.

Nothing was run on returns. No protected path was touched.

Tests: `tests/test_manhattan_families_sr1_review.py`. W1 is a strict xfail, and it fails on 8d790f2 for the
stated reason (checked with `--runxfail`). The control passes on 8d790f2. Both skip on branches without SR/1.

## Verdict

**SR/1 reads no returns.**
- `_sr1_subset` and `convert` read only static tables: the panel layouts (root lists), the root map,
  `NOT_IN_SUBSCRIPTION`, `UNMAPPED`, and the catalogue's universes and signal kinds.
- `convert` never opens the panel. From `hte.data` it uses only `DOMAINS`.
- The rule's thresholds were chosen with coverage counts in view, not performance. That holds as long as no
  real-data screen output has been read; 03-D7 says none is read before the methodology is pre-registered.

**Aliases:** none today. Both layouts give zero duplicate HTE specs among the converted rows, and that is now a
control test. But the rule has no guard (W1) and has two lifetime and accounting gaps (W2, W3). Fix W1 to W3
before any screen runs with `served_subset=True`.

## Findings

**W1 (medium). There is no alias check.**
- A restricted universe can equal another universe of the same hypothesis. The HTE spec is built from the
  instrument mask, so both convert to the same spec under two universe identities: one strategy counted twice in
  `P_h` and in the screen.
- It is already a near miss. `U_DMXUS3~SR1` is [RX, G], which is exactly `U_RXG2`. Today only B3-F146, a spread,
  uses `U_RXG2`, so nothing collides.
- Probe: give B1-F16's hypothesis `U_RXG2` as an alt universe. Two rows convert with HTE spec `3331ba0f…`.

**Fix:** refuse the restriction, or reuse the existing universe id, when the kept set equals a universe the
hypothesis already declares. Also assert that a manifest has no duplicate `hte_spec`.

Tests: `test_w1_a_restricted_universe_never_duplicates_an_existing_one` (strict xfail) and
`test_w1_control_no_duplicate_hte_spec_in_todays_catalogue` (passes).

**W2 (medium). "Permanent" can stop being permanent.**
- "Not in subscription" is a subscription choice that Ethan can reverse.
- If JB were added, `U_DMXUS3` would convert in full while `U_DMXUS3~SR1` identities already exist. For a
  separable signal, the restricted executable is the RX+G part of the full one, so the two are a nested
  near-alias pair.
- The name `<U>~SR1` also does not say what was dropped. If the subscription changed the other way (another root
  dropped), the same name would stand for a different instrument set.

**Fix:**
- Name the restricted universe by its content, for example `U_DMXUS3~SR1-JB`, or give it a hash of the kept set.
- State what happens when the block lifts: either the restricted variant is retired, or the full universe is not
  added while the restricted one is enrolled.

No test: this is a rule decision.

**W3 (medium, accounting). Restricted executables are screened but not counted.**
- With `served_subset=True`, `convert` appends the restricted bundles to the HTE bundles.
- The README says these executables are "outside the 1,000,080 census until adopted".
- A screen run with the flag on before adoption would therefore screen executables that the multiplicity count
  (`N_S`, the census) does not include.

**Fix:** have the screen refuse SR/1 bundles unless the census includes them. Or keep `served_subset` off in
every screen entry point until adoption, with a test.

**W4 (low, rule design). Two kept instruments in a cross-sectional signal make a spread.** With two kept
instruments, a `series_xs` signal has `n_long = 1`: long one, short the other. That is a spread on the pair, the
case rule (a) excludes because "the legs are the hypothesis". It could also nearly alias a spread family on the
same pair; B3-F146 is `spread_ts` on [RX, G]. No case today.

**Suggestion:** require at least 3 kept instruments for `series_xs`.

**W5 (low). The permanence test matches prose.**
- `any(k in why for k in SR1_PERMANENT)` tests a substring of the free-text reason, both in `_sr1_subset` and in
  `convert` (where it reads the first blocking reason).
- A reworded reason would silently change what counts as permanent.
- LBS's reason is "not in subscription: … delisted". The code comment counts delisting as permanent; the README
  does not. Dropping an instrument because it died later is a survivorship-type choice informed by a post-fence
  event, if the restricted universe is screened on history.
- No SR/1 case drops LBS today.

**Fix:** decide from `root in NOT_IN_SUBSCRIPTION` (a structured set), not from text, and say whether delisting
counts.

**W6 (low, transparency). A second block is hidden.** B1-F15 on `U_DMXUS3` qualifies for SR/1, with (RX, G)
kept. But the restricted universe is blocked again by "anchor record:dm_auction_dates needs a record calendar".
The row keeps only "not in subscription", so the coverage table counts it under the subscription although, under
SR/1, the record calendar now blocks it. Record both: SR/1 applied, then the new reason.

## Checked and fine

- Rule (c): a temporary block (the re-export, an unmapped root) makes `_sr1_subset` return `None` and the
  universe waits.
- Rule (b): at least 2 and at least half of the universe are kept, with `n_long` trimmed to half of the kept
  set.
- A spread (`spread_ts`, B3-F152) is excluded, and a universe with only one root left (B1-F24) is excluded.
- With the default (`served_subset=False`), the published coverage (52.3% today) is unchanged. SR/1's 12,192 are
  counted separately.
- The `series_sets` hook adds the restricted universes' series to the declared choice list. It reads no data.
