"""Q045: the morning report judges the Janus daily review on the UTC date, not the Singapore report date.

The report is written at about 06:50 SGT, when the UTC date is still the day before. ledger.janus.review_status counts
UTC days ("missing if none since yesterday (UTC)"), but nightshift/morning.py passed it the Singapore report date, so
every morning the review of the UTC day before was called MISSING and C05 "does NOT comply" (reports of 13-17 Dec 2026,
while a daily review ran every day 13-16 Dec at about 23:15Z). The review and budget checks now receive the UTC date of
the report's own clock (`now`, C.now_utc() in build): janus_checks_line takes it from its `now`, janus_section from an
explicit `utc_day` parameter (never the wall clock). budget_status receives the same UTC date (pinned below), as Janus's
own sessions compute it. The Q032 settlements window (last_report_at) stays on the Singapore report date.

Fixture records only (made up, every recorded_at <= now): never the live data/janus records, origin/main or the remote.
"""
from __future__ import annotations

from datetime import date, datetime, timezone

from ledger import janus as J
from nightshift import config as C
from nightshift import morning as M

DAY = date(2026, 12, 17)                                          # the report of the morning of 17 Dec (SGT)
NOW = datetime(2026, 12, 16, 22, 51, tzinfo=timezone.utc)         # 06:51 SGT on 17 Dec: UTC date 16 Dec
NEXT_NOW = datetime(2026, 12, 17, 22, 51, tzinfo=timezone.utc)    # 06:51 SGT on 18 Dec: UTC date 17 Dec
SOURCES = [{"title": "a", "url": "https://example.org/a"}]


def review(day: str = "2026-12-15", at: str = "2026-12-15T23:15:00+00:00", **kw) -> dict:
    return {"type": "run", "session": "daily_review", "date": day, "recorded_at": at, "status": "ok",
            "sources_read": SOURCES, "c08": True, **kw}


def book(risk: float) -> list[dict]:
    """One open (non-futures) position carrying `risk` % at risk; stops are placeholders."""
    return [{"type": "open", "position_id": "J001", "instrument": "GB10Y", "direction": "long", "risk_pct": risk,
             "stop": None, "recorded_at": "2026-12-10T01:00:00+00:00"},
            {"type": "fill", "position_id": "J001", "recorded_at": "2026-12-10T02:00:00+00:00"}]


def check(at: str) -> dict:
    return {"type": "check", "session": "quick_check", "recorded_at": at, "result": "no change; no flags"}


def records(risk: float = 5.0, *reviews: dict, last_check: str = "2026-12-16T22:45:00+00:00") -> list[dict]:
    recs = book(risk) + list(reviews or (review(),)) + [check(last_check)]
    return recs


def _all_before(recs: list[dict], now: datetime) -> None:
    for r in recs:
        assert datetime.fromisoformat(r["recorded_at"]) <= now, r


def build_report(monkeypatch, tmp_path, recs: list[dict], now: datetime, day: date) -> str:
    """The written report (build), with every outside source stubbed; janus_section and status_section are real."""
    _all_before(recs, now)
    (tmp_path / "docs").mkdir(exist_ok=True)
    (tmp_path / "docs/queue.md").write_text(
        "<!-- queue:start -->\n| id | type | status | title | acceptance test | branch/PR | opposition | ledger diff |\n"
        "|---|---|---|---|---|---|---|---|\n<!-- queue:end -->\n", encoding="utf-8")
    cfg = {"run_cap": 12, "safe_mode": {"enabled": False, "run_cap": 4}, "window": {}}
    monkeypatch.setattr(M, "ROOT", tmp_path)
    monkeypatch.setattr(M.S, "load", lambda *a, **k: {"log": []})
    monkeypatch.setattr(M.C, "load", lambda *a, **k: cfg)
    monkeypatch.setattr(M.C, "load_main", lambda *a, **k: cfg)
    monkeypatch.setattr(M.C, "now_utc", lambda: now)
    monkeypatch.setattr(M.G, "_fetch", lambda url: None)               # no network
    for name, val in (("promoted", "no - fixture"), ("merged_into_dev", []), ("v1_rules_state", None),
                      ("v1_rules_section", ["fixture"]), ("lab_section", ["fixture"])):
        monkeypatch.setattr(M, name, lambda *a, _v=val, **k: _v)
    monkeypatch.setattr(M, "janus_records", lambda: (recs, ""))
    return M.build(day, "origin/dev", [])


def lines_of(text: str) -> tuple[str, str, list[str]]:
    ls = text.splitlines()
    checks = [l for l in ls if l.startswith("- Janus checks:")]
    c05 = [l for l in ls if l.startswith("- C05:")]
    flags = [l for l in ls if l.startswith("- Flags:")]
    assert len(checks) == 1 and len(c05) == 1, text
    return checks[0], c05[0], flags


def test_q045_review_of_the_utc_day_before_is_ok_at_0651_sgt(monkeypatch, tmp_path):
    """(1) The 15 Dec review (23:15Z), report at 16 Dec 22:51Z (06:51 SGT 17 Dec), book inside 3-10%: ok, complies."""
    text = build_report(monkeypatch, tmp_path, records(5.0), NOW, DAY)
    jc, c05, flags = lines_of(text)
    assert "last daily review 2026-12-15 (ok)" in jc, jc
    assert c05.startswith("- C05: complies") and "Last daily review 2026-12-15 (ok, 1 sources)" in c05, c05
    assert not any("no daily review since" in f for f in flags), flags
    assert "Janus checks late or failing" not in text, text


def test_q045_below_budget_book_still_does_not_comply_with_the_review_ok(monkeypatch, tmp_path):
    """(2) Same morning, a book below 3% (2.90% as on 17 Dec): C05 does NOT comply for the budget, the review is ok."""
    text = build_report(monkeypatch, tmp_path, records(2.9), NOW, DAY)
    jc, c05, flags = lines_of(text)
    assert "last daily review 2026-12-15 (ok)" in jc, jc
    assert c05.startswith("- C05: does NOT comply") and "(ok, 1 sources)" in c05 and "2.90% at risk" in c05, c05
    assert len(flags) == 1 and "below the 3% budget" in flags[0], flags
    assert "no daily review since" not in flags[0], flags


def test_q045_a_day_with_no_review_is_still_missing(monkeypatch, tmp_path):
    """(3) Report at 17 Dec 22:51Z (06:51 SGT 18 Dec) with no 16 Dec review: MISSING, and C05 does NOT comply."""
    recs = records(5.0, last_check="2026-12-17T22:45:00+00:00")
    text = build_report(monkeypatch, tmp_path, recs, NEXT_NOW, date(2026, 12, 18))
    jc, c05, flags = lines_of(text)
    assert "last daily review 2026-12-15 (MISSING)" in jc, jc
    assert c05.startswith("- C05: does NOT comply") and "(missing, 1 sources)" in c05, c05
    assert flags and "no daily review since 2026-12-15" in flags[0], flags
    assert "Janus checks late or failing" in text


def test_q045_failed_or_empty_review_is_still_failed(monkeypatch, tmp_path):
    """(4) A review rejected by the CLI, or with no sources_read, is reported failed even when it is current."""
    at = "2026-12-16T23:15:00+00:00"
    rejected = review("2026-12-16", at, status="failed", errors=["fixture error"])
    empty = review("2026-12-16", at, sources_read=[])
    for bad, word in ((rejected, "rejected by the CLI"), (empty, "empty sources_read")):
        recs = records(5.0, review(), bad, last_check="2026-12-17T22:45:00+00:00")
        _all_before(recs, NEXT_NOW)
        line, needs = M.janus_checks_line(recs, "", date(2026, 12, 18), NEXT_NOW, since=NEXT_NOW)
        assert "last daily review 2026-12-16 (FAILED)" in line and needs, line
        out = M.janus_section(date(2026, 12, 18), (recs, ""), utc_day=NEXT_NOW.date())
        assert out[0].startswith("C05: does NOT comply") and "(failed," in out[0], out
        assert any(word in l for l in out if l.startswith("Flags:")), out


def test_q045_settlements_window_stays_on_the_singapore_date(monkeypatch, tmp_path):
    """(5) The Q032 window 'since the last report' is still from the Singapore report date (no earlier report here:
    05:00 SGT on 16 Dec), while the review is judged on the UTC date (16 Dec, ok)."""
    monkeypatch.setattr(M, "ROOT", tmp_path)                              # no results/night/morning reports
    seen = {}
    real_last, real_clause = M.last_report_at, M.settlements_clause

    def last(day):
        seen["day"] = day
        return real_last(day)

    def clause(recs, since):
        seen["since"] = since
        return real_clause(recs, since)

    monkeypatch.setattr(M, "last_report_at", last)
    monkeypatch.setattr(M, "settlements_clause", clause)
    recs = records(5.0)
    _all_before(recs, NOW)
    line, needs = M.janus_checks_line(recs, "", DAY, NOW)
    assert seen["day"] == DAY
    assert seen["since"] == datetime(2026, 12, 16, 5, 0, tzinfo=C.SGT)
    assert "last daily review 2026-12-15 (ok)" in line and not needs, line


def test_q045_budget_status_receives_the_utc_date(monkeypatch, tmp_path):
    """(6) Pinned: review_status and budget_status both receive the UTC date of the report's clock (16 Dec at 06:51
    SGT on 17 Dec), as in Janus's own sessions (ledger.janus computes `today` in UTC). Pre-C08, that keeps a deferral
    from a Sunday 13 Dec review inside its 3-day window on the morning of 17 Dec SGT (16 Dec UTC)."""
    got = {}
    real_review, real_budget = J.review_status, J.budget_status

    def rs(recs, today):
        got.setdefault("review", []).append(today)
        return real_review(recs, today)

    def bs(recs, today):
        got.setdefault("budget", []).append(today)
        return real_budget(recs, today)

    monkeypatch.setattr(J, "review_status", rs)
    monkeypatch.setattr(J, "budget_status", bs)
    sunday = review("2026-12-13", "2026-12-13T23:15:00+00:00", c08=False, deferred_ideas=["fixture idea"])
    text = build_report(monkeypatch, tmp_path, records(2.0, sunday), NOW, DAY)
    assert got["review"] == [NOW.date(), NOW.date()] and got["budget"] == [NOW.date()], got
    _, c05, flags = lines_of(text)
    assert "reason: 1 idea(s) deferred to the next trading day by the 2026-12-13 review" in c05, c05
    assert not any("below the 3% budget" in f for f in flags), flags


def test_q045_janus_section_never_reads_the_clock(monkeypatch):
    """janus_section uses only the dates it is given: with utc_day the review is judged on it; without, on `today`
    (the existing callers' behaviour), never on the wall clock."""
    def boom():
        raise AssertionError("janus_section read the clock")
    monkeypatch.setattr(M.C, "now_utc", boom)
    recs = records(5.0)
    assert M.janus_section(DAY, (recs, ""), utc_day=date(2026, 12, 16))[0].startswith("C05: complies")
    assert M.janus_section(DAY, (recs, ""))[0].startswith("C05: does NOT comply")
