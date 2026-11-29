"""Rehearse a batch on the H.10 universe (``U_FX_H10``) through the runner's real entry point, on SYNTHETIC data.

    python -m manhattan.ops.h10_rehearsal [--reply REPLY.json] [--channel adaptive|blind] [--json OUT]

This is the G02 engineering rehearsal (G02_DEPLOYMENT_PACKET.md). ``--reply`` takes a batch in the generator's reply
shape (``{"families": [{"family": {...}, "hypotheses": [...]}]}``, validated by ``manhattan.generate.parse_reply``):
N3's G02 records, once written, go through it unchanged. Without ``--reply`` it uses ``fixture_reply()``: a
**synthetic pipeline fixture** (a calendar-kind signal on ``U_FX_H10``), not a strategy; G02's design is N3's.

Every step is a separate ``python -m manhattan.ops.runner`` process with ``--rehearsal`` (a local bare repository as
the ledger) and ``--rehearsal-h10`` (the three H.10 sources are served SYNTHETIC bytes in FRED's CSV shape with
H.10's weekly Monday release, ``data.synthetic_h10_csv``; nothing is fetched). The batch is frozen in a synthetic
repository by a ``--no-ff`` merge (R04 binding) and stamped by a synthetic TSA (R05 verification).

Sequence (UTC; New York close 22:00 in November, H.10 release Mondays 21:15):

    Thu 12 Nov  nightly      capture only (the release of 9 Nov, data through 6 Nov)
    Fri 13 Nov  register     merged 15:00, stamped 16:30
    Mon 16 Nov  nightly      release through 13 Nov: no forward session is published yet
    Tue 17 Nov  nightly      nothing new (weekly source)
    Wed 18 Nov  nightly      killed after its first protected read, then restarted (same run, attempt 2)
    Mon 23 Nov  nightly      release through 20 Nov: the week's five sessions are observed at once
    Mon 23 Nov  nightly      rerun of the same day: a second execution, duplicate results only

Output: counts, exit codes, status words and seconds only (no value of any kind).
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
H10 = "fred_DEXBZUS,fred_DEXMXUS,fred_DEXSFUS"
STEPS = [("nightly", "2026-11-12T23:30:00Z", "2026-11-12", None),
         ("register", "2026-11-13T16:45:00Z", None, None),
         ("nightly", "2026-11-16T23:30:00Z", "2026-11-16", None),
         ("nightly", "2026-11-17T23:30:00Z", "2026-11-17", None),
         ("nightly", "2026-11-18T23:30:00Z", "2026-11-18", "kill"),
         ("nightly", "2026-11-18T23:40:00Z", "2026-11-18", "restart"),
         ("nightly", "2026-11-23T23:30:00Z", "2026-11-23", None),
         ("nightly", "2026-11-23T23:50:00Z", "2026-11-23", "rerun")]
EXPECTED_EXITS = [0, 0, 0, 0, 137, 0, 0, 0]


def fixture_reply() -> str:
    """SYNTHETIC PIPELINE FIXTURE on U_FX_H10: one family, one calendar-kind hypothesis with a two-point grid. Its
    text says what it is; it is not G02 and carries no economic claim."""
    tag = "SYNTHETIC H.10 PIPELINE FIXTURE"
    src = lambda name: {"name": name, "publication_lag_days": 1, "frequency": "daily",  # noqa: E731
                        "period_label": "observation_date",
                        "availability": {"kind": "daily_lag", "reference": "https://www.federalreserve.gov/releases/h10/",
                                         "day_mapping": "Federal Reserve business day; weekly release, Mondays 16:15 ET"}}
    fam = {"mechanism": f"{tag}: placeholder mechanism for runner tests; not a research hypothesis",
           "mechanism_class": "flow", "sign": "+", "counterparty": f"{tag}: none",
           "kill_condition": f"{tag}: none", "tail_exposure": "none declared (synthetic)"}
    hyp = {"domain": "fx_daily", "data_sources": [src("H10_DEXBZUS"), src("H10_DEXMXUS"), src("H10_DEXSFUS")],
           "signal": {"kind": "calendar", "description": f"{tag}: synthetic calendar window", "start_day": 1},
           "frequency": "D",
           "primary_binding": {"universe_id": "U_FX_H10", "cost_model_id": "C0", "sizing_id": "EW"},
           "grid": {"end_day": [28, 31]},
           "grid_justification": {"end_day": {"reason": f"{tag}: synthetic reason; the window's end within the month "
                                                       "is uncertain", "mechanism_range": [28, 31]}},
           "timing": {"calendar": "us_fed_fx", "horizon_sessions": 1,
                      "execution_lag": {"minutes": 0, "sessions": 0}, "data_cutoff": "2019-12-31"}}
    return json.dumps({"families": [{"family": fam, "hypotheses": [hyp]}]}, sort_keys=True)


_KILLER = """
import os, sys
from manhattan.engine import pit
from manhattan.ops import runner as R
real = pit.Window._known
def known(self, s, t):
    out = real(self, s, t)
    if self.attempt_id:
        os._exit(137)
    return out
pit.Window._known = known
sys.exit(R.main(sys.argv[1:]))
"""


def _git(*a, cwd):
    return subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True, text=True).stdout


def _shift(ts: str, weeks: int) -> str:
    from datetime import datetime, timedelta
    t = datetime.fromisoformat(ts.replace("Z", "+00:00")) + timedelta(weeks=weeks)
    return t.strftime("%Y-%m-%dT%H:%M:%SZ") if "T" in ts else t.date().isoformat()


def rehearse(reply: str | None = None, channel: str = "adaptive", root: Path | None = None,
             shift_weeks: int = 0) -> dict:
    """``shift_weeks`` moves every date of the sequence (merge, stamp, nights) by whole weeks, keeping weekdays, so
    a batch whose ``data_cutoff`` is later than 12 November 2026 can be rehearsed. Weeks with a Federal Reserve
    holiday change the observation counts, never the checks."""
    from manhattan import attempts
    from manhattan.generate import parse_reply
    from manhattan.ops import freeze_pr, mockgen
    from manhattan.ops import registration as REG
    from manhattan.ops import store as ST
    from manhattan.ops import timing as TM
    from manhattan.ops import witness as W
    own = root is None
    root = Path(root or tempfile.mkdtemp(prefix="h10-rehearsal-"))
    try:
        fams, hyps = parse_reply(reply or fixture_reply(), channel)
        _, template_hash = mockgen.template_text()
        prep = freeze_pr.prepare(1, fams, hyps, out_root=root / "batches", code_version="c" * 40,
                                 protocol_path=ROOT / "docs/manhattan/PROTOCOL_v3.md", generator_model="none",
                                 template_hash=template_hash, fence={}, channel=channel)
        sh = lambda x: _shift(x, shift_weeks) if x else x                       # noqa: E731
        pr = REG.synthetic_freeze_merge(root / "batches", 1, merged_at=sh("2026-11-13T15:00:00Z"))
        (root / "pr.json").write_text(json.dumps(pr))
        tsa = W.SyntheticTSA(root / "synthetic-tsa")
        (root / "w.json").write_text(json.dumps(tsa.evidence(prep["manifest_hash"],
                                                             TM.parse_time(sh("2026-11-13T16:30:00Z")))))
        (root / "policy.json").write_text(json.dumps(tsa.policy()))
        remote = root / "ledger.git"
        _git("init", "-q", "--bare", "-b", "main", str(remote), cwd=root)
        head = _git("rev-parse", "HEAD", cwd=ROOT).strip()
        env = {k: v for k, v in os.environ.items() if not k.startswith(("GITHUB_", "MANHATTAN_"))}
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        runs = []
        for i, (cmd, clock, asof, mode) in enumerate(STEPS):
            clock, asof = sh(clock), sh(asof)
            w = root / f"run{i}"
            run_id = {"kill": "kill", "restart": "kill"}.get(mode, str(100 + i))
            attempt = 2 if mode == "restart" else 1
            argv = [cmd, "--rehearsal", "--rehearsal-h10", "--rehearsal-clock", clock,
                    "--ledger-dir", str(w / "private/ledger"), "--private-dir", str(w / "private"),
                    "--remote", str(remote), "--batches", str(root / "batches"), "--run-id", run_id,
                    "--attempt", str(attempt), "--commit", head, "--health-out", str(w / "health.json")]
            argv += (["--asof", asof, "--sources", H10] if cmd == "nightly" else
                     ["--batch", "1", "--pr-json", str(root / "pr.json"), "--witness-json", str(root / "w.json"),
                      "--witness-policy", str(root / "policy.json")])
            full = [sys.executable, "-c", _KILLER, *argv] if mode == "kill" else \
                [sys.executable, "-m", "manhattan.ops.runner", *argv]
            t0 = time.perf_counter()
            p = subprocess.run(full, cwd=ROOT, env=env, capture_output=True, text=True, timeout=1800)
            h = json.loads((w / "health.json").read_text()) if (w / "health.json").exists() else {}
            runs.append({"step": f"{cmd} {asof or ''} {mode or ''}".strip(), "exit": p.returncode,
                         "status": h.get("status"), "seconds": round(time.perf_counter() - t0, 2),
                         **{k: h[k] for k in ("captures_new", "attempts_registered", "attempts_recovered",
                                              "observations_new", "observations_reconstructed",
                                              "missed_observations", "predictions_registered",
                                              "predictions_witnessed", "witness", "binding") if k in h}})
        led = ST.Store(workdir=root / "audit", remote=str(remote)).open()
        rep = attempts.reconcile(store_chain=led.workdir / ST.CHAIN,
                                 store_anchor={"records": len(led.records), "head": led.head})
        regs = led.of_type("registration")
        obs = led.of_type("observation")
        ok = ([r["exit"] for r in runs] == EXPECTED_EXITS and rep["access_reconciled"] and rep["unfinished"] == 0
              and not rep["violations"])
        return {"fixture": reply is None, "channel": channel, "shift_weeks": shift_weeks,
                "eligible_predictions": sum(1 for r in regs if r["payload"]["eligible"]),
                "ineligible_reasons": sorted({x for r in regs for x in r["payload"]["ineligible_reasons"]}),
                "families": len(fams), "hypotheses": len(hyps), "registered_predictions": len(regs),
                "registration_channels": sorted({r["payload"]["channel"] for r in regs}),
                "registration_status": sorted({r["payload"]["registration_status"] for r in regs}),
                "first_observation": sorted({r["payload"]["first_observation"] for r in regs}),
                "observations": len(obs), "observation_dates": sorted({o["payload"]["date"] for o in obs}),
                "reconstructed_observations": sum(1 for o in obs if o["payload"]["reconstructed"]),
                "missed_observations": len(led.of_type("missed_observation")),
                "total_attempts": rep["registered_executions"], "completed_attempts": rep["completed"],
                "aborted_attempts": len(led.of_type("attempt_aborted")),
                "failed_attempts": len(led.of_type("attempt_failed")),
                "access_reconciled": rep["access_reconciled"], "violations": [v["code"] for v in rep["violations"]],
                "independent_statistical_tests": rep["independent_statistical_tests"],
                "runs": runs, "passed": bool(ok)}
    finally:
        if own:
            shutil.rmtree(root, ignore_errors=True)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m manhattan.ops.h10_rehearsal")
    ap.add_argument("--reply", help="a batch in the generator's reply shape (e.g. N3's G02 records)")
    ap.add_argument("--channel", choices=("adaptive", "blind"), default="adaptive")
    ap.add_argument("--shift-weeks", type=int, default=0, help="move every date by whole weeks (keeps weekdays)")
    ap.add_argument("--json")
    a = ap.parse_args(argv)
    out = rehearse(Path(a.reply).read_text(encoding="utf-8") if a.reply else None, a.channel,
                   shift_weeks=a.shift_weeks)
    text = json.dumps(out, indent=1, sort_keys=True)
    if a.json:
        Path(a.json).write_text(text + "\n")
    print(text)
    return 0 if out["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
