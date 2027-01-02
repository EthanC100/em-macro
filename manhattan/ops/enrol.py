"""Enrolment check: every prediction of every frozen batch records from its freeze, or the gap is named.

The nightly runner observes a registered prediction only when its batch folder is present, its universe's sources
are in the run's ``--sources`` and the night is after its first observation. A prediction that fails one of these
is skipped without a record (``runner.nightly``). This check makes every such case visible, as counts in the public
health channel (no value), so that recording provably starts at freeze for every enrolled family:

    python -m manhattan.ops.enrol --ledger-dir DIR --remote URL --batches DIR --sources a,b --asof DATE

Statuses per frozen prediction:
- ``recording``: registered; its sources are served; its observed plus missed sessions are every session due.
- ``awaiting_first_session``: registered and served; the night is not after its first observation yet.
- ``not_registered``: frozen, but no registration record (the registration run has not run for its batch).
- ``source_not_served``: registered, but a universe source is not in the run's sources (silently skipped today).
- ``late_start``: its first observation is later than its first eligible one (recording did not start at freeze).
- ``gap``: sessions due without an observation or a ``missed_observation`` record.

``passed`` is True only when every prediction is ``recording`` or ``awaiting_first_session``.
"""
from __future__ import annotations

import argparse
import json
from datetime import date
from pathlib import Path

from . import forward as FW


def check(store, batches_dir, sources, asof: date) -> dict:
    from .runner import batch_executables, load_batch, prediction_id, registrations
    from manhattan import spec as S
    regs = registrations(store)
    seen: dict = {}
    for r in store.of_type("observation") + store.of_type("missed_observation"):
        seen.setdefault(r["payload"]["prediction"], set()).add(r["payload"]["date"])
    rows = []
    bdirs = sorted(Path(batches_dir).glob("AB-*")) if Path(batches_dir).exists() else []
    for bdir in bdirs:
        n = int(bdir.name[3:])
        manifest, specs = load_batch(batches_dir, n)
        for x in batch_executables(specs):
            pred = prediction_id(S.spec_hash(manifest), x.spec_hash)
            reg = regs.get(pred)
            row = {"batch": n, "prediction": pred, "executable": x.id}
            if reg is None:
                row["status"] = "not_registered"
            elif not set(x.universe.sources) <= set(sources):
                row["status"] = "source_not_served"
            elif reg.get("first_eligible_observation") and \
                    reg["first_observation"] > reg["first_eligible_observation"]:
                row["status"] = "late_start"
            elif asof <= date.fromisoformat(reg["first_observation"]):
                row["status"] = "awaiting_first_session"
            else:
                start = date.fromisoformat(reg["first_observation"])
                due = [d.isoformat() for d in FW.sessions(x.universe, start, asof)
                       if FW.missed_is_due(x.universe, d, asof)]
                missing = sorted(set(due) - seen.get(pred, set()))
                row.update(status="gap" if missing else "recording", sessions_missing=len(missing))
            rows.append(row)
    counts: dict = {}
    for r in rows:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    ok = {"recording", "awaiting_first_session"}
    return {"batches": len(bdirs), "predictions": len(rows), "counts": dict(sorted(counts.items())),
            "passed": bool(rows) and all(r["status"] in ok for r in rows), "rows": rows}


def main(argv=None) -> int:
    from . import store as ST
    ap = argparse.ArgumentParser(prog="python -m manhattan.ops.enrol")
    ap.add_argument("--ledger-dir", required=True)
    ap.add_argument("--remote", required=True)
    ap.add_argument("--batches", required=True)
    ap.add_argument("--sources", required=True)
    ap.add_argument("--asof", required=True)
    a = ap.parse_args(argv)
    s = ST.Store(workdir=Path(a.ledger_dir), remote=a.remote).open()
    res = check(s, a.batches, tuple(x for x in a.sources.split(",") if x), date.fromisoformat(a.asof))
    print(json.dumps({k: res[k] for k in ("batches", "predictions", "counts", "passed")}, sort_keys=True))
    return 0 if res["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
