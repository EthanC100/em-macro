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
        elif name == "mining_tax_dates":
            d = date(y, 4, 30)
            while d.weekday() >= 5:
                d -= timedelta(days=1)
            add(d, RULE_KNOWN, country="CL")
        else:
            raise ValueError(f"{name} is not a rule calendar here")
    return sorted(out, key=lambda e: (e[2], e[1]))


RULE_CALENDARS = ("weather_windows", "tourism_season_dates", "remittance_peak_dates", "rvp_transition_dates",
                  "holiday_eve", "equity_index_review_dates", "mining_tax_dates")
# the other calendars: (kind, where or reason)
TYPED = {
    "ust_announcements": ("event", "us_release_calendar (fomc: built, ops.calendar_adapters.fomc_events; cpi and "
                                   "employment: BLS yearly release schedules, free, adapter not built)"),
    "cb_meeting_dates": ("no_adapter", "ECB and Bank of England meeting calendars (free official pages, published "
                                       "in advance); event source cb_decisions type meeting, adapter not built"),
    "first_notice_dates": ("panel", "contract reference data the vendor panel reads (each contract's first notice "
                                    "day, fixed at listing, so known in advance): market arrays rows_to_notice and "
                                    "rows_since_notice per root, feature views of the same names; cash-settled "
                                    "roots have none (NaN); a spread takes its long leg's root"),
    "wasde_dates": ("no_adapter", "USDA WASDE release dates (ESMIS archive and yearly schedules, free)"),
    "eia_wpsr_dates": ("no_adapter", "EIA Weekly Petroleum Status Report release dates (EIA archive, free)"),
    "eia_gas_report_dates": ("no_adapter", "EIA Weekly Natural Gas Storage Report release dates (EIA archive, "
                                           "free)"),
    "index_inclusion_dates": ("manual_capture", "index providers' announcements (JPM GBI-EM, FTSE WGBI, "
                                                "Bloomberg): press releases, licence of the history unchecked"),
    "syndication_dates": ("manual_capture", "euro-area DMO mandate announcements (press releases per agency)"),
    "opec_dates": ("manual_capture", "OPEC and OPEC+ meeting announcements (irregular, press releases)"),
    "ecb_purchase_dates": ("manual_capture", "Eurosystem APP/PSPP and PEPP periods: a few dated ECB decisions "
                                             "(a short reviewed table)"),
    "gold_festival_dates": ("manual_capture", "Akshaya Tritiya, Dhanteras and Lunar New Year: a published lunisolar "
                                              "table (one-time list for 2000-2019)"),
}


def calendar_name(cal: str) -> dict:
    """The typed answer for one ``record:<name>`` calendar (or ``holiday_eve``)."""
    name = cal.removeprefix("record:")
    if name in RULE_CALENDARS:
        return {"calendar": cal, "kind": "event", "name": f"event:{SOURCE}:{name}",
                "detail": "rule calendar (ops.record_calendars.events), known from the rule's publication"}
    if name in TYPED:
        kind, why = TYPED[name]
        if kind == "panel":
            return {"calendar": cal, "kind": "panel", "view": "rows_to_notice",
                    "feature": {"name": "rows_to_notice"}, "also": {"name": "rows_since_notice"}, "detail": why}
        if kind == "event":
            return {"calendar": cal, "kind": "event", "name": "event:us_release_calendar:fomc", "detail": why}
        return {"calendar": cal, "kind": "unserved", "reason": kind, "detail": why}
    return {"calendar": cal, "kind": "unserved", "reason": "needs_definition", "detail": f"unknown calendar {name}"}
