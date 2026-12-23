"""scripts/manhattan_coverage_table.py: one row per chat-02 reference, read-only (no data read, nothing written)."""
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("coverage_table", ROOT / "scripts" / "manhattan_coverage_table.py")
CT = importlib.util.module_from_spec(spec)
spec.loader.exec_module(CT)


def _rows():
    path = sorted((ROOT / "tests" / "data").glob("chat02_refs_*.json"))[-1]
    return {r["ref"]: r for r in CT.table(CT._refs(path))}


def test_one_row_per_reference_with_every_column():
    rows = _rows()
    assert len(rows) > 1000
    for r in rows.values():
        assert set(r) == set(CT.COLUMNS)
        assert r["kind"] in {"series", "event", "derived", "panel", "runner_derived", "unserved"}
        assert (r["kind"] == "unserved") == bool(r["reason"])
        assert r["keying"] in {"instrument", "entity", "none"}


def test_keying_vintage_sources_and_history_columns():
    rows = _rows()
    co, th = rows["current_account:CO"], rows["current_account:TH"]
    assert co["reason"] == "no_pit_source" and co["keying"] == th["keying"] == "entity"      # CO: master
    assert th["kind"] == "derived" and th["vintage"].startswith("latest-only denominator")     # TH: master's L1
    assert set(th["sources"].split()) == {"bot_ca", "imf_er_q", "imf_qnea_gdp"}
    assert rows["cot_disagg:mm:CO"]["name_or_view"] == "cot_disagg:mm:B"      # CO is Brent where instrument-keyed
    assert rows["cb_policy_rate:CO"]["name_or_view"].endswith("@country=CO")
    au = rows["rate_diff_2y:AU"]
    assert "rba_2y_hist" in au["sources"].split() and "rba_2y_hist 1995" in au["history_from"]


def test_markdown_and_csv_render(tmp_path):
    rows = list(_rows().values())[:5]
    md = CT.render(rows, "md")
    assert md.startswith("| ref |") and "**5 references.**" in md
    out = tmp_path / "t.csv"
    refs = tmp_path / "refs.json"
    refs.write_text(json.dumps({"refs": [r["ref"] for r in rows]}))
    assert CT.main([str(refs), "--format", "csv", "--out", str(out)]) == 0
    assert out.read_text().splitlines()[0] == ",".join(CT.COLUMNS) and len(out.read_text().splitlines()) == 6


def test_chat_02s_path_classification():
    """Chat 02's rules (its README, "Chat 03's coverage table"): characteristics are runner characteristics,
    EM-swap-only keys have no HTE domain, and nothing on the servable path needs a definition."""
    rows = _rows()
    assert rows["norgate_cumret:coskew252:CL"]["path"] == "runner characteristic (chat 02)"
    assert rows["coskew252:FX_EURUSD"]["path"] == "runner characteristic (chat 02)"
    assert rows["norgate_cumret:corr63_ES_TY"]["path"] == "panel (multi-leg)"
    assert rows["em_fx_spot:BRL"]["path"] == rows["rating_actions:BRL5Y"]["path"] == "no HTE domain (03-D9)"
    assert rows["norgate_cumret:CL"]["path"] == "panel" and rows["rrr_changes:BR"]["path"].startswith("no HTE")
    assert rows["norgate_cumret:HG_minus_ALI"]["path"] == "blocked (not in subscription)"
    assert rows["norgate_cumret:HG_minus_ALI"]["blocked"] == "NOT_IN_SUBSCRIPTION:ALI"
    assert not [r for r in rows.values() if r["reason"] in ("needs_definition", "unknown_key")
                and r["path"] not in ("runner characteristic (chat 02)",)]
