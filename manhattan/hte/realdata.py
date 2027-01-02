"""The data guard of the HTE runner, and the owner switch for real data (designed here, **off**).

``verify_panel(panel)`` is what ``Runner`` calls before every run (it replaced the direct call to
``data.verify_synthetic``). It returns the panel's data hash or refuses:

=========================================  ==============================================================
panel                                      decision
=========================================  ==============================================================
``data.FencedPanel``                       ``data.verify_synthetic`` (unchanged: regenerated and re-hashed)
``vendor_panel.VendorPanel``, fixture      accepted when ``fixture_verified``: every instrument is fictitious
                                           (``SYN_`` id on a ``SYN`` exchange) and every settlement the panel
                                           holds regenerates bit for bit from the synthetic vendor-layout
                                           generator (``marketdata.adapters.fixture.synthetic_price``) at the
                                           spec's ``fixture_seed``. Real data relabelled as a fixture fails here.
``VendorPanel``, anything else (real data) refused unless ``REAL_DATA_ENABLED`` **and** a valid
                                           ``RealDataAuthorization`` **and** the host checks below
anything else                              refused
=========================================  ==============================================================

**The owner switch** (docs/manhattan/hte/REAL_DATA.md section 5, decision 03-D6). Two keys, both Ethan's:

1. ``REAL_DATA_ENABLED`` in this file, ``False`` here. Changing it is a reviewed commit by the owner; the
   recommended CODEOWNERS line for this file is in the design document (this branch does not edit CODEOWNERS,
   which is protected).
2. A ``RealDataAuthorization`` passed to ``Runner(real_data=...)``: the owner's approval reference and the
   answers to 03-D1 (the EOD vendor's publication delay), 03-D2 (instrument file hash), 03-D3 (runner host), 03-D5 (data
   identity: PIT window reads) and the private store and workspace paths. Each is checked: none may be blank, the
   store and workspace must be outside this repository (hard rule 7), and the process must not be a GitHub Actions
   job (``GITHUB_ACTIONS``): licensed values never reach the public repository or its logs.

Even with both keys, the market-data fence still applies (exploration dates only with main's config), the HTE
package stays descriptive, stage 5 stays disabled and nothing here pre-registers anything (hard rule 4).

This is a structural guard inside Manhattan code, not a sandbox: code outside it can read files it should not
(ARCHITECTURE section 8 of the market-data design).
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from . import data as D

REAL_DATA_ENABLED = False                  # 03-D6: the owner's switch. Off. Not changed by any session.
HOSTS = ("imac", "private_runner")         # 03-D3: where licensed data may be read (never GitHub-hosted runners)
IDENTITY_MODES = ("pit_window_reads",)     # 03-D5 / A-3 (b): the only data identity accepted for real data
_REPO = Path(__file__).resolve().parents[2]


class RealDataRefused(PermissionError):
    """A panel that is not verified synthetic data, without the owner's switch and authorization."""


@dataclass(frozen=True)
class RealDataAuthorization:
    approval_ref: str                      # where Ethan recorded the decision (PR, issue or commit)
    publication_delay_minutes: int         # 03-D1: EOD settlement assumed published this long after the close
    publication_delay_reference: str       # 03-D1: who stated it and on what basis
    instrument_file_sha256: str            # 03-D2: the reviewed instrument reference file
    host: str                              # 03-D3
    store_root: str                        # private market-data store (outside the repository)
    workspace_root: str                    # HTE workspace (outside the repository)
    data_identity: str = "pit_window_reads"    # 03-D5
    receipt_vendor_spend_approved: bool = False   # 03-D4: only for a paid receipt-time source

    def problems(self) -> list[str]:
        out = []
        for k in ("approval_ref", "publication_delay_reference", "store_root", "workspace_root"):
            if not str(getattr(self, k)).strip():
                out.append(f"{k} is blank")
        if isinstance(self.publication_delay_minutes, bool) or not isinstance(self.publication_delay_minutes, int) \
                or self.publication_delay_minutes < 0:
            out.append("publication_delay_minutes is a whole number of minutes")
        if not re.fullmatch(r"[0-9a-f]{64}", str(self.instrument_file_sha256)):
            out.append("instrument_file_sha256 is a 64-hex SHA-256")
        if self.host not in HOSTS:
            out.append(f"host must be one of {HOSTS}")
        if self.data_identity not in IDENTITY_MODES:
            out.append(f"data_identity must be one of {IDENTITY_MODES}")
        for k in ("store_root", "workspace_root"):
            p = str(getattr(self, k)).strip()
            if p and _inside_repo(Path(p)):
                out.append(f"{k} is inside the public repository (hard rule 7)")
        if os.environ.get("GITHUB_ACTIONS", "").lower() == "true":
            out.append("running inside a GitHub Actions job: licensed data never reaches public runners or logs")
        return out


def _inside_repo(p: Path) -> bool:
    try:
        p.resolve().relative_to(_REPO)
        return True
    except ValueError:
        return False


def fixture_verified(panel) -> bool:
    """True when every instrument is fictitious and every value the panel holds regenerates from the synthetic
    vendor-layout generators at the spec's seed: futures settlements (``synthetic_price``) and spot fixings
    (``synthetic_fx_value``); feature-view values exactly, marks up to 1% revised finals."""
    from manhattan.marketdata.adapters.fixture import synthetic_price
    from manhattan.marketdata.fixture_panels import synthetic_fx_value
    from .vendor_panel import VendorPanel
    if not isinstance(panel, VendorPanel) or panel.spec.fixture_seed is None:
        return False
    seed = panel.spec.fixture_seed
    days = panel.dates

    def gen(m, cid, t):
        d = days[int(t)].astype(object)
        if m.asset_class == "fx_spot":
            return synthetic_fx_value(seed, m.instrument_id, d)
        return synthetic_price(seed, m.legs[0][0] if m.legs else m.root, cid, d)   # a spread: its long leg's level

    for dom, metas in panel.meta.items():
        by_id = {m.instrument_id: m for m in metas}
        for m in metas:
            if not (m.instrument_id.startswith("SYN_") and m.exchange.startswith("SYN")):
                return False
        for iid, root, cid, rows, vals in panel._checks[dom]:
            if iid not in by_id:
                return False
            for r, v in zip(rows, vals):
                if gen(by_id[iid], cid, r) != float(v):
                    return False
        mkt = panel._market[dom]
        held, lv = mkt["held"], mkt["level"]
        bad = tot = 0
        for t in range(lv.shape[0]):
            for j, m in enumerate(metas):
                if np.isfinite(lv[t, j]):
                    tot += 1
                    bad += gen(m, held[t, j], t) != float(lv[t, j])
        if tot == 0 or bad > 0.01 * tot:
            return False
    return True


def verify_panel(panel, authorization: RealDataAuthorization | None = None) -> str:
    """The runner's guard. Returns the data hash or raises (``data.NotSynthetic`` / ``RealDataRefused``)."""
    from .vendor_panel import VendorPanel
    if isinstance(panel, D.FencedPanel):
        return D.verify_synthetic(panel)
    if not isinstance(panel, VendorPanel):
        raise D.NotSynthetic("HTE runs on synthetic panels or on vendor panels built by vendor_panel.build only")
    if panel.recompute_hash() != panel.data_hash:
        raise RealDataRefused("the vendor panel's arrays do not match its data hash (changed after building)")
    if fixture_verified(panel):
        return panel.data_hash
    if not REAL_DATA_ENABLED:
        raise RealDataRefused("real data is switched off (realdata.REAL_DATA_ENABLED = False; owner decision "
                              "03-D6). Only synthetic vendor-layout fixtures that regenerate exactly may run.")
    if authorization is None:
        raise RealDataRefused("real data needs a RealDataAuthorization from the owner")
    probs = authorization.problems()
    if probs:
        raise RealDataRefused("real-data authorization refused: " + "; ".join(probs))
    return panel.data_hash


def data_class(panel) -> str:
    """What the panel's numbers may be called in packages."""
    from .vendor_panel import VendorPanel
    if isinstance(panel, VendorPanel):
        return "synthetic_vendor_layout" if fixture_verified(panel) else "vendor_historical_reconstructed"
    return "synthetic"
