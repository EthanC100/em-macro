"""Q048: a night PR into dev that still waits for review keeps the night-worker going.

pr-review is disabled, so only night-worker step 2 reviews PRs into dev, and step 1 ends the run unless
``guard next`` says night-worker. With the approved queue empty the guard said stop, so the PR was stranded (PR #127
for Q047; PR #113 waited 21 days). Now ``next_routine`` and ``next_for_worker`` answer night-worker, naming the PR,
when a PR is reviewable: from ``night/*``, base dev, title ``Qnnn:`` of an in-progress item, not a draft, opened over
20 minutes ago, no Opposition comment, and no night-worker release this night later than its opening (no loop).

Fixture state, config, items and PR list passed in as arguments; no network. Only ``guard.main`` fetches the PR list.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path

import pytest
import yaml

from nightshift import config as C
from nightshift import guard as G
from nightshift import morning as M
from nightshift import queue as Q
from nightshift import state as S

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests/fixtures/night/night.yaml"
NOW = datetime.fromisoformat("2026-12-24T23:40:00+08:00")         # 15:40Z: chain window, no busy window
NIGHT = "2026-12-24"
OPENED = "2026-12-24T15:00:00Z"                                    # 40 minutes before NOW
URL = "https://github.com/EthanC100/em-macro/pull/127"


def _cfg(hyp: int = 3) -> dict:
    c = yaml.safe_load(FIXTURE.read_text(encoding="utf-8"))
    c["explorer"]["max_hypotheses_per_night"] = hyp
    return c


def _items(approved: int = 0) -> list[dict]:
    rows = [("Q001", "done"), ("Q002", "blocked"), ("Q047", "in-progress")]
    rows += [(f"Q05{i}", "approved") for i in range(approved)]
    return [{"id": q, "type": "bug", "status": s, "title": f"t {q}", "acceptance test": "x", "branch/PR": "",
             "opposition": "no block, p=50%", "ledger diff": "none"} for q, s in rows]


def _pr(**kw) -> dict:
    pr = {"number": 127, "title": "Q047: Morning report lists a normal empty-queue chain stop", "url": URL,
          "head": "night/Q047-empty-queue-normal-stop", "base": "dev", "draft": False, "created_at": OPENED,
          "comments": []}
    return pr | kw


def _st(last_kind: str | None = "worker", runs: int = 1, log=()) -> dict:
    return S.empty() | {"night": NIGHT, "runs_used": runs, "last_kind": last_kind, "log": list(log)}


def _release(finished: str, routine: str = "night-worker") -> dict:
    return {"routine": routine, "started_at": finished, "finished_at": finished, "outcome": "ok", "items": ["Q047"],
            "run": 1}


def _next(st=None, items=None, hyp=3, ran=0, prs=(), now=NOW, gate=()):
    return G.next_routine(now, _cfg(hyp), json.loads(json.dumps(st or _st())), items or _items(), ran,
                          explorer_gate=list(gate), prs=prs)


def _worker(st=None, items=None, busy=(), prs=(), now=NOW):
    return G.next_for_worker(now, _cfg(), json.loads(json.dumps(st or _st())), items or _items(),
                             None if busy is None else list(busy), prs=prs)


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    """urlopen raises and records its calls: nothing but guard.main may try to fetch."""
    calls = []

    def boom(req, *a, **k):
        calls.append(getattr(req, "full_url", req))
        raise OSError("network disabled in this test")
    monkeypatch.setattr(urllib.request, "urlopen", boom)
    monkeypatch.setattr(G, "gate_reasons", lambda: ["closed (fixture)"])    # never git/network for the gate
    return calls


# ------------------------------------------------------------------- (1) a reviewable PR keeps the worker going
@pytest.mark.parametrize("hyp, ran, last_kind", [(3, 3, "worker"), (3, 0, "worker"), (3, 0, None), (3, 0, "explorer")])
def test_q048_reviewable_pr_answers_night_worker_and_names_it(hyp, ran, last_kind):
    """Approved queue empty, explorer done or with runs left (gate open): night-worker, naming the PR."""
    assert _next(_st(last_kind), hyp=hyp, ran=ran, prs=[])["next"] in ("stop", "night-explorer")   # today's answer
    v = _next(_st(last_kind), hyp=hyp, ran=ran, prs=[_pr()])
    assert v["next"] == "night-worker", v
    assert "#127" in v["why"] and "Q047" in v["why"], v
    assert v["review"] == [URL], v


def test_q048_reviewable_pr_answers_night_worker_for_the_looping_worker():
    assert _worker(prs=[])["next"] == "stop"
    v = _worker(prs=[_pr()])
    assert v["next"] == "night-worker" and "#127" in v["why"] and v["review"] == [URL], v


def test_q048_approved_items_still_answer_night_worker():
    assert _next(_st("worker"), items=_items(2), prs=[])["next"] == "night-explorer"     # alternation (gate open)
    assert _next(_st("worker"), items=_items(2), prs=[_pr()])["next"] == "night-worker"  # the waiting PR first
    assert _worker(items=_items(2), prs=[_pr()])["next"] == "night-worker"


# ------------------------------------------------------------------- (2) any failed condition: today's answer
NOT_REVIEWABLE = {
    "not_from_night": dict(head="feature/q047"),
    "base_main": dict(base="main"),
    "draft": dict(draft=True),
    "no_qid_title": dict(title="Morning report wording"),
    "qid_not_at_start": dict(title="Fix for Q047: wording"),
    "item_done": dict(title="Q001: done item"),
    "item_blocked": dict(title="Q002: blocked item"),
    "item_unknown": dict(title="Q999: not in the queue"),
    "ten_minutes_old": dict(created_at="2026-12-24T15:30:00Z"),
    "exactly_twenty_minutes": dict(created_at="2026-12-24T15:20:00Z"),
    "opposition_comment": dict(comments=["**The Opposition (claude-opus-5-5): advisory, no block, p(works)=86%.**"]),
    "unparseable_date": dict(created_at="yesterday"),
}


@pytest.mark.parametrize("case", sorted(NOT_REVIEWABLE))
@pytest.mark.parametrize("hyp, ran", [(3, 3), (3, 0)])
def test_q048_unreviewable_pr_gives_todays_answer(case, hyp, ran):
    pr = _pr(**NOT_REVIEWABLE[case])
    assert _next(hyp=hyp, ran=ran, prs=[pr]) == _next(hyp=hyp, ran=ran, prs=[])
    assert _worker(prs=[pr]) == _worker(prs=[])
    assert _worker(prs=[pr])["next"] == "stop"


def test_q048_other_comments_do_not_count_as_review():
    pr = _pr(comments=["Ethan: looks fine", "CI is green"])
    assert _worker(prs=[pr])["next"] == "night-worker"


# ------------------------------------------------------------------- (3) no loop
def test_q048_release_this_night_after_the_opening_retires_the_pr():
    st = _st(log=[_release("2026-12-24T23:20:00+08:00")])        # 15:20Z, after the 15:00Z opening
    assert _next(st, prs=[_pr()]) == _next(st, prs=[])                       # explorer runs left: alternation
    assert _next(st, prs=[_pr()], ran=3)["next"] == "stop"                   # explorer done: stop
    assert _worker(st, prs=[_pr()])["next"] == "stop"


def test_q048_earlier_releases_do_not_retire_the_pr():
    log = [_release("2026-12-24T22:50:00+08:00"),                 # this night, before the opening
           _release("2026-12-25T00:30:00+08:00"),                 # 24 Dec 16:30Z: later, but tomorrow's night ...
           _release("2026-12-24T23:30:00+08:00", routine="night-explorer"),   # not a worker
           _release("2026-12-24T23:30:00+08:00", routine="pr-review")]
    # ... seen from tomorrow night, a release of the night of 24 Dec does not retire a PR opened on 24 Dec
    tomorrow = datetime.fromisoformat("2026-12-25T23:40:00+08:00")
    st = S.empty() | {"night": "2026-12-25", "runs_used": 0, "log": log}
    assert G.next_for_worker(tomorrow, _cfg(), st, _items(), [], prs=[_pr()])["next"] == "night-worker"
    assert _worker(_st(log=log[:1] + log[2:]), prs=[_pr()])["next"] == "night-worker"


def test_q048_simulated_night_reviews_once_then_stops():
    """guard next -> night-worker -> a merge-only pass released (outcome merged, --items Q047) -> guard next: stop,
    although the PR stays open (left for Ethan)."""
    st = _st()
    assert _next(st, prs=[_pr()], ran=3)["next"] == "night-worker"
    S.release(st, "night-worker", NOW + timedelta(minutes=5), "merged", ["Q047"], note="reviewed PR #127")
    later = NOW + timedelta(minutes=6)
    v = _next(st, prs=[_pr()], ran=3, now=later)
    assert v["next"] == "stop" and v["why"].startswith("nothing left to do"), v
    assert G.next_for_worker(later, _cfg(), json.loads(json.dumps(st)), _items(), [], prs=[_pr()])["next"] == "stop"


# ------------------------------------------------------------------- (4) the stops still stop
@pytest.mark.parametrize("case", ["cap", "after_0500", "chain_stopped"])
def test_q048_next_routine_stops_still_stop(case):
    st, now = _st(), NOW
    if case == "cap":
        st["runs_used"] = 12
    elif case == "after_0500":
        now = datetime.fromisoformat("2026-12-25T05:01:00+08:00")
        st["log"] = []
    elif case == "chain_stopped":
        st["chain_stopped"] = {"reason": "x", "at": "y"}
    v = _next(st, prs=[_pr()], now=now)
    assert v["next"] == "stop", v


@pytest.mark.parametrize("case", ["cap", "after_0500", "chain_stopped", "busy", "api_unreadable"])
def test_q048_next_for_worker_stops_still_stop(case):
    st, now, busy = _st(), NOW, []
    if case == "cap":
        st["runs_used"] = 12
    elif case == "after_0500":
        now = datetime.fromisoformat("2026-12-25T05:01:00+08:00")
    elif case == "chain_stopped":
        st["chain_stopped"] = {"reason": "x", "at": "y"}
    elif case == "busy":
        busy = ["ledger-daily"]
    elif case == "api_unreadable":
        busy = None
    v = _worker(st, busy=busy, prs=[_pr()], now=now)
    assert v["next"] == "stop", v


# ------------------------------------------------------------------- (5) a failed lookup: today's answer + suffix
@pytest.mark.parametrize("hyp, ran", [(3, 3), (3, 0)])
def test_q048_failed_lookup_gives_todays_answer_with_a_suffix(hyp, ran):
    today, v = _next(hyp=hyp, ran=ran, prs=[]), _next(hyp=hyp, ran=ran, prs=None)
    assert v["next"] == today["next"], v
    assert v["why"].startswith(today["why"]) and v["why"] != today["why"], v
    assert "open PRs into dev" in v["why"], v
    tw, w = _worker(prs=[]), _worker(prs=None)
    assert w["next"] == tw["next"] == "stop" and w["why"].startswith(tw["why"]) and "open PRs into dev" in w["why"]
    for r in (v["why"], w["why"]):                      # the morning report still reads it as a normal end of night
        if r.startswith(("nothing left", "no approved")):
            assert M.normal_stop(r), r


# ------------------------------------------------------------------- (6) only main() fetches
def test_q048_pure_functions_never_fetch(no_network):
    _next(prs=[_pr()])
    _next(prs=[])
    _worker(prs=[_pr()])
    G.next_routine(NOW, _cfg(), _st(), _items(), 3, explorer_gate=[])         # prs omitted: no PRs, no fetch
    G.next_for_worker(NOW, _cfg(), _st(), _items(), [])
    assert no_network == []


def _api(pulls, comments=None):
    """A fake GitHub REST fetch for open_dev_prs."""
    seen = []

    def fetch(url):
        seen.append(url)
        if "/pulls?" in url:
            return pulls
        if "/comments" in url:
            return comments if comments is not None else []
        raise AssertionError(url)
    return fetch, seen


API_PR = {"number": 127, "title": "Q047: wording", "html_url": URL, "draft": False, "created_at": OPENED,
          "head": {"ref": "night/Q047-x"}, "base": {"ref": "dev"}}


def test_q048_open_dev_prs_normalises_the_api():
    fetch, seen = _api([API_PR, API_PR | {"number": 5, "head": {"ref": "feature/x"}}],
                       [{"body": "**The Opposition (claude-opus-5-5): no block**"}])
    prs = G.open_dev_prs(fetch=fetch)
    assert prs[0] == {"number": 127, "title": "Q047: wording", "url": URL, "head": "night/Q047-x", "base": "dev",
                      "draft": False, "created_at": OPENED,
                      "comments": ["**The Opposition (claude-opus-5-5): no block**"]}
    assert prs[1]["number"] == 5 and prs[1]["comments"] == []
    assert "state=open" in seen[0] and "base=dev" in seen[0]
    assert sum("/comments" in u for u in seen) == 1               # comments only for night/* candidates
    assert G.open_dev_prs(fetch=lambda u: None) is None
    assert G.open_dev_prs(fetch=_api([API_PR], None)[0]) is not None
    assert G.open_dev_prs(fetch=lambda u: [API_PR] if "/pulls?" in u else None) is None   # comments unreadable


@pytest.fixture
def cli(monkeypatch, tmp_path, capsys):
    """guard.main against fixture config, state and queue (Q047 in-progress), Actions API patched."""
    rows = "\n".join(f"| {it['id']} | bug | {it['status']} | t | x |  | no block, p=50% | none |" for it in _items())
    p = tmp_path / "queue.md"
    p.write_text("<!-- queue:start -->\n| id | type | status | title | acceptance test | branch/PR | opposition | "
                 "ledger diff |\n|---|---|---|---|---|---|---|---|\n" + rows + "\n<!-- queue:end -->\n",
                 encoding="utf-8")
    monkeypatch.setattr(Q, "QUEUE", p)
    monkeypatch.setattr(C, "load_main", lambda *a, **k: _cfg())
    monkeypatch.setattr(S, "load", lambda *a, **k: _st())
    monkeypatch.setattr(G, "busy_runs", lambda cfg, **k: [])

    def run(*argv):
        code = G.main([*argv, "--now", NOW.isoformat()])
        return code, json.loads(capsys.readouterr().out)
    return run


def test_q048_main_fetches_and_reports_a_failed_lookup(cli, no_network):
    code, v = cli("next", "--for", "night-worker")
    assert code == 4 and v["next"] == "stop" and "open PRs into dev" in v["why"], v
    assert any("/pulls?" in u for u in no_network), no_network
    code, v = cli("next")
    assert v["next"] == "stop" and "open PRs into dev" in v["why"], v


def test_q048_main_answers_night_worker_for_a_waiting_pr(cli, monkeypatch):
    monkeypatch.setattr(G, "_fetch", _api([API_PR])[0])
    code, v = cli("next", "--for", "night-worker")
    assert code == 0 and v["next"] == "night-worker" and "#127" in v["why"], v
    code, v = cli("next")
    assert code == 0 and v["next"] == "night-worker" and "#127" in v["why"], v


EXISTING = ["tests/test_nightshift.py", "tests/test_night_main_config.py", "tests/test_q011_chain_stop_in_report.py",
            "tests/test_q017_state_records_cap.py", "tests/test_q020_worker_loop_guard.py",
            "tests/test_q047_empty_queue_stop_is_normal.py"]


def test_q048_existing_guard_tests_pass_with_urlopen_raising(tmp_path):
    """The existing guard, Q011, Q017, Q020 and Q047 tests (and Q019's guard tests) pass unchanged offline."""
    (tmp_path / "q048_offline.py").write_text(
        "import urllib.request\n"
        "def _boom(*a, **k):\n    raise OSError('urlopen disabled (Q048 offline run)')\n"
        "def pytest_configure(config):\n    urllib.request.urlopen = _boom\n", encoding="utf-8")
    env = os.environ | {"PYTHONPATH": os.pathsep.join([str(tmp_path), str(ROOT), os.environ.get("PYTHONPATH", "")])}
    for args in (EXISTING, ["tests/test_q019_explorer_data_loader.py", "-k", "guard"]):
        r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-p", "q048_offline",
                            *args], cwd=ROOT, env=env, capture_output=True, text=True, timeout=600)
        assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-2000:]
