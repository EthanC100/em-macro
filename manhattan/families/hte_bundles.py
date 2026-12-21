"""Chat 02's families as HTE bundles: the ``--bundles`` input of the real-data screen (03-D17).

    from manhattan.families import hte_bundles as HB
    bundles, manifest = HB.convert(HB.LATEST, layout, root_map, density="dense")

**What it converts.** The engine's panel (``manhattan.hte``; chat 03's vendor panel on PR #124) holds futures in
three domains (``rates``, ``commodity``, ``fx``) and serves each root's daily same-contract returns. The families it
can serve today are those whose signal is a function of those returns or of the calendar alone:

    scheduled_window with a rule anchor          -> template fam_window   (positions from the calendar only)
    series_ts, change of one futures driver      -> template fam_lead     (driver: norgate_cumret:<root>)
    spread_ts, z-score of a two-leg log spread   -> template fam_spread   (driver: norgate_cumret:<A>_minus_<B>)

The drivers are the panel's cumulative same-contract log returns (feature view), the point-in-time series of 03-D18.
Every other hypothesis is listed in the manifest with the reason it cannot run yet: a declared non-price series, H.10
spot, a record calendar, a spread instrument, a holiday calendar, or an instrument with no root. None is dropped
silently.

**Templates.** They are registered in ``manhattan.hte.templates.TEMPLATES`` when this module is imported (any
process that evaluates these bundles must import it). They are *not* in ``manhattan.ops.compiler`` or its ``KINDS``
(02-D7). Each must pass HTE's PIT probe at registration, like every template.

**Identity.** HTE's own records (``HF/HH/HS``) are built from the catalogue specs: the HTE family's name carries the
catalogue key and its ``AF-`` id, and the manifest maps every HTE spec hash to the catalogue's ``AH-`` id. Variants
are the catalogue grid points; HTE's bindings (cost multiplier ``c1``/``c2`` x sizing ``equal``/``unit_risk``) are the
compute-only bindings of 02-D2 for this engine. Alternate universes become separate specs of the same hypothesis.

**Approximations, stated.** ``max_age_days`` is dropped: a daily price panel is never stale. Look-backs above
HTE's warm-up limit are dropped from a grid (counted in the manifest). Windows use the panel's weekday calendar, so a
rule anchor on an exchange holiday falls on the session before it; ``holiday_eve`` cannot be computed there and is
not converted (02-D12). A window's held rows are its decision rows; the engine's execution offset (one session on a
synthetic panel, ``a + lag - 1 + e`` on a vendor panel) then applies, as for every template.

Synthetic data only in this repository. Nothing here registers, freezes or runs anything by itself.
"""
from __future__ import annotations

import bisect
import json
import math
from datetime import date, timedelta
from pathlib import Path

import numpy as np

from manhattan import spec as S
from manhattan.hte import data as D
from manhattan.hte import ids as HID
from manhattan.hte import registry as R
from manhattan.hte import templates as TP

from . import catalogue as C
from . import kinds as K

LATEST = C.HERE / "batch_05.yaml"
HTE_DOMAIN = {"dm_rates_daily": "rates", "commodities_daily": "commodity", "gold_daily": "commodity",
              "fx_daily": "fx"}
MASK_MAX = 2 ** 31 - 1
DRIVER = "norgate_cumret:"
WINDOW_ANCHORS = tuple(sorted(a for a in K.ANCHORS if a != "holiday_eve"))
COST_MODELS, SIZINGS = ("c1", "c2"), ("equal", "unit_risk")

# Rehearsal mapping: catalogue labels onto chat 03's fixture roots (manhattan.marketdata.fixture_panels:
# production_roots(), 12 commodity, 8 rates, 10 fx roots in this order), which also match the sizes of HTE's own
# synthetic panel. A real run needs the reviewed map of 03-D2 (labels onto Norgate roots).
REHEARSAL_LAYOUT = {"commodity": tuple(f"XC{i:02d}" for i in range(12)),
                    "rates": tuple(f"XR{i:02d}" for i in range(8)),
                    "fx": tuple(f"XF{i:02d}" for i in range(10))}
REHEARSAL_ROOT_MAP = {
    **dict(zip(("TU", "FV", "TY", "US", "RX", "G", "JB", "CGB"), REHEARSAL_LAYOUT["rates"])),
    **dict(zip(("CL", "CO", "HO", "RB", "NG", "ZC", "ZW", "ZS", "HG", "GC", "SI", "KC"), REHEARSAL_LAYOUT["commodity"])),
    **dict(zip(("EUR", "JPY", "GBP", "CHF", "AUD", "CAD", "NZD", "MXN", "BRL", "ZAR"), REHEARSAL_LAYOUT["fx"])),
}
# DRAFT for chat 03 (03-D2): catalogue label -> Norgate root symbol. UNVERIFIED; FX labels map to CME FX futures,
# quoted in USD per unit of the currency, which is the catalogue's sign convention.
DRAFT_NORGATE_ROOTS = {
    "TU": "ZT", "FV": "ZF", "TY": "ZN", "US": "ZB", "RX": "FGBL", "DU": "FGBS", "G": "FLG", "JB": "JGB", "XM": "YM",
    "CGB": "CGB", "BTP": "FBTP", "CL": "CL", "CO": "BRN", "HO": "HO", "RB": "RB", "NG": "NG", "ZC": "ZC", "ZW": "ZW",
    "KE": "KE", "ZS": "ZS", "ZM": "ZM", "ZL": "ZL", "ZO": "ZO", "KC": "KC", "SB": "SB", "CC": "CC", "CT": "CT",
    "OJ": "OJ", "LE": "LE", "GF": "GF", "HE": "HE", "DC": "DC", "LBS": "LBS", "HG": "HG", "GC": "GC", "SI": "SI",
    "PL": "PL", "PA": "PA", "ES": "ES", "ZQ2": "ZQ", "EUR": "6E", "JPY": "6J", "GBP": "6B", "CHF": "6S", "AUD": "6A",
    "CAD": "6C", "NZD": "6N", "MXN": "6M", "BRL": "6L", "ZAR": "6Z",
}


class ConvertError(ValueError):
    pass


# ---------------------------------------------------------------- a rule calendar on the panel's dates

class PanelCalendar:
    """``manhattan.ops.timing.Calendar``'s session interface on the panel's own dates (rule anchors only). Dates past
    either end continue on weekdays, so an anchor near the panel's edge never loops."""

    def __init__(self, dates):
        self.days = [np.datetime64(d, "D").astype(object) for d in np.asarray(dates)]
        self._set = set(self.days)

    def is_session(self, d: date) -> bool:
        if self.days and self.days[0] <= d <= self.days[-1]:
            return d in self._set
        return d.weekday() < 5

    def next_session(self, d: date) -> date:
        d += timedelta(days=1)
        while not self.is_session(d):
            d += timedelta(days=1)
        return d

    def prev_session(self, d: date) -> date:
        d -= timedelta(days=1)
        while not self.is_session(d):
            d -= timedelta(days=1)
        return d

    def advance(self, d: date, n: int) -> date:
        for _ in range(n):
            d = self.next_session(d)
        return d

    def holidays(self, year: int) -> frozenset:
        raise ConvertError("the panel's weekday calendar has no holidays: holiday anchors need 02-D12's calendars")


# ---------------------------------------------------------------- templates (the "+" direction; HTE applies the sign)

def _cols(mask: int, A: int) -> np.ndarray:
    return np.array([(int(mask) >> j) & 1 for j in range(A)], dtype=bool)


def _window(cache, dom, p):
    cum = cache.get(dom, "cum")
    T, A = cum.shape
    days = [np.datetime64(x, "D").astype(object) for x in np.asarray(cache.panel.dates)[:T]]
    cal = PanelCalendar(days)
    at = {d: i for i, d in enumerate(days)}
    rows = np.zeros(T)
    ent, ex, rev = p["entry_sessions"], p["exit_offset"], p["reversal_sessions"]
    for a in K.anchors(p["anchor"], cal, days[0], days[-1]):
        i = at.get(a)
        if i is None:
            continue
        lo, hi = max(i - ent, 0), min(i + ex, T - 1)
        if lo <= hi:
            rows[lo:hi + 1] = 1.0
        for j in range(i + ex + 1, min(i + ex + rev, T - 1) + 1):
            if rows[j] == 0.0:
                rows[j] = -1.0
    out = np.zeros((T, A))
    out[:, _cols(p["assets"], A)] = rows[:, None]
    return out


def _lead(cache, dom, p):
    cum = cache.get(dom, "cum")
    T, A = cum.shape
    drv = cache.get(p["driver_domain"], "cum")
    x = drv[:, int(p["driver"]) % drv.shape[1]]
    L = int(p["lookback"])
    ch = np.full(T, np.nan)
    ch[L:] = x[L:] - x[:-L]
    with np.errstate(invalid="ignore"):
        s = np.where(np.abs(ch) > float(p["threshold"]), np.sign(ch), 0.0)
    s = np.nan_to_num(s, nan=0.0)
    out = np.zeros((T, A))
    out[:, _cols(p["assets"], A)] = s[:, None]
    return out


def _spread(cache, dom, p):
    cum = cache.get(dom, "cum")
    T, A = cum.shape
    ia, ib = int(p["a"]) % A, int(p["b"]) % A
    out = np.zeros((T, A))
    wa, wb = float(p["wa"]), float(p["wb"])
    if ia == ib or (wa == 0.0 and wb == 0.0):
        return out
    y = cum[:, ia] - cum[:, ib]
    L = int(p["lookback"])
    z = np.full(T, np.nan)
    c1 = np.concatenate([[0.0], np.cumsum(np.nan_to_num(y))])
    c2 = np.concatenate([[0.0], np.cumsum(np.nan_to_num(y) ** 2)])
    ok = np.concatenate([[0], np.cumsum(~np.isnan(y))])
    t = np.arange(L - 1, T)
    n = ok[t + 1] - ok[t + 1 - L]
    m = (c1[t + 1] - c1[t + 1 - L]) / L
    var = np.maximum((c2[t + 1] - c2[t + 1 - L]) / L - m * m, 0.0) * L / max(L - 1, 1)
    with np.errstate(invalid="ignore", divide="ignore"):
        zz = (y[t] - m) / np.sqrt(var)
    zz[(n < L) | ~np.isfinite(zz)] = np.nan
    z[t] = zz
    with np.errstate(invalid="ignore"):
        d = np.nan_to_num(np.where(np.abs(z) > float(p["threshold"]), np.sign(z), 0.0), nan=0.0)
    g = abs(wa) + abs(wb)
    out[:, ia] = d * wa / g
    out[:, ib] += d * wb / g
    return out


_LB = TP.MAX_LOOKBACK - 1
TEMPLATES = {
    "fam_window": TP.Template(
        "fam_window", 1, {"name": "chat-02 calendar window", "mechanism": "a family's dated window (catalogue)",
                          "sign": "+", "density": "sparse"},
        {"anchor": ("choice", WINDOW_ANCHORS), "entry_sessions": ("int", 0, 60), "exit_offset": ("int", 0, 60),
         "reversal_sessions": ("int", 0, 60), "assets": ("int", 1, MASK_MAX)},
        lambda p: 1, _window, lambda p: [("cum", {})]),
    "fam_lead": TP.Template(
        "fam_lead", 1, {"name": "chat-02 cross-asset lead", "mechanism": "a family's driver change (catalogue)",
                        "sign": "+", "density": "dense"},
        {"driver_domain": ("choice", D.DOMAINS), "driver": ("int", 0, 63), "lookback": ("int", 1, _LB),
         "threshold": ("float", 0.0, 1.0), "assets": ("int", 1, MASK_MAX)},
        lambda p: p["lookback"] + 1, _lead, lambda p: [("cum", {})]),
    "fam_spread": TP.Template(
        "fam_spread", 1, {"name": "chat-02 log-spread reversion", "mechanism": "a family's two-leg spread (catalogue)",
                          "sign": "+", "density": "dense"},
        {"a": ("int", 0, 63), "b": ("int", 0, 63), "wa": ("float", -20.0, 20.0), "wb": ("float", -20.0, 20.0),
         "lookback": ("int", 3, _LB), "threshold": ("float", 0.0, 5.0)},
        lambda p: p["lookback"] + 1, _spread, lambda p: [("cum", {})]),
}
for _t in TEMPLATES.values():
    TP.register(_t)


# ---------------------------------------------------------------- the converter

def _root_position(layout: dict, root_map: dict, label: str):
    root = root_map.get(label)
    if root is None:
        return None
    for dom, roots in layout.items():
        if root in roots:
            return dom, roots.index(root)
    return None


def _mask(layout, root_map, instruments, dom):
    m = 0
    for ins in instruments:
        hit = _root_position(layout, root_map, ins)
        if hit is None:
            return None, f"instrument {ins} has no root in the panel"
        if hit[0] != dom:
            return None, f"instrument {ins} is in panel domain {hit[0]}, not {dom}"
        m |= 1 << hit[1]
    return m, None


def _grid_and_template(h: dict, dom: str, layout: dict, root_map: dict, unis: dict, uni: str):
    """(template, grid) for one hypothesis and universe, or (None, reason)."""
    sig, grid = h["signal"], h["grid"]
    mask, why = _mask(layout, root_map, unis[uni]["instruments"], dom)
    if why:
        return None, why
    kind = sig["kind"]
    if kind == "scheduled_window":
        a = sig.get("anchor", "")
        if a not in WINDOW_ANCHORS:
            return None, f"anchor {a} needs a record calendar or holidays (chat 03 / 02-D12)"
        return "fam_window", {"anchor": [a], "assets": [mask], "entry_sessions": grid["entry_sessions"],
                              "exit_offset": grid["exit_offset"], "reversal_sessions": grid["reversal_sessions"]}
    if kind == "series_ts":
        drivers = set(sig["series"].values())
        if sig.get("transform") != "change" or len(drivers) != 1 or not next(iter(drivers)).startswith(DRIVER):
            return None, "series_ts on a declared series other than one futures driver (needs capture: chat 03)"
        lab = next(iter(drivers))[len(DRIVER):]
        hit = _root_position(layout, root_map, lab)
        if hit is None:
            return None, f"driver {lab} is not a panel root (derived column or unmapped)"
        lbs = [v for v in grid["lookback"] if 1 <= v <= _LB]
        if not lbs:
            return None, "every look-back exceeds the warm-up limit"
        return "fam_lead", {"driver_domain": [hit[0]], "driver": [hit[1]], "lookback": lbs,
                            "threshold": [float(x) for x in grid["threshold"]], "assets": [mask]}
    if kind == "spread_ts":
        drv = sig.get("driver", "")
        if sig.get("transform") != "zscore" or not drv.startswith(DRIVER) or "_minus_" not in drv:
            return None, "spread_ts on a declared series (needs capture: chat 03)"
        x, y = drv[len(DRIVER):].split("_minus_", 1)
        legs = sig["legs"]
        if set(legs) != {x, y}:
            return None, "spread legs are not the driver's two roots (three-leg or converted spreads)"
        hx, hy = _root_position(layout, root_map, x), _root_position(layout, root_map, y)
        if hx is None or hy is None or hx[0] != dom or hy[0] != dom:
            return None, "a spread leg has no root in the hypothesis's panel domain"
        lbs = [v for v in grid["lookback"] if 3 <= v <= _LB]
        if not lbs:
            return None, "every look-back exceeds the warm-up limit"
        return "fam_spread", {"a": [hx[1]], "b": [hy[1]], "wa": [float(legs[x])], "wb": [float(legs[y])],
                              "lookback": lbs, "threshold": [float(v) for v in grid["threshold"]]}
    return None, f"signal kind {kind} has no HTE template yet"


def convert(path: Path = LATEST, layout: dict = REHEARSAL_LAYOUT, root_map: dict = REHEARSAL_ROOT_MAP, *,
            density: str = "dense", keys=None, include_inherited: bool = True) -> tuple[list, dict]:
    """(HTE bundles, manifest) for every hypothesis of the catalogue (and the batches it inherits) that the panel
    can serve. ``keys`` limits the families converted. The manifest lists every hypothesis, converted or not."""
    from . import census as N
    doc = C.load(path)
    doc = N.merged(doc) if include_inherited else doc
    doc = C.with_density(doc, density)
    unis = doc["universes"]
    bundles, rows = [], []
    for f in doc["families"]:
        if keys is not None and f["key"] not in keys:
            continue
        fam_spec = C.family_spec(f, f.get("_batch", doc["batch"]), doc.get("_parents"))
        af = S.spec_id(fam_spec)
        density_label = "sparse" if all(h["signal"]["kind"] == "scheduled_window" for h in f["hypotheses"]) else "dense"
        hfam = R.family(f"{f['key']} {af} {f['title']}", f["mechanism"].strip(), f["sign"], density_label)
        for h in f["hypotheses"]:
            ah = S.spec_id(C.hypothesis_spec(fam_spec, h, doc))
            dom = HTE_DOMAIN.get(h["domain"])
            if dom is None:
                rows.append({"key": f["key"], "family": af, "hypothesis": ah, "universe": h["universe"],
                             "hte_domain": None, "converted": False,
                             "reason": f"domain {h['domain']} has no HTE panel domain (no EM swap source, 03-D9)"})
                continue
            for uni in [h["universe"], *(h.get("alt_universes") or [])]:
                tname, grid = _grid_and_template(h, dom, layout, root_map, unis, uni)
                row = {"key": f["key"], "family": af, "hypothesis": ah, "universe": uni, "hte_domain": dom}
                if tname is None:
                    rows.append({**row, "converted": False, "reason": grid})
                    continue
                hhyp = R.hypothesis(hfam, dom)
                spec = R.strategy_spec(hhyp, tname, grid, cost_models=COST_MODELS, sizings=SIZINGS)
                b = R.Bundle(hfam, hhyp, spec)
                probs = R.validate_bundle(b)
                if probs:
                    raise ConvertError(f"{f['key']} {uni}: {probs}")
                bundles.append(b)
                rows.append({**row, "converted": True, "template": tname, "hte_spec": HID.full_hash(spec),
                             "candidates": R.grid_size(spec)})
    reasons = {}
    for r in rows:
        if not r["converted"]:
            reasons[r["reason"]] = reasons.get(r["reason"], 0) + 1
    manifest = {"source": str(path.name), "density": density, "rows": rows,
                "converted_specs": sum(r["converted"] for r in rows),
                "families_converted": len({r["key"] for r in rows if r["converted"]}),
                "candidates": sum(r.get("candidates", 0) for r in rows),
                "not_converted": dict(sorted(reasons.items(), key=lambda kv: -kv[1]))}
    return bundles, manifest


def layout_of(panel) -> dict:
    """The layout (domain -> roots in column order) of a chat-03 vendor panel (``panel.meta``)."""
    return {d: tuple(m.root for m in metas) for d, metas in panel.meta.items()}


def write(bundles, manifest, out: Path) -> Path:
    """``bundles.json`` (records) and ``manifest.json`` in ``out``: what ``--bundles`` would read."""
    out.mkdir(parents=True, exist_ok=True)
    (out / "bundles.json").write_text(json.dumps([{"family": b.family, "hypothesis": b.hypothesis, "spec": b.spec}
                                                  for b in bundles], sort_keys=True) + "\n")
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1, sort_keys=True) + "\n")
    return out


def read(path: Path) -> list:
    return [R.Bundle(x["family"], x["hypothesis"], x["spec"]) for x in json.loads((Path(path) / "bundles.json").read_text())]
