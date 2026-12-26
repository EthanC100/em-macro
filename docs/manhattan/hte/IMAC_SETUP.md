# Setting up the iMac for the real-data screen

**Status:** DRAFT, 21 December 2026. This is a plain-language version of REAL_DATA.md §6 and §6.1. The iMac is the
host and AWS is the overflow (03-D3). Both were decided by master under Ethan's delegation on 2026-12-21.

**What this does.** It runs the historical HTE screen on your Norgate data. The run stays on your iMac, because
licensed prices must never reach the public repository, a pull request, GitHub Actions or a cloud Claude session.
Only a short report (counts, hashes, timings) comes back.

**What stays yours.** These three steps stay with you, and nothing real runs until they are done:
- the switch commit (step 6);
- the review of the instrument file (03-D2, with ETHAN_CHECKLIST_03.md);
- freezing the execution rules (SCREEN_EXECUTION_PREREG_DRAFT.md).

The rehearsal in step 5 needs none of them.

## Steps and rough times

| # | step | time |
|---|---|---|
| 1 | Install the tools | 15 min |
| 2 | GitHub token, kept in Keychain | 10 min |
| 3 | Clone the two repositories | 5 min |
| 4 | Make the private folders | 2 min |
| 5 | Rehearsal (synthetic data, no approvals) | about 25 min, unattended |
| 6 | Your switch commit (when ready) | 15 min |
| 6b | Capture spot FX (public, needs the network) | about 15–30 min, unattended |
| 7 | Real run | about 25 min at 20,000 candidates; about 12 h at 1,000,000 |

### 1. Install the tools

1. Install the Xcode command-line tools: `xcode-select --install`. This gives you git.
2. Install Python 3.12 from python.org, the macOS installer. Version 3.12 matches the tests workflow.
3. Create the environment:
   ```
   python3.12 -m venv ~/venvs/em-macro
   ~/venvs/em-macro/bin/pip install -r ~/code/em-macro/requirements.txt
   ```
   Run this after step 3, once the code is cloned.

   `requirements-manhattan-runner.lock` is pinned for Linux, so on the Mac use `requirements.txt`. The screen needs
   only NumPy and the standard library from it. (On an AWS Linux VM, use the lock file instead.)
4. Turn off sleep while a run is going: System Settings → Energy → "Prevent automatic sleeping". Alternatively,
   prefix the command with `caffeinate -i`.

### 2. GitHub token (the only secret)

1. On github.com, go to Settings → Developer settings → Fine-grained tokens → Generate.
2. Give it repository access to `EthanC100/em-macro-data` only, with Contents **Read-only** and nothing else. Set
   an expiry, for example 90 days.
3. Store it in the macOS Keychain, never in a file or the shell history. When git asks for a password the first
   time, paste the token. The macOS git credential helper (`osxkeychain`) keeps it in Keychain.
4. No other key is needed. FRED and the other free sources are not part of the first screen (03-D15), and the
   screen spends nothing (03-D4).

### 3. Clone

```
mkdir -p ~/code ~/data
git clone https://github.com/EthanC100/em-macro.git ~/code/em-macro
git clone https://github.com/EthanC100/em-macro-data.git ~/data/em-macro-data
```

Never push from `~/data/em-macro-data`, because the token can't push anyway.

The Norgate snapshot is already there, at `~/data/em-macro-data/norgate/2026-11_futures/` (and
`2026-11_financials/`). Nothing needs to be copied. The script reads it in place, and only data up to 2019-12-31
is read.

### 4. Private folders (outside both clones; back them up; never commit them)

```
mkdir -p ~/manhattan-private
```

The script creates everything else under the `--root` you give it: the store, the workspace and the report.

### 5. Rehearsal: do this first

```
cd ~/code/em-macro && git pull
source ~/venvs/em-macro/bin/activate
OPENBLAS_NUM_THREADS=1 caffeinate -i python scripts/manhattan_real_screen.py \
  --rehearsal --root ~/manhattan-private/rehearsal --target 20000 --workers 7
```

The rehearsal uses made-up data in the vendor layout and runs every real step. Partway through, it deliberately
kills the screen and resumes it.

It passes when it prints the path of `~/manhattan-private/rehearsal/report/report.md`. Send me (or the master
chat) that file: it contains no prices.

Expected times on 8 cores:

| step | time |
|---|---|
| snapshot | about 9 s |
| ingest | about 1.5 min |
| panel | about 1.5 min |
| screen with kill and resume | under 1 min |
| contract stage | about 20 min |

If anything fails, it stops with a one-line reason. Send that line.

### 6. Your switch commit (only when you decide)

This is one reviewed commit on main. It does three things:
- sets `REAL_DATA_ENABLED = True` in `manhattan/hte/realdata.py`;
- adds the CODEOWNERS line for that file;
- records the decision (03-D6).

Then create `~/manhattan-private/authorization.json` with these fields:

| field | value |
|---|---|
| `approval_ref` | the commit or issue |
| `publication_delay_minutes` | `960` (03-D1) |
| `publication_delay_reference` | `"03-D1, decided by master under Ethan's delegation, 2026-12-21"` |
| `instrument_file_sha256` | from `shasum -a 256 <reviewed instrument file>` |
| `host` | `"imac"` |
| `store_root` | a path under ~/manhattan-private |
| `workspace_root` | a path under ~/manhattan-private |
| `data_identity` | `"pit_window_reads"` |

### 6b. Capture spot FX (once)

The fx domain is built from free public fixings: 19 H.10 pairs (through FRED) and the Turkish lira from the
Turkish central bank (CBRT). The 8 pairs with no free fixing are left out and listed. This step downloads them
into a private folder, for 2009-12-01 to 2019-12-31 only. It records when each file was first seen, and a second
run never downloads a file again.

```
python -m manhattan.marketdata capture-spot --instruments <reviewed instrument file> \
  --out ~/manhattan-private/spot-capture
```

It prints counts only. About 2,600 CBRT bulletins take most of the time. If more than 15% of CBRT weekdays come
back without a bulletin, the real run refuses the capture, because the archive path may have changed. Tell the
master chat if that happens.

### 7. Real run

```
D=~/data/em-macro-data/norgate
OPENBLAS_NUM_THREADS=1 caffeinate -i python scripts/manhattan_real_screen.py \
  --root ~/manhattan-private/screen-$(date +%Y%m%d) \
  --snapshot $D/2026-11_futures    --retrieved "$(git -C ~/data/em-macro-data log -1 --format=%cI -- norgate/2026-11_futures)" \
  --snapshot $D/2026-11_financials --retrieved "$(git -C ~/data/em-macro-data log -1 --format=%cI -- norgate/2026-11_financials)" \
  --snapshot $D/2026-12_additions  --retrieved "$(git -C ~/data/em-macro-data log -1 --format=%cI -- norgate/2026-12_additions)" \
  --metadata $D/2026-11_metadata/metadata.csv \
  --metadata $D/2026-12_additions_metadata/metadata.csv \
  --instruments <reviewed instrument file> --spot ~/manhattan-private/spot-capture \
  --authorization ~/manhattan-private/authorization.json \
  --delay-minutes 960 --delay-reference "03-D1, master under delegation, 2026-12-21" \
  --owner-approval "<your commit or issue>" --bundles <frozen families folder> --workers 7
```

- The roots come from the reviewed instrument file. Each root is read from whichever folder has it, and the
  contracts come from Norgate's metadata file. The report lists every root left out and why.
- With the switch off, the command stops at the first step and creates nothing. It also stops if the instrument
  file is not the one whose SHA-256 is in `authorization.json`.
- Bring back only `report/report.md`. Never bring back the store, the snapshot, the workspace or the contract
  results.

**The December additions (03-D23).** The November export lacks the US curve (ZT, ZF, ZN, ZB, ZQ) and 12 other roots that Norgate carries (four draft roots are not in the subscription: JB, ALI, AH, LBS). Run
[ETHAN_NORGATE_REEXPORT.md](ETHAN_NORGATE_REEXPORT.md) first (about 1–1.5 hours on the Norgate server). Without the
`2026-12_additions` lines, the rates domain has only four European bonds. Spot FX (H.10, CBRT) is a separate,
captured source: step 6b and `--spot`.

**The families.** Add `--bundles <folder>` to the command. The folder holds the frozen families converted by
chat 02's converter for this panel's layout, after the pre-registration. Real mode refuses to start without it.

**If the iMac is busy** (for example with the simulation run): a private AWS Linux VM works the same way, with the
same commands and the Linux lock file. No GitHub-hosted runner and no cloud Claude session ever runs step 7.
