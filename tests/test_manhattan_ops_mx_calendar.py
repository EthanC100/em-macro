"""Record sources for A01, ``mx_bank_holidays`` and ``mx_tax_deadlines`` (manhattan/ops/mx_calendar.py).

Fixtures and synthetic lists only; nothing is fetched. Everything about the Mexican calendar here is UNVERIFIED and
the tests pin that the code says so: the contracts name the four open items, the fixture is marked unverified, and
anything loaded from it is reconstructed (never confirmatory evidence).
"""
import json
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pytest

from manhattan import roles
from manhattan import spec as S
from manhattan.availability import validate_source
from manhattan.engine import backtest
from manhattan.engine.pit import PitError, PitStore, Reader
from manhattan.ops import compiler as CP
from manhattan.ops import data as DATA
from manhattan.ops import mx_calendar as MX
from manhattan.ops import records as R
from manhattan.ops import signal_kinds as SK
from manhattan.ops import timing as TM

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests/fixtures/manhattan/mx_bank_holidays_unverified.json"
FENCE = roles.Fence(exploration_end=date(2019, 12, 31), reserve={})
D = date


def pattern(year):
    """The closing-day pattern the fixture was generated from (UNVERIFIED; see the fixture's status)."""
    e = TM.easter(year)
    days = [D(year, 1, 1), TM._nth_weekday(year, 2, 0, 1), TM._nth_weekday(year, 3, 0, 3), e - timedelta(days=3),
            e - timedelta(days=2), D(year, 5, 1), D(year, 9, 16), D(year, 11, 2), TM._nth_weekday(year, 11, 0, 3),
            D(year, 12, 12), D(year, 12, 25)]
    if year == 2018:
        days.append(D(2018, 12, 1))
    if year in (2024, 2030):
        days.append(D(year, 10, 1))
    return sorted(d for d in days if d.weekday() < 5)


def test_the_contracts_are_valid_and_say_what_is_unverified():
    for name in ("mx_bank_holidays", "mx_tax_deadlines"):
        c = R.contract(name)
        validate_source(c)
        assert c["availability"]["kind"] == "release_dates" and c["period_label"] == "publication_date"
        assert c["availability"]["reference"].startswith("UNVERIFIED")
        assert c["unverified"] == list(R.UNVERIFIED_MX) and len(c["unverified"]) == 4
        assert "publication_lag_days" not in c                           # per-vintage availability, never a fixed lag
    text = " ".join(R.UNVERIFIED_MX)
    for item in ("statute references", "holiday sources", "CFF art. 12", "Friday", "dias inhabiles"):
        assert item in text
    assert "not implemented" in R.contract("mx_tax_deadlines")["availability"]["reference"]
    assert "first close after its DOF publication date" in R.contract("mx_bank_holidays")["availability"]["day_mapping"]
    assert "both available" in R.contract("mx_tax_deadlines")["availability"]["day_mapping"]
    # these are record sources, not capture sources: the daily capture registry does not know them, nothing fetches them
    assert not {"mx_bank_holidays", "mx_tax_deadlines"} & set(DATA.SOURCES)


def test_the_fixture_is_marked_unverified_and_is_exactly_its_stated_pattern(tmp_path):
    body = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert body["verified"] is False and body["status"].startswith("UNVERIFIED FIXTURE")
    assert "placeholder_unverified" in body["published_basis"] and "placeholder_unverified" in body["rule_published_basis"]
    assert body["unverified"] == list(R.UNVERIFIED_MX)
    lists, header = MX.load_fixture(FIXTURE)
    assert [h.year for h in lists] == list(range(2018, 2028)) and header["verified"] is False
    for h in lists:
        assert sorted(h.holidays) == pattern(h.year) and h.published == D(h.year - 1, 12, 15)
        assert h.available == h.published + timedelta(days=1)            # the first close after the publication date
    assert D(2019, 4, 18) in lists[1].holidays and D(2019, 4, 19) in lists[1].holidays     # Holy Thursday, Good Friday
    bad = tmp_path / "does_not_say.json"
    bad.write_text(json.dumps({**body, "verified": "yes"}), encoding="utf-8")
    with pytest.raises(MX.MxCalendarError):
        MX.load_fixture(bad)                                             # a fixture must say whether it is verified


def test_fixture_records_are_reconstructed_never_historical_evidence():
    lists, header = MX.load_fixture(FIXTURE)
    st = PitStore()
    counts = MX.add_to_store(st, lists, rule_published=header["rule_published"])
    assert counts == {"mx_bank_holidays": sum(len(h.holidays) for h in lists), "mx_tax_deadlines": 13 * len(lists)}
    with pytest.raises(PitError, match="reconstructed"):
        st.require_historical_evidence()
    assert all(R.is_lane(n) for n in st.names())


def test_a_deadline_is_usable_only_when_the_rule_and_the_list_are_both_available():
    lists = [MX.HolidayList(2019, D(2018, 12, 14), frozenset({D(2019, 3, 18)}))]
    early_rule = MX.tax_deadline_records(MX.BankingDays(lists), rule_published=D(2010, 1, 4))
    late_rule = MX.tax_deadline_records(MX.BankingDays(lists), rule_published=D(2019, 2, 1))
    assert {(r.published, r.available) for r in early_rule} == {(D(2018, 12, 14), D(2018, 12, 15))}
    assert {(r.published, r.available) for r in late_rule} == {(D(2019, 2, 1), D(2019, 2, 2))}
    assert [r.day for r in early_rule] == [r.day for r in late_rule] and len(early_rule) == 13


def test_first_published_list_wins_and_a_roll_never_leaves_its_year():
    first = MX.HolidayList(2019, D(2018, 12, 14), frozenset({D(2019, 3, 18)}))
    amended = MX.HolidayList(2019, D(2019, 2, 20), frozenset({D(2019, 3, 18), D(2019, 3, 19)}))
    days = MX.BankingDays([amended, first])
    assert days.revisions == 1 and days.published(2019) == D(2018, 12, 14)          # the amendment is counted, not applied
    assert MX.roll_forward(D(2019, 3, 17), days) == D(2019, 3, 19)
    with pytest.raises(MX.MxCalendarError):
        days.is_business_day(D(2020, 1, 2))                                          # a year with no list is not guessed
    blocked = MX.BankingDays([MX.HolidayList(2019, D(2018, 12, 14),
                                             frozenset(D(2019, 12, d) for d in range(17, 32)))])
    assert MX.roll_forward(D(2019, 12, 17), blocked) is None                         # it would roll into 2020: no record
    assert len(MX.tax_deadline_records(blocked, rule_published=D(2010, 1, 4))) == 12
    with pytest.raises(MX.MxCalendarError):
        MX.HolidayList(2019, D(2018, 12, 14), frozenset({D(2020, 1, 1)}))


def test_a01_shape_compiles_and_runs_end_to_end_on_the_fixture():
    """The shape A01 would take (a scheduled window on MXN around mx_tax_deadline), on the unverified fixture and
    synthetic flat prices. A plumbing check: it reads targets only."""
    lists, header = MX.load_fixture(FIXTURE)
    cal = TM.calendar("us_fed_fx")
    days = cal.sessions(D(2018, 1, 2), D(2019, 12, 31))
    st = PitStore()
    for c in ("BRL", "MXN", "ZAR"):
        st.add(f"fx_{c}", days, np.ones(len(days)), lag_days=0)
    MX.add_to_store(st, lists, rule_published=header["rule_published"])
    f = S.family(mechanism="SYNTHETIC plumbing check; not a research hypothesis", mechanism_class="flow", sign="-",
                 counterparty="synthetic", kill_condition="synthetic", tail_exposure="none declared")
    sources = [DATA.SOURCES[s].publication_contract() for s in CP.UNIVERSES["U_FX_H10"].sources] \
        + [R.contract("mx_tax_deadlines")]
    h = S.hypothesis(f, domain="fx_daily", data_sources=sources,
                     signal={"kind": "scheduled_window", "anchor": "mx_tax_deadline", "instruments": "MXN",
                             "exit_offset": 0, "description": "plumbing check"},
                     frequency="D", grid={"entry_sessions": [0, 2], "reversal_sessions": [0, 1]},
                     primary_binding={"universe_id": "U_FX_H10", "cost_model_id": "C10BP", "sizing_id": "EW"},
                     timing={"calendar": "us_fed_fx", "horizon_sessions": 4,
                             "execution_lag": {"minutes": 0, "sessions": 1}, "data_cutoff": "2017-12-29"})
    assert CP.check_hypothesis(h) == []
    exes = list(CP.iter_executables(f, h, "c" * 40))
    assert [x.horizon_sessions for x in exes] == [1, 2, 3, 4]
    ses = SK.Sessions(cal)

    def held_from(start):
        w = Reader(st, caller="session", domain="fx_daily", fence=FENCE).window(start, D(2019, 12, 31))
        res = backtest.run(w, exes[3].strategy())                        # entry 2, reversal 1
        k = res.instruments.index("MXN")
        return {ses.next(res.dates[j].astype(object)): float(v[k]) for j, v in res.decisions.items() if v[k]}

    held = held_from(D(2017, 12, 1))
    # 17 March 2019 is a Sunday and the 18th a listed closing day: the window ends on the 19th and reverses on the 20th
    assert {d: w for d, w in held.items() if D(2019, 3, 10) < d < D(2019, 3, 25)} == {
        D(2019, 3, 15): -1.0, D(2019, 3, 18): -1.0, D(2019, 3, 19): -1.0, D(2019, 3, 20): 1.0}
    assert len([d for d, w in held.items() if w < 0]) == 3 * 26          # 13 deadlines a year, two years, three sessions
    # a window opened after the 2018 list was published (15 December 2017) does not see it: 2018 has no windows.
    # This is why the executable's warm-up reaches back by the anchor's publication lead.
    later = held_from(D(2018, 1, 2))
    assert len([d for d, w in later.items() if w < 0]) == 3 * 13 and min(later).year == 2019
    assert exes[3].warmup_days >= SK.ANCHORS["mx_tax_deadline"].lead_days
