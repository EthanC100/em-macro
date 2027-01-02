"""Shared, cached features: the main computation reuse across parameter variants.

Every feature is a ``(T, A)`` float64 array aligned so that row ``t`` uses data through the close of day ``t`` only
(PIT: a position built from row ``t`` is applied to the return of day ``t + 1`` by the kernels, never earlier).
Rows before a feature is defined are NaN.

Thousands of candidates share a handful of features (for example every trend candidate with look-back 60 on FX
uses the same ``mom(60)``), so each is computed once per process and, optionally, persisted.

Cache keys are ``sha256(canonical({data_hash, domain, feature, params, feature_code}))``: a change of data, of the
feature's parameters or of this module's source gives a new key, so a stale entry is never read.

Disk entries are ``<key>.npy`` with a ``<key>.sha256`` sidecar. A load verifies the bytes against the sidecar;
a mismatch is *corruption*: the entry is moved aside (``.corrupt-<n>``), the feature is recomputed and the event is
returned to the runner, which logs it. A corrupt entry can therefore cost time but never change a result.
"""
from __future__ import annotations

import io
import os
import time
from pathlib import Path

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

from manhattan.spec import canonical_bytes

from . import data as D
from .ids import sha256_bytes

_CODE_HASH: str | None = None


def feature_code_hash() -> str:
    global _CODE_HASH
    if _CODE_HASH is None:
        _CODE_HASH = sha256_bytes(Path(__file__).read_bytes())
    return _CODE_HASH


# -- the features (pure functions of the fenced panel) --------------------------------------------------------

def _logcum(r: np.ndarray) -> np.ndarray:
    return np.cumsum(np.log1p(np.clip(r, -0.99, None)), axis=0)


def f_cum(panel, dom):
    return _logcum(panel.returns(dom))


def f_mom(panel, dom, L, cum):
    out = np.full_like(cum, np.nan)
    out[L:] = cum[L:] - cum[:-L]
    return out


def f_ewvol(panel, dom, hl, min_obs=20):
    """EWMA standard deviation of daily returns through day t (no look-ahead), NaN before ``min_obs`` days."""
    r = panel.returns(dom)
    lam = 0.5 ** (1.0 / hl)
    v = np.empty_like(r)
    acc = np.zeros(r.shape[1])
    w = 0.0
    for t in range(r.shape[0]):
        acc = lam * acc + (1.0 - lam) * r[t] * r[t]
        w = lam * w + (1.0 - lam)
        v[t] = acc / w
    out = np.sqrt(v)
    out[:min_obs] = np.nan
    return out


def f_zscore(panel, dom, L, cum):
    """(cum[t] - mean(cum[t-L+1..t])) / std(cum[t-L+1..t]): the price's position in its own recent range."""
    out = np.full_like(cum, np.nan)
    win = sliding_window_view(cum, L, axis=0)            # (T-L+1, A, L), window ends at t
    m = win.mean(axis=2)
    s = win.std(axis=2)
    with np.errstate(invalid="ignore", divide="ignore"):
        out[L - 1:] = np.where(s > 0, (cum[L - 1:] - m) / s, 0.0)
    return out


def f_hi(panel, dom, L, cum):
    out = np.full_like(cum, np.nan)
    out[L - 1:] = sliding_window_view(cum, L, axis=0).max(axis=2)
    return out


def f_lo(panel, dom, L, cum):
    out = np.full_like(cum, np.nan)
    out[L - 1:] = sliding_window_view(cum, L, axis=0).min(axis=2)
    return out


def f_carry(panel, dom, L):
    """Rolling mean of the published carry over L days (the carry is already lagged by publication)."""
    c = panel.carry(dom)
    out = np.full_like(c, np.nan)
    cc = np.nan_to_num(c, nan=0.0)
    cs = np.cumsum(cc, axis=0)
    out[L:] = (cs[L:] - cs[:-L]) / L                    # rows 1..L hold the window [t-L+1, t]; row 0 is NaN data
    return out


class FeatureCache:
    """Per-process memory cache with an optional verified disk layer. Not shared between processes in memory;
    forked workers inherit what the parent has already computed (copy-on-write)."""

    def __init__(self, panel, cache_dir: Path | None = None, enabled: bool = True):
        self.panel = panel
        self.dir = Path(cache_dir) if cache_dir else None
        self.enabled = enabled
        self.mem: dict[str, np.ndarray] = {}
        self._keys: dict[tuple, str] = {}
        self.stats = {"mem_hits": 0, "disk_hits": 0, "misses": 0, "compute_s": 0.0, "corrupt": 0}
        self.events: list[dict] = []

    def key(self, dom: str, name: str, **params) -> str:
        return sha256_bytes(canonical_bytes({"data": self.panel.data_hash, "domain": dom, "feature": name,
                                             "params": params, "code": feature_code_hash()}))

    def _disk_load(self, k: str):
        if not self.dir:
            return None
        f, s = self.dir / f"{k}.npy", self.dir / f"{k}.sha256"
        if not (f.exists() and s.exists()):
            return None
        raw = f.read_bytes()
        if sha256_bytes(raw) != s.read_text().strip():
            n = len(list(self.dir.glob(f"{k}.npy.corrupt-*")))
            os.replace(f, self.dir / f"{k}.npy.corrupt-{n}")
            self.stats["corrupt"] += 1
            self.events.append({"event": "cache_corrupt", "key": k, "quarantine": f"{k}.npy.corrupt-{n}"})
            return None
        return np.load(io.BytesIO(raw), allow_pickle=False)

    def _disk_store(self, k: str, arr: np.ndarray) -> None:
        if not self.dir:
            return
        self.dir.mkdir(parents=True, exist_ok=True)
        buf = io.BytesIO()
        np.save(buf, arr, allow_pickle=False)
        raw = buf.getvalue()
        tmp = self.dir / f".{k}.npy.tmp-{os.getpid()}"
        tmp.write_bytes(raw)
        os.replace(tmp, self.dir / f"{k}.npy")
        tmp2 = self.dir / f".{k}.sha256.tmp-{os.getpid()}"
        tmp2.write_text(sha256_bytes(raw))
        os.replace(tmp2, self.dir / f"{k}.sha256")      # sidecar last: an entry without it is ignored

    def get(self, dom: str, name: str, **params) -> np.ndarray:
        if not self.enabled:
            self.stats["misses"] += 1
            t0 = time.perf_counter()
            out = self._compute(dom, name, **params)
            self.stats["compute_s"] += time.perf_counter() - t0
            return out
        t = (dom, name, tuple(sorted(params.items())))
        k = self._keys.get(t)
        if k is None:
            k = self._keys[t] = self.key(dom, name, **params)
        hit = self.mem.get(k)
        if hit is not None:
            self.stats["mem_hits"] += 1
            return hit
        arr = self._disk_load(k)
        if arr is not None:
            self.stats["disk_hits"] += 1
        else:
            self.stats["misses"] += 1
            t0 = time.perf_counter()
            arr = self._compute(dom, name, **params)
            self.stats["compute_s"] += time.perf_counter() - t0
            self._disk_store(k, arr)
        arr.setflags(write=False)
        self.mem[k] = arr
        return arr

    def _levels(self, dom: str) -> dict:
        """root -> feature-view level (the held contract's settlement as known at each decision)."""
        pn = self.panel
        if hasattr(pn, "market") and hasattr(pn, "meta"):
            lv = pn.market(dom)["known_level"]
            return {m.root: lv[:, j] for j, m in enumerate(pn.meta[dom])}
        return _synthetic_levels(pn, dom)

    def _root_returns(self, dom: str) -> dict:
        """root -> feature-view same-contract returns (synthetic panels: a column per root, as ``_levels``)."""
        pn = self.panel
        r = pn.returns(dom)
        if hasattr(pn, "market") and hasattr(pn, "meta"):
            return {m.root: r[:, j] for j, m in enumerate(pn.meta[dom])}
        from . import derived as DV
        roots = sorted({x for _, rs, _ in DV.NAMED.values() for x in rs})
        return {root: r[:, k % r.shape[1]] for k, root in enumerate(roots)}

    def _sep_gap(self, dom: str, params: dict) -> np.ndarray:
        """sep_dots_gap on the panel's rows: declared dots (``period`` = the SEP day) and the fixed-month column."""
        from . import derived as DV
        pn = self.panel
        d = pn.declared(params["dot"])
        n = d["value"].shape[0]
        if hasattr(pn, "market") and hasattr(pn, "meta"):
            j = next(k for k, m in enumerate(pn.meta[dom]) if m.root == DV.NAMED["sep_dots_gap"][1][0])
            fut = pn.market(dom)["fixed_settle:" + params["fixed"]][:, j]
            days = np.asarray(pn.dates[:n]).astype("datetime64[D]").astype(np.int64)
            per = np.asarray(d["period"], dtype=float)
            ok = np.isfinite(per)
            row = np.full(n, -1.0)
            idx = np.searchsorted(days, per[ok].astype(np.int64))
            hit = (idx < days.size) & (days[np.minimum(idx, days.size - 1)] == per[ok].astype(np.int64))
            row[np.flatnonzero(ok)[hit]] = idx[hit]
            a = int(pn.timing[dom].feature_shift)
        else:                                  # synthetic and probe panels: period is the row
            fut = _synthetic_levels(pn, dom)[DV.NAMED["sep_dots_gap"][1][0]]
            row, a = np.asarray(d["period"], dtype=float), 1
        return DV.sep_dots_gap(np.asarray(d["value"], float), row, np.asarray(fut, float)[:n], a)

    def _compute(self, dom: str, name: str, **p) -> np.ndarray:
        pn = self.panel
        if name == "cum":
            return f_cum(pn, dom)
        if name == "mom":
            return f_mom(pn, dom, p["L"], self.get(dom, "cum"))
        if name == "ewvol":
            return f_ewvol(pn, dom, p["hl"])
        if name == "zscore":
            return f_zscore(pn, dom, p["L"], self.get(dom, "cum"))
        if name == "hi":
            return f_hi(pn, dom, p["L"], self.get(dom, "cum"))
        if name == "lo":
            return f_lo(pn, dom, p["L"], self.get(dom, "cum"))
        if name == "carry":
            return f_carry(pn, dom, p["L"])
        if name == "unit_risk":
            vol = self.get(dom, "ewvol", hl=p["hl"])
            with np.errstate(invalid="ignore", divide="ignore"):
                f = (p["ann"] / np.sqrt(252.0)) / (vol * np.sqrt(vol.shape[1]))
            return np.nan_to_num(f, nan=0.0, posinf=0.0, neginf=0.0)
        if name == "absret":
            return np.abs(pn.returns(dom))
        if name in ("volume", "oi", "open_interest", "dollar_volume"):   # feature view: known at each decision
            key = {"oi": "open_interest"}.get(name, name)
            return np.array(pn.activity(dom)[key], dtype=float)
        if name == "derived":                    # runner-side named columns (hte.derived.NAMED) on feature views
            from . import derived as DV
            kind = DV.NAMED[p["col"]][0]
            if kind == "root_return":
                return np.asarray(DV.named(p["col"], {}, self._root_returns(dom))[0], dtype=float)
            if kind == "sep_gap":
                return self._sep_gap(dom, DV.NAMED[p["col"]][2])
            return np.asarray(DV.named(p["col"], self._levels(dom))[0], dtype=float)
        if name in ("rows_to_notice", "rows_since_notice"):   # record:first_notice_dates (contract data)
            if hasattr(pn, "market") and hasattr(pn, "meta"):
                return np.asarray(pn.market(dom)[name], dtype=float)
            r = pn.returns(dom)                                 # synthetic: a quarterly cycle per column
            t = (np.arange(r.shape[0])[:, None] + 7 * np.arange(r.shape[1])[None, :]) % 63
            return (63 - t if name == "rows_to_notice" else t).astype(float)
        if name == "downbeta" and dom != "fx":   # B5-F244: root returns on ES returns, on ES-down rows (commodity)
            from . import derived as DV
            y = np.asarray(pn.returns(dom), dtype=float)
            if hasattr(pn, "market") and hasattr(pn, "meta"):
                eqd = p.get("equity_domain", "equity")
                j = next(k for k, m in enumerate(pn.meta[eqd]) if m.root == p.get("index_root", "ES"))
                eq = np.asarray(pn.returns(eqd)[:, j], dtype=float)
                lag = max(0, int(pn.timing[eqd].feature_shift) - int(pn.timing[dom].feature_shift))
            else:                                 # synthetic and probe panels: another domain's first column
                other = next(d for d in pn.domains() if d != dom)
                eq, lag = np.asarray(pn.returns(other)[:, 0], dtype=float), 0
            return DV.fx_downbeta(y, eq[: y.shape[0]], lag)
        if name == "inflbeta":                 # B4-F204: rolling beta of returns on daily breakeven changes
            from . import derived as DV
            y = np.asarray(pn.returns(dom), dtype=float)
            be = np.asarray(pn.declared(p.get("series", "breakeven_10y"))["value"], dtype=float)[: y.shape[0]]
            x = np.full(y.shape[0], np.nan)
            x[1: be.size] = be[1:] - be[:-1]                   # the change in the value known at each row
            return DV.rolling_beta(y, x, int(p.get("L", 252)))
        if name == "limit":                    # B3-F186: signed limit moves against the dated limit schedule
            from . import derived as DV
            from .declared import event_name
            r = np.asarray(pn.returns(dom), dtype=float)
            if hasattr(pn, "market") and hasattr(pn, "meta"):
                roots = [m.root for m in pn.meta[dom]]
                lvl = np.asarray(pn.market(dom)["known_level"], dtype=float)
            else:                                 # synthetic and probe panels
                roots = [f"R{k}" for k in range(r.shape[1])]
                lvl = 100.0 * np.exp(np.cumsum(np.nan_to_num(r), axis=0))
            with np.errstate(invalid="ignore", divide="ignore"):
                pts = lvl * r / (1.0 + r)                       # same-contract change: S(t) - S(t) / (1 + r)
            lim = np.full_like(r, np.nan)
            for j, root in enumerate(roots):
                nm = event_name(p.get("source", "cme_price_limits"), "limit_reset", "limit_points", f"root={root}")
                try:
                    lim[:, j] = np.asarray(pn.declared(nm)["value"], dtype=float)[: r.shape[0]]
                except KeyError:
                    pass                                         # no schedule for this root: unknown, never 0
            return DV.limit_sign(pts, lim)
        if name in ("volbeta", "downbeta"):    # fx_risk_betas (hte.derived.volbeta / fx_downbeta), fx domain
            from . import derived as DV
            if hasattr(pn, "market") and hasattr(pn, "meta"):
                roots = [m.root for m in pn.meta[dom]]
                kl = np.asarray(pn.market(dom)["known_level"], dtype=float)
                with np.errstate(invalid="ignore", divide="ignore"):
                    lg = np.log(np.where(kl > 0, kl, np.nan))
                dh = np.full_like(lg, np.nan)
                dh[1:] = lg[1:] - lg[:-1]
                dh *= np.array([DV.fx_foreign(r)[1] for r in roots], dtype=float)[None, :]
            else:                                 # synthetic and probe panels: a pair id per column, in G9 order
                r = pn.returns(dom)
                roots = [f"FX_{c}USD" for c in DV.G9] + [f"FX_USDX{k:02d}" for k in range(max(0, r.shape[1] - 9))]
                roots = roots[: r.shape[1]]
                dh = np.log1p(np.asarray(r, dtype=float))
            if name == "volbeta":
                return DV.volbeta(dh, roots)
            if hasattr(pn, "market") and hasattr(pn, "meta"):
                eqd = p.get("equity_domain", "equity")
                j = next(k for k, m in enumerate(pn.meta[eqd]) if m.root == p.get("index_root", "ES"))
                eq = np.asarray(pn.returns(eqd)[:, j], dtype=float)
                lag = max(0, int(pn.timing[eqd].feature_shift) - int(pn.timing[dom].feature_shift))
            else:                                 # synthetic and probe panels: another domain's first column
                other = next(d for d in pn.domains() if d != dom)
                eq, lag = np.asarray(pn.returns(other)[:, 0], dtype=float), 0
            return DV.fx_downbeta(dh, eq[: dh.shape[0]], lag)
        if name == "partners":                   # h10_logfx:partners (chat 02's columns.partners, BIS weights)
            return _partners(pn, dom, p)
        if name == "holiday_ret":                # returns on the calendar's holidays, else 0 (a declared calendar)
            flags = np.asarray(pn.declared(p.get("calendar", HOLIDAY_CALENDAR))["value"], dtype=float)
            r = pn.returns(dom)
            return np.where(np.nan_to_num(flags)[: r.shape[0], None] > 0, r, 0.0)
        if name == "turnover":
            v, o = self.get(dom, "volume"), self.get(dom, "oi")
            with np.errstate(invalid="ignore", divide="ignore"):
                return np.where(o > 0, v / o, np.nan)
        raise KeyError(f"unknown feature {name!r}")


HOLIDAY_CALENDAR = "calendar:holidays:UK+JP"     # chat 02's holiday_ret centres (families/columns.py)


def _fx_ccy(root: str) -> str | None:
    import re
    m = re.fullmatch(r"(?:SYN_|FX_)?(?:USD([A-Z]{3})|([A-Z]{3})USD)", root)
    return (m[1] or m[2]) if m else None


def _known(pn, name: str, T: int) -> np.ndarray | None:
    try:
        return np.asarray(pn.declared(name)["value"], dtype=float)[:T]
    except KeyError:
        return None


def _partners(pn, dom: str, p: dict) -> np.ndarray:
    """partners_k(t) = sum over rows s <= t of sum_j w_kj(s) dh_j(s) (chat 02's columns.partners, master's BIS
    weights): w_kj the BIS weight known at row s (declared eer_weight:<k>:<j>, else the flagged pre-publication
    eer_weight_first:<k>:<j>), dh_j the log change of currency j's value in dollars (the panel's fx_spot return of
    its root; DKK and HKD from their declared H.10 rates h10_per_usd:<ccy>; dh_USD = 0). A missing dh_j counts as 0
    and the weights are not renormalised. Rows before any weight is known are NaN. Column k: the panel's root k."""
    from manhattan.ops import source_catalogue as SC
    r = np.asarray(pn.returns(dom), dtype=float)
    T, A = r.shape
    roots = list(p.get("roots") or ([m.root for m in pn.meta[dom]] if hasattr(pn, "meta") else []))
    if len(roots) != A:
        raise KeyError("the partners view needs the domain's roots (panel meta or roots=...)")
    dh = {}
    for j, root in enumerate(roots):
        c = _fx_ccy(root)
        if c:
            dh[c] = np.log1p(r[:, j])
    for c, series in (("DKK", "h10_per_usd:DKK"), ("HKD", "h10_per_usd:HKD")):
        lv = _known(pn, series, T)
        if c not in dh and lv is not None:
            with np.errstate(invalid="ignore", divide="ignore"):
                lg = np.log(lv)
            d = np.full(T, np.nan)
            d[1:] = -(lg[1:] - lg[:-1])                  # value of the currency in dollars: minus d log(per USD)
            dh[c] = d
    out = np.full((T, A), np.nan)
    for k, root in enumerate(roots):
        iso = SC.EER_ISO.get(_fx_ccy(root) or "")
        if iso is None:
            continue
        contrib, any_w = np.zeros(T), np.zeros(T, bool)
        for j in (x for x in SC.V.EER_PARTNERS if x not in (iso, "US")):
            w = _known(pn, f"eer_weight:{iso}:{j}", T)
            w0 = _known(pn, f"eer_weight_first:{iso}:{j}", T)
            if w is None and w0 is None:
                continue
            ww = w if w0 is None else (w0 if w is None else np.where(np.isfinite(w), w, w0))
            ok = np.isfinite(ww)
            any_w |= ok
            d = dh.get(SC.EER_CCY[j])
            if d is not None:
                contrib += np.where(ok & np.isfinite(d), ww * np.nan_to_num(d), 0.0)
        out[:, k] = np.where(any_w, np.cumsum(np.where(any_w, contrib, 0.0)), np.nan)
    return out


def _synthetic_levels(panel, dom) -> dict:
    """Probe and synthetic panels: deterministic levels for every root a named column may ask for."""
    from . import derived as DV
    r = panel.returns(dom)
    cum = np.exp(np.cumsum(np.nan_to_num(r), axis=0)) * 100.0
    roots = sorted({x for _, rs, _ in DV.NAMED.values() for x in rs})
    return {root: cum[:, k % cum.shape[1]] for k, root in enumerate(roots)}


def assert_panel(panel) -> None:
    from .realdata import verify_panel
    verify_panel(panel)
