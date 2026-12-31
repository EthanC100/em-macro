"""Q049: state.release logs started_at and session only from a lock its own routine holds.

1. With the lock held by promote (acquired_at T1, session S-promote), a night-worker release logs started_at None and
   session None, and leaves the promote lock untouched.
2. A release by the lock's own routine still copies acquired_at and session into the entry and clears the lock.

State dicts in memory only; no network, no state file.
"""
from datetime import datetime

from nightshift import state as S

NOW = datetime.fromisoformat("2026-11-09T23:40:00+08:00")


def _state(lock: dict | None) -> dict:
    return {"lock": lock, "night": None, "runs_used": 0, "last_kind": None, "chain_stopped": False, "log": []}


def test_q049_release_foreign_lock():
    lock = {"routine": "promote", "acquired_at": "T1", "session": "S-promote"}
    s = _state(dict(lock))
    entry = S.release(s, "night-worker", NOW, "ok", items=["Q001"])
    assert entry["started_at"] is None, entry
    assert entry["session"] is None, entry
    assert s["lock"] == lock                     # another routine's lock is left in place, unchanged
    assert s["log"][-1] is entry


def test_q049_release_own_lock_copies_and_clears():
    s = _state({"routine": "promote", "acquired_at": "T1", "session": "S-promote"})
    entry = S.release(s, "promote", NOW, "ok")
    assert entry["started_at"] == "T1"
    assert entry["session"] == "S-promote"
    assert s["lock"] is None


def test_q049_release_without_lock_logs_nulls():
    s = _state(None)
    entry = S.release(s, "night-start", NOW, "ok")
    assert entry["started_at"] is None and entry["session"] is None
    assert s["lock"] is None
