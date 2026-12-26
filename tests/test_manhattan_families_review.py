"""Copied from chat 01's review (claude/m01-sim-recovery @ 22cbd20, scripts/manhattan_dev/review/review_02_converter.py;
docs/manhattan/REVIEW_02_03.md) into chat 02's suite, unchanged but for the imports. Findings F5-F7 are fixed.

Adversarial review of chat 02's converter and templates (``manhattan/families/hte_bundles.py``, ``columns.py``;
claude/m02-families @ 544948e) by chat 01.

    cd <m02 checkout> && python -m pytest -q -p no:cacheprovider <this file>

Not collected by em-macro's suite. A test that fails names a finding (docs/manhattan/REVIEW_02_03.md). Synthetic
data only.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import test_manhattan_families_hte as FH  # noqa: E402  (chat 02's own vendor stubs)

from manhattan.families import columns as DC  # noqa: E402
from manhattan.families import hte_bundles as HB  # noqa: E402


# ------------------------------------------------------------------ fam_series: observations from period changes

def _declared(T=400, every=20, delay=3, revise=None, seed=0):
    """A monthly-like series as chat 03's panel.declared serves it: per row the latest period's value known then,
    its period and its age. Period p is first published ``delay`` rows after it ends; ``revise`` (rows, amount)
    republishes it later with a changed value."""
    rng = np.random.default_rng(seed)
    n_obs = T // every
    first = rng.normal(0, 1, n_obs)
    value, period, age = np.full(T, np.nan), np.full(T, np.nan), np.full(T, np.nan)
    for t in range(T):
        p = (t - delay) // every                          # latest period published by row t
        if p < 0:
            continue
        pub = p * every + delay
        v = first[p]
        if revise is not None and t >= pub + revise[0]:
            v = first[p] + revise[1]
        value[t], period[t], age[t] = v, p, t - pub
    return value, period, age, first


@pytest.mark.parametrize("how", ["level", "change", "zscore"])
def test_obs_transform_is_point_in_time(how):
    v, p, a, _ = _declared(revise=(5, 0.5))
    base = HB.obs_transform(v, p, a, how, 4, 1e9)
    for t in (150, 233, 301):
        v2 = v.copy()
        v2[t + 1:] += 7.0                                  # change only what becomes known after row t
        out = HB.obs_transform(v2, p, a, how, 4, 1e9)
        assert np.array_equal(out[: t + 1], base[: t + 1], equal_nan=True), (how, t)


def test_obs_transform_counts_each_period_once():
    v, p, a, first = _declared()
    out = HB.obs_transform(v, p, a, "level", 3, 1e9)
    t = 299                                                # periods 0..14 published by row 299 (delay 3)
    k = int(p[t])
    assert out[t] == pytest.approx(first[k - 2: k + 1].mean())


def test_a_row_with_an_unknown_period_does_not_start_a_new_observation():
    """FINDING (low) if it fails: ``period[1:] != period[:-1]`` is True across a NaN, so a period seen again after an
    unknown row is counted as a second observation (its revised value as a new first value)."""
    v, p, a, first = _declared(revise=(1, 1.0))
    t = 205
    k = int(p[t])
    v2, p2, a2 = v.copy(), p.copy(), a.copy()
    gap = t - 1                                            # one row with nothing known, inside period k's life
    # (chat 02's copy: the original t - 2 is row 203, period k's publication row, so its own assert below failed;
    # t - 1 is the first row after publication, which the finding is about)
    assert p2[gap - 1] == p2[gap + 1] == k
    v2[gap], p2[gap], a2[gap] = np.nan, np.nan, np.nan
    clean = HB.obs_transform(v, p, a, "change", 1, 1e9)[t]
    gapped = HB.obs_transform(v2, p2, a2, "change", 1, 1e9)[t]
    assert gapped == pytest.approx(clean)


def test_history_and_current_observation_use_one_vintage():
    """FINDING (design, low-medium) if it fails: earlier observations enter with their first-published values but the
    current one with its latest revision. With systematic revisions the z-score mixes vintages: here every value is
    revised up by 1.0 five rows after publication, and the transform jumps by the revision, not by news."""
    v0, p, a, _ = _declared(revise=None)
    v1, _, _, _ = _declared(revise=(5, 1.0))
    z0 = HB.obs_transform(v0, p, a, "zscore", 6, 1e9)
    z1 = HB.obs_transform(v1, p, a, "zscore", 6, 1e9)
    # in either single vintage (all first-published, or all revised) a constant revision changes no z-score
    rows = np.flatnonzero(np.isfinite(z0) & np.isfinite(z1))
    assert np.allclose(z0[rows], z1[rows])


# ------------------------------------------------------------------ fam_lead: the driver shift

def test_lead_uses_no_driver_row_before_it_is_known_at_the_traded_decision():
    slow = FH._VendorStub({"rates": 1, "commodity": 4})
    base = FH._lead(FH._StubCache(slow))
    d = HB.driver_shift(FH._StubCache(slow), "commodity", "rates")
    for t in (120, 200, 260):
        bumped = FH._VendorStub({"rates": 1, "commodity": 4})
        bumped.cum["commodity"][t:, 1] += 0.5             # driver session t and later
        out = FH._lead(FH._StubCache(bumped))
        # driver row t is known at row t + 4; the traded decision of row s is at s + 1: rows s < t + 3 cannot see it
        assert np.array_equal(out[: t + d], base[: t + d])


# ------------------------------------------------------------------ fam_xsd: ranking

class _DeclStub(FH._VendorStub):
    def __init__(self, series: dict, T: int, roots):
        super().__init__({"commodity": 0}, T=T, A=len(series))
        self.meta = {"commodity": tuple(type("M", (), {"root": r})() for r in roots)}
        self._d = series

    def declared(self, name):
        return self._d[name]


def _xsd_panel(T=300, seed=1):
    roots = ["AA", "BB", "CC", "DD"]
    ser = {}
    for j, r in enumerate(roots):
        v, p, a, _ = _declared(T=T, seed=seed + j)
        ser[f"s{r}"] = {"value": v, "period": p, "age_days": a}
    spec = "|".join(f"{r}=s{r}@1" for r in roots)
    return _DeclStub(ser, T, roots), spec


def test_xsd_longs_the_top_and_shorts_the_bottom_on_the_known_cross_section():
    stub, spec = _xsd_panel()
    p = {"series": spec, "transform": "level", "lookback": 1, "max_age_days": 1e9, "n_long": 1}
    W = HB._xsd(FH._StubCache(stub), "commodity", p)
    T = W.shape[0]
    x = np.stack([stub._d[f"s{r}"]["value"] for r in ("AA", "BB", "CC", "DD")], axis=1)
    for t in range(T):
        if not np.isfinite(x[t]).all() or len(set(x[t])) < 4:
            assert (W[t] == 0).all()
            continue
        assert W[t, np.argmax(x[t])] == 0.5 and W[t, np.argmin(x[t])] == -0.5 and np.isclose(W[t].sum(), 0)
    # point in time: values known later change nothing before
    stub2, _ = _xsd_panel()
    stub2._d["sAA"]["value"][201:] += 100.0
    W2 = HB._xsd(FH._StubCache(stub2), "commodity", p)
    assert np.array_equal(W2[:201], W[:201])


# ------------------------------------------------------------------ cover_ret: the roll row

def test_cover_is_nan_on_the_row_after_a_roll_and_never_pairs_oi_across_contracts():
    stub = FH._ActivityStub({"commodity": 0}, T=120, A=2, seed=4)
    for t in (30, 31, 77):
        stub.roll["commodity"][t, 1] = True
    get = HB._activity(FH._ActivityCache(stub), "commodity", np.array([0, 1]))
    cov = HB._characteristic(stub.cum["commodity"], "cover", 1, get)
    for t in (30, 31, 77):
        assert np.isnan(cov[t + 1, 1])                      # OI(t+1) is the new month, OI(t) the old one
    assert np.isfinite(cov[30, 1])                          # the roll row itself pairs two old-month values
    assert np.isfinite(cov[31:33, 0]).all()                 # the other root is untouched


# ------------------------------------------------------------------ batch-1 formula pinning

def test_batch_1_formulas_are_pinned_by_a_recorded_hash():
    """FINDING if it fails: BATCH1_FORMULAS lists names and family keys but no hash, and batch 1's ids exclude
    derived columns, so a batch-1 formula can be edited after its freeze without any check failing. Here each
    formula's current entry hash must appear in a committed file other than columns.py itself."""
    for name in DC.BATCH1_FORMULAS:
        h = DC.entry_sha256(name)
        hits = subprocess.run(["git", "grep", "-l", h], capture_output=True, text=True).stdout.split()
        assert [f for f in hits if not f.endswith("columns.py")], f"{name}: hash {h[:12]} is recorded nowhere"


def test_editing_a_batch_1_formula_is_caught(monkeypatch):
    """The same finding, behaviourally: change a batch-1 formula and run chat 02's own checks on batch 1."""
    import importlib
    name = next(iter(DC.BATCH1_FORMULAS))
    before = DC.entry_sha256(name)
    monkeypatch.setitem(DC.COLUMNS, name, {**DC.COLUMNS[name], "formula": ["changed after the freeze"]})
    assert DC.entry_sha256(name) != before
    tests = importlib.import_module("test_manhattan_families_columns")
    failures = []
    for fn in [getattr(tests, k) for k in dir(tests) if k.startswith("test_") and "batch_1" in k]:
        try:
            fn()
        except AssertionError:
            failures.append(fn.__name__)
    assert failures, "no batch-1 check notices a changed batch-1 formula"
