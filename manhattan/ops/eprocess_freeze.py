"""The freeze-night computation of the weekly e-process (review U8; C9 with amendment C9-A1), behind the C9 flag.

On the night a batch is frozen, the sealed runner writes its ``eprocess_freeze`` record (``eprocess_record.
freeze_record``): the enrolled families, their γ positions and members, and the **sealed** start-up state that every
later night is checked against (``startup_state.matches_freeze``, U8). This module builds that record from what the
runner computed tonight, in memory, and refuses the freeze when any rule fails, writing nothing:

1. **C9 is on** (``startup_state.ENABLED``). With the flag off there is no start-up window, so nothing is frozen.
2. **One anchor (review H3).** Every member's prediction has a *witnessed* registration, and all of them fall on the
   same day. That day is the freeze day: the start-up state ends at the last session strictly before it (C9-A1 rule
   6), and the e-process's first test week starts after it. A provisional registration, or members whose witnessed
   days differ, refuse the batch.
3. **Configuration (review H1b).** Every member is in tonight's batch manifests and has every source it needs
   (``eprocess_step.config_problems``); otherwise the freeze is refused, naming the members.
4. **Freeze order (CORE_FACTORS_DRAFT).** The core factors are frozen first (``eprocess_record.core_factor_record``),
   or the batch is explicitly ``unhedged_for_life`` (recorded on every record of its families).
5. **The start-up state.** Each member's state is ``startup_state.state_of`` of its series: the last 756 sessions
   strictly before the freeze day (C9-A1), rounded (U7) and sealed in the record; its public digest is
   ``eprocess_record.startup_digest``.
6. **The factors slot, one per family (review U8-2).** With frozen core factors and chat 01's core-factor API
   (``manhattan.factors.core`` at 5a7003a2 or later, or a provider with the same signatures): on the family's own
   calendar, its window is the last 756 sessions strictly before the freeze day (C9-A1). Then
   ``names = hedge_names(domain, equity=...)`` (or the names given),
   ``use, rows = regression_set(series, names, window_days, min_rows=252)``,
   ``C, closed, live = hedge_matrix(series, use, window_days)`` and ``X = C[rows]``. Fewer than 252 rows, or a
   non-finite value in X, refuses the freeze (C9 rule 4): nothing is filled. :func:`core_api` is the one place
   that adapts to the API; an older module (no ``regression_set``, or a 2-tuple ``hedge_matrix``) is refused with
   a :class:`FreezeError`.
7. **Every refusal is a FreezeError (review U8-4)**, checked before any computation: the C9 flag, the anchor, the
   configuration, the freeze order, the core-factor record's hash and the core-factors-with-unhedged conflict.
"""
from __future__ import annotations

from datetime import date, datetime, timezone

import numpy as np

from . import eprocess_record as ER
from . import eprocess_step as ES
from . import startup_state as SS
from . import store as ST


class FreezeError(ValueError):
    """The freeze is refused; nothing is written."""


def registration_time(stamp) -> datetime:
    """A witnessed registration time: a full ISO-8601 stamp with an offset, as UTC (review U8-5). A date-only
    stamp, or one without an offset, is refused."""
    txt = str(stamp)
    try:
        t = datetime.fromisoformat(txt.replace("Z", "+00:00"))
    except ValueError:
        raise FreezeError(f"registration time {txt!r} is not an ISO-8601 time") from None
    if "T" not in txt or t.tzinfo is None:
        raise FreezeError(f"registration time {txt!r} has no time of day or no offset: a witnessed registration "
                          "carries a full UTC time")
    return t.astimezone(timezone.utc)


def anchor_day(families: list[dict], registrations: dict) -> tuple[date, str]:
    """Review H3: the single anchor of a batch. ``registrations``: {executable: its prediction's registration}.
    Returns (freeze day = the UTC date of the witnessed registrations, enrolment time = the latest of them, as
    ``YYYY-MM-DDTHH:MM:SSZ``) or raises :class:`FreezeError`."""
    days, times = set(), []
    for f in families:
        for m in f["members"]:
            reg = registrations.get(m["executable"])
            if reg is None:
                raise FreezeError(f"{m['executable']}: no registration")
            if reg.get("registration_status") != "witnessed":
                raise FreezeError(f"{m['executable']}: the registration is not witnessed yet")
            t = registration_time(reg.get("registration_utc"))
            days.add(t.date())
            times.append(t)
    if len(days) != 1:
        raise FreezeError("the members' witnessed registration days differ ("
                          + ", ".join(sorted(d.isoformat() for d in days)) + "): one batch, one anchor")
    return days.pop(), max(times).strftime("%Y-%m-%dT%H:%M:%SZ")


def hedge_window(days: list[str], freeze_day: date) -> list[str]:
    """The last :data:`eprocess_record.L_BETA` sessions strictly before the freeze day (C9-A1)."""
    fz = freeze_day.isoformat()
    return [d for d in days if d < fz][-ER.L_BETA:]


def core_api(provider=None):
    """Chat 01's core-factor API (``manhattan.factors.core``, imported lazily when no provider is given), checked
    for the 5a7003a2 signatures: ``regression_set(series, names, days, min_rows=...)`` and a 3-tuple
    ``hedge_matrix``. The one place that adapts to the API (review U8-1)."""
    if provider is None:
        try:
            import importlib
            provider = importlib.import_module("manhattan.factors.core")
        except ImportError:
            raise FreezeError("chat 01's core-factor module (manhattan.factors.core) is not installed") from None
    if not callable(getattr(provider, "regression_set", None)) or not callable(getattr(provider, "hedge_matrix",
                                                                                     None)):
        raise FreezeError("core-factor API < 5a7003a2: no regression_set / hedge_matrix")
    return provider


def factors_slot(provider, factor_series: dict, names, days: list[str]) -> dict:
    """One family's factors: ``{"dates", "returns": {factor: [...]}}`` over its hedge window ``days``, through
    :func:`core_api` (module docstring, item 6). Fail-closed: fewer than 252 regression rows, or any non-finite
    value in them, raise :class:`FreezeError`; no value is filled."""
    api = core_api(provider)
    window = np.array(days, dtype="datetime64[D]")
    use, rows = api.regression_set(factor_series, list(names), window, min_rows=ER.L_BETA_MIN)
    use, rows = list(use), np.asarray(rows, bool)
    if not use:
        raise FreezeError("no core factor is live over the hedge window")
    out = api.hedge_matrix(factor_series, use, window)
    if not isinstance(out, tuple) or len(out) != 3:
        raise FreezeError("core-factor API < 5a7003a2: hedge_matrix must return (C, closed, live)")
    C = np.asarray(out[0], float)
    if rows.shape != (len(days),) or C.shape != (len(days), len(use)):
        raise FreezeError("the core-factor API returned a matrix or row mask of the wrong shape")
    if rows.sum() < ER.L_BETA_MIN:                       # the caller enforces 252 (C9 rule 4): never fill
        raise FreezeError(f"the hedge window holds {int(rows.sum())} regression rows, fewer than {ER.L_BETA_MIN}")
    X = C[rows]
    if not np.isfinite(X).all():
        raise FreezeError("the regression rows hold a missing factor return: nothing is filled")
    keep = np.flatnonzero(rows)
    return {"dates": [days[i] for i in keep],
            "returns": {n: [float(f"{X[k, j]:.12g}") for k in range(len(keep))] for j, n in enumerate(use)}}


def _names_for(f: dict, factor_names, provider, domains: dict | None, equity) -> list:
    """A family's hedge names: ``factor_names[family]`` when a dict, ``hedge_names(domain, equity=...)`` from the
    API when ``domains`` names the family's domain, else the names given for every family."""
    if isinstance(factor_names, dict):
        if f["family"] not in factor_names:
            raise FreezeError(f"{f['family']}: no hedge names")
        return list(factor_names[f["family"]])
    if domains and f["family"] in domains and hasattr(provider, "hedge_names"):
        return list(provider.hedge_names(domains[f["family"]], equity=equity))
    return list(factor_names)


def reconstructed_from_seen(dates, seen, calendar) -> dict:
    """Master's U8-3 rule: a start-up day is reconstructed when its value's first-seen day is after that day's next
    session on the family calendar (it was not captured in time to be used live). An unknown first-seen day counts
    as seen tonight (G0), so it is reconstructed too. {day: bool}."""
    cal = sorted({str(d)[:10] for d in calendar})
    nxt = {d: cal[i + 1] if i + 1 < len(cal) else "9999-12-31" for i, d in enumerate(cal)}
    out = {}
    for d, sn in zip(dates, seen):
        d = str(d)[:10]
        out[d] = sn is None or str(sn)[:10] > nxt.get(d, d)
    return out


def _reconstructed_for(reconstructed, x: str, series_x, calendar):
    """The labeller of member ``x``: the explicit override (tests), else :func:`reconstructed_from_seen` when its
    series carries first-seen days, else none (every day counts as recorded live)."""
    if reconstructed is not None:
        if isinstance(reconstructed, dict):
            return reconstructed.get(x)
        return lambda d: reconstructed(x, d)
    if len(series_x) > 2 and series_x[2] is not None:
        lab = reconstructed_from_seen(series_x[0], series_x[2], calendar)
        return lambda d: lab.get(str(d)[:10], True)
    return None


def freeze_night(batch: str, families: list[dict], registrations: dict, series: dict, *, executables: dict,
                 sources, prior_enrolled: int, core_factors: dict | None = None, unhedged_for_life: bool = False,
                 factor_provider=None, factor_series: dict | None = None, factor_names=(), domains=None,
                 equity=None, reconstructed=None) -> ST.Intent:
    """The ``eprocess_freeze`` intent of one batch, or :class:`FreezeError` (nothing written).

    ``families``: [{"family", "members": [{"executable", "hypothesis"}]}] (the surviving primaries); ``series``:
    {executable: (dates, net[, seen])} computed tonight from the first-seen captures; ``executables``: tonight's
    compiled executables by id; ``sources``: the run's configured sources. ``factor_names``: the hedge names for
    every family, or {family: names}; with ``domains`` ({family: domain}) the API's ``hedge_names(domain,
    equity=equity)`` gives them (U8-2). ``reconstructed``: an explicit override of which start-up days were reconstructed (option A), as
    ``f(executable, day) -> bool`` or {executable: f(day)}; by default derived from each series' first-seen days
    (:func:`reconstructed_from_seen`, master's U8-3 rule); counted publicly as ``startup_reconstructed_days``. ``factor_provider`` None imports chat 01's module."""
    if not SS.ENABLED:
        raise FreezeError("the C9 start-up window is off: no freeze record is written")
    freeze_day, enrolment_time = anchor_day(families, registrations)
    bad = ES.config_problems([{"families": families}], executables, sources)
    if bad:
        raise FreezeError("the configuration cannot compute enrolled member(s): "
                          + "; ".join(f"{k} ({v})" for k, v in sorted(bad.items())))
    if core_factors is None and not unhedged_for_life:
        raise FreezeError("no batch is frozen before the core factors: pass the frozen core-factor record, or "
                          "unhedged_for_life=True")
    if core_factors is not None:                                      # U8-4: before any computation
        if unhedged_for_life:
            raise FreezeError("unhedged_for_life with frozen core factors: choose one")
        if not isinstance(core_factors, dict) or not core_factors.get("definitions") \
                or core_factors.get("sha256") != ER.core_factor_record(core_factors["definitions"])["sha256"]:
            raise FreezeError("core_factors is not a frozen core-factor record (definitions and their SHA-256)")
        if factor_series is None:
            raise FreezeError("frozen core factors need tonight's factor series")
        api = core_api(factor_provider)
    startup = {}
    for f in families:
        missing = [m["executable"] for m in f["members"] if m["executable"] not in series]
        if missing:
            raise FreezeError(f"{missing[0]}: no series tonight")
        cal = {str(d)[:10] for m in f["members"] for d in series[m["executable"]][0]}     # the family calendar
        for m in f["members"]:
            x = m["executable"]
            ds, net = series[x][0], series[x][1]
            startup[x] = SS.state_of(ds, np.asarray(net, float), freeze_day,
                                     _reconstructed_for(reconstructed, x, series[x], cal))
    factors: dict = {}
    if core_factors is not None:
        by_family = {}
        for f in families:                                   # U8-2: the family's own calendar and hedge names
            cal = sorted({str(d)[:10] for m in f["members"] for d in series[m["executable"]][0]})
            by_family[f["family"]] = factors_slot(api, factor_series,
                                                  _names_for(f, factor_names, api, domains, equity),
                                                  hedge_window(cal, freeze_day))
        factors = {"by_family": by_family}
    rec = ER.freeze_record(batch, enrolment_time, families, prior_enrolled, startup, factors,
                           core_factors=core_factors, unhedged_for_life=unhedged_for_life)
    return ES.freeze_intent(rec)
