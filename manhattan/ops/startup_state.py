"""The sealed start-up window of a forward attempt (v4.0 C9, option A): a PROPOSAL behind a disabled flag.

Master's decision (under Ethan's delegation, 22 December 2026): draft it as a proposal behind a disabled flag, to be
reviewed with N1's merge. **The live access rules are unchanged:** ``manhattan/access.py`` and
``manhattan/ops/runner.py`` are wired to this module only by the unapplied patch
``docs/manhattan/ops/drafts/access-startup-state.patch``. With the patch applied and :data:`ENABLED` still
``False``, every attempt declares and opens exactly what it does today, and a declared start-up window is refused.

**What it is.** The weekly e-process needs each primary executable's daily net returns over at least 252 trading
days before its forward observations (the EWMA scale, the VR window and the hedge β/κ; Protocol 3.1 §2.4, §6.7).
Those days are after the exploration fence. Only the sealed runner computes them, from the first-seen captures,
in memory. Today's forward attempt declares only its evaluation window and the signal warm-up, whose returns are
computed and discarded. The proposal adds a third declared window:

    warm-up (signal history)  |  startup_state (C9 state only)  |  evaluation (forward observations)
    start-up start − warm-up  ..  first observation − CALENDAR_DAYS  ..  first observation − 1  |  first observation ..

Rules for a ``startup_state`` window (:func:`check_declaration`, called from ``access.check_declaration``):
- forward observations only, at most one, role ``forward``, the evaluation window's domain and data identity;
- it ends the day before the evaluation window and starts exactly :data:`CALENDAR_DAYS` before it, so the
  e-process series of a prediction always starts on the same day (week indices and hash chains depend on it);
- the signal warm-up, when declared, ends the day before the start-up window (the signal needs its history before
  the first start-up day too);
- like the warm-up, it fails closed on any configured reserve window (owner decision D-3).

**Never displayed, never public.** The window's dates are public (they are part of the declaration). Its values
are not:
- ``forward.plan`` emits observations only from the first observation, and ``access.result_fits`` refuses any
  result dated on or before the evaluation window's start. So no start-up value is ever an observation;
- the start-up net returns go only to the C9 start-up state: the sealed ``startup`` of the batch's
  ``eprocess_freeze`` record (public: a digest and day counts) and, in memory, the nightly e-process step, whose
  records are sealed;
- :func:`assert_not_public` is the test-side check that no start-up value appears in any public payload.
"""
from __future__ import annotations

from datetime import date, timedelta

import numpy as np

from . import eprocess_record as ER

ENABLED = False                     # the proposal's flag; flipped only by the reviewed change with N1, never at run
PURPOSE = "startup_state"
STARTUP_DAYS = ER.STARTUP_DAYS      # 252 recorded trading days
CALENDAR_DAYS = 380                 # 252 trading days plus holidays and a margin (252 weekdays ≈ 353 calendar days)


class StartupStateError(ValueError):
    """A start-up window declaration or use that the proposal refuses."""


def bounds(first_observation: date) -> tuple[date, date]:
    """The start-up window of a prediction: fixed by its first observation, so it never moves between nights."""
    return first_observation - timedelta(days=CALENDAR_DAYS), first_observation - timedelta(days=1)


def check_declaration(kind: str, windows, evaluation, *, forward_role: str = "forward") -> None:
    """The declaration rules for ``startup_state`` windows (``windows``: ``access.DeclaredWindow``-like objects with
    id, domain, start, end, role, purpose, data_hash). Raises :class:`StartupStateError`; returns when there is no
    start-up window or it is a valid one."""
    ss = [w for w in windows if w.purpose == PURPOSE]
    if not ss:
        return
    if not ENABLED:
        raise StartupStateError("start-up state windows are a proposal behind a disabled flag (C9, reviewed with N1)")
    if kind != "forward_observation":
        raise StartupStateError("only forward observations declare a start-up state window")
    if len(ss) > 1:
        raise StartupStateError("at most one start-up state window")
    w = ss[0]
    if w.role != forward_role or w.domain != evaluation.domain or w.data_hash != evaluation.data_hash:
        raise StartupStateError("the start-up window is forward-role, in the evaluation window's domain and data")
    if (w.start, w.end) != bounds(evaluation.start):
        raise StartupStateError(f"the start-up window runs from {CALENDAR_DAYS} days before the evaluation window "
                                "to the day before it")
    for warm in (x for x in windows if x.purpose == "signal_warmup"):
        if warm.end != w.start - timedelta(days=1):
            raise StartupStateError("the signal warm-up ends the day before the start-up window")


def warmup_end(evaluation_start: date) -> date:
    """With the proposal on, the signal warm-up ends the day before the start-up window (else before evaluation)."""
    return bounds(evaluation_start)[0] - timedelta(days=1) if ENABLED else evaluation_start - timedelta(days=1)


def signal_start(evaluation_start: date) -> date:
    """The first day the bound computation's returns are used: the start-up start with the proposal on."""
    return bounds(evaluation_start)[0] if ENABLED else evaluation_start


def _days(res) -> list[str]:
    return [str(d)[:10] for d in np.asarray(res.dates).astype("datetime64[D]")]


def split(res, first_observation: date, reconstructed=None) -> dict:
    """The start-up part of a bound computation: ``{"dates", "net", "reconstructed"}`` over the start-up window,
    the shape ``eprocess_record.freeze_record`` seals. ``reconstructed``: a function of the day (``forward.
    reconstructed`` bound to the captures), else every day is labelled not reconstructed."""
    lo, hi = (d.isoformat() for d in bounds(first_observation))
    days = _days(res)
    keep = [i for i, d in enumerate(days) if lo <= d <= hi]
    net = np.asarray(res.net, dtype=float)
    return {"dates": [days[i] for i in keep], "net": [float(net[i]) for i in keep],
            "reconstructed": [bool(reconstructed(days[i])) if reconstructed else False for i in keep]}


def series(res, first_observation: date) -> tuple[list[str], np.ndarray]:
    """The e-process step's series of one executable: every day from the start-up start (start-up and forward
    days together; the step separates them by the freeze record's first test week)."""
    lo = bounds(first_observation)[0].isoformat()
    days = _days(res)
    keep = [i for i, d in enumerate(days) if d >= lo]
    return [days[i] for i in keep], np.asarray(res.net, dtype=float)[keep]


def matches_freeze(freeze: dict, executable: str, startup: dict) -> bool:
    """The night's recomputed start-up part is the one the freeze record sealed (its public digest). First-seen
    values never change, so a mismatch means the captures or the computation differ from the freeze's."""
    want = (freeze.get("startup_sha256") or {}).get(executable)
    return want is not None and ER.public_digest(startup) == want


def _values(startup: dict) -> set[str]:
    out = set()
    for v in startup.get("net", []):
        if v == v and float(v) != 0.0:
            out |= {repr(float(v)), repr(round(float(v), 12))}
    return out


def assert_not_public(startup: dict, payloads) -> None:
    """Test-side check: no start-up net value (rounded as observations round) appears in any public payload."""
    import json
    vals = _values(startup)
    text = json.dumps(list(payloads), sort_keys=True, default=str)
    hits = sorted(v for v in vals if v in text)
    if hits:
        raise AssertionError(f"{len(hits)} start-up value(s) in a public payload")
