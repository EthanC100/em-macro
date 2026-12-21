"""The draft instrument reference file (03-D2) and cost sources (03-D8): structure, provenance, honest classes."""
from __future__ import annotations

from datetime import date

from manhattan.hte import cost_reference as CR
from manhattan.marketdata import reference as REF


def test_instrument_draft_covers_the_universe_and_cites_every_record():
    doc = REF.load()
    assert doc["status"].startswith("DRAFT")
    roots = {r["root"] for r in REF.records("future")}
    for r in ("ZT", "ZF", "ZN", "ZB", "FGBL", "R", "JB", "XT", "CGB", "CL", "B", "HO", "RB", "NG", "ZC", "ZW", "KE",
              "ZS", "ZM", "ZL", "KC", "SB", "CC", "CT", "HG", "SI", "GC", "LE", "HE", "AH", "FGBS", "FOAT", "FBTP",
              "PL", "PA", "ES", "ZQ", "GF", "ZO", "DC", "LBR", "OJ", "RC", "C", "W", "G", "ALI"):
        assert r in roots, r
    assert len(REF.records("fx_spot")) == 28 and len(REF.records("spread")) == 16
    for rec in doc["instruments"]:
        assert isinstance(rec["verified"], dict)
        if rec["kind"] != "irs":                                          # swaps: conventions only, no source
            assert rec["fully_verified"] == (bool(rec["verified"]) and all(rec["verified"].values()))
        else:
            assert rec["fully_verified"] is False and "03-D9" in rec["status"]
        if rec["kind"] in ("future", "fx_spot", "irs", "index"):
            assert rec["sources"], rec["id"]
    assert len(REF.sha256()) == 64


def test_futures_become_instruments_only_with_every_needed_field():
    built, refused = {}, {}
    for rec in REF.records("future"):
        inst, why = REF.futures_instrument(rec)
        (built if inst else refused)[rec["root"]] = inst or why
    assert "ZN" in built and built["ZN"].tick == 0.015625 and built["ZN"].multiplier == 1000.0
    assert {"XT", "YT", "AH", "JB"} <= set(refused)                     # unknown multiplier or settlement time
    strict = {r["root"] for r in REF.records("future") if REF.futures_instrument(r, require_verified=True)[0]}
    assert strict == {r["root"] for r in REF.records("future") if r["fully_verified"]} - set(refused)


def test_cost_model_from_the_draft_is_never_known_for_a_historical_window():
    cm, skipped = CR.cost_model()
    names = dict(cm.terms)
    assert "ZN" in names and "FGBL" in names and "KC" in skipped           # no broker schedule researched for ICE US
    for root, t in cm.terms:
        for k, src in t.sources().items():
            assert src.for_window(date(2010, 1, 4), date(2019, 12, 31)).cls != "known", (root, k)
    eu = names["FGBL"]
    assert eu.fee_currency == "EUR" and eu.exchange_fee.source.kind == "published_schedule"
    assert names["ZN"].exchange_fee.source.kind == "scenario"              # CME fee unreadable: the default
