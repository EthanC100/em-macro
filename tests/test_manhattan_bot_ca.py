"""Master's L1 (23 December 2026): Thailand's current account as first released, from the Bank of Thailand's monthly
report tables, served as vintages from 2006 under the revised guard. Synthetic pdftotext layouts (checked against the
55 archived quarter-end tables, 2006-2019, on 23 December 2026); nothing is fetched."""
from __future__ import annotations

from datetime import date

import pytest

from manhattan.ops import bot_ca as B
from manhattan.ops import source_catalogue as SC
from manhattan.ops import vintages as V


def _table(ca, ex=(21034, 21864, 20397, 20500, 19575, 19095), im=(19341, 18281, 17711, 18410, 17606, 17206)):
    f = lambda xs: "   ".join(f"{x:,}" for x in xs)                     # noqa: E731
    tb = [a - b for a, b in zip(ex, im)]
    return "\n".join([
        "  ภาคเศรษฐกิจจริง  (garbled before 2010)",
        "  Industrial production index    102.1   102.0    99.1    99.1    97.6   100.1",
        f"  exports 8/        {f(ex)}",
        "   (D%)             3.8   (2.1)   (1.5)   (5.0)   (7.7)   (1.7)",
        f"  imports 8/        {f(im)}",
        "   (D%)             0.9  (15.5)   (4.5)   (9.2)  (13.9)    1.8",
        f"  trade balance     {f(tb)}",
        f"  current account   {f(ca)}",
        "  capital account       0       0      29       0       0       0"])


def test_the_current_account_is_the_row_after_a_balanced_trade_block():
    m = B.table_months(_table((1640, 4046, 3553, 2905, 3375, 4109)), date(2019, 12, 1))
    assert m[date(2019, 7, 1)] == 1640 and m[date(2019, 12, 1)] == 4109 and len(m) == 6
    bad = _table((1, 2, 3, 4, 5, 6)).replace("19,341", "19,000")          # exports - imports != trade balance
    with pytest.raises(V.VintageError, match="trade balance"):
        B.table_months(bad, date(2019, 12, 1))


def test_quarters_are_summed_in_dollars_and_released_on_the_release_day():
    m = B.table_months(_table((1640, 4046, 3553, 2905, 3375, 4109)), date(2019, 12, 1))
    rows = B.quarter_rows(m, date(2020, 1, 31))
    assert rows == [("ca_usd:TH", date(2019, 7, 1), 9239e6, date(2020, 1, 31)),
                    ("ca_usd:TH", date(2019, 10, 1), 10389e6, date(2020, 1, 31))]


def test_the_guard_flags_large_steps_and_fails_closed_against_the_current_series():
    a = {date(2019, 4, 1): 1000.0, date(2019, 5, 1): 1000.0, date(2019, 6, 1): 1000.0}
    b = {**a, date(2019, 6, 1): 2500.0}                                     # a 1,500m step: flagged, not refused
    cur = {date(2019, 4, 1): 4500e6}
    flags = B.guard({date(2019, 6, 1): a, date(2019, 9, 1): b}, cur)
    assert flags == [(date(2019, 6, 1), date(2019, 6, 1), date(2019, 9, 1), 1500.0)]
    with pytest.raises(V.VintageError, match=r"\(c\)"):
        B.guard({date(2019, 6, 1): a}, {date(2019, 4, 1): 3000e6 + 3 * 1100e6})    # 1,100m a month off
    with pytest.raises(V.VintageError, match="no quarter"):
        B.guard({date(2019, 6, 1): a}, {})


def test_the_driver_skips_a_release_without_a_table_and_writes_versioned_vintages():
    rows = [{"reference_month": date(2019, 9, 1), "release": date(2019, 10, 31), "table_url": "u9", "has_table": True},
            {"reference_month": date(2019, 12, 1), "release": date(2020, 1, 31), "table_url": "u12", "has_table": True},
            {"reference_month": date(2020, 3, 1), "release": date(2020, 4, 30), "table_url": "x", "has_table": False}]
    texts = {"u9": _table((1384, -376, 3923, 1606, 3990, 3531)),                        # April to September
             "u12": _table((1640, 4046, 3553, 2905, 3375, 4109))}                       # July to December
    logged = []
    raw, flags = B.capture_file(lambda u: u.encode(), {date(2019, 10, 1): 11570e6}, rows,
                                text=lambda b: texts[b.decode()], log=logged.append)
    assert logged == ["bot_ca: skipped 2020-03: no table"] and flags == []
    got = V.parse_vintage(V.SOURCES["bot_ca"], raw)
    q3 = sorted(r for r in got if r[1] == date(2019, 7, 1))
    assert [(r[2], r[3]) for r in q3] == [(9127e6, date(2019, 10, 31)), (9239e6, date(2020, 1, 31))]   # a revision


def test_release_dates_are_never_before_the_following_months_last_weekday():
    rel = {r["reference_month"]: r for r in B.releases()}
    assert len(rel) == 56 and not rel[date(2006, 3, 1)]["has_table"]
    assert rel[date(2006, 6, 1)]["release"] == date(2006, 7, 31)          # printed 24 July: not trusted
    assert rel[date(2011, 9, 1)]["release"] == date(2011, 11, 4)          # printed four days late: kept
    assert all(r["release"] > r["reference_month"] for r in rel.values())


def test_current_account_th_is_served_from_bot_vintages_with_the_denominator_flagged():
    a = SC.panel_name("current_account:TH")
    assert a["kind"] == "derived" and a["vintage"] == "latest-only denominator: low-revision (GDP)"
    src = V.SOURCES["bot_ca"]
    assert src.revisions == "versioned" and src.licence == "public" and src.series_map == (("ca_usd:TH", "ca_usd:TH"),)
    assert "current_account:TH" not in SC.NO_PIT_SOURCE


def test_the_forward_builder_takes_the_newest_published_quarter_end_release():
    from datetime import timedelta
    seen = []

    def fetch(url):
        seen.append(url)
        return url.encode()

    def text(b):
        u = b.decode()
        if u.endswith("table_m.pdf"):
            return _table((1640, 4046, 3553, 2905, 3375, 4109))                 # July to December 2019
        return "รายงาน ... 31 มกราคม 2563 ..."                                    # printed 31 January 2020
    rows = B.forward_rows(fetch, date(2020, 2, 10), text=text)
    assert seen[0].endswith("macro-2562-12-table_m.pdf") and seen[1].endswith("macro-2562-12-press.pdf")
    assert [(r[1], r[3]) for r in rows] == [(date(2019, 7, 1), date(2020, 1, 31)), (date(2019, 10, 1), date(2020, 1, 31))]
    seen.clear()
    B.forward_rows(fetch, date(2020, 1, 20), text=lambda b: _table((1, 2, 3, 4, 5, 6)) if b.decode().endswith(
        "table_m.pdf") else "")                                                  # December's not out: September's
    assert seen[0].endswith("macro-2562-09-table_m.pdf")
    assert B.printed_release_date("31 มกราคม 2563 และ 1 มกราคม 2562", date(2019, 12, 1)) == date(2020, 1, 31)
    assert timedelta
