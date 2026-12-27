"""Q047: a normal empty-queue chain stop is not listed under "Failed or empty runs".

Sessions record the stop reason as free text, mostly guard.next's "nothing left to do: approved queue empty and
explorer done for the night" without the "nothing left to do:" prefix, or a variant of it ("approved queue empty
after Q041", "no approved items remain after Q035", "night-worker: approved queue empty, ..."). NORMAL_STOPS missed
these, so 9 of the 10 stops listed in the reports of 19 Nov - 23 Dec were normal ends of night.

A new empty-queue prefix is a prefix match, never a substring match, and is normal only when every later clause is a
known benign one (an item merged, a PR left open or awaiting review, the explorer done, off or gated): a real failure
appended after it ("approved queue empty; tests failed on dev") is still listed.

Fixture state, config and queue only (never the live docs/agent-state.json, config/night.yaml or the remote).
"""
from __future__ import annotations

from datetime import date

import pytest

from nightshift import config as C
from nightshift import morning as M
from nightshift import state as S

DAY = date(2026, 12, 23)                  # the morning of 23 Dec reports the night of 22 Dec
NIGHT = "2026-12-22"
AT = "2026-12-22T23:01:00+08:00"
CFG = {"run_cap": 12, "safe_mode": {"enabled": False, "run_cap": 4},
       "window": {"start": "22:30", "chain_stop": "05:00", "promote": "05:30", "promote_latest": "07:30"},
       "explorer": {"max_hypotheses_per_night": 3}}
QUEUE = ("<!-- queue:start -->\n| id | type | status | title | acceptance test | branch/PR | opposition | ledger diff |\n"
         "|---|---|---|---|---|---|---|---|\n<!-- queue:end -->\n")

NORMAL = [
    "approved queue empty and explorer done for the night",
    "approved queue empty and explorer off (max_hypotheses_per_night 0)",
    "approved queue empty after Q041",
    "approved queue empty; Q042 merged (PR #118)",
    "no approved items remain after Q035; PR #113 left open for the next night-worker's step 2",
    "night-worker: approved queue empty, explorer done (guard next = stop)",
]
LISTED = [
    "dev conflicts with main: docs/queue.md",
    "approved queue empty; dev conflicts with main: docs/queue.md",
    "approved queue empty; tests failed on dev",
    "busy: ledger-daily running",
]


def _state(reason, at) -> dict:
    st = S.empty()
    st.update(night=NIGHT, log=[])
    st["chain_stopped"] = {"reason": reason, "at": at}
    return st


def _failed_section(monkeypatch, tmp_path, st: dict) -> list[str]:
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs/queue.md").write_text(QUEUE, encoding="utf-8")
    monkeypatch.setattr(M, "ROOT", tmp_path)
    monkeypatch.setattr(S, "load", lambda *a, **k: st)
    monkeypatch.setattr(C, "load", lambda *a, **k: CFG)
    monkeypatch.setattr(C, "load_main", lambda *a, **k: CFG, raising=False)
    monkeypatch.setattr(M, "promoted", lambda *a, **k: "no - fixture")
    monkeypatch.setattr(M, "merged_into_dev", lambda *a, **k: [])
    monkeypatch.setattr(M, "janus_section", lambda *a, **k: ["fixture"])
    monkeypatch.setattr(M, "janus_records", lambda *a, **k: ([], ""))
    monkeypatch.setattr(M, "status_section", lambda *a, **k: (["fixture"], []))   # no network
    monkeypatch.setattr(M, "v1_rules_state", lambda *a, **k: None)
    monkeypatch.setattr(M, "v1_rules_section", lambda *a, **k: ["fixture"])
    monkeypatch.setattr(M, "lab_section", lambda *a, **k: ["fixture"])
    monkeypatch.setattr(M, "on_branch", lambda *a, **k: pytest.fail("no merged run in the fixture: git not needed"))
    lines = M.build(DAY, "origin/dev", []).splitlines()
    i = lines.index("**Failed or empty runs:**")
    out = []
    for l in lines[i + 1:]:
        if not l.startswith("- "):
            break
        out.append(l[2:])
    return out


@pytest.mark.parametrize("reason", NORMAL)
def test_q047_empty_queue_stop_is_normal(reason):
    assert M.normal_stop(reason), reason
    assert M.chain_stop_line(_state(reason, AT), NIGHT) is None


@pytest.mark.parametrize("reason", NORMAL)
def test_q047_empty_queue_stop_not_in_report(monkeypatch, tmp_path, reason):
    assert _failed_section(monkeypatch, tmp_path, _state(reason, AT)) == ["none (outputs verified)"]


@pytest.mark.parametrize("reason", LISTED + [""])
def test_q047_real_failure_still_listed(monkeypatch, tmp_path, reason):
    assert not M.normal_stop(reason), reason
    want = f"chain stopped 23:01: {M._short(reason) or '(no reason given)'}"
    assert M.chain_stop_line(_state(reason, AT), NIGHT) == want
    assert _failed_section(monkeypatch, tmp_path, _state(reason, AT)) == [want]


@pytest.mark.parametrize("reason", [
    "the approved queue empty and explorer done",          # substring, not a prefix
    "conflict: approved queue empty",
    "night-worker: dev conflicts with main: docs/queue.md",
    "approved queue empty, tests failed on dev",
    "no approved items remain; PR #113 failed review",
])
def test_q047_prefix_only_never_substring(reason):
    assert not M.normal_stop(reason), reason


def test_q047_stop_from_another_night_not_listed(monkeypatch, tmp_path):
    st = _state("approved queue empty; tests failed on dev", "2026-12-21T23:01:00+08:00")
    assert M.chain_stop_line(st, NIGHT) is None
    assert _failed_section(monkeypatch, tmp_path, st) == ["none (outputs verified)"]
