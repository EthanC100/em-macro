"""The two-group development candidate (``manhattan/stats/hier_twogroup.py``; spec
``docs/manhattan/drafts/M_TWO_GROUP_SPEC.md`` section 2): it nests the analytic model of Protocol 3.1, its
closed form matches brute-force integration, and its grid posterior matches a brute-force sum."""
from __future__ import annotations

import itertools
import math

import numpy as np
import pytest
from scipy.special import logsumexp
from scipy.stats import norm

from manhattan.stats import hier_analytic as ha
from manhattan.stats import hier_twogroup as tg


def _data(n: int, seed: int, r_F: float = 0.1, classes: int = 3) -> ha.Data:
    rng = np.random.default_rng(seed)
    a = rng.normal(0.4, 0.5, n)
    s_H = np.full(n, 0.38)
    years = rng.uniform(0.0, 4.0, n)
    s_F = 1.0 / np.sqrt(np.maximum(years, 0.25))
    y_F = 0.6 * a + s_F * rng.standard_normal(n)
    y_F[years < 0.25] = np.nan
    channel = np.array(["blind"] * n, dtype=object)
    channel[1] = "adaptive"
    return ha.Data(y_H=a + s_H * rng.standard_normal(n), s_H=s_H, y_F=y_F, s_F=s_F,
                   mech=rng.integers(0, classes, n), age=years, channel=channel, r_F=r_F)


def test_share_zero_is_the_analytic_model():
    d = _data(8, 3)
    one = ha.fit_many(d)
    two = tg.fit_many(d, grid=tg.Grid(share=np.array([0.0]), share_w=None, delta=np.array([0.3]), tau_e=np.array([0.2])))
    for a, b in zip(one, two):
        assert a.spec == b.spec and a.grid_points == b.grid_points and a.ok == b.ok
        assert abs(a.log_evidence - b.log_evidence) < 1e-9
        for k in ("pi", "mean", "sd", "conflict"):
            np.testing.assert_allclose(getattr(a, k), getattr(b, k), atol=1e-10)
        assert np.all(b.edge_group == 0.0)


@pytest.mark.parametrize("y_H,y_F,w,r_F,nu", [(0.9, 0.5, 0.10, 0.0, 0.0), (0.1, None, 0.25, 0.0, 0.0),
                                              (None, 0.8, 0.10, 0.3, 0.7), (1.6, -0.4, 0.10, 0.2, -1.1)])
def test_family_closed_form_matches_numerical_integration(y_H, y_F, w, r_F, nu):
    h = dict(mu_A=0.1, tau_A=0.3, psi=1.1, share=0.3, delta=0.9, tau_E=0.25, rho=0.7)
    s_H, s_F = 0.38, 0.6
    cf = tg.family_posterior(y_H, s_H, y_F, s_F, w=w, nu=nu, r_F=r_F, **h)
    # brute force: integrate over a_f and η_f on a fine grid, component by component
    comps_a = [((1 - w) * (1 - h["share"]), h["mu_A"], h["tau_A"]), ((1 - w) * h["share"], h["mu_A"] + h["delta"], h["tau_E"]),
               (w, h["mu_A"], ha.S_ROBUST)]
    comps_e = [(1 - w, ha.ETA_SD), (w, ha.S_ROBUST)]
    eH = (h["psi"] * s_H) ** 2
    seF = h["psi"] * s_F
    eF, yF = (1 - r_F) * seF**2, (None if y_F is None else y_F - math.sqrt(r_F) * seF * nu)
    Z = P = M1 = M2 = EG = 0.0
    for k, (wa, ma, sa) in enumerate(comps_a):
        a = np.linspace(ma - 9 * sa, ma + 9 * sa, 1601)
        for we, se in comps_e:
            e = np.linspace(-9 * se, 9 * se, 1601)
            A, E = np.meshgrid(a, e, indexing="ij")
            th = h["rho"] * A + E
            dens = wa * we * norm.pdf(A, ma, sa) * norm.pdf(E, 0, se)
            if y_H is not None:
                dens = dens * norm.pdf(y_H, A, math.sqrt(eH))
            if yF is not None:
                dens = dens * norm.pdf(yF, th, math.sqrt(eF))
            cell = (a[1] - a[0]) * (e[1] - e[0])
            z = dens.sum() * cell
            Z += z
            P += (dens * (th >= ha.THETA_MIN)).sum() * cell
            M1 += (dens * th).sum() * cell
            M2 += (dens * th * th).sum() * cell
            EG += z if k == 1 else 0.0
    assert cf["log_lik"] == pytest.approx(math.log(Z), abs=1e-4)
    assert cf["pi"] == pytest.approx(P / Z, abs=2e-3)
    assert cf["mean"] == pytest.approx(M1 / Z, abs=1e-4)
    assert cf["sd"] == pytest.approx(math.sqrt(M2 / Z - (M1 / Z) ** 2), abs=1e-4)
    assert cf["edge_group"] == pytest.approx(EG / Z, abs=1e-5)


def test_grid_posterior_matches_brute_force_sum():
    """Every node, retention cell, retention-prior node and common-shock node summed by hand, two classes."""
    d = _data(6, 11, r_F=0.15, classes=2)
    g = tg.Grid(mu=np.array([-0.1, 0.2, 0.5]), tau=np.array([0.2, 0.5]), psi=np.array([1.0, 1.2]),
                share=np.array([0.1, 0.5, 0.8]), share_w=np.array([0.2, 0.3, 0.5]), delta=np.array([0.5, 1.1]),
                tau_e=np.array([0.2, 0.6]), prune=None)
    sp = ha.SPECS[0]
    fit = tg.fit(d, sp, grid=g)
    lq, lph = ha.rho_prior(sp.mu_rho)                                    # (Hn, G), (Hn,)
    nus, lnu = ha.NU_GRID, ha.NU_LOGW
    nodes = list(itertools.product(range(3), range(2), range(2), range(3), range(2), range(2)))
    cls = d.mech
    F, G = d.n_f, ha.RHO_GRID.size
    # per family, node, ρ cell, shock: likelihood and Π, mean, second moment, edge group
    L = np.zeros((len(nodes), G, nus.size, F))
    S = np.zeros((4, len(nodes), G, nus.size, F))
    for n, (i, j, k, p, q, r) in enumerate(nodes):
        for gi, rho in enumerate(ha.RHO_GRID):
            for v, nu in enumerate(nus):
                for f in range(F):
                    wH = bool(d.reserve_weight[f])
                    cf = tg.family_posterior(d.y_H[f] if wH else None, d.s_H[f], None if np.isnan(d.y_F[f]) else d.y_F[f],
                                             d.s_F[f], mu_A=g.mu[i], tau_A=g.tau[j], psi=g.psi[k], share=g.share[p],
                                             delta=g.delta[q], tau_E=g.tau_e[r], rho=rho, nu=nu, r_F=d.r_F)
                    L[n, gi, v, f] = cf["log_lik"]
                    S[:, n, gi, v, f] = cf["pi"], cf["mean"], cf["sd"] ** 2 + cf["mean"] ** 2, cf["edge_group"]
    lprior = np.array([norm.logpdf(g.mu[i], *ha.PRIORS["mu_A"]) + math.log([0.2, 0.3, 0.5][p])
                       for (i, _j, _k, p, *_rest) in nodes])
    # log weight of (node, h, shock, ρ cell of class 0, ρ cell of class 1)
    Lc = np.stack([L[..., cls == c].sum(axis=-1) for c in (0, 1)])                     # (2, nodes, G, V)
    joint = (lprior[:, None, None, None, None] + lph[None, :, None, None, None] + lnu[None, None, :, None, None]
             + lq[None, :, None, :, None] + lq[None, :, None, None, :]
             + np.moveaxis(Lc[0], 2, 1)[:, None, :, :, None] + np.moveaxis(Lc[1], 2, 1)[:, None, :, None, :])
    logZ = logsumexp(joint)
    post = np.exp(joint - logZ)                                                       # (nodes, Hn, V, G0, G1)
    # pass 2 skips cells holding less than CELL_MIN (1e-10) of the weight, as hier_analytic does: hence 1e-6
    for f in range(F):
        c = cls[f]
        wf = post.sum(axis=1)                                                         # (nodes, V, G0, G1)
        wf = wf.sum(axis=3) if c == 0 else wf.sum(axis=2)                             # (nodes, V, G_c)
        wf = np.moveaxis(wf, 2, 1)                                                    # (nodes, G, V)
        assert fit.pi[f] == pytest.approx((wf * S[0, ..., f]).sum(), abs=1e-6)
        m = (wf * S[1, ..., f]).sum()
        assert fit.mean[f] == pytest.approx(m, abs=1e-6)
        assert fit.sd[f] == pytest.approx(math.sqrt((wf * S[2, ..., f]).sum() - m * m), abs=1e-6)
        assert fit.edge_group[f] == pytest.approx((wf * S[3, ..., f]).sum(), abs=1e-6)
    share = np.array([post[[n for n, nd in enumerate(nodes) if nd[3] == p]].sum() for p in range(3)])
    np.testing.assert_allclose(fit.share_post, share, atol=1e-10)
    # the evidence includes the prior weights of the new axes (the share's as given, Δ's and τ_E's equal)
    assert fit.log_evidence == pytest.approx(logZ - math.log(2 * 2), abs=1e-8)


def test_draws_follow_the_posterior():
    d = _data(6, 5)
    g = tg.Grid(mu=np.linspace(-0.3, 0.9, 13), tau=np.array([0.2, 0.5]), psi=np.array([1.0]),
                share=np.array([0.2, 0.5]), share_w=None, delta=np.array([0.6, 1.2]), tau_e=np.array([0.3]))
    fit = tg.fit(d, grid=g, draws=20_000, seed=4)
    assert fit.draws.shape == (20_000, 6)
    np.testing.assert_allclose(fit.draws.mean(axis=0), fit.mean, atol=0.03)
    np.testing.assert_allclose((fit.draws >= ha.THETA_MIN).mean(axis=0), fit.pi, atol=0.02)


def test_revision_grid():
    """Revision 1: Δ's floor is two reserve standard errors; the share's prior is uniform (weights = cell widths)."""
    g = tg.Grid()
    assert tg.DELTA_FLOOR == round(2 * math.sqrt(252 / 1750), 2) == 0.76
    assert g.delta.min() > 0.76 and g.delta.max() < 3.0 and g.delta.size == 12
    w = np.exp(g.log_share_w)
    assert w.sum() == pytest.approx(1.0) and g.share.min() == pytest.approx(0.005)
    sd = math.sqrt(w @ g.share**2 - (w @ g.share) ** 2)
    assert sd == pytest.approx(math.sqrt(1 / 12), abs=0.01)          # criterion (1)'s 0.144 is half of it
    v1 = tg.grid_v1()
    assert v1.delta.min() == pytest.approx(0.355) and v1.share.size == 10 and v1.share_w is None
