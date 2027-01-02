"""Chat 02's record calendars (``docs/manhattan/families/NEEDS_CALENDARS_SWAPS.md`` on claude/m02-families @
c8e97ff, master item 17): every ``record:<name>`` anchor typed, and the ones a published rule fixes generated here.

A rule calendar's dates are fixed by a rule published before the exploration window, so every date is known from
the rule's publication (``RULE_KNOWN``). That is what lets a ``scheduled_window`` enter positions before the anchor
(``rows_to_next``). An exceptional date (an unscheduled exchange closure) is known only from its announcement.
:func:`events` returns ``canonical_event`` tuples for the event source ``rule_calendars`` (event type = the
calendar name, one attribute per sub-calendar). :func:`calendar_name` gives the typed answer for each of the 22
calendars.

The rules (draft v1; chat 02 confirms the definitions):

- ``weather_windows``: Brazil coffee frost season, 1 June to 31 August (``window=kc_frost``, anchors at both ends);
  US corn pollination, 1 to 31 July (``window=zc_pollination``). Chat 02's definitions.
- ``tourism_season_dates``: Thailand 1 November, Turkey 1 June (``country``). Chat 02's definitions.
- ``remittance_peak_dates``: Mexico's Mother's Day 10 May; the Philippines' Mother's Day, the second Sunday of May;
  Christmas, 25 December, for both (``country``, ``occasion``). School-year starts are not a fixed rule (Mexico's SEP
  calendar moves every year), so they are left out and typed manual.
- ``rvp_transition_dates``: NYMEX RBOB is summer grade (low RVP) from the April contract. That contract becomes the
  front when the March contract expires on the last business day of February (the contract's last-trading-day rule).
- ``holiday_eve``: the last session before each NYSE full-day holiday (rule holidays from the exchange's published
  rule set), for the CME roots CL and HG. The unscheduled closures 2001-09-11..14, 2004-06-11, 2007-01-02,
  2012-10-29..30 and 2018-12-05 are known only from their announcement day (see ``ANNOUNCED_CLOSURES``).
- ``equity_index_review_dates``: MSCI quarterly index reviews take effect as of the close of the last business day
  of February, May, August and November. The dates follow the rule; *which* countries had announced weight changes
  is MSCI's announcement content (licensed), so the country filter is not served.
- ``mining_tax_dates``: Chile's annual income-tax deadline, 30 April (``country=CL``; rolled back to the previous
  weekday). Peru's deadline follows SUNAT's yearly schedule by taxpayer number and is not a fixed rule (typed
  manual).
"""
from __future__ import annotations

from datetime import date, timedelta

RULE_KNOWN = date(1999, 12, 31)          # every rule here was published before the exploration window
SOURCE = "rule_calendars"
NYSE_RULE_HOLIDAYS = ("new_year", "mlk", "presidents", "good_friday", "memorial", "independence", "labor",
                      "thanksgiving", "christmas")
# unscheduled NYSE closures, (first day, last day, announced): known from the announcement only
ANNOUNCED_CLOSURES = ((date(2001, 9, 11), date(2001, 9, 14), date(2001, 9, 11)),
                      (date(2004, 6, 11), date(2004, 6, 11), date(2004, 6, 7)),
                      (date(2007, 1, 2), date(2007, 1, 2), date(2006, 12, 28)),
                      (date(2012, 10, 29), date(2012, 10, 30), date(2012, 10, 28)),
                      (date(2018, 12, 5), date(2018, 12, 5), date(2018, 12, 1)))


def _nth_weekday(y, m, wd, n):
    d = date(y, m, 1)
    d += timedelta(days=(wd - d.weekday()) % 7)
    return d + timedelta(weeks=n - 1)


def _last_weekday(y, m, wd):
    d = date(y + (m == 12), m % 12 + 1, 1) - timedelta(days=1)
    return d - timedelta(days=(d.weekday() - wd) % 7)


def _easter(y):
    a, b, c = y % 19, y // 100, y % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l_ = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l_) // 451
    month = (h + l_ - 7 * m + 114) // 31
    return date(y, month, (h + l_ - 7 * m + 114) % 31 + 1)


def _observed(d):
    return d - timedelta(days=1) if d.weekday() == 5 else d + timedelta(days=1) if d.weekday() == 6 else d


def nyse_rule_holidays(y: int) -> list[date]:
    """NYSE full-day holidays by rule (Saturday holidays are not moved to Friday for New Year, as the exchange
    does). Juneteenth (from 2022) is outside the exploration window."""
    out = []
    ny = date(y, 1, 1)
    if ny.weekday() != 5:
        out.append(_observed(ny))
    out += [_nth_weekday(y, 1, 0, 3), _nth_weekday(y, 2, 0, 3), _easter(y) - timedelta(days=2),
            _last_weekday(y, 5, 0), _observed(date(y, 7, 4)), _nth_weekday(y, 9, 0, 1), _nth_weekday(y, 11, 3, 4),
            _observed(date(y, 12, 25))]
    return sorted(out)


def _prev_weekday(d, closed=frozenset()):
    d -= timedelta(days=1)
    while d.weekday() >= 5 or d in closed:
        d -= timedelta(days=1)
    return d


def _last_business_day(y, m, closed=frozenset()):
    d = date(y + (m == 12), m % 12 + 1, 1)
    return _prev_weekday(d, closed)


# Lunar New Year (first day of the lunar year), a published lunisolar table, known years ahead (checked against
# several published tables on 22 December 2026)
LUNAR_NEW_YEAR = {1990: (1, 27), 1991: (2, 15), 1992: (2, 4), 1993: (1, 23), 1994: (2, 10), 1995: (1, 31),
                  1996: (2, 19), 1997: (2, 7), 1998: (1, 28), 1999: (2, 16),
                  2021: (2, 12), 2022: (2, 1), 2023: (1, 22), 2024: (2, 10), 2025: (1, 29), 2026: (2, 17),
                  2000: (2, 5), 2001: (1, 24), 2002: (2, 12), 2003: (2, 1), 2004: (1, 22), 2005: (2, 9),
                  2006: (1, 29), 2007: (2, 18), 2008: (2, 7), 2009: (1, 26), 2010: (2, 14), 2011: (2, 3),
                  2012: (1, 23), 2013: (2, 10), 2014: (1, 31), 2015: (2, 19), 2016: (2, 8), 2017: (1, 28),
                  2018: (2, 16), 2019: (2, 5), 2020: (1, 25)}


def us_federal_holidays(y: int) -> list[date]:
    """US federal holidays (5 U.S.C. 6103) with their observed days; Juneteenth only from 2021."""
    out = [_observed(date(y, 1, 1)), _nth_weekday(y, 1, 0, 3), _nth_weekday(y, 2, 0, 3), _last_weekday(y, 5, 0),
           _observed(date(y, 7, 4)), _nth_weekday(y, 9, 0, 1), _nth_weekday(y, 10, 0, 2), _observed(date(y, 11, 11)),
           _nth_weekday(y, 11, 3, 4), _observed(date(y, 12, 25))]
    if y >= 2021:
        out.append(_observed(date(y, 6, 19)))
    return sorted(out)


def mx_bank_holidays(y: int) -> frozenset:
    """Mexican non-business days for tax deadlines (CFF art. 12): the statutory rest days (LFT art. 74; Monday
    rules from 2006), Holy Thursday and Friday and 12 December (bank holidays), and 1 December of inauguration
    years."""
    e = _easter(y)
    days = {date(y, 1, 1), date(y, 5, 1), date(y, 9, 16), date(y, 12, 25), date(y, 12, 12),
            e - timedelta(days=3), e - timedelta(days=2)}
    if y >= 2006:
        days |= {_nth_weekday(y, 2, 0, 1), _nth_weekday(y, 3, 0, 3), _nth_weekday(y, 11, 0, 3)}
    else:
        days |= {date(y, 2, 5), date(y, 3, 21), date(y, 11, 20)}
    if y in (2000, 2006, 2012, 2018):
        days.add(date(y, 12, 1))
    return frozenset(days)


def _next_business(d: date, closed) -> date:
    while d.weekday() >= 5 or d in closed:
        d += timedelta(days=1)
    return d


def _month_end(y: int, m: int) -> date:
    return (date(y + m // 12, m % 12 + 1, 1) - timedelta(days=1))


def events(name: str, years) -> list[tuple]:
    """``canonical_event`` tuples of one rule calendar for ``years`` (event type = ``name``)."""
    out = []

    def add(d, ann, **attrs):
        key = "-".join(str(v) for v in attrs.values())
        out.append((name, f"{name}-{d.isoformat()}" + (f"-{key}" if key else ""), d, ann, attrs))
    for y in years:
        closed = frozenset(nyse_rule_holidays(y))
        if name == "weather_windows":
            add(date(y, 6, 1), RULE_KNOWN, window="kc_frost", edge="start")
            add(date(y, 8, 31), RULE_KNOWN, window="kc_frost", edge="end")
            add(date(y, 7, 1), RULE_KNOWN, window="zc_pollination", edge="start")
            add(date(y, 7, 31), RULE_KNOWN, window="zc_pollination", edge="end")
        elif name == "tourism_season_dates":
            add(date(y, 11, 1), RULE_KNOWN, country="TH")
            add(date(y, 6, 1), RULE_KNOWN, country="TR")
        elif name == "remittance_peak_dates":
            add(date(y, 5, 10), RULE_KNOWN, country="MX", occasion="mothers_day")
            add(_nth_weekday(y, 5, 6, 2), RULE_KNOWN, country="PH", occasion="mothers_day")
            for c in ("MX", "PH"):
                add(date(y, 12, 25), RULE_KNOWN, country=c, occasion="christmas")
        elif name == "rvp_transition_dates":
            add(_last_business_day(y, 2, closed), RULE_KNOWN, contract="RB", to="summer")
        elif name == "holiday_eve":
            for h in nyse_rule_holidays(y):
                add(_prev_weekday(h, closed), RULE_KNOWN, holiday=h.isoformat())
            for a, b, ann in ANNOUNCED_CLOSURES:
                if a.year == y:
                    eve = _prev_weekday(a, closed)
                    add(eve, max(ann, eve), holiday=a.isoformat(), unscheduled=True)
        elif name == "equity_index_review_dates":
            for m in (2, 5, 8, 11):
                add(_last_business_day(y, m, closed), RULE_KNOWN, review="semi_annual" if m in (5, 11) else
                    "quarterly")
        elif name == "lunar_new_year_dates":
            if y in LUNAR_NEW_YEAR:
                add(date(y, *LUNAR_NEW_YEAR[y]), RULE_KNOWN, festival="lunar_new_year")
        elif name == "gold_festival_dates":                       # B1-F39 (chat 02's spec): one pooled event set
            prior = date(y - 1, 1, 1)                                # published years ahead: the year before
            if y in LUNAR_NEW_YEAR:
                add(date(y, *LUNAR_NEW_YEAR[y]), prior, festival="lunar_new_year")
            for fest in ("akshaya_tritiya", "dhanteras"):
                d = gold_festivals().get((fest, y))
                if d is not None:
                    add(d, prior, festival=fest)
        elif name == "mx_tax_deadlines":
            mx = mx_bank_holidays(y) | mx_bank_holidays(y + 1)
            for m in range(1, 13):                                   # monthly provisional payments: the 17th
                add(_next_business(date(y, m, 17), mx), RULE_KNOWN, kind="monthly")
            add(_next_business(date(y, 3, 31), mx), RULE_KNOWN, kind="annual_companies")
            add(_next_business(date(y, 4, 30), mx), RULE_KNOWN, kind="annual_individuals")
        elif name == "pension_contribution_dates":
            mx = mx_bank_holidays(y)
            for m in (1, 3, 5, 7, 9, 11):                            # Mexico: bimonthly SAR/RCV contributions
                add(_next_business(date(y, m, 17), mx), RULE_KNOWN, country="MX")
            for m in range(1, 13):                                   # Chile: AFP contributions, first 10 days
                add(_next_business(date(y, m, 10), frozenset()), RULE_KNOWN, country="CL")
        elif name in ("eia_wpsr_dates", "eia_gas_report_dates"):
            fed = set(us_federal_holidays(y))
            wd = 2 if name == "eia_wpsr_dates" else 3                # Wednesday WPSR, Thursday storage report
            d = date(y, 1, 1)
            d += timedelta(days=(wd - d.weekday()) % 7)
            while d.year == y:
                monday = d - timedelta(days=d.weekday())
                if not any(monday + timedelta(days=k) in fed for k in range(5)):
                    add(d, RULE_KNOWN, rule="standard day (holiday weeks left out)")
                d += timedelta(days=7)
        elif name == "payout_months":                               # A7: dividend payout seasons (chat 02)
            for c, (m0, m1) in (("KR", (4, 4)), ("TW", (7, 8))):
                add(date(y, m0, 1), RULE_KNOWN, country=c, edge="start")
                add(_month_end(y, m1), RULE_KNOWN, country=c, edge="end")
        elif name == "southern_harvest_months":                     # A8: southern-hemisphere soybean harvest
            for c, (m0, m1) in (("BR", (2, 4)), ("AR", (4, 6))):
                add(date(y, m0, 1), RULE_KNOWN, country=c, edge="start")
                add(_month_end(y, m1), RULE_KNOWN, country=c, edge="end")
        elif name == "mining_tax_dates":
            d = date(y, 4, 30)
            while d.weekday() >= 5:
                d -= timedelta(days=1)
            add(d, RULE_KNOWN, country="CL")
            pe = sunat_annual_return().get(y)                      # Peru: filed in year y (master, B2-F56)
            if pe is not None:
                add(pe["latest_due"], pe["known"], country="PE", earliest_due=pe["earliest_due"].isoformat(),
                    resolution=pe["resolution"])
        else:
            raise ValueError(f"{name} is not a rule calendar here")
    return sorted(out, key=lambda e: (e[2], e[1]))


def sunat_annual_return() -> dict:
    """{filing year: row} of Peru's annual income-tax return calendars, filing years 1999-2020, from
    docs/manhattan/hte/reference/sunat_annual_return.csv (facts compiled 23 December 2026, one SUNAT URL per row):
    the resolution, the day it was public (``known``: the gazette publication; for 2010, 2012 and 2017 filing years,
    where the gazette date was not found, a documented upper bound) and the earliest and latest due dates of the
    calendar by the RUC's last digit. Large taxpayers (mining companies) follow that calendar; the event is the latest
    due date, by which every one of them has filed and paid."""
    import csv as _csv
    from pathlib import Path
    p = Path(__file__).resolve().parents[2] / "docs/manhattan/hte/reference/sunat_annual_return.csv"
    out = {}
    for r in _csv.DictReader(p.open()):
        out[int(r["filing_year"])] = {"resolution": r["resolution"], "known": date.fromisoformat(r["known"]),
                                      "earliest_due": date.fromisoformat(r["earliest_due"]),
                                      "latest_due": date.fromisoformat(r["latest_due"]), "url": r["source_url"]}
    return out


def gold_festivals() -> dict:
    """{(festival, year): civil date in India} for Akshaya Tritiya and Dhanteras, 1990-2026, from
    docs/manhattan/hte/reference/gold_festivals.csv (facts compiled 23 December 2026, one source URL per row, a second
    agreeing source on 42 of 74 rows; where sources disagreed, the observance (purchase) day reported in dated news
    is used; Akshaya Tritiya 2005 is noted unresolved). Lunisolar dates are published years ahead."""
    import csv as _csv
    from pathlib import Path
    p = Path(__file__).resolve().parents[2] / "docs/manhattan/hte/reference/gold_festivals.csv"
    return {(r["festival"], int(r["year"])): date.fromisoformat(r["date"]) for r in _csv.DictReader(p.open())}


RULE_CALENDARS = ("weather_windows", "tourism_season_dates", "remittance_peak_dates", "rvp_transition_dates",
                  "holiday_eve", "equity_index_review_dates", "mining_tax_dates", "lunar_new_year_dates",
                  "mx_tax_deadlines", "pension_contribution_dates", "eia_wpsr_dates", "eia_gas_report_dates",
                  "payout_months", "southern_harvest_months", "gold_festival_dates")
WINDOW_CALENDARS = ("payout_months", "southern_harvest_months")     # start/end edges per country: column = country
# calendars served by the free adapters (ops.calendar_adapters), as event names
ADAPTED = {
    "ust_announcements": ("event:us_release_calendar:ust_announcement",
                          "FOMC (Fed historical pages), CPI and employment (release dates from the ALFRED vintages "
                          "already captured, known from the previous release: each names the next); one combined "
                          "type, attribute kind"),
    "purchase_ops_dates": ("event:cb_decisions:purchase_operation@bank=fed",
                           "the New York Fed's outright Treasury purchase operations (calendar_adapters."
                           "fed_purchase_events, markets API from 2008), each known on the previous weekday; the BoJ "
                           "leg (record:purchase_ops_dates:boj) is not built: JB is not in the subscription"),
    "cb_meeting_dates": ("event:cb_decisions:meeting",
                         "ECB yearly decision lists, the Bank of England MPC pages and the FOMC (Fed historical "
                         "pages, calendar_adapters.fed_meetings) and the Bank of Canada's fixed announcement dates "
                         "(calendar_adapters.boc_meetings, known from each schedule's publication); columns ecb, "
                         "boe, fed and boc are @bank=<column>; unscheduled decisions are known on their day"),
    "wasde_dates": ("event:commodity_calendar:wasde", "USDA ESMIS release list, known from the previous release"),
    "ust_auction_dates": ("event:treasury_ops:auction", "Fiscal Data auctions_query: auction day, known from the "
                                                         "announcement"),
    "ust_refunding_dates": ("event:treasury_ops:refunding", "Fiscal Data: the refunding statement day, known from "
                                                             "the previous statement"),
    "ecb_purchase_dates": ("event:cb_decisions:purchase_calendar@bank=ecb",
                           "Eurosystem PSPP purchase months from the ECB's dated Governing Council decisions "
                           "(calendar_adapters.ecb_purchase_events, ECB_PSPP_DECISIONS with the source URL per row): "
                           "one event per month with net purchases, dated on its first weekday, known from the first "
                           "decision whose stated horizon covered it (open-ended from November 2019: later months "
                           "known on the last weekday of the month before); a later decision that changes a month's "
                           "pace adds a version known from that decision (H2b; ecb_purchase_captures)"),
    "opec_dates": ("event:commodity_calendar:opec_meeting",
                   "OPEC Conference, consultative and OPEC/non-OPEC ministerial meetings 2000-2019 "
                   "(calendar_adapters.opec_events, docs/manhattan/hte/reference/opec_meetings.csv, one URL per row): "
                   "an ordinary Conference known from the verified earlier communique that set it, a moved meeting "
                   "from the move's announcement, every other meeting one weekday before"),
    "dm_auction_dates": ("event:dmo_calendars:auction",
                         "German, UK and Japanese government bond auctions from each office's free results file "
                         "(calendar_adapters.finanzagentur_auctions, dmo_auctions, mof_auctions); known on the later "
                         "of the previous quarter's last weekday and 7 days before (DE, from Q4 2001), the Tuesday "
                         "of the preceding week (GB) or the previous weekday (JP), never on the auction day; "
                         "attribute country"),
    "buyback_dates": ("event:treasury_ops:buyback", "Fiscal Data buybacks_operations, known on the operation day"),
}
# the other calendars: (kind, where or reason)
TYPED = {
    "first_notice_dates": ("panel", "contract reference data the vendor panel reads (each contract's first notice "
                                    "day, fixed at listing, so known in advance): market arrays rows_to_notice and "
                                    "rows_since_notice per root, feature views of the same names; cash-settled "
                                    "roots have none (NaN); a spread takes its long leg's root"),
    "index_inclusion_dates": ("no_complete_free_archive",
                              "structural (master): no free archive of index providers' inclusion announcements "
                              "(J.P. Morgan publishes none; Bloomberg refuses access), so a complete 2003-2019 table "
                              "for B1-F06 cannot be shown from issuer statements; a partial table would bias results"),
    "em_auction_dates": ("manual_capture", "EM debt offices' auction calendars (one site per country, PDFs and "
                                           "press releases)"),
    "syndication_dates": ("mechanism_needs_unavailable_mandate_dates",
                          "structural (master): B2-F75's mechanism is the window between mandate and pricing; mandate "
                          "announcement dates are published only by Ireland (NTMA); Belgium, Germany and France give "
                          "pricing dates only"),
    "jp_lifer_plan_dates": ("manual_capture", "Japanese life insurers' plan announcements (issuance_events, a "
                                              "judgement rule)"),
}


NOTES = {
    "mining_tax_dates": "Chile (30 April, statute) and Peru (attribute country=PE: SUNAT's annual-return calendar, "
                        "the latest due date by RUC digit, known from the resolution's publication; "
                        "docs/manhattan/hte/reference/sunat_annual_return.csv, one URL per row, filing years "
                        "1999-2020)",
    "pension_contribution_dates": "Mexico (bimonthly, by the 17th of Jan, Mar, May, Jul, Sep, Nov) and Chile (AFP, "
                                  "within the first 10 days of the month) as statute read; Colombia (PILA by the "
                                  "employer's NIT digit, set by decree) is a manual capture",
    "equity_index_review_dates": "dates only: which countries had announced weight changes is MSCI's licensed "
                                 "announcement content (licensed)",
    "eia_wpsr_dates": "standard Wednesdays only: EIA's holiday-week shifts are irregular and their history is not "
                      "free to read here, so weeks with a federal holiday are left out (never guessed)",
    "eia_gas_report_dates": "standard Thursdays only, holiday weeks left out (as eia_wpsr_dates)",
    "payout_months": "chat 02's A7 (B1-F07): fixed dividend payout seasons, Korea April and Taiwan July-August, "
                     "as window edges (edge start / end) per country (columns kr, tw)",
    "southern_harvest_months": "chat 02's A8 (B2-F95): southern-hemisphere soybean harvest, Brazil February-April "
                               "and Argentina April-June, as window edges per country (columns br, ar)",
}
ALL = set(RULE_CALENDARS) | set(ADAPTED) | {"first_notice_dates"}


def calendar_name(cal: str) -> dict:
    """The typed answer for one calendar: ``record:<name>``, ``holiday_eve`` or a bare calendar key (optionally
    ``<key>:<column>``, e.g. ``cb_meeting_dates:ecb``)."""
    name, _, column = cal.removeprefix("record:").partition(":")
    if name in ADAPTED:
        ev, why = ADAPTED[name]
        if name == "cb_meeting_dates" and column in ("ecb", "boe", "fed", "boc"):
            ev = f"{ev}@bank={column}"
        if name == "purchase_ops_dates" and column == "boj":
            return {"calendar": cal, "kind": "unserved", "reason": "not_captured",
                    "detail": "the BoJ's monthly purchase schedule is not built: JB is not in the Norgate subscription"}
        return {"calendar": cal, "kind": "event", "name": ev, "detail": why}
    if name in WINDOW_CALENDARS and column:
        return {"calendar": cal, "kind": "event", "name": f"event:{SOURCE}:{name}@country={column.upper()}",
                "detail": "rule calendar (ops.record_calendars.events): the window's start and end edges for one "
                          "country, known from the rule's publication; " + NOTES[name]}
    if name in RULE_CALENDARS:
        return {"calendar": cal, "kind": "event", "name": f"event:{SOURCE}:{name}",
                "detail": "rule calendar (ops.record_calendars.events), known from the rule's publication"
                          + (f"; {NOTES[name]}" if name in NOTES else "")}
    if name in TYPED:
        kind, why = TYPED[name]
        if kind == "panel":
            return {"calendar": cal, "kind": "panel", "view": "rows_to_notice",
                    "feature": {"name": "rows_to_notice"}, "also": {"name": "rows_since_notice"}, "detail": why}
        if kind == "event":
            return {"calendar": cal, "kind": "event", "name": "event:us_release_calendar:fomc", "detail": why}
        return {"calendar": cal, "kind": "unserved", "reason": kind, "detail": why}
    return {"calendar": cal, "kind": "unserved", "reason": "needs_definition", "detail": f"unknown calendar {name}"}
