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
6. **The factors slot.** With frozen core factors and a factor provider (chat 01's ``manhattan.factors.core`` API):
   ``regression_set(series, names, window_days) -> (factor set, row mask)`` picks the factors live at t-1 and the
   rows where all of them are live and closed (dropping the newest factor while fewer than 252 rows remain), and
   ``hedge_matrix(series, names, days) -> (C, closed, live)`` gives the returns. The hedge window is the last 756
   sessions before the freeze day (at least 252). A factor that is not live is not in K, and is not a missing value.
   The provider is duck-typed, so a synthetic stub stands in until chat 01's code is merged.
"""
from __future__ import annotations

from datetime import date

import numpy as np

from . import eprocess_record as ER
from . import eprocess_step as ES
from . import startup_state as SS
from . import store as ST


class FreezeError(ValueError):
    """The freeze is refused; nothing is written."""


def anchor_day(families: list[dict], registrations: dict) -> tuple[date, str]:
    """Review H3: the single anchor of a batch. ``registrations``: {executable: its prediction's registration}.
    Returns (freeze day, enrolment time = the latest witnessed registration time) or raises :class:`FreezeError`."""
    days, times = set(), []
    for f in families:
        for m in f["members"]:
            reg = registrations.get(m["executable"])
            if reg is None:
                raise FreezeError(f"{m['executable']}: no registration")
            if reg.get("registration_status") != "witnessed":
                raise FreezeError(f"{m['executable']}: the registration is not witnessed yet")
            days.add(str(reg["registration_utc"])[:10])
            times.append(str(reg["registration_utc"]))
    if len(days) != 1:
        raise FreezeError(f"the members' witnessed registration days differ ({', '.join(sorted(days))}): one batch, "
                          "one anchor")
    return date.fromisoformat(days.pop()), max(times)


def hedge_window(days: list[str], freeze_day: date) -> list[str]:
    """The last :data:`eprocess_record.L_BETA` sessions strictly before the freeze day (C9-A1)."""
    fz = freeze_day.isoformat()
    return [d for d in days if d < fz][-ER.L_BETA:]


def factors_slot(provider, factor_series: dict, names, days: list[str]) -> dict:
    """The record's factors: ``{"dates", "returns": {factor: [...]}}`` over the hedge window, through chat 01's API
    (see the module docstring). Rows outside the regression set are NaN (missing); factors outside it are absent."""
    window = np.array(days, dtype="datetime64[D]")
    chosen, rows = provider.regression_set(factor_series, list(names), window)
    chosen = list(chosen)
    if not chosen:
        return {"dates": [], "returns": {}}
    C, closed, live = provider.hedge_matrix(factor_series, chosen, window)
    C = np.where(np.asarray(closed, bool) & np.asarray(live, bool) & np.asarray(rows, bool)[:, None], C, np.nan)
    keep = [i for i in range(len(days)) if np.isfinite(C[i]).all()]
    if len(keep) < ER.L_BETA_MIN:
        raise FreezeError(f"the hedge window holds {len(keep)} complete factor rows, fewer than {ER.L_BETA_MIN}")
    return {"dates": [days[i] for i in keep],
            "returns": {n: [float(f"{C[i, j]:.12g}") for i in keep] for j, n in enumerate(chosen)}}


def freeze_night(batch: str, families: list[dict], registrations: dict, series: dict, *, executables: dict,
                 sources, prior_enrolled: int, core_factors: dict | None = None, unhedged_for_life: bool = False,
                 factor_provider=None, factor_series: dict | None = None, factor_names=()) -> ST.Intent:
    """The ``eprocess_freeze`` intent of one batch, or :class:`FreezeError` (nothing written).

    ``families``: [{"family", "members": [{"executable", "hypothesis"}]}] (the surviving primaries); ``series``:
    {executable: (dates, net[, seen])} computed tonight from the first-seen captures; ``executables``: tonight's
    compiled executables by id; ``sources``: the run's configured sources."""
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
    startup = {}
    for f in families:
        for m in f["members"]:
            x = m["executable"]
            if x not in series:
                raise FreezeError(f"{x}: no series tonight")
            ds, net = series[x][0], series[x][1]
            startup[x] = SS.state_of(ds, np.asarray(net, float), freeze_day)
    factors: dict = {}
    if core_factors is not None:
        if factor_provider is None or factor_series is None:
            raise FreezeError("frozen core factors need the factor provider and tonight's factor series")
        days = sorted({d for st in startup.values() for d in st["dates"]})
        factors = factors_slot(factor_provider, factor_series, factor_names, hedge_window(days, freeze_day))
    with_time = enrolment_time if "T" in enrolment_time else enrolment_time + "T21:00:00Z"
    rec = ER.freeze_record(batch, with_time, families, prior_enrolled, startup, factors, core_factors=core_factors,
                           unhedged_for_life=unhedged_for_life)
    return ES.freeze_intent(rec)
