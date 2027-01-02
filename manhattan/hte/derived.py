"""Runner-side derived columns from vendor settlements (chat 02's 02-D13, a draft until Ethan answers it).

Licensed settlements never leave the runner (hard rule 7; 02-D9), so series built from them are computed there,
from the vendor panel, by these tested functions. Each derivation is a pure function of arrays the panel already
holds **as known at the decision** (the feature view: ``returns``, ``known_level``, ``volume``, ``open_interest``).
Row ``t`` uses rows ``<= t`` only, so a derived column inherits the panel's point-in-time guarantee (tested by
perturbation).

Each derivation is named and versioned. ``contract(name, params)`` returns what a family's data contract
records: the derivation, its parameters, its inputs and ``code_sha256``, the SHA-256 of this module's source. A
changed formula is therefore a new data identity.

    realised_vol(r, L)                 rolling standard deviation of daily returns over L rows (ddof 1), annualised
    abnormal_volume_return(r, v, L, k) the return on rows whose volume exceeds k times its trailing L-row mean
                                       (the mean excludes the row itself), else 0
    oi_growth(oi, L)                   log change of open interest over L rows
    limit_move(level, limit)           1 where |settlement change| reaches the daily price limit (points), else 0
    log_spread(a, b, wa, wb)           wa·ln a − wb·ln b (named spreads below)
    log_ratio(a, b)                    ln a − ln b

Named spreads: ``gold_silver`` (GC/SI), ``wheat_corn`` (ZW/ZC), ``pgm`` (PA/PL), ``crush`` (ZM, ZL against ZS with
the board-crush weights) and ``crack_321`` (2 RB + 1 HO − 3 CL). All are log-price combinations: unit conversions
are not needed for logs of ratios, but **the crush and crack weights in price units are a declaration**, marked
UNVERIFIED until reviewed with the instrument file.

Missing values stay NaN (never filled); a NaN input makes the output NaN on that row.
"""
from __future__ import annotations

import hashlib
import math
from pathlib import Path

import numpy as np

VERSION = "hte.derived/1"
_SRC = Path(__file__).resolve()

NAMED = {
    "gold_silver": ("log_ratio", ("GC", "SI"), {}),
    "wheat_corn": ("log_ratio", ("ZW", "ZC"), {}),
    "pgm": ("log_ratio", ("PA", "PL"), {}),
    # board crush: soybean meal (USD/short ton) x 0.022 + soybean oil (cents/lb) x 0.11 - soybeans (cents/bu)/100,
    # in USD per bushel; UNVERIFIED conversion factors (03-D2 review)
    "crush": ("linear", ("ZM", "ZL", "ZS"), {"weights": (0.022, 0.11, -0.01)}),
    # 3-2-1 crack in USD per barrel: 2 x RB (USD/gal) x 42 + HO (USD/gal) x 42 - 3 x CL (USD/bbl), divided by 3
    "crack_321": ("linear", ("RB", "HO", "CL"), {"weights": (28.0, 14.0, -1.0)}),
    # chat 02's columns.py (b4254ee): the 10-year note's same-contract return, served on every root of the domain;
    # the screen's own timing applies it at each foreign root's next close (decision after the US settlement)
    "ust_ret_since_foreign_close": ("root_return", ("ZN",), {}),
    # median dot for December of next year minus (100 - the Dec-next-year ZQ settlement of the SEP day), from the
    # SEP day's close (once that settlement is known) until the next SEP
    "sep_dots_gap": ("sep_gap", ("ZQ",), {"fixed": "ZQ_dec_next", "dot": "fed_funds_dot:next_year"}),
}
# the fixed-month column sep_dots_gap reads (vendor_panel.DomainSpec.fixed_months)
SEP_FIXED_MONTH = ("ZQ_dec_next", "ZQ", 12, 1)


def code_sha256() -> str:
    return hashlib.sha256(_SRC.read_bytes()).hexdigest()


def contract(name: str, params: dict, inputs: tuple) -> dict:
    """The block a data contract records for a derived column."""
    return {"derivation": name, "version": VERSION, "params": dict(sorted(params.items())), "inputs": list(inputs),
            "code_sha256": code_sha256(), "licence": "derived from licensed settlements: runner-side only (02-D9)"}


def _rolling(x: np.ndarray, L: int, fn) -> np.ndarray:
    out = np.full_like(x, np.nan, dtype=float)
    for t in range(L - 1, x.shape[0]):
        w = x[t - L + 1: t + 1]
        out[t] = fn(w)
    return out


def realised_vol(r: np.ndarray, L: int = 20, ann: float = 252.0) -> np.ndarray:
    if L < 2:
        raise ValueError("L >= 2")
    return _rolling(np.asarray(r, float), L, lambda w: np.std(w, axis=0, ddof=1) * math.sqrt(ann))


def abnormal_volume_return(r: np.ndarray, v: np.ndarray, L: int = 20, k: float = 2.0) -> np.ndarray:
    r, v = np.asarray(r, float), np.asarray(v, float)
    out = np.full_like(r, np.nan)
    for t in range(L, r.shape[0]):
        mean = v[t - L: t].mean(axis=0)                     # trailing, excluding row t
        hot = v[t] > k * mean
        out[t] = np.where(np.isnan(mean) | np.isnan(v[t]) | np.isnan(r[t]), np.nan, np.where(hot, r[t], 0.0))
    return out


def oi_growth(oi: np.ndarray, L: int = 20) -> np.ndarray:
    oi = np.asarray(oi, float)
    out = np.full_like(oi, np.nan)
    with np.errstate(divide="ignore", invalid="ignore"):
        out[L:] = np.where((oi[L:] > 0) & (oi[:-L] > 0), np.log(oi[L:]) - np.log(oi[:-L]), np.nan)
    return out


def limit_sign(points: np.ndarray, limit_points: np.ndarray) -> np.ndarray:
    """Chat 02's ``limit`` (B3-F186): +1 where the same-contract settlement change (points) reaches the daily price
    limit in force that row, -1 where it reaches it downward, 0 otherwise; NaN where the change or the limit is
    unknown. ``limit_points`` is ``(rows, roots)``: the limit known and in effect on each row (a dated schedule)."""
    pts, lim = np.asarray(points, float), np.asarray(limit_points, float)
    out = np.where(np.abs(pts) >= lim - 1e-9, np.sign(pts), 0.0)
    return np.where(np.isfinite(pts) & np.isfinite(lim) & (lim > 0), out, np.nan)


def limit_move(level: np.ndarray, limit_points) -> np.ndarray:
    """``limit_points``: one daily limit per column (points), or NaN where the market has no limit."""
    level = np.asarray(level, float)
    lim = np.broadcast_to(np.asarray(limit_points, float), level.shape[1:])
    out = np.full_like(level, np.nan)
    d = np.abs(level[1:] - level[:-1])
    out[1:] = np.where(np.isnan(d) | np.isnan(lim), np.nan, (d >= lim - 1e-12).astype(float))
    return out


def log_ratio(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    a, b = np.asarray(a, float), np.asarray(b, float)
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where((a > 0) & (b > 0), np.log(a) - np.log(b), np.nan)


def log_spread(a, b, wa: float = 1.0, wb: float = 1.0) -> np.ndarray:
    a, b = np.asarray(a, float), np.asarray(b, float)
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where((a > 0) & (b > 0), wa * np.log(a) - wb * np.log(b), np.nan)


def linear(cols, weights) -> np.ndarray:
    """A price-unit spread (crush, crack): Σ w_i · price_i, NaN if any input is NaN."""
    cols = [np.asarray(c, float) for c in cols]
    if len(cols) != len(weights):
        raise ValueError("one weight per input")
    return sum(w * c for w, c in zip(weights, cols))


def sep_dots_gap(dot: np.ndarray, sep_row: np.ndarray, fut_settle: np.ndarray, a: int) -> np.ndarray:
    """``dot[t]``: the latest SEP's median dot for December of next year known at row t; ``sep_row[t]``: that SEP's
    row (negative when none); ``fut_settle``: the Dec-next-year contract's settlement per session (feature view,
    known ``a`` rows later). Row t gets ``dot - (100 - fut_settle[s])`` for its SEP row s once ``s + a <= t``."""
    n = dot.shape[0]
    out = np.full(n, np.nan)
    for t in range(n):
        s = int(sep_row[t]) if np.isfinite(sep_row[t]) else -1
        if 0 <= s < fut_settle.shape[0] and s + a <= t and np.isfinite(dot[t]):
            out[t] = dot[t] - (100.0 - fut_settle[s])
    return out


G9 = ("EUR", "JPY", "GBP", "CHF", "AUD", "CAD", "NZD", "SEK", "NOK")


def fx_foreign(root: str) -> tuple[str, int]:
    """(foreign currency, sign) of a spot pair id ``FX_<BASE><QUOTE>``: +1 when the quote is USD (the level is USD
    per foreign unit), −1 when USD is the base (the level is foreign units per USD)."""
    pair = root.removeprefix("FX_")
    return (pair[3:6], -1) if pair[:3] == "USD" else (pair[:3], 1)


def volbeta(dh: np.ndarray, roots: list, window: int = 252, inno: int = 21, min_pairs: int = 200) -> np.ndarray:
    """Chat 02's volbeta (columns.py): ``dh`` is ``(rows, roots)`` of log changes signed as the return to holding
    the foreign currency, NaN when a fixing is missing.

    - ``v(t)``: the mean of ``|dh_k(t)|`` over the G9, NaN unless all nine are present;
    - ``u(t) = v(t) − mean(v(t−21) .. v(t−1))``, NaN unless all 21 are present;
    - ``volbeta_k(t) = cov(dh_k, u) / var(u)`` over rows ``t−251 .. t`` where both are present, NaN if fewer than
      200 pairs."""
    dh = np.asarray(dh, dtype=float)
    n, A = dh.shape
    cols = {fx_foreign(r)[0]: j for j, r in enumerate(roots)}
    missing = [c for c in G9 if c not in cols]
    out = np.full((n, A), np.nan)
    if missing:
        return out
    g = np.abs(dh[:, [cols[c] for c in G9]])
    v = np.where(np.isfinite(g).all(axis=1), g.mean(axis=1), np.nan)
    u = np.full(n, np.nan)
    for t in range(inno, n):
        w = v[t - inno: t]
        if np.isfinite(w).all() and np.isfinite(v[t]):
            u[t] = v[t] - w.mean()
    for t in range(window - 1, n):
        uu = u[t - window + 1: t + 1]
        for j in range(A):
            x = dh[t - window + 1: t + 1, j]
            ok = np.isfinite(x) & np.isfinite(uu)
            if ok.sum() >= min_pairs:
                xu, uo = x[ok], uu[ok]
                var = float(((uo - uo.mean()) ** 2).mean())
                if var > 0:
                    out[t, j] = float(((xu - xu.mean()) * (uo - uo.mean())).mean()) / var
    return out


def fx_downbeta(dh: np.ndarray, eq: np.ndarray, lag: int = 0, L: int = 252) -> np.ndarray:
    """``downbeta`` of fx_risk_betas: ``downside_beta`` of each pair's signed log change on the equity index return
    (ES), using rows where the index fell, over the trailing ``L`` rows. ``lag`` delays the index series by that many
    rows when its values become known later than the fx domain's (feature shifts differ), so no row uses an index
    return before the fx decision could know it."""
    eq = np.asarray(eq, dtype=float).reshape(-1)
    if lag > 0:
        eq = np.concatenate([np.full(lag, np.nan), eq[:-lag]])
    return downside_beta(np.asarray(dh, dtype=float), eq, L)


def named(name: str, levels: dict, returns: dict | None = None) -> tuple[np.ndarray, dict]:
    """A named spread from ``levels`` (root -> known-level column) and its contract block. ``root_return``
    columns read ``returns`` (root -> feature-view same-contract return column)."""
    kind, roots, params = NAMED[name]
    if kind == "root_return":
        if returns is None:
            raise ValueError(f"{name}: needs the roots' returns")
        return np.asarray(returns[roots[0]], dtype=float), contract(name, {"kind": kind, **params}, roots)
    if kind == "sep_gap":
        raise ValueError(f"{name}: computed by the feature cache (declared dots and a fixed-month column)")
    cols = [levels[r] for r in roots]
    x = log_ratio(*cols) if kind == "log_ratio" else linear(cols, params["weights"])
    return x, contract(name, {"kind": kind, **params}, roots)


def panel_column(panel, domain: str, j: int, what: str) -> np.ndarray:
    """One feature-view column of a vendor panel: returns, known_level, volume or open_interest."""
    if what == "returns":
        return panel.returns(domain)[:, j]
    return panel.market(domain)[what][:, j]


# -- batch 4 derivations (02-D13 draft continued) ----------------------------------------------------------------------

def rolling_skew(r: np.ndarray, L: int) -> np.ndarray:
    """Sample skewness (bias-uncorrected, population moments) over the trailing L rows, including row t."""
    def sk(w):
        m = w.mean(axis=0)
        d = w - m
        s2 = (d * d).mean(axis=0)
        with np.errstate(invalid="ignore", divide="ignore"):
            return np.where(s2 > 0, (d ** 3).mean(axis=0) / s2 ** 1.5, np.nan)
    return _rolling(np.asarray(r, float), L, sk)


def amihud(r: np.ndarray, dollar_volume: np.ndarray, L: int = 21) -> np.ndarray:
    """Mean of |r| / dollar volume over the trailing L rows (Amihud 2002), times 1e6. Rows with no volume skip."""
    r, dv = np.asarray(r, float), np.asarray(dollar_volume, float)
    with np.errstate(invalid="ignore", divide="ignore"):
        x = np.where(dv > 0, np.abs(r) / dv, np.nan) * 1e6
    return _rolling(x, L, lambda w: np.nanmean(w, axis=0) if np.isfinite(w).any() else np.full(w.shape[1], np.nan))


def low_volume_return(r: np.ndarray, v: np.ndarray, L: int = 20, k: float = 0.5) -> np.ndarray:
    """The return on rows whose volume is below k times its trailing L-row mean (excluding the row), else 0."""
    r, v = np.asarray(r, float), np.asarray(v, float)
    out = np.full_like(r, np.nan)
    for t in range(L, r.shape[0]):
        mean = v[t - L: t].mean(axis=0)
        cold = v[t] < k * mean
        out[t] = np.where(np.isnan(mean) | np.isnan(v[t]) | np.isnan(r[t]), np.nan, np.where(cold, r[t], 0.0))
    return out


def log_level(x: np.ndarray) -> np.ndarray:
    x = np.asarray(x, float)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(x > 0, np.log(x), np.nan)


def cum_log_return(r: np.ndarray) -> np.ndarray:
    """Cumulative same-contract log return: the point-in-time back-adjusted log price (03-D18). NaN returns count 0."""
    r = np.asarray(r, float)
    return np.cumsum(np.log1p(np.nan_to_num(np.clip(r, -0.99, None))), axis=0)


def w52(cum: np.ndarray, L: int = 252) -> np.ndarray:
    """Log distance of the (PIT back-adjusted) price below its trailing 52-week high, <= 0."""
    return np.asarray(cum, float) - _rolling(np.asarray(cum, float), L, lambda w: w.max(axis=0))


def cgo(cum: np.ndarray, turnover: np.ndarray, L: int = 252) -> np.ndarray:
    """Capital-gains overhang (Grinblatt-Han 2005 with futures turnover = volume / open interest): (P - RP) / P, RP
    the turnover-weighted reference price over the trailing L rows, P = exp(cum). Turnover capped at 1."""
    cum, tv = np.asarray(cum, float), np.clip(np.asarray(turnover, float), 0.0, 1.0)
    P = np.exp(cum)
    out = np.full_like(P, np.nan)
    for t in range(L, P.shape[0]):
        w = np.zeros(P.shape[1])
        rp = np.zeros(P.shape[1])
        surv = np.ones(P.shape[1])
        for n in range(1, L + 1):           # RP_t = sum_n V_{t-n} prod_{k<n} (1 - V_{t-k}) P_{t-n} / normaliser
            v = np.nan_to_num(tv[t - n])
            wt = v * surv
            rp += wt * P[t - n]
            w += wt
            surv *= (1.0 - v)
        with np.errstate(invalid="ignore", divide="ignore"):
            ref = np.where(w > 0, rp / w, np.nan)
            out[t] = (P[t] - ref) / P[t]
    return out


def rolling_beta(y: np.ndarray, x: np.ndarray, L: int = 252) -> np.ndarray:
    """OLS beta of y on x over the trailing L rows (columns of y against one x), NaN rows dropped pairwise."""
    y, x = np.asarray(y, float), np.asarray(x, float).reshape(-1)
    out = np.full_like(y, np.nan)
    for t in range(L - 1, y.shape[0]):
        xs = x[t - L + 1: t + 1]
        for j in range(y.shape[1]):
            ys = y[t - L + 1: t + 1, j]
            ok = np.isfinite(xs) & np.isfinite(ys)
            if ok.sum() >= max(10, L // 4):
                xv = xs[ok] - xs[ok].mean()
                d = (xv * xv).sum()
                out[t, j] = (xv * (ys[ok] - ys[ok].mean())).sum() / d if d > 0 else np.nan
    return out


def downside_beta(y: np.ndarray, x: np.ndarray, L: int = 252) -> np.ndarray:
    """Beta of y on x using only rows on which x < 0 (Ang, Chen and Xing 2006), trailing L rows."""
    x = np.asarray(x, float).reshape(-1)
    return rolling_beta(y, np.where(x < 0, x, np.nan), L)


def basket_beta(r: np.ndarray, L: int = 252) -> np.ndarray:
    """``beta252`` (B5-F243; chat 02's ``families/columns.py``): the OLS slope of each column's return on the
    equal-weight basket m(t) of all columns over rows t-L+1 .. t. m(t) is NaN unless every column has a return, and
    a beta is NaN if any row of its window is missing."""
    r = np.asarray(r, float)
    m = np.where(np.isfinite(r).all(axis=1), r.mean(axis=1, where=np.isfinite(r)) if r.size else np.nan, np.nan)
    out = np.full_like(r, np.nan)
    for t in range(L - 1, r.shape[0]):
        xs = m[t - L + 1: t + 1]
        if not np.isfinite(xs).all():
            continue
        xv = xs - xs.mean()
        d = (xv * xv).sum()
        if d <= 0:
            continue
        ys = r[t - L + 1: t + 1]
        ok = np.isfinite(ys).all(axis=0)
        out[t, ok] = (xv[:, None] * (ys[:, ok] - ys[:, ok].mean(axis=0))).sum(axis=0) / d
    return out


def mean_turnover(volume: np.ndarray, oi: np.ndarray, L: int = 63) -> np.ndarray:
    """``turnover63`` (B5-F245): the trailing mean of volume / open interest over L rows (NaN where open interest is
    not positive). Both arrays are the panel's feature views, so each row uses only what is known."""
    v, o = np.asarray(volume, float), np.asarray(oi, float)
    with np.errstate(invalid="ignore", divide="ignore"):
        tv = np.where(o > 0, v / o, np.nan)
    def mean(w):
        n = np.isfinite(w).sum(axis=0)
        with np.errstate(invalid="ignore", divide="ignore"):
            return np.where(n > 0, np.nansum(w, axis=0) / np.maximum(n, 1), np.nan)
    return _rolling(tv, L, mean)


def streak(r: np.ndarray) -> np.ndarray:
    """``streak`` (B5-F247): the signed length of the current run of same-sign returns (+3 after three up days,
    -2 after two down days); a zero or missing return ends a run (0)."""
    r = np.asarray(r, float)
    out = np.zeros_like(r)
    for t in range(r.shape[0]):
        s = np.sign(np.nan_to_num(r[t], nan=0.0))
        prev = out[t - 1] if t else np.zeros_like(s)
        out[t] = np.where(s == 0, 0.0, np.where(np.sign(prev) == s, prev + s, s))
    return out


def cover_ret(r: np.ndarray, oi: np.ndarray, rolled: np.ndarray | None = None) -> np.ndarray:
    """``cover_ret`` (B5-F246; chat 02's ``families/columns.py``, L = 1): a daily column,
    cover_ret(t) = r(t) if OI(t) < OI(t-1), else 0; NaN if OI(t) or OI(t-1) is missing (never 0).

    ``r`` and ``oi`` are the panel's feature views of the same session (the domain's feature shift covers both the
    settlement and the open interest, the vendor's open interest arriving a day late). The panel serves the held
    contract's open interest, not the root's aggregate, so ``rolled`` (the panel's ``rolls``: the held contract
    changes at row t's close) makes the row after a roll NaN: a roll is not a fall. The look-back of B5-F246 is
    the series transform's mean, not this column's."""
    r, o = np.asarray(r, float), np.asarray(oi, float)
    out = np.full_like(r, np.nan)
    prev, cur = o[:-1], o[1:]
    ok = np.isfinite(prev) & np.isfinite(cur)
    if rolled is not None:
        ok &= ~np.asarray(rolled, bool)[:-1]                     # held contract changed between t-1 and t
    out[1:] = np.where(ok, np.where(cur < prev, r[1:], 0.0), np.nan)
    return out


def holiday_ret(r: np.ndarray, dates, is_holiday) -> np.ndarray:
    """``holiday_ret`` (chat 02's ``families/columns.py``): the row's return if its date is a public holiday of
    any listed centre (UK and Japan: ``ops.rule_calendars.ListedDays`` through ``ops_holidays``), else 0.
    ``is_holiday``: date -> bool. Holiday lists are published in advance, so the column is known at each row."""
    r = np.asarray(r, float)
    h = np.array([bool(is_holiday(np.datetime64(d, "D").astype(object))) for d in np.asarray(dates)])
    return np.where(h.reshape((-1,) + (1,) * (r.ndim - 1)), r, 0.0)


def rolling_corr(a: np.ndarray, b: np.ndarray, L: int = 63) -> np.ndarray:
    a, b = np.asarray(a, float).reshape(-1), np.asarray(b, float).reshape(-1)
    out = np.full(a.shape[0], np.nan)
    for t in range(L - 1, a.shape[0]):
        x, y = a[t - L + 1: t + 1], b[t - L + 1: t + 1]
        ok = np.isfinite(x) & np.isfinite(y)
        if ok.sum() >= L // 2 and x[ok].std() > 0 and y[ok].std() > 0:
            out[t] = np.corrcoef(x[ok], y[ok])[0, 1]
    return out


def period_to_date(r: np.ndarray, dates: np.ndarray, period: str = "M") -> np.ndarray:
    """Cumulative log return since the last close of the previous month (M) or quarter (Q), through row t."""
    r = np.asarray(r, float).reshape(r.shape[0], -1)
    key = np.asarray(dates).astype("datetime64[M]").astype(int)
    if period == "Q":
        key = key // 3
    lr = np.log1p(np.nan_to_num(np.clip(r, -0.99, None)))
    out = np.empty_like(lr)
    acc = np.zeros(lr.shape[1])
    for t in range(lr.shape[0]):
        if t == 0 or key[t] != key[t - 1]:
            acc = np.zeros(lr.shape[1])
        acc = acc + lr[t]
        out[t] = acc
    return out


# -- the column names chat 02's families use (``norgate_logpx:<column>``, ``h10_logfx:<column>``) ----------------------

COLUMN_RULES = (
    # pattern, derivation, status
    ("<ROOT>", "cum_log_return of the root (PIT back-adjusted log price, 03-D18)", "built"),
    ("volbeta", "fx domain: beta of each pair's log change to the innovation in mean |dh| over the G9 (chat 02)",
     "built"),
    ("ust_ret_since_foreign_close", "ZN's same-contract feature-view return, on every root of the domain", "built"),
    ("sep_dots_gap", "SEP median dot (Dec next year) - (100 - Dec-next-year ZQ settlement of the SEP day)",
     "built (needs ZQ re-exported and fed_sep captured)"),
    ("<A>_minus_<B>", "log spread of the two roots' PIT log prices", "built"),
    ("rvol<L>", "realised_vol over L rows", "built"),
    ("skew<L>", "rolling_skew over L rows", "built"),
    ("amihud", "amihud over 21 rows (dollar volume = volume x level x multiplier)", "built"),
    ("abvol_ret", "abnormal_volume_return (L 20, k 2)", "built"),
    ("lowvol_ret", "low_volume_return (L 20, k 0.5)", "built"),
    ("logoi", "log open interest", "built"),
    ("w52", "w52 over 252 rows", "built"),
    ("cgo", "cgo over 252 rows, turnover = volume / open interest", "built"),
    ("limit", "limit_sign: +1/-1 where the same-contract settlement change reaches the limit in force (event "
              "cme_price_limits: limit_points per root, dated), else 0", "built (the 2010-2019 schedule is to "
                                                                          "collect)"),
    ("inflbeta", "rolling_beta (252) of returns on daily changes of the declared breakeven_10y (T10YIE)",
                 "built (input public)"),
    ("corr<L>_<A>_<B>", "rolling_corr over L rows of the two roots' returns", "built"),
    ("<A>_vs_<B>_mtd / _qtd", "period_to_date difference of the two roots (or baskets)", "built for roots; "
                                                                                       "'world' and 'cmdty' baskets "
                                                                                       "need a definition (chat 02)"),
    ("downbeta (fx_risk_betas)", "downside_beta (252) of H.10 returns on ES returns", "built (runner-side: ES)"),
    ("beta252 (B5-F243)", "basket_beta: 252-row OLS slope on the equal-weight basket; NaN unless every root has a "
                          "return and the window is complete", "built (chat 02's columns.py)"),
    ("downbeta (B5-F244)", "downside_beta (252) of root returns on ES returns", "built (runner-side: ES from the "
                                                                                 "December additions, 03-D23)"),
    ("turnover63 (B5-F245)", "mean_turnover: trailing 63-row mean of volume / open interest", "built"),
    ("streak (B5-F247)", "streak: signed run length of same-sign returns", "built"),
    ("cover_ret (B5-F246)", "cover_ret: r(t) if OI(t) < OI(t-1), else 0; NaN on missing OI and on the row after a "
                            "roll of the held contract", "built (chat 02 confirmed, families/columns.py)"),
    ("volbeta (fx_risk_betas)", "rolling_beta of H.10 returns on innovations in global FX volatility",
     "needs chat 02's definition of the innovation series"),
    ("holiday_ret (h10_logfx)", "holiday_ret: the fx return on UK or Japanese public holidays, else 0",
     "built (holiday lists: rule_calendars.ListedDays)"),
    ("ZQ2, oilshare, cattle_feeding_margin, CC_minus_LCC_usd, partners, holiday_ret, usd_broad", "named "
     "constructions", "need definitions (second-month level, weights, partner weights, holiday rule); usd_broad is "
                      "DTWEXBGS (H.10)"),
)


def resolve(column: str, *, ret: dict, level: dict, volume: dict | None = None, oi: dict | None = None,
            multiplier: dict | None = None, dates=None, limits: dict | None = None, x: dict | None = None):
    """``norgate_logpx:<column>`` for one root or pair, from per-root feature-view arrays (1-D, one per root).
    Returns (array, contract). ``x``: external public series (e.g. {"T10YIE_change": array}). Unknown names raise."""
    import re
    roots = set(ret)
    if column in roots:
        return cum_log_return(ret[column][:, None])[:, 0], contract("cum_log_return", {}, (column,))
    m = re.fullmatch(r"([A-Z0-9]+)_minus_([A-Z0-9]+)", column)
    if m and m.group(1) in roots and m.group(2) in roots:
        a, b = (cum_log_return(ret[k][:, None])[:, 0] for k in m.groups())
        return a - b, contract("log_spread_pit", {}, m.groups())
    m = re.fullmatch(r"corr(\d+)_([A-Z0-9]+)_([A-Z0-9]+)", column)
    if m:
        L = int(m.group(1))
        return rolling_corr(ret[m.group(2)], ret[m.group(3)], L), contract("rolling_corr", {"L": L}, m.groups()[1:])
    m = re.fullmatch(r"([A-Z0-9]+)_vs_([A-Z0-9]+)_(mtd|qtd)", column)
    if m and m.group(1) in roots and m.group(2) in roots:
        p = "M" if m.group(3) == "mtd" else "Q"
        a, b = (period_to_date(ret[k][:, None], dates, p)[:, 0] for k in m.group(1, 2))
        return a - b, contract("period_to_date_diff", {"period": p}, m.group(1, 2))
    raise KeyError(f"no derivation for column {column!r} (COLUMN_RULES lists what exists)")
