"""Parity of the HTE forward evaluator against chat 03's lagged execution model (``hte.execution``: execution offset,
scale shift, cost slices, roll mask), written ahead of its merge: skipped where the module is absent (main today).
Developed and run against claude/m03-data-fills at 2de80919. Synthetic panels only."""
from __future__ import annotations

import numpy as np
import pytest

EX = pytest.importorskip("manhattan.hte.execution")

from manhattan.hte import data as HD, features, kernels, runner as HR  # noqa: E402
from manhattan.hte.policy import Policy  # noqa: E402
from manhattan.ops import hte_forward as HF  # noqa: E402

from test_manhattan_ops_hte_forward import DESCRIBE, N_DAYS, REPLAY  # noqa: E402


@pytest.fixture(scope="module")
def panel():
    return HD.generate(HD.PanelParams(seed=7, n_days=N_DAYS, protected_days=0))


def lagged_backtest(panel, d, policy):
    """The screen's lagged stage-3 net series on the whole panel (that branch's runner._candidate_inputs, _series)."""
    cache = features.FeatureCache(panel)
    Pw, Rw, c, k, rollw, shift = EX.ExecutionContext(panel, policy).inputs(HR.signed_positions(cache, d), d,
                                                                           panel.fence)
    with np.errstate(all="ignore"):
        return kernels.stage3_series([Pw], [Rw], [c], [k], policy, rolls=[rollw], scale_shift=[shift])["net"][0]


@pytest.mark.parametrize("lag", [1, 2])
def test_replay_is_bit_identical_to_the_lagged_backtest(panel, lag):
    from dataclasses import replace
    policy = replace(Policy(), execution_lag=lag)
    eng = HF.LaggedEngine(panel, policy)
    dates = eng.sessions()
    ms = [HF.Member(f"XB-{k}", "F", d, ("synthetic",)) for k, d in DESCRIBE.items()]
    rec = HF.Recorder(ms, eng, served_sources=("synthetic",))
    for n in dates[-REPLAY:]:
        rec.night(n)
    for m in ms:
        want = lagged_backtest(panel, m.describe, policy)
        got = {r.date: r for r in rec.observations(m.id)}
        for i, d in enumerate(dates[policy.warmup:]):
            if d >= dates[-REPLAY]:
                assert got[d].status == "observed" and got[d].net == want[i], (m.id, lag, str(d))


def test_the_lagged_model_differs_from_same_close(panel):
    """The test has teeth: at lag 1 the lagged series is not the old same-close one."""
    d = DESCRIBE["trend"]
    a = lagged_backtest(panel, d, Policy())
    cache = features.FeatureCache(panel)
    Pw, Rw = kernels.align(HR.signed_positions(cache, d), panel.returns(d["domain"]), Policy().warmup, panel.fence)
    c, k = kernels.cost_coefficients(d["domain"], 1.0)
    b = kernels.stage3_series([Pw], [Rw], [c], [k], Policy())["net"][0]
    assert not np.array_equal(a, b)
