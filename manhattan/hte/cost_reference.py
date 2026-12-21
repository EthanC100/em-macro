"""The draft cost sources (decision 03-D8) as an execution-realism ``CostModel``.

``docs/manhattan/hte/reference/cost_sources_draft.json`` holds, per futures root:
- exchange, clearing and regulatory fees per side, from the exchanges' published schedules, where they could be
  read;
- the broker's first-tier commission (a public commission schedule);
- half-spread and slippage in ticks: conservative defaults, with the public evidence cited;
- impact and participation, as scenario values.
It is a draft for Ethan's review.

**Provenance is kept honest** (``execution_realism.provenance``):
- A fee read from a schedule is ``published_schedule``, valid only for the schedule's stated period (2026 here).
  For a 2010-2019 window, ``Source.for_window`` turns it into ``extrapolated``, so no 2026 fee is called known for
  2015.
- Where the schedule could not be read, the draft's conservative default is used as ``scenario``.
- Spread and slippage defaults are ``scenario``, citing their evidence. The impact coefficient and the
  participation cap are ``scenario``.

The result is therefore at best ``screening_net``, as it should be until historical schedules for the window are
recorded.
"""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from manhattan.execution_realism.costs import CostModel, CostValue, RootCosts
from manhattan.execution_realism.provenance import Source

PATH = Path(__file__).resolve().parents[2] / "docs" / "manhattan" / "hte" / "reference" / "cost_sources_draft.json"
SCHEDULE_VALID = (date(2026, 10, 1), date(2026, 12, 31))     # the schedules read on 2026-12-21


def load(path: Path = PATH) -> dict:
    return json.loads(Path(path).read_text())


def root_costs(entry: dict) -> tuple[RootCosts | None, list[str]]:
    why = []
    ex = entry["exchange_fee_per_side"]
    fee = ex.get("value")
    extra = sum(x for x in ((entry.get("clearing_fee_per_side") or {}).get("value"),
                            (entry.get("regulatory_fee_per_side") or {}).get("value")) if x)
    if fee is not None:
        src = (Source("published_schedule", f"{ex.get('source_url')} (as read 2026-12-21)", *SCHEDULE_VALID)
               if ex.get("verified") else Source("scenario", f"unverified schedule reading: {ex.get('source_url')}"))
        exch = CostValue(float(fee) + float(extra), src)
    elif (entry.get("default_fee_if_missing") or {}).get("value") is not None:
        d = entry["default_fee_if_missing"]
        exch = CostValue(float(d["value"]), Source("scenario", d["basis"]))
    else:
        why.append("no exchange fee and no default")
    b = entry["broker_commission_per_side"]
    if b.get("value") is None:
        why.append("no broker commission schedule")
    elif b.get("currency") and b["currency"] != entry["fee_currency"]:
        why.append(f"broker commission in {b['currency']}, fees in {entry['fee_currency']}")
    if why:
        return None, why
    comm = CostValue(float(b["value"]), Source("published_schedule", f"{b['source_url']} ({b['tier']})",
                                               *SCHEDULE_VALID))
    sp, sl = entry["half_spread_ticks"], entry["slippage_ticks"]
    return RootCosts(entry["fee_currency"], comm, exch,
                     CostValue(float(sp["value"]), Source("scenario", sp["basis"])),
                     CostValue(float(sl["value"]), Source("scenario", sl["basis"])),
                     CostValue(float(entry["impact_coefficient"]["value"]),
                               Source("scenario", entry["impact_coefficient"]["basis"])),
                     CostValue(float(entry["max_participation"]["value"]),
                               Source("scenario", entry["max_participation"]["basis"]))), []


def cost_model(roots: dict | None = None, path: Path = PATH) -> tuple[CostModel, dict]:
    """(CostModel over every root that can be built, {root: reasons} for those that cannot). ``roots`` maps the
    draft's root codes to the panel's root names (default: the same, upper-cased alphanumerics)."""
    terms, skipped = [], {}
    for e in load(path)["futures"]:
        rc, why = root_costs(e)
        name = (roots or {}).get(e["root"], "".join(c for c in e["root"] if c.isalnum()).upper())
        if rc is None:
            skipped[e["root"]] = why
        elif roots is None or e["root"] in roots:
            terms.append((name, rc))
    return CostModel("cost_sources_draft/1", tuple(terms)), skipped
