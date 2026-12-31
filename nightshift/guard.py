"""May a night run start now, and which routine runs next?

``python -m nightshift.guard check <routine>`` prints a JSON verdict and exits 0 (go) or 4 (do not run). Reasons:
outside the window, the night's cap reached, the chain was stopped, or an existing writer is busy:
* a workflow in ``busy_workflows`` queued or in progress (public GitHub Actions API, read only, no token);
* a fixed window in ``busy_windows_utc`` (the Janus daily review, the rebalance day).
If the Actions API cannot be read, the run does not start (fail safe) unless ``--allow-unknown`` is given.

``python -m nightshift.guard next`` prints the routine that should run next: ``night-worker`` while the approved
queue has items, alternating with ``night-explorer``; ``night-explorer`` when the approved queue is empty and
explorer hypotheses remain for the night; ``stop`` when nothing is left, the cap is reached or it is after 05:00.

``python -m nightshift.guard next --for night-worker`` (Q020) is the question a looping night-worker asks before each
item: ``night-worker`` (exit 0) while approved items remain and ``check night-worker`` passes (window, cap, chain
stopped, busy writers, Actions API readable), else ``stop`` (exit 4). It never answers ``night-explorer``, whatever
``max_hypotheses_per_night`` says. Plain ``next`` and ``check`` are unchanged.

Q019: night-explorer is gated. ``check night-explorer``, ``next`` and ``state acquire night-explorer`` never let it
run until origin/main (fetched fresh) has the built exploration manifest (config/exploration_manifest.json), its
CODEOWNERS protected block covers the loader, the sandbox, the manifest and nightshift/logs.py, and its night-explorer
routine makes the sandbox with main's own code (``explore_data.explorer_gate``). The gate is evaluated whenever a caller
does not pass it, and if it cannot be evaluated it is closed (fail safe). ``explore_sandbox create``, run from main's
extracted code, applies the same gate again.

Q048: a night PR into dev that waits for review keeps the worker going (night-worker step 2 is the only reviewer
while pr-review is disabled). Both ``next`` and ``next --for night-worker`` answer ``night-worker``, naming the PR,
when an open PR is reviewable: head ``night/*``, base dev, title ``Qnnn:`` of an in-progress item, not a draft,
opened over 20 minutes ago, no Opposition comment, and no night-worker run logged as finished this night after its
opening (so each PR brings the worker back at most once a night: no loop). The window, cap, chain stop and busy
writers still stop first. If the PR list cannot be read, the answer is the one without this rule, with the failure
as a suffix. Only ``main`` fetches the list (public REST API, read only, no token); the functions take it as ``prs``.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.request
from datetime import datetime, timedelta

from . import config as C
from . import explore_data as ED
from . import queue as Q
from . import state as S

REPO = "EthanC100/em-macro"
API = f"https://api.github.com/repos/{REPO}/actions/runs"
PULLS = f"https://api.github.com/repos/{REPO}/pulls?state=open&base=dev&per_page=50"
ISSUES = f"https://api.github.com/repos/{REPO}/issues"
REVIEW_AFTER = timedelta(minutes=20)              # night-worker step 2 reviews PRs opened more than 20 minutes ago
OPPOSITION_MARK = "The Opposition"                # pr-review step 3 comments "**The Opposition (model): ...**"
PR_QID = re.compile(r"^\s*(Q\d+)\s*:")
PRS_UNREAD = "open PRs into dev could not be read (GitHub API), so a waiting night PR was not considered"


def busy_runs(cfg: dict, fetch=None) -> list[str] | None:
    """Names of busy workflows queued or in progress, or None if the API could not be read."""
    fetch = fetch or _fetch
    names = set(cfg.get("busy_workflows") or [])
    out = []
    for status in ("in_progress", "queued"):
        d = fetch(f"{API}?status={status}&per_page=50")
        if d is None:
            return None
        out += [r["name"] for r in d.get("workflow_runs", []) if r.get("name") in names]
    return sorted(set(out))


def _fetch(url: str):
    try:
        req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json",
                                                   "User-Agent": "em-macro-night-shift"})
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read().decode())
    except Exception:
        return None


def open_dev_prs(fetch=None) -> list[dict] | None:
    """Q048: open PRs into dev with the bodies of their comments (comments read for night/* candidates only), or
    None if any lookup failed."""
    fetch = fetch or _fetch
    d = fetch(PULLS)
    if not isinstance(d, list):
        return None
    out = []
    for p in d:
        pr = {"number": p.get("number"), "title": p.get("title") or "", "url": p.get("html_url"),
              "head": (p.get("head") or {}).get("ref") or "", "base": (p.get("base") or {}).get("ref") or "",
              "draft": bool(p.get("draft")), "created_at": p.get("created_at"), "comments": []}
        if pr["head"].startswith("night/") and pr["base"] == "dev" and not pr["draft"]:
            c = fetch(f"{ISSUES}/{pr['number']}/comments?per_page=100")
            if not isinstance(c, list):
                return None
            pr["comments"] = [x.get("body") or "" for x in c if isinstance(x, dict)]
        out.append(pr)
    return out


def _ts(s) -> datetime | None:
    try:
        t = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
        return t if t.tzinfo else None
    except ValueError:
        return None


def reviewable_prs(now: datetime, st: dict, items: list[dict], prs) -> list[dict]:
    """Q048: the open night PRs into dev that night-worker step 2 would review now and that no night-worker run of
    this night has finished after (st already rolled to now's night)."""
    status = {it["id"]: it["status"] for it in items}
    night = C.night_of(now)
    worker_ends = [t for t in (_ts(e.get("finished_at")) for e in st.get("log", [])
                               if e.get("routine") == "night-worker") if t and C.night_of(t) == night]
    out = []
    for pr in prs or []:
        m, opened = PR_QID.match(pr.get("title") or ""), _ts(pr.get("created_at"))
        if not (str(pr.get("head") or "").startswith("night/") and pr.get("base") == "dev" and not pr.get("draft")
                and m and status.get(m.group(1)) == "in-progress" and opened and now - opened > REVIEW_AFTER):
            continue
        if any(OPPOSITION_MARK in (c or "") for c in pr.get("comments") or []):
            continue
        if any(t > opened for t in worker_ends):
            continue
        out.append(pr | {"qid": m.group(1)})
    return out


def _pr_turn(now: datetime, st: dict, items: list[dict], prs) -> dict | None:
    r = reviewable_prs(now, st, items, prs)
    if not r:
        return None
    names = ", ".join(f"#{p.get('number')} ({p['qid']})" for p in r)
    return {"next": "night-worker", "why": f"open night PR(s) into dev awaiting review: {names}",
            "review": [p.get("url") or f"#{p.get('number')}" for p in r]}


def _unread(v: dict, prs) -> dict:
    """A failed PR lookup (prs None): the answer without the Q048 rule, the failure as a suffix."""
    if prs is None:
        v["why"] = f"{v['why']}; {PRS_UNREAD}"
    return v


def in_busy_window(now: datetime, cfg: dict) -> str | None:
    t = now.astimezone(C.timezone.utc)
    for w in cfg.get("busy_windows_utc") or []:
        if w.get("day_of_month") and t.day != int(w["day_of_month"]):
            continue
        if C.hhmm(w["start"]) <= t.time() < C.hhmm(w["end"]):
            return w["name"]
    return None


def gate_reasons() -> list[str]:
    """Q019: why night-explorer may not run (empty = may run). Any failure closes the gate."""
    try:
        return [str(r) for r in ED.explorer_gate()]
    except Exception as e:  # noqa: BLE001 - an unevaluated gate is a closed gate
        return [f"the exploration gate could not be evaluated: {type(e).__name__}: {e}"]


def gate_for(routine: str) -> list[str] | None:
    """The gate's reasons for night-explorer; None (not applicable) for every other routine."""
    return gate_reasons() if routine == "night-explorer" else None


def check(routine: str, now: datetime, cfg: dict, st: dict, busy: list[str] | None,
          allow_unknown: bool = False, explorer_gate: list[str] | None = None) -> dict:
    """``explorer_gate``: the Q019 gate's reasons for night-explorer; a non-empty list refuses it. When it is not
    given (None) for night-explorer, the gate is evaluated here, so no caller can skip it by omission."""
    if routine == "night-explorer" and explorer_gate is None:
        explorer_gate = gate_reasons()
    S.roll_night(st, now)
    cap = C.run_cap(cfg)
    reasons = []
    if routine in ("night-worker", "night-explorer", "night-start"):
        if not C.in_chain_window(now, cfg):
            reasons.append(f"outside the night window ({cfg['window']['start']}-{cfg['window']['chain_stop']} SGT)")
        if st.get("chain_stopped"):
            reasons.append(f"chain stopped: {st['chain_stopped'].get('reason')}")
    if routine in ("night-worker", "night-explorer") and int(st.get("runs_used") or 0) >= cap:
        reasons.append(f"run cap reached ({st['runs_used']} of {cap})")
    if routine == "promote" and not C.in_promote_window(now, cfg):
        reasons.append(f"outside the promote window ({cfg['window']['promote']}-{cfg['window']['promote_latest']} SGT)")
    if routine == "night-explorer" and explorer_gate:
        reasons += [f"night-explorer gated (Q019): {r}" for r in explorer_gate]
    w = in_busy_window(now, cfg)
    if w:
        reasons.append(f"inside the {w} window")
    if busy is None and not allow_unknown:
        reasons.append("could not read the GitHub Actions API: not starting (fail safe)")
    elif busy:
        reasons.append("busy: " + ", ".join(busy) + " running")
    return {"routine": routine, "go": not reasons, "reasons": reasons, "now_sgt": now.astimezone(C.SGT).isoformat(),
            "night": st.get("night"), "runs_used": st.get("runs_used"), "cap": cap}


def next_routine(now: datetime, cfg: dict, st: dict, items: list[dict], explorer_runs_tonight: int,
                 explorer_gate: list[str] | None = None, prs=()) -> dict:
    """``explorer_gate``: the Q019 gate's reasons; non-empty: never night-explorer. When it is not given (None) and
    the explorer would otherwise be next, the gate is evaluated here (fail safe). ``prs``: the open PRs into dev
    (``open_dev_prs``; None = the lookup failed); a reviewable one makes it night-worker (Q048)."""
    S.roll_night(st, now)
    cap = C.run_cap(cfg)
    if st.get("chain_stopped"):
        return {"next": "stop", "why": f"chain stopped: {st['chain_stopped'].get('reason')}"}
    if not C.in_chain_window(now, cfg):
        return {"next": "stop", "why": "after 05:00 SGT (or outside the window)"}
    if int(st.get("runs_used") or 0) >= cap:
        return {"next": "stop", "why": f"run cap reached ({st['runs_used']} of {cap})"}
    return _pr_turn(now, st, items, prs) or _unread(_queue_turn(cfg, st, items, explorer_runs_tonight,
                                                                explorer_gate), prs)


def _queue_turn(cfg: dict, st: dict, items: list[dict], explorer_runs_tonight: int,
                explorer_gate: list[str] | None) -> dict:
    """next_routine's answer from the approved queue and the explorer (unchanged by Q048)."""
    n_appr = len(Q.approved(items))
    explorer_left = explorer_runs_tonight < int((cfg.get("explorer") or {}).get("max_hypotheses_per_night", 3))
    gated = ""
    if n_appr and st.get("last_kind") != "worker":         # the worker's turn whatever the gate says
        return {"next": "night-worker", "why": f"{n_appr} approved item(s)"}
    if explorer_left and explorer_gate is None:
        explorer_gate = gate_reasons()
    if explorer_left and explorer_gate:
        explorer_left, gated = False, "; night-explorer gated (Q019): " + "; ".join(explorer_gate)
    if n_appr and (st.get("last_kind") != "worker" or not explorer_left):
        return {"next": "night-worker", "why": f"{n_appr} approved item(s)"}
    if explorer_left:
        return {"next": "night-explorer", "why": "alternating" if n_appr else "approved queue empty"}
    if n_appr:
        return {"next": "night-worker", "why": f"{n_appr} approved item(s); explorer done for the night{gated}"}
    return {"next": "stop", "why": f"nothing left to do: approved queue empty and explorer done for the night{gated}"}


def next_for_worker(now: datetime, cfg: dict, st: dict, items: list[dict], busy: list[str] | None,
                    prs=()) -> dict:
    """The looping worker's next step: night-worker or stop, never night-explorer (Q020). ``prs`` as in
    next_routine: a reviewable night PR into dev also answers night-worker (Q048)."""
    v = check("night-worker", now, cfg, st, busy)
    if not v["go"]:
        return {"next": "stop", "why": "; ".join(v["reasons"])}
    n_appr = len(Q.approved(items))
    if n_appr:
        return _unread({"next": "night-worker", "why": f"{n_appr} approved item(s)"}, prs)
    return _pr_turn(now, st, items, prs) or _unread({"next": "stop", "why": "no approved items left"}, prs)


def explorer_runs(st: dict) -> int:
    return sum(1 for e in st.get("log", []) if e.get("routine") == "night-explorer"
               and e.get("finished_at") and C.night_of(datetime.fromisoformat(e["finished_at"])).isoformat()
               == st.get("night"))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["check", "next"])
    ap.add_argument("routine", nargs="?", default="night-worker")
    ap.add_argument("--allow-unknown", action="store_true")
    ap.add_argument("--for", dest="for_routine", choices=["night-worker"], default=None,
                    help="with next: answer only night-worker or stop (the looping worker's per-item question)")
    ap.add_argument("--now", default=None, help="ISO timestamp (testing and dry runs)")
    a = ap.parse_args(argv)
    now = datetime.fromisoformat(a.now) if a.now else C.now_utc()
    try:
        cfg = C.load_main()                     # main's config, fetched now: never dev's copy
    except C.MainConfigError as e:
        why = f"could not read main's config/night.yaml: not starting (fail safe): {e}"
        print(json.dumps({"routine": a.routine, "go": False, "reasons": [why]} if a.cmd == "check"
                         else {"next": "stop", "why": why}, indent=1))
        return 4
    st = S.load()
    if a.cmd == "check":
        v = check(a.routine, now, cfg, st, busy_runs(cfg), a.allow_unknown, explorer_gate=gate_for(a.routine))
        print(json.dumps(v, indent=1))
        return 0 if v["go"] else 4
    items = Q.parse(Q.QUEUE.read_text(encoding="utf-8"))
    prs = open_dev_prs()                        # Q048: the only place the PR list is fetched
    if a.for_routine == "night-worker":
        v = next_for_worker(now, cfg, st, items, busy_runs(cfg), prs=prs)
        print(json.dumps(v, indent=1))
        return 0 if v["next"] == "night-worker" else 4
    print(json.dumps(next_routine(now, cfg, st, items, explorer_runs(st), prs=prs), indent=1))   # gate if needed
    return 0


if __name__ == "__main__":
    sys.exit(main())
