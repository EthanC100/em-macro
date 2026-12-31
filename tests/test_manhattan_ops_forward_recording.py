"""Forward recording, agent-side pieces (docs/manhattan/ops/FORWARD_RECORDING_READINESS.md): sealed outcomes,
external anchoring of the ledger head, and enrolment of every frozen prediction from its freeze. Synthetic data and
local bare repositories only."""
import base64
import json
import os
import subprocess
from datetime import date, timedelta
from pathlib import Path

import pytest

import manhattan_attempt_fixtures as F
from manhattan import spec as S
from manhattan.generate import parse_reply
from manhattan.ops import data as D
from manhattan.ops import freeze_pr, mockgen
from manhattan.ops import runner as R
from manhattan.ops import seal
from manhattan.ops import store as ST
from manhattan.ops import timing as TM

ROOT = Path(__file__).resolve().parents[1]
MERGED = "2026-11-13T15:00:00Z"
VALUE_KEYS = ("net", "gross", "cost", "turnover", "exposure")


class Clock:
    def __init__(self):
        self.t = None

    def at(self, s):
        self.t = TM.parse_time(s)

    def __call__(self):
        self.t += timedelta(seconds=1)
        return self.t


def _world(tmp_path, n_families=2):
    req = mockgen.blind_request(n_families=n_families, max_hypotheses=1, domains=("syn_daily",))
    fams, hyps = parse_reply(mockgen.mock_reply(req, n=n_families), "blind")
    prep = freeze_pr.prepare(1, fams, hyps, out_root=tmp_path / "batches", code_version="c" * 40,
                             protocol_path=ROOT / "docs/manhattan/PROTOCOL_v3.md", generator_model="mock",
                             template_hash=req.template_hash, fence={})
    remote = tmp_path / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remote)], check=True)
    clock = Clock()
    n = {"run": 0}

    def cfg(asof, **kw):
        n["run"] += 1
        kw.setdefault("commit", F.HEAD)
        return R.RunConfig(ledger_dir=tmp_path / f"rt{n['run']}/private/ledger", remote=str(remote),
                           batches_dir=tmp_path / "batches", asof=asof, sources=("synthetic",), run_id=str(n["run"]),
                           private_dir=tmp_path / f"rt{n['run']}/private", run_calendar="synthetic", **kw)

    def night(asof, at):
        clock.at(at)
        return R.nightly(cfg(asof), {"synthetic": lambda: D.synthetic_csv(asof)}, clock=clock)

    def register(at="2026-11-13T16:45:00Z"):
        clock.at(at)
        w = TM.Witness("opentimestamps", prep["manifest_hash"], TM.parse_time("2026-11-13T16:30:00Z"), True)
        return R.register(cfg(date(2026, 11, 13)), 1,
                          {"merged": True, "merged_at": MERGED, "merge_commit_sha": "d" * 40}, w, clock=clock)

    def ledger():
        return ST.Store(workdir=tmp_path / f"peek{n['run']}", remote=str(remote)).open()

    return {"night": night, "register": register, "ledger": ledger, "prep": prep, "remote": remote, "cfg": cfg}


def _run(w):
    w["night"](date(2026, 11, 12), "2026-11-12T23:30:00Z")
    w["register"]()
    h1 = w["night"](date(2026, 11, 16), "2026-11-16T23:30:00Z")
    h2 = w["night"](date(2026, 11, 17), "2026-11-17T23:30:00Z")
    return h1, h2


@pytest.fixture
def keys():
    pytest.importorskip("cryptography")                # the runner lock's sealing dependency (R06); CI installs requirements.txt only
    priv, pub = seal.generate_keypair()
    pepper = base64.b64encode(os.urandom(32)).decode()
    yield priv, pub, pepper
    seal.disable()


# -- sealed outcomes ---------------------------------------------------------------------------------------------

def test_outcomes_are_sealed_everywhere_and_only_the_custodian_opens_them(tmp_path, keys):
    priv, pub, pepper = keys
    plain = _world(tmp_path / "plain")
    _run(plain)
    want = {(r["payload"]["prediction"], r["payload"]["date"]): {k: r["payload"][k] for k in VALUE_KEYS}
            for r in plain["ledger"]().of_type("observation")}
    assert want

    seal.configure(pub, pepper)
    w = _world(tmp_path / "sealed")
    h1, h2 = _run(w)
    assert h1["status"] == h2["status"] == "ok" and h1["observations_new"] > 0
    led = w["ledger"]()
    obs = led.of_type("observation")
    assert len(obs) == len(want) and not led.of_type("conflict")       # re-planned nights dedupe exactly
    for r in obs:
        p = r["payload"]
        assert not set(VALUE_KEYS) & set(p) and "sealed" in p           # no value field in the ledger
        opened = json.loads(S.canonical_bytes(seal.open_values(p, priv, pepper)))     # as the Store holds values
        assert opened == want[(p["prediction"], p["date"])]
    # nothing in the ledger repository (records, journal, files, history) holds a value in the clear
    clone = tmp_path / "clone"
    subprocess.run(["git", "clone", "-q", str(w["remote"]), str(clone)], check=True)
    blob = subprocess.run(["git", "-C", str(clone), "log", "-p", "--all"], capture_output=True, text=True).stdout
    for v in want.values():
        assert v["net"] not in blob                                    # the canonical strings never appear
    assert '"net":' not in blob and '"exposure":' not in blob
    # the owner in the freeze role and hypothesis authors hold neither key: a wrong key cannot open
    other, _ = seal.generate_keypair()
    with pytest.raises(seal.SealError, match="not the one"):
        seal.open_values(obs[0]["payload"], other, pepper)
    forged = json.loads(json.dumps(obs[0]["payload"]))
    ct = bytearray(base64.b64decode(forged["sealed"]["ct"]))
    ct[0] ^= 1
    forged["sealed"]["ct"] = base64.b64encode(bytes(ct)).decode()
    with pytest.raises(seal.SealError):
        seal.open_values(forged, priv, pepper)


def test_sealing_is_off_by_default_and_refuses_half_a_configuration(keys):
    _, pub, pepper = keys
    assert not seal.active() and seal.maybe_seal({"net": 1.0}, "x") == {"net": 1.0}
    with pytest.raises(seal.SealError):
        seal.from_env({"MANHATTAN_OUTCOME_PUBLIC_KEY": pub})
    assert seal.from_env({"MANHATTAN_OUTCOME_PUBLIC_KEY": pub, "MANHATTAN_SEAL_PEPPER": pepper})
    a, b = seal.seal_values({"net": 1.0}, "l1"), seal.seal_values({"net": 1.0}, "l1")
    assert a == b and seal.seal_values({"net": 1.0}, "l2") != a     # deterministic per label
    with pytest.raises(seal.SealError):
        seal.configure(pub, base64.b64encode(b"short").decode())


def test_a_required_seal_refuses_to_record_in_the_clear(keys):
    with pytest.raises(seal.SealError, match="REQUIRE_SEAL"):
        seal.from_env({"MANHATTAN_REQUIRE_SEAL": "1"})
    _, pub, pepper = keys
    assert seal.from_env({"MANHATTAN_REQUIRE_SEAL": "1", "MANHATTAN_OUTCOME_PUBLIC_KEY": pub,
                          "MANHATTAN_SEAL_PEPPER": pepper})


# -- external anchoring of the ledger head -------------------------------------------------------------------------

class FakeStamper:
    """Stands in for ``ots stamp`` (no network in tests): a proof file naming the statement's SHA-256."""
    name = "fake"

    def stamp(self, path):
        import hashlib
        out = Path(str(path) + ".ots")
        out.write_text(hashlib.sha256(path.read_bytes()).hexdigest())
        return out


def test_anchored_heads_detect_any_later_rewrite(tmp_path):
    from manhattan.ops import anchor as AN
    w = _world(tmp_path)
    w["night"](date(2026, 11, 12), "2026-11-12T23:30:00Z")
    w["register"]()
    w["night"](date(2026, 11, 16), "2026-11-16T23:30:00Z")
    led = w["ledger"]()
    st1 = AN.statement(led.records)
    assert set(st1) == {"schema", "ledger", "records", "head", "asof_utc"}             # no outcome field
    rec = AN.stamp(st1, tmp_path / "anchors", FakeStamper())
    assert (tmp_path / "anchors" / rec["proof"]).exists()
    w["night"](date(2026, 11, 17), "2026-11-17T23:30:00Z")
    led2 = w["ledger"]()
    AN.stamp(AN.statement(led2.records), tmp_path / "anchors", FakeStamper())
    anchors = AN.load(tmp_path / "anchors")
    chk = AN.verify(led2.records, anchors)
    assert chk.passed and chk.ok == sorted(a["records"] for a in anchors)
    assert not AN.verify(led2.records[: st1["records"] - 1], anchors).passed           # records removed
    forged = [dict(r) for r in led2.records]
    forged[3] = dict(forged[3], payload={"forged": True})
    assert not AN.verify(forged, anchors).passed                                        # history rewritten
    with pytest.raises(AN.AnchorError):
        AN.statement([])


# -- enrolment: every frozen prediction records from its freeze -------------------------------------------------

def test_every_frozen_prediction_is_recording_or_its_gap_is_named(tmp_path):
    from manhattan.ops import enrol as EN
    w = _world(tmp_path)
    w["night"](date(2026, 11, 12), "2026-11-12T23:30:00Z")
    before = EN.check(w["ledger"](), tmp_path / "batches", ("synthetic",), date(2026, 11, 16))
    assert before["predictions"] > 0 and before["counts"] == {"not_registered": before["predictions"]}
    assert not before["passed"]
    w["register"]()
    w["night"](date(2026, 11, 16), "2026-11-16T23:30:00Z")
    led = w["ledger"]()
    ok = EN.check(led, tmp_path / "batches", ("synthetic",), date(2026, 11, 16))
    assert ok["passed"] and set(ok["counts"]) <= {"recording", "awaiting_first_session"}
    assert EN.check(led, tmp_path / "batches", ("other",), date(2026, 11, 16))["counts"] == \
        {"source_not_served": ok["predictions"]}                                       # the silent skip, named
    later = EN.check(led, tmp_path / "batches", ("synthetic",), date(2026, 12, 15))      # nights not run
    assert not later["passed"] and later["counts"].get("gap") == ok["predictions"]


# -- time-locked custody (prototype; fake beacon, no network) ----------------------------------------------------

def _escrow_to(custodian_pub):
    def fn(secret: bytes) -> bytes:
        return json.dumps(seal.seal_values({"k": secret.decode()}, "escrow", public_key=custodian_pub,
                                           pepper=b"e" * 32)).encode()
    return fn


def test_time_locked_outcomes_open_only_after_the_round_and_escrow_covers_a_halt():
    pytest.importorskip("cryptography")                # the runner lock's sealing dependency (R06); CI installs requirements.txt only
    from datetime import datetime, timezone
    from manhattan.ops import timelock as TL
    t0 = datetime(2026, 12, 21, tzinfo=timezone.utc)
    beacon = TL.FakeBeacon(b"m" * 32, now=t0)
    cust_priv, cust_pub = seal.generate_keypair()
    env = TL.ceremony(beacon, datetime(2028, 1, 3, tzinfo=timezone.utc), escrow={"custodian": _escrow_to(cust_pub)})
    assert TL.round_time(env.round) >= datetime(2028, 1, 3, tzinfo=timezone.utc)
    assert TL.round_at(TL.round_time(env.round)) == env.round
    env = TL.Envelope.from_json(env.to_json())                         # published, then read back
    pepper = base64.b64encode(os.urandom(32)).decode()
    sealed = seal.seal_values({"net": 0.0123}, "observation|AP-x|2027-03-01", public_key=env.public_key,
                              pepper=base64.b64decode(pepper))
    with pytest.raises(TL.TimelockError, match="future"):
        TL.unlock_private_key(env, beacon)                             # nobody, Ethan included, before the round
    beacon.now = datetime(2028, 1, 4, tzinfo=timezone.utc)
    priv = TL.unlock_private_key(env, beacon)                          # anyone, after it
    assert seal.open_values(sealed, priv, pepper) == {"net": 0.0123}
    # a network that never produces the round: the time-lock alone loses the outcomes; the escrow recovers them
    halted = TL.FakeBeacon(b"m" * 32, now=datetime(2029, 1, 1, tzinfo=timezone.utc))
    halted.halted_from = env.round - 10
    with pytest.raises(TL.TimelockError, match="never produced"):
        TL.unlock_private_key(env, halted)
    esc = json.loads(base64.b64decode(env.escrow["custodian"]))
    rec = seal.open_values(esc, cust_priv, b"e" * 32)["k"]
    assert seal.open_values(sealed, rec, pepper) == {"net": 0.0123}
    other = TL.FakeBeacon(b"x" * 32, now=datetime(2029, 1, 1, tzinfo=timezone.utc))   # another network's rounds
    with pytest.raises(TL.TimelockError):
        TL.unlock_private_key(env, other)


def test_anchor_check_verifies_proofs_and_the_custodians_copies(tmp_path):
    """R8: --check fails on a missing or failed proof, and on a writer's copy that differs from the custodian's."""
    import hashlib as _h
    from datetime import datetime as _dt, timezone as _tz
    from manhattan.ops import anchor, store
    recs = [{"hash": _h.sha256(str(i).encode()).hexdigest()} for i in range(3)]

    class S(anchor.Stamper):
        name = "fake"

        def stamp(self, path):
            p = type(path)(str(path) + ".ots")
            p.write_bytes(b"proof")
            return p
    st = anchor.statement(recs, asof_utc=_dt(2027, 1, 1, tzinfo=_tz.utc))
    w, c = tmp_path / "w", tmp_path / "c"
    anchor.stamp(st, w, S())
    anchor.stamp(st, c, S())
    orig = store.verify_chain
    store.verify_chain = lambda r: []
    try:
        assert anchor.check(recs, w, c, ots=lambda p: "verified")["passed"]
        assert anchor.check(recs, w, c, ots=lambda p: "pending")["passed"]
        assert not anchor.check(recs, w, c, ots=lambda p: "failed")["passed"]
        assert not anchor.check(recs, w, c, ots=lambda p: "unavailable")["passed"]
        next(w.glob("anchor-*.json")).write_text("{}")
        assert not anchor.check(recs, w, c, ots=lambda p: "verified")["passed"]
        next(c.glob("anchor-*.json.ots")).unlink()
        assert not anchor.check(recs, c, None, ots=lambda p: "verified")["passed"]
    finally:
        store.verify_chain = orig


def test_the_ceremony_refuses_a_chain_whose_info_differs():
    """R10: the ceremony checks the network's /info against the genesis and period constants."""
    pytest.importorskip("cryptography")                # the runner lock's sealing dependency (R06); CI installs requirements.txt only
    from datetime import datetime as _dt, timezone as _tz
    from manhattan.ops import timelock as T

    class P(T.FakeBeacon):
        def __init__(self, info):
            super().__init__(b"m" * 32, now=_dt(2027, 1, 1, tzinfo=_tz.utc))
            self._info = info

        def info(self):
            return self._info
    good = {"genesis_time": T.QUICKNET_GENESIS, "period": T.QUICKNET_PERIOD, "hash": T.QUICKNET_HASH}
    env = T.ceremony(P(good), _dt(2033, 1, 1, tzinfo=_tz.utc))
    assert env.round > 1
    with pytest.raises(T.TimelockError, match="info"):
        T.ceremony(P({**good, "period": 30}), _dt(2033, 1, 1, tzinfo=_tz.utc))
