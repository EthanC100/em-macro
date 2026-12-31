# Re-export day checklist (chat 04, 23 December 2026)

When Ethan says "re-export pushed", run these in order. Stop at the first failure and send it to master. Nothing is
frozen, registered or dispatched by any step. Owners are in brackets.

**0. Inputs (03).**
- [ ] The new Norgate export has landed in the private store as Ethan pushed it. Record its manifest hash.
- [ ] The re-export holds the roots on master's list: ZT ZF ZN ZB ZQ CGB FGBS XT YT C W RC ZO DC OJ.
- [ ] The re-export also holds the spreads: TY_M1M2 FV_M1M2 US_M1M2 DU_M1M2 ZQ2.
- [ ] Nothing in the 2026-11 export changed except additions. The roots present before (24 commodity, 4 European
      bond, ES) have bit-identical history.

**1. Panel layout (03).**
- [ ] Replace `POST_REEXPORT_LAYOUT` (02's draft in `hte_bundles.py`) with the real layout read from the delivery.
      Every draft root must be present in the same domain. Report any extra or missing root, by name.
- [ ] For each new root, record its first and last session and its gaps against the vendor calendar. Check the
      starts against `instruments_draft.json`: no root may start after 2010-01-01 unless the draft says so. Check that
      ZQ2's nth-contract roll matches columns.py (first session of each month).
- [ ] Rebuild the panel through the PIT windows. Every new root passes the vendor-layout guard, and the feature and
      mark shifts are unchanged.

**2. Served refs (03, then 02).**
- [ ] Rerun `scripts/manhattan_coverage_table.py`. The R bucket of BLOCKER_LEDGER.md must empty: every R root is
      served. The S and E buckets must not change, except JB, which stays S and is now the remaining block on its rows.
- [ ] 02 runs `write_served_snapshot(<03 commit>)` and commits `served_refs.json`, naming 03's commit.

**3. Re-conversion (02).**
- [ ] Rerun the census with the real layout. Record the totals, `screened.executables` and both
      `executables_sha256` values.
- [ ] Rerun `reexport_readiness()`. Its "blocked only by re-export" set must now be empty.
- [ ] Regenerate the screened map for chat 01's `census_check`, and run `census_check`. It must pass.

**4. Assertions (04 reviews, with numbers).**
- [ ] **Coverage delta.** Converted executables move from the 2026-11 count toward 02's projection of 948,192 of
      1,176,480 (80.6%; master's ~82%). They must land within ±2 percentage points. Every shortfall is attributed to
      a named root or ref.
- [ ] **No identity drift.** Every executable converted before the re-export keeps its `AX-`/`XB-` id and its
      bundle hash. The only changes allowed are additions; a changed id for an already-converted executable is a stop.
      Diff the two id lists.
- [ ] **No look-ahead regression.** Rerun the point-in-time probes:
  - `tests/test_manhattan_lookahead_audit_03.py`, the cumret views and the forward-capture review;
  - the vendor-panel tamper probe: change every value after a cut-off and recompute; decisions before the cut-off
    must be bit-identical, now with the new roots included.
- [ ] **Calendars.** New rates roots on their exchange calendars (CBOT, Montreal, Eurex, ASX). Any cross-domain
      family uses `driver_shift`, and no new root is read before its own close.
- [ ] **Full suite** green on the merged state, run with `set -o pipefail` or no pipe (hard rule 15).

**5. Review (04).** A short note to master containing:
- each assertion above, with its number;
- the identity diff summary;
- any root whose history start or gaps change a family's eligible window;
- the families newly in the screen, ranked by executables.

Re-check NA/1 and CF/1 on the newly converted families: new roots can create near-aliases, such as ZN against the
existing rates, and core-factor replicas, such as US-curve carry and trend.
