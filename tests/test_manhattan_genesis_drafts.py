"""Manhattan Genesis G02 draft (N3): it stays a schema-valid adaptive draft that compiles under every registered binding,
and its owner fields stay unset until Ethan sets them. Synthetic fixtures only; no market data."""
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("genesis_check", ROOT / "scripts/manhattan_genesis_check.py")
G = importlib.util.module_from_spec(spec)
spec.loader.exec_module(G)


def test_proposed_draft_misses_only_the_two_owner_fields():
    raw, reply = G.load()
    assert raw["draft_envelope"]["status"] == "draft_not_frozen"
    rep = G.proposed_validation(reply)
    assert rep["family_valid"]
    (h,) = rep["hypotheses"]
    assert sorted(h["errors"]) == ["hypothesis.primary_binding: 'cost_model_id' is required",
                                   "hypothesis.primary_binding: 'sizing_id' is required"]
    assert h["timing_problems"] == []
    b = reply["families"][0]["hypotheses"][0]["primary_binding"]
    assert b == {"universe_id": "U_FX_H10", "cost_model_id": None, "sizing_id": None}


def test_adaptive_channel_and_exposure_record_survive_parsing():
    _, reply = G.load()
    fx = G.fixture_checks(reply)
    assert fx["parse_reply_channel_kept"] == {"family": ["adaptive"], "hypothesis": ["adaptive"]}
    assert fx["freeze_prepare_in_memory"]["channel"] == "adaptive"
    assert fx["freeze_prepare_in_memory"]["counts"] == {"families": 1, "hypotheses": 1, "variants": 3}
    assert "exposure_record" in reply["families"][0]["family"]


def test_fixture_compiles_under_every_registered_binding_without_critic_blocks():
    _, reply = G.load()
    fx = G.fixture_checks(reply)
    assert len(fx["all_registered_bindings"]) == 8
    assert all(c["compiler_problems"] == [] and c["executables"] == 3 for c in fx["all_registered_bindings"])
    assert [r["block"] for r in fx["mechanical_critic"]] == [False]


def test_source_contracts_are_the_registered_ones():
    _, reply = G.load()
    from manhattan.ops import data as D
    for src in reply["families"][0]["hypotheses"][0]["data_sources"]:
        assert src == D.SOURCES[src["name"]].publication_contract()


def test_calendar_window_has_a_decision_every_month_and_holds_at_most_eight_intervals():
    _, reply = G.load()
    cal = G.calendar_arithmetic(reply)
    assert all(v["months_without_a_decision"] == 0 for v in cal["by_end_day"].values())
    assert max(v["max_sessions_in_window"] for v in cal["by_end_day"].values()) == \
        reply["families"][0]["hypotheses"][0]["holding_periods"]


def test_synthetic_timing_first_exposure_is_the_second_session_and_the_step_is_booked():
    _, reply = G.load()
    for v in G.synthetic_timing(reply)["variants"]:
        assert v["months_with_a_decision"] == 12
        assert v["first_exposure_never_before_second_session_of_month"]
        assert v["nonzero_weight_vectors"] == [(0.333333, 0.333333, 0.333333)]
        # the +1% synthetic step on 2019-07-03 falls in (07-02, 07-03], held by the 07-01 decision at 1/3 weight
        assert abs(v["synthetic_step_2019_07_03_booked"] - 0.01 / 3) < 1e-7


def test_report_on_disk_matches_a_fresh_run():
    _, reply = G.load()
    on_disk = json.loads((ROOT / "docs/manhattan/genesis/G02/validation_report.json").read_text())
    assert on_disk["proposed_record"] == json.loads(json.dumps(G.proposed_validation(reply), default=str))
