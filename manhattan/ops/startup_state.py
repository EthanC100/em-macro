"""The sealed start-up window of a forward attempt (v4.0 C9, with amendment C9-A1): a PROPOSAL behind a disabled flag.

Master's decision (under Ethan's delegation, 22 December 2026): draft it as a proposal behind a disabled flag, to be
reviewed with N1's merge. **The live access rules are unchanged:** ``manhattan/access.py`` and
``manhattan/ops/runner.py`` are wired to this module only by the unapplied patch
``docs/manhattan/ops/drafts/access-startup-state.patch``. With the patch applied and :data:`ENABLED` still
``False``, every attempt declares and opens exactly what it does today, a declared start-up window is refused, and
the e-process series is refused (review U2), so the nightly step does not run.

**What it is.** The weekly e-process needs each primary executable's daily net returns from before its freeze: the
hedge β and its ridge κ use the last **756 sessions** (3.1 §2.2), and the EWMA scale and the VR window the last
**252 recorded sessions** (§2.4, §6.7). C9-A1 rule 6 (decided by master, chat 01's PROTOCOL_v4.0_NOTES @ b29cbefa):
the window is counted in sessions and **ends at the last session strictly before the freeze day**, whatever the
first observation (review U1). Those days are after the exploration fence: only the sealed runner computes them,
from first-seen captures, in memory.

**Declared read and the state taken from it.**

    warm-up (signal history) | startup_state (declared read)                         | evaluation
                             | READ_WEEKDAYS weekdays before the freeze .. first observation - 1 | first obs ..
    state = the executable's last 756 sessions strictly before the freeze (sessions = the days it has a value)

- The declared ``startup_state`` window starts :data:`READ_WEEKDAYS` weekdays before the freeze day and ends the day
  before the evaluation window, so every day the bound computation reads is declared. It is fixed by the freeze day
  (the witnessed registration) and the first observation.
- :data:`READ_WEEKDAYS` = 830 holds at least 756 sessions on any calendar with 237 or more sessions a year (U5).
- The **state** (:func:`split`) is the last 756 sessions strictly before the freeze day. Days from the freeze day to
  the day before the first observation are read but are neither state nor observations; the e-process series leaves
  them out (missing days).

Rules for a ``startup_state`` window (:func:`check_declaration`, called from ``access.check_declaration``):
forward observations only, at most one, role ``forward``, the evaluation window's domain and data identity, the
bounds above, the signal warm-up (if any) ending the day before it, and D-3 fail-closed on reserve windows.

**Never displayed, never public.** The window's dates are public (part of the declaration); its values are not.
``forward.plan`` emits observations only from the first observation, and ``access.result_fits`` refuses earlier
dates. The state goes only to the sealed ``startup`` of the batch's ``eprocess_freeze`` record (public: a digest and
day counts) and, in memory, to the nightly e-process step, which checks it against the frozen digest every night
(:func:`matches_freeze`, U8; rounded first, U7). :func:`assert_not_public` is the test-side check (U6: it also looks
for the Store's own fixed-point formatting).
"""
from __future__ import annotations

import json
from datetime import date, timedelta

import numpy as np

from . import eprocess_record as ER

ENABLED = False                     # the proposal's flag; flipped only by the reviewed change with N1, never at run
PURPOSE = "startup_state"
HEDGE_SESSIONS = ER.L_BETA          # 756: the hedge window (C9-A1)
STATE_SESSIONS = ER.STARTUP_DAYS    # 252: the EWMA and VR windows
READ_WEEKDAYS = 830                 # >= 756 sessions at 237+ sessions a year (U5)


class StartupStateError(ValueError):
    """A start-up window declaration or use that the proposal refuses."""


def _weekdays_before(day: date, n: int) -> date:
    d, k = day, 0
    while k < n:
        d -= timedelta(days=1)
        if d.weekday() < 5:
            k += 1
    return d


def bounds(freeze_day: date, first_observation: date) -> tuple[date, date]:
    """The declared read of the start-up window: from :data:`READ_WEEKDAYS` weekdays before the freeze day to the day
    before the first observation (contiguous with the evaluation window, so every day read is declared)."""
    if first_observation < freeze_day:
        raise StartupStateError("the first observation is on or after the freeze day")
    return _weekdays_before(freeze_day, READ_WEEKDAYS), first_observation - timedelta(days=1)


def check_declaration(kind: str, windows, evaluation, *, freeze: date | None = None,
                      forward_role: str = "forward") -> None:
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
    if freeze is None:
        raise StartupStateError("a start-up window needs the recorded freeze day")
    w = ss[0]
    if w.role != forward_role or w.domain != evaluation.domain or w.data_hash != evaluation.data_hash:
        raise StartupStateError("the start-up window is forward-role, in the evaluation window's domain and data")
    if (w.start, w.end) != bounds(freeze, evaluation.start):
        raise StartupStateError(f"the start-up window runs from {READ_WEEKDAYS} weekdays before the freeze day to "
                                "the day before the evaluation window")
    for warm in (x for x in windows if x.purpose == "signal_warmup"):
        if warm.end != w.start - timedelta(days=1):
            raise StartupStateError("the signal warm-up ends the day before the start-up window")


def signal_start(freeze_day: date, first_observation: date) -> date:
    """The first day the bound computation's returns are used: the start-up read's start with the proposal on, the
    first observation otherwise (today)."""
    return bounds(freeze_day, first_observation)[0] if ENABLED else first_observation


def _days(res) -> list[str]:
    return [str(d)[:10] for d in np.asarray(res.dates).astype("datetime64[D]")]


def state_of(dates, net, freeze_day: date, reconstructed=None) -> dict:
    """The start-up state of one executable from its own dated values: the last :data:`HEDGE_SESSIONS` days strictly
    before the freeze day on which it has a value, rounded (U7): ``{"dates", "net", "reconstructed"}``, the shape
    ``eprocess_record.freeze_record`` seals."""
    fz = freeze_day.isoformat()
    pairs = [(str(d)[:10], float(v)) for d, v in zip(dates, net) if str(d)[:10] < fz and np.isfinite(v)]
    pairs = pairs[-HEDGE_SESSIONS:]
    st = ER.canonical({"dates": [d for d, _ in pairs], "net": [v for _, v in pairs]})
    st["reconstructed"] = [bool(reconstructed(d)) if reconstructed else False for d, _ in pairs]
    return st


def split(res, freeze_day: date, reconstructed=None) -> dict:
    """The start-up state of a bound computation (:func:`state_of` on its dates and net returns)."""
    return state_of(_days(res), np.asarray(res.net, dtype=float), freeze_day, reconstructed)


def series(res, freeze_day: date, first_observation: date | None = None) -> tuple[list[str], np.ndarray]:
    """The e-process step's series of one executable: its start-up state days, then every day from the first
    observation (the days between the freeze and the first observation are left out: missing). Refused while the
    proposal is off (U2): with no start-up window the days before the first observation are the signal warm-up,
    whose returns are computed and discarded."""
    if not ENABLED:
        raise StartupStateError("the e-process series needs the start-up window (flag off)")
    first = first_observation or freeze_day
    st = split(res, freeze_day)
    days = _days(res)
    net = np.asarray(res.net, dtype=float)
    fwd = [i for i, d in enumerate(days) if d >= first.isoformat()]
    return st["dates"] + [days[i] for i in fwd], np.concatenate([np.asarray(st["net"], float), net[fwd]])


def matches_freeze(freeze: dict, executable: str, startup: dict) -> bool:
    """The night's recomputed start-up state is the one the freeze record sealed: the same rounded digest
    (``eprocess_record.startup_digest``; U7). A mismatch means the captures or the computation differ from the
    freeze's: the family stops (U8, G2)."""
    want = (freeze.get("startup_sha256") or {}).get(executable)
    return want is not None and ER.startup_digest(startup) == want


def _values(startup: dict) -> set[str]:
    from manhattan import spec as S
    out = set()
    for v in startup.get("net", []):
        if v == v and float(v) != 0.0:
            for x in (float(v), round(float(v), 12)):
                out.add(repr(x))
                out.add(json.loads(S.canonical_bytes({"v": x}))["v"])      # the Store's fixed point (U6)
    return {str(x) for x in out}


def assert_not_public(startup: dict, payloads) -> None:
    """Test-side check: no start-up net value appears in any public payload, in Python's repr or in the Store's
    canonical (fixed-point) formatting."""
    vals = _values(startup)
    text = json.dumps(list(payloads), sort_keys=True, default=str)
    hits = sorted(v for v in vals if v in text)
    if hits:
        raise AssertionError(f"{len(hits)} start-up value(s) in a public payload")
