"""HTE outputs into chat 01's stages (a)-(c) (``manhattan.screen.stages``, picked up byte-identical from
``claude/m01-sim-recovery`` at 6f52767c): the real screen's pre-screen decision.

**What replaces what.** In the real screen, chat 01's :func:`stages.run` decides which executables pass. HTE's own
stage-1 codes (``runner.S1``) are no longer gates there. They become the engine flags :class:`stages.Executable`
takes:
- ``S1 failed`` → ``run_ok = False``;
- ``S1 dominated`` → ``dominated = True``. This is the same sign-blind Hölder bound, and stage (a) retires on it in
  its own order of reasons.

HTE's "degenerate" and "behavioural alias" are not passed on. Stage (a)'s "never holds a position" and "exact alias"
read the positions themselves. Nothing here re-implements a stage. This module only builds the inputs and writes the
records.

**One executable per HTE candidate.** The fields come from the run's frozen view:
- ``id``: the candidate id;
- ``family`` and ``hypothesis``: the family and hypothesis hashes;
- ``variant``: the variant hash (spec and parameters);
- ``registered``: the canonical index (registration order).

The **primary executable** of a variant is its binding with cost model ``c1`` (E11 at multiplier 1) and sizing
``equal`` under the run's 10% volatility target (E7, VT10). Every other binding is a robustness binding: ``c2``, and
``unit_risk``. This follows decisions R2 and R3 (master, 2026-12-21; SCREEN_EXECUTION_PREREG_DRAFT E7, E11 and E14).
Each robustness binding follows its primary executable.

**One series per executable**, on the run's evaluation window ``[warmup, fence)``:
- ``signal`` and ``position``: the signed positions, instruments × periods. The family's sign is already in them,
  so ``predicted_sign`` is +1.
- ``forward_return``: the mark-view return those positions earn under the run's execution
  (``execution.ExecutionContext.inputs``: lag, feature shift).
- ``gross_return``: the vol-scaled gross P&L, ``scale × Σ P·R``.
- ``annual_cost``: the mean of (gross − net) × 252, as a share of capital, at the candidate's own cost multiplier.
- ``known``: the date of each period's return row plus the domain's mark shift, capped at the panel's last date. By
  construction, the panel's fence is the first row whose mark is not known at the window's end.

**Memory.** :func:`stages.run` takes a mapping of series. :class:`LazySeries` keeps only the known dates, gross
returns and cost of every executable. The position arrays are recomputed when a stage reads them. One family is one
batch, since stages (a) to (c) compare executables only within a family.

**Records.** One ``screen_stages_started`` intent, one ``screen_terminal`` per executable (``stages.to_ledger`` plus
the run id) and one ``screen_stages_completed`` record, all in the run's hash-chained attempt log. A batch interrupted
before its completed record is marked ``screen_stages_interrupted`` and redone. Every record is kept.
"""
from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping

import numpy as np

from manhattan.screen import stages as ST

from . import kernels, store

PRIMARY_BINDING = {"cost_model": "c1", "sizing": "equal"}
PERIODS_PER_YEAR = 252


def is_primary(d: dict) -> bool:
    return all(d[k] == v for k, v in PRIMARY_BINDING.items())


def _mark_shift(panel, domain: str) -> int:
    """The domain's mark shift. A vendor panel must state it: a missing timing is refused, never read as 0 (which
    would date every value earlier than it was known; review F3). Synthetic panels mark on the row itself."""
    vendor = hasattr(panel, "market") and hasattr(panel, "meta")
    tm = getattr(panel, "timing", None) or {}
    if domain in tm:
        return int(tm[domain].mark_shift)
    if vendor:
        raise ST.StageInputError(f"vendor panel without timing for domain {domain!r}: known dates cannot be set")
    return 0


class _Compute:
    """Per-candidate inputs from the runner, with a one-entry cache of the heavy arrays."""

    def __init__(self, runner):
        from .runner import _candidate_inputs
        self.r, self._inputs = runner, _candidate_inputs
        self.fence = runner.panel.fence
        self._last: tuple | None = None

    def arrays(self, i: int):
        if self._last is not None and self._last[0] == i:
            return self._last[1]
        d = self.r.view.describe(int(i))
        with np.errstate(all="ignore"):
            Pw, Rw, c, k, rollw, shift = self._inputs(self.r.cache, d, self.r.policy, self.fence, self.r.exec)
        self._last = (i, (d, Pw, Rw, c, k, rollw, shift))
        return self._last[1]

    def light(self, i: int) -> tuple:
        d, Pw, Rw, c, k, rollw, shift = self.arrays(i)
        with np.errstate(all="ignore"):
            o = kernels.stage3_series([Pw], [Rw], [c], [k], self.r.policy, rolls=[rollw], scale_shift=shift)
            g = o["scale"][0] * (Pw * Rw).sum(axis=1)
        cost = g - o["net"][0]
        return g, float(np.nanmean(cost) * PERIODS_PER_YEAR) if cost.size else float("nan")

    def known(self, domain: str, n: int) -> np.ndarray:
        dates = np.asarray(self.r.panel.dates).astype("datetime64[D]")
        rows = self.r.policy.warmup + np.arange(n) + _mark_shift(self.r.panel, domain)
        return dates[np.minimum(rows, dates.size - 1)]


class LazySeries(ST.Series):
    """A :class:`stages.Series` whose position arrays are recomputed on read (``_Compute`` caches the last)."""

    def __init__(self, comp: _Compute, i: int, known: np.ndarray, gross: np.ndarray, annual_cost: float):
        self._comp, self._i = comp, i
        self.known, self.gross_return, self.annual_cost = known, gross, annual_cost

    @property
    def signal(self):
        return self._comp.arrays(self._i)[1].T

    @signal.setter
    def signal(self, _):
        raise AttributeError("read-only")

    position = signal

    @property
    def forward_return(self):
        return self._comp.arrays(self._i)[2].T

    @forward_return.setter
    def forward_return(self, _):
        raise AttributeError("read-only")


class _Series(Mapping):
    def __init__(self, comp: _Compute, idx):
        self._c, self._idx, self._light = comp, {cid: i for cid, i in idx}, {}

    def __getitem__(self, cid):
        i = self._idx[cid]
        if cid not in self._light:
            d = self._c.arrays(i)[0]
            g, cost = self._c.light(i)
            self._light[cid] = (self._c.known(d["domain"], g.size), g, cost)
        return LazySeries(self._c, i, *self._light[cid])

    def __iter__(self):
        return iter(self._idx)

    def __len__(self):
        return len(self._idx)


def executables(runner, s1: np.ndarray) -> list[tuple[ST.Executable, int]]:
    """``(Executable, canonical index)`` for every candidate of the run's view; ``s1`` is pass A's stage-1 array."""
    from .runner import S1
    out = []
    for i in range(len(runner.view)):
        d = runner.view.describe(i)
        cfg = runner.view.canonical_config(i)
        out.append((ST.Executable(id=runner.view.candidate_id(i), family=d["family_hash"],
                                  hypothesis=d["hypothesis_hash"], variant=cfg["variant"], registered=i,
                                  primary=is_primary(d), frequency="daily", predicted_sign=1,
                                  run_ok=int(s1[i]) != S1["failed"], dominated=int(s1[i]) == S1["dominated"]), i))
    return out


def _pass_a_s1(runner, run_id: str) -> np.ndarray:
    closed = [r for r in runner.log.records() if r["type"] == "run_closed" and r["payload"]["run_id"] == run_id]
    if not closed:
        raise ST.StageInputError(f"run {run_id} is not closed: stages (a)-(c) read a closed run only")
    tab = store.read_arrays(runner.ws.run_dir(run_id) / "results.bin", closed[-1]["payload"]["results_sha256"])
    s1 = np.asarray(tab["s1"], np.uint8)            # canonical order (runner.build_results_table)
    if s1.shape != (len(runner.view),):
        raise ST.StageInputError(f"run {run_id}: {s1.size} stage-1 results for {len(runner.view)} candidates")
    return s1


def screen(runner, run_id: str, rules: ST.Rules = ST.Rules()) -> dict:
    """Stages (a)-(c) over a closed HTE run, one family per batch; every Terminal is written to the attempt log.
    Returns the census, the families that passed and the portfolio members (``stages.portfolio_members``)."""
    log = runner.log
    done = [r for r in log.records() if r["type"] == "screen_stages_completed" and r["payload"]["run_id"] == run_id]
    if done:
        st = next(r for r in log.records() if r["hash"] == done[-1]["payload"]["started"])["payload"]
        if (st["rules"], st["version"]) != (rules.digest(), ST.VERSION):     # review F2: never reused silently
            raise ST.StageInputError(f"run {run_id} was screened under rules {st['rules'][:12]} / {st['version']}; "
                                     f"these are {rules.digest()[:12]} / {ST.VERSION}. A new look at the same run "
                                     "is a new run (change the run identity), not a second pass")
        return done[-1]["payload"]["summary"]
    open_ = [r for r in log.records() if r["type"] == "screen_stages_started" and r["payload"]["run_id"] == run_id]
    for r in open_:
        log.append("screen_stages_interrupted", {"run_id": run_id, "started": r["hash"]})
    s1 = _pass_a_s1(runner, run_id)
    xs = executables(runner, s1)
    start = log.append("screen_stages_started", {"run_id": run_id, "rules": rules.digest(), "version": ST.VERSION,
                                                 "executables": len(xs),
                                                 "supersedes": [r["hash"] for r in open_]})
    comp = _Compute(runner)
    fams: dict[str, list] = {}
    for x, i in xs:
        fams.setdefault(x.family, []).append((x, i))
    recs = []
    h = hashlib.sha256()
    for fam in sorted(fams):
        batch = fams[fam]
        terms = ST.run([x for x, _ in batch], _Series(comp, [(x.id, i) for x, i in batch]), rules)
        for t in terms:
            stored = log.append("screen_terminal", dict(ST.to_ledger(t), run_id=run_id))
            h.update(json.dumps(stored["payload"], sort_keys=True).encode())   # the canonical, stored form (F1)
        recs += terms
    index = {x.id: i for x, i in xs}
    summary = {"census": ST.census(recs), "families_passed": ST.families_passed(recs),
               "portfolio_members": ST.portfolio_members(recs), "terminals_sha256": h.hexdigest(),
               "passed_primary_indices": sorted(index[t.id] for t in recs if t.primary and t.passed)}
    log.append("screen_stages_completed", {"run_id": run_id, "started": start["hash"], "summary": summary})
    return summary


def terminals_digest(terms: list[dict]) -> str:
    """``terminals_sha256``: SHA-256 over the stored ``screen_terminal`` payloads, in log order, each as sorted-key
    JSON (the log's canonical form: floats as strings), so it is recomputable from the log alone."""
    h = hashlib.sha256()
    for t in terms:
        h.update(json.dumps(t, sort_keys=True).encode())
    return h.hexdigest()


def verify(runner, run_id: str) -> dict:
    """Recompute the completed pass's digest and count from the log: ``{"ok", "count", "expected", "digest"}``."""
    recs = runner.log.records()
    comp = [r for r in recs if r["type"] == "screen_stages_completed" and r["payload"]["run_id"] == run_id]
    if not comp:
        return {"ok": False, "reason": "no completed stage pass"}
    start = next(r for r in recs if r["hash"] == comp[-1]["payload"]["started"])
    terms = terminals(runner, run_id)
    dig = terminals_digest(terms)
    ids = [t["id"] for t in terms]
    ok = (dig == comp[-1]["payload"]["summary"]["terminals_sha256"] and len(ids) == len(set(ids))
          == start["payload"]["executables"])
    return {"ok": ok, "count": len(ids), "expected": start["payload"]["executables"], "digest": dig}


def terminals(runner, run_id: str) -> list[dict]:
    """The ``screen_terminal`` records of the run's completed stage pass (the last one)."""
    recs = runner.log.records()
    comp = [r for r in recs if r["type"] == "screen_stages_completed" and r["payload"]["run_id"] == run_id]
    if not comp:
        return []
    start = next(r for r in recs if r["hash"] == comp[-1]["payload"]["started"])
    return [r["payload"] for r in recs if r["type"] == "screen_terminal" and r["payload"]["run_id"] == run_id
            and start["seq"] < r["seq"] < comp[-1]["seq"]]
