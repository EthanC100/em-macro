"""First-seen capture of release-dated series and event calendars (manhattan/ops/vintages.py).

Synthetic agency-layout fixtures only (no fetch, no real value): release calendars announced in advance, weekly
reports released on their calendar day, first-seen-only revisions, real-time vintages, events rescheduled or learned
late, and every refusal (a release before its period, a missing release date, a tampered or reconfigured capture).
"""
from __future__ import annotations

import subprocess
from dataclasses import replace
from datetime import date, datetime, time, timedelta, timezone

import pytest

from manhattan import roles
from manhattan.engine.pit import Reader
from manhattan.ops import store as ST
from manhattan.ops import vintages as V

UTC = timezone.utc
FENCE = roles.Fence(date(2019, 12, 31), {}, False)


@pytest.fixture
def ledger(tmp_path):
    remote = tmp_path / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remote)], check=True)
    return ST.Store(workdir=tmp_path / "w", remote=str(remote), run_id="t", commit="c" * 40).open()


def _put(ledger, intent_files, label="capture"):
    it, files = intent_files
    ledger.write([it], label, files)


def _at(y, m, d, hh=23, mm=0):
    return datetime(y, m, d, hh, mm, tzinfo=UTC)


TUESDAYS = [date(2019, 3, 5) + timedelta(weeks=k) for k in range(6)]


def _cftc_calendar(announced=date(2018, 12, 14)):
    return V.synthetic_events([("release", f"cot-{p}", p + timedelta(days=3), announced, {"period": p.isoformat()})
                               for p in TUESDAYS])


def _view(vs, name, start=date(2019, 1, 1), end=date(2019, 12, 31)):
    return Reader(vs.pit_store(), caller="session", domain="macro", fence=FENCE).window(start, end)


def test_weekly_reports_become_available_on_their_release_day(ledger):
    cal_src, src = V.EVENT_SOURCES["cftc_release"], V.SOURCES["cftc_tff"]
    _put(ledger, V.capture_event_intent(cal_src, _cftc_calendar(), _at(2019, 1, 2)))     # calendar seen first
    # each Friday's report captured after the 15:30 ET release and before the 17:00 ET close
    for k, p in enumerate(TUESDAYS):
        fri = p + timedelta(days=3)
        _put(ledger, V.capture_vintage_intent(src, V.synthetic_cot(TUESDAYS[: k + 1]), _at(fri.year, fri.month,
                                                                                            fri.day, 20, 45)))
    ev = V.event_table(ledger, V.EVENT_SOURCES)
    vs = V.vintages(ledger, {"cftc_tff": src}, ev)
    assert vs.captures == 6 and not vs.late and not vs.backfill and vs.revisions == 0
    k = ("cot_tff:EUR", TUESDAYS[2])
    (avail, value, recon), = vs.versions[k]
    assert avail == TUESDAYS[2] + timedelta(days=3) and recon is False         # Friday, never the Tuesday
    w = _view(vs, k[0])
    p, _ = w.as_of(k[0], TUESDAYS[2] + timedelta(days=2))
    assert TUESDAYS[2] not in [x.astype(object) for x in p]                    # not known on Thursday


def test_history_captured_later_is_backfill_and_reconstructed(ledger):
    _put(ledger, V.capture_event_intent(V.EVENT_SOURCES["cftc_release"], _cftc_calendar(), _at(2019, 9, 2)))
    _put(ledger, V.capture_vintage_intent(V.SOURCES["cftc_tff"], V.synthetic_cot(TUESDAYS), _at(2019, 9, 2)))
    ev = V.event_table(ledger, V.EVENT_SOURCES)
    assert ev.reconstructed("cftc_release", "release", f"cot-{TUESDAYS[0]}")    # announced before monitoring
    vs = V.vintages(ledger, {"cftc_tff": V.SOURCES["cftc_tff"]}, ev)
    assert vs.backfill and all(v[0][2] for v in vs.versions.values())
    k = ("cot_tff:TY", TUESDAYS[0])
    assert vs.versions[k][0][0] == TUESDAYS[0] + timedelta(days=3)             # its release day, flagged
    with pytest.raises(Exception):
        _view(vs, k[0]).require_historical_evidence()


def test_a_report_seen_late_is_late_and_never_backdated(ledger):
    _put(ledger, V.capture_event_intent(V.EVENT_SOURCES["cftc_release"], _cftc_calendar(), _at(2019, 1, 2)))
    _put(ledger, V.capture_vintage_intent(V.SOURCES["cftc_tff"], V.synthetic_cot(TUESDAYS[:1]), _at(2019, 3, 8)))
    _put(ledger, V.capture_vintage_intent(V.SOURCES["cftc_tff"], V.synthetic_cot(TUESDAYS), _at(2019, 5, 1)))
    vs = V.vintages(ledger, {"cftc_tff": V.SOURCES["cftc_tff"]}, V.event_table(ledger, V.EVENT_SOURCES))
    k = ("cot_tff:EUR", TUESDAYS[3])
    assert k in vs.late and vs.versions[k][0][0] == date(2019, 5, 2)          # seen 1 May after the close


def test_first_seen_only_revisions_are_counted_not_applied(ledger):
    cal = V.synthetic_events([("release", f"s-{p}", p + timedelta(days=6), date(2019, 1, 2), {"period": p.isoformat()})
                              for p in [date(2019, 3, 1), date(2019, 3, 8)]])
    _put(ledger, V.capture_event_intent(V.EVENT_SOURCES["eia_storage_release"], cal, _at(2019, 1, 3)))
    src = V.SOURCES["eia_storage"]
    weeks = [date(2019, 3, 1), date(2019, 3, 8)]
    _put(ledger, V.capture_vintage_intent(src, V.synthetic_weekly(weeks), _at(2019, 3, 14, 20)))
    _put(ledger, V.capture_vintage_intent(src, V.synthetic_weekly(weeks, revise={("lower48_bcf", weeks[0]): 1.5}),
                                          _at(2019, 3, 21, 20)))
    vs = V.vintages(ledger, {"eia_storage": src}, V.event_table(ledger, V.EVENT_SOURCES))
    assert vs.revisions == 1 and len(vs.versions[("lower48_bcf", weeks[0])]) == 1
    assert vs.versions[("lower48_bcf", weeks[0])][0][1] != 1.5


def test_real_time_vintages_are_revisions_available_from_their_own_release(ledger):
    src = V.SOURCES["alfred_cpi"]
    p = date(2019, 1, 1)
    raw = V.synthetic_realtime({(p, date(2019, 2, 13)): 252.0, (p, date(2019, 3, 12)): 252.5})
    _put(ledger, V.capture_vintage_intent(src, raw, _at(2019, 1, 5)))
    vs = V.vintages(ledger, {"alfred_cpi": src})
    (d1, v1, _), (d2, v2, _) = vs.versions[("us_cpi", p)]
    assert (d1, v1, d2, v2) == (date(2019, 2, 13), 252.0, date(2019, 3, 12), 252.5)
    w = _view(vs, "us_cpi")
    assert w.as_of("us_cpi", date(2019, 3, 1))[1].tolist() == [252.0]          # the revision is not yet known
    assert w.as_of("us_cpi", date(2019, 3, 12))[1].tolist() == [252.5]
    assert w.as_of("us_cpi", date(2019, 2, 12))[1].tolist() == []              # not released yet


def test_events_are_known_only_from_announcement_or_sight(ledger):
    src = V.EVENT_SOURCES["commodity_calendar"]
    first = V.synthetic_events([("wasde", "w-2019-05", date(2019, 5, 10), date(2018, 12, 1), {}),
                                ("opec_meeting", "o-1", date(2019, 6, 1), None, {}),
                                ("opec_meeting", "o-0", date(2019, 1, 15), None, {})])
    _put(ledger, V.capture_event_intent(src, first, _at(2019, 2, 1)))
    moved = V.synthetic_events([("wasde", "w-2019-05", date(2019, 5, 10), date(2018, 12, 1), {}),
                                ("opec_meeting", "o-1", date(2019, 7, 1), None, {}),
                                ("opec_meeting", "o-0", date(2019, 1, 15), None, {})])
    _put(ledger, V.capture_event_intent(src, moved, _at(2019, 4, 1)))
    ev = V.event_table(ledger, {src.id: src})
    assert ev.known_day(src.id, "wasde", "w-2019-05") == date(2018, 12, 3)     # announced before monitoring
    assert ev.reconstructed(src.id, "wasde", "w-2019-05")
    assert [e.event_date for e in ev.as_of(date(2019, 3, 1), "opec_meeting") if e.event_id == "o-1"] == \
        [date(2019, 6, 1)]
    assert [e.event_date for e in ev.as_of(date(2019, 4, 2), "opec_meeting") if e.event_id == "o-1"] == \
        [date(2019, 7, 1)]                                                     # the reschedule, from when seen
    assert ev.as_of(date(2019, 1, 31), "opec_meeting") == []                   # nothing known before the capture
    assert ev.reconstructed(src.id, "opec_meeting", "o-0")                     # learned after it happened


def test_refusals(ledger):
    src = V.SOURCES["alfred_cpi"]
    with pytest.raises(V.VintageError, match="before its period"):
        V.capture_vintage_intent(src, V.synthetic_realtime({(date(2019, 3, 1), date(2019, 2, 1)): 1.0}),
                                 _at(2019, 4, 1))
    with pytest.raises(V.VintageError, match="time zone"):
        V.capture_vintage_intent(src, V.synthetic_realtime({}), datetime(2019, 4, 1))
    _put(ledger, V.capture_vintage_intent(V.SOURCES["cftc_tff"], V.synthetic_cot(TUESDAYS[:1]), _at(2019, 3, 8)))
    with pytest.raises(V.VintageError, match="release dates come from"):
        V.vintages(ledger, {"cftc_tff": V.SOURCES["cftc_tff"]})
    # a week the release calendar does not hold: the declared fallback, 7 days after the Tuesday at 18:00 New York,
    # so first usable at the next session's decision (master, 22 December 2026)
    vs = V.vintages(ledger, {"cftc_tff": V.SOURCES["cftc_tff"]}, V.EventTable())
    (avail, _, _), = vs.versions[("cot_tff:EUR", TUESDAYS[0])]
    assert avail > TUESDAYS[0] + timedelta(days=7)
    eia = V.SOURCES["eia_storage"]                                     # a calendar source with no fallback lag
    _put(ledger, V.capture_vintage_intent(eia, V.synthetic_weekly([date(2019, 3, 1)]), _at(2019, 3, 8)))
    with pytest.raises(V.VintageError, match="no release date"):
        V.vintages(ledger, {"eia_storage": eia}, V.EventTable())
    changed = replace(V.SOURCES["cftc_tff"], grace_days=3)
    with pytest.raises(ST.StoreError, match="definition"):
        V.vintages(ledger, {"cftc_tff": changed}, V.EventTable())
    rec = ledger.of_type("capture_vintage")[0]
    ledger.raw_path(rec["payload"]["sha256"]).write_bytes(b"tampered")
    with pytest.raises(ST.StoreError, match="raw capture"):
        V.vintages(ledger, {"cftc_tff": V.SOURCES["cftc_tff"]}, V.EventTable())
    with pytest.raises(V.VintageError, match="not declared"):
        V.capture_event_intent(V.EVENT_SOURCES["auctions"], V.synthetic_events([("wasde", "x", date(2019, 1, 1),
                                                                                 None, {})]), _at(2019, 1, 1))
    with pytest.raises(V.VintageError, match="release calendar"):
        V.ReleaseSource("x", "a", "cftc_cot", "weekly", "observation_date", "us_fed_fx", "UTC", time(0), 1)


def test_declared_sources_are_public_and_release_dated():
    for s in V.SOURCES.values():
        assert s.publication_contract()["availability"]["kind"] == "release_dates" and s.licence == "public"
    for s in V.SOURCES.values():
        if s.release_calendar:
            assert s.release_calendar in V.EVENT_SOURCES


# -- the source catalogue and the added layouts --------------------------------------------------------------------

def test_catalogue_covers_every_declared_key_and_names_real_sources():
    from manhattan.ops import source_catalogue as SC
    assert len(SC.FAMILY_COUNTS) == 151 and set(SC.CATALOGUE) == set(SC.FAMILY_COUNTS)   # 151: ust_refunding_sizes (Z3)
    declared = set(V.SOURCES) | set(V.EVENT_SOURCES)
    for k, (status, src) in SC.CATALOGUE.items():
        assert status in ("capture", "panel", "derived_public", "derived_runner", "rule_calendar", "manual_capture",
                          "licensed_deferred"), k
        if status == "capture":
            named = {w for w in src.replace("+", " ").replace("-", " ").replace("(", " ").split() if w in declared}
            assert named, (k, src)
    assert SC.summary()["capture"]["family_references"] >= 40
    for s in V.SOURCES.values():
        if s.families:
            assert set(s.families) <= set(SC.FAMILY_COUNTS), s.id


def test_added_layouts_parse_their_synthetic_files():
    import manhattan.ops.source_catalogue  # noqa: F401  (registers the sources)
    nass = b"short_desc,year,week_ending,Value,load_time\nCORN - CONDITION GE,2019,2019-06-02,59,2019-06-03 16:00\n"
    rows = V.parse_vintage(V.SOURCES["nass_crop_progress"], nass)
    assert rows == [("CORN - CONDITION GE", date(2019, 6, 2), 59.0, date(2019, 6, 3))]
    sdmx = b"KEY,TIME_PERIOD,OBS_VALUE\nD.I.ZAR.ZI.EUR.S1311.B.A604.R10XX.R.A.A._Z._Z.A,2019-06-03,-0.21\nD.I.ZAR.ZI.EUR.S1311.B.A604.R10XX.R.A.A._Z._Z.A,2019-06-04,\nOTHER,2019-06-03,1\n"
    assert V.parse_vintage(V.SOURCES["buba_10y"], sdmx) == [("de_10y", date(2019, 6, 3), -0.21, None)]   # mapped
    snb = '"CubeId";"snbgwdchfsgw"\n\n"Date";"D0";"Value"\n"2019-06-03";"GI";"1"\n"2019-06-03";"TG";"480000"\n'.encode()
    assert V.parse_vintage(V.SOURCES["snb_sight"], snb) == [("snb_sight_deposits", date(2019, 6, 3), 480000.0, None)]
    gpr = b"date,GPRD,GPRD_THREAT\n2019-06-03,95.1,88\n"
    assert V.parse_vintage(V.SOURCES["gpr_daily"], gpr) == [("gpr_index", date(2019, 6, 3), 95.1, None)]   # mapped
    with pytest.raises(V.VintageError):
        V.parse_vintage(V.SOURCES["buba_10y"], b"date,value\n2019-01-01,1\n")


def test_a_declared_release_lag_dates_rows_without_a_release(ledger):
    import manhattan.ops.source_catalogue  # noqa: F401
    src = V.SOURCES["buba_10y"]
    raw = b"KEY,TIME_PERIOD,OBS_VALUE\nD.I.ZAR.ZI.EUR.S1311.B.A604.R10XX.R.A.A._Z._Z.A,2019-06-03,-0.21\nD.I.ZAR.ZI.EUR.S1311.B.A604.R10XX.R.A.A._Z._Z.A,2019-06-04,-0.22\n"
    _put(ledger, V.capture_vintage_intent(src, raw, _at(2019, 6, 4, 23)))
    vs = V.vintages(ledger, {src.id: src})
    assert vs.versions[("de_10y", date(2019, 6, 3))][0][0] == date(2019, 6, 5)     # lag 1 day, 18:00 ET: next session
    assert vs.versions[("de_10y", date(2019, 6, 4))][0][0] == date(2019, 6, 6)


def test_h15_series_are_real_time_vintages(ledger):
    import manhattan.ops.source_catalogue  # noqa: F401
    src = V.SOURCES["fred_dgs10"]
    raw = V.synthetic_realtime({(date(2019, 6, 3), date(2019, 6, 4)): 2.07, (date(2019, 6, 4), date(2019, 6, 5)): 2.12})
    _put(ledger, V.capture_vintage_intent(src, raw, _at(2019, 6, 6)))
    vs = V.vintages(ledger, {src.id: src})
    assert vs.versions[("ust_10y", date(2019, 6, 3))][0][0] == date(2019, 6, 5)  # published the 4th, 18:00 ET


def test_unscheduled_moves_are_computed_from_the_meeting_calendar(ledger):
    import manhattan.ops.source_catalogue  # noqa: F401
    src = V.EVENT_SOURCES["cb_decisions"]
    raw = V.synthetic_events([
        ("meeting", "fed-2019-07", date(2019, 7, 31), date(2018, 12, 1), {"bank": "Fed"}),
        ("meeting", "fed-2019-09", date(2019, 9, 18), date(2018, 12, 1), {"bank": "Fed"}),
        ("policy_rate", "fed-d1", date(2019, 7, 31), date(2019, 7, 31), {"bank": "Fed", "change_bp": -25}),
        ("policy_rate", "fed-d2", date(2019, 8, 14), date(2019, 8, 14), {"bank": "Fed", "change_bp": -50}),
        ("policy_rate", "ecb-d1", date(2019, 9, 12), date(2019, 9, 12), {"bank": "ECB", "change_bp": -10})])
    _put(ledger, V.capture_event_intent(src, raw, _at(2019, 1, 2)))
    flags = V.unscheduled_moves(V.event_table(ledger, {src.id: src}))
    assert {(b, d) for b, d, *_ in flags} == {("fed", date(2019, 8, 14)), ("ecb", date(2019, 9, 12))}   # lower case (Z2)


def test_public_from_drops_vintages_released_before_a_source_went_public(ledger):
    """A nowcast's pre-launch archive (model backcasts) is never as-published data: dropped and counted."""
    src = replace(V.SOURCES["alfred_cpi"], id="alfred_cpi_pub", public_from=date(2019, 3, 1))
    p = date(2019, 1, 1)
    raw = V.synthetic_realtime({(p, date(2019, 2, 13)): 252.0, (p, date(2019, 3, 12)): 252.5})
    _put(ledger, V.capture_vintage_intent(src, raw, _at(2019, 1, 5)))
    vs = V.vintages(ledger, {src.id: src})
    assert vs.not_public == 1 and [v for _, v, _ in vs.versions[("us_cpi", p)]] == [252.5]
    assert V.SOURCES["alfred_cpi"].public_from is None


def test_sahm_realtime_uses_each_vintage_as_published():
    from datetime import date as D
    months = [D(2018, m, 1) for m in range(1, 13)] + [D(2019, m, 1) for m in range(1, 7)]
    first = {p: 4.0 for p in months[:-1]}
    first[months[-2]] = 4.6                                   # as published in the vintage of 2019-06-07
    rows = [(p, v, D(2019, 6, 7)) for p, v in first.items()]
    rows += [(months[-2], 4.0, D(2019, 7, 5)), (months[-1], 4.3, D(2019, 7, 5))]   # later: May revised down
    snaps = V.vintage_snapshots(rows)
    assert [d for d, _ in snaps] == [D(2019, 6, 7), D(2019, 7, 5)]
    assert snaps[0][1][months[-2]] == 4.6 and snaps[1][1][months[-2]] == 4.0
    out = V.sahm_realtime(snaps)
    assert out[0] == (D(2019, 6, 7), months[-2], 0.2)                    # (4 + 4 + 4.6) / 3 - 4: what was seen
    assert out[1] == (D(2019, 7, 5), months[-1], 0.1)                    # the revision only enters later


def test_e1_rule_dated_events_absent_from_the_first_capture_are_known_when_first_held(ledger):
    """Chat 04's E1: P1's rule for events. A rule-dated announcement (OPEC one weekday before) absent from the first
    capture is known at the first capture holding it; one in the first capture keeps its rule date (backfill); a
    published announcement keeps today's treatment."""
    src = V.EVENT_SOURCES["cb_decisions"]

    def ev(eid, d, ann, rule=None):
        attrs = {"bank": "fed", "country": "US"} | ({"rule": rule} if rule else {})
        return ("meeting", eid, d, ann, attrs)
    first = V.synthetic_events([ev("m1", date(2019, 3, 20), date(2019, 3, 19), "known one weekday before")])
    later = V.synthetic_events([ev("m1", date(2019, 3, 20), date(2019, 3, 19), "known one weekday before"),
                                ev("m2", date(2019, 4, 10), date(2019, 4, 9), "known one weekday before"),
                                ev("m3", date(2019, 4, 17), date(2019, 4, 1))])                 # a published fact
    _put(ledger, V.capture_event_intent(src, first, _at(2019, 5, 1)))
    _put(ledger, V.capture_event_intent(src, later, _at(2019, 6, 3)))
    tab = V.event_table(ledger, {src.id: src})
    known = {eid: tab.known_day(src.id, "meeting", eid) for eid in ("m1", "m2", "m3")}
    assert known["m1"] == date(2019, 3, 20)                       # held by the first capture: its rule date (backfill)
    assert known["m2"] == date(2019, 6, 4)                        # absent from it: the day the later capture is used
    assert tab.reconstructed(src.id, "meeting", "m2")
    assert known["m3"] == date(2019, 4, 2)                        # a published announcement: unchanged treatment
    assert V.rule_dated("bis_policy_rates", V.parse_events(src, later)[2])
