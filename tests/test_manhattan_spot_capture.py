"""Spot FX as a run source (H.10 through FRED, CBRT bulletins): capture with first-seen records, ingest, and the fx
domain of a vendor panel mixing both sources. Synthetic files in the real layouts only; nothing is downloaded."""
from __future__ import annotations

import json
from datetime import date, datetime, timedelta, timezone

import pytest

from manhattan import roles
from manhattan.marketdata import fixture_panels as FP
from manhattan.marketdata import reference as REF
from manhattan.marketdata import spot_capture as SC
from manhattan.marketdata.errors import ProvenanceError
from manhattan.marketdata.store import DatasetStore

FENCE = roles.Fence(date(2019, 12, 31), {}, False)


def _plan(tmp_path):
    p = tmp_path / "inst.json"
    p.write_text(json.dumps({"instruments": list(FP.SPOT_RECORDS)}))
    return REF.spot_plan(p)


def test_spot_plan_reads_free_fixings_only(tmp_path):
    plan = _plan(tmp_path)
    assert plan["h10"] == {"SYNDEXUSEU": "FX_SYNEURUSD", "SYNDEXJPUS": "FX_SYNUSDJPY"}
    assert plan["cbrt"] == {"USD": "FX_SYNUSDTRY"}
    assert plan["order"] == ("FX_SYNEURUSD", "FX_SYNUSDJPY", "FX_SYNUSDTRY")
    assert "no free fixing" in plan["left_out"]["FX_SYNUSDPLN"]
    real = REF.spot_plan()                                     # the draft itself: 19 H.10 pairs and TRY
    assert len(real["h10"]) == 19 and real["cbrt"] == {"USD": "FX_USDTRY"} and len(real["left_out"]) == 8


def test_capture_keeps_first_seen_records_absences_and_respects_the_fence(tmp_path):
    plan = _plan(tmp_path)
    calls, holiday = [], date(2019, 1, 1)
    clock = iter(datetime(2026, 12, 21, 10, tzinfo=timezone.utc) + timedelta(seconds=k) for k in range(10 ** 6))
    out = tmp_path / "cap"
    c1 = SC.capture(out, plan, date(2018, 12, 20), date(2019, 1, 31),
                    fetch=FP.synthetic_spot_fetch(absent={holiday}, calls=calls), now=lambda: next(clock), fence=FENCE)
    assert c1["absent"] == 1 and c1["fetched"] == 2 + 31 - 1 and c1["kept"] == 0      # 31 weekdays, one holiday
    assert all("coed=2019-01-31" in u for u in calls if "fredgraph" in u)          # nothing after --end is asked for
    first = {json.loads(x)["file"]: json.loads(x)["retrieved_utc"] for x in (out / "capture.jsonl").read_text().splitlines()}
    calls.clear()
    c2 = SC.capture(out, plan, date(2018, 12, 20), date(2019, 1, 31), fetch=FP.synthetic_spot_fetch(calls=calls),
                    now=lambda: next(clock), fence=FENCE)
    assert c2["fetched"] == 0 and c2["kept"] == 33 and calls == []                  # captured files are never re-read
    again = {json.loads(x)["file"]: json.loads(x)["retrieved_utc"] for x in (out / "capture.jsonl").read_text().splitlines()}
    assert again == first
    with pytest.raises(ProvenanceError, match="fence"):
        SC.capture(out, plan, date(2019, 1, 1), date(2020, 1, 2), fetch=FP.synthetic_spot_fetch(), fence=FENCE)


def test_ingest_checks_every_file_against_its_capture_record(tmp_path):
    plan = _plan(tmp_path)
    out = tmp_path / "cap"
    SC.capture(out, plan, date(2019, 1, 2), date(2019, 1, 31), fetch=FP.synthetic_spot_fetch(), fence=FENCE)
    srcs = SC.sources(8 * 24 * 60, 960, "synthetic test", "synthetic test")
    res = SC.ingest_capture(out, plan, DatasetStore(tmp_path / "store"), srcs, fence=FENCE)
    assert len(res["dataset_ids"]) == 2 and set(res["sources"]) == {"fred_h10", "cbrt_indicative"}
    assert res["rows"] == 2 * 22 + 22                                               # 22 weekdays, one value each
    (out / "cbrt" / "20190115.xml").write_bytes(b"<Tarih_Date/>")
    with pytest.raises(ProvenanceError, match="capture record"):
        SC.ingest_capture(out, plan, DatasetStore(tmp_path / "store2"), srcs, fence=FENCE)


def test_ingest_refuses_a_cbrt_capture_with_too_many_absent_days(tmp_path):
    plan = _plan(tmp_path)
    out = tmp_path / "cap"
    gone = {date(2019, 1, 1) + timedelta(days=k) for k in range(10)}
    SC.capture(out, plan, date(2019, 1, 1), date(2019, 1, 31), fetch=FP.synthetic_spot_fetch(absent=gone), fence=FENCE)
    srcs = SC.sources(8 * 24 * 60, 960, "synthetic test", "synthetic test")
    with pytest.raises(ProvenanceError, match="archive path"):
        SC.ingest_capture(out, plan, DatasetStore(tmp_path / "store"), srcs, fence=FENCE)
