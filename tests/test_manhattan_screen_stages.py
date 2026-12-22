"""manhattan/screen/stages.py: stages (a)-(c) of the staged million screen, the reusable module chat 03 calls."""
from __future__ import annotations

import math

import numpy as np
import pytest

from manhattan.screen import stages as S

N = 600


def dates(n=N, end="2019-12-31"):
    last = np.datetime64(end, "D")
    return np.arange(last - np.timedelta64(n - 1, "D"), last + np.timedelta64(1, "D"))


def series(sig, r, *, cost=0.01, known=None):
    sig = np.asarray(sig, dtype=float)
    r = np.asarray(r, dtype=float)
    return S.Series(known=dates(sig.shape[-1]) if known is None else known, signal=sig, forward_return=r,
                    position=np.nan_to_num(sig), gross_return=np.nan_to_num(sig * r), annual_cost=cost)


def ex(i, fam="F1", variant=None, primary=True, reg=None, **kw):
    return S.Executable(id=f"XB-{i}", family=fam, hypothesis="H1", variant=variant or f"V{i}",
                        registered=i if reg is None else reg, primary=primary, **kw)


@pytest.fixture
def rng():
    return np.random.default_rng(11)


def skilled(rng, c=0.3):
    s = rng.standard_normal(N)
    r = c * s + math.sqrt(1 - c * c) * rng.standard_normal(N)
    return s, r


def test_rules_and_rho_min():
    R = S.Rules()
    assert round(R.rho_min("daily"), 4) == 0.0157 and round(R.rho_min("weekly"), 4) == 0.0347
    assert round(R.rho_min("monthly"), 4) == 0.0722
    assert R.digest() == S.Rules().digest() != S.Rules(alias=0.97).digest()
    with pytest.raises(S.StageInputError):
        R.rho_min("hourly")


def test_every_executable_gets_one_terminal_record_with_the_right_stage(rng):
    s, r = skilled(rng)
    noise = rng.standard_normal(N)
    xs = [ex(1), ex(2), ex(3), ex(4), ex(5, run_ok=False), ex(6, dominated=True), ex(7), ex(8)]
    ser = {
        "XB-1": series(s, r),                                   # passes
        "XB-2": series(s + 1e-4 * noise, r),                    # near-alias of XB-1 -> (c)
        "XB-3": series(-s, r),                                  # predicted sign wrong -> (b)
        "XB-4": series(s, r),                                   # bit-identical positions to XB-1 -> (a) exact alias
        "XB-5": series(noise, r),                               # run failed -> (a)
        "XB-6": series(noise, r),                               # dominated -> (a)
        "XB-7": series(noise, r, cost=0.25),                    # over the cost cap -> (a)
        "XB-8": series(np.where(rng.random(N) < 0.1, np.nan, noise), r),   # 10% missing -> (a)
    }
    recs = S.run(xs, ser)
    got = {x.id: (x.stage, x.reason) for x in recs}
    assert [r.id for r in recs] == [x.id for x in xs]
    assert got["XB-1"] == ("passed", "passed the pre-screen")
    assert got["XB-2"][0] == "c" and recs[1].detail["founder"] == "XB-1"
    assert got["XB-3"][0] == "b" and recs[2].detail["rho"] < 0
    assert got["XB-4"] == ("a", "exact alias of an earlier executable")
    assert got["XB-5"] == ("a", "run failed") and got["XB-6"][1].startswith("dominated")
    assert got["XB-7"][1].startswith("cost above the cap") and got["XB-8"][1].startswith("more than 5%")
    assert all(r.rules == S.Rules().digest() and r.version == S.VERSION for r in recs)
    assert S.families_passed(recs) == ["F1"] and S.portfolio_members(recs) == {"F1": ["XB-1"]}
    c = S.census(recs)
    assert c["executables"] == 8 and c["families_passed"] == 1 and sum(c["by_stage"]["primary"].values()) == 8


def test_registration_order_never_performance_decides_the_founder(rng):
    s, r = skilled(rng)
    weaker = 0.5 * s + 0.0 * r
    # XB-2 is registered first and keeps the group even though XB-1's series is the same strategy at full size
    recs = S.run([ex(1, reg=5), ex(2, reg=1)], {"XB-1": series(s * 1.0001, r), "XB-2": series(weaker, r)})
    by = {x.id: x for x in recs}
    assert by["XB-2"].passed and by["XB-1"].stage == "c" and by["XB-1"].detail["founder"] == "XB-2"
    # equal registration time: the id in byte order breaks the tie
    recs = S.run([ex(9, reg=1), ex(8, reg=1)], {"XB-9": series(s * 1.0001, r), "XB-8": series(weaker, r)})
    assert {x.id: x.stage for x in recs} == {"XB-8": "passed", "XB-9": "c"}


def test_near_aliases_are_grouped_by_founder_not_by_chain():
    base = np.random.default_rng(2).standard_normal(400)
    step = np.random.default_rng(3).standard_normal(400)
    rows = [base + k * 0.12 * step for k in range(4)]          # neighbours correlate above 0.98, distant ones below
    founder = S.near_alias_founders(np.vstack(rows), 0.98)
    C = np.corrcoef(np.vstack(rows))
    assert founder[0] == 0 and founder[1] == 0
    for i, f in enumerate(founder):
        assert f == i or C[i, f] >= 0.98                         # a member always correlates with its own founder


def test_robustness_bindings_follow_their_primary_and_their_cost_decides_nothing(rng):
    s, r = skilled(rng)
    xs = [ex(1, variant="V1"), ex(2, variant="V1", primary=False), ex(3, variant="V1", primary=False, run_ok=False),
          ex(4, variant="V4"), ex(5, variant="V4", primary=False)]
    ser = {"XB-1": series(s, r), "XB-2": series(s, r, cost=0.5), "XB-4": series(-s, r)}
    by = {x.id: x for x in S.run(xs, ser)}
    assert by["XB-2"].passed and by["XB-2"].detail["over_cost_cap"] is True        # recorded only
    assert by["XB-3"].stage == "a" and by["XB-3"].reason == "run failed"
    assert by["XB-5"].stage == "b" and by["XB-5"].reason == "follows its primary executable"
    assert S.portfolio_members(by.values()) == {"F1": ["XB-1"]}                     # bindings never enter P_f


def test_point_in_time_fence_and_input_errors(rng):
    s, r = skilled(rng)
    late = dates(N, end="2020-01-02")
    with pytest.raises(S.StageInputError, match="after the exploration fence"):
        S.run([ex(1)], {"XB-1": series(s, r, known=late)})
    back = dates(N)[::-1]
    with pytest.raises(S.StageInputError, match="backwards"):
        S.run([ex(1)], {"XB-1": series(s, r, known=back)})
    with pytest.raises(S.StageInputError, match="no series"):
        S.run([ex(1)], {})
    with pytest.raises(S.StageInputError, match="registered twice"):
        S.run([ex(1), ex(1)], {"XB-1": series(s, r)})
    with pytest.raises(S.StageInputError, match="periods"):
        S.run([ex(1)], {"XB-1": S.Series(dates(), s, r[:-1], s, s * r, 0.0)})


def test_stage_a_reads_no_sign_flipping_returns_changes_nothing_at_stage_a(rng):
    s, r = skilled(rng)
    noise = rng.standard_normal(N)
    xs = [ex(1), ex(2), ex(3, dominated=True)]
    a = S.run(xs, {"XB-1": series(s, r), "XB-2": series(noise, r, cost=0.3), "XB-3": series(noise, r)})
    b = S.run(xs, {"XB-1": series(s, -r), "XB-2": series(noise, -r, cost=0.3), "XB-3": series(noise, -r)})
    stage_a = lambda recs: [(x.id, x.reason) for x in recs if x.stage == "a"]
    assert stage_a(a) == stage_a(b)                             # stage (a) is sign-blind
    assert a[0].passed and b[0].stage == "b"                    # stage (b) is not, by design


def test_multi_instrument_executables_pool_instrument_periods(rng):
    s1, r1 = skilled(rng, 0.2)
    s2, r2 = skilled(rng, 0.2)
    sig, ret = np.vstack([s1, s2]), np.vstack([r1, r2])
    x = ex(1)
    ser = S.Series(dates(), sig, ret, position=sig.sum(axis=0), gross_return=(sig * ret).sum(axis=0), annual_cost=0.0)
    assert abs(S.rho(x, ser) - np.corrcoef(sig.ravel(), ret.ravel())[0, 1]) < 1e-12
    assert S.run([x], {"XB-1": ser})[0].passed


def test_a_variant_without_its_primary_is_retired_and_the_rest_is_screened(rng):
    """Version 2 (review finding 8): no c1 x equal primary for a variant -> each of its bindings gets a stage-(a)
    terminal "no_primary_binding"; the other variants of the batch are screened as usual."""
    assert S.VERSION == "m01-stages/2"
    s, r = skilled(rng)
    xs = [ex(1, variant="V1"), ex(2, variant="V1", primary=False),
          ex(3, variant="V9", primary=False), ex(4, variant="V9", primary=False, run_ok=False)]
    ser = {"XB-1": series(s, r), "XB-3": series(s, r, cost=0.5)}
    recs = S.run(xs, ser)
    by = {x.id: x for x in recs}
    assert [x.id for x in recs] == ["XB-1", "XB-2", "XB-3", "XB-4"]               # one terminal each, in order
    assert by["XB-1"].passed and by["XB-2"].passed
    assert (by["XB-3"].stage, by["XB-3"].reason) == ("a", "no_primary_binding")
    assert by["XB-3"].detail["over_cost_cap"] is True and "primary" not in by["XB-3"].detail
    assert (by["XB-4"].stage, by["XB-4"].reason) == ("a", "no_primary_binding") and by["XB-4"].detail["engine"] == "run failed"
    assert S.families_passed(recs) == ["F1"] and S.portfolio_members(recs) == {"F1": ["XB-1"]}
    assert S.census(recs)["by_reason"]["robustness"]["no_primary_binding"] == 2
    # a batch made only of such bindings is screened too: every one retired, nothing passes
    only = S.run([ex(5, variant="V5", primary=False)], {})
    assert len(only) == 1 and only[0].reason == "no_primary_binding" and S.families_passed(only) == []
    # the rules digest carries the version, so version 1 and version 2 records are never confused
    assert S.Rules().digest() == S.Rules().digest() and all(x.version == "m01-stages/2" for x in recs)
