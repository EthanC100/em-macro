"""Q044: 'settlements status unknown' only for quick checks taken while a futures position was pending or open.

On 17 Dec 2026 the morning report said "settlements status unknown in 22 of 26 quick checks": the checks said nothing
about the settlements because no futures were held, so there was no settlement to read. A quick check that says nothing
about the settlements (no settlements, clone or em-macro-data wording) now counts as unknown only when a futures
position (ledger.janus.is_future; futures options included) was pending or open at the check's time, judged with
ledger.janus.positions over the records recorded up to that check. Failure wording is FAILED whether or not futures are
held; settlements_status itself is unchanged (Q032). A malformed record falls back to 'unknown', never a crash.

Fixture records only (made up): never the live data/janus records, origin/main, the remote or the settlements clone.
No settlement price or other licensed value appears here (hard rule 7): stops are placeholders.
"""
from __future__ import annotations

import builtins
from datetime import date, datetime, timezone

from nightshift import config as C
from nightshift import morning as M

DAY = date(2026, 12, 17)                                          # the report written on the morning of 17 Dec
NOW = datetime(2026, 12, 16, 22, 50, tzinfo=timezone.utc)         # 06:50 Singapore, 17 Dec
SINCE = datetime(2026, 12, 16, 5, 0, tzinfo=C.SGT)                # 16 Dec 05:00 SGT = 15 Dec 21:00Z

SILENT = ("no change; all 11 positions C08 mechanical, noted only; J004 closest to stop (0.09% of account), "
          "no flags; market news not searched")                   # the 17 Dec 14:22Z wording: nothing on settlements
CLONE_OK = "no change; no flags; futures settlements clone ok"
FAIL = "no change; futures settlements clone failed (no stop changes possible)"


def check(at: str, result: str) -> dict:
    return {"type": "check", "session": "quick_check", "recorded_at": f"2026-12-{at}+00:00", "result": result}


def rec(kind: str, at: str, pid: str, **kw) -> dict:
    return {"type": kind, "position_id": pid, "recorded_at": f"2026-12-{at}+00:00", **kw}


def open_(at: str, pid: str, inst: str, **kw) -> dict:
    return rec("open", at, pid, instrument=inst, direction="long", risk_pct=0.5, stop=None, **kw)


def review() -> dict:
    return {"type": "run", "session": "daily_review", "date": "2026-12-15", "recorded_at": "2026-12-15T23:16:00+00:00",
            "sources_read": [{"title": "a", "url": "https://example.org/a"}]}


def rates_book() -> list[dict]:
    """Only non-futures positions (rates and FX), as on 17 Dec, plus a futures position closed before the window."""
    return [
        open_("01T01:00:00", "J001", "GB10Y"), rec("fill", "01T02:00:00", "J001"),
        open_("01T01:00:00", "J002", "BRL"), rec("fill", "01T02:00:00", "J002"),
        open_("02T01:00:00", "J003", "WTI"), rec("fill", "02T02:00:00", "J003"),
        rec("close", "10T02:00:00", "J003"),                                    # closed before the window
        open_("03T01:00:00", "J004", "GOLD"), rec("cancel", "03T03:00:00", "J004"),   # cancelled: not held
        review(),
    ]


def jline(records: list[dict], since=SINCE) -> str:
    line, _ = M.janus_checks_line(records, "", DAY, NOW, since=since)
    return line


def test_q044_silent_checks_without_futures_are_not_unknown():
    recs = rates_book() + [check("15T21:16:00", SILENT), check("15T23:16:00", SILENT),
                           check("16T00:16:00", CLONE_OK), check("16T14:22:05", SILENT)]
    line = jline(recs)
    assert "unknown" not in line, line
    assert "FAILED" not in line, line
    assert "read in all" not in line, line                        # no false OK: 3 of the 4 checks said nothing
    assert "settlements clone read in 1 of 4 quick checks since 16 Dec 05:00 SGT (last report)" in line, line
    assert "no futures held at the other 3" in line, line


def test_q044_all_silent_without_futures_never_claims_read():
    line = jline(rates_book() + [check("16T01:16:00", SILENT), check("16T02:16:00", SILENT)])
    assert "unknown" not in line and "read in all" not in line, line
    assert "settlements clone read in 0 of 2 quick checks" in line and "no futures held at the other 2" in line, line


def test_q044_futures_held_at_the_check_time_counts_unknown():
    """Held is judged at each check's time: pending, open or with a close request, and the position closing later
    in the window does not clear the earlier checks."""
    recs = rates_book() + [
        check("15T21:16:00", SILENT),                                           # nothing held yet: not unknown
        open_("15T22:00:00", "J010", "CORN"),                                    # pending from 22:00Z
        check("15T22:16:00", SILENT),                                           # pending: unknown
        rec("fill", "15T23:00:00", "J010"),
        check("15T23:16:00", SILENT),                                           # open: unknown
        rec("close_request", "16T00:00:00", "J010"),
        check("16T00:16:00", SILENT),                                           # close requested, still open: unknown
        rec("close", "16T01:00:00", "J010"),
        check("16T01:16:00", SILENT),                                           # closed: not unknown
    ]
    line = jline(recs)
    assert "settlements status unknown in 3 of 5 quick checks since 16 Dec 05:00 SGT (last report): " \
           "15 Dec 22:16Z, 23:16Z, 16 Dec 00:16Z" in line, line
    clause = line.split("settlements status unknown", 1)[1]                   # past "last quick check 01:16Z"
    assert "21:16" not in clause and "01:16" not in clause, line
    assert "read in all" not in line, line


def test_q044_futures_option_counts_as_held():
    recs = rates_book() + [
        open_("15T22:00:00", "J011", "WTI", option={"legs": "fixture"}), rec("fill", "15T22:30:00", "J011"),
        check("15T23:16:00", SILENT),
    ]
    assert "settlements status unknown in 1 of 1 quick check" in jline(recs)


def test_q044_failure_wording_is_failed_with_or_without_futures():
    without = jline(rates_book() + [check("15T23:16:00", FAIL), check("16T00:16:00", SILENT)])
    assert "settlements clone FAILED in 1 of 2 quick checks since 16 Dec 05:00 SGT (last report): 15 Dec 23:16Z" \
        in without, without
    assert "unknown" not in without and "read in all" not in without, without
    held = rates_book() + [open_("15T22:00:00", "J010", "CORN"), rec("fill", "15T22:30:00", "J010"),
                           check("15T23:16:00", FAIL), check("16T00:16:00", SILENT)]
    line = jline(held)
    assert "settlements clone FAILED in 1 of 2" in line, line
    assert "settlements status unknown in 1 quick check: 16 Dec 00:16Z" in line, line


def test_q044_unrecognised_settlements_wording_stays_unknown_without_futures():
    """Only a check that says nothing about the settlements is cleared; unrecognised settlements wording is unknown."""
    line = jline(rates_book() + [check("16T00:16:00", "futures settlements clone flaky")])
    assert "settlements status unknown in 1 of 1 quick check" in line, line


def test_q044_settlements_status_unchanged():
    assert M.settlements_status(SILENT) == "unknown"
    assert M.settlements_status(CLONE_OK) == "ok"
    assert M.settlements_status(FAIL) == "failed"


def test_q044_malformed_record_falls_back_to_unknown():
    bad = [{"position_id": "J099", "recorded_at": "2026-12-01T00:00:00+00:00"}]            # no type
    no_inst = [{"type": "open", "position_id": "J098", "recorded_at": "2026-12-01T00:00:00+00:00"}]  # no instrument
    no_time = [{"type": "open", "position_id": "J097", "instrument": "GB10Y", "stop": None, "recorded_at": "soon"}]
    for broken in (bad, no_inst, no_time):
        line = jline(rates_book() + broken + [check("16T00:16:00", SILENT)])
        assert "settlements status unknown in 1 of 1 quick check" in line, (broken, line)


def test_q044_import_failure_falls_back_to_unknown(monkeypatch):
    """If ledger.janus cannot be imported for the futures test, a silent check is unknown (today's rule), never a
    crash. (janus_checks_line imports ledger.janus itself for review_status, so the clause is called directly.)"""
    real = builtins.__import__

    def no_janus(name, globals=None, locals=None, fromlist=(), level=0):
        if name == "ledger" and fromlist and "janus" in fromlist or name == "ledger.janus":
            raise ImportError("fixture: ledger.janus unavailable")
        return real(name, globals, locals, fromlist, level)

    monkeypatch.setattr(builtins, "__import__", no_janus)
    clause = M.settlements_clause(rates_book() + [check("16T00:16:00", SILENT)], SINCE)
    assert "settlements status unknown in 1 of 1 quick check" in clause, clause
