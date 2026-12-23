"""The analytic hierarchical model of Protocol v3.1 section 7 with **two groups in the apparent edge**: a
**development candidate** of worker chat 04 (Project Manhattan), specified in
``docs/manhattan/drafts/M_TWO_GROUP_SPEC.md`` before any fit was run. Not in force; no run of record uses it.
**Its identification check failed** (NO-GO: the share is not identified in D02, where edges are rare;
``results/manhattan_sim/v2/m04/IDENTIFICATION.md``). It is in no code list of the runner and no pipeline imports
it; it is kept so that the check can be repeated. Its one authorised revision (the default grid) failed too, and the
repair of M is closed (``results/manhattan_sim/v2/m04/CLOSE_OUT.md``).

    a_f ~ (1 − w) · [ (1 − π) Normal(μ_A, τ_A²) + π Normal(μ_A + Δ, τ_E²) ] + w Normal(μ_A, s_R²)
    θ_f = ρ_{m(f)} a_f + η_f,   η_f ~ (1 − w) Normal(0, 0.02²) + w Normal(0, s_R²)          (3.1, unchanged)
    y^H_f, y^F_f, ψ, r, ν                                                                     (3.1, unchanged)

The **base group** is 3.1's hump with 3.1's priors on ``μ_A`` and ``τ_A``: nothing is fixed at zero. The **edge
group** sits ``Δ`` above it with spread ``τ_E`` and share ``π``, all three learned on a fixed grid:

    π   ~ Uniform(0, 1)        15 cells, finer near zero, each node weighted by its cell's width (revision 1)
    Δ   ~ Uniform(0.76, 3.0)   12 midpoints (revision 1; the first specification had Uniform(0.24, 3.0): grid_v1)
    τ_E ~ half-Normal(0.5)     3 equal-probability nodes (τ_A's prior)

With ``π`` fixed at 0 this is ``hier_analytic`` number for number (``tests/test_manhattan_hier_twogroup.py``).

**How the grid is evaluated.** A family's likelihood at a node is a weighted sum over three components of
``a_f`` (base, edge, wide), each of which is ``hier_analytic``'s own closed form (``_components``) at that
component's prior mean and variance. The base component depends on ``(μ_A, τ_A, ψ)``, the edge component on
``(μ_A + Δ, τ_E, ψ)`` and the wide one on ``(μ_A, ψ)``, so each is tabulated once on its own few values and the
node's likelihood is a weighted sum of table entries. Nodes are pruned on the reserve-only posterior exactly as in
``hier_analytic`` (``e^−18`` of the best, under every robust weight), over all six axes of the apparent edge.

``Fit.edge_group`` is each family's posterior probability of the edge group; ``Fit.share_post`` the posterior of
``π`` on its grid. ``Π_f`` is a posterior probability under this model, never an error rate.
"""
from __future__ import annotations

import math
import time
from dataclasses import dataclass, field

import numpy as np
from scipy.special import logsumexp, ndtr
from scipy.stats import norm

from . import hier_analytic as ha

# Revision 1 (docs/manhattan/drafts/M_TWO_GROUP_REVISION.md), the default: the share on 15 cells weighted by width,
# finer near zero; Δ ~ Uniform(0.76, 3.0), 0.76 being two reserve standard errors (2 √(252 / 1,750), rounded).
SHARE_EDGES = np.array([0, 0.01, 0.02, 0.04, 0.07, 0.10, 0.15, 0.20, 0.30, 0.40, 0.50, 0.60, 0.70, 0.80, 0.90, 1.0])
SHARE_GRID = 0.5 * (SHARE_EDGES[:-1] + SHARE_EDGES[1:])
SHARE_W = np.diff(SHARE_EDGES)
DELTA_FLOOR = 0.76
DELTA_GRID = DELTA_FLOOR + (3.0 - DELTA_FLOOR) / 12 * (np.arange(12) + 0.5)
TAU_E_GRID = ha._half_normal_nodes(0.5, 3)
# The first specification (M_TWO_GROUP_SPEC.md), not identified in D02 (step 3's NO-GO): kept to repeat that check.
SHARE_GRID_V1 = 0.05 + 0.10 * np.arange(10)
DELTA_GRID_V1 = 0.24 + 0.23 * (np.arange(12) + 0.5)
CHUNK = 2_000_000               # array elements evaluated at a time: bounds memory, changes no number
TIMING: dict = {}                # seconds by phase of the last fit_many call (development diagnostics)


@dataclass(frozen=True)
class Grid:
    """The fixed grid of the apparent edge. The defaults are the specification's; tests use small ones."""
    mu: np.ndarray = field(default_factory=lambda: ha.MU_A_GRID.copy())
    tau: np.ndarray = field(default_factory=lambda: ha.TAU_A_GRID.copy())
    psi: np.ndarray = field(default_factory=lambda: ha.PSI_GRID.copy())
    share: np.ndarray = field(default_factory=lambda: SHARE_GRID.copy())
    share_w: np.ndarray | None = field(default_factory=lambda: SHARE_W.copy())     # prior weights; None: equal
    delta: np.ndarray = field(default_factory=lambda: DELTA_GRID.copy())
    tau_e: np.ndarray = field(default_factory=lambda: TAU_E_GRID.copy())
    prune: float | None = ha.PRUNE_LOG          # None: keep every node (brute-force checks)

    def __post_init__(self):
        s = np.asarray(self.share, dtype=float)
        if s.ndim != 1 or s.size < 1 or np.any(s < 0) or np.any(s >= 1):
            raise ValueError("the share's nodes must lie in [0, 1)")
        if self.share_w is not None and (np.shape(self.share_w) != s.shape or np.any(np.asarray(self.share_w) <= 0)):
            raise ValueError("one positive prior weight per share node")

    @property
    def log_share_w(self) -> np.ndarray:
        """Log prior weight of each share node, normalised to sum to 1."""
        w = np.ones(np.size(self.share)) if self.share_w is None else np.asarray(self.share_w, dtype=float)
        return np.log(w / w.sum())


def grid_v1() -> Grid:
    """The grid of the first specification (step 3's NO-GO)."""
    return Grid(share=SHARE_GRID_V1.copy(), share_w=None, delta=DELTA_GRID_V1.copy())


@dataclass
class Fit:
    spec: str
    ok: bool                    # the grid gate of hier_analytic (mass on the ends of μ_A's grid)
    edge_mass: float
    pi: np.ndarray              # (F,) Pr(θ_f ≥ θ_min | data)
    mean: np.ndarray            # (F,) posterior mean of θ_f
    sd: np.ndarray              # (F,) posterior standard deviation of θ_f
    conflict: np.ndarray        # (F,) posterior weight of the wide component of η_f
    edge_group: np.ndarray      # (F,) posterior probability that a_f is in the edge group
    hyper: dict
    log_evidence: float
    grid_points: int            # apparent-edge nodes kept after pruning
    share_grid: np.ndarray
    share_post: np.ndarray
    seconds: float = 0.0
    draws: np.ndarray | None = field(default=None, repr=False)

    @property
    def converged(self) -> bool:
        return self.ok

    @property
    def share_mean(self) -> float:
        return float(self.share_post @ self.share_grid)

    @property
    def share_sd(self) -> float:
        m = self.share_mean
        return float(math.sqrt(max(self.share_post @ (self.share_grid - m) ** 2, 0.0)))


def _log(x):
    with np.errstate(divide="ignore"):
        return np.log(np.asarray(x, dtype=float))


def _reserve_tables(d: ha.Data, sel, g: Grid, psi_grid):
    """Log reserve densities of the families ``sel`` under each component: base ``(f, μ, τ, ψ)``, edge
    ``(f, μ, Δ, τ_E, ψ)``, wide ``(f, μ, ψ)``. A family with no reserve term has 0 everywhere."""
    wH = d.reserve_weight[sel]
    y = np.where(wH, d.y_H[sel], 0.0)[:, None, None, None]
    e = (psi_grid[None, None, None, :] * np.where(wH, d.s_H[sel], 1.0)[:, None, None, None]) ** 2
    mu = g.mu[None, :, None, None]
    r0 = ha._log_normal(y, mu, g.tau[None, None, :, None] ** 2 + e)
    rR = ha._log_normal(y, mu, ha.S_ROBUST**2 + e)[:, :, 0, :]
    m1 = (g.mu[:, None] + g.delta[None, :])[None, :, :, None, None]
    r1 = ha._log_normal(y[..., None], m1, g.tau_e[None, None, None, :, None] ** 2 + e[..., None, :])
    off = ~wH
    r0[off], r1[off], rR[off] = 0.0, 0.0, 0.0
    return r0, r1, rR


def _keep(d: ha.Data, g: Grid, psi_grid) -> np.ndarray:
    """Flat indices of the ``(μ, τ, ψ, π, Δ, τ_E)`` nodes whose reserve-only posterior, under any robust weight of
    the six models, is within ``e^−prune`` of the best (all nodes when ``prune`` is None)."""
    shape = (g.mu.size, g.tau.size, psi_grid.size, g.share.size, g.delta.size, g.tau_e.size)
    if g.prune is None or not d.reserve_weight.any():
        return np.arange(int(np.prod(shape)))
    F = d.n_f
    ls_in, ls_out = _log(g.share), _log(1.0 - g.share)
    lp = norm.logpdf(g.mu, *ha.PRIORS["mu_A"])[:, None, None, None, None, None]
    keep = np.zeros(shape, dtype=bool)
    per = g.mu.size * g.tau.size * psi_grid.size * g.delta.size * g.tau_e.size
    step = max(1, CHUNK // per)
    for w in ha.ALL_W:
        post = np.zeros(shape)
        for a in range(0, F, step):
            sel = np.arange(a, min(F, a + step))
            r0, r1, rR = _reserve_tables(d, sel, g, psi_grid)
            # (f, μ, τ, ψ, Δ, τ_E) for each share node
            b0 = (math.log(1 - w) + r0)[:, :, :, :, None, None]
            b1 = (math.log(1 - w) + np.moveaxis(r1, 4, 2))[:, :, None, :, :, :]          # (f, μ, 1, ψ, Δ, τ_E)
            bR = (math.log(w) + rR)[:, :, None, :, None, None]
            for p in range(g.share.size):
                x = np.logaddexp(np.logaddexp(ls_out[p] + b0, ls_in[p] + b1), bR)
                post[:, :, :, p] += x.sum(axis=0)
        post += lp + g.log_share_w[None, None, None, :, None, None]
        keep |= post >= post.max() - g.prune
    return np.flatnonzero(keep.ravel())


def _comp(d: ha.Data, sel, mu, tau, psi, nu, k, now, w: float, wide: bool, moments: bool, rho=ha.RHO_GRID):
    """One component of ``a_f`` for the families ``sel`` at the values ``mu, tau, psi`` (each ``(U,)``), every
    retention cell and every common-shock node: ``hier_analytic._components`` read at the narrow (``wide=False``)
    or wide component of ``a``, with ``η``'s two components mixed. Returns the log density ``(U, G, V, f)`` and,
    with ``moments``, ``Π``, mean, second moment and the wide-``η`` weight under that component."""
    ll, m, c = ha._components(d, sel, mu[:, None, None, None], tau[:, None, None, None], psi[:, None, None, None],
                              rho[None, :, None, None], nu[None, None, :, None], k, now, moments=moments)
    ia = 1 if wide else 0
    lw = ll[..., ia, :] + _log([1.0 - w, w])
    T = logsumexp(lw, axis=-1)
    if not moments:
        return (T,)
    p = np.exp(lw - T[..., None])
    m, c = m[..., ia, :], c[..., ia, :]
    return (T, (p * ndtr((m - ha.THETA_MIN) / np.sqrt(c))).sum(-1), (p * m).sum(-1), (p * (c + m * m)).sum(-1),
            p[..., 1])


def fit_many(data: ha.Data, specs=ha.SPECS, *, grid: Grid | None = None, draws: int = 0, seed: int = 0) -> list[Fit]:
    """Fit several of the six models with the two-group prior. ``draws > 0`` adds posterior draws of ``θ_f``
    (seeded from ``seed`` and the model's name)."""
    g = grid or Grid()
    out: dict[str, Fit] = {}
    groups: dict[tuple, list[ha.Spec]] = {}
    for sp in specs:
        groups.setdefault((sp.psi_fixed, sp.decay), []).append(sp)
    F = data.n_f
    classes = np.unique(data.mech)
    cls = np.searchsorted(classes, data.mech)
    nu, lnu = (ha.NU_GRID, ha.NU_LOGW) if data.r_F > 0 and data.has_forward.any() else (np.zeros(1), np.zeros(1))
    G, V, M = ha.RHO_GRID.size, nu.size, classes.size
    ls_in, ls_out = _log(g.share), _log(1.0 - g.share)
    for (psi_fixed, decay), members in groups.items():
        t0 = time.time()
        psi_grid = g.psi if psi_fixed is None else np.array([float(psi_fixed)])
        shape = (g.mu.size, g.tau.size, psi_grid.size, g.share.size, g.delta.size, g.tau_e.size)
        tk = time.time()
        kept = _keep(data, g, psi_grid)
        TIMING["keep"] = time.time() - tk
        i_mu, i_tau, i_psi, i_sh, i_dl, i_te = np.unravel_index(kept, shape)
        N = kept.size
        lprior = (norm.logpdf(g.mu[i_mu], *ha.PRIORS["mu_A"]) + g.log_share_w[i_sh] - math.log(g.delta.size)
                  - math.log(g.tau_e.size))
        # the components' own few values, and each node's index into them
        u0, j0 = np.unique(np.stack([i_mu, i_tau, i_psi]), axis=1, return_inverse=True)
        m1 = np.round(g.mu[i_mu] + g.delta[i_dl], 12)
        u1, j1 = np.unique(np.stack([m1, g.tau_e[i_te], psi_grid[i_psi]]), axis=1, return_inverse=True)
        uR, jR = np.unique(np.stack([i_mu, i_psi]), axis=1, return_inverse=True)
        j0, j1, jR = j0.ravel(), j1.ravel(), jR.ravel()
        vals = {"0": (g.mu[u0[0]], g.tau[u0[1]], psi_grid[u0[2]], False),
                "1": (u1[0], u1[1], u1[2], False),
                "R": (g.mu[uR[0]], np.ones(uR.shape[1]), psi_grid[uR[1]], True)}
        k_f, now_f = ha.decay_factors(data.age) if decay else (np.ones(F), np.ones(F))
        ws = tuple(sorted({sp.w for sp in members}))
        lw_sh = {w: (math.log(1 - w) + ls_out[i_sh], math.log(1 - w) + ls_in[i_sh], math.log(w)) for w in ws}

        def tables(sel, w, moments):
            return {c: _comp(data, sel, *v[:3], nu, k_f[sel], now_f[sel], w, v[3], moments) for c, v in vals.items()}

        tk = time.time()
        # pass 1: every class's log likelihood at every kept node, retention cell and shock node. A family with no
        # forward record has the same likelihood in every cell, so it is computed once per node.
        Lm = {w: np.zeros((M, N, G, V)) for w in ws}
        n_u = max(u0.shape[1], u1.shape[1], uR.shape[1])
        hasF = data.has_forward
        no_f = np.flatnonzero(~hasF)
        nstep1 = max(1, CHUNK // max(1, no_f.size))
        for w in ws:
            if not no_f.size:
                break
            T = {c: _comp(data, no_f, *v[:3], np.zeros(1), k_f[no_f], now_f[no_f], w, v[3], False, rho=ha.RHO_GRID[:1])[0][:, 0, 0]
                 for c, v in vals.items()}                                                     # (U, f)
            l0, l1, lR = lw_sh[w]
            for b in range(0, N, nstep1):
                s_ = slice(b, min(N, b + nstep1))
                tot = np.logaddexp(np.logaddexp(l0[s_, None] + T["0"][j0[s_]], l1[s_, None] + T["1"][j1[s_]]),
                                   lR + T["R"][jR[s_]])                                        # (n, f)
                for j in np.unique(cls[no_f]):
                    Lm[w][j, s_] += tot[:, cls[no_f] == j].sum(axis=-1)[:, None, None]
        with_f = np.flatnonzero(hasF)
        fstep = max(1, CHUNK // (n_u * G * V))
        for a in range(0, with_f.size, fstep):
            sel = with_f[a : a + fstep]
            for w in ws:
                T = tables(sel, w, False)
                top = np.maximum(np.maximum(T["0"][0].max(axis=0), T["1"][0].max(axis=0)), T["R"][0].max(axis=0))
                E = {c: np.exp(T[c][0] - top) for c in T}                                       # (U, G, V, f), at most 1
                a0, a1 = np.exp(lw_sh[w][0]), np.exp(lw_sh[w][1])
                aR = math.exp(lw_sh[w][2])
                nstep = max(1, CHUNK // (G * V * sel.size))
                for b in range(0, N, nstep):
                    s_ = slice(b, min(N, b + nstep))
                    x = a0[s_, None, None, None] * E["0"][j0[s_]]
                    x += a1[s_, None, None, None] * E["1"][j1[s_]]
                    x += aR * E["R"][jR[s_]]
                    x = np.log(x) + top                                                         # (n, G, V, f)
                    for j in np.unique(cls[sel]):
                        Lm[w][j, s_] += x[..., cls[sel] == j].sum(axis=-1)
        TIMING["pass1"] = time.time() - tk
        tk = time.time()
        weights = {}
        for sp in members:
            lq, lph = ha.rho_prior(sp.mu_rho)
            Q = np.exp(lq)                                                                     # (Hn, G)
            L = Lm[sp.w]                                                                       # (M, N, G, V)
            Lt = np.moveaxis(L, 2, 3)                                                          # (M, N, V, G), a view
            Lmax = Lt.max(axis=3, keepdims=True)
            A = np.empty((M, N, V, Q.shape[0]))                                                # (M, N, V, Hn)
            nstep = max(1, CHUNK // (M * V * G))
            for b in range(0, N, nstep):
                s_ = slice(b, min(N, b + nstep))
                A[:, s_] = Lmax[:, s_] + np.log(np.exp(Lt[:, s_] - Lmax[:, s_]) @ Q.T)
            Tn = lprior[:, None, None] + lnu[None, :, None] + lph[None, None, :] + A.sum(axis=0)     # (N, V, Hn)
            logZ = float(logsumexp(Tn))
            W = np.empty_like(L)                                                               # (M, N, G, V)
            Wt = np.moveaxis(W, 2, 3)
            for b in range(0, N, nstep):
                s_ = slice(b, min(N, b + nstep))
                B = (Tn[s_] - logZ)[None] - A[:, s_]                                            # (M, n, V, Hn)
                Bmax = B.max(axis=3, keepdims=True)
                Wt[:, s_] = np.exp(Lt[:, s_] + Bmax + np.log(np.exp(B - Bmax) @ Q))
            weights[sp.name] = (W, np.exp(logsumexp(Tn, axis=(1, 2)) - logZ), logZ)
        TIMING["weights"] = time.time() - tk
        tk = time.time()
        # pass 2: each family's posterior on the cells that carry weight
        acc = {}
        for sp in members:
            W = weights[sp.name][0]
            live = np.flatnonzero(W.max(axis=0).ravel() >= ha.CELL_MIN)                      # as hier_analytic
            TIMING["live"] = int(live.size)
            n_i, g_i, v_i = np.unravel_index(live, (N, G, V))
            Wc = W.reshape(M, -1)[:, live]
            Wc = Wc / Wc.sum(axis=1, keepdims=True)
            acc[sp.name] = np.zeros((5, F))                     # Π, mean, 2nd moment, conflict, edge group
            l0, l1, lR = lw_sh[sp.w]
            fstep2 = max(1, CHUNK // (5 * n_u * G * V))
            for a in range(0, F, fstep2):
                sel = np.arange(a, min(F, a + fstep2))
                T = tables(sel, sp.w, True)
                cstep = max(1, CHUNK // sel.size)
                for b in range(0, live.size, cstep):
                    cs = slice(b, min(live.size, b + cstep))
                    ni, gi, vi = n_i[cs], g_i[cs], v_i[cs]
                    parts = []
                    for c, jj, lw in (("0", j0, l0), ("1", j1, l1), ("R", jR, None)):
                        idx = (jj[ni], gi, vi)
                        base = (lw[ni][:, None] if lw is not None else lR) + T[c][0][idx]       # (cells, f)
                        parts.append((base, [x[idx] for x in T[c][1:]]))
                    lz = np.logaddexp(np.logaddexp(parts[0][0], parts[1][0]), parts[2][0])
                    q = [np.exp(b_ - lz) for b_, _ in parts]
                    wt = Wc[cls[sel]][:, cs].T                                                  # (cells, f)
                    for i in range(4):
                        acc[sp.name][i, sel] += (wt * sum(qk * mom[i] for qk, (_, mom) in zip(q, parts))).sum(axis=0)
                    acc[sp.name][4, sel] += (wt * q[1]).sum(axis=0)
        TIMING["pass2"] = time.time() - tk
        shared = time.time() - t0
        for sp in members:
            t1 = time.time()
            W, wn, logZ = weights[sp.name]
            pi, mean, m2, conflict, eg = acc[sp.name]
            ends = (i_mu == 0) | (i_mu == g.mu.size - 1)
            edge = float(wn[ends].sum())
            share_post = np.bincount(i_sh, weights=wn, minlength=g.share.size)
            hyper = {"mu_A": float(wn @ g.mu[i_mu]), "tau_A": float(wn @ g.tau[i_tau]), "psi": float(wn @ psi_grid[i_psi]),
                     "share": float(share_post @ g.share), "delta": float(wn @ g.delta[i_dl]),
                     "tau_E": float(wn @ g.tau_e[i_te]), "nu": float(W[0].sum(axis=(0, 1)) @ nu)}
            for j, m_id in enumerate(classes):
                hyper[f"rho_{int(m_id)}"] = float(W[j].sum(axis=(0, 2)) @ ha.RHO_GRID)
            fit = Fit(spec=sp.name, ok=bool(edge <= ha.EDGE_MASS_MAX and np.isfinite(logZ)), edge_mass=edge,
                      pi=np.clip(pi, 0.0, 1.0), mean=mean, sd=np.sqrt(np.maximum(m2 - mean * mean, 0.0)),
                      conflict=conflict, edge_group=eg, hyper=hyper, log_evidence=logZ, grid_points=int(N),
                      share_grid=np.asarray(g.share, dtype=float).copy(), share_post=share_post)
            if draws:
                fit.draws = _draw(data, sp, W, cls, (i_mu, i_tau, i_psi, i_sh, i_dl, i_te), g, psi_grid, nu,
                                  k_f, now_f, draws, seed)
            fit.seconds = shared / len(members) + time.time() - t1
            out[sp.name] = fit
    return [out[sp.name] for sp in specs]


def _draw(data, sp, W, cls, idx, g: Grid, psi_grid, nu, k_f, now_f, draws: int, seed: int) -> np.ndarray:
    """``draws`` draws of ``θ_f`` from each family's posterior: a (node, ρ, shock) cell from its class's
    weights, then one of the six components from the family's weights there, then a normal. ``(draws, F)``."""
    i_mu, i_tau, i_psi, i_sh, i_dl, i_te = idx
    rng = np.random.default_rng([int(seed) % (2**32), sum(sp.name.encode()), 2])
    F, G, V, N = data.n_f, ha.RHO_GRID.size, nu.size, i_mu.size
    cell = np.empty((F, draws), dtype=int)
    for j in range(W.shape[0]):
        fam = np.flatnonzero(cls == j)
        p = W[j].ravel()
        cell[fam] = rng.choice(p.size, size=(fam.size, draws), p=p / p.sum())
    n, gi, vi = np.unravel_index(cell.T, (N, G, V))                                         # (draws, F)
    mu, ps, rho, nv = g.mu[i_mu[n]], psi_grid[i_psi[n]], ha.RHO_GRID[gi], nu[vi]
    fam = np.arange(F)
    base = ha._components(data, fam, mu, g.tau[i_tau[n]], ps, rho, nv, k_f, now_f)
    edge = ha._components(data, fam, mu + g.delta[i_dl[n]], g.tau_e[i_te[n]], ps, rho, nv, k_f, now_f)
    sh, w = g.share[i_sh[n]], sp.w
    with np.errstate(divide="ignore"):
        la = np.stack([np.log((1 - w) * (1 - sh)), np.log((1 - w) * sh), np.full_like(sh, math.log(w))], axis=-1)
    le = _log([1.0 - w, w])
    ll = np.stack([base[0][..., 0, :], edge[0][..., 0, :], base[0][..., 1, :]], axis=-2)   # (draws, F, 3, 2)
    m = np.stack([base[1][..., 0, :], edge[1][..., 0, :], base[1][..., 1, :]], axis=-2)
    c = np.stack([base[2][..., 0, :], edge[2][..., 0, :], base[2][..., 1, :]], axis=-2)
    lw = (ll + la[..., None] + le).reshape(draws, F, 6)
    p = np.exp(lw - logsumexp(lw, axis=2, keepdims=True))
    comp = (p.cumsum(axis=2) < rng.random((draws, F, 1))).sum(axis=2).clip(0, 5)
    take = lambda x: np.take_along_axis(x.reshape(draws, F, 6), comp[..., None], axis=2)[..., 0]
    return take(m) + np.sqrt(take(c)) * rng.standard_normal((draws, F))


def fit(data: ha.Data, spec: ha.Spec = ha.SPECS[0], *, grid: Grid | None = None, draws: int = 0, seed: int = 0) -> Fit:
    return fit_many(data, (spec,), grid=grid, draws=draws, seed=seed)[0]


def family_posterior(y_H, s_H, y_F, s_F, *, mu_A: float, tau_A: float, psi: float, share: float, delta: float,
                     tau_E: float, rho: float, w: float = ha.W_ROBUST, nu: float = 0.0, r_F: float = 0.0) -> dict:
    """The closed form for one family at given hyperparameters: the six components' weights, ``Π_f``, the
    posterior mean and sd of ``θ_f``, the log likelihood and the edge group's posterior probability."""
    d = ha.Data(y_H=[0.0 if y_H is None else y_H], s_H=[1.0 if s_H is None else s_H],
                y_F=[math.nan if y_F is None else y_F], s_F=[1.0 if s_F is None else s_F], mech=[0], age=[0.0],
                channel=["adaptive" if y_H is None else "blind"], r_F=r_F)
    one = np.arange(1)
    b = ha._components(d, one, mu_A, tau_A, psi, rho, nu, np.ones(1), np.ones(1))
    e = ha._components(d, one, mu_A + delta, tau_E, psi, rho, nu, np.ones(1), np.ones(1))
    ll = np.stack([b[0][0, 0], e[0][0, 0], b[0][0, 1]])                                       # (3, 2)
    m = np.stack([b[1][0, 0], e[1][0, 0], b[1][0, 1]])
    c = np.stack([b[2][0, 0], e[2][0, 0], b[2][0, 1]])
    la = _log([(1 - w) * (1 - share), (1 - w) * share, w])
    lw = ll + la[:, None] + _log([1 - w, w])[None, :]
    p = np.exp(lw - logsumexp(lw))
    mean = float((p * m).sum())
    return {"weights": p, "pi": float((p * ndtr((m - ha.THETA_MIN) / np.sqrt(c))).sum()), "mean": mean,
            "sd": math.sqrt(max(float((p * (c + m * m)).sum()) - mean * mean, 0.0)),
            "log_lik": float(logsumexp(lw)), "edge_group": float(p[1].sum())}
