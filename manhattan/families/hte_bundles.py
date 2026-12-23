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
import hashlib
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
from . import columns as DC
from . import kinds as K

LATEST = C.HERE / "batch_08.yaml"
HTE_DOMAIN = {"dm_rates_daily": "rates", "commodities_daily": "commodity", "gold_daily": "commodity",
              "fx_daily": "fx"}
MASK_MAX = 2 ** 53 - 1                       # JSON-exact integers: up to 53 columns per domain
DRIVER = "norgate_cumret:"
H10 = "h10_logfx:"
# Declared ratio series and derived columns that are a two-root log spread of the PIT panel (03-D18, 03-D21). Batch
# 1's ratios were declared on front settlements; on the panel they are same-contract log prices (no roll jumps).
SPREAD_ALIASES = {"gold_silver_ratio": ("GC", "SI"), "wheat_corn_ratio": ("ZW", "ZC"), "oilshare": ("ZL", "ZM")}
# series_xs characteristics a futures or spot panel serves: column name -> (char, window)
XS_CHARS = {"skew252": ("skew", 252), "skew126": ("skew", 126), "w52": ("w52", 252), "beta252": ("beta", 252),
            "turnover63": ("turnover", 63), "logoi": ("logoi", 1), "cgo": ("cgo", 252), "amihud": ("amihud", 21),
            # chat 03's per-column feature views, queued (inflbeta: beta on T10YIE changes; downbeta: on ES-down days)
            "inflbeta": ("view:inflbeta", 1), "downbeta": ("view:downbeta", 1),
            # batch 8 (02-D25): residual momentum, idiosyncratic volatility, coskewness with ES, 5-row reversal
            "resmom": ("resmom", 252), "idvol63": ("idvol", 63), "coskew252": ("coskew", 252), "ret5": ("ret", 5)}
# Feature views chat 03 serves (inputs: ES in the equity domain; declared breakeven_10y; cme_price_limits per root).
PANEL_VIEWS_SERVED: frozenset = frozenset({"downbeta", "inflbeta", "limit"})   # chat 03, 4b74042
# Declared names a feature view reads (chat 03, 2026-12-23): the screen attaches only the manifest's declared_names,
# so every bundle reading a view lists its inputs itself. Chat 03's answer carries them ("declared", and
# "declared_pre_publication" for the partners weights before 2006); these are the fallbacks its message gave.
VIEW_DECLARED = {"inflbeta": lambda root: ["breakeven_10y"],
                 "limit": lambda root: [f"event:cme_price_limits:limit_reset:limit_points@root={root}"]}
SERVED_PATH = C.HERE / "served_refs.json"
SERVED = json.loads(SERVED_PATH.read_text())["refs"] if SERVED_PATH.exists() else {}
DECLARED_NAMES_PATH = C.HERE / "declared_names.json"
DECLARED_SETS_PATH = C.HERE / "declared_sets.json"
DECLARED_NAMES = {**json.loads(DECLARED_NAMES_PATH.read_text())["names"],
                  **{r: x["name"] for r, x in SERVED.items() if x["kind"] in ("series", "derived", "event")}}
# event_window: "<record source>:<entity>" -> chat 03's declared event name 'event:<source>:<type>[:<attr>]'
EVENT_NAMES = {**json.loads(DECLARED_NAMES_PATH.read_text()).get("events", {}),
               **{k: x["name"] for k, x in (json.loads(SERVED_PATH.read_text()).get("events", {})
                                            if SERVED_PATH.exists() else {}).items() if x["kind"] == "event"}}
_SETS = json.loads(DECLARED_SETS_PATH.read_text())["sets"] if DECLARED_SETS_PATH.exists() else []
SERIES_SETS = tuple(_SETS) or ("X=placeholder@1",)
_EVSETS = json.loads(DECLARED_SETS_PATH.read_text()).get("event_sets", []) if DECLARED_SETS_PATH.exists() else []
EVENT_SETS = tuple(_EVSETS) or ("X=event:placeholder:none@1",)


def _event_entries(h: dict, root_map: dict, instruments, names: dict | None = None):
    """The ``events`` string of fam_event (``ROOT=event name@w``), or (None, reason). ``w`` is -1 for an instrument the
    signal declares price-quoted (``quote_convention``: a rate-terms direction traded in a price), else 1."""
    names = EVENT_NAMES if names is None else names
    sig = h["signal"]
    out = []
    for ent, lab in sorted(sig["instruments"].items()):
        if lab not in instruments:
            continue
        name = names.get(f"{sig['event_source']}:{ent}")
        if name is None:
            return None, f"event source {sig['event_source']}: no served event name yet (chat 03 mapping)"
        root = root_map.get(lab)
        if root is None:
            return None, f"instrument {lab} has no root in the map"
        q = (sig.get("quote_convention") or {}).get(lab, "rate")
        out.append(f"{root}={name}@{-1 if q == 'price' else 1}")    # price-quoted: direction x -1 (declared)
    return ("|".join(out), None) if out else (None, "no instrument of the universe has an event entity")


def _series_refs(h: dict):
    """({label: ref}, weights) of a series_ts / spread_ts hypothesis on declared series, or None."""
    sig = h["signal"]
    if sig.get("driver") in SPREAD_ALIASES:
        return None
    if sig["kind"] in ("series_ts", "series_xs") and sig.get("transform") in ("level", "change", "zscore"):
        return {k: v for k, v in sig["series"].items()}, {k: 1.0 for k in sig["series"]}
    drv = sig.get("driver") or ""
    panel_spread = drv.startswith(DRIVER) and sig.get("transform") == "zscore" and "_minus_" in drv \
        and drv[len(DRIVER):] not in DC.COLUMNS                 # a named column (columns.py) is a feature
    if sig["kind"] == "spread_ts" and drv and not panel_spread:
        legs = sig["legs"]
        g = sum(abs(float(w)) for w in legs.values())
        return {k: sig["driver"] for k in legs}, {k: float(w) / g for k, w in legs.items()}
    return None


# Namespaces keyed by instrument (their last part names a traded instrument) and chat 03's root aliases, mirrored
# from chat 03's source catalogue (aa0405c: source_catalogue.INSTRUMENT_KEYED, ROOT_ALIASES). Every other namespace
# is keyed by an entity (a country, a bank, a commodity name): cb_policy_rate:US is the United States, CO in an
# entity-keyed namespace is Colombia (chat 04's B8-7). References go to chat 03 as written: its panel_name reads them
# by the namespace's keying and applies ROOT_ALIASES itself (cot_disagg:mm:CO is served under Brent's root B, with
# root_alias CO). A test checks both mirrors against the keying and root_alias fields of the served snapshot.
INSTRUMENT_KEYED = frozenset({"norgate_cumret", "h10_logfx", "cot_disagg", "cot_tff", "bcom_weight_change",
                              "certified_stocks", "cme_margin_changes", "exchange_stocks", "fx_risk_betas",
                              "levetf_rebalance", "tfx_retail_fx", "ust_ret_since_foreign_close"})
ROOT_ALIASES = {"CO": "B"}                  # chat 03's; ICE Brent in instrument-keyed namespaces only


def panel_ref(ref: str, label: str) -> str:
    """The reference as chat 03 serves it (declared_series.json): as written. Chat 03 resolves an instrument-keyed
    name through ROOT_ALIASES itself, and never rewrites an entity-keyed one."""
    return ref


def served_key(ref: str, label: str) -> str:
    """The key chat 03 serves a reference under: the reference as written (panel_ref)."""
    return panel_ref(ref, label)


# Declared series enter in one vintage: every observation with its first-published value (chat 01's review F6,
# decided; obs_transform). Recorded in every manifest, so a change of rule changes the manifest hash.
VINTAGE_RULE = "first_published: every observation of a declared series, the current one included, enters with " \
               "its value at the first row its period was known; later revisions are not used"
# Refs chat 03 serves from latest-only data (no first-release vintages). The converter's VINTAGE_RULE makes every
# hypothesis a first-release reader, so these are refused wherever they appear. Chat 03 marks them in its catalogue
# ("vintage": "latest-only"). The explicit set covered chat 04's look-ahead audit (0dd4eec, A4) until chat 03 typed
# current_account CO and TH as unserved no_pit_source (53a97361): it is empty now, and SR/1 (02-D27) drops them.
LATEST_ONLY_REFS: frozenset = frozenset()


# Master's decision (2026-12-22): a latest-only series chat 03 flags "latest-only: price-based, low-revision" (built
# from market prices, so its history is what was known then up to negligible revisions: IMF CTOT tot_index) is
# exempt from the vintage guard. Every other latest-only series stays refused for first-release hypotheses.
VINTAGE_EXEMPTION = "latest-only: price-based, low-revision"
# Extended by the master (2026-12-23): stocks reported with low revision (IMF fx_reserves, month end + 2 months).
# And (master's L1): a first-release series whose denominator alone is latest-only and low-revision (CA TH over GDP).
VINTAGE_EXEMPTIONS = (VINTAGE_EXEMPTION, "latest-only: low-revision (stock)",
                      "latest-only denominator: low-revision (gdp)")


def _vintage(x: dict) -> str:
    return " ".join(str(x.get("vintage", "")).replace("_", "-").lower().split())


def vintage_exempt(pref: str) -> bool:
    return _vintage(SERVED.get(pref) or {}) in {_vintage({"vintage": v}) for v in VINTAGE_EXEMPTIONS}


def latest_only(pref: str) -> bool:
    """A ref served only in its latest vintage, which the vintage guard refuses (VINTAGE_RULE), unless chat 03
    flags it price-based and low-revision (VINTAGE_EXEMPTION)."""
    if vintage_exempt(pref):
        return False
    x = SERVED.get(pref) or {}
    return pref in LATEST_ONLY_REFS or _vintage(x).startswith("latest-only")    # any latest-only flag not exempted


def spot_characteristic(pref: str) -> bool:
    """An FX spot's own characteristic (``h10_logfx:<char>:<pair>``), which the templates compute on the fx panel.
    Chat 03's catalogue (6f09419) types it with a ``characteristic`` field and the pair as root; before that it read
    the ref as the ``cum`` view of a root named ``<char>:<pair>``, which no panel holds. Either form is a spot
    characteristic: a template computes it (XS_CHARS, OWN_CHARS), or nothing serves it."""
    x = SERVED.get(pref) or {}
    return x.get("kind") == "panel" and (bool(x.get("characteristic"))
                                         or (x.get("view") == "cum" and ":" in str(x.get("root", ""))))


misparsed_char = spot_characteristic          # the name chat 04's and chat 02's earlier tests use


HOLIDAY_CALENDAR = "calendar:holidays:UK+JP"      # chat 03's declared calendar for holiday_ret (columns.py)
# Panel roots each runner-side named column reads (chat 03's hte.derived.NAMED): a panel without them cannot serve
# the column (the rehearsal layout's fictitious roots, for one), so the converter does not register it there.
NAMED_INPUTS = {"crack_321": ("RB", "HO", "CL"), "crush": ("ZM", "ZL", "ZS"), "pgm": ("PA", "PL"),
                "sep_dots_gap": ("ZQ",), "ust_ret_since_foreign_close": ("ZN",)}
# Families whose implemented signal no longer matches their stated mechanism after the interface changes of
# 2026-12-21 (chat 02's drift self-review, README). They are not converted until the master decides; nothing is
# changed silently.
DRIFT_HOLD: dict = {      # B1-F03 and B4-F226 released 2026-12-22; B2-F102 released 2026-12-23 (chat 03's 1cdda9bc)
    "B6-F250": "held: nfa_gdp's 2000-2019 history is the IMF API's latest (revised) values, served without a vintage "
               "flag while the master decides its typing (chat 03, a844deb1); the catalogue reads first releases "
               "only (columns.DECLARED_MEASURES), so it waits for the master's decision",
}
_SERVED_DOC = json.loads(SERVED_PATH.read_text()) if SERVED_PATH.exists() else {}
CALENDARS = {c: (x["name"] if x["kind"] == "event" else "feat:notice")
             for c, x in _SERVED_DOC.get("calendars", {}).items()
             if x["kind"] == "event" or (x["kind"] == "panel" and x.get("view") == "rows_to_notice")}
CALENDAR_CHOICES = tuple(sorted(set(CALENDARS.values()) | {f"{v}@bank={b}" for c, v in CALENDARS.items()
                                                              if c == "record:cb_meeting_dates"
                                                              for b in ("ecb", "boe")})) or ("event:placeholder:none",)
# record:cb_meeting_dates serves ECB and BoE meetings under one name with a bank key: each instrument reads its own
# central bank's meetings (Bunds the ECB's, gilts the BoE's), as the hypothesis states.
CB_MEETING_BANK = {"RX": "ecb", "G": "boe"}
# Record calendars served under one name with a per-instrument attribute (chat 04's F2, master 2026-12-22): each
# instrument reads ITS OWN entity's dates, never one pooled event. record:dm_auction_dates is chat 03's
# event:dmo_calendars:auction with attribute country (4c700d3c): Bund <- DE, gilt <- GB, JGB <- JP.
# The same holds for every rule calendar served with a country attribute (chat 02, 2026-12-23): each currency reads
# only its own country's dates (B2-F56 CLP <- CL, PEN <- PE; B2-F55 MXN <- MX, PHP <- PH; B2-F67 THB <- TH,
# TRY <- TR).
RECORD_ATTR = {"record:dm_auction_dates": ("country", {"RX": "DE", "G": "GB", "JB": "JP"}),
               "record:mining_tax_dates": ("country", {"CLP": "CL", "PEN": "PE"}),
               "record:remittance_peak_dates": ("country", {"MXN": "MX", "PHP": "PH"}),
               "record:tourism_season_dates": ("country", {"THB": "TH", "TRY": "TR"}),
               # each crop's own window, at its end (B2-F102; two-pair filter from chat 03's 1cdda9bc)
               "record:weather_windows": (None, {"KC": "window=kc_frost,edge=end",
                                                 "ZC": "window=zc_pollination,edge=end"})}
# Served calendars that cover only part of what a hypothesis's calendar names (chat 02's judgement, 22 December):
# accepted when the mechanism holds for each kept date type, blocked when the served part changes what is tested.
PARTIAL_CALENDARS = {
    "record:remittance_peak_dates": ("accept", "Mother's Day and Christmas peaks without school-year starts: each "
                                     "peak is the same remittance mechanism, so fewer peaks test the same idea"),
    "record:mining_tax_dates": ("accept", "Chile and Peru (SUNAT's annual-return calendar, latest due date by RUC "
                                "digit; chat 03, febb040): each currency reads its own country's dates"),
    "record:equity_index_review_dates": ("licensed", "dates only: the mechanism is weight INCREASES per country, and "
                                         "the announced weight changes are MSCI's licensed content (master, "
                                         "2026-12-22: never servable)"),
    "record:eia_wpsr_dates": ("accept", "standard Wednesdays, holiday weeks left out by a rule fixed in advance: "
                              "each remaining release is the same announcement premium"),
    "record:eia_gas_report_dates": ("accept", "standard Thursdays, holiday weeks left out by a rule fixed in advance: "
                                    "each remaining release is the same announcement premium"),
    "record:gold_festival_dates": ("accept", "all three festivals served (Akshaya Tritiya, Dhanteras, Lunar New Year; "
                                   "chat 03, febb040): the family's full calendar"),
}
# Served references chat 02 does not accept as the hypothesis's data (a proxy that changes the mechanism): ref ->
# reason. They stay unconverted until the named input is served.
REJECTED_PROXIES: dict = {}    # ust_coupon_sizes: the served proxy was rejected; replaced by a declared substitution


def feature_name(x) -> str | None:
    """A served reference read from the panel's own feature views (chat 03, PR #124): runner-side named columns
    (``cache.get(dom, "derived", col=...)``), the holiday_ret view, or another domain's cumulative return."""
    if not x:
        return None
    if x["kind"] == "runner_derived" and (x.get("feature") or {}).get("name") == "derived":
        return f"feat:derived:{x['feature']['col']}"
    if x["kind"] == "panel" and x.get("view") == "holiday_ret":
        return "feat:holiday_ret"
    if x["kind"] == "panel" and x.get("view") == "cum":
        if x.get("characteristic") or ":" in str(x.get("root", "")):
            return None                     # chat 04's K5: a characteristic is never the spot's cum (level) view
        return f"feat:cum:{x['domain']}:{x['root']}"
    if x["kind"] == "panel" and x.get("view") in ("volbeta", "downbeta", "partners"):
        return f"feat:view:{x['view']}"
    return None


def _driver_feature(col: str, root_map: dict):
    """A ``norgate_cumret:<col>`` reference as a panel feature: one root's cumulative return (``feat:cum``), a two-root
    log spread (``feat:diff``, ``A_minus_B``) or a fixed-weight log index of roots (``feat:lin``, columns.py legs).
    None for characteristics and anything else."""
    def where(lab):
        r = root_map.get(lab)
        d = ROOT_DOMAIN.get(r)
        return (d, r) if d else None
    if ":" in col:
        return None
    prm = (DC.COLUMNS.get(col) or {}).get("params") or {}
    if isinstance(prm.get("fx_legs"), dict) and isinstance(prm.get("legs"), dict):
        # a leg quoted in another currency is converted to USD inside the spread: + w x h_ccy (the fx domain's
        # cum of FX_<ccy>USD, read with its own feature shift), as columns.py states
        parts = []
        for lab, w in sorted(prm["legs"].items()):
            loc = where(lab)
            if not loc:
                return None
            parts.append(f"{loc[1]}@{loc[0]}*{w:g}")
            ccy = prm["fx_legs"].get(lab)
            if ccy:
                fxr = DRAFT_NORGATE_ROOTS.get(ccy)
                if not fxr or ROOT_DOMAIN.get(fxr) != "fx":
                    return None
                parts.append(f"{fxr}@fx*{w:g}")
        return "feat:mlin:" + ",".join(parts)
    if prm.get("kind") == "corr":                           # a rolling correlation of two roots' returns
        locs = [where(lab) for lab in prm["pair"]]
        if not all(locs):
            return None
        return "feat:corr:" + ",".join(f"{r}@{d}" for d, r in locs) + f":{int(prm['window'])}"
    if "_minus_" in col:
        a, b = col.split("_minus_", 1)
        wa, wb = where(a), where(b)
        if wa and wb and wa[0] == wb[0]:
            return f"feat:diff:{wa[0]}:{wa[1]}:{wb[1]}"
        return None
    if col in DC.COLUMNS and isinstance((DC.COLUMNS[col].get("params") or {}).get("legs"), dict) \
            and col not in SPREAD_ALIASES and col != "oilshare":
        legs = DC.COLUMNS[col]["params"]["legs"]
        locs = {lab: where(lab) for lab in legs}
        if all(locs.values()) and len({v[0] for v in locs.values()}) == 1:
            dom = next(iter(locs.values()))[0]
            return "feat:lin:" + dom + ":" + ",".join(f"{locs[lab][1]}*{w:g}" for lab, w in sorted(legs.items()))
        return None
    hit = where(col)
    return f"feat:cum:{hit[0]}:{hit[1]}" if hit else None


def _entries(h: dict, root_map: dict, instruments):
    """The ``series`` string of fam_series for a hypothesis on one universe, or (None, reason)."""
    got = _series_refs(h)
    if got is None:
        return None, "not a declared series_ts / spread_ts"
    refs, w = got
    out = []
    for lab in sorted(set(refs) & set(instruments)):
        ref = refs[lab]
        if ref.startswith(DRIVER):
            name = _driver_feature(ref[len(DRIVER):], root_map)
            if name is None:
                return None, "reads a panel or derived column, not a declared series"
            root = root_map.get(lab)
            if root is None:
                return None, f"instrument {lab} has no root in the map"
            out.append(f"{root}={name}@{w[lab]:g}")
            continue
        pref = served_key(ref, lab)
        if pref in REJECTED_PROXIES:
            return None, f"declared series served as a rejected proxy ({pref}): {REJECTED_PROXIES[pref]}"
        if spot_characteristic(pref):
            return None, f"characteristic {pref.split(':')[1]} of fx spot: no template computes it on the panel"
        if latest_only(pref):
            return None, (f"declared series served latest-only ({pref}): every hypothesis reads first releases "
                          "(VINTAGE_RULE), so a latest-only ref is refused (chat 04's look-ahead audit A4)")
        name = DECLARED_NAMES.get(pref) or feature_name(SERVED.get(pref))
        if name is None:
            x = SERVED.get(pref)
            if x is None:
                return None, f"declared series {ref.split(':')[0]}: no served name yet (chat 03 mapping, DECLARED_SERIES.md)"
            if x["kind"] == "unserved":
                return None, f"declared series unserved: {x['reason']} ({ref.split(':')[0]})"
            return None, f"declared series served as {x['kind']} ({ref.split(':')[0]}): no template reads it yet"
        root = root_map.get(lab)
        if root is None:
            return None, f"instrument {lab} has no root in the map"
        out.append(f"{root}={name}@{w[lab] * sign_vs_panel(pref):g}")
    return "|".join(out), None


def sign_vs_panel(pref: str) -> int:
    """Chat 03's ``sign_vs_panel`` of a served reference: +1 when a rise in the series is a rise in what the panel
    holds long (the panel is long the foreign currency of every FX pair, vendor_panel.py), -1 when it is the
    opposite. Absent means +1. The converter multiplies the entry's weight by it, so a convention change on chat
    03's side can never flip a signal silently; any other value is refused."""
    v = (SERVED.get(pref) or {}).get("sign_vs_panel", 1)
    if v not in (1, -1):
        raise ConvertError(f"sign_vs_panel of {pref} is {v!r}: only +1 or -1")
    return int(v)


def series_sets(path: Path = LATEST, *, with_events: bool = False, names: dict | None = None):
    """Every fam_series ``series`` value the catalogue can produce under the rehearsal and draft root maps
    (``declared_sets.json``: the template's choice list)."""
    from . import census as N
    doc = N.merged(C.load(path))
    out, ev = set(), set()
    for f in doc["families"]:
        for h in f["hypotheses"]:
            sets = [doc["universes"][u]["instruments"] for u in [h["universe"], *(h.get("alt_universes") or [])]]
            sets += [list(kept) for _, kept in C.sr1_universes(h, doc)]             # SR/1 restricted universes
            for ins0 in sets:
                for rm, ins in ((REHEARSAL_ROOT_MAP, ins0), (DRAFT_NORGATE_ROOTS, ins0)):
                    if h["signal"]["kind"] == "event_window":
                        e, _ = _event_entries(h, rm, ins, names)
                        if e:
                            ev.add(e)
                        continue
                    e, _ = _entries(h, rm, ins)
                    if e:
                        out.add(e)
    return (sorted(out), sorted(ev)) if with_events else sorted(out)


def write_series_sets() -> None:
    sets, ev = series_sets(with_events=True)
    DECLARED_SETS_PATH.write_text(json.dumps({"names_sha256": hashlib.sha256(DECLARED_NAMES_PATH.read_bytes())
                                              .hexdigest(), "sets": sets, "event_sets": ev}, indent=1) + "\n")


# signed_window drivers that are period-to-date basket differences of panel roots (columns.py, 03-D21):
# name -> (plus basket labels, minus basket labels, period)
SIGNED_BASKETS = {"TY_vs_world_mtd": (("TY",), ("RX", "G", "JB"), "M"),
                  "cmdty_vs_ty_qtd": (("CL", "CO", "NG", "ZC", "ZW", "ZS", "HG", "SB"), ("TY",), "Q"),
                  "ES_vs_TY_mtd": (("ES",), ("TY",), "M")}
# series_ts on each root's own characteristic (fam_own): column name -> (char, window)
OWN_CHARS = {"rvol20": ("rvol", 20), "streak": ("streak", 1), "abvol_ret": ("abvol", 20), "lowvol_ret": ("lowvol", 20),
             "cover_ret": ("cover", 1), "limit": ("view:limit", 1)}      # limit: 1 on a limit-move row (view)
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
# DRAFT for chat 03 (03-D2): catalogue label -> root (as the vendor panel names it: a Norgate root symbol for futures,
# the instrument id for FX spot), checked against chat 03's instruments_draft.json (PR #124) and corrected after its
# review of PR #122. FX labels are the currency's value in USD (batch 1's sign convention), which is what chat 03's
# fx_spot domain returns for every pair, FX_USDxxx included ("the return of holding one unit of the non-USD
# currency", manhattan.hte.vendor_panel), so no sign is inverted here. Labels left out are listed in UNMAPPED with
# the reason; they stay unconverted.
DRAFT_NORGATE_ROOTS = {
    # rates: US curve, Bund/Schatz/OAT/BTP, gilt (R; G is gasoil), JGB (JB), ASX 10-year (XT; YM is the mini Dow),
    # Canada 10-year
    "TU": "ZT", "FV": "ZF", "TY": "ZN", "US": "ZB", "RX": "FGBL", "DU": "FGBS", "OAT": "FOAT", "BTP": "FBTP",
    "G": "R", "JB": "JB", "XM": "XT", "CGB": "CGB", "CN": "CGB",
    # commodities: Brent is B; ICE gasoil G, London cocoa C, white sugar W, robusta RC
    "CL": "CL", "CO": "B", "HO": "HO", "RB": "RB", "NG": "NG", "LGO": "G", "ZC": "ZC", "ZW": "ZW", "KE": "KE",
    "ZS": "ZS", "ZM": "ZM", "ZL": "ZL", "ZO": "ZO", "KC": "KC", "RC": "RC", "SB": "SB", "LSU": "W", "CC": "CC",
    "LCC": "C", "CT": "CT", "OJ": "OJ", "LE": "LE", "GF": "GF", "HE": "HE", "DC": "DC", "HG": "HG", "ALI": "ALI",
    "GC": "GC", "SI": "SI", "PL": "PL", "PA": "PA",
    # FX spot (fx_spot domain, root = instrument id), in instruments_draft.json order
    "EUR": "FX_EURUSD", "JPY": "FX_USDJPY", "GBP": "FX_GBPUSD", "CHF": "FX_USDCHF", "AUD": "FX_AUDUSD",
    "NZD": "FX_NZDUSD", "CAD": "FX_USDCAD", "SEK": "FX_USDSEK", "NOK": "FX_USDNOK", "BRL": "FX_USDBRL",
    "MXN": "FX_USDMXN", "CLP": "FX_USDCLP", "COP": "FX_USDCOP", "PEN": "FX_USDPEN", "KRW": "FX_USDKRW",
    "TWD": "FX_USDTWD", "INR": "FX_USDINR", "IDR": "FX_USDIDR", "PHP": "FX_USDPHP", "THB": "FX_USDTHB",
    "ZAR": "FX_USDZAR", "TRY": "FX_USDTRY", "PLN": "FX_USDPLN", "HUF": "FX_USDHUF", "CZK": "FX_USDCZK",
    "SGD": "FX_USDSGD", "MYR": "FX_USDMYR", "CNY": "FX_USDCNY",
}
# Spread instruments (chat 03's vendor_panel.SpreadSpec, PR #124): the panel root is the spread's name, so the
# map is the identity; columns follow the domain's roots. Legs, for the re-export classification.
SPREADS = {"CL_M1M2": ("CL",), "CO_M1M2": ("B",), "NG_M1M2": ("NG",), "HO_M1M2": ("HO",), "ZC_M1M2": ("ZC",),
           "ZS_M1M2": ("ZS",), "ZW_M1M2": ("ZW",), "HG_M1M2": ("HG",), "TY_M1M2": ("ZN",), "FV_M1M2": ("ZF",),
           "US_M1M2": ("ZB",), "RX_M1M2": ("FGBL",), "DU_M1M2": ("FGBS",), "GC_M1M2": ("GC",),
           "HO_RB": ("HO", "RB"), "RB_CL": ("RB", "CL"),
           # chat 03's SpreadSpec with one rank-2 leg (+1): the second 30-day fed funds contract (columns.py ZQ2)
           "ZQ2": ("ZQ",)}
DRAFT_NORGATE_ROOTS.update({k: k for k in SPREADS})
DRAFT_NORGATE_ROOTS["ES"] = "ES"       # chat 03's equity domain (b60e9c5): ES only
UNMAPPED = {
    "LBS": "not in subscription: random-length lumber is delisted; LBR is a different contract, not spliced",
}
# Roots in instruments_draft.json that the 2026-11 Norgate export does not hold: a hypothesis on them waits for the
# re-export (chat 03), which is not the same as unconvertible.
AWAITING_REEXPORT = frozenset({"ZT", "ZF", "ZN", "ZB", "ZQ", "CGB", "FGBS",
                               # chat 03 (11ea6b9): on Norgate's list, requested for the re-export
                               "C", "W", "RC", "XT", "ZO", "DC", "OJ", "YT"})
# Roots Norgate does not carry in the subscription (chat 03, 11ea6b9): no substitution; a reduced universe would be
# a new hypothesis (AH), not a remap.
NOT_IN_SUBSCRIPTION = frozenset({"JB", "ALI", "AH", "LBS"})

# Declared refs whose source never publishes the series, so no capture can ever serve them: a permanent,
# STRUCTURAL block read from chat 03's own typing (reason "not_published"), never from a manual list or a reason's
# text (02-D26, chat 04's W5). SR/1 drops such a member; if chat 03 ever serves it, the restriction lifts by itself.
STRUCTURAL_UNSERVED = frozenset({"not_published", "no_pit_source"})     # 02-D26; 02-D27 (narrow: typed by 03 only)
# Record calendars chat 03 types as structurally unservable (source_catalogue.STRUCTURAL_REASONS; master 2026-12-23):
# index inclusions (no complete free archive) and syndications (the mechanism needs mandate dates nobody publishes).
STRUCTURAL_CALENDAR_REASONS = frozenset({"not_published", "no_pit_source", "no_complete_free_archive",
                                         "mechanism_needs_unavailable_mandate_dates"})
NOT_PUBLISHED = frozenset(r for r, x in SERVED.items()
                          if x.get("kind") == "unserved" and x.get("reason") in STRUCTURAL_UNSERVED)
TEMPLATE_MODULES = ("manhattan.families.hte_bundles",)

# The panel the real run would build today, for the coverage count only (the screen checks the real panel's layout
# itself): the 2026-11 Norgate export's 24 commodity roots and 4 European bond roots (scripts/norgate_export.py,
# PR #124; its 6E/6B/6M FX futures are replaced by spot), and the 28 fx_spot ids of instruments_draft.json, in that
# file's order. DRAFT: chat 03 owns the panel.
EXPORT_2026_11_LAYOUT = {
    "commodity": ("ZC", "ZW", "KE", "ZS", "ZM", "ZL", "CL", "HO", "RB", "NG", "HG", "SI", "GC", "LE", "HE", "B", "KC",
                  "SB", "CC", "CT", "PL", "PA", "GF", "G", "CL_M1M2", "CO_M1M2", "NG_M1M2", "HO_M1M2", "ZC_M1M2",
                  "ZS_M1M2", "ZW_M1M2", "HG_M1M2", "GC_M1M2", "HO_RB", "RB_CL"),
    "rates": ("FGBL", "R", "FOAT", "FBTP", "RX_M1M2"),
    "equity": ("ES",),
    "fx": tuple(DRAFT_NORGATE_ROOTS[k] for k in ("EUR", "JPY", "GBP", "CHF", "AUD", "NZD", "CAD", "SEK", "NOK", "BRL",
                                                 "MXN", "CLP", "COP", "PEN", "KRW", "TWD", "INR", "IDR", "PHP", "THB",
                                                 "ZAR", "TRY", "PLN", "HUF", "CZK", "SGD", "MYR", "CNY")),
}

# The panel after the re-export Ethan has requested (chat 03: the US curve, CGB and FGBS, ZQ and YT, the Treasury and
# Schatz calendar spreads, and the seven commodity and ASX roots on Norgate's list). DRAFT: the real panel's layout is
# chat 03's; this one only lets the converter be ready and the coverage be projected.
POST_REEXPORT_LAYOUT = {
    "commodity": EXPORT_2026_11_LAYOUT["commodity"] + ("C", "W", "RC", "ZO", "DC", "OJ"),
    "rates": EXPORT_2026_11_LAYOUT["rates"] + ("ZT", "ZF", "ZN", "ZB", "ZQ", "CGB", "FGBS", "XT", "YT",
                                              "TY_M1M2", "FV_M1M2", "US_M1M2", "DU_M1M2", "ZQ2"),
    "fx": EXPORT_2026_11_LAYOUT["fx"],
    "equity": EXPORT_2026_11_LAYOUT["equity"],
}
# root -> panel domain over every layout the converter knows (feature names carry the domain)
ROOT_DOMAIN = {r: d for lay in (REHEARSAL_LAYOUT, POST_REEXPORT_LAYOUT) for d, rs in lay.items() for r in rs}


def root_map_sha256(root_map: dict) -> str:
    import hashlib
    return hashlib.sha256(json.dumps(root_map, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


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

class PanelIndexError(ValueError):
    """A bundle addresses a column (or mask bit) the panel does not have: refused, never wrapped onto another root."""


def _vendor(cache) -> bool:
    """A chat-03 vendor panel (``meta``/``timing``), as opposed to HTE's synthetic panels (the PIT probe's)."""
    return bool(getattr(cache.panel, "meta", None))


def _cols(cache, mask: int, A: int) -> np.ndarray:
    """Columns selected by ``mask``. On a vendor panel a bit at or above ``A`` is refused; on HTE's synthetic panel
    (whose width is not the real one, and where the probe tries the schema's corners) it selects nothing."""
    mask = int(mask)
    if mask >> A and _vendor(cache):
        raise PanelIndexError(f"mask {mask} addresses columns beyond the panel's {A}")
    return np.array([(mask >> j) & 1 for j in range(A)], dtype=bool)


def _column(cache, i: int, A: int):
    """Column ``i``, or None (flat) past the edge of a synthetic panel. Raises on a vendor panel."""
    i = int(i)
    if 0 <= i < A:
        return i
    if _vendor(cache):
        raise PanelIndexError(f"column {i} is outside the panel's {A} columns")
    return None


def _signs(cache, assets: int, A: int) -> np.ndarray:
    return _cols(cache, assets, A).astype(float)


_CALENDARS: dict = {}


def _calendar(cache, T: int):
    """The panel's session calendar, built once per panel (dates) and kept for the process."""
    raw = np.asarray(cache.panel.dates)[:T]
    key = (getattr(cache.panel, "data_hash", None), T, str(raw[0]), str(raw[-1]))
    hit = _CALENDARS.get(key)
    if hit is None:
        if len(_CALENDARS) > 64:
            _CALENDARS.clear()
        days = [np.datetime64(x, "D").astype(object) for x in raw]
        hit = _CALENDARS[key] = (days, PanelCalendar(days), {d: i for i, d in enumerate(days)})
    return hit


def driver_shift(cache, driver_domain: str, traded_domain: str) -> int:
    """Rows a driver from ``driver_domain`` is moved later before it drives ``traded_domain``: the engine executes a
    position computed from row ``t`` ``a_traded`` rows after it, so a driver whose row ``t`` is only known
    ``a_driver`` rows later is read ``max(0, a_driver - a_traded)`` rows back. 0 on a panel without timing (HTE's
    synthetic panels: every value of a row is known at its own decision). A vendor panel without timing for either
    domain is refused."""
    timing = getattr(cache.panel, "timing", None) or {}
    if not timing:
        if _vendor(cache):
            raise PanelIndexError("a vendor panel without timing: the cross-domain lead cannot be aligned")
        return 0
    if driver_domain not in timing or traded_domain not in timing:
        raise PanelIndexError(f"no timing for domain {driver_domain if driver_domain not in timing else traded_domain}")
    return max(0, int(timing[driver_domain].feature_shift) - int(timing[traded_domain].feature_shift))


def _window(cache, dom, p):
    cum = cache.get(dom, "cum")
    T, A = cum.shape
    days, cal, at = _calendar(cache, T)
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
    return rows[:, None] * _signs(cache, p["assets"], A)[None, :]


def _lead(cache, dom, p):
    cum = cache.get(dom, "cum")
    T, A = cum.shape
    out = np.zeros((T, A))
    if p["driver_domain"] not in cache.panel.domains():
        if _vendor(cache):
            raise PanelIndexError(f"the panel has no domain {p['driver_domain']}")
        return out                                         # HTE's synthetic panels have no equity domain
    drv = cache.get(p["driver_domain"], "cum")
    j = _column(cache, p["driver"], drv.shape[1])
    if j is None:
        return out
    if drv.shape[0] != T:
        raise PanelIndexError(f"driver domain {p['driver_domain']} has {drv.shape[0]} rows, {dom} has {T}")
    x = np.full(T, np.nan)
    d = driver_shift(cache, p["driver_domain"], dom)
    x[d:] = drv[: T - d, j]
    L = int(p["lookback"])
    ch = np.full(T, np.nan)
    ch[L:] = x[L:] - x[:-L]
    with np.errstate(invalid="ignore"):
        s = np.where(np.abs(ch) > float(p["threshold"]), np.sign(ch), 0.0)
    s = np.nan_to_num(s, nan=0.0)
    return s[:, None] * _signs(cache, p["assets"], A)[None, :]


def _spread(cache, dom, p):
    """Z-score of the two-leg log spread ``cum[a] - cum[b]`` over the trailing ``lookback`` rows *including row t*:
    point-in-time on the feature view (row t is known at its decision; the engine's execution offset then
    applies)."""
    cum = cache.get(dom, "cum")
    T, A = cum.shape
    out = np.zeros((T, A))
    ia, ib = _column(cache, p["a"], A), _column(cache, p["b"], A)
    wa, wb = float(p["wa"]), float(p["wb"])
    if ia is None or ib is None or ia == ib or (wa == 0.0 and wb == 0.0):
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


ACTIVITY_CHARS = ("abvol", "lowvol", "cover", "turnover", "logoi", "cgo", "amihud")


def _activity(cache, dom, idx):
    """Volume, open interest and roll flags of the ``idx`` columns, as known at each decision (chat 03's feature
    view, ``cache.get(dom, "volume" | "oi")``). Rolls: the held contract changes at the row's close (vendor panels;
    none on HTE's synthetic panels)."""
    served = hasattr(cache.panel, "activity")

    def get(name):
        if not served and _vendor(cache):
            raise PanelIndexError("the panel serves no volume or open interest (chat 03's activity view)")
        if not served:                                    # an HTE synthetic panel from before activity: flat
            T = cache.get(dom, "cum").shape[0]
            return np.zeros((T, len(idx)), bool) if name == "rolls" else np.full((T, len(idx)), np.nan)
        if name == "rolls":
            fn = getattr(cache.panel, "rolls", None)
            T = cache.get(dom, "cum").shape[0]
            return np.asarray(fn(dom), bool)[:T][:, idx] if fn else np.zeros((T, len(idx)), bool)
        return np.asarray(cache.get(dom, name), float)[:, idx]
    return get


def _characteristic(cum: np.ndarray, char: str, W: int, act=None) -> np.ndarray:
    """A per-root characteristic on rows ``t - W + 1 .. t`` of the panel's feature view (chat 03's
    ``manhattan.hte.derived`` definitions where it has one): ``skew`` the population skewness of daily log returns
    (all W present, else NaN); ``w52`` the log distance below the trailing W-row high of the cumulative log return
    (<= 0); ``rvol`` the annualised standard deviation of daily log returns (ddof 1); ``beta`` the OLS beta of daily
    log returns on the equal-weight mean of the given roots' returns (a row counts only when every root has one);
    ``streak`` the signed length of the current run of same-sign daily returns (0 after a zero or missing return;
    ``W`` unused). Columns: the roots given, so a basket is the mask's roots."""
    T, A = cum.shape
    out = np.full((T, A), np.nan)
    if char in ACTIVITY_CHARS:
        return _activity_characteristic(cum, char, W, act)
    if char == "streak":
        r = np.full((T, A), np.nan)
        r[1:] = cum[1:] - cum[:-1]
        sg = np.where(np.isfinite(r), np.sign(r), 0.0)
        run = np.zeros(A)
        for t in range(T):
            same = (sg[t] != 0) & (t > 0) & (sg[t] == sg[t - 1] if t > 0 else False)
            run = np.where(sg[t] == 0, 0.0, np.where(same, run + 1.0, 1.0))
            out[t] = run * sg[t]
        out[0] = np.nan
        return out
    if char in ("rvol", "beta"):
        from numpy.lib.stride_tricks import sliding_window_view
        r = np.full((T, A), np.nan)
        r[1:] = cum[1:] - cum[:-1]
        if T < W:
            return out
        win = sliding_window_view(r, W, axis=0)                        # (T-W+1, A, W), rows t-W+1 .. t
        if char == "rvol":
            if W >= 2:                                                  # NaN if any row of the window is missing
                out[W - 1:] = win.std(axis=-1, ddof=1) * math.sqrt(252.0)
            return out
        full = np.isfinite(r).all(axis=1, keepdims=True)
        mkt = np.where(full, np.where(full, r, 0.0).mean(axis=1, keepdims=True), np.nan)
        mw = sliding_window_view(mkt, W, axis=0)                       # (T-W+1, 1, W)
        xm = mw - mw.mean(axis=-1, keepdims=True)
        ym = win - win.mean(axis=-1, keepdims=True)
        with np.errstate(invalid="ignore", divide="ignore"):
            out[W - 1:] = (xm * ym).sum(axis=-1) / (xm * xm).sum(axis=-1)
        return out
    if char == "ret":                                    # the W-row log return (R4: W < 21, below CF/1's trend)
        if T > W:
            out[W:] = cum[W:] - cum[:-W]
        return out
    if char in ("resmom", "idvol"):
        return _residual_characteristic(cum, char, W)
    if char == "w52":
        if T >= W:
            from numpy.lib.stride_tricks import sliding_window_view
            out[W - 1:] = cum[W - 1:] - sliding_window_view(cum, W, axis=0).max(axis=-1)
        return out
    if char != "skew":                                     # chat 04's N3: never a silent default
        raise ValueError(f"unknown characteristic {char!r}")
    r = np.full((T, A), np.nan)
    r[1:] = cum[1:] - cum[:-1]
    ok = np.isfinite(r)
    z = np.where(ok, r, 0.0)
    pad = lambda x: np.concatenate([np.zeros((1, A)), np.cumsum(x, axis=0)])
    n, s1, s2, s3 = pad(ok.astype(float)), pad(z), pad(z * z), pad(z ** 3)
    t = np.arange(W - 1, T)
    win = lambda c: c[t + 1] - c[t + 1 - W]
    cnt, m = win(n), win(s1) / W
    m2 = win(s2) / W - m * m
    m3 = win(s3) / W - 3 * m * win(s2) / W + 2 * m ** 3
    with np.errstate(invalid="ignore", divide="ignore"):
        sk = np.where((cnt == W) & (m2 > 1e-18), m3 / np.maximum(m2, 1e-300) ** 1.5, np.nan)
    out[t] = sk
    return out


def _basket_returns(cum: np.ndarray):
    """(r, m): daily log returns of the roots and of their equal-weight basket (a row counts only when every root
    has a return), as for ``beta``."""
    T, A = cum.shape
    r = np.full((T, A), np.nan)
    r[1:] = cum[1:] - cum[:-1]
    full = np.isfinite(r).all(axis=1)
    m = np.where(full, np.where(np.isfinite(r), r, 0.0).mean(axis=1), np.nan)
    return r, m


def _residual_characteristic(cum: np.ndarray, char: str, W: int) -> np.ndarray:
    """Characteristics of returns net of the equal-weight basket of the given roots (the domain's common factor):

    resmom  (R1, Blitz, Huij and Martens 2011) the sum of r - b m over the last W/2 rows, b the OLS slope of r on m
            over the W/2 rows before them; the residual's momentum, not the raw return's (CF/1's trend)
    idvol   (R2) the standard deviation (ddof 1) of the OLS residuals of r on m over the last W rows
    A window with a missing row gives NaN."""
    T, A = cum.shape
    out = np.full((T, A), np.nan)
    r, m = _basket_returns(cum)
    if char == "resmom":
        h = W // 2
        for t in range(2 * h, T):
            r1, m1 = r[t - 2 * h + 1: t - h + 1], m[t - 2 * h + 1: t - h + 1]
            r2, m2 = r[t - h + 1: t + 1], m[t - h + 1: t + 1]
            if not (np.isfinite(r1).all() and np.isfinite(m1).all() and np.isfinite(r2).all()
                    and np.isfinite(m2).all()):
                continue
            xm = m1 - m1.mean()
            vx = (xm * xm).sum()
            if vx <= 0:
                continue
            b = (xm[:, None] * (r1 - r1.mean(axis=0))).sum(axis=0) / vx
            out[t] = (r2 - b[None, :] * m2[:, None]).sum(axis=0)
        return out
    for t in range(W, T):                                 # idvol
        rw, mw = r[t - W + 1: t + 1], m[t - W + 1: t + 1]
        if not (np.isfinite(rw).all() and np.isfinite(mw).all()):
            continue
        xm = mw - mw.mean()
        vx = (xm * xm).sum()
        if vx <= 0:
            continue
        ym = rw - rw.mean(axis=0)
        b = (xm[:, None] * ym).sum(axis=0) / vx
        out[t] = (ym - b[None, :] * xm[:, None]).std(axis=0, ddof=1)
    return out


def _coskew(cache, dom, idx, cum, W):
    """R3 (Harvey and Siddique 2000): coskewness of each root's daily log returns with ES returns (not ES beta, the
    core factor) over the last W rows, E[(r - mu_r)(m - mu_m)^2] / (sd_r * var_m). ES comes from the equity domain,
    moved by ``driver_shift`` so that it is known at the traded domain's decision. NaN (flat) on a synthetic panel
    without an equity domain; a vendor panel without ES is refused."""
    T = cum.shape[0]
    out = np.full((T, len(idx)), np.nan)
    try:
        es = np.asarray(cache.get("equity", "cum"), float)[:, 0]
    except (KeyError, AttributeError, TypeError, ValueError, IndexError):
        if _vendor(cache):
            raise PanelIndexError("coskewness needs ES on the equity domain") from None
        return out
    d = driver_shift(cache, "equity", dom)
    esd = np.full(T, np.nan)
    esd[d:] = es[: T - d] if d else es
    m = np.full(T, np.nan)
    m[1:] = esd[1:] - esd[:-1]
    r = np.full((T, len(idx)), np.nan)
    r[1:] = cum[1:, idx] - cum[:-1, idx]
    for t in range(W, T):
        rw, mw = r[t - W + 1: t + 1], m[t - W + 1: t + 1]
        if not (np.isfinite(rw).all() and np.isfinite(mw).all()):
            continue
        xm = mw - mw.mean()
        ym = rw - rw.mean(axis=0)
        vm, sr = (xm * xm).mean(), ym.std(axis=0)
        with np.errstate(invalid="ignore", divide="ignore"):
            out[t] = np.where((vm > 0) & (sr > 0), (ym * (xm * xm)[:, None]).mean(axis=0) / (sr * vm), np.nan)
    return out


def _view_or_characteristic(cache, dom, idx, cum, p):
    """A ``view:<name>`` characteristic is chat 03's per-column feature view (as known at each decision); NaN (flat)
    on a synthetic panel without it, refused on a vendor panel without it. Anything else: ``_characteristic``."""
    if p["char"] == "coskew":
        return _coskew(cache, dom, idx, cum, int(p["window"]))
    if str(p["char"]).startswith("view:"):
        try:
            return np.asarray(cache.get(dom, p["char"][5:]), float)[:, idx]
        except (KeyError, AttributeError, TypeError):
            if _vendor(cache):
                raise
            return np.full((cum.shape[0], len(idx)), np.nan)
    return _characteristic(cum[:, idx], p["char"], int(p["window"]), _activity(cache, dom, idx))


def _activity_characteristic(cum, char, W, act):
    """Characteristics that read volume and open interest (chat 03's ``manhattan.hte.derived`` definitions):

    abvol / lowvol  r(t) where volume(t) is above 2x / below 0.5x its mean over the W rows before t, else 0
    cover           r(t) where OI(t) < OI(t-1), else 0; NaN on the row after a roll (columns.py ``cover_ret``)
    turnover        mean of volume / OI over the last W rows (NaN where OI <= 0; mean of the known values)
    logoi           ln OI(t) (NaN where OI <= 0)
    cgo             (P - RP) / P with P = exp(cum) and RP the Grinblatt-Han turnover-weighted price over W rows
    """
    T, A = cum.shape
    r = np.full((T, A), np.nan)
    r[1:] = cum[1:] - cum[:-1]
    out = np.full((T, A), np.nan)
    if char in ("abvol", "lowvol"):
        v = act("volume")
        cs = np.concatenate([np.zeros((1, A)), np.cumsum(np.nan_to_num(v), axis=0)])
        bad = np.concatenate([np.zeros((1, A)), np.cumsum(~np.isfinite(v), axis=0)])
        t = np.arange(W, T)
        mean = (cs[t] - cs[t - W]) / W
        ok = (bad[t] - bad[t - W] == 0) & np.isfinite(v[t]) & np.isfinite(r[t])
        hit = v[t] > 2.0 * mean if char == "abvol" else v[t] < 0.5 * mean
        out[t] = np.where(ok, np.where(hit, r[t], 0.0), np.nan)
        return out
    if char == "cover":
        o, rolls = act("oi"), act("rolls")
        out[1:] = np.where(np.isfinite(o[1:]) & np.isfinite(o[:-1]) & np.isfinite(r[1:]),
                           np.where(o[1:] < o[:-1], r[1:], 0.0), np.nan)
        out[1:][rolls[:-1]] = np.nan                         # OI(t) and OI(t-1) are different contracts
        return out
    if char == "amihud":                                  # mean |r| / dollar volume over W rows, x 1e6
        dv = act("dollar_volume")
        with np.errstate(invalid="ignore", divide="ignore"):
            x = np.where(dv > 0, np.abs(r) / np.where(dv > 0, dv, 1.0), np.nan) * 1e6
        if T >= W:
            from numpy.lib.stride_tricks import sliding_window_view
            w = sliding_window_view(x, W, axis=0)
            n = np.isfinite(w).sum(axis=-1)
            with np.errstate(invalid="ignore", divide="ignore"):
                out[W - 1:] = np.where(n > 0, np.nansum(w, axis=-1) / np.maximum(n, 1), np.nan)
        return out
    o = act("oi")
    with np.errstate(invalid="ignore", divide="ignore"):
        if char == "logoi":
            return np.where(o > 0, np.log(np.where(o > 0, o, 1.0)), np.nan)
        tv = np.where(o > 0, act("volume") / o, np.nan)
    if char == "turnover":
        if T >= W:
            from numpy.lib.stride_tricks import sliding_window_view
            w = sliding_window_view(tv, W, axis=0)
            n = np.isfinite(w).sum(axis=-1)
            with np.errstate(invalid="ignore", divide="ignore"):
                out[W - 1:] = np.where(n > 0, np.nansum(w, axis=-1) / np.maximum(n, 1), np.nan)
        return out
    # cgo: RP_t = sum_n V_{t-n} prod_{k<n} (1 - V_{t-k}) P_{t-n} / sum of the weights, n = 1..W
    v = np.nan_to_num(np.clip(tv, 0.0, 1.0))
    P = np.exp(cum)
    if T <= W:
        return out
    num, den, surv = np.zeros((T - W, A)), np.zeros((T - W, A)), np.ones((T - W, A))
    t = np.arange(W, T)
    for n in range(1, W + 1):
        wt = v[t - n] * surv
        num += wt * P[t - n]
        den += wt
        surv *= 1.0 - v[t - n]
    with np.errstate(invalid="ignore", divide="ignore"):
        ref = np.where(den > 0, num / den, np.nan)
        out[W:] = (P[W:] - ref) / P[W:]
    return out


def _xs(cache, dom, p):
    """series_xs: rank the selected roots on the transform of a characteristic; long the top ``n_long`` and short
    the bottom ``n_long`` (0.5/n each side), flat unless the whole cross-section is known and the legs differ (the
    catalogue's series_xs, manhattan.families.kinds). Ties keep column order."""
    cum = cache.get(dom, "cum")
    T, A = cum.shape
    on = _cols(cache, p["assets"], A)
    idx = np.flatnonzero(on)
    n = int(p["n_long"])
    out = np.zeros((T, A))
    if 2 * n > idx.size:
        if _vendor(cache):
            raise PanelIndexError(f"n_long {n} needs {2 * n} roots, the mask selects {idx.size}")
        return out
    c = _view_or_characteristic(cache, dom, idx, cum, p)
    L = int(p["lookback"])
    x = np.full_like(c, np.nan)
    if p["transform"] == "level":
        cs = np.concatenate([np.zeros((1, idx.size)), np.cumsum(np.nan_to_num(c), axis=0)])
        bad = np.concatenate([np.zeros((1, idx.size)), np.cumsum(~np.isfinite(c), axis=0)])
        t = np.arange(L - 1, T)
        mean = (cs[t + 1] - cs[t + 1 - L]) / L
        x[t] = np.where(bad[t + 1] - bad[t + 1 - L] == 0, mean, np.nan)
    else:
        x[L:] = c[L:] - c[:-L]
    full = np.isfinite(x).all(axis=1)
    order = np.argsort(np.where(np.isfinite(x), x, 0.0), axis=1, kind="stable")
    xs = np.take_along_axis(x, order, axis=1)
    live = full & (xs[:, n - 1] != xs[:, -n])
    w = np.zeros_like(x)
    rows = np.arange(T)[:, None]
    w[rows, order[:, :n]] = -0.5 / n
    w[rows, order[:, -n:]] = 0.5 / n
    out[:, idx] = np.where(live[:, None], w, 0.0)
    return out


def _bxs(cache, dom, p):
    """Basis-momentum (Boons and Prado 2019), ranked: each root's characteristic is the change over ``window`` rows
    of its first-against-second contract spread (the panel's ``<root>_M1M2`` column: same-contract log returns of
    M1 minus M2, so the change is M1's momentum minus M2's). ``spreads`` selects the spread columns in the same
    order as ``assets`` selects the roots; positions are taken on the roots, ranked as in ``_xs``."""
    cum = cache.get(dom, "cum")
    T, A = cum.shape
    idx = np.flatnonzero(_cols(cache, p["assets"], A))
    sidx = np.flatnonzero(_cols(cache, p["spreads"], A))
    n, W, L = int(p["n_long"]), int(p["window"]), int(p["lookback"])
    out = np.zeros((T, A))
    if _vendor(cache):                                    # pair each root with its own spread column by name
        names = [m.root for m in cache.panel.meta[dom]]
        col = {M1M2_ROOT.get(names[j], names[j][:-len("_M1M2")]): j for j in sidx}
        try:
            sidx = np.array([col[names[i]] for i in idx], dtype=int)
        except KeyError as e:
            raise PanelIndexError(f"basis-momentum: no spread column {e} for a selected root") from None
    if 2 * n > idx.size or sidx.size != idx.size:
        if _vendor(cache):
            raise PanelIndexError(f"basis-momentum needs one spread per root and {2 * n} roots")
        return out
    sp = cum[:, sidx]
    c = np.full_like(sp, np.nan)
    c[W:] = sp[W:] - sp[:-W]
    x = np.full_like(c, np.nan)
    cs = np.concatenate([np.zeros((1, idx.size)), np.cumsum(np.nan_to_num(c), axis=0)])
    bad = np.concatenate([np.zeros((1, idx.size)), np.cumsum(~np.isfinite(c), axis=0)])
    t = np.arange(L - 1, T)
    x[t] = np.where(bad[t + 1] - bad[t + 1 - L] == 0, (cs[t + 1] - cs[t + 1 - L]) / L, np.nan)
    full = np.isfinite(x).all(axis=1)
    order = np.argsort(np.where(np.isfinite(x), x, 0.0), axis=1, kind="stable")
    xs = np.take_along_axis(x, order, axis=1)
    live = full & (xs[:, n - 1] != xs[:, -n])
    w = np.zeros_like(x)
    rows = np.arange(T)[:, None]
    w[rows, order[:, :n]] = -0.5 / n
    w[rows, order[:, -n:]] = 0.5 / n
    out[:, idx] = np.where(live[:, None], w, 0.0)
    return out


_LB = TP.MAX_LOOKBACK - 1
BASISMOM_WINDOW = 252                       # 12 months, as Boons and Prado (2019)
M1M2_ROOT = {"CO_M1M2": "B"}                # a spread column whose root is not its prefix (Brent is root B)
# Domains a driver or basket may come from: HTE's synthetic domains plus chat 03's vendor-only equity domain.
DRIVER_DOMAINS = tuple(dict.fromkeys((*D.DOMAINS, "equity")))
TEMPLATES = {
    "fam_window": TP.Template(
        "fam_window", 3, {"name": "chat-02 calendar window", "mechanism": "a family's dated window (catalogue)",
                          "sign": "+", "density": "sparse"},
        {"anchor": ("choice", WINDOW_ANCHORS), "entry_sessions": ("int", 0, 60), "exit_offset": ("int", 0, 60),
         "reversal_sessions": ("int", 0, 60), "assets": ("int", 1, MASK_MAX)},
        lambda p: 1, _window, lambda p: [("cum", {})]),
    "fam_lead": TP.Template(
        "fam_lead", 4, {"name": "chat-02 cross-asset lead", "mechanism": "a family's driver change (catalogue)",
                        "sign": "+", "density": "dense"},
        {"driver_domain": ("choice", DRIVER_DOMAINS), "driver": ("int", 0, 63), "lookback": ("int", 1, _LB),
         "threshold": ("float", 0.0, 1.0), "assets": ("int", 1, MASK_MAX)},
        lambda p: p["lookback"] + 1, _lead, lambda p: [("cum", {})]),
    "fam_spread": TP.Template(
        "fam_spread", 2, {"name": "chat-02 log-spread reversion", "mechanism": "a family's two-leg spread (catalogue)",
                          "sign": "+", "density": "dense"},
        {"a": ("int", 0, 63), "b": ("int", 0, 63), "wa": ("float", -20.0, 20.0), "wb": ("float", -20.0, 20.0),
         "lookback": ("int", 3, _LB), "threshold": ("float", 0.0, 5.0)},
        lambda p: p["lookback"] + 1, _spread, lambda p: [("cum", {})]),
}
def _ptd_basket(cache, dom_traded, dom, mask, period, T):
    """Equal-weight period-to-date log return of the ``mask`` roots of ``dom`` (columns.py: mtd/qtd), aligned to
    the traded domain's rows (driver_shift). NaN if any root is NaN or the mask is empty."""
    out = np.full(T, np.nan)
    if dom not in cache.panel.domains():
        if _vendor(cache):
            raise PanelIndexError(f"the panel has no domain {dom}")
        return out
    cum = cache.get(dom, "cum")
    A = cum.shape[1]
    on = _cols(cache, mask, A)
    if not on.any():
        return out
    if cum.shape[0] != T:
        raise PanelIndexError(f"domain {dom} has {cum.shape[0]} rows, {dom_traded} has {T}")
    days, _, _ = _calendar(cache, T)
    lab = np.array([(d.year, (d.month - 1) // 3 if period == "Q" else d.month - 1) for d in days])
    lab = lab[:, 0] * 12 + lab[:, 1]
    x = cum[:, on]
    ptd = np.full(x.shape, np.nan)
    last = None
    for t in range(T):
        if t > 0 and lab[t] != lab[t - 1]:
            last = t - 1
        if last is not None:
            ptd[t] = x[t] - x[last]
    b = ptd.mean(axis=1)                                   # NaN if any root is NaN
    d = driver_shift(cache, dom, dom_traded)
    out[d:] = b[: T - d]
    return out


def _signed(cache, dom, p):
    """signed_window (manhattan.families.kinds): in each window around a rule anchor, hold the sign of the driver
    as known at the close before the window's first session. Driver: the mean over ``lookback`` rows of
    plus-basket minus minus-basket period-to-date log returns."""
    cum = cache.get(dom, "cum")
    T, A = cum.shape
    days, cal, at = _calendar(cache, T)
    drv = (_ptd_basket(cache, dom, p["plus_domain"], p["plus_mask"], p["period"], T)
           - _ptd_basket(cache, dom, p["minus_domain"], p["minus_mask"], p["period"], T))
    L = int(p["lookback"])
    lvl = np.full(T, np.nan)
    if T >= L:
        from numpy.lib.stride_tricks import sliding_window_view
        lvl[L - 1:] = sliding_window_view(drv, L).mean(axis=-1)
    rows = np.zeros(T)
    ent, ex, thr = int(p["entry_sessions"]), int(p["exit_offset"]), float(p["threshold"])
    for a in K.anchors(p["anchor"], cal, days[0], days[-1]):
        i = at.get(a)
        if i is None:
            continue
        lo, hi = i - ent, min(i + ex, T - 1)
        first = lo - 1
        if first < 0:
            continue
        v = lvl[first]
        if not np.isfinite(v) or abs(v) <= thr:
            continue
        rows[lo:hi + 1] = np.sign(v)
    return rows[:, None] * _signs(cache, p["assets"], A)[None, :]


def obs_transform(value, period, age, how: str, L: int, max_age: float) -> np.ndarray:
    """``manhattan.families.kinds.transform`` over the *observations* of a declared series as known at each row (chat
    03's ``panel.declared``: per row the latest known value, its period and its age in days).

    One vintage (chat 01's review F6, decided): every observation, the current one included, enters with its
    **first-published** value, the value at the first row where its period was known. A later revision of a period
    already seen never moves the transform. A new observation starts where the period differs from the last *known*
    period (review F7: a row with nothing known does not start one). NaN where too few observations are known or
    the latest is older than ``max_age`` days (fail closed).

    Gap break (chat 04's K4): where the series went stale (its latest value older than ``max_age``, or nothing known)
    before a new observation arrived, a new segment starts, and no window (the L observations of level and z-score,
    or the pair of change) reaches across it: the first post-gap rows are NaN until L fresh observations exist."""
    value, period, age = (np.asarray(x, float) for x in (value, period, age))
    T = value.size
    known = np.isfinite(value) & np.isfinite(period)
    kp = np.where(known, period, np.nan)
    idx = np.where(known, np.arange(T), -1)
    last = np.maximum.accumulate(idx)                        # last known row at or before t
    prev_last = np.concatenate([[-1], last[:-1]])            # last known row strictly before t
    prev_p = np.where(prev_last >= 0, kp[np.maximum(prev_last, 0)], np.nan)
    new = known & ~(prev_p == period)
    k = np.cumsum(new) - 1                                   # observation index at each row (-1: none yet)
    first = value[new]                                       # first-published value of each observation
    n = first.size
    out = np.full(T, np.nan)
    if n == 0:
        return out
    rows = np.flatnonzero(new)                               # the row where each observation first appears
    before = np.maximum(rows - 1, 0)
    gap = (rows > 0) & (~known[before] | ~(age[before] <= max_age))
    gap[0] = False
    seg_start = np.maximum.accumulate(np.where(gap, np.arange(n), 0))   # first observation of each one's segment
    c1 = np.concatenate([[0.0], np.cumsum(first)])
    c2 = np.concatenate([[0.0], np.cumsum(first * first)])
    ok = known & (k >= 0) & (age <= max_age)
    kk = np.where(ok, k, 0)
    cur = first[kk]                                          # the current observation, first-published too
    start = seg_start[kk]
    if how == "level":
        ok &= kk + 1 - L >= start
        lo = np.maximum(kk + 1 - L, 0)
        s = c1[kk] - c1[lo] + cur                            # observations kk-L+1 .. kk (first-published)
        out[ok] = (s / L)[ok]
    elif how == "change":
        ok &= kk - L >= start
        prev = first[np.maximum(kk - L, 0)]
        out[ok] = (cur - prev)[ok]
    elif how == "zscore":
        ok &= kk + 1 - L >= start
        lo = np.maximum(kk + 1 - L, 0)
        s1 = c1[kk] - c1[lo] + cur
        s2 = c2[kk] - c2[lo] + cur * cur
        m = s1 / L
        var = np.maximum(s2 / L - m * m, 0.0) * L / max(L - 1, 1)
        with np.errstate(invalid="ignore", divide="ignore"):
            z = (cur - m) / np.sqrt(var)
        ok &= np.isfinite(z) & (var > 0)
        out[ok] = z[ok]
    else:
        raise ValueError(f"unknown transform {how!r}")
    return out


def _declared(cache, name: str):
    """``panel.declared(name)`` (chat 03, PR #124), or None on an HTE synthetic panel from before it (flat).
    A vendor panel without it, or without the name, raises."""
    fn = getattr(cache.panel, "declared", None)
    if fn is None:
        if _vendor(cache):
            raise PanelIndexError("the panel serves no declared series (manhattan.hte.declared)")
        return None
    return fn(name)


def _rolling_corr(a: np.ndarray, b: np.ndarray, W: int) -> np.ndarray:
    """Pearson correlation of a and b over rows t-W+1 .. t; NaN unless all W pairs are present."""
    T = a.size
    out = np.full(T, np.nan)
    for t in range(W - 1, T):
        x, y = a[t - W + 1: t + 1], b[t - W + 1: t + 1]
        if np.isfinite(x).all() and np.isfinite(y).all():
            xm, ym = x - x.mean(), y - y.mean()
            d = math.sqrt((xm * xm).sum() * (ym * ym).sum())
            out[t] = (xm * ym).sum() / d if d > 0 else np.nan
    return out


def _series_arrays(cache, dom, name: str, col: int, T: int):
    """(value, period, age_days) of one entry's series, or None (flat) on an HTE synthetic panel without the view.
    ``feat:`` names are the panel's own feature views, one observation per row."""
    if name.startswith("feat:"):
        try:
            if name.startswith("feat:derived:"):
                v = np.asarray(cache.get(dom, "derived", col=name.split(":", 2)[2]), float)
                v = v if v.ndim == 1 else v[:, 0]
            elif name.startswith("feat:view:"):          # chat 03's per-column fx views (volbeta, downbeta)
                v = np.asarray(cache.get(dom, name.split(":", 2)[2]), float)[:, col]
            elif name == "feat:holiday_ret":
                v = np.asarray(cache.get(dom, "holiday_ret", calendar=HOLIDAY_CALENDAR), float)[:, col]
            elif name.startswith("feat:corr:"):           # columns.py corr63_ES_TY: each leg at its own shift
                spec, W = name.split(":")[2], int(name.split(":")[3])
                rets = []
                for k, part in enumerate(spec.split(",")):
                    r2, d2 = part.split("@")
                    if d2 not in cache.panel.domains():
                        raise KeyError(d2)
                    c2 = cache.get(d2, "cum")
                    roots = [m.root for m in cache.panel.meta[d2]] if _vendor(cache) else None
                    j = roots.index(r2) if roots is not None else min(k, c2.shape[1] - 1)
                    sh = driver_shift(cache, d2, dom)
                    leg = np.full(T, np.nan)
                    leg[sh:] = c2[: T - sh, j]
                    r = np.full(T, np.nan)
                    r[1:] = leg[1:] - leg[:-1]
                    rets.append(r)
                v = _rolling_corr(rets[0], rets[1], W)
            elif name.startswith("feat:mlin:"):           # roots of several domains, each with its own shift
                v = np.zeros(T)
                for k, part in enumerate(name.split(":", 2)[2].split(",")):
                    rd, wgt = part.split("*")
                    r2, d2 = rd.split("@")
                    if d2 not in cache.panel.domains():
                        raise KeyError(d2)
                    c2 = cache.get(d2, "cum")
                    roots = [m.root for m in cache.panel.meta[d2]] if _vendor(cache) else None
                    j = roots.index(r2) if roots is not None else min(k, c2.shape[1] - 1)
                    sh = driver_shift(cache, d2, dom)
                    leg = np.full(T, np.nan)
                    leg[sh:] = c2[: T - sh, j]
                    v = v + float(wgt) * leg
            elif name.startswith(("feat:diff:", "feat:lin:")):
                kind, d2, spec = name.split(":", 3)[1:]
                legs = ([(spec.split(":")[0], 1.0), (spec.split(":")[1], -1.0)] if kind == "diff" else
                        [(x.split("*")[0], float(x.split("*")[1])) for x in spec.split(",")])
                if d2 not in cache.panel.domains():
                    raise KeyError(d2)
                c2 = cache.get(d2, "cum")
                roots = [m.root for m in cache.panel.meta[d2]] if _vendor(cache) else None
                acc = np.zeros(c2.shape[0])
                for k, (r2, wgt) in enumerate(legs):
                    j = roots.index(r2) if roots is not None else min(k, c2.shape[1] - 1)
                    acc = acc + wgt * c2[:, j]
                sh = driver_shift(cache, d2, dom)
                v = np.full(T, np.nan)
                v[sh:] = acc[: T - sh]
            else:
                _, _, d2, r2 = name.split(":", 3)
                if d2 not in cache.panel.domains():
                    raise KeyError(d2)
                c2 = cache.get(d2, "cum")
                roots = [m.root for m in cache.panel.meta[d2]] if _vendor(cache) else None
                j = roots.index(r2) if roots is not None else min(col, c2.shape[1] - 1)
                sh = driver_shift(cache, d2, dom)
                v = np.full(T, np.nan)
                v[sh:] = c2[: T - sh, j]
        except (KeyError, AttributeError, TypeError):
            if _vendor(cache):
                raise
            return None
        return v[:T], np.arange(T, dtype=float), np.zeros(T)
    d = _declared(cache, name)
    if d is None:
        return None
    per = d["period"][:T] if "period" in d else np.arange(T) - np.asarray(d["rows_since"], float)[:T]
    return np.asarray(d["value"], float)[:T], np.asarray(per, float), np.asarray(d["age_days"], float)[:T]


def _series(cache, dom, p):
    """series_ts / spread_ts on declared series: for each entry ``ROOT=name@weight`` of ``p["series"]`` the root's
    position is ``weight`` x the sign of the transform where its magnitude passes the threshold (kinds.series_ts /
    kinds.spread_ts). Roots are found by name on a vendor panel (``meta``); on a synthetic panel the j-th entry is
    column j."""
    cum = cache.get(dom, "cum")
    T, A = cum.shape
    out = np.zeros((T, A))
    roots = [m.root for m in cache.panel.meta[dom]] if _vendor(cache) else None
    cache_x = {}
    for j, entry in enumerate(p["series"].split("|")):
        root, rest = entry.split("=", 1)
        name, w = rest.rsplit("@", 1)
        if roots is not None:
            if root not in roots:
                raise PanelIndexError(f"root {root} is not in domain {dom}")
            col = roots.index(root)
        else:
            if j >= A:
                continue
            col = j
        key = (name, col) if name.startswith("feat:") else name
        if key not in cache_x:
            arr = _series_arrays(cache, dom, name, col, T)
            if arr is None:
                cache_x[key] = None
            else:
                x = obs_transform(arr[0], arr[1], arr[2], p["transform"], int(p["lookback"]),
                                  float(p["max_age_days"]))
                with np.errstate(invalid="ignore"):
                    cache_x[key] = np.where(np.isfinite(x) & (np.abs(x) > float(p["threshold"])), np.sign(x), 0.0)
        g = cache_x[key]
        if g is not None:
            out[:, col] += float(w) * g
    return out


def _xsd(cache, dom, p):
    """series_xs on declared series: rank the roots of ``p["series"]`` on the observation transform of each one's
    series; long the top ``n_long`` and short the bottom ``n_long`` (0.5/n each), flat unless the whole
    cross-section is known and the legs differ (kinds.series_xs)."""
    cum = cache.get(dom, "cum")
    T, A = cum.shape
    out = np.zeros((T, A))
    roots = [m.root for m in cache.panel.meta[dom]] if _vendor(cache) else None
    cols, xs = [], []
    for j, entry in enumerate(p["series"].split("|")):
        root, rest = entry.split("=", 1)
        name, sgn = rest.rsplit("@", 1)
        if roots is not None:
            if root not in roots:
                raise PanelIndexError(f"root {root} is not in domain {dom}")
            col = roots.index(root)
        elif j < A:
            col = j
        else:
            continue
        arr = _series_arrays(cache, dom, name, col, T)
        if arr is None:
            return out
        cols.append(col)
        # the entry's sign (chat 03's sign_vs_panel, +1 today) orients each series to what the panel holds long
        xs.append(float(np.sign(float(sgn))) * obs_transform(arr[0], arr[1], arr[2], p["transform"],
                                                            int(p["lookback"]), float(p["max_age_days"])))
    n = int(p["n_long"])
    if 2 * n > len(cols):
        return out
    x = np.stack(xs, axis=1)
    full = np.isfinite(x).all(axis=1)
    order = np.argsort(np.where(np.isfinite(x), x, 0.0), axis=1, kind="stable")
    xsrt = np.take_along_axis(x, order, axis=1)
    live = full & (xsrt[:, n - 1] != xsrt[:, -n])
    w = np.zeros_like(x)
    rows = np.arange(T)[:, None]
    w[rows, order[:, :n]] = -0.5 / n
    w[rows, order[:, -n:]] = 0.5 / n
    out[:, cols] = np.where(live[:, None], w, 0.0)
    return out


def _recwin(cache, dom, p):
    """scheduled_window on a record calendar served as chat 03's event array: +1 on rows from ``entry_sessions``
    before an anchor (``rows_to_next``: known future anchors only) to ``exit_offset`` after it (``rows_since``, 0 on
    the anchor's row), then -1 for ``reversal_sessions`` rows (as fam_window does for rule anchors)."""
    cum = cache.get(dom, "cum")
    T, A = cum.shape
    out = np.zeros((T, A))
    ent, ex, rev = int(p["entry_sessions"]), int(p["exit_offset"]), int(p["reversal_sessions"])
    if p["calendar"] == "feat:notice":                      # per-root first notice days (contract data, chat 03)
        try:
            rn = np.asarray(cache.get(dom, "rows_to_notice"), float)[:T]
            rs = np.asarray(cache.get(dom, "rows_since_notice"), float)[:T]
        except (KeyError, AttributeError):
            if _vendor(cache):
                raise
            return out
        with np.errstate(invalid="ignore"):
            hold = (np.isfinite(rn) & (rn >= 1) & (rn <= ent)) | (np.isfinite(rs) & (rs >= 0) & (rs <= ex))
            back = np.isfinite(rs) & (rs > ex) & (rs <= ex + rev) & ~hold
        return np.where(hold, 1.0, np.where(back, -1.0, 0.0)) * _signs(cache, p["assets"], A)[None, :]
    if not str(p["calendar"]).startswith("event:"):         # ROOT=name|ROOT=name: each column its own calendar
        roots = [m.root for m in cache.panel.meta[dom]] if _vendor(cache) else None
        sel = _signs(cache, p["assets"], A)
        for j, part in enumerate(p["calendar"].split("|")):
            root, name = part.split("=", 1)
            if roots is not None:
                if root not in roots:
                    raise PanelIndexError(f"root {root} is not in domain {dom}")
                col = roots.index(root)
            elif j < A:
                col = j
            else:
                continue
            d = _declared(cache, name)
            if d is None:
                continue
            out[:, col] = _recwin_rows(d, T, ent, ex, rev) * sel[col]
        return out
    d = _declared(cache, p["calendar"])
    if d is None:
        return out
    return _recwin_rows(d, T, ent, ex, rev)[:, None] * _signs(cache, p["assets"], A)[None, :]


def _recwin_rows(d, T, ent, ex, rev):
    rs = np.asarray(d["rows_since"], float)[:T]
    rn = np.asarray(d["rows_to_next"], float)[:T]
    with np.errstate(invalid="ignore"):
        hold = (np.isfinite(rn) & (rn >= 1) & (rn <= ent)) | (np.isfinite(rs) & (rs >= 0) & (rs <= ex))
        back = np.isfinite(rs) & (rs > ex) & (rs <= ex + rev) & ~hold
    return np.where(hold, 1.0, np.where(back, -1.0, 0.0))


def _attr_calendar(name: str, key: str | None, by_root: dict) -> str:
    """The fam_recwin calendar of an attribute-keyed record calendar: ``name@key=v`` when every root has the same
    entity, else ``ROOT=name@key=v|...`` (sorted by root), so each column reads only its own entity's dates. With
    ``key`` None each value is a whole filter (``window=kc_frost,edge=end``: every pair must match, chat 03)."""
    flt = {r: (f"{key}={v}" if key else v) for r, v in by_root.items()}
    vals = set(flt.values())
    if len(vals) == 1:
        return f"{name}@{vals.pop()}"
    return "|".join(f"{r}={name}@{v}" for r, v in sorted(flt.items()))


def _attr_calendar_choices() -> set:
    """Every calendar value RECORD_ATTR can produce under the rehearsal and draft root maps (template choices)."""
    from itertools import combinations
    out = set()
    for cal, (key, ent) in RECORD_ATTR.items():
        if cal not in CALENDARS:
            continue
        for rm in (REHEARSAL_ROOT_MAP, DRAFT_NORGATE_ROOTS):
            labs = [lab for lab in ent if lab in rm]
            for k in range(1, len(labs) + 1):
                for sub in combinations(labs, k):
                    out.add(_attr_calendar(CALENDARS[cal], key, {rm[lab]: ent[lab] for lab in sub}))
    return out


CALENDAR_CHOICES = tuple(sorted(set(CALENDAR_CHOICES) | _attr_calendar_choices()))


def _event(cache, dom, p):
    """event_window on chat 03's declared event arrays: for each entry ``ROOT=event name@w`` hold
    ``w x sign(value)`` (the event's direction attribute; 1 without one) on rows with
    ``entry_delay <= rows_since < entry_delay + hold`` of the latest known event. With ``anchor`` availability (every
    event_window family) the count and the direction are chat 03's ``rows_since_known`` / ``value_known``: from the
    day the event became known; ``event_date`` reads ``rows_since`` / ``value``. ``direction_filter`` keeps only
    events of that direction and ``constant_value`` enters them with +1 (columns.EVENT_RULES, pinned); an entry's
    weight -1 is a declared price-quote convention (quote_convention)."""
    cum = cache.get(dom, "cum")
    T, A = cum.shape
    out = np.zeros((T, A))
    roots = [m.root for m in cache.panel.meta[dom]] if _vendor(cache) else None
    e0, hold = int(p["entry_delay_sessions"]), int(p["hold_sessions"])
    for j, entry in enumerate(p["events"].split("|")):
        root, rest = entry.split("=", 1)
        name, w = rest.rsplit("@", 1)
        if roots is not None:
            if root not in roots:
                raise PanelIndexError(f"root {root} is not in domain {dom}")
            col = roots.index(root)
        elif j < A:
            col = j
        else:
            continue
        d = _declared(cache, name)
        if d is None:
            continue
        known = p["anchor"] == "availability" and "rows_since_known" in d
        rs = np.asarray(d["rows_since_known" if known else "rows_since"], float)[:T]
        val = np.asarray(d["value_known" if known else "value"], float)[:T]
        live = np.isfinite(rs) & np.isfinite(val) & (rs >= e0) & (rs < e0 + hold)
        sgn = np.sign(val)
        if int(p["direction_filter"]):                    # only events of that direction (e.g. downgrades, -1)
            live &= sgn == int(p["direction_filter"])
        if int(p["constant_value"]):                      # enter with +1 whatever the direction
            sgn = np.ones_like(sgn)
        out[:, col] += float(w) * np.where(live, sgn, 0.0)
    return out


def _own(cache, dom, p):
    """series_ts on each root's own characteristic: +1/-1 where the transform's magnitude exceeds the threshold."""
    cum = cache.get(dom, "cum")
    T, A = cum.shape
    on = _cols(cache, p["assets"], A)
    idx = np.flatnonzero(on)
    out = np.zeros((T, A))
    if idx.size == 0:
        return out
    c = _view_or_characteristic(cache, dom, idx, cum, p)
    L = int(p["lookback"])
    x = np.full_like(c, np.nan)
    if p["transform"] == "level":
        cs = np.concatenate([np.zeros((1, idx.size)), np.cumsum(np.nan_to_num(c), axis=0)])
        bad = np.concatenate([np.zeros((1, idx.size)), np.cumsum(~np.isfinite(c), axis=0)])
        t = np.arange(L - 1, T)
        x[t] = np.where(bad[t + 1] - bad[t + 1 - L] == 0, (cs[t + 1] - cs[t + 1 - L]) / L, np.nan)
    else:
        x[L:] = c[L:] - c[:-L]
    with np.errstate(invalid="ignore"):
        g = np.where(np.isfinite(x) & (np.abs(x) > float(p["threshold"])), np.sign(x), 0.0)
    out[:, idx] = g
    return out


TEMPLATES["fam_own"] = TP.Template(
    "fam_own", 3, {"name": "chat-02 own-characteristic signal", "mechanism": "a family's per-root characteristic "
                   "(catalogue)", "sign": "+", "density": "dense"},
    {"char": ("choice", ("rvol", "streak", "abvol", "lowvol", "cover", "view:limit")), "window": ("int", 1, _LB), "transform": ("choice", ("level", "change")),
     "lookback": ("int", 1, _LB), "threshold": ("float", 0.0, 100.0), "assets": ("int", 1, MASK_MAX)},
    lambda p: p["window"] + p["lookback"] + 1, _own, lambda p: [("cum", {})])
TEMPLATES["fam_series"] = TP.Template(
    "fam_series", 2, {"name": "chat-02 declared-series signal", "mechanism": "a family's declared series "
                      "(catalogue)", "sign": "+", "density": "dense"},
    {"series": ("choice", SERIES_SETS), "transform": ("choice", ("level", "change", "zscore")),
     "lookback": ("int", 1, 520), "threshold": ("float", 0.0, 1e9), "max_age_days": ("int", 0, 3660)},
    lambda p: 1, _series, lambda p: [("cum", {})])
TEMPLATES["fam_recwin"] = TP.Template(
    "fam_recwin", 1, {"name": "chat-02 record-calendar window", "mechanism": "a family's dated window on a record "
                      "calendar (catalogue)", "sign": "+", "density": "sparse"},
    {"calendar": ("choice", CALENDAR_CHOICES), "entry_sessions": ("int", 0, 60), "exit_offset": ("int", 0, 60),
     "reversal_sessions": ("int", 0, 60), "assets": ("int", 1, MASK_MAX)},
    lambda p: 1, _recwin, lambda p: [("cum", {})])
TEMPLATES["fam_xsd"] = TP.Template(
    "fam_xsd", 2, {"name": "chat-02 declared cross-section", "mechanism": "a family's ranked declared series "
                   "(catalogue)", "sign": "+", "density": "dense"},
    {"series": ("choice", SERIES_SETS), "transform": ("choice", ("level", "change", "zscore")),
     "lookback": ("int", 1, 520), "n_long": ("int", 1, 15), "max_age_days": ("int", 0, 3660)},
    lambda p: 1, _xsd, lambda p: [("cum", {})])
TEMPLATES["fam_event"] = TP.Template(
    "fam_event", 3, {"name": "chat-02 event window", "mechanism": "a family's dated events (catalogue)",
                     "sign": "+", "density": "sparse"},
    {"events": ("choice", EVENT_SETS), "anchor": ("choice", ("availability", "event_date")),
     "direction_filter": ("choice", (0, -1, 1)), "constant_value": ("choice", (0, 1)),
     "entry_delay_sessions": ("int", 0, 60), "hold_sessions": ("int", 1, 250)},
    lambda p: 1, _event, lambda p: [("cum", {})])
TEMPLATES["fam_signed"] = TP.Template(
    "fam_signed", 3, {"name": "chat-02 signed calendar window", "mechanism": "a family's window signed by a "
                      "period-to-date basket difference (catalogue)", "sign": "+", "density": "sparse"},
    {"anchor": ("choice", WINDOW_ANCHORS), "entry_sessions": ("int", 0, 60), "exit_offset": ("int", 0, 60),
     "lookback": ("int", 1, 60), "threshold": ("float", 0.0, 1.0), "period": ("choice", ("M", "Q")),
     "plus_domain": ("choice", DRIVER_DOMAINS), "plus_mask": ("int", 0, MASK_MAX),
     "minus_domain": ("choice", DRIVER_DOMAINS), "minus_mask": ("int", 0, MASK_MAX), "assets": ("int", 1, MASK_MAX)},
    lambda p: 70 + p["lookback"], _signed, lambda p: [("cum", {})])
TEMPLATES["fam_xs"] = TP.Template(
    "fam_xs", 4, {"name": "chat-02 cross-sectional characteristic", "mechanism": "a family's ranked characteristic "
                  "(catalogue)", "sign": "+", "density": "dense"},
    {"char": ("choice", ("skew", "w52", "beta", "turnover", "logoi", "cgo", "amihud", "view:inflbeta",
                         "view:downbeta", "resmom", "idvol", "coskew", "ret")), "window": ("int", 1, _LB), "transform": ("choice", ("level", "change")),
     "lookback": ("int", 1, _LB), "n_long": ("int", 1, 15), "assets": ("int", 1, MASK_MAX)},
    lambda p: p["window"] + p["lookback"], _xs, lambda p: [("cum", {})])
TEMPLATES["fam_bxs"] = TP.Template(
    "fam_bxs", 1, {"name": "chat-02 basis-momentum", "mechanism": "ranked momentum of the first-against-second "
                   "contract spread (catalogue)", "sign": "+", "density": "dense"},
    {"window": ("int", 21, _LB), "lookback": ("int", 1, _LB), "n_long": ("int", 1, 15),
     "assets": ("int", 1, MASK_MAX), "spreads": ("int", 1, MASK_MAX)},
    lambda p: p["window"] + p["lookback"], _bxs, lambda p: [("cum", {})])
for _t in TEMPLATES.values():
    TP.register(_t)


# ---------------------------------------------------------------- the converter

def _locate(layout: dict, root_map: dict, label: str):
    """(domain, column) of a catalogue label on the panel, or (None, reason)."""
    if label in UNMAPPED:
        return None, f"{label}: {UNMAPPED[label]}"
    root = root_map.get(label)
    if root is None:
        return None, f"instrument {label} has no root in the map (derived column, spread instrument or unmapped)"
    for dom, roots in layout.items():
        if root in roots:
            return (dom, list(roots).index(root)), None
    if root in NOT_IN_SUBSCRIPTION:
        return None, f"not in subscription: root {root} ({label}) is not carried by Norgate"
    if root in AWAITING_REEXPORT or set(SPREADS.get(root, ())) & AWAITING_REEXPORT:
        return None, f"awaiting re-export: root {root} is not in the 2026-11 export"
    return None, f"root {root} ({label}) is not in the panel"


def _mask(layout, root_map, instruments, dom):
    """The assets mask of a universe in ``dom``, or (None, reason)."""
    m = 0
    for ins in instruments:
        hit, why = _locate(layout, root_map, ins)
        if hit is None:
            return None, why
        if hit[0] != dom:
            return None, f"instrument {ins} is in panel domain {hit[0]}, not {dom}"
        if hit[1] > 52:
            return None, f"instrument {ins} is column {hit[1]}, past the 53-bit mask"
        m |= 1 << hit[1]
    return m, None


def _grid_and_template(h: dict, dom: str, layout: dict, root_map: dict, unis: dict, uni: str, fkey: str = ""):
    """(template, grid) for one hypothesis and universe, or (None, reason)."""
    sig, grid = h["signal"], h["grid"]
    mask, why = _mask(layout, root_map, unis[uni]["instruments"], dom)
    if why:
        return None, why
    kind = sig["kind"]
    if kind == "scheduled_window":
        a = sig.get("anchor", "")
        if a not in WINDOW_ANCHORS:
            dec = PARTIAL_CALENDARS.get(a)
            if dec and dec[0] == "block":
                return None, f"partial calendar {a}: {dec[1]}"
            if dec and dec[0] == "licensed":                      # the missing part is licensed: never servable
                return None, f"declared series unserved: licensed ({a}): {dec[1]}"
            name = CALENDARS.get(a)
            if name is not None and a == "record:cb_meeting_dates":     # the universe's own central bank
                banks = {CB_MEETING_BANK.get(i) for i in unis[uni]["instruments"]}
                if len(banks) != 1 or None in banks:
                    return None, f"cb_meeting_dates: no single central bank for {unis[uni]['instruments']}"
                name = f"{name}@bank={banks.pop()}"
            if name is not None and a in RECORD_ATTR:                       # each instrument its own entity
                key, ent = RECORD_ATTR[a]
                labs = unis[uni]["instruments"]
                if any(lab not in ent for lab in labs):
                    return None, f"{a}: no {key} for {[lab for lab in labs if lab not in ent]}"
                name = _attr_calendar(name, key, {root_map[lab]: ent[lab] for lab in labs})
            if name is None:
                x = _SERVED_DOC.get("calendars", {}).get(a, {})
                if x.get("reason") in STRUCTURAL_CALENDAR_REASONS:          # chat 03's structural blocks (53a97361)
                    return None, f"structural: record calendar {a} ({x['reason']}): never servable"
                why = f"{x.get('reason')}" if x else "not typed"
                return None, f"anchor {a} needs a record calendar or holidays (chat 03: {why})"
            return "fam_recwin", {"calendar": [name], "assets": [mask], "entry_sessions": grid["entry_sessions"],
                                  "exit_offset": grid["exit_offset"], "reversal_sessions": grid["reversal_sessions"]}
        return "fam_window", {"anchor": [a], "assets": [mask], "entry_sessions": grid["entry_sessions"],
                              "exit_offset": grid["exit_offset"], "reversal_sessions": grid["reversal_sessions"]}
    refs0 = _series_refs(h)
    one_h10_lead = refs0 is not None and sig.get("transform") == "change" and sig["kind"] == "series_ts" \
        and len(set(refs0[0].values())) == 1 and next(iter(refs0[0].values())).startswith(H10) \
        and next(iter(refs0[0].values())).count(":") == 1 \
        and next(iter(refs0[0].values())).split(":")[1] in root_map          # a currency: fam_lead on its spot
    one_driver_lead = refs0 is not None and sig.get("transform") == "change" and sig["kind"] == "series_ts" \
        and len(set(refs0[0].values())) == 1 and next(iter(refs0[0].values())).startswith(DRIVER) \
        and next(iter(refs0[0].values()))[len(DRIVER):] in root_map        # one root: fam_lead
    panel_ok = refs0 is not None and all(_driver_feature(r[len(DRIVER):], root_map) is not None
                                         for r in refs0[0].values() if r.startswith(DRIVER))
    # FX spot's own characteristics (h10_logfx:<char>:<ccy>, the same names as the futures panel's) are computed on
    # the fx panel by the templates, not read as declared series.
    spot_char = refs0 is not None and all(
        r.startswith(H10) and r.count(":") == 2 and r.split(":")[2] == lab
        and r.split(":")[1] in (XS_CHARS if sig["kind"] == "series_xs" else OWN_CHARS)
        and served_key(r, lab) not in DECLARED_NAMES
        and (served_key(r, lab) not in SERVED or spot_characteristic(served_key(r, lab)))    # chat 03's real name wins
        for lab, r in refs0[0].items())
    if refs0 is not None and not one_h10_lead and not one_driver_lead and panel_ok and not spot_char:
        entries, why = _entries(h, root_map, unis[uni]["instruments"])
        if entries is None:
            return None, why
        for lab in set(_series_refs(h)[0]) & set(unis[uni]["instruments"]):
            hit, why = _locate(layout, root_map, lab)
            if hit is None:
                return None, why
            if hit[0] != dom:
                return None, f"instrument {lab} is in panel domain {hit[0]}, not {dom}"
        held = {r for roots in layout.values() for r in roots}
        for col, need in NAMED_INPUTS.items():
            if f"feat:derived:{col}@" in entries and not set(need) <= held:
                miss = sorted(set(need) - held)
                if set(miss) <= AWAITING_REEXPORT:
                    return None, f"awaiting re-export: named column {col} reads {miss}"
                return None, f"named column {col} reads roots {miss} the panel does not hold"
        if entries not in SERIES_SETS:
            raise ConvertError(f"declared_sets.json is stale: {entries} (run write_series_sets)")
        if kind == "series_xs":
            N = len(entries.split("|"))
            ns = [v for v in grid["n_long"] if 2 * v <= N]
            if not ns:
                return None, "n_long exceeds half the universe"
            return "fam_xsd", {"series": [entries], "transform": [sig["transform"]],
                               "lookback": [v for v in grid["lookback"] if v >= 1], "n_long": ns,
                               "max_age_days": [int(v) for v in grid["max_age_days"]]}
        return "fam_series", {"series": [entries], "transform": [sig["transform"]],
                              "lookback": [v for v in grid["lookback"] if v >= 1],
                              "threshold": [float(v) for v in grid["threshold"]],
                              "max_age_days": [int(v) for v in grid["max_age_days"]]}
    if kind == "series_ts":
        own = {ref.split(":")[1] if ref.count(":") == 2 and ref.split(":")[2] == ins else None
               for ins, ref in sig["series"].items() if ref.startswith((DRIVER, H10))}
        if len(own) == 1 and len(sig["series"]) > 0 and next(iter(own)) in OWN_CHARS \
                and all(r.startswith((DRIVER, H10)) for r in sig["series"].values()):
            char, W = OWN_CHARS[next(iter(own))]
            if dom == "fx" and char in ACTIVITY_CHARS:
                return None, f"characteristic {char} needs volume or open interest; fx spot has neither"
            if char.startswith("view:") and char[5:] not in PANEL_VIEWS_SERVED:
                return None, f"series_ts on chat 03's feature view {char[5:]}: queued, not served yet"
            lbs = [v for v in grid["lookback"] if 1 <= v and W + v + 1 <= _LB + 1]
            if not lbs:
                return None, "every look-back exceeds the warm-up limit"
            return "fam_own", {"char": [char], "window": [W], "transform": [sig["transform"]], "lookback": lbs,
                               "threshold": [float(v) for v in grid["threshold"]], "assets": [mask]}
        drivers = set(sig["series"].values())
        one = next(iter(drivers))
        if sig.get("transform") != "change" or len(drivers) != 1 or not one.startswith((DRIVER, H10)):
            return None, "series_ts on a declared series other than one futures driver (needs capture: chat 03)"
        lab = one.split(":", 1)[1]          # h10_logfx:<ccy> is served by the panel's fx_spot series of <ccy>
        hit, why = _locate(layout, root_map, lab)
        if hit is None:
            return None, f"driver: {why}"
        lbs = [v for v in grid["lookback"] if 1 <= v <= _LB]
        if not lbs:
            return None, "every look-back exceeds the warm-up limit"
        return "fam_lead", {"driver_domain": [hit[0]], "driver": [hit[1]], "lookback": lbs,
                            "threshold": [float(x) for x in grid["threshold"]], "assets": [mask]}
    if kind == "spread_ts":
        drv = sig.get("driver", "")
        name = drv[len(DRIVER):] if drv.startswith(DRIVER) else drv
        if name in SPREAD_ALIASES:
            name = "_minus_".join(SPREAD_ALIASES[name])
        elif not drv.startswith(DRIVER):
            name = ""
        if sig.get("transform") != "zscore" or "_minus_" not in name:
            return None, "spread_ts on a declared series (needs capture: chat 03)"
        x, y = name.split("_minus_", 1)
        legs = sig["legs"]
        if set(legs) != {x, y}:
            return None, "spread legs are not the driver's two roots (three-leg or converted spreads)"
        (hx, wx), (hy, wy) = _locate(layout, root_map, x), _locate(layout, root_map, y)
        if hx is None or hy is None:
            return None, f"spread leg: {wx or wy}"
        if hx[0] != dom or hy[0] != dom:
            return None, "a spread leg is not in the hypothesis's panel domain"
        lbs = [v for v in grid["lookback"] if 3 <= v <= _LB]
        if not lbs:
            return None, "every look-back exceeds the warm-up limit"
        return "fam_spread", {"a": [hx[1]], "b": [hy[1]], "wa": [float(legs[x])], "wb": [float(legs[y])],
                              "lookback": lbs, "threshold": [float(v) for v in grid["threshold"]]}
    if kind == "event_window":
        entries, why = _event_entries(h, root_map, unis[uni]["instruments"])
        if entries is None:
            return None, why
        for lab in set(sig["instruments"].values()) & set(unis[uni]["instruments"]):
            hit, why = _locate(layout, root_map, lab)
            if hit is None:
                return None, why
            if hit[0] != dom:
                return None, f"instrument {lab} is in panel domain {hit[0]}, not {dom}"
        if entries not in EVENT_SETS:
            raise ConvertError(f"declared_sets.json is stale: {entries} (run write_series_sets)")
        rule = DC.EVENT_RULES.get(fkey, {})
        return "fam_event", {"events": [entries], "anchor": [sig.get("anchor_rule", "availability")],
                             "direction_filter": [int(rule.get("direction_filter", 0))],
                             "constant_value": [int(rule.get("constant_value", 0))],
                             "entry_delay_sessions": grid["entry_delay_sessions"],
                             "hold_sessions": grid["hold_sessions"]}
    if kind == "signed_window":
        a = sig.get("anchor", "")
        name = (sig.get("driver") or "")[len(DRIVER):] if (sig.get("driver") or "").startswith(DRIVER) else ""
        if name not in SIGNED_BASKETS:
            drv = sig.get("driver") or ""
            x = SERVED.get(drv) or {}
            if x.get("kind") == "unserved":                  # say why, so the coverage bucket is the right one
                return None, f"declared series unserved: {x.get('reason')} ({drv.split(':')[0]})"
            return None, "signed_window on a declared series (needs capture: chat 03)"
        if a not in WINDOW_ANCHORS:
            return None, f"anchor {a} needs a record calendar or holidays (chat 03 / 02-D12)"
        plus, minus, period = SIGNED_BASKETS[name]
        legs = {}
        for side, labs in (("plus", plus), ("minus", minus)):
            doms = set()
            m = 0
            for lab in labs:
                hit, why = _locate(layout, root_map, lab)
                if hit is None:
                    return None, f"driver leg: {why}"
                doms.add(hit[0])
                m |= 1 << hit[1]
            if len(doms) != 1:
                return None, "a driver basket spans two panel domains"
            legs[side] = (doms.pop(), m)
        lbs = [v for v in grid["lookback"] if 1 <= v <= 60]
        return "fam_signed", {"anchor": [a], "entry_sessions": grid["entry_sessions"],
                              "exit_offset": grid["exit_offset"], "lookback": lbs,
                              "threshold": [float(v) for v in grid["threshold"]], "period": [period],
                              "plus_domain": [legs["plus"][0]], "plus_mask": [legs["plus"][1]],
                              "minus_domain": [legs["minus"][0]], "minus_mask": [legs["minus"][1]],
                              "assets": [mask]}
    if kind == "series_xs":
        cols = set()
        for ins, ref in sig["series"].items():
            parts = ref.split(":")
            if len(parts) != 3 or parts[0] + ":" not in (DRIVER, H10) or parts[2] != ins:
                return None, "series_xs on a declared series (needs capture: chat 03)"
            cols.add(parts[1])
        if cols == {"basismom"}:                         # B7-F269: each root's own M1M2 spread column
            sp = []
            for ins in sig["series"]:
                hit, why = _locate(layout, root_map, f"{ins}_M1M2")
                if hit is None or hit[0] != dom:
                    return None, f"basis-momentum needs the {ins}_M1M2 spread on the {dom} panel ({why})"
                sp.append(hit[1])
            W = BASISMOM_WINDOW
            lbs = [v for v in grid["lookback"] if 1 <= v and W + v <= _LB + 1]
            ns = [v for v in grid["n_long"] if 2 * v <= len(sig["series"])]
            if not lbs or not ns:
                return None, "every look-back exceeds the warm-up limit"
            return "fam_bxs", {"window": [W], "lookback": lbs, "n_long": ns, "assets": [mask],
                               "spreads": [sum(1 << j for j in sp)]}
        if len(cols) != 1 or next(iter(cols)) not in XS_CHARS:
            return None, f"series_xs characteristic {sorted(cols)} needs volume, open interest or another input " \
                         "the panel template does not read yet"
        char, W = XS_CHARS[next(iter(cols))]
        if dom == "fx" and char in ACTIVITY_CHARS:
            return None, f"characteristic {char} needs volume or open interest; fx spot has neither"
        if char.startswith("view:") and char[5:] not in PANEL_VIEWS_SERVED:
            return None, f"series_xs on chat 03's feature view {char[5:]}: queued, not served yet"
        N = len(sig["series"])
        lbs = [v for v in grid["lookback"] if 1 <= v and W + v <= _LB + 1]
        ns = [v for v in grid["n_long"] if 2 * v <= N]
        if not lbs or not ns:
            return None, "every look-back exceeds the warm-up limit"
        return "fam_xs", {"char": [char], "window": [W], "transform": [sig["transform"]], "lookback": lbs,
                          "n_long": ns, "assets": [mask]}
    return None, f"signal kind {kind} has no HTE template yet"


# The served-subset rule (SR/1), fixed before any freeze and reading no returns (chat 02, 22 December). A
# hypothesis-universe blocked ONLY because some instruments can never be served (not in the Norgate subscription,
# or delisted) runs on the instruments that can, as a declared restricted variant, when
#   (a) its signal is separable by instrument (scheduled_window, event_window, series_ts, series_xs; never a
#       spread, whose legs are the hypothesis);
#   (b) at least two instruments and at least half of the universe remain (series_xs keeps n_long <= half);
#   (c) every dropped instrument is blocked for a permanent reason (a temporary one, such as the re-export, waits).
# The restricted universe is named by its content, "<universe>~SR1[-<dropped>]" (chat 04's W2): a new universe
# id, so its executables are new identities. Adopted into the census (02-D19): catalogue.build registers each
# ~SR1 hypothesis right after its parent, the servable set is fixed on POST_REEXPORT_LAYOUT, and convert's manifest
# records the rule, its hash and every (kept, dropped). Chat 04's review (docs/manhattan/SR1_REVIEW.md):
#   W1  no alias: a kept set equal to a universe the hypothesis already declares is not added, and convert refuses
#       a manifest with two converted rows on one HTE spec;
#   W2  retirement: if a dropped instrument becomes served (subscribed), the ~SR1 hypothesis leaves the census
#       before the next freeze and is never run beside the full universe (convert refuses it on such a panel);
#   W4  series_xs keeps at least three instruments (two would be a spread on the pair);
#   W5  permanence comes from the structured set NOT_IN_SUBSCRIPTION, never from a reason's text; a delisted
#       contract (LBS) is excluded (dropping a dead contract is a survivorship choice).
# 02-D26 (master, 2026-12-22): condition (c) also covers a member whose declared series chat 03 types
# "not_published" (NOT_PUBLISHED, structural): CFTC's TFF for SEK and NOK. 02-D27 (approved narrowly): also
# "no_pit_source" (published, but no point-in-time history and the master rejected the proxy: IP TH). Only these
# two reasons, and only as chat 03 types them; never "access refused".
SR1_DELISTED = frozenset({"LBS"})
SR1_PERMANENT_ROOTS = NOT_IN_SUBSCRIPTION - SR1_DELISTED
SR1_KINDS = ("scheduled_window", "event_window", "series_ts", "series_xs")
SR1_MIN_KEPT = {"series_xs": 3}


def _sr1_subset(h: dict, layout: dict, root_map: dict, instruments) -> tuple | None:
    """The served instruments of a universe under SR/1, or None when the rule does not apply."""
    kind = h["signal"]["kind"]
    if kind not in SR1_KINDS:
        return None
    keep, drop = [], []
    series = (h["signal"].get("series") or {}) if kind in ("series_ts", "series_xs") else {}
    for ins in instruments:
        hit, _ = _locate(layout, root_map, ins)
        if hit is not None and ins in series and served_key(series[ins], ins) in NOT_PUBLISHED:
            drop.append(ins)                              # 02-D26: its series is never published at the source
        elif hit is not None:
            keep.append(ins)
        elif ins not in UNMAPPED and root_map.get(ins) in SR1_PERMANENT_ROOTS:
            drop.append(ins)
        else:
            return None                                   # a temporary block: wait, do not restrict
    if not drop or len(keep) < SR1_MIN_KEPT.get(kind, 2) or 2 * len(keep) < len(instruments):
        return None
    return tuple(keep)


def convert(path: Path = LATEST, layout: dict = REHEARSAL_LAYOUT, root_map: dict = REHEARSAL_ROOT_MAP, *,
            density: str = "dense", keys=None, include_inherited: bool = True) -> tuple[list, dict]:
    """(HTE bundles, manifest) for every hypothesis of the catalogue (and the batches it inherits) that the panel
    can serve. ``keys`` limits the families converted. The manifest lists every hypothesis, converted or not."""
    from . import census as N
    doc = C.load(path)
    doc = N.merged(doc) if include_inherited else doc
    doc = C.with_density(doc, density)
    unis = doc["universes"]
    bundles, rows, links, formulas, view_decl = [], [], [], set(), set()
    for f in doc["families"]:
        if keys is not None and f["key"] not in keys:
            continue
        fam_spec = C.family_spec(f, f.get("_batch", doc["batch"]), doc.get("_parents"))
        af = S.spec_id(fam_spec)
        density_label = "sparse" if all(h["signal"]["kind"] == "scheduled_window" for h in f["hypotheses"]) else "dense"
        hfam = R.family(f"{f['key']} {af} {f['title']}", f["mechanism"].strip(), f["sign"], density_label)
        for h in C.live_hypotheses(f):
            hyp_spec = C.hypothesis_spec(fam_spec, h, doc)
            ah = S.spec_id(hyp_spec)
            dom = HTE_DOMAIN.get(h["domain"])
            if dom is None:
                rows.append({"key": f["key"], "family": af, "hypothesis": ah, "universe": h["universe"],
                             "hte_domain": None, "converted": False,
                             "reason": f"domain {h['domain']} has no HTE panel domain (no EM swap source, 03-D9)"})
                continue
            jobs = [(hyp_spec, ah, uni, unis, None) for uni in [h["universe"], *(h.get("alt_universes") or [])]]
            sr1_of = {}
            for u, kept in C.sr1_universes(h, doc):           # SR/1 (02-D19): right after the parent
                r_spec = C.sr1_spec(fam_spec, h, doc, u, kept, hyp_spec)
                u2 = r_spec["restricted"]["universe"]
                sr1_of[u] = u2
                jobs.append((r_spec, S.spec_id(r_spec), u2, {**unis, u2: {**unis[u], "instruments": list(kept)}},
                             {"rule": "SR/1", "parent": ah, "parent_universe": u, "kept": sorted(kept),
                              "dropped": r_spec["restricted"]["dropped"]}))
            for job_spec, ah, uni, unis_j, restricted in jobs:
                if f["key"] in C.LONG_HISTORY:                 # 02-D24: never in the HTE screen's input
                    rows.append({"key": f["key"], "family": af, "hypothesis": ah, "universe": uni, "hte_domain": dom,
                                 "converted": False, "reason": f"long-history engine: {C.LONG_HISTORY[f['key']]}"})
                    continue
                if f["key"] in DRIFT_HOLD:
                    rows.append({"key": f["key"], "family": af, "hypothesis": ah, "universe": uni, "hte_domain": dom,
                                 "converted": False, "reason": DRIFT_HOLD[f["key"]]})
                    continue
                tname, grid = _grid_and_template(h, dom, layout, root_map, unis_j, uni, f["key"])
                row = {"key": f["key"], "family": af, "hypothesis": ah, "universe": uni, "hte_domain": dom}
                if restricted:
                    row["restricted"] = restricted
                    ser = h["signal"].get("series") or {}
                    served = [x for x in restricted["dropped"] if _locate(layout, root_map, x)[0] is not None
                              and not (x in ser and served_key(ser[x], x) in NOT_PUBLISHED)]   # 02-D26
                    if served:                                 # W2: the full universe replaces it
                        tname, grid = None, (f"SR/1 retired: dropped {served} served on this panel; the full "
                                             "universe replaces the restricted one (never both)")
                elif uni in sr1_of:
                    row["sr1"] = sr1_of[uni]                   # W6: this universe runs restricted under SR/1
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
                view_decl.update(_view_declared(h, unis_j[uni]["instruments"], root_map))
                held = restricted["kept"] if restricted else unis_j[uni]["instruments"]
                rows.append({**row, "converted": True, "template": tname, "hte_spec": HID.full_hash(spec),
                             "row_keys": member_row_keys(h, held, dom, root_map),
                             "candidates": R.grid_size(spec)})
                links.append((spec, job_spec, uni))
                formulas.update(DC.used_by(h, unis_j[uni]["instruments"]))
    seen = {}
    for r in rows:                                          # W1: one strategy never counted twice
        if r["converted"]:
            if r["hte_spec"] in seen:
                raise ConvertError(f"duplicate HTE spec {r['hte_spec']}: {seen[r['hte_spec']]} and "
                                   f"{r['key']} {r['universe']}")
            seen[r["hte_spec"]] = f"{r['key']} {r['universe']}"
    manifest_links = links
    reasons = {}
    for r in rows:
        if not r["converted"]:
            reasons[r["reason"]] = reasons.get(r["reason"], 0) + 1
    manifest = {"source": str(path.name), "density": density, "rows": rows,
                "layout": {d: list(r) for d, r in layout.items()}, "template_modules": list(TEMPLATE_MODULES),
                "root_map": dict(sorted(root_map.items())), "root_map_sha256": root_map_sha256(root_map),
                "declared_names": sorted(set(_declared_names(bundles)) | view_decl),
                "needs_activity": any(c in ACTIVITY_CHARS for b in bundles
                                      if b.spec["template"] in ("fam_own", "fam_xs")
                                      for c in b.spec["grid"]["char"]),
                "converted_specs": sum(r["converted"] for r in rows),
                "families_converted": len({r["key"] for r in rows if r["converted"]}),
                "candidates": sum(r.get("candidates", 0) for r in rows),
                "not_converted": dict(sorted(reasons.items(), key=lambda kv: -kv[1]))}
    manifest["vintage_rule"] = VINTAGE_RULE
    manifest["vintage_exemption"] = list(VINTAGE_EXEMPTIONS)
    manifest["long_history"] = [{"key": k, "reason": why} for k, why in sorted(C.LONG_HISTORY.items())]
    manifest["retired"] = [{"key": k, "universe": u, "reason": why} for (k, u), why in sorted(C.RETIRED.items())]
    manifest["sr1"] = {"rule": C.SR1_RULE, "rule_sha256": hashlib.sha256(C.SR1_RULE.encode()).hexdigest(),
                       "restricted": [{"parent": r["restricted"]["parent"], "hypothesis": r["hypothesis"],
                                       "universe": r["universe"], "kept": r["restricted"]["kept"],
                                       "dropped": r["restricted"]["dropped"]}
                                      for r in rows if r.get("restricted")]}
    manifest["event_rules"] = {k: DC.event_rule_sha256(k) for k in sorted({r["key"] for r in rows if r["converted"]}
                                                                           & set(DC.EVENT_RULES))}
    manifest["formulas"] = {n: DC.entry_sha256(n) for n in sorted(formulas)}
    manifest["formulas_sha256"] = hashlib.sha256(json.dumps(manifest["formulas"], sort_keys=True).encode()).hexdigest()
    manifest["candidate_map"] = _candidate_map(manifest_links)
    return bundles, manifest


def member_row_keys(h: dict, instruments, dom: str, root_map: dict) -> list:
    """Every forward input a converted hypothesis-universe reads (chat 01's hte_members.json): its declared refs as
    chat 03 serves them (served_key) over the instruments it holds (an SR/1 member's kept list only), its record
    calendar (``record:<name>``), its event source (``event:<source>``), the declared inputs of the feature views
    it reads, and its price panel (``h10_fx_spot`` on fx, else ``norgate_panel``)."""
    sig = h["signal"]
    out = {"h10_fx_spot" if dom == "fx" else "norgate_panel"}
    for lab, ref in (sig.get("series") or {}).items():
        if lab in instruments and not ref.startswith(DRIVER):
            out.add(served_key(ref, lab))
    drv = sig.get("driver") or ""
    if drv and not drv.startswith(DRIVER):
        out.add(drv)
    a = sig.get("anchor") or ""
    if a.startswith("record:"):
        out.add(a)
    if sig["kind"] == "event_window" and sig.get("event_source"):
        out.add(f"event:{sig['event_source']}")
    out |= _view_declared(h, instruments, root_map)
    return sorted(out)


def _view_declared(h: dict, instruments, root_map: dict) -> set:
    """Declared names the feature views a hypothesis reads need on its instruments: chat 03's ``declared`` lists on
    the served answer, else VIEW_DECLARED for the panel's own views (inflbeta, limit)."""
    out = set()
    for lab, ref in (h["signal"].get("series") or {}).items():
        if lab not in instruments:
            continue
        x = SERVED.get(served_key(ref, lab)) or {}
        if x.get("declared") or x.get("declared_pre_publication"):
            out.update(x.get("declared") or [])
            out.update(x.get("declared_pre_publication") or [])
            continue
        p = ref.split(":")
        if ref.startswith(DRIVER) and len(p) == 3 and p[1] in PANEL_VIEWS_SERVED and p[1] in VIEW_DECLARED:
            root = root_map.get(lab)
            if root is not None:
                out.update(VIEW_DECLARED[p[1]](root))
    return out


def _declared_names(bundles) -> list:
    """The names chat 03's screen attaches with ``hte.declared`` (synthetic in rehearsal): series and event names
    the bundles read, and the holiday calendar behind the holiday_ret view. Feature views are not declared."""
    out = set()
    for b in bundles:
        t = b.spec["template"]
        if t == "fam_recwin":
            for c in b.spec["grid"]["calendar"]:
                if not c.startswith("feat:"):
                    out.update(x.split("=", 1)[1] if not x.startswith("event:") else x for x in c.split("|"))
            continue
        key = {"fam_series": "series", "fam_xsd": "series", "fam_event": "events"}.get(t)
        if not key:
            continue
        for v in b.spec["grid"][key]:
            for e in v.split("|"):
                name = e.rsplit("@", 1)[0].split("=", 1)[1]
                if name == "feat:holiday_ret":
                    out.add(HOLIDAY_CALENDAR)
                elif not name.startswith("feat:"):
                    out.add(name)
    return sorted(out)


# HTE's bindings against the campaign's (README, consistency audit R2-R4): cost multiplier c1 is the primary cost
# slot (chat 03's E11 at multiplier 1), c2 its x2 stress; sizing "equal" is EW. "unit_risk" has no m02-bind/1
# counterpart (VT10 = E7 is the primary sizing), so its candidates are HTE-only robustness runs.
HTE_COST = {"c1": "primary", "c2": "E11x2"}
HTE_SIZING = {"equal": "EW", "unit_risk": "HTE_UNIT_RISK"}


def _candidate_map(links) -> list:
    """Every HTE candidate (spec, grid point, cost, sizing) with its HTE candidate hash, the catalogue variants
    (``AV-``) it evaluates and their executables (``XB-``), so "register every executable before any read" can be
    checked (consistency audit R4). A catalogue parameter that HTE drops (``max_age_days`` on a price panel) makes
    one HTE point stand for several variants. ``campaign`` is true where the XB is one of m02-bind/1's."""
    out = []
    for spec, hyp, uni in links:
        sh = HID.full_hash(spec)
        grid = spec["grid"]
        by_point = {}
        for v in C.variant_specs(hyp):
            pt = v["point"]
            hp = {}
            for k, vals in grid.items():
                x = pt.get(k, vals[0] if len(vals) == 1 else None)
                if isinstance(x, int) and not isinstance(x, bool) and any(isinstance(y, float) for y in vals):
                    x = float(x)
                if x not in vals:
                    hp = None
                    break
                hp[k] = x
            if hp is not None:
                by_point.setdefault(json.dumps(hp, sort_keys=True), []).append(v)
        for key in sorted(by_point):
            params = json.loads(key)
            vh = HID.full_hash(R.variant_record(sh, params))
            vs = by_point[key]
            for c in spec["bindings"]["cost_model"]:
                for z in spec["bindings"]["sizing"]:
                    cost = hyp["primary_binding"]["cost_model_id"] if HTE_COST[c] == "primary" else HTE_COST[c]
                    xb = [C.binding_id(C.binding(v, uni, cost, HTE_SIZING[z])) for v in vs]
                    out.append({"hte_spec": sh, "params": params, "cost": c, "sizing": z,
                                "candidate": HID.full_hash(R.candidate_record(vh, c, z)),
                                "variants": [S.spec_id(v) for v in vs], "executables": xb,
                                "campaign": HTE_COST[c] == "primary" and z == "equal"})
    return out


_BUCKETS = (
    ("long-history engine", "long-history engine only (02-D24): history exceeds HTE's warm-up"),
    ("served latest-only", "declared series served latest-only (look-ahead; chat 04's audit A4)"),
    ("not in subscription", "not in the Norgate subscription (JB, ALI, AH, LBS)"),
    ("awaiting re-export", "awaiting re-export (US curve, CGB, FGBS; C, W, RC, XT, ZO, DC, OJ)"),
    ("is not in the panel", "root in the instrument draft, not in the export"),
    ("no HTE panel domain", "EM swaps: no HTE domain (03-D9)"),
    ("needs a record calendar", "record calendar or holiday anchor"),
    ("partial calendar", "record calendar served only in part (blocked by chat 02's judgement)"),
    ("no served name yet", "declared series without a served name yet (chat 03 mapping)"),
    ("unserved: manual_capture", "declared series unserved: manual capture"),
    ("unserved: licensed", "declared series unserved: licensed"),
    ("unserved: not_captured", "declared series unserved: not captured"),
    ("unserved: not_published", "declared series never published at source (CFTC: no TFF for SEK, NOK)"),
    ("unserved: no_pit_source", "declared series with no point-in-time source (02-D27)"),
    ("structural: record calendar", "record calendar structurally unservable (chat 03)"),
    ("unserved: no_free_fixing", "declared series unserved: no free fixing"),
    ("unserved: no_adapter", "declared series unserved: no adapter"),
    ("unserved: needs_definition", "declared series unserved: needs definition"),
    ("unserved: no_panel_domain", "declared series unserved: no panel domain (fx_risk_betas)"),
    ("served as runner_derived", "declared series served runner-side (crack, crush, pgm, fx_risk_betas): no template yet"),
    ("served as panel", "panel column or view (multi-driver H.10, holiday_ret): no template yet"),
    ("declared series", "declared non-price series (capture/vintages: chat 03)"),
    ("has no root in the map", "derived column, spread instrument or unmapped label"),
    ("ZQ2:", "ZQ2 (second fed funds contract: 03-D21)"),
    ("ES:", "ES (equity)"),
    ("spread legs are not", "three-leg or converted spread"),
    ("no served event name", "event_window without a served event name yet (chat 03 mapping)"),
    ("warm-up", "look-back above the warm-up limit"),
    ("named column", "runner-side named column whose input roots the panel lacks"),
    ("rejected proxy", "served proxy rejected by chat 02 (mechanism changes)"),
    ("drift:", "held: implemented signal drifts from the stated mechanism (decision pending)"),
    ("queued, not served yet", "chat 03 feature view queued (limit, inflbeta, commodity downbeta)"),
    ("series_xs characteristic", "series_xs on a characteristic needing volume, open interest or an outside factor"),
)


def bucket(reason: str) -> str:
    for key, label in _BUCKETS:
        if key in reason:
            return label
    return reason


def coverage(path: Path = LATEST, layout: dict = EXPORT_2026_11_LAYOUT, root_map: dict = DRAFT_NORGATE_ROOTS, *,
             density: str = "dense") -> dict:
    """Hypotheses, variants and campaign executables (``m02-bind/1``) the converter serves on ``layout``, against
    the catalogue's totals, with the unconverted ones by reason. A hypothesis counts once per universe: its
    variants and executables are split over its universes as the binding policy splits them."""
    from . import census as N
    _, man = convert(path, layout, root_map, density=density)
    doc = C.with_density(N.merged(C.load(path)), density)
    per = {}
    for b in C.build(doc):
        for hyp, vs in b.hypotheses:
            unis = hyp["bindings"]["universe_id"]
            n_exec = len(C.bindings_of(hyp, vs[0])) * len(vs) if vs else 0
            per[S.spec_id(hyp)] = (len(vs), n_exec // max(len(unis), 1), len(unis))
    tot = {"hypotheses": len(per), "variants": sum(v[0] for v in per.values()),
           "executables": sum(v[1] * v[2] for v in per.values())}
    ok = {"hypotheses": set(), "variants": 0, "executables": 0}
    by = {}
    for r in man["rows"]:
        v, e, U = per[r["hypothesis"]]
        if r["hte_domain"] is None:          # one row stands for all of the hypothesis's universes
            e *= U
        if r["converted"]:
            ok["hypotheses"].add(r["hypothesis"])
            ok["executables"] += e
            continue
        k = bucket(r["reason"])
        x = by.setdefault(k, {"hypothesis_universes": 0, "executables": 0})
        x["hypothesis_universes"] += 1
        x["executables"] += e
    # a hypothesis's variants count as converted when any of its universes converts
    ok["variants"] = sum(per[h][0] for h in ok["hypotheses"])
    conv = {"hypotheses": len(ok["hypotheses"]), "variants": ok["variants"], "executables": ok["executables"]}
    if conv["executables"] + sum(x["executables"] for x in by.values()) != tot["executables"]:
        raise ConvertError("coverage does not add up to the catalogue's executables")
    return {"density": density, "layout": {d: list(r) for d, r in layout.items()}, "total": tot, "converted": conv,
            "share": {k: conv[k] / tot[k] for k in tot}, "families_converted": man["families_converted"],
            "hte_candidates": man["candidates"], "hte_specs": man["converted_specs"],
            "not_converted": dict(sorted(by.items(), key=lambda kv: -kv[1]["executables"]))}


def coverage_markdown(cov: dict) -> str:
    t, c, s = cov["total"], cov["converted"], cov["share"]
    out = [f"| | total | convertible today | share |", "|---|---|---|---|"]
    for k in ("hypotheses", "variants", "executables"):
        out.append(f"| {k} | {t[k]:,} | {c[k]:,} | {s[k]:.1%} |")
    out += ["", f"{cov['families_converted']} families, {cov['hte_specs']} HTE specs, {cov['hte_candidates']:,} HTE "
            "candidates (HTE's own bindings: c1/c2 x equal/unit_risk).", "",
            "| not convertible: reason | hypothesis-universes | executables |", "|---|---|---|"]
    for k, x in cov["not_converted"].items():
        out.append(f"| {k} | {x['hypothesis_universes']} | {x['executables']:,} |")
    return "\n".join(out) + "\n"


def layout_of(panel) -> dict:
    """The layout (domain -> roots in column order) of a chat-03 vendor panel (``panel.meta``)."""
    return {d: tuple(m.root for m in metas) for d, metas in panel.meta.items()}


def write(bundles, manifest, out: Path) -> Path:
    """``bundles.json`` (records, ``synthetic: true`` as HTE requires) and ``manifest.json`` in ``out``: what
    chat 03's ``--bundles`` reads. The manifest must carry the ``layout`` the bundles address (the screen refuses
    another panel's), the ``template_modules`` that register the templates, and the ``root_map`` with its SHA-256."""
    need = ("layout", "template_modules", "root_map", "root_map_sha256")
    missing = [k for k in need if not manifest.get(k)]
    if missing:
        raise ConvertError(f"manifest lacks {missing}")
    if manifest["root_map_sha256"] != root_map_sha256(manifest["root_map"]):
        raise ConvertError("manifest root_map_sha256 does not match its root_map")
    for b in bundles:
        for rec in (b.family, b.hypothesis):
            if rec.get("synthetic") is not True:
                raise ConvertError("HTE registers synthetic research records only (synthetic: true)")
    out.mkdir(parents=True, exist_ok=True)
    if "candidate_map" in manifest:                     # its own file: one row per HTE candidate (R4)
        cm = json.dumps(manifest["candidate_map"], sort_keys=True) + "\n"
        (out / "candidates.json").write_text(cm)
        manifest = {k: v for k, v in manifest.items() if k != "candidate_map"}
        manifest["candidates_sha256"] = hashlib.sha256(cm.encode()).hexdigest()
    (out / "bundles.json").write_text(json.dumps([{"family": b.family, "hypothesis": b.hypothesis, "spec": b.spec}
                                                  for b in bundles], sort_keys=True) + "\n")
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1, sort_keys=True) + "\n")
    return out


def read(path: Path) -> list:
    return [R.Bundle(x["family"], x["hypothesis"], x["spec"]) for x in json.loads((Path(path) / "bundles.json").read_text())]


def members(view, bundles_dir: Path, *, screened: dict | None = None) -> dict:
    """``hte_members.json`` for chat 01's forward evaluator, built at a freeze: one entry per campaign executable
    (m02-bind/1's primary binding) whose HTE candidate the frozen ``view`` holds, with ``describe`` exactly as
    ``view.describe(i)`` returns it, the view's root and the index, and the member's ``row_keys``. A campaign
    candidate missing from the view is an error (it was never screened), and so is a member whose census hypothesis
    is not in the screened census. ``screened`` is the census's screened block (computed when omitted)."""
    d = Path(bundles_dir)
    man = json.loads((d / "manifest.json").read_text())
    raw = (d / "candidates.json").read_text()
    if hashlib.sha256(raw.encode()).hexdigest() != man.get("candidates_sha256"):
        raise ConvertError("candidates.json does not match the manifest's candidates_sha256")
    if screened is None:
        from . import census as N
        screened = N.census(C.with_density(N.merged(C.load(LATEST)), "dense"))["screened"]
    by_spec = {r["hte_spec"]: r for r in man["rows"] if r.get("converted")}
    idx = {view.candidate_hash(i): i for i in range(len(view))}
    root = str(getattr(view, "root", ""))
    out = []
    for c in json.loads(raw):
        if not c["campaign"]:
            continue
        i = idx.get(c["candidate"])
        if i is None:
            raise ConvertError(f"candidate {c['candidate']} ({c['hte_spec']}) is not in the frozen view")
        row = by_spec[c["hte_spec"]]
        if row["hypothesis"] not in screened["hypotheses_sha256"]:
            raise ConvertError(f"{row['key']} {row['universe']}: hypothesis {row['hypothesis']} is not screened")
        desc = {**view.describe(i), "view": root, "index": i}
        for xb in c["executables"]:
            out.append({"id": xb, "family": row["family"], "key": row["key"], "universe": row["universe"],
                        "hypothesis": row["hypothesis"], "describe": desc, "row_keys": row["row_keys"]})
    out.sort(key=lambda e: e["id"])
    ids_ = [e["id"] for e in out]
    if len(set(ids_)) != len(ids_):
        raise ConvertError("an executable appears twice among the members")
    return {"members": out, "n_enrolled": len(out),
            "members_sha256": hashlib.sha256("\n".join(ids_).encode()).hexdigest(),
            "view": root, "candidates_sha256": man["candidates_sha256"],
            "census_executables_sha256": screened["executables_sha256"],
            "sources": "not filled: forward_capture.sources_of is not importable on this branch (chat 01's "
                       "load_members computes them from row_keys)"}


def write_members(view, bundles_dir: Path, out: Path, **kw) -> Path:
    """Write ``members(...)`` to ``out`` (``<batches_dir>/<batch>/hte_members.json``)."""
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(members(view, bundles_dir, **kw), indent=1, sort_keys=True) + "\n")
    return out


# ---------------------------------------------------------------- the declared-series request to chat 03

def declared_request(path: Path = LATEST, layout: dict = EXPORT_2026_11_LAYOUT, root_map: dict = DRAFT_NORGATE_ROOTS,
                     *, density: str = "dense") -> dict:
    """Every declared (non-price) series key the catalogue's hypotheses read, by data source, with the catalogue's
    publication contract and what each source blocks. Keys are the catalogue's references as written: chat 03 reads
    each by its namespace's keying (instrument or entity) and applies its ROOT_ALIASES (CO is Brent's B) itself."""
    from . import census as N
    _, man = convert(path, layout, root_map, density=density)
    doc = C.with_density(N.merged(C.load(path)), density)
    hyps, per = {}, {}
    for f in doc["families"]:
        fs = C.family_spec(f, f.get("_batch", doc["batch"]), doc.get("_parents"))
        for h in C.live_hypotheses(f):
            hs = C.hypothesis_spec(fs, h, doc)
            vs = C.variant_specs(hs)
            U = len(hs["bindings"]["universe_id"])
            hyps[S.spec_id(hs)] = (f["key"], h, len(C.bindings_of(hs, vs[0])) * len(vs) // U, U)
            for u, kept in C.sr1_universes(h, doc):          # SR/1 restricted hypotheses (02-D19)
                r = C.sr1_spec(fs, h, doc, u, kept, hs)
                rv = C.variant_specs(r)
                hyps[S.spec_id(r)] = (f["key"], h, len(C.bindings_of(r, rv[0])) * len(rv), 1)
    out = {}
    for r in man["rows"]:
        key, h, e, U = hyps[r["hypothesis"]]
        sig = h["signal"]
        refs = list((sig.get("series") or {}).values()) + ([sig["driver"]] if sig.get("driver") else [])
        if r["hte_domain"] is None:              # EM swaps: no panel domain to trade them on (03-D9)
            continue
        for src in sorted({x.split(":")[0] for x in refs} - {"norgate_cumret"} - set(SPREAD_ALIASES)):
            d = doc["data"][src]
            o = out.setdefault(src, {"frequency": d.get("frequency"), "period_label": d.get("period_label"),
                                     "availability": d.get("availability"),
                                     "publication_lag_days": d.get("publication_lag_days"),
                                     "licence": d.get("licence"), "description": " ".join(str(d.get("description",
                                                                                                    "")).split()),
                                     "keys": set(), "families": set(), "hypothesis_universes": 0, "executables": 0})
            o["families"].add(key)
            o["hypothesis_universes"] += 1
            o["executables"] += e
            for x in refs:
                if x.split(":")[0] != src:
                    continue
                o["keys"].add(x)               # as written: chat 03 reads it by its keying and root aliases
    for o in out.values():
        o["keys"], o["families"] = sorted(o["keys"]), sorted(o["families"])
    return dict(sorted(out.items(), key=lambda kv: -kv[1]["executables"]))


DECLARED_JSON = C.HERE / "declared_series.json"
DECLARED_MD = C.HERE.parents[1] / "docs" / "manhattan" / "families" / "DECLARED_SERIES.md"


def declared_markdown(req: dict) -> str:
    out = ["<!-- declared:begin (generated by hte_bundles.declared_request; do not edit by hand) -->", "",
           f"{len(req)} sources, {sum(len(v['keys']) for v in req.values())} keys. A hypothesis that needs several "
           "sources is counted under each, so the executables column does not add up to the block's total.", "",
           "| source | keys | frequency | availability (lag days or release rule) | licence | hypothesis-universes | executables | "
           "families |", "|---|---|---|---|---|---|---|---|"]
    for src, v in req.items():
        fams = ", ".join(v["families"][:4]) + (" ..." if len(v["families"]) > 4 else "")
        lag = v["publication_lag_days"]
        lag = f"{lag} d" if lag is not None else (v["availability"] or {}).get("kind")
        out.append(f"| `{src}` | {len(v['keys'])} | {v['frequency']} | {lag} | {v['licence']} "
                   f"| {v['hypothesis_universes']} | {v['executables']:,} | {fams} |")
    return "\n".join(out + ["", "<!-- declared:end -->"]) + "\n"


def write_declared_request() -> None:
    req = declared_request()
    DECLARED_JSON.write_text(json.dumps(req, indent=1, sort_keys=True) + "\n")
    text = DECLARED_MD.read_text()
    a, b = text.index("<!-- declared:begin"), text.index("<!-- declared:end -->") + len("<!-- declared:end -->\n")
    DECLARED_MD.write_text(text[:a] + declared_markdown(req) + text[b:])


def write_served_snapshot(commit: str) -> None:
    """``served_refs.json``: chat 03's ``source_catalogue.panel_name`` for every reference of declared_series.json
    (run where PR #124's code is importable; ``commit`` is that code's commit)."""
    from manhattan.ops import source_catalogue as SCAT
    req = json.loads(DECLARED_JSON.read_text())
    refs = sorted({k for v in req.values() for k in v["keys"]})
    from . import census as N
    doc = N.merged(C.load(LATEST))
    ev = {}
    for f in doc["families"]:
        for h in f["hypotheses"]:
            sig = h["signal"]
            if sig["kind"] == "event_window":
                for ent in sig["instruments"]:
                    ev[f"{sig['event_source']}:{ent}"] = SCAT.event_window_name(sig["event_source"], ent)
    from manhattan.ops import record_calendars as RCAL
    cals = sorted({h["signal"]["anchor"] for f in doc["families"] for h in f["hypotheses"]
                   if h["signal"]["kind"] == "scheduled_window" and h["signal"].get("anchor", "") not in WINDOW_ANCHORS})
    SERVED_PATH.write_text(json.dumps({"source": "manhattan.ops.source_catalogue.panel_name, event_window_name and "
                                                 "record_calendars.calendar_name",
                                       "commit": commit, "refs": {r: SCAT.panel_name(r) for r in refs},
                                       "events": dict(sorted(ev.items())),
                                       "calendars": {c: RCAL.calendar_name(c) for c in cals}}, indent=1,
                                      sort_keys=True) + "\n")


# ---------------------------------------------------------------- re-export readiness

def reexport_readiness(density: str = "dense") -> dict:
    """Families blocked today only by roots awaiting re-export: per family, the roots it needs, and the templates
    its hypothesis-universes bind on POST_REEXPORT_LAYOUT. When the re-export lands, only the layout changes."""
    from . import census as N
    _, now = convert(LATEST, EXPORT_2026_11_LAYOUT, DRAFT_NORGATE_ROOTS, density=density)
    _, post = convert(LATEST, POST_REEXPORT_LAYOUT, DRAFT_NORGATE_ROOTS, density=density)
    doc = C.with_density(N.merged(C.load(LATEST)), density)
    held = {r for rs in EXPORT_2026_11_LAYOUT.values() for r in rs}
    later = {r for rs in POST_REEXPORT_LAYOUT.values() for r in rs} - held
    out = {}
    for a, b in zip(now["rows"], post["rows"]):
        if a["converted"] or not b["converted"]:
            continue
        h_unis = b["restricted"]["kept"] if b.get("restricted") else doc["universes"][b["universe"]]["instruments"]
        import re
        named = set(re.findall(r"[A-Z][A-Z0-9_]+", a["reason"]))         # a driver or basket root in the reason
        roots = sorted(({DRAFT_NORGATE_ROOTS.get(x) for x in h_unis} | named) & later)
        f = out.setdefault(b["key"], {"roots": set(), "templates": set(), "hypothesis_universes": 0,
                                      "hte_candidates": 0})
        f["roots"].update(roots)
        f["templates"].add(b["template"])
        f["hypothesis_universes"] += 1
        f["hte_candidates"] += b["candidates"]
    for f in out.values():
        f["roots"], f["templates"] = sorted(f["roots"]), sorted(f["templates"])
    return dict(sorted(out.items()))
