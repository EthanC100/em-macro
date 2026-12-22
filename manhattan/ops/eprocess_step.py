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


def _days_and_net(series: dict) -> tuple[list[str], dict]:
    """``series``: {executable: (dates, net)} (any order, NaN allowed) -> one shared day list and aligned arrays."""
    days = sorted({str(d)[:10] for ds, _ in series.values() for d in ds})
    at = {d: i for i, d in enumerate(days)}
    net = {}
    for x, (ds, vs) in series.items():
        a = np.full(len(days), np.nan)
        for d, v in zip(ds, vs):
            a[at[str(d)[:10]]] = float(v)
        net[x] = a
    return days, net


def due(last_day: str, asof: date) -> bool:
    return date.fromisoformat(last_day) + timedelta(days=LAG_DAYS) <= asof


def weekly_intents(freezes: list[dict], series: dict, asof: date, *, have=None, factors=None,
                   factor_cost=None) -> tuple[list[ST.Intent], dict]:
    """The intents of tonight's due weeks, and counts. ``have(key)`` (the store's ``get``) skips keys already
    written, to keep the journal entry small. Writing them again would be a duplicate in any case."""
    days, net = _days_and_net(series)
    weeks: dict = {}
    for fr in freezes:
        weeks.update(ER.week_records(fr, days, net, None, factors, factor_cost))
    out, counts = [], {"weeks_due": 0, "weeks_pending": 0, "elond_due": 0, "families": len(weeks)}
    for fam, snaps in sorted(weeks.items()):
        for s in snaps:
            last = next(iter(s.values()))["last_day"]
            if not due(last, asof):
                counts["weeks_pending"] += 1
                continue
            key = ("eprocess_week", fam, last)
            counts["weeks_due"] += 1
            if have is not None and have(key) is not None:
                continue
            out.append(ST.Intent("eprocess_week", key, ER.sealed_week(fam, s)))
    wk_last = {}
    for snaps in weeks.values():
        for s in snaps:
            c = next(iter(s.values()))
            wk_last[c["week"]] = c["last_day"]
    for step in ER.elond_path(freezes, weeks):
        last = wk_last[step["week"]]
        if not due(last, asof):
            continue
        key = ("eprocess_elond", "all", last)
        counts["elond_due"] += 1
        if have is not None and have(key) is not None:
            continue
        out.append(ST.Intent("eprocess_elond", key, ER.sealed_elond(step, last)))
    return out, counts


def freeze_intent(freeze: dict) -> ST.Intent:
    """The ``eprocess_freeze`` record of one batch, written once at freeze."""
    return ST.Intent("eprocess_freeze", ("eprocess_freeze", freeze["batch"]), freeze)


def freezes_from(records_of_type) -> list[dict]:
    """The freeze records in the ledger, in batch order (enrolment order across batches)."""
    return [r["payload"] for r in sorted(records_of_type("eprocess_freeze"), key=lambda r: r["payload"]["batch"])]
