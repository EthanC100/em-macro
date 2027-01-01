"""Q055: the date-window mark fetchers (SARB, Bundesbank, Riksbank, US Treasury) build their request window from the
run's injected ``today``, not the wall clock, so fetch_instrument(..., today=D) asks for the window around D.

Every get() is stubbed (no network); nothing reads or writes data/ledger.
"""
import json
from datetime import date, timedelta

import ledger.marks as M

D = date(2026, 1, 15)


def _row(source, ident):
    return {"instrument": f"Q055 {source}", "source": source, "source_id": ident, "frequency": "daily", "unit": "%"}


def _stub(body: bytes):
    urls = []

    def get(url, **kw):
        urls.append(url)
        return body
    return get, urls


SARB_BODY = json.dumps([{"Period": "2026-01-14T00:00:00", "Value": 7.5}]).encode()
BB_BODY = b"2026-01-14,2.60\n"
RB_BODY = json.dumps([{"date": "2026-01-14", "value": 2.1}]).encode()
UST_BODY = b"Date,10 Yr\n01/14/2026,4.18\n"


def test_q055_fetchers_use_injected_today():
    cases = [
        ("sarb", "KBP1005M", SARB_BODY, ["/KBP1005M/2025-11-16/2026-01-16"]),
        ("bundesbank", "BBSIS.D.X", BB_BODY, ["startPeriod=2025-12-01"]),
        ("riksbank", "FRGVB10Y", RB_BODY, ["/FRGVB10Y/2025-12-25/2026-01-16"]),
        ("ustreasury", "10 Yr", UST_BODY, ["field_tdr_date_value=2025&", "field_tdr_date_value=2026&"]),
    ]
    for source, ident, body, want in cases:
        get, urls = _stub(body)
        out = M.fetch_instrument(_row(source, ident), {}, {}, D, get=get)
        assert out["value"] not in ("", None), (source, out.get("note"))
        assert out["date"] == "2026-01-14", (source, out)
        assert len(urls) == len(want), (source, urls)
        for frag, url in zip(want, urls):
            assert frag in url, (source, frag, url)


def test_q055_direct_calls_without_today_keep_the_wall_clock_window():
    t = date.today()
    get, urls = _stub(SARB_BODY)
    M.fetch_sarb("KBP1005M", get=get)
    assert urls[-1].endswith(f"/KBP1005M/{(t - timedelta(days=60)).isoformat()}/{(t + timedelta(days=1)).isoformat()}")

    get, urls = _stub(BB_BODY)
    M.fetch_bundesbank("BBSIS.D.X", get=get)
    assert urls[-1].endswith(f"startPeriod={(t - timedelta(days=45)).isoformat()}")

    get, urls = _stub(RB_BODY)
    M.fetch_riksbank("FRGVB10Y", get=get)
    assert urls[-1].endswith(f"/FRGVB10Y/{(t - timedelta(days=21)).isoformat()}/{(t + timedelta(days=1)).isoformat()}")

    get, urls = _stub(UST_BODY)
    M.fetch_ustreasury("10 Yr", get=get)
    years = sorted({t.year, (t - timedelta(days=45)).year})
    assert [u.split("field_tdr_date_value=")[1].split("&")[0] for u in urls] == [str(y) for y in years]


def test_q055_today_goes_only_to_date_window_fetchers(monkeypatch):
    """A FETCHERS entry without a ``today`` keyword (as the Q006 test monkeypatches) still works."""
    seen = []
    monkeypatch.setitem(M.FETCHERS, "nbp", lambda code, get=None: (seen.append(code), (date(2026, 1, 14), 4.0, "u"))[1])
    out = M.fetch_instrument(_row("nbp", "eur"), {}, {}, D, get=lambda u, **k: b"")
    assert seen == ["eur"]
    assert out["value"] == "4" and out["date"] == "2026-01-14", out
