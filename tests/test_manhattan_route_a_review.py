"""Worker chat 04's adversarial review of route A (PR #123 at c0eb20f3; findings in
``docs/manhattan/ROUTE_A_REVIEW.md``).

Two kinds of test:

- **checks that pass**: route A's e-LOND with the equal γ split, reproduced by an independent implementation on
  exploratory replications (rep numbers from 100,000; nothing is written to ``results/``), and the protocol's
  formulas checked against the code;
- **findings, as strict xfails**: each encodes the behaviour the review asks for and fails today. When a finding is
  fixed the test passes, strict xfail turns that into a failure, and the mark is removed then.

No held-out world, parameter set or replication is computed here: every held-out call is stopped before any work by
replacing the replication function and the set's parameters.
"""
from __future__ import annotations

import ast
import math
from pathlib import Path

import numpy as np
import pytest

from manhattan.sim import pipeline, pipeline_v3, run, world
from manhattan.stats import elond, screening

ROOT = Path(__file__).resolve().parents[1]
EXPLORATORY = 100_000


# ------------------------------------------------------------------------------------------ independent pieces

def _gamma(j: int, N: int) -> float:
    """Protocol 3.1 §4.2, written out again: 0.9 (j + 9)^(−1/2) / Σ_{i≤N} (i + 9)^(−1/2) for j ≤ N, else
    0.1 (6/π²) (j − N)^(−2)."""
    if j <= N:
        return 0.9 * (j + 9) ** -0.5 / sum((i + 9) ** -0.5 for i in range(1, N + 1))
    return 0.1 * 6 / math.pi**2 / (j - N) ** 2


def _equal_split(start_weeks, N: int) -> list[float]:
    """Protocol v4.0 C2: the n families enrolled at one time, after r earlier ones, each get
    (1/n) Σ_{i=r+1}^{r+n} γ(i; N)."""
    out, r = [], 0
    weeks = list(start_weeks)
    for w in sorted(set(weeks), key=weeks.index):
        n = weeks.count(w)
        out += [sum(_gamma(i, N) for i in range(r + 1, r + n + 1)) / n] * n
        r += n
    return out


def _elond(wealth, guard, start, gammas, alpha=0.05) -> np.ndarray:
    """Protocol 3.1 §6.8 by brute force: at each period, the largest k such that at least k eligible families have
    W ≥ 1 / (α γ (R + k)); those families are rejected."""
    n, T = wealth.shape
    reject_at, R = np.full(n, -1), 0
    for t in range(T):
        elig = [i for i in range(n) if reject_at[i] < 0 and start[i] <= t and guard[i, t]]
        k_t = 0
        for k in range(len(elig), 0, -1):
            if sum(wealth[i, t] >= 1 / (alpha * gammas[i] * (R + k)) for i in elig) >= k:
                k_t = k
                break
        if k_t:
            for i in elig:
                if wealth[i, t] >= 1 / (alpha * gammas[i] * (R + k_t)):
                    reject_at[i] = t
            R += k_t
    return reject_at


# ------------------------------------------------------------------------------------------ checks that pass

def test_equal_split_matches_protocol_formula():
    rng = np.random.default_rng(4)
    for N in (5, 60, 300):
        weeks = np.sort(rng.integers(0, 40, size=int(rng.integers(1, 2 * N))))
        np.testing.assert_allclose(pipeline_v3.equal_split_gammas(weeks, N), _equal_split(weeks, N), rtol=1e-12)
    g = pipeline_v3.equal_split_gammas(np.zeros(300, dtype=int), 300)
    assert g.sum() == pytest.approx(0.9) and 1 / (0.05 * g[0]) == pytest.approx(6666.67, abs=0.01)


def test_elond_step_matches_brute_force():
    rng = np.random.default_rng(7)
    for _ in range(400):
        n = int(rng.integers(1, 12))
        w = np.exp(rng.normal(4, 3, n))
        g = rng.uniform(1e-4, 2e-2, n)
        R = int(rng.integers(0, 5))
        rej, k = screening.elond_levels(w, g, R, 0.05)
        kb = max([k_ for k_ in range(1, n + 1) if (w * g * 0.05 * (R + k_) >= 1).sum() >= k_], default=0)
        assert k == kb and rej.sum() == kb


@pytest.mark.parametrize("scenario,size,rep", [("D13", "CAMP1", EXPLORATORY), ("D01", "STD", EXPLORATORY + 1)])
def test_route_a_forward_test_reproduced_independently(monkeypatch, scenario, size, rep):
    """Every e-LOND call of a route A replication is re-done by the brute-force rule above, with the γ recomputed
    from the protocol's formula; the record's forward FDR (V2's M2) is recomputed from the rejection days."""
    calls, real = [], elond.run

    def spy(wealth, guard, start, N_F, alpha=elond.ALPHA_F, gammas=None):
        out = real(wealth, guard, start, N_F, alpha, gammas)
        calls.append((wealth.copy(), guard.copy(), start.copy(), N_F, np.asarray(gammas), out["reject_at"].copy()))
        return out

    monkeypatch.setattr(elond, "run", spy)
    rec = pipeline_v3.run_replication(scenario, size, rep)
    # enrolment by candidate (ii) (no call when it enrols nobody), then E-ALL
    assert len(calls) == 1 + (rec["fwd_enrolled_ii"] > 0)
    for wealth, guard, start, N_F, g, got in calls:
        # equal split by enrolment week; families whose record ends before their first test week keep their share
        assert np.allclose(g, _equal_split(np.sort(start), N_F)) or np.allclose(
            g, pipeline_v3.equal_split_gammas(np.sort(start), N_F))
        np.testing.assert_array_equal(_elond(wealth, guard, start, g), got)
    # E-ALL is the last call: its N_F is route A's
    assert calls[-1][3] == pipeline_v3.e_all_n_f(size, pipeline_v3.size_of(size))
    assert rec["fwd_enrolled_all"] == calls[-1][0].shape[0]


def test_route_a_forward_fdr_recomputed(monkeypatch):
    """V2's M2 for E-ALL at years 3, 5 and 10, recomputed from the rejections and the truth labels."""
    seen = {}
    real = pipeline_v3.forward_test

    def keep(evals, cand, N_F):
        out = real(evals, cand, N_F)
        seen[cand] = out
        return out

    monkeypatch.setattr(pipeline_v3, "forward_test", keep)
    rec = pipeline_v3.run_replication("D13", "CAMP1", EXPLORATORY + 2)
    fw = seen[None]
    null = np.array([e.forward_null for e in fw["families"]])
    for y in pipeline.YEAR_CHECKPOINTS:
        hit = (fw["reject_day"] >= 0) & (fw["reject_day"] <= y * world.YEAR)
        want = (hit & null).sum() / hit.sum() if hit.sum() else 0.0
        assert rec[f"m2_all_y{y}"] == pytest.approx(want)


# ------------------------------------------------------------------------------------------ findings (strict xfail)

class _Ran(RuntimeError):
    """A replication would have been computed: the runner did not refuse."""


@pytest.fixture
def held_out_gate(monkeypatch, tmp_path):
    """The runner as it would be on Ethan's tagged, clean checkout after adoption, with every replication and the
    held-out parameter draw replaced, so nothing of any held-out set is computed."""
    from manhattan.sim import heldout_params, runlog

    def tagged(root=None):
        return {"commit": "0" * 40, "dirty": False, "tags": [f"manhattan-sim-confirm-{k}" for k in (1, 2, 3)]}

    monkeypatch.setattr(runlog, "git_state", tagged)
    monkeypatch.setattr(pipeline_v3, "adopted", lambda root=None: True)
    monkeypatch.setattr(heldout_params, "heldout_set", lambda *a, **k: {s: {} for s in world.HELD_OUT + ("H12",)})

    def refuse(*a, **k):
        raise _Ran("a replication was started")

    monkeypatch.setattr(run, "_one", refuse)
    return dict(out=tmp_path / "out", log=tmp_path / "runs.jsonl", quiet=True)


def _attempt(gate, **kw):
    try:
        run.run_scenario(**gate, **kw)
    except SystemExit:
        return "refused"
    except _Ran:
        return "ran"
    return "ran"


@pytest.mark.xfail(strict=True, reason="F1: once v3 is adopted, version 1's and 2's held-out pipelines (which compute the SPA) "
                                       "still run on set 1; the workflow's prereg input defaults to v2")
@pytest.mark.parametrize("prereg", ["v1", "v2"])
def test_set_1_refuses_the_spa_pipelines(held_out_gate, prereg):
    assert _attempt(held_out_gate, scenario="H01", size="STD", reps=1, confirm=1, prereg_version=prereg,
                    label="test") == "refused"


@pytest.mark.xfail(strict=True, reason="F1: a held-out set is not bound to its route (route B on set 1, route A on set 2)")
@pytest.mark.parametrize("prereg,k", [("v3b", 1), ("v3", 2), ("v3", 3)])
def test_each_set_runs_only_its_route(held_out_gate, prereg, k):
    assert _attempt(held_out_gate, scenario="H01", size="STD", reps=1, confirm=k, prereg_version=prereg,
                    label="test") == "refused"


@pytest.mark.xfail(strict=True, reason="F2: a confirmation run may be extended beyond its count (optional stopping); "
                                       "reports use every replication on file")
def test_confirmation_run_refuses_more_than_its_count(held_out_gate):
    assert _attempt(held_out_gate, scenario="H01", size="STD", reps=2_001, confirm=1, prereg_version="v3") == "refused"


@pytest.mark.xfail(strict=True, reason="F5: the §8.3 pooled re-run is neither gated on its condition nor sized at "
                                       "3 × the count")
def test_pooled_rerun_must_be_three_times_the_count(held_out_gate):
    assert _attempt(held_out_gate, scenario="H01", size="STD", reps=10, confirm=1, prereg_version="v3",
                    pooled_rerun=True, label="test") == "refused"


@pytest.mark.xfail(strict=True, reason="F6: records made under --label test before adoption carry no label and count "
                                       "in route A's development report")
def test_records_made_before_adoption_are_not_evidence(monkeypatch, tmp_path):
    from manhattan.sim import report_v3
    out, log = tmp_path / "out", tmp_path / "runs.jsonl"
    monkeypatch.setattr(pipeline_v3, "adopted", lambda root=None: False)
    run.run_scenario("D13null", "CAMP1", EXPLORATORY + 1, first=EXPLORATORY, label="test", prereg_version="v3",
                     out=out, log=log, quiet=True)
    _, summary = report_v3.build(out)
    assert "D13null_CAMP1" not in summary["runs"]


def _manhattan_imports(module: str) -> set[str]:
    """Source files of the manhattan modules ``module`` imports, transitively (static, from the AST)."""
    seen, todo = set(), [module]
    while todo:
        m = todo.pop()
        path = ROOT / (m.replace(".", "/") + ".py")
        if m in seen or not path.exists():
            continue
        seen.add(m)
        pkg = m.rsplit(".", 1)[0]
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.ImportFrom):
                base = node.module or ""
                if node.level:
                    parts = pkg.split(".")[: len(pkg.split(".")) - node.level + 1]
                    base = ".".join(parts + ([node.module] if node.module else []))
                if base.startswith("manhattan"):
                    todo.append(base)
                    todo += [f"{base}.{a.name}" for a in node.names]
            elif isinstance(node, ast.Import):
                todo += [a.name for a in node.names if a.name.startswith("manhattan")]
    return {m.replace(".", "/") + ".py" for m in seen}


@pytest.mark.xfail(strict=True, reason="F11: route A's code identity omits modules its files import "
                                       "(pipeline_v2, spa_hedged, spa_prewhiten, prereg; criteria in the held-out path)")
@pytest.mark.parametrize("module,files", [("manhattan.sim.pipeline_v3", run.CODE_FILES_V3),
                                          ("manhattan.sim.pipeline_heldout", run.CODE_FILES_HELDOUT_A)])
def test_code_identity_covers_every_imported_module(module, files):
    assert _manhattan_imports(module) <= set(files)
