"""R05: the timing witness is verified by code (manhattan.ops.witness). Synthetic CA and TSA only; no network.

Every accepted response here is checked by OpenSSL's own RFC 3161 verifier (``openssl ts -verify``) inside
``witness.verify``; the tests also show that OpenSSL-issued responses (``openssl ts -reply``) are accepted, so the
synthetic issuer is not grading its own homework.
"""
from __future__ import annotations

import base64
import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from manhattan.ops import timing as TM
from manhattan.ops import witness as W

UTC = timezone.utc
H = "ab" * 32
AT = datetime(2026, 11, 13, 16, 30, tzinfo=UTC)
NOW = datetime(2026, 11, 13, 16, 45, tzinfo=UTC)


@pytest.fixture(scope="module")
def tsa(tmp_path_factory):
    t = W.SyntheticTSA(tmp_path_factory.mktemp("tsa"))
    return t, W.Policy.from_dict(t.policy())


def test_accepted_response_gives_a_verified_witness_with_its_attested_time(tsa):
    t, pol = tsa
    v = W.verify(t.evidence(H, AT), H, pol, now=NOW)
    assert v.status == "accepted" and v.reason is None
    assert v.witness.verified and v.witness.attested == AT + timedelta(seconds=1)      # genTime + accuracy
    rec = v.record
    assert rec["verified"] is True and rec["verification"]["policy_sha256"] == pol.sha256
    assert rec["verification"]["synthetic"] is True and rec["verification"]["response_b64"]
    # timing takes the later source and calls it witnessed
    R, status = TM.registration_time(AT - timedelta(hours=1), v.witness, H)
    assert (R, status) == (v.witness.attested, "witnessed")


def test_absent_evidence_is_provisional(tsa):
    v = W.verify(None, H, tsa[1], now=NOW)
    assert v.status == "absent" and v.witness is None
    assert TM.registration_time(AT, v.witness, H) == (AT, "provisional")


def _reason(tsa, ev, *, digest=H, policy="default", now=NOW):
    v = W.verify(ev, digest, tsa[1] if policy == "default" else policy, now=now)
    assert v.status == "rejected" and v.witness.verified is False
    assert TM.registration_time(AT, v.witness, digest)[1] == "provisional"    # a rejection never witnesses
    assert v.record["verification"]["status"] == "rejected"
    return v.reason


@pytest.mark.parametrize("flag", [True, False, "true", 1, None])
def test_a_supplied_verdict_is_refused(tsa, flag):
    ev = tsa[0].evidence(H, AT)
    assert _reason(tsa, dict(ev, verified=flag)) == "verdict_supplied"
    assert _reason(tsa, dict(ev, attested_utc="2026-11-13T16:30:00Z")) == "verdict_supplied"


def test_each_invalid_attestation_has_its_reason(tsa):
    t, pol = tsa
    good = t.evidence(H, AT)
    assert _reason(tsa, good, digest="cd" * 32) == "digest_mismatch"            # evidence for another manifest
    assert _reason(tsa, good, policy=None) == "no_trust_policy"                  # nothing is trusted by default
    assert _reason(tsa, dict(good, kind="opentimestamps")) == "unsupported_kind"
    assert _reason(tsa, dict(good, extra=1)) == "malformed"
    assert _reason(tsa, dict(good, response_b64="not base64!")) == "malformed"
    refused = base64.b64encode(b"\x30\x05\x30\x03\x02\x01\x02").decode()        # PKIStatus rejection (2)
    assert _reason(tsa, dict(good, response_b64=refused)) == "not_granted"
    assert _reason(tsa, t.evidence(H, AT, imprint="ef" * 32)) == "imprint_mismatch"
    assert _reason(tsa, t.evidence(H, AT, key=t.other_key())) == "signature_invalid"     # forged signer
    assert _reason(tsa, t.evidence(H, AT, policy_oid="1.2.3.4")) == "policy_oid"
    assert _reason(tsa, t.evidence(H, AT, accuracy_seconds=3600)) == "accuracy_too_coarse"
    assert _reason(tsa, t.evidence(H, NOW + timedelta(hours=2))) == "future_time"
    assert _reason(tsa, "not a mapping") == "malformed"


def test_a_tampered_time_breaks_the_signature(tsa):
    t, _ = tsa
    der = bytearray(t.respond(H, AT))
    i = der.find(b"20261113163000Z")
    der[i:i + 15] = b"20261113100000Z"                        # backdate genTime by six and a half hours
    ev = W.evidence_from_response(H, bytes(der))
    assert _reason(tsa, ev) == "signature_invalid"


def test_a_response_from_an_unpinned_ca_is_refused(tsa, tmp_path):
    other = W.SyntheticTSA(tmp_path / "other")
    assert _reason(tsa, other.evidence(H, AT)) == "signature_invalid"


def test_unspecified_accuracy_uses_the_policy_bound(tsa):
    t, pol = tsa
    v = W.verify(t.evidence(H, AT, accuracy_seconds=None), H, pol, now=NOW)
    assert v.status == "accepted" and v.witness.attested == AT + timedelta(seconds=60)
    strict = W.Policy.from_dict(t.policy(unspecified_accuracy_seconds=120, max_accuracy_seconds=60))
    assert W.verify(t.evidence(H, AT, accuracy_seconds=None), H, strict, now=NOW).reason == "accuracy_too_coarse"


def test_openssl_issued_responses_are_accepted(tsa, tmp_path):
    """Interoperability: a response made by OpenSSL's own TSA (``openssl ts -reply``, genTime = now) verifies."""
    t, pol = tsa
    (tmp_path / "tsa.cnf").write_text(
        "[tsa]\ndefault_tsa=t\n[t]\nserial=./serial\ncrypto_device=builtin\n"
        f"signer_cert={t.d / 'tsa.pem'}\ncerts={t.d / 'tsa.pem'}\nsigner_key={t.d / 'tsa.key'}\n"
        f"signer_digest=sha256\ndefault_policy={t.POLICY_OID}\ndigests=sha256\naccuracy=secs:1\n"
        "ess_cert_id_alg=sha256\n")
    (tmp_path / "serial").write_text("01\n")
    env = {"PATH": "/usr/bin:/bin", "OPENSSL_CONF": "/dev/null"}
    subprocess.run(["openssl", "ts", "-query", "-digest", W.imprint_of(H), "-sha256", "-cert", "-out", "q.tsq"],
                   cwd=tmp_path, env=env, check=True, capture_output=True)
    subprocess.run(["openssl", "ts", "-reply", "-config", "tsa.cnf", "-queryfile", "q.tsq", "-out", "r.tsr"],
                   cwd=tmp_path, env=env, check=True, capture_output=True)
    v = W.verify(W.evidence_from_response(H, (tmp_path / "r.tsr").read_bytes()), H, pol,
                 now=datetime.now(UTC))
    assert v.status == "accepted", v.reason


def test_reverify_from_the_stored_record(tsa, tmp_path):
    t, pol = tsa
    v = W.verify(t.evidence(H, AT), H, pol, now=NOW)
    record = {"manifest_hash": H, "sources": {"witness": v.record}}
    assert W.reverify(record, pol) == "accepted"
    other = W.Policy.from_dict(W.SyntheticTSA(tmp_path / "o").policy())
    assert W.reverify(record, other) == "signature_invalid"
    forged = json.loads(json.dumps(record))
    forged["sources"]["witness"]["attested_utc"] = "2026-11-13T09:00:00Z"
    assert W.reverify(forged, pol) == "attested_time_mismatch"
    assert W.reverify({"manifest_hash": H, "sources": {"witness": None}}, pol) == "absent"


def test_policy_shape_is_checked(tsa):
    with pytest.raises(W.WitnessError):
        W.Policy.from_dict({"kind": "rfc3161"})
    with pytest.raises(W.WitnessError):
        W.Policy.from_dict(dict(tsa[0].policy(), unknown=1))
    with pytest.raises(W.WitnessError):
        W.Policy.from_dict(dict(tsa[0].policy(), synthetic="yes"))


def test_cli_query_evidence_verify(tsa, tmp_path):
    t, _ = tsa
    (tmp_path / "policy.json").write_text(json.dumps(t.policy()))
    (tmp_path / "r.tsr").write_bytes(t.respond(H, datetime.now(UTC) - timedelta(minutes=1)))
    run = lambda *a: subprocess.run([sys.executable, "-m", "manhattan.ops.witness", *a], capture_output=True,
                                    text=True, timeout=60, cwd=Path(__file__).resolve().parents[1])
    assert run("query", "--manifest-hash", H, "--out", str(tmp_path / "q.tsq")).returncode == 0
    assert (tmp_path / "q.tsq").stat().st_size > 0
    assert run("evidence", "--manifest-hash", H, "--response", str(tmp_path / "r.tsr"),
               "--out", str(tmp_path / "w.json")).returncode == 0
    ok = run("verify", "--manifest-hash", H, "--evidence", str(tmp_path / "w.json"),
             "--policy", str(tmp_path / "policy.json"))
    assert ok.returncode == 0 and json.loads(ok.stdout)["verdict"] == "accepted"
    bad = run("verify", "--manifest-hash", "cd" * 32, "--evidence", str(tmp_path / "w.json"),
              "--policy", str(tmp_path / "policy.json"))
    assert bad.returncode == 1 and json.loads(bad.stdout) == {"verdict": "rejected", "reason": "digest_mismatch",
                                                              "attested_utc": None}


def test_the_policy_template_is_refused_until_ethan_fills_it():
    template = Path(__file__).resolve().parents[1] / "docs/manhattan/ops/drafts/manhattan_witness_policy.template.json"
    with pytest.raises(W.WitnessError):
        W.load_policy(str(template))
    assert json.loads(template.read_text())["synthetic"] is False
