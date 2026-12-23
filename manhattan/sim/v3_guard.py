"""The adoption record of simulation pre-registration v3 and Protocol v4.0, and what it guards (route A review, F3
and F7).

``docs/manhattan/sim_prereg_v3.sha256`` is written by Ethan on adoption (``python -m manhattan.sim.pipeline_v3 record``)
and lists the SHA-256 of every file below:

- the two adopted texts;
- the **fence**: the runner's route and adoption gate, the run log's tag and clean-tree check, the seed branches,
  the collector;
- the **verdict code**: criteria, metrics and both reports, which decide what a run shows;
- the **code** of every v3 route: the files hashed into route A's and route B's records, development and held-out.

v3 counts as adopted only while every one of them matches its recorded hash. A later edit of any guarded file
switches the gate off (the runner refuses v3 runs and the reports say nothing can be decided) until Ethan records
the change. This module imports nothing from the simulation, so it can sit inside the code identity without
pulling the runner into it.
"""
from __future__ import annotations

import hashlib
import subprocess
from pathlib import Path

from manhattan import prereg

RECORD = "docs/manhattan/sim_prereg_v3.sha256"
TEXTS = ("docs/manhattan/SIM_PREREG_v3.md", "docs/manhattan/PROTOCOL_v4.0.md")
FENCE = ("manhattan/sim/run.py", "manhattan/sim/runlog.py", "manhattan/sim/seeds.py", "manhattan/sim/collect.py",
         "manhattan/sim/v3_guard.py", "manhattan/screen/stages.py")
VERDICT = ("manhattan/sim/criteria.py", "manhattan/sim/criteria_v2.py", "manhattan/sim/metrics.py",
           "manhattan/sim/metrics_v2.py", "manhattan/sim/report_v3.py", "manhattan/sim/report_heldout.py")
CODE = ("manhattan/prereg.py", "manhattan/prereg_v2.py",
        "manhattan/stats/schedule.py", "manhattan/stats/blocklen.py", "manhattan/stats/bootstrap.py",
        "manhattan/stats/spa.py", "manhattan/stats/screening.py", "manhattan/stats/eprocess.py",
        "manhattan/stats/elond.py", "manhattan/stats/hedge.py", "manhattan/stats/spa_hedged.py",
        "manhattan/stats/spa_prewhiten.py",
        "manhattan/sim/world.py", "manhattan/sim/pipeline.py", "manhattan/sim/pipeline_v2.py",
        "manhattan/sim/pipeline_v3.py", "manhattan/sim/world_heldout.py", "manhattan/sim/heldout_params.py",
        "manhattan/sim/pipeline_heldout.py")
GUARDED = tuple(sorted(set(TEXTS + FENCE + VERDICT + CODE)))


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def record_text(root: Path = prereg.ROOT) -> str:
    """The adoption record's content, in ``sha256sum`` format, for every guarded file as it is now."""
    missing = [rel for rel in GUARDED if not (root / rel).is_file()]
    if missing:
        raise FileNotFoundError("cannot record files that do not exist: " + ", ".join(missing))
    return "".join(f"{_sha(root / rel)}  {rel}\n" for rel in GUARDED)


def problems(root: Path = prereg.ROOT) -> list[str]:
    """Why v3 is not adopted (empty when the record exists, lists every guarded file and every hash matches)."""
    record = root / RECORD
    if not record.exists():
        return [f"no {RECORD}"]
    try:
        names = {rel for _, rel in prereg.read_record(record)}
    except (OSError, ValueError) as e:
        return [str(e)]
    out = [f"{rel}: not in the adoption record" for rel in GUARDED if rel not in names]
    return out + prereg.verify(record, root)


def adopted(root: Path = prereg.ROOT) -> bool:
    return not problems(root)


def _git(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=root, capture_output=True)


def not_at_head(root: Path = prereg.ROOT) -> list[str]:
    """F7: for a confirmation run, the record and every file it lists must be **tracked and identical at HEAD**, so
    the commit named in the run log contains the rules the run was made under. Problems, empty when all hold."""
    out = []
    for rel in (RECORD,) + GUARDED:
        if _git(root, "ls-files", "--error-unmatch", rel).returncode != 0:
            out.append(f"{rel}: not tracked")
            continue
        head = _git(root, "show", f"HEAD:{rel}")
        if head.returncode != 0 or hashlib.sha256(head.stdout).hexdigest() != _sha(root / rel):
            out.append(f"{rel}: differs from HEAD")
    return out
