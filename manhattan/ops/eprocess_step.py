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


def _stored_differs(key, intent, have) -> bool | None:
    """None: not stored; False: stored with the same public digest (a duplicate); True: a different digest."""
    old = have(key) if have is not None else None
    if old is None:
        return None
    return (old.get("payload") or {}).get("payload_sha256") != intent.payload.get("payload_sha256")


def _first_test(f: dict, fdays: list[str]) -> tuple[int, str]:
    """A family's first test week (absolute week id) and its due day (its last day + 7, section 6.6), on the
    family's own days, or on weekdays when no member has a series tonight."""
    freeze_day = str(f["enrolment_time"])[:10]
    if not fdays or fdays[-1] <= freeze_day:
        d0 = date.fromisoformat(freeze_day)
        fdays = [(d0 + timedelta(days=k)).isoformat() for k in range(-7, 22)
                 if (d0 + timedelta(days=k)).weekday() < 5]
    wk = ER.weeks_of(fdays)
    fw = ER.first_test_week(fdays, f["enrolment_time"])
    idx = wk[min(fw, len(wk) - 1)]
    return ER.week_id(fdays[idx[0]]), ER._due_day(fdays[idx[-1]])


def _recorded_by(f: dict, x: str, days, net, cal, seen, cutoff: str, asof: date) -> int:
    """Start-up days of member ``x`` (before the family's first test week) with a value first seen by ``cutoff``.
    A value with an unknown first-seen day counts as seen tonight (G0); with no first-seen data at all (an old
    caller) every value counts as on time."""
    fdays = ER.family_days(f, days, cal)
    wk = ER.weeks_of(fdays)
    fw = ER.first_test_week(fdays, f["enrolment_time"])
    first_test_day = fdays[wk[fw][0]] if fw < len(wk) else "9999-12-31"
    at = {d: k for k, d in enumerate(days)}
    sx = seen.get(x)
    n = 0
    for d in fdays:
        if d >= first_test_day or (cal.get(x) is not None and d not in cal[x]):
            continue
        k = at[d]
        if not np.isfinite(net[x][k]):
            continue
        s = None if sx is None else (sx[k] if sx[k] is not None else asof.isoformat())
        n += int(s is None or s <= cutoff)
    return n


def weekly_intents(freezes: list[dict], series: dict, asof: date, *, have=None, factors=None,
                   factor_cost=None, check_startup: bool | None = None) -> tuple[list[ST.Intent], dict]:
    """The intents of tonight's due weeks, and counts (reviews E1-E5, U2/U8 and G0-G3 applied).

    - Each family runs on its own members' calendar. A value first seen after its week was due enters the next due
      week (``eprocess_record.late_shift``); an unknown first-seen day is tonight (G0); ``s_w`` counts the trading
      days covered (G1).
    - **Coverage, decided once (G3).** With the C9 start-up wired (``check_startup``, default
      ``startup_state.ENABLED``), it is a freeze fact: the freeze record's ``startup_days`` and ``burn_in``, and each
      night every member's start-up state must match the frozen digest (U8); a mismatch stops that family only.
      Otherwise it is decided by the values first seen by the family's first test week's due day: a member short of
      252 start-up days gets 3.1 §2.2's burn-in fallback (C9 rule 4) for its hypothesis component and the
      portfolio, recorded once on a public ``eprocess_coverage`` record. A family is never waited for after that
      day, so e-LOND waits at most until it, which is when the week becomes due anyway.
    - **A member with no series tonight** (E3): its family writes nothing tonight (``families_waiting``) and enters
      e-LOND idle, at wealth 1 with no guard (G3).
    - **Conflicts stop (G2).** An existing key is compared by its public digest (canonical rounding): the same
      digest is skipped; a different one is written once more, so the store records a ``conflict``, and that
      family writes nothing after it tonight, and no e-LOND step is written, until the custodian resolves it.
      ``families_stopped`` and ``conflicts`` are the health alarm."""
    from . import startup_state as SS
    check = SS.ENABLED if check_startup is None else bool(check_startup)
    days, net, cal, seen = _days_and_net(series)
    out = []
    counts = {"weeks_due": 0, "weeks_pending": 0, "elond_due": 0, "families": 0, "families_waiting": 0,
              "families_stopped": 0, "conflicts": 0, "startup_mismatch": 0, "coverage_decided": 0}
    write, idle, burn_extra, undecided = [], {}, {}, {}
    for fr in freezes:
        for f in fr["families"]:
            counts["families"] += 1
            fam, xs = f["family"], [m["executable"] for m in f["members"]]
            first_wk, due_day = _first_test(f, ER.family_days(f, days, cal))
            frozen = check and all(x in (fr.get("startup_sha256") or {}) for x in xs)
            decided = frozen or asof.isoformat() >= due_day
            if any(x not in net for x in xs):
                counts["families_waiting"] += 1
                if decided:
                    idle[fam] = first_wk
                else:
                    undecided[fam] = first_wk
                continue
            if frozen:
                fz = date.fromisoformat(str(f["enrolment_time"])[:10])
                ok = all(SS.matches_freeze(fr, x, SS.state_of([d for d in days if d in cal[x]],
                                                              [net[x][k] for k, d in enumerate(days) if d in cal[x]],
                                                              fz)) for x in xs)
                if not ok:                                   # U8: the start-up differs from the frozen one
                    counts["startup_mismatch"] += 1
                    counts["families_waiting"] += 1
                    idle[fam] = first_wk
                    continue
                write.append((fr, f))
                continue
            if not decided:
                if not ER.startup_covered(f, days, net, cal):
                    counts["families_waiting"] += 1
                    undecided[fam] = first_wk
                continue                                     # nothing of this family is due before its due day
            short = sorted({m["hypothesis"] for m in f["members"]
                            if not f.get("burn_in", {}).get(m["hypothesis"])
                            and _recorded_by(f, m["executable"], days, net, cal, seen, due_day, asof)
                            < ER.STARTUP_DAYS})
            burn = {h: True for h in short}
            if burn:
                burn["portfolio"] = True
            rec = {"family": fam, "decided_on": due_day, "burn_in": sorted(burn),
                   "rule": "C9 rule 4: start-up days first seen by the first test week's due day"}
            rec["payload_sha256"] = ER.public_digest(rec)
            key = ("eprocess_coverage", fam)
            it = ST.Intent("eprocess_coverage", key, rec)
            diff = _stored_differs(key, it, have)
            if diff is None:
                out.append(it)
                counts["coverage_decided"] += 1
            elif diff:
                out.append(it)
                counts["conflicts"] += 1
                counts["families_stopped"] += 1
                idle[fam] = first_wk
                continue
            burn_extra[fam] = burn
            write.append((fr, f))
    weeks: dict = {}
    stopped = False
    for fr, f in write:
        fam = f["family"]
        recs = ER.week_records({**fr, "families": [f]}, days, net, None, factors, factor_cost, calendars=cal,
                               seen=seen or None, asof=asof, burn_in=burn_extra)[fam]
        weeks[fam] = recs
        for snaps in recs:
            last = next(iter(snaps.values()))["last_day"]
            if not due(last, asof):
                counts["weeks_pending"] += 1
                continue
            counts["weeks_due"] += 1
            key = ("eprocess_week", fam, last)
            it = ST.Intent("eprocess_week", key, ER.sealed_week(fam, snaps))
            diff = _stored_differs(key, it, have)
            if diff is None:
                out.append(it)
            elif diff:                                       # G2: record the conflict, then stop this family
                out.append(it)
                counts["conflicts"] += 1
                counts["families_stopped"] += 1
                stopped = True
                break
    if stopped or counts["families_stopped"]:
        return out, counts                                   # G2: no e-LOND step while a family is stopped
    wk_last: dict = {}
    for recs in weeks.values():
        for snaps in recs:
            c = next(iter(snaps.values()))
            wk_last[c["week"]] = max(wk_last.get(c["week"], ""), c["last_day"])
    hold = min(undecided.values(), default=None)             # weeks an undecided family may still join
    for step in ER.elond_path(freezes, weeks, idle):
        last = wk_last.get(step["week"])
        if last is None or not due(last, asof) or (hold is not None and step["week"] >= hold):
            continue
        counts["elond_due"] += 1
        key = ("eprocess_elond", "all", last)
        it = ST.Intent("eprocess_elond", key, ER.sealed_elond(step, last))
        diff = _stored_differs(key, it, have)
        if diff is None:
            out.append(it)
        elif diff:
            out.append(it)
            counts["conflicts"] += 1
            break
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
