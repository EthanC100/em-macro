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
}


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


def named(name: str, levels: dict) -> tuple[np.ndarray, dict]:
    """A named spread from ``levels`` (root -> known-level column) and its contract block."""
    kind, roots, params = NAMED[name]
    cols = [levels[r] for r in roots]
    x = log_ratio(*cols) if kind == "log_ratio" else linear(cols, params["weights"])
    return x, contract(name, {"kind": kind, **params}, roots)


def panel_column(panel, domain: str, j: int, what: str) -> np.ndarray:
    """One feature-view column of a vendor panel: returns, known_level, volume or open_interest."""
    if what == "returns":
        return panel.returns(domain)[:, j]
    return panel.market(domain)[what][:, j]
