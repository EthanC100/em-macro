"""Step 0 of the signal-kinds work: the executable hash of every existing spec, pinned before any code change.

The values in ``tests/fixtures/manhattan/spec_hash_pins.json`` were computed on main at commit ``dac99bd`` (before
``scheduled_window`` and ``event_window`` existed) and are never regenerated: a change to any of them means an
existing spec's identity moved, which the new signal kinds must never cause.

Main holds no stored ``AF/AH/AV/AX`` spec files, so "every existing spec" is every spec the repository's own code
builds or has recorded:

    ledger       the eight executables recorded in ``results/manhattan_engine/exploration_ledger.jsonl`` (the carry
                 and trend reproductions), rebuilt by ``manhattan.factors.reproduce.specs``
    mock         the mock generator's ten SYNTHETIC families (every existing signal kind), stored here as the reply
                 text and compiled; also the blind request's prompt hash and the live mock reply
    capacity     the first 96 executables of the capacity harness (every existing kind, both sizings)
    per_kind     one explicit hypothesis per existing kind on each universe that supports it
    registration the registration payloads of the mock batch (the horizon each existing spec registers with)

Synthetic specs only; no market data is read and no performance value is computed.
"""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from manhattan import spec as S
from manhattan.generate import parse_reply
from manhattan.ops import capacity as CAP
from manhattan.ops import compiler as CP
from manhattan.ops import mockgen
from manhattan.ops import runner as RN
from manhattan.ops import timing as TM

ROOT = Path(__file__).resolve().parents[1]
PINS = json.loads((ROOT / "tests/fixtures/manhattan/spec_hash_pins.json").read_text(encoding="utf-8"))
CODE = "c" * 40
EXISTING_KINDS = ("buy_hold", "calendar", "carry", "event", "reversal", "tsmom", "xs_momentum")


def _src(name, lag):
    return {"name": name, "publication_lag_days": lag, "frequency": "daily", "period_label": "observation_date",
            "availability": {"kind": "daily_lag", "reference": "synthetic fixture only",
                             "day_mapping": "fixture calendar day"}}


def _family(sign="+"):
    return S.family(mechanism="SYNTHETIC pin family; not a research hypothesis", mechanism_class="flow", sign=sign,
                    counterparty="synthetic", kill_condition="synthetic", tail_exposure="none declared")


# (label, sign, kind, fixed, grid, frequency, universe, domain, calendar, horizon, cost, sizing)
PER_KIND = [
    ("syn/tsmom", "+", "tsmom", {}, {"lookback": [20, 60, 120]}, "D", "U_SYN6", "syn_daily", "synthetic", 1, "C0", "EW"),
    ("syn/xs_momentum", "-", "xs_momentum", {"n_long": 2}, {"lookback": [20, 60]}, "W", "U_SYN6", "syn_daily",
     "synthetic", 5, "C2BP", "VT10"),
    ("syn/reversal", "+", "reversal", {}, {"lookback": [2, 5]}, "D", "U_SYN6", "syn_daily", "synthetic", 1, "C5BP", "EW"),
    ("syn/carry", "+", "carry", {}, {"threshold": [0.0, 0.01]}, "M", "U_SYN6", "syn_daily", "synthetic", 21, "C10BP",
     "VT10"),
    ("syn/calendar", "-", "calendar", {"end_day": 28}, {"start_day": [20, 24]}, "D", "U_SYN6", "syn_daily", "synthetic",
     1, "C0", "EW"),
    ("syn/event", "+", "event", {}, {"hold": [3, 5]}, "event", "U_SYN6", "syn_daily", "synthetic", 1, "C2BP", "EW"),
    ("syn/buy_hold", "+", "buy_hold", {}, {"scale": [0.5, 1.0]}, "M", "U_SYN6", "syn_daily", "synthetic", 21, "C0",
     "VT10"),
    ("fx/tsmom", "+", "tsmom", {}, {"lookback": [60, 120]}, "D", "U_FX_H10", "fx_daily", "us_fed_fx", 1, "C10BP", "EW"),
    ("fx/xs_momentum", "+", "xs_momentum", {"n_long": 1}, {"lookback": [20, 60]}, "W", "U_FX_H10", "fx_daily",
     "us_fed_fx", 5, "C5BP", "VT10"),
    ("fx/reversal", "-", "reversal", {}, {"lookback": [5]}, "D", "U_FX_H10", "fx_daily", "us_fed_fx", 1, "C10BP", "EW"),
    # the shape of the month-window calendar hypotheses (a start day varied to month end; a window from day 1)
    ("fx/calendar_to_month_end", "-", "calendar", {"end_day": 31}, {"start_day": [24, 26, 28]}, "D", "U_FX_H10",
     "fx_daily", "us_fed_fx", 8, "C10BP", "EW"),
    ("fx/calendar_from_day_1", "+", "calendar", {"start_day": 1}, {"end_day": [4, 7, 10]}, "D", "U_FX_H10", "fx_daily",
     "us_fed_fx", 8, "C10BP", "EW"),
    ("fx/buy_hold", "+", "buy_hold", {}, {"scale": [1.0]}, "M", "U_FX_H10", "fx_daily", "us_fed_fx", 21, "C0", "VT10"),
]


def per_kind_specs(row):
    label, sign, kind, fixed, grid, freq, universe, domain, cal, horizon, cost, sizing = row
    f = _family(sign)
    sources = [_src("synthetic", 0)] if universe == "U_SYN6" else [_src(s, 1) for s in CP.UNIVERSES[universe].sources]
    h = S.hypothesis(f, domain=domain, data_sources=sources,
                     signal={"kind": kind, "description": f"pin {label}", **fixed}, frequency=freq, grid=grid,
                     primary_binding={"universe_id": universe, "cost_model_id": cost, "sizing_id": sizing},
                     timing={"calendar": cal, "horizon_sessions": horizon, "execution_lag": {"minutes": 0, "sessions": 0},
                             "data_cutoff": "2019-12-31"})
    return f, h


def _ids(x: CP.Executable) -> dict:
    return {"executable": x.spec_hash, "variant": S.spec_hash(x.variant), "hypothesis": S.spec_hash(x.hypothesis),
            "family": S.spec_hash(x.family)}


def mock_batch():
    fams, hyps = parse_reply(PINS["mock"]["reply"], "blind")
    return fams, hyps, list(CP.iter_batch(fams, hyps, CODE))


def registration_payloads(exes) -> list[dict]:
    """The registration payload of every executable, through the runner's own function."""
    specs = {}
    for x in exes:
        for sp in (x.executable, x.variant, x.hypothesis, x.family):
            specs[S.spec_hash(sp)] = sp
    manifest = {"batch": 7, "channel": "blind", "spec_hashes": sorted(specs)}
    merged = datetime(2026, 11, 13, 15, 0, tzinfo=timezone.utc)
    witness = TM.Witness("opentimestamps", S.spec_hash(manifest), datetime(2026, 11, 13, 18, 0, tzinfo=timezone.utc), True)
    intents = RN.registration_intents(manifest, specs, merged=merged, merge_commit=CODE, witness=witness, batch_number=7)
    return sorted((i.payload for i in intents), key=lambda p: p["spec_hash"])


def _digest(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def compute() -> dict:
    """Everything that is pinned, from the code as it stands."""
    from manhattan.factors import public_fx as fx
    from manhattan.factors import reproduce
    ledger = []
    for c in fx.CURRENCIES + ("EW",):
        fam, hyp, var, exe = reproduce.specs(
            f"fx_carry_{c}", "a high-yielding currency pays more than it loses against the dollar",
            "hold the local deposit against dollar cash" if c != "EW" else "equal weight in every currency with a deposit",
            c if c != "EW" else "six_em_currencies")
        ledger.append(S.spec_hash(exe))
    ledger.append(S.spec_hash(reproduce.specs("fx_tsmom_t01", "price trends persist for months",
                                              "T01 trend signal, inverse volatility", "six_em_currencies")[3]))
    req = mockgen.blind_request(n_families=10, max_hypotheses=2, domains=("syn_daily",))
    _, _, exes = mock_batch()
    per_kind = {}
    for row in PER_KIND:
        f, h = per_kind_specs(row)
        per_kind[row[0]] = [_ids(x) for x in CP.iter_executables(f, h, CODE)]
    return {
        "ledger": ledger,
        "mock": {"prompt_hash": req.prompt_hash, "template_hash": req.template_hash,
                 "reply": mockgen.mock_reply(req, n=10, seed=0), "executables": [_ids(x) for x in exes]},
        "capacity": [CAP.executable_at(i).spec_hash for i in range(96)],
        "per_kind": per_kind,
        "registration": {"sha256": _digest(registration_payloads(exes)),
                         "horizons": [[p["spec_hash"], p["horizon_sessions"], p["first_window_end"]]
                                      for p in registration_payloads(exes)]},
    }


NOW = compute()


def test_the_recorded_ledger_executables_still_have_their_hashes():
    recorded = [json.loads(line)["payload"]["spec_hash"] for line in
                (ROOT / "results/manhattan_engine/exploration_ledger.jsonl").read_text(encoding="utf-8").splitlines()]
    assert len(recorded) == 8 and NOW["ledger"] == recorded == PINS["ledger"]


def test_the_mock_generator_batch_is_unchanged():
    assert NOW["mock"]["prompt_hash"] == PINS["mock"]["prompt_hash"]          # the blind prompt is byte-identical
    assert NOW["mock"]["template_hash"] == PINS["mock"]["template_hash"]
    assert NOW["mock"]["reply"] == PINS["mock"]["reply"]
    assert NOW["mock"]["executables"] == PINS["mock"]["executables"] and len(PINS["mock"]["executables"]) == 27
    _, hyps, _ = mock_batch()
    assert {h["signal"]["kind"] for h in hyps} == set(EXISTING_KINDS)          # every existing kind is covered


def test_the_capacity_executables_are_unchanged():
    assert NOW["capacity"] == PINS["capacity"] and len(set(PINS["capacity"])) == 96


def test_one_hypothesis_per_existing_kind_and_universe_is_unchanged():
    assert NOW["per_kind"] == PINS["per_kind"]
    assert {row[2] for row in PER_KIND} == set(EXISTING_KINDS) and len(PINS["per_kind"]) == len(PER_KIND)


def test_existing_specs_register_with_their_declared_horizon_exactly_as_before():
    assert NOW["registration"] == PINS["registration"]
    _, hyps, exes = mock_batch()
    declared = {S.spec_hash(h): h["timing"]["horizon_sessions"] for h in hyps}
    by_exe = {x.spec_hash: declared[S.spec_hash(x.hypothesis)] for x in exes}
    assert all(by_exe[sh] == horizon for sh, horizon, _ in PINS["registration"]["horizons"])


def test_pins_cover_every_existing_kind_in_the_compiler():
    assert set(EXISTING_KINDS) <= set(CP.KINDS)
