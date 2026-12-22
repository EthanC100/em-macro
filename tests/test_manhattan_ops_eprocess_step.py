"""The weekly e-process step (ops.eprocess_step), rehearsed end to end through the ops Store with sealing on:
- a freeze record is written;
- nightly runs write only the due weeks (7 days after each week ends), sealed;
- a replayed night appends nothing;
- the custodian opens every record and verify_weeks recomputes them from the opened daily values.
Synthetic returns only."""
from __future__ import annotations

import subprocess
from datetime import date, timedelta

import numpy as np
import pytest

from manhattan.ops import eprocess_record as ER
from manhattan.ops import eprocess_step as ES
from manhattan.ops import seal
from manhattan.ops import store as ST


def _weekdays(n, start=date(2026, 1, 5)):
    out, d = [], start
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d)
        d += timedelta(days=1)
    return out


@pytest.fixture()
def keys():
    priv, pub = seal.generate_keypair()
    pepper = "cGVwcGVyLXBlcHBlci1wZXBwZXItcGVwcGVyLXBlcHA="
    seal.configure(pub, pepper)
    yield priv, pepper
    seal.disable()


def test_nightly_weekly_records_are_due_only_sealed_idempotent_and_verifiable(tmp_path, keys):
    priv, pepper = keys
    remote = tmp_path / "r.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remote)], check=True)
    led = ST.Store(workdir=tmp_path / "w", remote=str(remote), run_id="1", commit="c" * 40).open()
    days = _weekdays(260 + 5 * 30)
    rng = np.random.default_rng(4)
    full = {"XB-1": rng.normal(0.003, 0.006, len(days)), "XB-2": rng.normal(0.0, 0.006, len(days))}
    fams = [{"family": "F1", "members": [{"executable": "XB-1", "hypothesis": "h1"}]},
            {"family": "F2", "members": [{"executable": "XB-2", "hypothesis": "h2"}]}]
    startup = {x: {"dates": [d.isoformat() for d in days[:260]], "net": v[:260].round(10).tolist()}
               for x, v in full.items()}
    fr = ER.freeze_record("AB-0001", days[259].isoformat() + "T21:00:00Z", fams, 0, startup, {},
                          core_factors=ER.core_factor_record([{"id": "carry"}]))
    led.write([ES.freeze_intent(fr)], "freeze AB-0001")
    assert "values" not in led.of_type("eprocess_freeze")[0]["payload"]          # sealed

    def night(asof):
        n = sum(1 for d in days if d <= asof - timedelta(days=1))            # captures up to the night before
        series = {x: ([d.isoformat() for d in days[:n]], v[:n]) for x, v in full.items()}
        its, counts = ES.weekly_intents(ES.freezes_from(led.of_type), series, asof, have=led.get)
        res = led.write(its, f"eprocess {asof}") if its else {"appended": 0}
        return res, counts

    first = days[260 + 5 * 10]                                                   # 10 forward weeks in
    r1, c1 = night(first)
    assert r1["appended"] == 2 * (c1["weeks_due"] // 2) + c1["elond_due"] > 0
    assert c1["weeks_pending"] > 0 and set(c1) == {"weeks_due", "weeks_pending", "elond_due", "families"}
    r2, c2 = night(first)                                                        # a replayed night
    assert r2["appended"] == 0
    later = days[-1] + timedelta(days=8)
    r3, c3 = night(later)
    assert r3["appended"] > 0 and c3["weeks_due"] > c1["weeks_due"]
    recs = led.of_type("eprocess_week")
    assert all("sealed" in r["payload"] and "values" not in r["payload"] for r in recs)
    # the custodian opens everything and recomputes it from the opened daily values
    opened_weeks: dict = {}
    for r in recs:
        o = seal.open_values(r["payload"], priv, pepper)
        opened_weeks.setdefault(o["family"], []).append(o["components"])
    opened_elond = [seal.open_values(r["payload"], priv, pepper) for r in led.of_type("eprocess_elond")]
    for fam in opened_weeks:
        opened_weeks[fam].sort(key=lambda s: next(iter(s.values()))["week"])
    n = sum(1 for d in days if d <= later - timedelta(days=1))
    dd, net = ES._days_and_net({x: ([d.isoformat() for d in days[:n]], v[:n]) for x, v in full.items()})
    again = {}
    again.update(ER.week_records(fr, dd, net))
    due_weeks = {f: [s for s in w if ES.due(next(iter(s.values()))["last_day"], later)] for f, w in again.items()}
    assert ER._same(due_weeks, opened_weeks)
    path = [p for p in ER.elond_path([fr], again)]
    assert ER._same([p for p in path if p["week_index"] < len(opened_elond)], opened_elond)


def test_unsealed_writes_are_refused_outside_a_rehearsal():
    seal.disable()
    days = _weekdays(300)
    fams = [{"family": "F", "members": [{"executable": "X", "hypothesis": "h"}]}]
    st = {"X": {"dates": [d.isoformat() for d in days[:260]], "net": [0.0] * 260}}
    with ER.rehearsal():
        fr = ER.freeze_record("AB-1", days[259].isoformat() + "T21:00:00Z", fams, 0, st, {}, unhedged_for_life=True)
    series = {"X": ([d.isoformat() for d in days], np.zeros(len(days)))}
    with pytest.raises(seal.SealError):
        ES.weekly_intents([fr], series, days[-1] + timedelta(days=30))


def test_the_runner_hook_patch_still_applies_cleanly(tmp_path):
    """docs/manhattan/ops/drafts/runner-eprocess-step.patch is kept unapplied (runner.py is shared with N1, 03-D27).
    It applies after access-startup-state.patch (the C9 start-up window, whose series it uses), so both must keep
    applying, in that order, to the current access.py, runner.py and blinding.py."""
    import shutil
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    drafts = root / "docs" / "manhattan" / "ops" / "drafts"
    for f in ("manhattan/access.py", "manhattan/ops/runner.py", "manhattan/ops/blinding.py"):
        (tmp_path / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(root / f, tmp_path / f)
    for p in ("access-startup-state.patch", "runner-eprocess-step.patch"):
        r = subprocess.run(["git", "apply", str(drafts / p)], cwd=tmp_path, capture_output=True, text=True)
        assert r.returncode == 0, (p, r.stderr)
