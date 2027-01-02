"""Item (17): chat 02's 22 calendar universes (NEEDS_CALENDARS_SWAPS.md @ c8e97ff) typed, and the rule calendars
generated as canonical events known from the rule's publication. Rules only; no market data."""
from __future__ import annotations

from datetime import date

from manhattan.hte import declared as DC
from manhattan.ops import calendar_adapters as CA
from manhattan.ops import record_calendars as RC
from manhattan.ops import source_catalogue as SC  # noqa: F401  (registers rule_calendars)
from manhattan.ops import vintages as V

CHAT02 = ("record:index_inclusion_dates", "record:wasde_dates", "record:opec_dates", "record:gold_festival_dates",
          "record:rvp_transition_dates", "record:first_notice_dates", "record:remittance_peak_dates",
          "record:mining_tax_dates", "record:tourism_season_dates", "record:equity_index_review_dates",
          "record:syndication_dates", "record:weather_windows", "record:eia_gas_report_dates", "holiday_eve",
          "record:ust_announcements", "record:cb_meeting_dates", "record:eia_wpsr_dates", "record:ecb_purchase_dates")


def test_every_calendar_chat_02_lists_has_one_typed_answer():
    for cal in CHAT02:
        x = RC.calendar_name(cal)
        assert x["kind"] in ("event", "unserved", "panel"), cal
        assert SC.panel_name(cal)["kind"] == x["kind"]                       # the same answer via panel_name
        if x["kind"] == "event":
            src, typ, _, _ = DC.parse_event_name(x["name"])
            assert typ in V.EVENT_SOURCES[src].event_types, cal
        elif x["kind"] == "panel":
            assert x["view"] == "rows_to_notice", cal
        else:
            assert x["reason"] in ("manual_capture", "no_adapter", *SC.STRUCTURAL_REASONS) and x["detail"], cal
    served = [c for c in CHAT02 if RC.calendar_name(c)["kind"] in ("event", "panel")]
    assert len(served) == 16                             # all but the 2 manual ones (ECB: C; B1-F39 festivals; OPEC: D)


def test_rule_calendars_are_canonical_events_known_before_the_window():
    src = V.EVENT_SOURCES["rule_calendars"]
    for name in RC.RULE_CALENDARS:
        ev = RC.events(name, range(2000, 2020))
        parsed = V.parse_events(src, CA.canonical(ev))
        assert parsed and all(e.event_type == name for e in parsed), name
        if name == "mining_tax_dates":                       # Peru: known from each SUNAT resolution (B2-F56)
            assert all(e.announced < e.event_date for e in parsed)
            parsed = [e for e in parsed if dict(e.attributes).get("country") != "PE"]
        if name == "gold_festival_dates":                    # lunisolar tables: known from the start of the year before
            assert all(e.announced == date(e.event_date.year - 1, 1, 1) for e in parsed)
            continue
        assert all(e.announced <= date(1999, 12, 31) for e in parsed if not dict(e.attributes).get("unscheduled"))


def test_the_rules_give_the_known_dates():
    assert date(2019, 7, 3) in [e[2] for e in RC.events("holiday_eve", [2019])]       # before Independence Day
    assert date(2019, 4, 18) in [e[2] for e in RC.events("holiday_eve", [2019])]      # before Good Friday
    assert RC.nyse_rule_holidays(2019)[0] == date(2019, 1, 1) and date(2019, 11, 28) in RC.nyse_rule_holidays(2019)
    rvp = RC.events("rvp_transition_dates", [2019, 2020])
    assert [e[2] for e in rvp] == [date(2019, 2, 28), date(2020, 2, 28)]
    msci = [e[2] for e in RC.events("equity_index_review_dates", [2019])]
    assert msci == [date(2019, 2, 28), date(2019, 5, 31), date(2019, 8, 30), date(2019, 11, 29)]
    ph = [e for e in RC.events("remittance_peak_dates", [2019]) if e[4]["country"] == "PH"
          and e[4]["occasion"] == "mothers_day"]
    assert ph[0][2] == date(2019, 5, 12)                                                 # second Sunday of May
    assert [e[2] for e in RC.events("mining_tax_dates", [2017]) if e[4]["country"] == "CL"] == [date(2017, 4, 28)]
    sandy = [e for e in RC.events("holiday_eve", [2012]) if e[4].get("unscheduled")]
    assert sandy and sandy[0][3] == date(2012, 10, 28)                                  # known when announced


def test_first_notice_rows_come_from_the_contracts_first_notice_days(tmp_path):
    import numpy as np
    from manhattan.hte import vendor_panel as VP
    from manhattan.hte.features import FeatureCache
    from manhattan.marketdata import fixture_panels as FP
    fs = FP.fixture_store(tmp_path / "st", ("XA", "XB"), first_year=2016, last_year=2020)
    spec = VP.VendorPanelSpec(fs.source_id, (VP.DomainSpec("commodity", ("SYN_XA", "SYN_XB")),),
                              date(2017, 1, 2), date(2019, 12, 31), fixture_seed=0)
    p = VP.build(fs.vintages, spec, contracts=fs.contracts, fence=FP.FENCE)
    to, since = p.market("commodity")["rows_to_notice"], p.market("commodity")["rows_since_notice"]
    days = np.asarray(p.dates).astype("datetime64[D]")
    fn = sorted({np.datetime64(c.first_notice, "D") for c in fs.contracts.values()
                 if c.instrument_id == "SYN_XA" and c.first_notice})
    hits = np.flatnonzero(to[:, 0] == 0)
    assert hits.size >= 8 and all(days[i] in fn for i in hits)               # zero exactly on a notice day
    assert np.all(np.diff(to[hits[0] + 1: hits[1] + 1, 0]) == -1)                 # counts down to the next one
    assert np.array_equal(np.flatnonzero(since[:, 0] == 0), hits)
    x = FeatureCache(p, enabled=False).get("commodity", "rows_to_notice")
    assert np.array_equal(x, to, equal_nan=True)


def test_item_20_rule_calendars():
    assert RC.events("lunar_new_year_dates", [2015])[0][2] == date(2015, 2, 19)
    mx = RC.events("mx_tax_deadlines", [2019])
    assert len(mx) == 14 and date(2019, 3, 19) in [e[2] for e in mx]          # Sunday 17, holiday 18 March
    assert date(2019, 4, 30) in [e[2] for e in mx if e[4]["kind"] == "annual_individuals"]
    pen = RC.events("pension_contribution_dates", [2019])
    assert sorted({e[4]["country"] for e in pen}) == ["CL", "MX"] and len(pen) == 6 + 12
    wpsr = [e[2] for e in RC.events("eia_wpsr_dates", [2019])]
    assert all(d.weekday() == 2 for d in wpsr) and date(2019, 7, 3) not in wpsr   # Independence Day week out
    assert date(2019, 11, 28) not in [e[2] for e in RC.events("eia_gas_report_dates", [2019])]
    assert date(2019, 10, 14) in RC.us_federal_holidays(2019) and date(2019, 11, 11) in RC.us_federal_holidays(2019)


def test_every_calendar_key_resolves_through_panel_name():
    keys = ("lunar_new_year_dates", "pension_contribution_dates", "mx_tax_deadlines", "jp_lifer_plan_dates",
            "ust_auction_dates", "buyback_dates", "ust_refunding_dates", "ust_announcements", "cb_meeting_dates:ecb",
            "cb_meeting_dates:boe", "wasde_dates", "eia_wpsr_dates", "eia_gas_report_dates", "gold_festival_dates",
            "first_notice_dates", "mining_tax_dates", "equity_index_review_dates")
    for k in keys:
        x = SC.panel_name(k)
        assert x["kind"] in ("event", "panel", "unserved"), k
        if x["kind"] == "event":
            src, typ, _, where = DC.parse_event_name(x["name"])
            assert typ in V.EVENT_SOURCES[src].event_types, k
    assert SC.panel_name("cb_meeting_dates:boe")["name"].endswith("@bank=boe")
    assert "Peru" in SC.panel_name("mining_tax_dates")["detail"] and "licensed" in \
        SC.panel_name("equity_index_review_dates")["detail"]
    assert SC.panel_name("jp_lifer_plan_dates")["reason"] == "manual_capture"


def test_gold_festival_dates_pool_three_festivals_known_a_year_ahead():
    """B1-F39 (chat 02's spec, master): Lunar New Year, Akshaya Tritiya and Dhanteras, 1990-2026, one pooled rule
    calendar, each date known from 1 January of the year before; disagreements resolved to the observance day."""
    ev = RC.events("gold_festival_dates", range(1990, 2027))
    by = {(dict(e[4])["festival"], e[2].year): e[2] for e in ev}
    assert len(ev) == 3 * 37 and {f for f, _ in by} == {"lunar_new_year", "akshaya_tritiya", "dhanteras"}
    assert by[("akshaya_tritiya", 2013)] == date(2013, 5, 13) and by[("dhanteras", 2016)] == date(2016, 10, 28)
    assert by[("lunar_new_year", 1990)] == date(1990, 1, 27) and by[("lunar_new_year", 2026)] == date(2026, 2, 17)
    assert all(e[3] == date(e[2].year - 1, 1, 1) for e in ev)
    assert all(4 <= d.month <= 5 for (f, _), d in by.items() if f == "akshaya_tritiya")
    assert all(10 <= d.month <= 11 for (f, _), d in by.items() if f == "dhanteras")
    assert RC.calendar_name("record:gold_festival_dates")["name"] == "event:rule_calendars:gold_festival_dates"


def test_peru_mining_tax_dates_come_from_sunat_resolutions():
    """B2-F56 (master): Peru's annual return deadline per filing year, known from the resolution's publication."""
    ev = [e for e in RC.events("mining_tax_dates", range(1999, 2021)) if dict(e[4])["country"] == "PE"]
    by = {e[2].year: e for e in ev}
    assert sorted(by) == list(range(1999, 2021))
    assert by[2005][2] == date(2005, 4, 8) and by[2005][3] == date(2005, 1, 21)
    assert by[2010][3] == date(2010, 1, 15)                 # gazette date not found: the documented upper bound
    assert all(e[3] < date.fromisoformat(dict(e[4])["earliest_due"]) <= e[2] for e in ev)
