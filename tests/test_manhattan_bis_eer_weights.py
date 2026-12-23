"""Master's blocker item (B): h10_logfx:partners from the BIS broad EER weighting matrices (free), each vintage known
only from its publication date, the first published set used before it (flagged). Synthetic matrices in the BIS
layout (checked against bis.org/statistics/eer/weightsb.xlsx on 22 December 2026)."""
from __future__ import annotations

from datetime import date

import pytest

from manhattan.ops import source_catalogue as SC
from manhattan.ops import vintages as V


def _sheet(title, weights):
    """weights: {k: {j: per cent}}; a header in the BIS layout, then one row per economy."""
    codes = ["DE", *V.EER_PARTNERS]                                     # DE: a euro member, not in the set
    rows = [("BIS effective exchange rates",), (f"Weighting matrix for broad indices (based on {title} trade)",),
            ("in per cent",), (None,), (None, None, "Weight on:"), ("In the EER for:", None, *codes)]
    for k in codes:
        rows.append((k, k, *[weights.get(k, {}).get(j) for j in codes]))
    return rows


W = {"JP": {"US": 30.0, "XM": 20.0, "DE": 10.0, "KR": 10.0}, "US": {"JP": 25.0, "XM": 25.0, "CA": 50.0}}


def test_weights_are_renormalised_over_the_set_and_released_on_publication():
    rows = V.bis_eer_rows({"1999_2001": _sheet("1999-2001", W), "2005_2007": _sheet("2005-07", W),
                           "2011_2013": _sheet("2011-13", W), "2020_2022": _sheet("2020-22", W)})
    jp = {(n, p): (v, r) for n, p, v, r in rows if n.startswith("eer_weight:JP:")}
    v, rel = jp[("eer_weight:JP:US", date(2011, 1, 1))]
    assert v == pytest.approx(0.5) and rel == date(2015, 11, 20)        # 30 / (30 + 20 + 10); DE is not a partner
    assert jp[("eer_weight:JP:XM", date(1999, 1, 1))][1] == date(2006, 3, 31)
    assert jp[("eer_weight:JP:XM", date(2005, 1, 1))][1] == date(2011, 12, 17)   # undated: with the next dated one
    assert not [n for n, p, *_ in rows if p.year == 2020]               # after the last dated vintage: not used
    first = [(n, p, r) for n, p, v, r in rows if n.startswith("eer_weight_first:")]
    assert first and all(p == r == date(1990, 1, 1) for _, p, r in first)   # the flagged pre-publication series


def test_a_matrix_without_the_header_is_refused():
    with pytest.raises(V.VintageError, match="In the EER for"):
        V.bis_eer_rows({"1999_2001": [("BIS",), ("nothing",)]})


def test_partners_refs_are_the_panel_view_with_their_declared_weights():
    a = SC.panel_name("h10_logfx:partners:FX_USDJPY")
    assert a["kind"] == "panel" and a["view"] == "partners" and a["root"] == "FX_USDJPY"
    assert "eer_weight:JP:US" in a["declared"] and "eer_weight:JP:JP" not in a["declared"]
    assert a["partners"]["XM"] == "EUR" and "2006-03-31" in a["pre_publication"]
    assert SC.panel_name("h10_logfx:partners:EUR")["declared"][0].startswith("eer_weight:XM:")
    assert V.BIS_EER_PUBLISHED["2017_2019"] == date(2023, 1, 26)


def test_h1_the_partners_set_is_every_h10_area_the_bis_matrix_holds():
    """Chat 04's H1 (master): leaving China out inflated the other weights; the set is the full H.10 set present in
    the BIS matrix (Sri Lanka and Venezuela are not), plus the US, the euro area as XM."""
    assert len(V.EER_PARTNERS) == 22 and {"CN", "HK", "TW", "SG", "MY", "TH", "DK", "XM", "US"} <= set(V.EER_PARTNERS)
    assert not {"LK", "VE", "DE", "FR"} & set(V.EER_PARTNERS)
    w = {"MX": {"US": 54.6, "CN": 16.3, "XM": 10.0, "DE": 5.0}}
    rows = V.bis_eer_rows({"2011_2013": _sheet("2011-13", w)})
    mx = {n.split(":")[2]: v for n, p, v, r in rows if n.startswith("eer_weight:MX:")}
    assert mx["CN"] == pytest.approx(16.3 / 80.9) and mx["US"] == pytest.approx(54.6 / 80.9)
    a = SC.panel_name("h10_logfx:partners:FX_USDMXN")
    assert len(a["declared"]) == 21 and a["partners_without_panel_root"] == ["DKK", "HKD"]
    assert a["partner_roots"]["CNY"] == "FX_USDCNY"
