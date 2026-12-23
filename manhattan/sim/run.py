"""Run simulation scenarios: parallel, resumable, and logged.

    python -m manhattan.sim.run --scenario D01 --size STD --reps 2000
    python -m manhattan.sim.run --plan development --reps-std 16 --reps-hb 4 --label pilot
    python -m manhattan.sim.run --scenario H01 --size STD --reps 2000 --confirm 1     # needs the tag
    python -m manhattan.sim.run --prereg v2 --plan development                        # v1, with v2 for what v2 changed
    python -m manhattan.sim.run --prereg v2 --scenario D05 --size HB --first 100 --reps 150 --label part \
        --time-budget-minutes 300                                                     # one piece of a run made in pieces

Every replication's record is appended to ``results/manhattan_sim/reps/<scenario>_<size>_<branch>.jsonl`` as soon
as it finishes, with the hash of the simulation code that produced it. A later call **continues** from the
replications already there for the same code (SIM_PREREG section 6: a run is continued, not cut); replications
made by different code are never pooled. Every call adds a start and an end record to ``runs.jsonl``.

``--reps`` is the total wanted. Fewer than the pre-registered count (2,000 at STD and LONG, 400 at HB) is a
pilot and is labelled as one everywhere.

**A run made in pieces** (``--first``, ``--label part``): replications ``first`` to ``reps − 1`` only. Seeds
depend on the replication number alone, so pieces made on different machines are the replications one machine
would have made; ``manhattan.sim.collect`` puts them together and says what is missing. A piece is not a pilot
and not a full run, and is labelled ``part``.

**A time budget** (``--time-budget-minutes``): no new replication is started once it is spent; those in progress
are finished and saved, the run is logged as ``interrupted`` with the reason, and the exit code is 75 ("try
again": the next call continues). Replications are handed to the worker processes one at a time as workers
come free, never all at once, so a stop, a failure or Ctrl-C leaves at most one replication per worker to
finish. The run log's three end statuses keep their meaning: ``completed`` (every replication asked for is on
file), ``failed`` (a replication raised; logged with the reason, then raised) and ``interrupted`` (stopped
before the end by the budget or by the keyboard).

``--prereg v2`` runs the parts that docs/manhattan/SIM_PREREG_v2.md changed with Protocol v3.1's code: D11 (the
hedge-aware SPA test), its hedged twins ``D01h`` ... ``D08h`` and every scenario at HB (the analytic hierarchical
model). Their records go to ``results/manhattan_sim/v2/reps/``. Every other run is version 1's, by version 1's
code, into version 1's files, exactly as without the flag. Without the flag nothing of version 2 runs.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
import signal
import sys
import time
from datetime import datetime, timezone
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from pathlib import Path

from manhattan import prereg, prereg_v2

from . import criteria, criteria_v2, runlog, seeds, world

OUT = prereg.ROOT / "results/manhattan_sim"
CODE_FILES = ("manhattan/stats/schedule.py", "manhattan/stats/blocklen.py", "manhattan/stats/bootstrap.py",
              "manhattan/stats/spa.py", "manhattan/stats/screening.py", "manhattan/stats/eprocess.py",
              "manhattan/stats/elond.py", "manhattan/stats/hedge.py", "manhattan/sim/seeds.py",
              "manhattan/sim/world.py", "manhattan/sim/pipeline.py")
CODE_FILES_HB = CODE_FILES + ("manhattan/stats/hier.py", "manhattan/stats/tiers.py", "manhattan/sim/hb.py")
# version 2 (SIM_PREREG_v2): the files above stay byte-for-byte what they were, so version 1's records keep
# their code hash; the code of the changed parts is in new files
CODE_FILES_V2 = CODE_FILES + ("manhattan/stats/spa_hedged.py", "manhattan/sim/pipeline_v2.py")
CODE_FILES_V2_HB = CODE_FILES + ("manhattan/stats/tiers.py", "manhattan/sim/hb.py", "manhattan/ledger.py",
                                 "manhattan/stats/hier_analytic.py", "manhattan/stats/dormancy.py",
                                 "manhattan/sim/hb_v2.py")
# held-out worlds (SIM_PREREG §3.2, SIM_PREREG_v2 §3.2), run only in a tagged confirmation run: the development
# code of version 2's STD route plus the held-out files, so no development record changes identity
CODE_FILES_HELDOUT = CODE_FILES_V2 + ("manhattan/sim/world_heldout.py", "manhattan/sim/heldout_params.py",
                                      "manhattan/sim/pipeline_heldout.py")
# simulation pre-registration v3 (DRAFT until adopted): route A's development runs and the campaign scenarios,
# by a new file; version 1's hashed files are untouched (manhattan/sim/pipeline_v3.py)
# Every manhattan module the v3 pipelines import is in their identity (route A review F11), including the adoption
# guard; route B's SPA modules are imported (not used) by route A's code, so they count too
V3_IMPORTS = ("manhattan/prereg.py", "manhattan/sim/pipeline_v2.py", "manhattan/stats/spa_hedged.py",
              "manhattan/stats/spa_prewhiten.py", "manhattan/sim/v3_guard.py")
CODE_FILES_V3 = CODE_FILES + ("manhattan/sim/pipeline_v3.py",) + V3_IMPORTS
CODE_FILES_HELDOUT_A = CODE_FILES_HELDOUT + ("manhattan/sim/pipeline_v3.py", "manhattan/sim/criteria.py",
                                             "manhattan/sim/criteria_v2.py") + V3_IMPORTS     # route A on set 1
# route B of simulation pre-registration v3: the one-sided prewhitened SPA (Protocol v4.0 draft C6) everywhere V3
# is required, by new files (manhattan/stats/spa_prewhiten.py, pipeline_v3.run_replication_b)
CODE_FILES_V3B = tuple(dict.fromkeys(CODE_FILES_V2 + ("manhattan/stats/spa_prewhiten.py", "manhattan/sim/pipeline_v3.py")
                                    + V3_IMPORTS))
CODE_FILES_HELDOUT_B = tuple(dict.fromkeys(CODE_FILES_HELDOUT + ("manhattan/stats/spa_prewhiten.py",
                                                                 "manhattan/sim/pipeline_v3.py", "manhattan/sim/criteria.py",
                                                                 "manhattan/sim/criteria_v2.py") + V3_IMPORTS))
PREREGS = ("v1", "v2", "v3", "v3b")
# SIM_PREREG v3 §3, in force once v3 is adopted (route A review F1): each held-out set serves one route only.
# Set 3 was the model's; M is closed, so set 3 serves nothing under this pre-registration.
SET_ROUTES = {1: "v3", 2: "v3b"}
TEST_LABELS = ("test",)            # records under these labels are labelled as such and never counted (F6)
POOLED_FACTOR = 3                  # SIM_PREREG §8.3: one extension by three times the count
SHORT_OF_COUNT = ("pilot", "test", "part")      # labels under which fewer replications than pre-registered may be run
# The pieces of a confirmation run (route A final gate, note 1): a run of a held-out set is made as the whole count
# in one call or as these fixed pieces, which tile replications 0 to count − 1 exactly. A ``part`` of a
# confirmation run must be one of them, so every part belongs to one planned run whose pieces add up to the count.
CONFIRM_PIECE = {"heldout-a": None, "heldout-b": 250}  # replications per piece; None: the whole count in one piece
CONFIRM_PIECE_H12 = 80                                  # route B's H12 (1,050 families, about 400 s a replication)
EXIT_BUDGET = 75                                # EX_TEMPFAIL: the time budget ended the call; call again to continue


def is_heldout(scenario: str) -> bool:
    """H01 to H11 (SIM_PREREG §3.2) and H12 (SIM_PREREG_v2 §3.2)."""
    return world.is_heldout(scenario) or scenario in criteria_v2.HEDGED_HELD_OUT


def route(scenario: str, size: str, prereg_version: str = "v1") -> str:
    """Which code makes this run: ``"heldout"`` for a held-out world, ``"v2"`` for what SIM_PREREG_v2 changed
    (when that version is asked for), ``"v1"`` for everything else."""
    if prereg_version not in PREREGS:
        raise ValueError(f"unknown pre-registration version {prereg_version}")
    if is_heldout(scenario):
        return {"v3": "heldout-a", "v3b": "heldout-b"}.get(prereg_version, "heldout")
    if prereg_version in ("v3", "v3b"):
        return prereg_version
    if prereg_version == "v2" and (criteria_v2.is_twin(scenario) or size == "HB" or scenario in criteria_v2.HEDGED_FULL):
        return "v2"
    return "v1"


def code_hash(size: str = "STD", root: Path = prereg.ROOT, version: str = "v1") -> str:
    """SHA-256 over the source files that determine a run's numbers (path and bytes), so that every result
    names the code that made it. Files that only report or log are not part of it."""
    h = hashlib.sha256()
    files = {("v1", False): CODE_FILES, ("v1", True): CODE_FILES_HB,
             ("v2", False): CODE_FILES_V2, ("v2", True): CODE_FILES_V2_HB,
             ("heldout", False): CODE_FILES_HELDOUT, ("heldout", True): CODE_FILES_HELDOUT,
             ("v3", False): CODE_FILES_V3, ("v3", True): CODE_FILES_V3,
             ("v3b", False): CODE_FILES_V3B, ("v3b", True): CODE_FILES_V3B,
             ("heldout-a", False): CODE_FILES_HELDOUT_A, ("heldout-a", True): CODE_FILES_HELDOUT_A,
             ("heldout-b", False): CODE_FILES_HELDOUT_B, ("heldout-b", True): CODE_FILES_HELDOUT_B}[(version, size == "HB")]
    for rel in files:
        p = root / rel
        h.update(rel.encode())
        h.update(p.read_bytes() if p.exists() else b"")
    return h.hexdigest()[:16]


def reps_path(scenario: str, size: str, branch: int, out: Path = OUT, version: str = "v1") -> Path:
    base = out / version if version in ("v2", "heldout", "heldout-a", "heldout-b", "v3", "v3b") else out
    return base / "reps" / f"{scenario}_{size}_b{branch}.jsonl"


def load_reps(scenario: str, size: str, branch: int = seeds.DEVELOPMENT, out: Path = OUT,
              code: str | None = None, version: str = "v1") -> list[dict]:
    """Replication records on file (plain or gzipped), optionally only those made by one code hash; one per
    replication number, in order."""
    path = reps_path(scenario, size, branch, out, version)
    rows = []
    for p, opener in ((path, open), (path.with_suffix(".jsonl.gz"), gzip.open)):
        if p.exists():
            with opener(p, "rt", encoding="utf-8") as f:
                rows += [json.loads(line) for line in f if line.strip()]
    if code is not None:
        rows = [r for r in rows if r.get("code") == code]
    seen = {}
    for r in rows:
        seen.setdefault(r["rep"], r)
    return [seen[k] for k in sorted(seen)]


def _ignore_sigint():
    """Worker start-up: Ctrl-C goes to the parent alone, which stops handing out replications."""
    signal.signal(signal.SIGINT, signal.SIG_IGN)


def _one(args):
    scenario, size, rep, branch, sha, version = args[:6]
    if version == "v3":
        from . import pipeline_v3
        return pipeline_v3.run_replication(scenario, size, rep, branch=branch, sha=sha)
    if version == "v3b":
        from . import pipeline_v3
        return pipeline_v3.run_replication_b(scenario, size, rep, branch=branch, sha=sha)
    if version in ("heldout", "heldout-a", "heldout-b"):
        from . import pipeline_heldout
        return pipeline_heldout.run_replication(scenario, size, rep, args[6], branch=branch, sha=sha,
                                                route_a=version == "heldout-a", route_b=version == "heldout-b")
    if version == "v2":
        if size == "HB":
            from . import hb_v2
            return hb_v2.run_replication(scenario, rep, branch=branch, sha=sha)
        from . import pipeline_v2
        if criteria_v2.is_twin(scenario):
            return pipeline_v2.run_spa_replication(scenario, rep, branch=branch, sha=sha, size_name=size)
        return pipeline_v2.run_replication(scenario, size, rep, branch=branch, sha=sha)
    if size == "HB":
        from . import hb
        return hb.run_replication(scenario, rep, branch=branch, sha=sha)
    from . import pipeline
    return pipeline.run_replication(scenario, size, rep, branch=branch, sha=sha)


def _stop(reason: str):
    raise SystemExit(reason)


def run_scenario(scenario: str, size: str, reps: int, *, label: str | None = None, confirm: int | None = None,
                 workers: int = 1, out: Path = OUT, log: Path | None = None, quiet: bool = False,
                 pooled_rerun: bool = False, prereg_version: str = "v1", first: int = 0,
                 deadline: float | None = None, outcome: dict | None = None) -> list[dict]:
    """Bring a scenario run up to ``reps`` replications. Returns all of this code's replication records.

    ``first``: run replications ``first`` to ``reps − 1`` only (a piece of a run made in pieces; label ``part``).
    ``deadline``: a ``time.time()`` value after which no new replication is started (a time budget).
    ``outcome``: a dictionary that receives ``status`` (the run log's end status), ``reason``, ``completed`` and
    ``left`` (replications asked for and not on file when the call returns)."""
    twin = criteria_v2.is_twin(scenario)
    if twin and prereg_version not in ("v2", "v3b"):
        raise SystemExit(f"{scenario} is a scenario of SIM_PREREG_v2: pass --prereg v2")
    if twin and size != "STD":
        raise SystemExit(f"{scenario} is pre-registered at size STD only (SIM_PREREG_v2 section 3)")
    held = is_heldout(scenario)
    from . import v3_guard
    record_exists = (prereg.ROOT / v3_guard.RECORD).exists()

    def refused(reason: str):                 # every refused held-out or confirmation attempt stays on record
        branch0 = seeds.confirmation_branch(confirm) if confirm in (1, 2, 3) else seeds.DEVELOPMENT
        runlog.refuse(scenario=scenario, size=size, confirm=confirm, label=label, branch=branch0, reason=reason,
                      path=log or out / "runs.jsonl")
    # route A gate check B1 (chat 04): a held-out set is run only by its bound v3 route, never by version 1's or 2's
    # pipelines (which compute the SPA), and never while an adoption record exists but does not verify
    if held and prereg_version not in ("v3", "v3b"):
        refused(f"held-out runs under pre-registration {prereg_version} are refused: under SIM_PREREG v3 a "
                "held-out set runs only its bound route (set 1: --prereg v3, set 2: --prereg v3b)")
    if held and record_exists:
        bad = v3_guard.problems(prereg.ROOT)
        if bad:
            refused("the adoption record exists but does not verify, so no held-out run may start: "
                    + "; ".join(bad[:3]))
    if not twin and scenario not in world.SCENARIOS and not held and prereg_version not in ("v3", "v3b"):
        raise SystemExit(f"unknown scenario {scenario}")
    if held and prereg_version in ("v3", "v3b"):
        from . import pipeline_v3
        if not pipeline_v3.adopted():
            refused("a held-out run of route A or B needs simulation pre-registration v3 and Protocol v4.0 adopted "
                    f"(no verifying {v3_guard.RECORD})")
    elif held and scenario in criteria_v2.HEDGED_HELD_OUT and prereg_version != "v2":
        raise SystemExit(f"{scenario} is a scenario of SIM_PREREG_v2: pass --prereg v2")
    v3 = prereg_version in ("v3", "v3b") and not held
    if v3:
        from . import pipeline_v3
        allowed = pipeline_v3.plan_b() if prereg_version == "v3b" else pipeline_v3.plan()
        if (scenario, size) not in allowed:
            raise SystemExit(f"{scenario} at {size} is not a run of simulation pre-registration v3")
        if not pipeline_v3.adopted() and (label or "") != "test":
            raise SystemExit("simulation pre-registration v3 and Protocol v4.0 are not adopted (no verifying "
                             f"{pipeline_v3.RECORD}): only --label test may run")
    elif not held and not twin and scenario not in world.SCENARIOS:
        raise SystemExit(f"unknown scenario {scenario}")
    if not held and not twin and not v3 and size not in world.SCENARIOS[scenario].sizes:
        raise SystemExit(f"{scenario} is not pre-registered at size {size} (SIM_PREREG section 3.1)")
    if held:
        from . import world_heldout
        if size not in world_heldout.SIZES_OF[scenario]:
            raise SystemExit(f"{scenario} is not pre-registered at size {size} (SIM_PREREG section 3.2)")
    if not 0 <= first <= reps:
        raise SystemExit(f"--first {first} must lie between 0 and --reps {reps}")
    from . import pipeline_v3
    is_adopted = pipeline_v3.adopted()
    need = replications(scenario, size)
    # route A review F1: once v3 is adopted, a held-out set runs its own route and nothing else
    if confirm is not None and (is_adopted or record_exists):
        want = SET_ROUTES.get(confirm)
        if want is None:
            refused(f"held-out set {confirm} serves no component under simulation pre-registration v3 "
                    "(it was the model's; M is closed)")
        if prereg_version != want:
            refused(f"held-out set {confirm} runs only pre-registration {want} (SIM_PREREG v3 §3), "
                    f"not {prereg_version}")
    # F5: SIM_PREREG §8.3's one pooled re-run: only for a confirmation run, sized exactly 3 x the count, and only
    # when a rate criterion of the original run failed with its point estimate above its nominal level and at or
    # below its threshold
    if pooled_rerun:
        if confirm is None or not held:
            raise SystemExit("--pooled-rerun extends a held-out scenario of a confirmation run only")
        if reps != POOLED_FACTOR * need and (first, reps) not in confirmation_pieces(scenario, size, prereg_version,
                                                                                    POOLED_FACTOR * need):
            refused(f"the pooled re-run is exactly {POOLED_FACTOR} x {need} = {POOLED_FACTOR * need} "
                    f"replications (or one of its fixed pieces), not {first} to {reps - 1} (SIM_PREREG §8.3)")
        from . import report_heldout
        ok, why = report_heldout.pooled_rerun_eligible(confirm, scenario, size, route(scenario, size, prereg_version),
                                                      out)
        if not ok:
            refused(f"no pooled re-run of {scenario} at {size} on set {confirm}: {why}")
    # F2: never more replications than the count (no optional stopping); test runs are labelled and never counted
    elif reps > need and (label or "") not in TEST_LABELS:
        (refused if confirm is not None else _stop)(f"{reps} replications is more than the pre-registered {need}: a run is never extended "
                         "(the one exception is SIM_PREREG §8.3's pooled re-run, --pooled-rerun)")
    # F7: a confirmation run of a v3 route needs the adopted texts and every guarded file tracked and identical at HEAD
    if confirm is not None and prereg_version in ("v3", "v3b"):
        from . import v3_guard
        bad = v3_guard.not_at_head(prereg.ROOT)
        if bad:
            refused("a confirmation run needs the adopted files committed at the tagged commit: "
                             + "; ".join(bad[:4]) + (f" (+{len(bad) - 4} more)" if len(bad) > 4 else ""))
    version = route(scenario, size, prereg_version)
    branch = seeds.confirmation_branch(confirm, pooled_rerun) if confirm is not None else seeds.DEVELOPMENT
    if pooled_rerun:
        need = POOLED_FACTOR * need
    whole = first == 0 and reps >= need
    label = label or ("part" if first else ("pilot" if reps < need else ("confirmation" if confirm else "full")))
    # B2 (route A gate check; final gate note 1), checked on the label the run will carry, after the automatic one:
    # a confirmation run is the whole count, or one of its fixed pieces (confirmation_pieces); never a test, a
    # pilot or a short piece that could be looked at, abandoned and run again on the same set (SIM_PREREG v3 §3:
    # the first held-out run started on a set spends it for its route)
    if confirm is not None:
        if label not in ("confirmation", "part"):
            refused(f"a confirmation run takes no {label!r} label: it is the whole count ({need} replications) or one "
                    "of its fixed pieces (--label part); the first held-out run started on a set spends it")
        pieces = confirmation_pieces(scenario, size, prereg_version, need)
        if label == "part" and (first, reps) not in pieces:
            refused(f"replications {first} to {reps - 1} are not a piece of this confirmation run: its pieces are "
                    + ", ".join(f"{a}-{b - 1}" for a, b in pieces[:6]) + (" ..." if len(pieces) > 6 else "")
                    + " (run.confirmation_pieces)")
        if label == "confirmation" and not whole:
            refused(f"{reps - first} replications is fewer than the pre-registered {need}: a confirmation run is the "
                    "whole count or one of its fixed pieces (--label part)")
    if not whole and label not in SHORT_OF_COUNT:
        raise SystemExit(f"{reps - first} replications is fewer than the pre-registered {need}: label it pilot"
                         + (" (or part, for a piece of a run made in pieces)" if first else ""))
    code = code_hash(size, version=version)
    log = log or out / "runs.jsonl"
    done = load_reps(scenario, size, branch, out, code, version)
    have = {d["rep"] for d in done}
    todo = [r for r in range(first, reps) if r not in have]
    options = {"code": code, "already_on_file": len(done), "to_run": len(todo), "workers": workers,
               "required_replications": need}
    if first:
        options["first"] = first
    if deadline is not None:
        options["time_budget_seconds"] = round(max(0.0, deadline - time.time()), 1)
    if version in ("v3", "v3b"):
        options.update(prereg_version="v3", route="B" if version == "v3b" else "A")
    if version in ("v2", "heldout", "heldout-a", "heldout-b"):    # refuses to start if SIM_PREREG_v2.md no longer matches its recorded hash
        options.update(prereg_version="v2", prereg_v2_sha256=prereg_v2.prereg_v2_hash(),
                       protocol_v31_sha256=prereg_v2.protocol_v31_hash())
    params = None
    if held and confirm is not None:        # the set's values go into the run log; drawing them runs nothing
        from . import heldout_params
        params = heldout_params.heldout_set(confirm, seeds.prereg_hash(), prereg_v2.prereg_v2_hash())[scenario]
        options["heldout_params"] = params
    rec = runlog.start(scenario=scenario, size=size, is_heldout=held, confirm=confirm, label=label,
                       reps=range(todo[0] if todo else reps, reps), branch=branch, options=options, path=log)
    if held:                        # runlog.start has already refused it unless this is a tagged confirmation run
        from . import pipeline_heldout
        if (scenario, size) not in pipeline_heldout.READY:
            runlog.finish(rec, "failed", 0, path=log, extra={"reason": "held-out runs at HB are not built yet"})
            raise SystemExit("held-out runs at HB are not built yet (docs/manhattan/CONFIRMATION_RUN_1.md, section 3)")
    path = reps_path(scenario, size, branch, out, version)
    path.parent.mkdir(parents=True, exist_ok=True)
    sha = seeds.prereg_hash()
    completed, status, reason, t0 = 0, "completed", "", time.time()
    spent = lambda: deadline is not None and time.time() >= deadline
    jobs = [(scenario, size, r, branch, sha, version) + ((params,) if held else ()) for r in todo]
    try:
        with path.open("a", encoding="utf-8") as f:
            def save(r):
                nonlocal completed
                r["code"], r["commit"], r["run_id"] = code, rec["commit"], rec["run_id"]
                r["label"] = label                                    # F6: every record says what it was made as
                if version in ("v3", "v3b", "heldout-a", "heldout-b"):
                    r["adopted"] = bool(is_adopted)
                f.write(json.dumps(r, sort_keys=True, separators=(",", ":"), default=float) + "\n")
                f.flush()
                done.append(r)
                completed += 1
                heartbeat(out, scenario=scenario, size=size, on_file=len(done), wanted=reps, run_id=rec["run_id"])
                if not quiet:
                    print(f"{scenario} {size} rep {r['rep']} done ({len(done)}/{reps}, {time.time() - t0:.0f}s)", flush=True)

            if workers <= 1:
                for j in jobs:
                    if spent():
                        status, reason = "interrupted", "time budget reached"
                        break
                    save(_one(j))
            else:
                # lazy submission: at most one replication per worker is ever in flight, so a budget, a failure or
                # Ctrl-C stops the pool after those, with their records saved
                pool = ProcessPoolExecutor(max_workers=workers, initializer=_ignore_sigint)
                pending, nxt, failure = set(), 0, None
                try:
                    while True:
                        while failure is None and status == "completed" and len(pending) < workers and nxt < len(jobs):
                            if spent():
                                status, reason = "interrupted", "time budget reached"
                                break
                            pending.add(pool.submit(_one, jobs[nxt]))
                            nxt += 1
                        if not pending:
                            break
                        try:
                            finished, pending = wait(pending, return_when=FIRST_COMPLETED)
                        except KeyboardInterrupt:           # stop handing out work; finish and save what is in flight
                            if status == "interrupted" and reason == "keyboard":
                                raise                       # a second Ctrl-C: abandon them
                            status, reason = "interrupted", "keyboard"
                            print("stopping: finishing the replications in progress (Ctrl-C again to abandon them)",
                                  file=sys.stderr, flush=True)
                            continue
                        for fut in finished:
                            try:
                                save(fut.result())
                            except Exception as e:          # keep the others' records, then fail
                                failure = failure or e
                    if failure is not None:
                        raise failure
                except BaseException:
                    for proc in list(getattr(pool, "_processes", {}).values()):       # nothing left worth waiting for
                        proc.terminate()
                    raise
                finally:
                    pool.shutdown(wait=True, cancel_futures=True)
            if reason == "keyboard":
                raise KeyboardInterrupt
    except KeyboardInterrupt:
        status, reason = "interrupted", "keyboard"
        raise
    except Exception as e:                                   # logged, then raised: a failed run stays on record
        status = "failed"
        runlog.finish(rec, "failed", completed, path=log, extra={"reason": repr(e)[:300], "on_file": len(done)})
        raise
    finally:
        left = len([r for r in range(first, reps) if r not in {d["rep"] for d in done}])
        if status != "failed":
            extra = {"seconds": round(time.time() - t0, 1), "on_file": len(done)}
            if status == "interrupted":
                extra.update(reason=reason, left=left)
            runlog.finish(rec, status, completed, path=log, extra=extra)
        if outcome is not None:
            outcome.update(status=status, reason=reason, completed=completed, left=left)
    return sorted(done, key=lambda r: r["rep"])


HEARTBEAT = "heartbeat.json"


def heartbeat(out: Path = OUT, **fields) -> None:
    """Record that the runner is alive: written after every replication (and read by ``--status``)."""
    fields.update(time_utc=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), pid=os.getpid())
    tmp = out / (HEARTBEAT + ".tmp")
    out.mkdir(parents=True, exist_ok=True)
    tmp.write_text(json.dumps(fields, sort_keys=True) + "\n", encoding="utf-8")
    tmp.replace(out / HEARTBEAT)


def status(out: Path = OUT, stale_minutes: float = 90.0, prereg_version: str = "v1") -> tuple[str, bool]:
    """A progress table for every development run, and whether the heartbeat is fresh. Replications are counted
    for the code now checked out; a replication of a long scenario can take minutes, hence the generous limit."""
    lines = ["scenario size  on file  pre-registered" + ("  code" if prereg_version == "v2" else "")]
    left = 0
    for scenario, size in development_plan(prereg_version):
        version = route(scenario, size, prereg_version)
        n = len(load_reps(scenario, size, seeds.DEVELOPMENT, out, code_hash(size, version=version), version))
        need = replications(scenario, size)
        left += max(0, need - n)
        lines.append(f"{scenario:8s} {size:5s} {n:7d}  {need}" + (f"  {version}" if prereg_version == "v2" else ""))
    hb_path, fresh = out / HEARTBEAT, False
    if hb_path.exists():
        hb = json.loads(hb_path.read_text(encoding="utf-8"))
        then = datetime.strptime(hb["time_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        age = (datetime.now(timezone.utc) - then).total_seconds() / 60
        fresh = age <= stale_minutes
        lines.append(f"heartbeat: {hb.get('scenario')} {hb.get('size')} {hb.get('on_file')}/{hb.get('wanted')} "
                     f"{age:.0f} minutes ago ({'fresh' if fresh else 'STALE'})")
    else:
        lines.append("heartbeat: none")
    lines.append(f"replications still to run: {left}")
    return "\n".join(lines), fresh or left == 0


def compact(out: Path = OUT, prereg_version: str = "v1") -> list[str]:
    """Gzip the replication files of runs that have reached their pre-registered count (they are a few MB each).

    "Reached" is counted for the code now checked out. **Every record is kept**, of whatever code: a file can hold
    several records of one replication number made by different code (pilots of earlier drafts beside the full
    run), and ``load_reps`` without a code keeps only the first of them. Compacting through it dropped the current
    code's records of the pilot replications (found by chat 01 on run 43467828524, 2026-12-21). The lines of an
    existing ``.jsonl.gz`` are kept too, ahead of the plain file's."""
    done = []
    for scenario, size in development_plan(prereg_version):
        version = route(scenario, size, prereg_version)
        path = reps_path(scenario, size, seeds.DEVELOPMENT, out, version)
        code = code_hash(size, version=version)
        reps = load_reps(scenario, size, seeds.DEVELOPMENT, out, code, version)
        if path.exists() and len(reps) >= replications(scenario, size):
            gz = path.with_suffix(".jsonl.gz")
            lines = []
            for p, opener in ((gz, gzip.open), (path, open)):
                if p.exists():
                    with opener(p, "rt", encoding="utf-8") as f:
                        lines += [line.rstrip("\n") for line in f if line.strip()]
            tmp = gz.with_suffix(".gz.tmp")
            with gzip.open(tmp, "wt", encoding="utf-8") as f:
                for line in lines:
                    f.write(line + "\n")
            os.replace(tmp, gz)
            path.unlink()
            done.append(path.name)
    return done


def v10a_check(reps: int = 2, batches: int = 3, out: Path = OUT, log: Path | None = None) -> dict:
    """Criterion V10(a): in D09a and D09b the designated blind p-values and e-values are bit-for-bit identical
    with and without the adaptive channel. Checked on the first ``batches`` batches of the first ``reps``
    replications at STD, logged like any run, and written to ``v10a.json``."""
    import numpy as np

    from . import pipeline
    result = {"batches": batches, "replications": reps, "scenarios": {}}
    for sid in criteria.V10_REQUIRED:
        rec = runlog.start(scenario=sid, size="STD", is_heldout=False, confirm=None, label="v10a-check",
                           reps=range(reps), branch=seeds.DEVELOPMENT,
                           options={"code": code_hash("STD"), "batches": batches}, path=log or out / "runs.jsonl")
        scn, same, n = world.SCENARIOS[sid], True, 0
        for r in range(reps):
            p1, e1 = pipeline.designated_statistics(scn, sid, "STD", r, max_batches=batches)
            p0, e0 = pipeline.designated_statistics(world.without_adaptive(scn), sid, "STD", r, max_batches=batches)
            same = same and bool(np.array_equal(p1, p0) and np.array_equal(e1, e0))
            n += int(p1.size)
        result["scenarios"][sid] = {"identical": same, "families_compared": n}
        runlog.finish(rec, "completed", reps, path=log or out / "runs.jsonl", extra={"identical": same, "families": n})
    (out / "v10a.json").write_text(json.dumps(result, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return result


def confirmation_pieces(scenario: str, size: str, prereg_version: str, count: int | None = None) -> list[tuple[int, int]]:
    """The fixed pieces ``[first, end)`` of a confirmation run of a held-out scenario, tiling ``0`` to ``count − 1``
    (``count``: the pre-registered count, or the pooled re-run's 3 x count). Route A's are one piece, the whole run;
    route B's are pieces of ``CONFIRM_PIECE["heldout-b"]`` (H12: ``CONFIRM_PIECE_H12``), each one job of
    ``manhattan-sim.yml``. A held-out run under version 1 or 2 has no pieces (it is refused)."""
    count = replications(scenario, size) if count is None else count
    r = route(scenario, size, prereg_version)
    if r not in CONFIRM_PIECE:
        return []
    per = CONFIRM_PIECE_H12 if (r == "heldout-b" and scenario == "H12") else CONFIRM_PIECE[r]
    if per is None:
        return [(0, count)]
    return [(a, min(count, a + per)) for a in range(0, count, per)]


def replications(scenario: str, size: str) -> int:
    """The pre-registered count of a run: version 1's and 2's, and 2,000 at the campaign sizes (SIM_PREREG_v3 §6)."""
    if size in ("CAMP", "CAMP1"):
        return criteria_v2.REPLICATIONS["STD"]
    return criteria_v2.replications(scenario, size)


def development_plan(prereg_version: str = "v1") -> list[tuple[str, str]]:
    """Every (scenario, size) of SIM_PREREG section 3.1, STD and LONG first; with ``"v2"``, also the hedged
    twins of SIM_PREREG_v2 section 3 (after the STD runs, before the HB ones)."""
    if prereg_version in ("v3", "v3b"):
        from . import pipeline_v3
        return pipeline_v3.plan_b() if prereg_version == "v3b" else pipeline_v3.plan()
    order = {"STD": 0, "LONG": 1, "HB": 3}
    plan = [(s.id, z, order[z]) for s in world.SCENARIOS.values() for z in s.sizes]
    if prereg_version == "v2":
        plan += [(t, "STD", 2) for t in criteria_v2.TWINS]
    return [(s, z) for s, z, _ in sorted(plan, key=lambda p: p[2])]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m manhattan.sim.run", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scenario")
    ap.add_argument("--size", choices=list(world.SIZES) + ["CAMP", "CAMP1"])
    ap.add_argument("--reps", type=int)
    ap.add_argument("--first", type=int, default=0,
                    help="run replications --first to --reps − 1 only: a piece of a run made in pieces (label: part)")
    ap.add_argument("--time-budget-minutes", type=float, default=None,
                    help="start no new replication after this many minutes; those in progress are finished and "
                         f"saved, the run is logged as interrupted and the exit code is {EXIT_BUDGET}")
    ap.add_argument("--plan", choices=["development"])
    ap.add_argument("--sizes", default="STD,LONG,HB", help="with --plan: which sizes to run")
    ap.add_argument("--only", default="", help="with --plan: comma-separated scenario ids")
    ap.add_argument("--reps-std", type=int, default=criteria.REPLICATIONS["STD"])
    ap.add_argument("--reps-long", type=int, default=None, help="default: the STD count")
    ap.add_argument("--reps-hb", type=int, default=criteria.REPLICATIONS["HB"])
    ap.add_argument("--label")
    ap.add_argument("--confirm", type=int, choices=[1, 2, 3], help="held-out set of a tagged confirmation run")
    ap.add_argument("--pooled-rerun", action="store_true", help="the one extension SIM_PREREG section 8.3 allows")
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 0))
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--v10a", action="store_true", help="check criterion V10(a) and exit")
    ap.add_argument("--status", action="store_true", help="print progress; exit 1 if the heartbeat is stale")
    ap.add_argument("--stale-minutes", type=float, default=90.0)
    ap.add_argument("--compact", action="store_true", help="gzip the replication files of completed runs")
    ap.add_argument("--prereg", choices=list(PREREGS), default=None,
                    help="v2: run what SIM_PREREG_v2 changed (D11, its hedged twins, every HB scenario) with "
                         "Protocol v3.1's code; everything else stays version 1's")
    ap.add_argument("--reps-twin", type=int, default=criteria_v2.REPLICATIONS_TWIN,
                    help="with --plan and --prereg v2: replications of each hedged twin")
    a = ap.parse_args(argv)
    if a.confirm is not None and a.prereg is None:
        ap.error("a confirmation run names its pre-registration explicitly: --prereg v3 (set 1) or v3b (set 2)")
    a.prereg = a.prereg or "v1"
    try:
        if a.status:
            text, ok = status(a.out, a.stale_minutes, a.prereg)
            print(text)
            return 0 if ok else 1
        if a.compact:
            print("\n".join(compact(a.out, a.prereg)) or "nothing to compact")
            return 0
        if a.v10a:
            res = v10a_check(out=a.out)
            print(json.dumps(res))
            return 0 if all(v["identical"] for v in res["scenarios"].values()) else 1
        deadline = None if a.time_budget_minutes is None else time.time() + 60.0 * a.time_budget_minutes
        outcome: dict = {}

        def out_of_time() -> int:
            print(f"time budget reached with {outcome.get('left', 'some')} replications of this run left: "
                  "run the same command again to continue", file=sys.stderr)
            return EXIT_BUDGET

        if a.plan:
            if a.first:
                ap.error("--first goes with --scenario, not with --plan")
            sizes, only = a.sizes.split(","), [s for s in a.only.split(",") if s]
            count = {"STD": a.reps_std, "LONG": a.reps_long or a.reps_std, "HB": a.reps_hb}
            for scenario, size in development_plan(a.prereg):
                if size in sizes and (not only or scenario in only):
                    n = a.reps_twin if criteria_v2.is_twin(scenario) else count[size]
                    run_scenario(scenario, size, n, label=a.label, workers=a.workers, out=a.out,
                                 prereg_version=a.prereg, deadline=deadline, outcome=outcome)
                    if outcome.get("status") == "interrupted":
                        return out_of_time()
            return 0
        if not (a.scenario and a.size and a.reps):
            ap.error("give --scenario, --size and --reps, or --plan")
        run_scenario(a.scenario, a.size, a.reps, label=a.label, confirm=a.confirm, workers=a.workers, out=a.out,
                     pooled_rerun=a.pooled_rerun, prereg_version=a.prereg, first=a.first, deadline=deadline,
                     outcome=outcome)
        return out_of_time() if outcome.get("status") == "interrupted" else 0
    except (runlog.HeldOutRefused, runlog.RunRefused) as e:
        print(f"refused: {e}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(main())
