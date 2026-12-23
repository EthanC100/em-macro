"""Chat 04's confirm of chat 03's 933bb735 / c7730a86 (BIS EER weights for h10_logfx:partners, the ECB purchase
calendar, serving_events). Findings in docs/manhattan/CONFIRM_03_933B.md.

H1 is a strict xfail: when it is resolved the test passes and the strict mark fails the run, so the fix must remove
the mark. The module skips where the code is absent (this branch)."""
from __future__ import annotations

from datetime import date

import pytest

V = pytest.importorskip("manhattan.ops.vintages")
if not hasattr(V, "bis_eer_rows"):
    pytest.skip("chat 03's BIS EER weights are not on this branch", allow_module_level=True)
from manhattan.ops import calendar_adapters as CA  # noqa: E402
from manhattan.ops import source_catalogue as S  # noqa: E402


def _sheet(title, rows):
    head = [None] * 5 + [["In the EER for:", None, *[c for c, _ in rows[0][1]]]]
    return {title: head + [[k, k, *[v for _, v in ws]] for k, ws in rows]}


def test_renormalised_weights_sum_to_one_and_are_released_on_their_vintage():
    codes = V.EER_PARTNERS
    row = [(c, 1.0 + i) for i, c in enumerate(codes)] + [("CN", 50.0)]
    rows = [(k, [(c, None if c == k else v) for c, v in row]) for k in ("US", "JP")]
    out = V.bis_eer_rows(_sheet("2008_2010", rows))
    for k in ("US", "JP"):
        assert abs(sum(v for s, p, v, r in out if s.startswith(f"eer_weight:{k}:")) - 1.0) < 1e-12
    assert {r for s, p, v, r in out} == {V.BIS_EER_PUBLISHED["2008_2010"]}
    assert {p for s, p, v, r in out} == {date(2008, 1, 1)}


def test_every_derived_event_source_has_a_producer():
    assert set(V.DERIVED_EVENT_PRODUCERS) == set(S.DERIVED_EVENT_SOURCES)


def test_ecb_purchase_months_are_known_from_the_first_covering_decision():
    ev = {e[1]: e for e in CA.ecb_purchase_events()}
    assert ev["ecb-pspp-2015-03"][2:4] == (date(2015, 3, 9), date(2015, 1, 22))
    assert ev["ecb-pspp-2016-10"][3] == date(2015, 12, 3)
    assert not any(k.startswith("ecb-pspp-2019-0") or k == "ecb-pspp-2019-10" for k in ev)    # no net purchases
    assert ev["ecb-pspp-2019-11"][3] == date(2019, 9, 12) and ev["ecb-pspp-2019-12"][3] == date(2019, 11, 29)
    assert all(e[3] < e[2] for e in ev.values())


@pytest.mark.xfail(strict=True, reason="H1: weights renormalised over 02's 14 ref currencies + US, while 02's "
                                       "columns.py says the H.10 set and the US: China (23-32% of the BIS weight of "
                                       "the US, JP, KR, AU in 2017-19) is dropped")
def test_h1_the_partner_set_is_the_h10_set_02_defines():
    """chat 02's columns.partners: 'over the partners in the H.10 set and the US'. The H.10 release includes the
    Chinese yuan (and HKD, TWD, SGD, MYR, THB, DKK, ...). Either the set includes them, or 02 restates the definition
    as its refs' currencies (then this test is replaced by one on 02's wording)."""
    assert "CN" in V.EER_PARTNERS
