"""Q053 (triage, reproduced at night-start 2026-12-27): a daily source that stops publishing leaves an old first-hand
mark that can still act. Since Q021, write_marks never lets a row that cannot act (a "stale: ..." re-fetch or a "kept
previous mark" copy) replace a first-hand row for the same instrument and date, so both signals that the source has
stopped are discarded and the old row keeps its empty note; mark_can_act reads only value, frequency and note. A BR10Y
row dated 2026-12-01 therefore still closed a decision "horizon reached" on 2026-12-11, and live_mark showed it as a
mark that can act, with no flag.

The fix: a separate predicate, ``marks.mark_fresh_on(mark, today)``, with the fetch's own boundary
((today - date).days > stale_mark_days is too old), used only for the current mark (``live_mark`` given the caller's
``today``) and for the mark a horizon close would use. ``mark_can_act`` is unchanged: the stop scan, Janus, the Lab
and the books apply it to historical rows, and an age test there would drop old stop hits and move P&L.

Fixture marks in temporary files and a stub registry only: never the live data/ledger. No network (get() stubbed)."""
import ast
import csv
import inspect
import shutil
from datetime import date, timedelta
from pathlib import Path

import pytest

from conftest import frozen_copy, seed_ledger
from ledger import books, intake, janus, marks as M, resolve, schema

ROOT = Path(__file__).resolve().parents[1]
N = int(M.CONFIG["stale_mark_days"])          # 7 today (ledger/automation.json)
LATE = N + 3                                  # 10 days with N = 7, the evidence's case
D = date(2026, 12, 1)

BR10Y = {"instrument": "BR10Y", "country": "Brazil", "iso3": "BRA", "book": "bond", "kind": "yield", "unit": "% yield",
         "frequency": "daily", "source": "em_macro", "source_id": "yields.brazil_10y",
         "source_url": "https://example.org/br10y", "fallback_source": "", "fallback_id": "", "aliases": "BR10Y|Brazil 10y"}
REGISTRY = [BR10Y]


def _mark(day: date, value, note="", fetched: date | None = None, inst="BR10Y", unit="% yield"):
    return {"date": day.isoformat(), "instrument": inst, "value": str(value), "unit": unit, "frequency": "daily",
            "source": "em_macro yields.brazil_10y", "source_url": "https://example.org/br10y",
            "fetched_at": f"{(fetched or day).isoformat()}T06:00:00+00:00", "note": note}


def _decision(**over):
    d = {c: "" for c in schema.DECISION_COLUMNS}
    d.update(dict(id="D053", date="2026-11-20", country="Brazil", instrument="BR10Y", action="Buy", size_pct="1.0",
                  probability="60", horizon=(D + timedelta(days=LATE - 1)).isoformat(), entry_trigger="14.0",
                  stop="exit if BR10Y rises above 14.5", entry_level="14.0", thesis="t", key_factors="k",
                  change_mind="c", vs_consensus="v", status="open", logged_at="2026-11-20"))
    d.update(over)
    return d


def _write_marks_file(path: Path, rows: list[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=M.MARK_COLUMNS, lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({c: r.get(c, "") for c in M.MARK_COLUMNS})


def _no_network(url, **k):
    raise AssertionError(f"no network in tests: {url}")


# ----------------------------------------------------------------------------- (1) live_mark with the caller's today
def test_live_mark_flags_an_old_first_hand_mark_given_today(tmp_path):
    """The evidence's path: first-hand row dated D, a stale re-fetch LATE days later is discarded (Q021), so the file
    keeps the empty note. live_mark given today = D + LATE must not report it as a mark that can act."""
    path = tmp_path / "marks.csv"
    _write_marks_file(path, [_mark(D, 13.5)])
    M.write_marks([_mark(D, 13.5, note=f"stale: last observation {LATE} days old", fetched=D + timedelta(days=LATE))],
                  path)
    row = next(r for r in M.read_marks(path) if r["instrument"] == "BR10Y")
    assert row["note"] == "" and M.mark_can_act(row)                  # Q021 unchanged: the old row and its empty note
    latest = M.latest_marks(path)
    lm = M.live_mark(_decision(), REGISTRY, latest, today=D + timedelta(days=LATE))
    assert lm["mark_can_act"] is False, lm
    assert lm["mark_flag"] and f"{LATE} days old" in lm["mark_flag"], lm
    assert lm["mark"] == 13.5 and lm["live_pnl_pct"] == 1.0          # still shown and priced as an estimate
    # without a today (old callers) nothing changes: no age test, and no date.today()
    lm = M.live_mark(_decision(), REGISTRY, latest)
    assert lm["mark_can_act"] is True and lm["mark_flag"] is None


# ----------------------------------------------------------------------------- (2) no horizon close at an old mark
def test_horizon_close_waits_and_opens_an_issue_naming_the_age(frozen_repo):
    d = _decision()
    changed, issues, log = resolve.process_decisions([d], [_mark(D, 13.5)], REGISTRY, D + timedelta(days=LATE))
    assert not changed and d["status"] == "open" and not d.get("resolution_note"), d.get("resolution_note")
    assert len(issues) == 1 and issues[0]["title"] == "[RESOLVE?] D053"
    assert f"{LATE} days old" in issues[0]["body"] and "2026-12-01" in issues[0]["body"]


@pytest.fixture
def root(tmp_path):
    seed_ledger(tmp_path, marks=False)
    (tmp_path / "results/systematic").mkdir(parents=True)
    shutil.copy(frozen_copy("results/systematic/positions.csv"), tmp_path / "results/systematic/positions.csv")
    return tmp_path


def test_run_twice_a_day_logs_one_issue_and_leaves_marks_untouched(root, monkeypatch):
    led = root / "data/ledger"
    monkeypatch.setattr(resolve, "load_registry", lambda *a, **k: REGISTRY)
    intake.write_rows(led / "decisions.csv", [_decision()], schema.DECISION_COLUMNS)
    intake.write_rows(led / "forecasts.csv", [], schema.FORECAST_COLUMNS)
    _write_marks_file(led / "marks.csv", [_mark(D, 13.5)])
    before = (led / "marks.csv").read_bytes()
    today = D + timedelta(days=LATE)
    first = resolve.run(today=today, root=root, get=_no_network)
    second = resolve.run(today=today, root=root, get=_no_network)
    assert first["closed"] == [] and second["closed"] == []
    assert [i["ref"] for i in first["issues"]] == ["D053"] and second["issues"] == first["issues"]
    rows = list(csv.DictReader((led / "automation_log.csv").open(encoding="utf-8")))
    issue_rows = [r for r in rows if r["kind"] == "issue" and r["date"] == today.isoformat() and r["id"] == "D053"]
    assert len(issue_rows) == 1 and f"{LATE} days old" in issue_rows[0]["detail"], issue_rows
    dec = next(r for r in csv.DictReader((led / "decisions.csv").open(encoding="utf-8")) if r["id"] == "D053")
    assert dec["status"] == "open"
    assert (led / "marks.csv").read_bytes() == before                 # (7) marks.csv is never rewritten


# ----------------------------------------------------------------------------- (3) the fetch's boundary
def test_boundary_matches_the_fetch_rule(frozen_repo):
    horizon = (D + timedelta(days=1)).isoformat()
    m = _mark(D, 13.5)
    assert M.mark_fresh_on(m, D + timedelta(days=N)) and not M.mark_fresh_on(m, D + timedelta(days=N + 1))
    d = _decision(horizon=horizon)
    changed, issues, _ = resolve.process_decisions([d], [m], REGISTRY, D + timedelta(days=N))
    assert changed and d["outcome"] == "right" and "horizon reached" in d["resolution_note"] and not issues
    d = _decision(horizon=horizon)
    changed, issues, _ = resolve.process_decisions([d], [m], REGISTRY, D + timedelta(days=N + 1))
    assert not changed and issues and f"{N + 1} days old" in issues[0]["body"]
    assert M.live_mark(_decision(), REGISTRY, {"BR10Y": m}, today=D + timedelta(days=N))["mark_can_act"] is True
    assert M.live_mark(_decision(), REGISTRY, {"BR10Y": m}, today=D + timedelta(days=N + 1))["mark_can_act"] is False
    # the same boundary as fetch_instrument's "stale:" note
    wti = {"instrument": "WTI", "unit": "USD per bbl", "frequency": "daily", "source": "fred", "source_id": "DCOILWTICO"}
    csv_ = f"observation_date,DCOILWTICO\n{D.isoformat()},99.64\n".encode()
    at_n = M.fetch_instrument(wti, {}, {}, D + timedelta(days=N), lambda url, **kw: csv_)
    at_n1 = M.fetch_instrument(wti, {}, {}, D + timedelta(days=N + 1), lambda url, **kw: csv_)
    assert "stale" not in at_n["note"] and "stale" in at_n1["note"]


# ----------------------------------------------------------------------------- (4) old stop hits still close
@pytest.mark.parametrize("note", ["", "recent history returned by the source"])
def test_an_old_first_hand_row_through_the_stop_still_closes_stop_hit(frozen_repo, note):
    d = _decision()
    today = D + timedelta(days=LATE)
    changed, issues, _ = resolve.process_decisions([d], [_mark(D, 14.6, note=note)], REGISTRY, today)
    assert changed and not issues
    assert d["outcome"] == "wrong" and d["exit_price"] == "14.6" and d["resolved_date"] == today.isoformat()
    assert d["resolution_note"].startswith("Auto-resolved (stop hit)") and "marked 2026-12-01" in d["resolution_note"]


# ----------------------------------------------------------------------------- (5) where the age test lives
def _calls(tree: ast.AST, name: str) -> set[str]:
    """Names of the top-level functions in ``tree`` that call ``name``."""
    out = set()
    for fn in getattr(tree, "body", []):
        if isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for n in ast.walk(fn):
                if isinstance(n, ast.Call) and getattr(n.func, "id", getattr(n.func, "attr", None)) == name:
                    out.add(fn.name)
    return out


def test_mark_can_act_has_no_age_logic_and_the_predicate_is_used_only_where_it_should_be():
    assert list(inspect.signature(M.mark_can_act).parameters) == ["mark"]
    fn = ast.parse(inspect.getsource(M.mark_can_act)).body[0]
    body = fn.body[1:] if isinstance(fn.body[0], ast.Expr) else fn.body       # code without the docstring
    names = {n.id for stmt in body for n in ast.walk(stmt) if isinstance(n, ast.Name)}
    attrs = {n.attr for stmt in body for n in ast.walk(stmt) if isinstance(n, ast.Attribute)}
    assert not names & {"today", "date", "datetime", "parse_date", "CONFIG", "mark_fresh_on"}, names
    assert "today" not in attrs and "days" not in attrs, attrs
    params = inspect.signature(M.mark_fresh_on).parameters
    assert list(params) == ["mark", "today"] and params["today"].default is inspect.Parameter.empty
    users = {}
    for sub in ("ledger", "lab", "em_macro", "nightshift"):
        for p in sorted((ROOT / sub).rglob("*.py")):
            called = _calls(ast.parse(p.read_text(encoding="utf-8")), "mark_fresh_on")
            if called:
                users[p.relative_to(ROOT).as_posix()] = called
    assert users == {"ledger/marks.py": {"live_mark"}, "ledger/resolve.py": {"process_decisions"}}, users
    for f in (M.live_mark, resolve.process_decisions):
        assert "date.today" not in inspect.getsource(f), f.__name__


# ----------------------------------------------------------------------------- (6) Janus, the Lab and the books
def _pre_q053_mark_can_act(mark):
    """A pinned copy of mark_can_act as it was before Q053 (value, frequency and note only)."""
    if not mark or mark.get("value") in (None, ""):
        return False
    if (mark.get("frequency") or "").strip().lower() != "daily":
        return False
    note = (mark.get("note") or "").lower()
    return not ("kept previous mark" in note or "stale" in note or "panel_monthly" in note)


BRL = {"instrument": "BRL", "country": "Brazil", "iso3": "BRA", "book": "fx", "kind": "fx", "unit": "BRL per USD",
       "frequency": "daily", "source": "bcb_sgs", "source_id": "1", "aliases": "USD/BRL|BRL"}
FIXED_TODAY = date(2026, 12, 1)                  # the last first-hand mark (13 Nov) is 18 days old


def _long_fixture() -> list[dict]:
    rows, d, v = [], date(2026, 10, 1), 5.40
    while d <= date(2026, 11, 13):               # 44 days of daily marks
        if d.weekday() < 5:
            v = round(v + (0.013 if d.day % 3 else -0.021), 4)
            rows.append(_mark(d, v, inst="BRL", unit="BRL per USD"))
        d += timedelta(days=1)
    rows.append(_mark(date(2026, 11, 20), 5.9, note="kept previous mark; bcb down", fetched=date(2026, 11, 20),
                      inst="BRL", unit="BRL per USD"))
    rows.append(_mark(date(2026, 11, 13), 5.0, note="stale: last observation 9 days old", fetched=date(2026, 11, 22),
                      inst="BRL", unit="BRL per USD"))
    return rows


def _outputs(rows):
    mb = books.MarkBook(rows)
    mb.reg = {"BRL": BRL}
    sleeve = {"id": "L-Q053", "title": "fixture", "instrument": "BRL", "direction": "long", "stop": "5.90",
              "risk_pct": "0.5", "launched": "2026-10-01", "retire_on": "2027-03-31"}
    from lab import book as LB
    positions = [{"instrument": "BRL", "country": "Brazil", "side": "short", "size_pct_of_capital": -10.0, "book": "fx"}]
    return (janus.series(rows, "BRL"), janus.series(rows, "BRL", actable_only=False),
            LB.sleeve_pnl(sleeve, rows, BRL, FIXED_TODAY),
            books.algo_estimate(positions, mb, "2026-11", FIXED_TODAY))


def test_janus_lab_and_books_figures_are_unchanged(monkeypatch):
    monkeypatch.setattr(books, "_policy_rates", lambda: ({"BRA": 15.0}, 4.0))
    rows = _long_fixture()
    after = _outputs(rows)
    with monkeypatch.context() as mp:
        mp.setattr(M, "mark_can_act", _pre_q053_mark_can_act)
        mp.setattr(janus, "mark_can_act", _pre_q053_mark_can_act)
        mp.setattr(books, "mark_can_act", _pre_q053_mark_can_act)
        before = _outputs(rows)
    assert after == before
    ser, ser_all, sleeve, algo = after
    # pinned from origin/dev before the fix (61a7dddd): every old first-hand row still counts
    assert len(ser) == 32 and ser[-1][:2] == (date(2026, 11, 13), 5.442) and len(ser_all) == 33
    assert sleeve["status"] == "open" and len(sleeve["series"]) == 32 and sleeve["pnl_pct"] == -0.0323
    assert algo["mtd_pct"] == 0.6757 and algo["carried"] == ["BRL"]   # carried: its last mark is a kept copy

