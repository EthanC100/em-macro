# Re-exporting the missing futures from Norgate (03-D23)

**Status:** DRAFT, 21 December 2026. Option (a) of 03-D23 was decided by master under Ethan's delegation on
2026-12-21. Ethan runs the export: it reads licensed data on the Norgate server. **Time:** about 1–1.5 hours, most
of it waiting.

**One command (23 December 2026):** steps 3-7 below are now `scripts/norgate_reexport.py`. See
`NORGATE_REEXPORT_ONE_COMMAND.md`; the manual steps stay here as the reference.

**Why.** The November export holds 28 of the instrument draft's futures and no US curve. The screen needs these:

| group | roots (Norgate symbol) |
|---|---|
| rates | ZT, ZF, ZN, ZB, ZQ (CBOT); FGBS (Eurex Schatz); CGB (Montreal); XT (`YXT`) and YT (`YYT`) (ASX) |
| commodity | ZO, DC, OJ, LBR (from September 2022); London cocoa C (`LCC`), white sugar W (`LSU`), robusta RC (`LRC`) (ICE Europe) |
| other | ES (E-mini S&P 500) |

**Not in the subscription, skipped.** Norgate's futures list does not carry these, and nothing replaces them: JB (OSE
10-year JGB; SGX's mini JGB is a different contract), ALI (COMEX aluminum), AH (LME aluminium, a cash series
only) and LBS (random-length lumber, before LBR). Norgate sells one Futures Package with no coverage tiers
(norgatedata.com, futures package and data content tables, read 21 December 2026).

The export script (`scripts/norgate_export.py`) now has these codes as the group `additions`, under Norgate's own symbols. A market Norgate
doesn't carry is written as MISSING in `coverage.csv`. It is never replaced by another market.

**Licence clock.** The Norgate subscription was bought in November 2026 for 6 months, so it ends about **5 May
2027**. On that date every export must be deleted, including the em-macro-data folders and their git history
(clause 21; `docs/infra/norgate_pipeline.md`). Run the real screen before then.

**Machine.** This runs on the `horizons-norgate` AWS Windows server, not on the iMac. Norgate Data Updater (NDU) runs
there and starts by itself at boot. The steps are those of `docs/infra/norgate_pipeline.md`, "Rerunning", with new
folder names. The server costs its normal hourly rate while it is on, so stop it at the end.

## Steps

1. **Start the server** (from your Mac, about 3 minutes):
   ```bash
   scripts/aws_server.sh start
   ```
2. **Check NDU over SSM.** Expect `True` and today's date:
   ```powershell
   & 'C:\Program Files\Python312\python.exe' -c "import norgatedata as nd; print(nd.status(), nd.last_database_update_time('Futures'))"
   ```
3. **Copy the current scripts** from main to `C:\horizons-norgate\`: `norgate_export.py` and, beside it,
   `norgate_export_check.py`, as in the November run (for example, base64 inside an SSM command).
Each SSM command runs in a new PowerShell session, so variables from one step don't carry over. Every command
below sets its own variables (`$py`, `$out`, `$meta`); paste each block whole.

4. **Export the additions**, about 20–40 minutes for 17 markets. This is an estimate: the November runs
   were not timed. Output: `C:\norgate-export\2026-12_additions\`.
   ```powershell
   $py = 'C:\Program Files\Python312\python.exe'
   $out = 'C:\norgate-export\2026-12_additions'
   Remove-Item -Recurse -Force $out -ErrorAction SilentlyContinue
   & $py -I C:\horizons-norgate\norgate_export.py all --markets additions --out $out
   ```
   The last table lists each market as OK, GAP or MISSING. GAP is normal for bond futures, which list fewer than
   12 months ahead.
5. **Export their metadata into its own folder**, about 5–10 minutes. Output:
   `C:\norgate-export\2026-12_additions_metadata\`.
   ```powershell
   $py = 'C:\Program Files\Python312\python.exe'
   $meta = 'C:\norgate-export\2026-12_additions_metadata'
   & $py -I C:\horizons-norgate\norgate_export.py metadata --markets additions --out $meta
   ```
6. **Check the export before pushing anything** (a minute; it prints PASS, or a FIX list in plain English):
   ```powershell
   $py = 'C:\Program Files\Python312\python.exe'
   $out = 'C:\norgate-export\2026-12_additions'
   $meta = 'C:\norgate-export\2026-12_additions_metadata'
   & $py -I C:\horizons-norgate\norgate_export_check.py $out --metadata $meta --markets additions
   ```
   Go on only after PASS. Each FIX line says what to re-run; re-run it, then run this check again. NOTE lines are
   fine: for example, LBR starts in 2022 because Norgate's own history does.
7. **Push both folders to em-macro-data** (only after step 6 printed PASS). Use step 4 of "Rerunning" in
   `docs/infra/norgate_pipeline.md`, running the `robocopy`, `add`, `commit` and `push` lines once per folder,
   with full paths (not `$out`, which that session doesn't have):
   - `C:\norgate-export\2026-12_additions` → `norgate\2026-12_additions`
   - `C:\norgate-export\2026-12_additions_metadata` → `norgate\2026-12_additions_metadata`

   About 5 minutes. **Never `/MIR` over the November folders** (`2026-11_futures`, `2026-11_financials`,
   `2026-11_metadata`): T20–T26 depend on them.
8. **Stop the server:**
   ```bash
   scripts/aws_server.sh stop
   ```
9. **Tell the master chat which markets came out MISSING.** Send the market codes and statuses from step 4's table
   only, with no prices. A MISSING ICE code may only need another spelling of the same contract;
   `all_markets.csv` in the folder lists Norgate's names for that.

## Then, on the iMac

```
git -C ~/data/em-macro-data pull
```

The real command (IMAC_SETUP.md step 7) gets one more folder and one more metadata file:

```
  --snapshot $D/2026-12_additions --retrieved "$(git -C ~/data/em-macro-data log -1 --format=%cI -- norgate/2026-12_additions)" \
  --metadata $D/2026-12_additions_metadata/metadata.csv \
```

Each root is read from whichever folder has it. Roots that are still missing appear in the report's `left_out`
list.
