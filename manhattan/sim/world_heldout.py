"""The held-out worlds: SIM_PREREG section 3.2 (H01 to H11) and SIM_PREREG_v2 section 3.2 (H12).

**A new file, on purpose.** ``world.py``, ``seeds.py`` and ``pipeline.py`` are hashed into version 1's code identity
(``run.CODE_FILES``): editing them would void every development record. This module imports ``world`` and uses
its helpers, and changes none of them. Held-out runs will carry their own code hash, which includes this file and
``heldout_params.py``.

**Nothing here may be run on a held-out set outside a tagged confirmation run** (SIM_PREREG §8.1(4)). The tests
build these worlds from hand-made parameters, never from a set's draws, and run no method on them. The runner
(``run.run_scenario``) still refuses every held-out scenario.

Every family is returned as a ``world.Family``, so the screening pipeline and the model read it unchanged. Where a
world's edge or volatility varies in time, the truth labels of SIM_PREREG §2.4 are kept exact this way:

- ``theta`` holds each variant's **time-averaged** edge over the reserve window and ``theta_fwd`` over the forward
  window, so ``reserve_null``, ``forward_null`` and ``true_sharpe_f`` ("the time-averaged true Sharpe ratio of the
  family portfolio over its forward life") are the section's definitions. The instantaneous Sharpe ratio is
  ``θ_t / sd`` whatever the volatility ``σ_t``, so its time average is the mean of ``θ_t``. For the reserve-null
  label only the sign matters, and ``σ_t > 0``.
- The day-by-day edge path is kept in ``extra["theta_path"]`` where it is not constant.

**Readings of the worlds' text** (owner decision 01-D5, with those of ``heldout_params``):

- *H01 mirror pairs.* Inside a batch, ``⌊share · n_b / 2⌋`` pairs of consecutive families; the second family's
  family component is ``−r · g_first + √(1 − r²) · z``. "Half the families have ``ℓ_f = −1``": each family's sign
  is a fair coin. The other three weights keep the default proportions and sum to ``1 − w_c``.
- *H02a overlapping holding periods, fresh marks.* A position is opened every day with a size of ±1 (fair coin,
  common to the family) and held ``H`` days. The day's return is the underlying daily return times the average
  size of the ``H`` open positions, rescaled to mean square 1. Marks are fresh, so the returns are serially
  uncorrelated, and the exposure has an ``H``-day memory.
- *H02b, H02c* are written as formulas and are coded as written: ``x̃_t = mean(x_{t−H+1..t})`` and
  ``x̃_t = (1 − k) x_t + k x_{t−1}``.
- *H03.* One regime path per replication on the programme's calendar, shared by every family. A day of stress
  multiplies ``σ`` by the set's factor and sets every edge to zero. 30% of the families with an edge lose it for
  good from a day drawn uniformly in their own reserve window.
- *H04.* A set fixes the episodes per decade and their length; each replication places
  ``round(rate · calendar / 2,520)`` episodes at uniform start days. During an episode ``w_c`` is the set's
  stress value (the other weights shrink in proportion) and ``σ`` is multiplied by the set's factor.
- *H06.* Each family's mechanism class is drawn uniformly from A, B and C and kept in ``extra["mech"]`` (0, 1,
  2). The halving runs from the freeze.
- *H08.* The rare-event families are a share of the families **without** an edge. Crash days are a family-wide
  Bernoulli process on every day of the family's calendar, with probability ``expected crashes / forward days``.
  A crash costs ``J`` daily standard deviations, and every other day earns ``p · J``, so the mean is exactly zero.
  ``extra["rare_event"]`` marks them (M10).
- *H09.* "Late" and "lost" families are drawn among the families with an edge, disjointly, each with the set's
  share. The edge is off for the first ``late_years`` after the freeze, or from ``loss_years`` after it on. 20% of
  all families have ``extra["cheap"] = False``. ``extra["edge_start"]`` is the day a late family's edge begins (M8
  in H09).
- *H10.* The world produces what a ledger would hold, in ``extra``: ``missing`` (days not available at their due
  time, a gap of the set's length starting at each drawn day; a day whose standardised return is beyond 3 in
  absolute value is drawn 10 times as often), ``revision`` (the amount added after the 7-day lag to revised days,
  noise of 0.5 sd plus 0.1 in the strategy's favour), and ``stop_day`` with the final loss for the executables that
  stop (on a forward day: an executable of a frozen grid is live at its freeze). ``X`` holds the final, revised
  values up to a stop and zero after it. The protocol's view of them (values at the lag, gaps) is
  ``pipeline_heldout.as_seen``.
- *H12.* ``K`` factors with daily volatility 1, the set's correlation between every pair and the set's Sharpe
  ratios. Each hypothesis has one ``β`` path per factor: a random walk started uniformly in [−1, 1], or constant
  at its start for the set's share of hypotheses. ``X`` is drawn as the defaults with ``D`` = Student-t(4). The
  hedge is the live rule of ``manhattan.stats.hedge`` on all ``K`` factors.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, replace

import numpy as np

from manhattan.stats import hedge as hedge_mod

from . import seeds, world
from .world import EXPLORE, HISTORY, T_END, YEAR

# stream ids of this module, above every id of seeds.py (0..9), so no development stream is ever reused
S_SIGN, S_MIRROR, S_REGIME, S_EPISODES, S_LOSS, S_MECH, S_RARE, S_H09, S_H10, S_EXPOSURE, S_H12, S_H07 = range(100, 112)

SIZES_OF = {"H01": ("STD",), "H02a": ("STD",), "H02b": ("STD",), "H02c": ("STD",), "H03": ("STD", "HB"),
            "H04": ("STD",), "H05": ("STD", "HB"), "H06": ("STD", "HB"), "H07": ("HB",), "H08m": ("STD",),
            "H08x": ("STD",), "H09": ("HB",), "H10": ("STD", "HB"), "H11": ("STD", "LONG", "HB"), "H12": ("STD",)}
E_ALL_OF = {"H01": ("STD",), "H02b": ("STD",), "H02c": ("STD",), "H04": ("STD",), "H08m": ("STD",),
            "H08x": ("STD",), "H10": ("STD",)}
TITLES = {"H01": "negative dependence", "H02a": "overlapping holding periods, fresh marks",
          "H02b": "overlapping multi-day returns or stale marks", "H02c": "mild staleness", "H03": "regime changes",
          "H04": "stress correlation spikes", "H05": "generator contaminated by knowledge of past winners",
          "H06": "decay after discovery, heterogeneous by mechanism", "H07": "misspecified priors, second form",
          "H08m": "rare-event strategies, moderate", "H08x": "rare-event strategies, extreme",
          "H09": "dormancy then reactivation", "H10": "missing observations and revisions", "H11": "composite",
          "H12": "hedge estimation, several factors"}
ALL = tuple(SIZES_OF)
H03_LOSS_SHARE = 0.30
H06_C_ZERO = 0.6
H09_NOT_CHEAP = 0.20
H10_TAIL, H10_TAIL_FACTOR, H10_REVISION_SD, H10_REVISION_FAVOUR, H10_LAG = 3.0, 10.0, 0.5, 0.1, 7
CALENDAR = HISTORY + T_END


def _weights_with_wc(w_c: float) -> tuple:
    rest = world.DEFAULT_WEIGHTS[1:]
    s = sum(rest)
    return (w_c,) + tuple((1 - w_c) * w / s for w in rest)


def base_scenario(sid: str, p: dict) -> world.Scenario:
    """The parts of a held-out world that ``world.Scenario`` already describes."""
    kw = dict(group="held-out", e_all=E_ALL_OF.get(sid, ()))
    if sid == "H01":
        kw["weights"] = _weights_with_wc(p["w_c"])
    elif sid == "H05":
        kw.update(select_k=p["K"], select_days=HISTORY, pi1=p["pi1"])
    elif sid == "H11":
        kw.update(dist="t4", garch=True, weights=_weights_with_wc(p["H01"]["w_c"]), select_k=p["H05"]["K"],
                  select_days=HISTORY, pi1=p["H05"]["pi1"])
    elif sid == "H12":
        kw["dist"] = "t4"
    return replace(world.Scenario(sid, TITLES[sid], SIZES_OF[sid]), **kw)


def noise(rng: np.random.Generator, shape, dist: str) -> np.ndarray:
    """``world.noise`` plus Student-t(4), which only the held-out worlds use; always variance 1."""
    if dist == "t4":
        return rng.standard_t(4, shape) * math.sqrt(2 / 4)
    return world.noise(rng, shape, dist)


@dataclass
class HCommon:
    c: np.ndarray
    sigma: np.ndarray                # common volatility multiplier, (CALENDAR,)
    stress: np.ndarray               # bool, (CALENDAR,): H03 stress days, H04 episode days
    w_c: np.ndarray | None = None    # H04: the common weight day by day
    s2_mkt: np.ndarray | None = None
    factors: np.ndarray | None = None    # H12: (K, CALENDAR)


def common(sid: str, p: dict, scn: world.Scenario, streams: seeds.Streams) -> HCommon:
    c = noise(streams.rng(seeds.COMMON), CALENDAR, scn.dist)
    cm = HCommon(c=c, sigma=np.ones(CALENDAR), stress=np.zeros(CALENDAR, dtype=bool))
    if scn.garch:
        cm.s2_mkt = world.garch_variance(c)
    if sid == "H03":
        rng = streams.rng(S_REGIME)
        u = rng.random(CALENDAR)
        state = False
        for t in range(CALENDAR):
            cm.stress[t] = state
            state = (u[t] >= 1 / p["stress_stay"]) if state else (u[t] < 1 / p["calm_stay"])
        cm.sigma = np.where(cm.stress, p["stress_vol"], 1.0)
    elif sid == "H04":
        rng = streams.rng(S_EPISODES)
        n_ep = int(round(p["episodes_per_decade"] * CALENDAR / T_END))
        for s in rng.integers(0, CALENDAR - p["episode_days"] + 1, size=n_ep):
            cm.stress[s : s + p["episode_days"]] = True
        cm.sigma = np.where(cm.stress, p["stress_vol"], 1.0)
        cm.w_c = np.where(cm.stress, p["w_c_stress"], world.DEFAULT_WEIGHTS[0])
    elif sid == "H12":
        rng = streams.rng(seeds.FACTOR)
        K, rho = p["K"], p["factor_corr"]
        corr = np.full((K, K), rho) + (1 - rho) * np.eye(K)
        z = np.linalg.cholesky(corr) @ rng.standard_normal((K, CALENDAR))
        cm.factors = np.asarray(p["factor_sharpe"])[:, None] / math.sqrt(YEAR) + z
    return cm


def _draw_edges(sid: str, p: dict, scn: world.Scenario, rng: np.random.Generator, H: int, m: int, batch: int,
                n_batches: int):
    if sid != "H07":
        return world.draw_edges(rng, scn, H, m)
    pi1 = 0.10 + (0.01 - 0.10) * (batch / max(1, n_batches - 1))       # falls linearly, first batch to last
    theta = rng.uniform(-0.4, 0.0, size=(H, m))                         # a null variant's mean, each its own
    has = bool(rng.random() < pi1)
    if has:
        which = np.ones(H, dtype=bool) if rng.random() < scn.both else np.eye(H, dtype=bool)[rng.integers(H)]
        th = np.exp(rng.uniform(math.log(0.2), math.log(3.0), size=H))
        q = rng.uniform(scn.q_lo, 1.0, size=(H, m))
        theta = np.where(which[:, None], th[:, None] * q, theta)
    return theta, theta.copy(), has


def _path(sid: str, p: dict, streams: seeds.Streams, cm: HCommon, idx: int, freeze: int, theta, fwd, has, days):
    """Day-by-day annualised edge ``(H, m, days)`` and anything the truth or a metric needs."""
    path = np.repeat(theta[:, :, None], days, axis=2)
    path[:, :, HISTORY:] = fwd[:, :, None]
    extra = {}
    t = np.arange(days)
    if sid in ("H06", "H11"):
        q = p if sid == "H06" else p["H06"]
        rng = streams.rng(S_MECH, idx)
        mech = int(rng.integers(3))
        extra["mech"] = mech
        r = (1.0, q["retention_B"], 0.0 if rng.random() < H06_C_ZERO else 0.5)[mech]
        h = (math.inf, q["half_life_B"], q["half_life_C"])[mech]
        decay = 0.5 ** ((t[HISTORY:] - HISTORY) / (h * YEAR)) if math.isfinite(h) else np.ones(days - HISTORY)
        path[:, :, HISTORY:] = np.where(theta[:, :, None] > 0, r * theta[:, :, None] * decay, theta[:, :, None])
    if sid == "H03":
        if has and streams.rng(S_LOSS, idx).random() < H03_LOSS_SHARE:
            when = int(streams.rng(S_LOSS, idx, 1).integers(EXPLORE, HISTORY))
            path[:, :, when:] = np.where(path[:, :, when:] > 0, 0.0, path[:, :, when:])
            extra["edge_lost_day"] = when
        stress = cm.stress[freeze : freeze + days]
        path = np.where(stress[None, None, :] & (path > 0), 0.0, path)
    if sid == "H09":
        rng = streams.rng(S_H09, idx)
        u = rng.random()
        if has and u < p["late_share"]:
            start = HISTORY + int(round(p["late_years"] * YEAR))
            path[:, :, HISTORY:start] = np.where(path[:, :, HISTORY:start] > 0, 0.0, path[:, :, HISTORY:start])
            extra["edge_start"] = freeze + int(round(p["late_years"] * YEAR))
        elif has and u < 2 * p["late_share"]:
            stop = HISTORY + int(round(p["loss_years"] * YEAR))
            path[:, :, stop:] = np.where(path[:, :, stop:] > 0, 0.0, path[:, :, stop:])
            extra["edge_end"] = freeze + int(round(p["loss_years"] * YEAR))
        extra["cheap"] = bool(rng.random() >= H09_NOT_CHEAP)
    return path, extra


def make_family(sid: str, p: dict, scn: world.Scenario, size: world.Size, streams: seeds.Streams, cm: HCommon,
                idx: int, batch: int, freeze: int, n_batches: int, partner_g: np.ndarray | None = None) -> world.Family:
    H, m = size.H, scn.variants(size)
    days = CALENDAR - freeze
    start = freeze
    wc0, wg, wu, we = scn.weights
    mirror = p["H01"] if sid == "H11" else p
    ell = 1.0
    if sid in ("H01", "H11"):
        ell = 1.0 if streams.rng(S_SIGN, idx).random() < 0.5 else -1.0
    elif sid == "H04":
        ell = 1.0 if streams.rng(S_SIGN, idx).random() < p["share_plus"] else -1.0
    best = None
    for j in range(scn.select_k):
        theta, fwd, has = _draw_edges(sid, p, scn, streams.rng(seeds.FAMILY_PARAMS, idx, j), H, m, batch, n_batches)
        rng = streams.rng(seeds.FAMILY_NOISE, idx, j)
        g, u, e = noise(rng, days, scn.dist), noise(rng, (H, days), scn.dist), noise(rng, (H, m, days), scn.dist)
        if partner_g is not None:
            r = mirror["mirror_r"]
            g = -r * partner_g + math.sqrt(1 - r * r) * g
        score = 0.0
        if scn.select_k > 1:     # the family portfolio's realised Sharpe ratio on its first select_days, as it will be
            sd = scn.select_days
            fam_noise = math.sqrt(wc0) * ell * cm.c[start : start + sd] + math.sqrt(wg) * g[:sd] \
                + math.sqrt(wu) * u[:, :sd].mean(0) + math.sqrt(we) * e[:, :, :sd].mean((0, 1))
            sig = cm.sigma[start : start + sd]
            if scn.garch:
                sig = sig * np.sqrt(0.5 * cm.s2_mkt[start : start + sd] + 0.5 * world.garch_variance(g[:sd]))
            x = sig * (theta.mean() / math.sqrt(YEAR) + fam_noise)
            score = float(x.mean() / x.std())
        if best is None or score > best[0]:
            best = (score, theta, fwd, has, g, u, e)
    _, theta, fwd, has, g, u, e = best
    g_raw = g
    path, extra = _path(sid, p, streams, cm, idx, freeze, theta, fwd, has, days)
    ga, ua = world.ar1(g, scn.ar), world.ar1(u, scn.ar)
    wc_t = cm.w_c[start : start + days] if cm.w_c is not None else np.full(days, wc0)
    shrink = (1 - wc_t) / (1 - wc0)                  # H04: the other weights shrink in proportion
    eps = (np.sqrt(wc_t) * ell * cm.c[start : start + days] + np.sqrt(wg * shrink) * ga)[None, None, :] \
        + np.sqrt(wu * shrink)[None, None, :] * ua[:, None, :] + np.sqrt(we * shrink)[None, None, :] * e
    sigma = cm.sigma[start : start + days].copy()
    if scn.garch:
        sigma = sigma * np.sqrt(0.5 * cm.s2_mkt[start : start + days] + 0.5 * world.garch_variance(g_raw))
    if sid == "H02a":
        size_ = np.where(streams.rng(S_EXPOSURE, idx).random(days + p["H"] - 1) < 0.5, -1.0, 1.0)
        expo = np.convolve(size_, np.ones(p["H"]) / p["H"], mode="valid")
        sigma = sigma * expo / math.sqrt(np.mean(expo ** 2))
    X = sigma * (path / math.sqrt(YEAR) + eps)
    if sid == "H02b":
        k = p["H"]
        cs = np.cumsum(np.concatenate([np.zeros((H, m, 1)), X], axis=2), axis=2)
        lo = np.maximum(np.arange(days) - k + 1, 0)
        X = (cs[:, :, 1:] - cs[:, :, lo]) / (np.arange(days) - lo + 1)
    elif sid == "H02c":
        X = np.concatenate([X[:, :, :1], (1 - p["k"]) * X[:, :, 1:] + p["k"] * X[:, :, :-1]], axis=2)
    hist, fwdw = path[:, :, EXPLORE:HISTORY].mean(axis=2), path[:, :, HISTORY:].mean(axis=2)
    fam = world.Family(idx=idx, batch=batch, freeze=freeze, X=X, theta=hist, theta_fwd=fwdw, has_edge=has,
                       noise_sd_h=math.sqrt(wc0 + wg + wu + we / m),
                       noise_sd_f=math.sqrt(wc0 + wg + wu / H + we / (H * m)), mean_sigma=1.0, extra=extra)
    fam.extra["g"] = g
    if not np.all(path == path[:, :, :1]):
        fam.extra["theta_path"] = path
    if sid in ("H08m", "H08x") and not has and streams.rng(S_RARE, idx).random() < p["share"]:
        _rare_event(p, streams, fam)
    if sid in ("H10", "H11"):
        _data_artefacts(p if sid == "H10" else p["H10"], streams, fam)
    if sid == "H12":
        _hedge_k(p, streams, cm, fam, start)
    return fam


def _rare_event(p: dict, streams: seeds.Streams, fam: world.Family) -> None:
    days = fam.X.shape[2]
    prob = p["expected_crashes"] / fam.n_forward
    crash = streams.rng(S_RARE, fam.idx, 1).random(days) < prob
    J = p["J"]
    fam.X = fam.X + np.where(crash, -J + prob * J, prob * J)[None, None, :]
    fam.extra.update(rare_event=True, crash_days=np.flatnonzero(crash), crash_prob=prob)


def _data_artefacts(q: dict, streams: seeds.Streams, fam: world.Family) -> None:
    rng = streams.rng(S_H10, fam.idx)
    H, m, days = fam.X.shape
    z = (fam.X - fam.X.mean(axis=2, keepdims=True)) / fam.X.std(axis=2, keepdims=True)
    weight = np.where(np.abs(z) > H10_TAIL, H10_TAIL_FACTOR, 1.0)
    base = q["missing"] / q["gap_days"] / weight.mean(axis=2, keepdims=True)    # mean share missing ≈ q["missing"]
    starts = rng.random((H, m, days)) < base * weight
    missing = np.zeros((H, m, days), dtype=bool)
    for d in range(q["gap_days"]):
        missing[:, :, d:] |= starts[:, :, : days - d]
    revised = rng.random((H, m, days)) < q["revised"]
    revision = np.where(revised, H10_REVISION_SD * rng.standard_normal((H, m, days)) + H10_REVISION_FAVOUR, 0.0)
    stop = np.full((H, m), -1)
    stops = rng.random((H, m)) < q["stopped"]
    when = rng.integers(HISTORY, days, size=(H, m))           # a stop happens to a live executable: after the freeze
    X = fam.X + revision
    for h, v in zip(*np.nonzero(stops)):
        s = int(when[h, v])
        stop[h, v] = s
        X[h, v, s] = -q["final_loss"]
        X[h, v, s + 1 :] = 0.0
    fam.X = X
    fam.extra.update(missing=missing, revision=revision, revision_lag=H10_LAG, stop_day=stop)


def _hedge_k(p: dict, streams: seeds.Streams, cm: HCommon, fam: world.Family, start: int) -> None:
    rng = streams.rng(S_H12, fam.idx)
    H, m, days = fam.X.shape
    K = p["K"]
    C = cm.factors[:, start : start + days]
    b0 = rng.uniform(-1.0, 1.0, size=(H, K))
    steps = rng.standard_normal((H, K, days)) * p["beta_annual_sd"] / math.sqrt(YEAR)
    const = rng.random(H) < p["constant_beta_share"]
    steps[const] = 0.0
    beta = b0[:, :, None] + np.cumsum(steps, axis=2)
    unhedged = fam.X + np.einsum("hkt,kt->ht", beta, C)[:, None, :]
    Xh, _ = hedge_mod.hedged(unhedged.reshape(H * m, days), C)
    fam.extra.update(true_X=fam.X, beta=beta, constant_beta=const, unhedged=unhedged.reshape(H * m, days), factors=C)
    fam.X = Xh.reshape(H, m, days)


def batches(sid: str, p: dict, size_name: str, streams: seeds.Streams, size: world.Size | None = None):
    """Yield ``(batch from 0, freeze day, [families])`` of held-out world ``sid`` with set parameters ``p``.
    ``size`` replaces the pre-registered size's dimensions (tests only: a smaller programme)."""
    if size_name not in SIZES_OF[sid]:
        raise ValueError(f"{sid} is not pre-registered at size {size_name}")
    scn = base_scenario(sid, p)
    size = size or world.SIZES[size_name]
    n_b = world.programme(scn, size, streams)
    cm = common(sid, p, scn, streams)
    mirror = p.get("H01") if sid == "H11" else (p if sid == "H01" else None)
    idx = 0
    for b, (fz, n) in enumerate(zip(world.freeze_days(size.B), n_b)):
        n = int(n)
        pairs = int(mirror["mirror_share"] * n / 2) if mirror else 0
        fams = []
        for i in range(n):
            partner = fams[i - 1].extra["g"] if (i % 2 == 1 and i < 2 * pairs) else None
            fam = make_family(sid, p, scn, size, streams, cm, idx, b, int(fz), size.B, partner)
            if partner is not None:
                fam.extra["mirror_of"] = fams[i - 1].idx
            fams.append(fam)
            idx += 1
        yield b, int(fz), fams
