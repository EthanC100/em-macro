"""The weekly e-process step of the nightly run (master item, proposal (a)-(c), 22 December 2026).

The nightly runner calls :func:`weekly_intents` after the observations, in the same job and under the same lock.
It passes, in memory, every frozen batch's freeze record and the daily net returns the runner has just computed
from the first-seen captures (``access.run_bound``): the start-up days before each freeze and the forward days
since. The function returns the ``ops.store`` intents to write, and nothing else:

- one ``eprocess_week`` per family and per test week that is **due** (its last day + 7 days <= ``asof``, Protocol
  3.1 §6.6), sealed with a public HMAC digest (``eprocess_record.sealed_week``);
- one ``eprocess_elond`` per due calendar week over **every** freeze (``elond_path``), sealed;
- counts for the health record (weeks written, weeks pending); never a value.

**Idempotent.** Each record's key is (type, family or "all", the week's last day). The recomputation from the same
first-seen captures gives the same deterministic sealed bytes. So a replayed night appends nothing, and the store
records a ``conflict``, never an overwrite, if anything ever differed.

**Due weeks only.** A week enters 7 days after it ends, from the values stored then. Revisions after that are
recorded elsewhere and never rewrite the process (§6.6).

What the runner must still provide (see ``docs/manhattan/ops/drafts/runner-eprocess-step.patch``, not applied
because ``runner.py`` is shared with N1, 03-D27): the start-up days come from a declared start-up window of each
forward attempt. That window is the C9 proposal in ``ops.startup_state`` (behind a disabled flag, with its own
unapplied ``access-startup-state.patch``; the runner patch applies after it), reviewed with N1.
"""
from __future__ import annotations

from datetime import date, timedelta

import numpy as np

from . import eprocess_record as ER
from . import store as ST

LAG_DAYS = 7


def _days_and_net(series: dict) -> tuple[list[str], dict, dict, dict]:
    """``series``: {executable: (dates, net) or (dates, net, seen)} (any order, NaN allowed) -> the shared day
    list, aligned net arrays, each executable's own calendar (the days it trades; review E1) and its first-seen
    days aligned to the shared list (review E2; None where not given)."""
    days = sorted({str(d)[:10] for v in series.values() for d in v[0]})
    at = {d: i for i, d in enumerate(days)}
    net, cal, seen = {}, {}, {}
    for x, v in series.items():
        ds, vs = v[0], v[1]
        sn = v[2] if len(v) > 2 else None
        a = np.full(len(days), np.nan)
        sa = [None] * len(days)
        for k, (d, val) in enumerate(zip(ds, vs)):
            a[at[str(d)[:10]]] = float(val)
            if sn is not None and sn[k] is not None:
                sa[at[str(d)[:10]]] = str(sn[k])[:10]
        net[x], cal[x] = a, {str(d)[:10] for d in ds}
        if sn is not None:
            seen[x] = sa
    return days, net, cal, seen


def seen_days(fs, universe, dates) -> list:
    """The first-seen day of each date's inputs (the latest first-seen day over the universe's series, as
    ``forward.plan``'s ``pit_available``), or None where a series has no value that day."""
    from . import forward as FW
    names = FW.series_of(universe)
    out = []
    for d in dates:
        ds = str(d)[:10]
        av = [fs.available.get((x, ds)) for x in names]
        out.append(None if not av or any(a is None for a in av) else max(av).isoformat())
    return out


def due(last_day: str, asof: date) -> bool:
    return date.fromisoformat(last_day) + timedelta(days=LAG_DAYS) <= asof


def _write_or_conflict(key, intent, have, counts, out) -> None:
    """Review E2: a key already in the store is compared by its public digest. The same digest is skipped (a
    duplicate); a different one is written again, so the store records a ``conflict``, never an overwrite and
    never a silent skip."""
    old = have(key) if have is not None else None
    if old is None:
        out.append(intent)
    elif (old.get("payload") or {}).get("payload_sha256") != intent.payload.get("payload_sha256"):
        counts["conflicts"] += 1
        out.append(intent)


def weekly_intents(freezes: list[dict], series: dict, asof: date, *, have=None, factors=None,
                   factor_cost=None) -> tuple[list[ST.Intent], dict]:
    """The intents of tonight's due weeks, and counts (review E1-E5 applied).

    - Each family runs on its own members' calendar; a member missing from ``series`` is missing on every day.
    - A value first seen after its week was due enters the next due week (``eprocess_record.late_shift``).
    - **E4:** nothing is written for a family until every member has its 252 recorded start-up days (or its
      component declared a burn-in at the freeze); while any family waits, no e-LOND step is written either,
      because the e-LOND path covers every enrolled family.
    - ``have(key)`` (the store's ``get``): an existing record with the same digest is skipped; a different digest
      is written again and the store records a conflict (E2)."""
    days, net, cal, seen = _days_and_net(series)
    weeks: dict = {}
    waiting = []
    for fr in freezes:
        for f in fr["families"]:
            if not ER.startup_covered(f, days, net, cal):
                waiting.append(f["family"])
        weeks.update(ER.week_records(fr, days, net, None, factors, factor_cost, calendars=cal, seen=seen or None))
    out = []
    counts = {"weeks_due": 0, "weeks_pending": 0, "elond_due": 0, "families": len(weeks),
              "families_waiting": len(waiting), "conflicts": 0}
    for fam, snaps in sorted(weeks.items()):
        if fam in waiting:
            continue
        for s in snaps:
            last = next(iter(s.values()))["last_day"]
            if not due(last, asof):
                counts["weeks_pending"] += 1
                continue
            counts["weeks_due"] += 1
            key = ("eprocess_week", fam, last)
            _write_or_conflict(key, ST.Intent("eprocess_week", key, ER.sealed_week(fam, s)), have, counts, out)
    if waiting:
        return out, counts
    wk_last: dict = {}
    for snaps in weeks.values():
        for s in snaps:
            c = next(iter(s.values()))
            wk_last[c["week"]] = max(wk_last.get(c["week"], ""), c["last_day"])   # every family's week has ended
    for step in ER.elond_path(freezes, weeks):
        last = wk_last[step["week"]]
        if not due(last, asof):
            continue
        counts["elond_due"] += 1
        key = ("eprocess_elond", "all", last)
        _write_or_conflict(key, ST.Intent("eprocess_elond", key, ER.sealed_elond(step, last)), have, counts, out)
    return out, counts


def freeze_intent(freeze: dict) -> ST.Intent:
    """The ``eprocess_freeze`` record of one batch, written once at freeze."""
    return ST.Intent("eprocess_freeze", ("eprocess_freeze", freeze["batch"]), freeze)


def _enrolment_key(freeze: dict) -> tuple:
    fams = freeze.get("families") or [{}]
    return (min(str(f.get("enrolment_time", "")) for f in fams),
            min(int((f.get("gamma_position") or {}).get("j_first", 0)) for f in fams), str(freeze.get("batch")))


def freezes_from(records_of_type) -> list[dict]:
    """The freeze records in the ledger, in enrolment order: freeze time, then the γ position ``j_first``, then the
    batch id (review E5: never the id string alone, so "B10" never precedes "B2")."""
    return sorted((r["payload"] for r in records_of_type("eprocess_freeze")), key=_enrolment_key)
