"""G02 engineering: the H.10 universe through the runner's real entry point, on SYNTHETIC H.10-shaped bytes.

No network; the ledger is a local bare repository; the batch is a labelled synthetic pipeline fixture (not G02).
"""
from __future__ import annotations

import json
from datetime import datetime, timezone

import pytest

from manhattan.ops import data as D
from manhattan.ops import h10_rehearsal as H
from manhattan.ops import runner as R

UTC = timezone.utc


def t(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def test_synthetic_h10_follows_the_weekly_release():
    src = D.SOURCES["fred_DEXMXUS"]
    last = lambda s: D.parse(src, D.synthetic_h10_csv(src, t(s)))[-1][1]          # noqa: E731
    assert last("2026-11-16T21:14:00Z") == "2026-11-06"           # Monday before 16:15 New York: last week's release
    assert last("2026-11-16T21:16:00Z") == "2026-11-13"           # after it: the previous week's dailies
    assert last("2026-11-20T23:30:00Z") == "2026-11-13"           # nothing new until the next Monday
    raw = D.synthetic_h10_csv(src, t("2026-11-17T23:30:00Z")).decode()
    assert raw.splitlines()[0] == "observation_date,DEXMXUS"
    assert "2026-11-11,." in raw                                   # Veterans Day: no data, as FRED shows it
    assert raw == D.synthetic_h10_csv(src, t("2026-11-18T23:30:00Z")).decode()   # a re-fetch is identical
    with pytest.raises(ValueError):
        D.synthetic_h10_csv(D.SOURCES["synthetic"], t("2026-11-17T23:30:00Z"))


@pytest.mark.parametrize("argv", [
    ["nightly", "--rehearsal-h10", "--sources", "fred_DEXBZUS"],                         # without --rehearsal
    ["nightly", "--rehearsal", "--sources", "fred_DEXBZUS"],                             # H.10 names, no flag
    ["nightly", "--rehearsal", "--rehearsal-h10", "--sources", "fred_DEXBZUS,unknown"],
])
def test_synthetic_h10_bytes_only_in_a_rehearsal(tmp_path, argv):
    remote = tmp_path / "remote.git"
    remote.mkdir()
    (remote / "HEAD").write_text("ref: refs/heads/main\n")
    rc = R.main([*argv, "--ledger-dir", str(tmp_path / "x"), "--remote", str(remote),
                 "--batches", str(tmp_path / "b"), "--asof", "2026-11-16"])
    assert rc == 1 and not (tmp_path / "x").exists()


def test_h10_rehearsal_through_the_entry_point(tmp_path):
    r = H.rehearse(root=tmp_path)
    assert r["passed"], json.dumps(r["runs"], indent=1)
    assert r["fixture"] and r["channel"] == "adaptive" and r["registration_channels"] == ["adaptive"]
    assert r["registration_status"] == ["witnessed"] and r["first_observation"] == ["2026-11-13"]
    n = r["registered_predictions"]
    assert n == 2                                                   # one hypothesis, a two-point grid
    # weekly source: nothing observed until the Monday release, then the whole week at once, none late
    by = {x["step"]: x for x in r["runs"]}
    assert by["nightly 2026-11-16"]["observations_new"] == by["nightly 2026-11-17"]["observations_new"] == 0
    assert by["nightly 2026-11-23"]["observations_new"] == 5 * n
    assert r["observation_dates"] == ["2026-11-16", "2026-11-17", "2026-11-18", "2026-11-19", "2026-11-20"]
    assert r["reconstructed_observations"] == 0 and r["missed_observations"] == 0
    assert by["nightly 2026-11-23 rerun"]["observations_new"] == 0
    # every night's attempts registered; the killed one aborted and retried; nothing failed or left open
    assert r["total_attempts"] == 6 * n and r["aborted_attempts"] == n and r["completed_attempts"] == 5 * n
    assert r["access_reconciled"] and r["violations"] == [] and r["independent_statistical_tests"] is None
    assert by["nightly 2026-11-18 restart"]["attempts_recovered"] == n
    text = json.dumps(r)
    for word in ("net", "gross", "sharpe", "pnl", "return"):       # counts and words only
        assert f'"{word}"' not in text


def test_a_reply_in_the_generators_shape_goes_through_unchanged(tmp_path):
    """The path N3's G02 records will take: a reply file, validated by parse_reply, frozen with its channel."""
    reply = json.loads(H.fixture_reply())
    reply["families"][0]["hypotheses"][0]["grid"] = {"end_day": [31]}
    reply["families"][0]["hypotheses"][0]["grid_justification"] = {}
    r = H.rehearse(json.dumps(reply), "adaptive", root=tmp_path)
    assert r["passed"] and not r["fixture"] and r["registered_predictions"] == 1


def test_a_later_cutoff_is_rehearsed_by_shifting_whole_weeks(tmp_path):
    """G02's draft has data_cutoff 2026-11-29: shifting three weeks keeps weekdays and the H.10 release rhythm."""
    reply = json.loads(H.fixture_reply())
    reply["families"][0]["hypotheses"][0]["timing"]["data_cutoff"] = "2026-11-29"
    r = H.rehearse(json.dumps(reply), "adaptive", root=tmp_path, shift_weeks=3)
    assert r["passed"] and r["eligible_predictions"] == r["registered_predictions"] == 2
    assert r["first_observation"] == ["2026-12-04"] and r["observation_dates"][0] == "2026-12-07"
    unshifted = H.rehearse(json.dumps(reply), "adaptive", root=tmp_path / "u")
    assert unshifted["eligible_predictions"] == 0                          # cutoff after registration
    assert "data_cutoff_after_registration" in unshifted["ineligible_reasons"]
