"""Mechanical checks of the Manhattan Genesis G02 draft (N3). Synthetic fixtures only; no market data.

    python scripts/manhattan_genesis_check.py            # prints the report as JSON
    python scripts/manhattan_genesis_check.py --write    # also writes docs/manhattan/genesis/G02/validation_report.json

What it checks, using the repository's own code and nothing else:

1. the proposed draft (owner fields null) against ``manhattan.spec``: what validates and which fields are missing;
2. a **compatibility fixture**: the same draft with the two owner fields filled with each registered value in turn.
   It is labelled FIXTURE ONLY and is not a proposed binding. It runs through ``manhattan.generate.parse_reply``
   (channel ``adaptive``), ``manhattan.ops.compiler.check_hypothesis`` and ``iter_executables``, the mechanical
   critic (``manhattan.ops.critic_rules.review``), the critic's outcome-key refusal (``manhattan.critic.review_input``)
   and ``manhattan.freeze.prepare`` with ``channel="adaptive"`` held in memory (nothing is written, tagged or frozen);
3. a **synthetic timing check**: the compiled strategy is run by ``manhattan.engine.backtest`` on constant
   synthetic prices on the ``us_fed_fx`` sessions of 2019 (exploration role). The decision dates and the
   intervals each decision holds are read back, with one synthetic price step used to confirm the mapping. No
   market price is read. The result of the run is not an outcome: the synthetic prices are flat except for the
   step.

Nothing here fetches, registers, freezes or dispatches anything.
"""
from __future__ import annotations

import argparse
import copy
import json
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from manhattan import critic as C                      # noqa: E402
from manhattan import freeze as F                      # noqa: E402
from manhattan import roles                            # noqa: E402
from manhattan import spec as S                        # noqa: E402
from manhattan.engine import backtest                  # noqa: E402
from manhattan.engine.pit import PitStore, Reader      # noqa: E402
from manhattan.generate import parse_reply             # noqa: E402
from manhattan.ops import compiler as CP               # noqa: E402
from manhattan.ops import critic_rules as CR           # noqa: E402
from manhattan.ops import data as D                    # noqa: E402
from manhattan.ops import timing as TM                 # noqa: E402

DRAFT = ROOT / "docs/manhattan/genesis/G02/G02.reply.draft.json"
REPORT = ROOT / "docs/manhattan/genesis/G02/validation_report.json"
FIXTURE_LABEL = "FIXTURE ONLY: synthetic compatibility test, not a proposed binding"
FIXTURE_CODE_VERSION = "0" * 39 + "1"          # a placeholder commit for hashing; not a real code identity
FIXTURE_PROTOCOL_HASH = "f" * 64               # a placeholder protocol hash; the real one is the owner's choice
FENCE = roles.Fence(exploration_end=date(2019, 12, 31), reserve={})


def load():
    raw = json.loads(DRAFT.read_text(encoding="utf-8"))
    return raw, {"families": raw["families"]}


def proposed_validation(reply: dict) -> dict:
    item = reply["families"][0]
    fam = S.family(**{k: v for k, v in item["family"].items() if k != "level"})
    out = {"family_valid": not S.validate_family(fam), "family_id": S.spec_id(fam), "family_sha256": S.spec_hash(fam),
           "hypotheses": []}
    for h in item["hypotheses"]:
        spec = {"level": "hypothesis", "family": S.spec_hash(fam), **h}
        errs = S.validate_hypothesis(spec)
        out["hypotheses"].append({"draft_label": h.get("draft_label"), "valid": not errs, "errors": errs,
                                  "compiler_problems": CP.check_hypothesis(spec),
                                  "timing_problems": TM.validate_timing(h.get("timing") or {})})
    return out


def with_binding(reply: dict, cost: str, sizing: str) -> dict:
    r = copy.deepcopy(reply)
    for item in r["families"]:
        for h in item["hypotheses"]:
            h["primary_binding"] = {**h["primary_binding"], "cost_model_id": cost, "sizing_id": sizing}
    return r


def fixture_checks(reply: dict) -> dict:
    combos = []
    for cost in sorted(CP.COST_MODELS):
        for sizing in sorted(CP.SIZING):
            fams, hyps = parse_reply(json.dumps(with_binding(reply, cost, sizing)), "adaptive")
            exes = list(CP.iter_batch(fams, hyps, FIXTURE_CODE_VERSION))
            combos.append({"cost_model_id": cost, "sizing_id": sizing,
                           "compiler_problems": [p for h in hyps for p in CP.check_hypothesis(h)],
                           "executables": len(exes), "warmup_days": sorted({x.warmup_days for x in exes})})
    # one combination in detail (the first registered values in sorted order: a fixture choice, not a proposal)
    cost, sizing = sorted(CP.COST_MODELS)[0], sorted(CP.SIZING)[0]
    fams, hyps = parse_reply(json.dumps(with_binding(reply, cost, sizing)), "adaptive")
    mech = CR.review(fams, hyps)
    C.review_input(fams, hyps)                     # raises if a spec carries an outcome key
    exes = list(CP.iter_batch(fams, hyps, FIXTURE_CODE_VERSION))
    batch = F.prepare(0, fams, hyps, channel="adaptive", template_hash="adaptive_inline_v1",
                      generator_model="FIXTURE", protocol_hash=FIXTURE_PROTOCOL_HASH, fence={},
                      code_version=FIXTURE_CODE_VERSION, critic_records=[S.spec_hash(r) for r in mech])
    return {
        "label": FIXTURE_LABEL,
        "all_registered_bindings": combos,
        "detail_binding": {"cost_model_id": cost, "sizing_id": sizing},
        "parse_reply_channel_kept": {"family": [f.get("channel") for f in fams], "hypothesis": [h.get("channel") for h in hyps]},
        "mechanical_critic": [{"target_id": r["target_id"], "block": r["block"], "blocks": r["blocks"],
                               "warnings": r["warnings"], "raw_variants": r["raw_variants"]} for r in mech],
        "critic_outcome_key_refusal": "passed (no outcome key in any spec)",
        "fixture_ids": {"families": [S.spec_id(f) for f in fams], "hypotheses": [S.spec_id(h) for h in hyps],
                        "variants": [S.spec_id(x.variant) for x in exes], "executables": [x.id for x in exes],
                        "points": [x.variant["point"] for x in exes]},
        "freeze_prepare_in_memory": {"channel": batch.manifest["channel"], "counts": batch.manifest["counts"],
                                     "spec_hashes": len(batch.manifest["spec_hashes"])},
    }


def synthetic_timing(reply: dict) -> dict:
    """Decision dates and held intervals of each variant on flat synthetic prices (2019 us_fed_fx sessions)."""
    cal = TM.calendar("us_fed_fx")
    sessions = cal.sessions(date(2019, 1, 1), date(2019, 12, 31))
    days = np.array([np.datetime64(d.isoformat()) for d in sessions])
    step_day = np.datetime64("2019-07-03")                      # a synthetic +1% step in fx_BRL on this date only
    fams, hyps = parse_reply(json.dumps(with_binding(reply, "C0", "EW")), "adaptive")
    out = []
    for x in CP.iter_batch(fams, hyps, FIXTURE_CODE_VERSION):
        st = PitStore()
        for name, series in x.universe.instruments:
            px = np.full(days.size, 1.0)
            if name == "BRL":
                px[days >= step_day] = 1.01
            st.add(series, days, px, lag_days=0)
        w = Reader(st, caller="session", domain="fx_daily", fence=FENCE).window(date(2019, 1, 1), date(2019, 12, 31))
        res = backtest.run(w, x.strategy())
        dates = res.dates.astype("datetime64[D]")
        by_month, held_by_month = defaultdict(list), defaultdict(list)
        weights = set()
        for j, wt in sorted(res.decisions.items()):
            if np.any(wt != 0):
                d = str(dates[j])
                by_month[d[:7]].append(d)
                weights.add(tuple(round(float(v), 6) for v in wt))
                if j + 2 < dates.size:
                    held_by_month[d[:7]].append(f"({dates[j + 1]}, {dates[j + 2]}]")
        first_session = {}
        for d in sessions:
            first_session.setdefault(d.isoformat()[:7], d.isoformat())
        second_session = {}
        for d in sessions:
            k = d.isoformat()[:7]
            if d.isoformat() != first_session[k] and k not in second_session:
                second_session[k] = d.isoformat()
        exposure_start_ok = all(held_by_month[m][0].split(",")[0].strip("(") >= second_session[m] for m in held_by_month)
        step_idx = int(np.flatnonzero(dates == step_day)[0])
        out.append({
            "point": x.variant["point"],
            "months_with_a_decision": len(by_month), "months_in_year": 12,
            "decisions_per_month": {m: len(v) for m, v in sorted(by_month.items())},
            "max_held_intervals_in_a_month": max(len(v) for v in held_by_month.values()),
            "nonzero_weight_vectors": sorted(weights),
            "first_exposure_never_before_second_session_of_month": exposure_start_ok,
            "example_month_2019_07": {"decisions": by_month.get("2019-07", []), "held": held_by_month.get("2019-07", [])},
            "synthetic_step_2019_07_03_booked": round(float(res.net[step_idx]), 8),
        })
    return {"label": "synthetic flat prices with one +1% step in fx_BRL on 2019-07-03; not market data", "variants": out}


def calendar_arithmetic(reply: dict, first_year: int = 1990, last_year: int = 2060) -> dict:
    """Calendar-only facts of the grid on the us_fed_fx rule calendar (no prices): sessions per month in [1, end_day]."""
    cal = TM.calendar("us_fed_fx")
    h = reply["families"][0]["hypotheses"][0]
    start = h["signal"]["start_day"]
    out = {}
    for end in h["grid"]["end_day"]:
        counts = []
        for y in range(first_year, last_year + 1):
            for m in range(1, 13):
                counts.append(len(cal.sessions(date(y, m, start), date(y, m, end))))
        out[str(end)] = {"min_sessions_in_window": min(counts), "max_sessions_in_window": max(counts),
                         "months_without_a_decision": sum(c == 0 for c in counts)}
    return {"years": f"{first_year}-{last_year}", "calendar": "us_fed_fx (rule-based Federal Reserve holidays)",
            "start_day": start, "by_end_day": out}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    raw, reply = load()
    report = {
        "draft": str(DRAFT.relative_to(ROOT)),
        "draft_status": raw["draft_envelope"]["status"],
        "proposed_record": proposed_validation(reply),
        "registered_source_contracts_match": all(
            src == D.SOURCES[src["name"]].publication_contract()
            for h in reply["families"][0]["hypotheses"] for src in h["data_sources"]),
        "compatibility_fixture": fixture_checks(reply),
        "synthetic_timing": synthetic_timing(reply),
        "calendar_arithmetic": calendar_arithmetic(reply),
    }
    text = json.dumps(report, indent=1, sort_keys=True, default=str)
    print(text)
    if a.write:
        REPORT.write_text(text + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
