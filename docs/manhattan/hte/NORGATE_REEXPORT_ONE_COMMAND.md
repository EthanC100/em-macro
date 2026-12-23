# Norgate re-export in one command

**Status:** 23 December 2026, chat 03, for Ethan. It replaces steps 3–7 of `ETHAN_NORGATE_REEXPORT.md` with one
script: `scripts/norgate_reexport.py`.

**Where it runs.** On the machine where Norgate Data Updater (NDU) is open and signed in. NDU is Windows software;
today that is the `horizons-norgate` AWS server (`docs/infra/norgate_pipeline.md`). Keep `norgate_reexport.py`,
`norgate_export.py` and `norgate_export_check.py` together in one folder (on the server, `C:\horizons-norgate\`).

## The command

```
python norgate_reexport.py --dry-run     # optional: checks everything, changes nothing
python norgate_reexport.py               # the real run: about 30-50 minutes, mostly waiting
```

The defaults are the 2026-12 additions (`--markets additions`, folder `<YYYY-MM>_additions`), the export root
`C:\norgate-export` and the clone `C:\horizons-norgate\em-macro-data` (on a Mac: `~/norgate-export` and
`~/data/em-macro-data`). Change them with `--name`, `--out-root` and `--data-repo`. `--name` must look like
`2026-12_additions`: `YYYY-MM_` followed by lower-case letters, digits or `_`. Anything else stops before any step.

## What it does, in order

1. **Preflight.** It checks:
   - `norgatedata` is installed and NDU answers;
   - the Futures database was updated in the last 4 days;
   - there are 5 GB free;
   - the em-macro-data clone exists, is on `main`, is clean, and pulls cleanly;
   - the two target folders are new (it never overwrites, and never touches the November folders);
   - nothing would be written inside the public em-macro repository.
2. **Export:** `norgate_export.py all --markets additions --out <root>/<name>`.
3. **Metadata:** `norgate_export.py metadata --markets additions --out <root>/<name>_metadata`.
4. **Check:** `norgate_export_check.py` on both folders. It prints FIX, NOTE and ok lines, then PASS or FAIL.
5. **Only on PASS:** it copies both folders into `em-macro-data/norgate/`, shows the number of files, and asks:

   ```
   push to em-macro-data? [y/N]
   ```

   - Type `y` to commit and push.
   - Anything else, including Ctrl-C or a closed input, undoes the copy, leaving the clone exactly as it was. The export folders stay under the export
     root, so you can run it again later.

If any step fails, it stops with a line starting `STOPPED:` that says what to do. Nothing is pushed.

## Pushing from the AWS server

The push uses the clone's own git credentials. On the server, first set up the token as in
`docs/infra/norgate_pipeline.md`, "Rerunning" step 4: `GIT_TOKEN` from Parameter Store, plus the `askpass.cmd`
file. Delete `askpass.cmd` afterwards as that step says. The script never reads or prints a token. Every pull and
push it makes passes `-c credential.helper=`, so Git for Windows' credential manager never stores the token. It
finds git on PATH, or at `C:\Program Files\Git\cmd\git.exe`.

## Afterwards

- The run log is `<root>/<name>_reexport_log.txt`. Paste it into the master chat; it holds market statuses, counts
  and file names, never a price.
- Stop the server: `scripts/aws_server.sh stop`.
- On the iMac: `git -C ~/data/em-macro-data pull`, then follow the rest of `ETHAN_NORGATE_REEXPORT.md` ("Then, on
  the iMac").

**Licence.** The export is Norgate data. It stays on the NDU machine and in the private em-macro-data repository,
and is deleted when the subscription ends (about 5 May 2027; `docs/infra/norgate_pipeline.md`). Nothing here
copies it into em-macro.
