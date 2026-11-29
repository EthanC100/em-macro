"""The timing witness, verified by code (paper-runner readiness item R05).

A registration's time R is the later of GitHub's merge time and an *independent* witness that the manifest hash
existed (``manhattan.ops.timing.registration_time``). Until now the witness was a JSON file whose ``verified`` flag
the runner believed. Here the runner computes that verdict itself, and nothing else can set it:

    evidence   {"kind": "rfc3161", "digest": <manifest hash, 64 hex>, "response_b64": <DER TimeStampResp>}
               A ``verified`` (or any verdict) field in the evidence is refused: a verdict is computed, never supplied.
    policy     the trust settings (Ethan's approval; see docs/manhattan/ops/WITNESS.md):
               {"kind": "rfc3161", "name", "ca_pem", "policy_oids" [optional allow-list], "max_accuracy_seconds",
                "unspecified_accuracy_seconds", "max_future_seconds", "synthetic": false}
    verdict    ``accepted``  the token is a granted RFC 3161 response, its CMS signature verifies (OpenSSL
                             ``ts -verify``) under a certificate that chains to the policy's pinned CA and carries the
                             critical timeStamping usage, its message imprint is SHA-256 of exactly the manifest hash,
                             its policy OID is allowed, its accuracy is within bounds and its time is not in the
                             future. ``attested`` = genTime + accuracy (the latest time the TSA says the hash existed by).
               ``absent``    no evidence: the registration is ``provisional`` (as before).
               ``rejected``  evidence that fails any check, with one reason code; the registration is
                             ``provisional`` and the rejection is recorded, so an auditor sees it.

The response bytes are kept in the registration record, so an auditor can re-verify every witnessed registration
later against the same pinned policy (``reverify``).

What this does not do: it does not check revocation (no CRL/OCSP: the certificate chain is validated at the
token's own genTime, the usual long-term rule); it trusts the TSA's clock and key custody; and it is only as
independent as the TSA chosen. OpenTimestamps (Bitcoin-anchored, no trusted third party) needs a block-header
source and is not implemented; ``kind`` leaves room for it.

The ``synthetic`` section at the end issues RFC 3161 responses with a chosen genTime from a throwaway CA, for
tests, rehearsals and the app demo only. A synthetic policy is refused outside a rehearsal (``runner``).
"""
from __future__ import annotations

import base64
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import timing as TM

UTC = timezone.utc
KINDS = ("rfc3161",)
EVIDENCE_KEYS = {"kind", "digest", "response_b64"}
POLICY_KEYS = {"kind", "name", "ca_pem", "policy_oids", "max_accuracy_seconds", "unspecified_accuracy_seconds",
               "max_future_seconds", "synthetic"}
MAX_RESPONSE_BYTES = 64_000

# reason codes of a rejection (stable: recorded in the private ledger and counted in the health record)
REASONS = ("verdict_supplied", "malformed", "unsupported_kind", "digest_mismatch", "no_trust_policy",
           "not_granted", "hash_algorithm", "imprint_mismatch", "signature_invalid", "policy_oid",
           "accuracy_too_coarse", "future_time", "verifier_unavailable")

OID_SHA256 = "2.16.840.1.101.3.4.2.1"
OID_SIGNED_DATA = "1.2.840.113549.1.7.2"
OID_TSTINFO = "1.2.840.113549.1.9.16.1.4"


class WitnessError(ValueError):
    pass


@dataclass(frozen=True)
class Policy:
    kind: str
    name: str
    ca_pem: str
    policy_oids: tuple
    max_accuracy_seconds: float
    unspecified_accuracy_seconds: float
    max_future_seconds: float
    synthetic: bool
    sha256: str                         # of the policy file's canonical JSON: recorded with every verdict

    @classmethod
    def from_dict(cls, d: dict) -> "Policy":
        if not isinstance(d, dict) or set(d) - POLICY_KEYS or d.get("kind") not in KINDS:
            raise WitnessError("a witness policy is {kind: rfc3161, name, ca_pem, ...} with no other key")
        ca = d.get("ca_pem")
        if not isinstance(ca, str) or "BEGIN CERTIFICATE" not in ca:
            raise WitnessError("a witness policy pins its CA certificate(s) as PEM in ca_pem")
        oids = d.get("policy_oids", [])
        if not isinstance(oids, list) or not all(isinstance(o, str) and re.fullmatch(r"\d+(\.\d+)+", o)
                                                 for o in oids):
            raise WitnessError("policy_oids is a list of dotted OIDs")
        nums = {}
        for k, default in (("max_accuracy_seconds", 60), ("unspecified_accuracy_seconds", 60),
                           ("max_future_seconds", 300)):
            v = d.get(k, default)
            if isinstance(v, bool) or not isinstance(v, (int, float)) or not 0 <= v <= 86_400:
                raise WitnessError(f"{k} must be a number of seconds, 0 to 86400")
            nums[k] = float(v)
        synthetic = d.get("synthetic", False)
        if type(synthetic) is not bool:
            raise WitnessError("synthetic must be a boolean")
        canon = json.dumps(d, sort_keys=True, separators=(",", ":")).encode()
        return cls(d["kind"], str(d.get("name", "")), ca, tuple(oids), nums["max_accuracy_seconds"],
                   nums["unspecified_accuracy_seconds"], nums["max_future_seconds"], synthetic,
                   hashlib.sha256(canon).hexdigest())


@dataclass(frozen=True)
class Verdict:
    """The outcome of verification. ``witness`` is what timing uses: ``verified`` is True only when ``status`` is
    ``accepted``; ``record`` is what the registration stores (including the response, for re-verification)."""
    status: str                          # accepted | absent | rejected
    reason: str | None
    witness: TM.Witness | None
    record: dict | None


ABSENT = Verdict("absent", None, None, None)


def _reject(reason: str, evidence: dict | None, policy: Policy | None, digest: str | None = None) -> Verdict:
    assert reason in REASONS
    kind = evidence.get("kind") if isinstance(evidence, dict) and isinstance(evidence.get("kind"), str) else None
    rec = {"kind": kind, "digest": digest, "attested_utc": None, "verified": False,
           "verification": {"status": "rejected", "reason": reason, "verifier": "manhattan.ops.witness",
                            "policy_sha256": policy.sha256 if policy else None,
                            "synthetic": policy.synthetic if policy else None}}
    return Verdict("rejected", reason, TM.Witness(kind or "unknown", digest or "", None, False), rec)


# ---------------------------------------------------------------- DER (read)

def _tlv(b: bytes, i: int) -> tuple[int, int, int]:
    """(tag, start of value, end of value) of the DER element at i."""
    if i + 2 > len(b):
        raise WitnessError("truncated DER")
    tag, n = b[i], b[i + 1]
    i += 2
    if n & 0x80:
        k = n & 0x7F
        if k == 0 or k > 4 or i + k > len(b):
            raise WitnessError("bad DER length")
        n = int.from_bytes(b[i:i + k], "big")
        i += k
    if i + n > len(b):
        raise WitnessError("truncated DER")
    return tag, i, i + n


def _children(b: bytes, start: int, end: int) -> list[tuple[int, int, int]]:
    out, i = [], start
    while i < end:
        t, s, e = _tlv(b, i)
        out.append((t, s, e))
        i = e
    return out


def _oid(v: bytes) -> str:
    first = v[0]
    parts, n = [first // 40 if first < 80 else 2, first % 40 if first < 80 else first - 80], 0
    for c in v[1:]:
        n = (n << 7) | (c & 0x7F)
        if not c & 0x80:
            parts.append(n)
            n = 0
    return ".".join(map(str, parts))


def _int(v: bytes) -> int:
    return int.from_bytes(v, "big", signed=True)


def parse_response(der: bytes) -> dict:
    """The fields of a TimeStampResp that the verdict needs: status, policy, imprint, genTime, accuracy. Structure
    only; the signature is OpenSSL's job."""
    t, s, e = _tlv(der, 0)
    if t != 0x30 or e != len(der):
        raise WitnessError("not a TimeStampResp")
    top = _children(der, s, e)
    st = _children(der, top[0][1], top[0][2])
    status = _int(der[st[0][1]:st[0][2]])
    if status not in (0, 1) or len(top) < 2:
        return {"granted": False}
    ci = _children(der, top[1][1], top[1][2])
    if _oid(der[ci[0][1]:ci[0][2]]) != OID_SIGNED_DATA:
        raise WitnessError("the token is not CMS SignedData")
    sd = _children(der, *_children(der, ci[1][1], ci[1][2])[0][1:])
    enc = _children(der, sd[2][1], sd[2][2])
    if _oid(der[enc[0][1]:enc[0][2]]) != OID_TSTINFO:
        raise WitnessError("the token does not carry a TSTInfo")
    octet = _children(der, enc[1][1], enc[1][2])[0]
    tst = der[octet[1]:octet[2]]
    _, ts, te = _tlv(tst, 0)
    f = _children(tst, ts, te)
    policy = _oid(tst[f[1][1]:f[1][2]])
    mi = _children(tst, f[2][1], f[2][2])
    alg = _oid(tst[_children(tst, mi[0][1], mi[0][2])[0][1]:_children(tst, mi[0][1], mi[0][2])[0][2]])
    imprint = tst[mi[1][1]:mi[1][2]]
    gt = tst[f[4][1]:f[4][2]].decode("ascii")
    m = re.fullmatch(r"(\d{14})(\.\d+)?Z", gt)
    if not m:
        raise WitnessError("genTime is not a UTC GeneralizedTime")
    gen = datetime.strptime(m.group(1), "%Y%m%d%H%M%S").replace(tzinfo=UTC)
    if m.group(2):
        gen += timedelta(seconds=float("0" + m.group(2)))
    accuracy = None
    for tag, vs, ve in f[5:]:
        if tag == 0x30:                                   # Accuracy ::= SEQUENCE {seconds, [0] millis, [1] micros}
            accuracy = 0.0
            for at, a_s, a_e in _children(tst, vs, ve):
                n = int.from_bytes(tst[a_s:a_e], "big")
                accuracy += {0x02: n, 0x80: n / 1e3, 0x81: n / 1e6}.get(at, 0)
            break
    return {"granted": True, "policy": policy, "hash_algorithm": alg, "imprint": imprint.hex(),
            "gen_time": gen, "accuracy_seconds": accuracy}


# ---------------------------------------------------------------- verification

def _openssl() -> str | None:
    return shutil.which("openssl")


def _signature_ok(der: bytes, digest: str, ca_pem: str, at: datetime) -> bool:
    """OpenSSL's RFC 3161 verification: CMS signature, ESS signing-certificate binding, chain to the pinned CA only
    (validated at the token's genTime), the critical timeStamping usage, and the message imprint."""
    with tempfile.TemporaryDirectory(prefix="witness-") as d:
        p = Path(d)
        (p / "r.tsr").write_bytes(der)
        (p / "ca.pem").write_text(ca_pem)
        r = subprocess.run([_openssl(), "ts", "-verify", "-digest", digest, "-in", str(p / "r.tsr"),
                            "-CAfile", str(p / "ca.pem"), "-attime", str(int(at.timestamp()))],
                           capture_output=True, text=True, timeout=60,
                           env={"PATH": "/usr/bin:/bin", "OPENSSL_CONF": "/dev/null", "SSL_CERT_DIR": d,
                                "SSL_CERT_FILE": str(p / "ca.pem")})
        return r.returncode == 0 and "Verification: OK" in r.stdout


def verify(evidence: dict | None, manifest_hash: str, policy: Policy | None, *, now: datetime) -> Verdict:
    """The verdict on one piece of witness evidence for one manifest hash (see the module docstring)."""
    if evidence is None:
        return ABSENT
    if not isinstance(evidence, dict):
        return _reject("malformed", None, policy)
    if {"verified", "verdict", "verification", "attested_utc"} & set(evidence):
        return _reject("verdict_supplied", evidence, policy)
    if set(evidence) != EVIDENCE_KEYS:
        return _reject("malformed", evidence, policy)
    if evidence["kind"] not in KINDS:
        return _reject("unsupported_kind", evidence, policy)
    digest = evidence["digest"]
    if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
        return _reject("malformed", evidence, policy)
    if digest != manifest_hash:
        return _reject("digest_mismatch", evidence, policy, digest)
    if policy is None:
        return _reject("no_trust_policy", evidence, policy, digest)
    try:
        der = base64.b64decode(evidence["response_b64"], validate=True)
        if not der or len(der) > MAX_RESPONSE_BYTES:
            raise WitnessError("size")
        f = parse_response(der)
    except (ValueError, TypeError, IndexError, UnicodeDecodeError, WitnessError):
        return _reject("malformed", evidence, policy, digest)
    if not f["granted"]:
        return _reject("not_granted", evidence, policy, digest)
    if f["hash_algorithm"] != OID_SHA256:
        return _reject("hash_algorithm", evidence, policy, digest)
    # the TSA stamps SHA-256 of the manifest hash's 64 ASCII hex characters (the manifest's identity as text)
    if f["imprint"] != imprint_of(digest):
        return _reject("imprint_mismatch", evidence, policy, digest)
    if _openssl() is None:
        return _reject("verifier_unavailable", evidence, policy, digest)
    if not _signature_ok(der, imprint_of(digest), policy.ca_pem, f["gen_time"]):
        return _reject("signature_invalid", evidence, policy, digest)
    if policy.policy_oids and f["policy"] not in policy.policy_oids:
        return _reject("policy_oid", evidence, policy, digest)
    acc = f["accuracy_seconds"] if f["accuracy_seconds"] is not None else policy.unspecified_accuracy_seconds
    if acc > policy.max_accuracy_seconds:
        return _reject("accuracy_too_coarse", evidence, policy, digest)
    if f["gen_time"] > now + timedelta(seconds=policy.max_future_seconds):
        return _reject("future_time", evidence, policy, digest)
    attested = f["gen_time"] + timedelta(seconds=acc)
    attested = attested.replace(microsecond=0) + (timedelta(seconds=1) if attested.microsecond else timedelta(0))
    rec = {"kind": "rfc3161", "digest": digest, "attested_utc": TM.iso(attested), "verified": True,
           "verification": {"status": "accepted", "reason": None, "verifier": "manhattan.ops.witness",
                            "policy_sha256": policy.sha256, "synthetic": policy.synthetic,
                            "tsa_policy_oid": f["policy"], "gen_time_utc": TM.iso(f["gen_time"]),
                            "accuracy_seconds": acc, "response_b64": evidence["response_b64"]}}
    return Verdict("accepted", None, TM.Witness("rfc3161", digest, attested, True, rec["verification"]), rec)


def imprint_of(manifest_hash: str) -> str:
    """What the TSA is asked to stamp: SHA-256 of the manifest hash's ASCII hex (so ``openssl ts -query -data``
    on a file holding exactly the 64 characters, or ``-digest`` with this value, produce the same request)."""
    return hashlib.sha256(manifest_hash.encode("ascii")).hexdigest()


def reverify(record: dict, policy: Policy) -> str:
    """Re-verify a stored registration's witness against a policy: ``accepted``, ``absent`` or a reason code.
    Uses the stored response bytes; the clock check is skipped (the record is historical)."""
    w = (record.get("sources") or {}).get("witness")
    if not w or not (w.get("verification") or {}).get("response_b64"):
        return "absent"
    ev = {"kind": w["kind"], "digest": w["digest"], "response_b64": w["verification"]["response_b64"]}
    v = verify(ev, record["manifest_hash"], policy, now=datetime.max.replace(tzinfo=UTC) - timedelta(days=2))
    if v.status != "accepted":
        return v.reason
    return "accepted" if v.record["attested_utc"] == w.get("attested_utc") else "attested_time_mismatch"


def load_policy(path: str | None) -> Policy | None:
    from .inputs import read_json
    return Policy.from_dict(read_json(path)) if path else None


def evidence_from_response(manifest_hash: str, response: bytes) -> dict:
    return {"kind": "rfc3161", "digest": manifest_hash, "response_b64": base64.b64encode(response).decode()}


# ---------------------------------------------------------------- synthetic TSA (tests, rehearsals, demo only)

def _der(tag: int, value: bytes) -> bytes:
    n = len(value)
    if n < 0x80:
        return bytes([tag, n]) + value
    k = (n.bit_length() + 7) // 8
    return bytes([tag, 0x80 | k]) + n.to_bytes(k, "big") + value


def _seq(*xs: bytes) -> bytes:
    return _der(0x30, b"".join(xs))


def _set(*xs: bytes) -> bytes:
    return _der(0x31, b"".join(sorted(xs)))


def _der_int(n: int) -> bytes:
    return _der(0x02, n.to_bytes(max(1, (n.bit_length() + 8) // 8), "big", signed=True))


def _der_oid(s: str) -> bytes:
    p = [int(x) for x in s.split(".")]
    out = bytes([40 * p[0] + p[1]])
    for n in p[2:]:
        chunk = [n & 0x7F]
        n >>= 7
        while n:
            chunk.append(0x80 | (n & 0x7F))
            n >>= 7
        out += bytes(reversed(chunk))
    return _der(0x06, out)


class SyntheticTSA:
    """A throwaway CA and time-stamping authority made with the OpenSSL CLI, issuing RFC 3161 responses with any
    genTime. SYNTHETIC: its policy carries ``synthetic: true`` and the runner accepts it only in a rehearsal."""
    POLICY_OID = "1.3.6.1.4.1.55555.1"

    def __init__(self, directory: Path):
        self.d = Path(directory)
        self.d.mkdir(parents=True, exist_ok=True)
        self.serial = 0
        env = {"PATH": "/usr/bin:/bin", "OPENSSL_CONF": "/dev/null", "RANDFILE": str(self.d / ".rnd")}
        self._env = env
        ec = ["-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:P-256", "-nodes"]
        (self.d / "db").mkdir(exist_ok=True)
        (self.d / "index.txt").write_text("")
        (self.d / "serial").write_text("1000\n")
        (self.d / "ca.cnf").write_text(
            "[ca]\ndefault_ca=c\n[c]\ndatabase=index.txt\nnew_certs_dir=db\nserial=serial\ndefault_md=sha256\n"
            "policy=p\nunique_subject=no\nemail_in_dn=no\n[p]\ncommonName=supplied\n"
            "[root]\nbasicConstraints=critical,CA:TRUE\nkeyUsage=critical,keyCertSign\n"
            "[tsa]\nextendedKeyUsage=critical,timeStamping\nbasicConstraints=CA:FALSE\n"
            "keyUsage=critical,digitalSignature\n")
        dates = ["-startdate", "20000101000000Z", "-enddate", "20991231000000Z", "-batch", "-notext",
                 "-config", "ca.cnf"]
        self._ssl("req", "-new", *ec, "-keyout", "ca.key", "-out", "ca.csr", "-subj",
                  "/CN=SYNTHETIC Manhattan test root")
        self._ssl("ca", "-selfsign", "-keyfile", "ca.key", "-in", "ca.csr", "-out", "ca.pem", "-extensions", "root",
                  *dates)
        self._ssl("req", "-new", *ec, "-keyout", "tsa.key", "-out", "tsa.csr", "-subj",
                  "/CN=SYNTHETIC Manhattan test TSA")
        self._ssl("ca", "-cert", "ca.pem", "-keyfile", "ca.key", "-in", "tsa.csr", "-out", "tsa.pem",
                  "-extensions", "tsa", *dates)
        self.cert_der = self._ssl("x509", "-in", "tsa.pem", "-outform", "DER", binary=True)

    def _ssl(self, *args, binary: bool = False, stdin: bytes | None = None):
        r = subprocess.run(["openssl", *args], cwd=self.d, env=self._env, input=stdin, capture_output=True,
                           timeout=60)
        if r.returncode:
            raise WitnessError("synthetic TSA: openssl " + args[0] + " failed: " + r.stderr.decode()[-300:])
        return r.stdout if binary else r.stdout.decode()

    def policy(self, **kw) -> dict:
        return {"kind": "rfc3161", "name": "SYNTHETIC test TSA", "ca_pem": (self.d / "ca.pem").read_text(),
                "policy_oids": [self.POLICY_OID], "max_accuracy_seconds": 60, "unspecified_accuracy_seconds": 60,
                "max_future_seconds": 300, "synthetic": True, **kw}

    def respond(self, manifest_hash: str, gen_time: datetime, *, imprint: str | None = None,
                accuracy_seconds: int | None = 1, policy_oid: str | None = None, key: str = "tsa.key") -> bytes:
        """A granted TimeStampResp for ``imprint_of(manifest_hash)`` stamped at ``gen_time``."""
        self.serial += 1
        h = bytes.fromhex(imprint or imprint_of(manifest_hash))
        alg = _seq(_der_oid(OID_SHA256))
        tst = _seq(_der_int(1), _der_oid(policy_oid or self.POLICY_OID), _seq(alg, _der(0x04, h)),
                   _der_int(self.serial), _der(0x18, gen_time.astimezone(UTC).strftime("%Y%m%d%H%M%SZ").encode()),
                   *([_seq(_der_int(accuracy_seconds))] if accuracy_seconds is not None else []))
        cert = self.cert_der
        _, s, e = _tlv(cert, 0)
        tbs = _children(cert, *_children(cert, s, e)[0][1:])
        off = 1 if tbs[0][0] == 0xA0 else 0                   # [0] version, then serial, signature, issuer

        def raw(i):
            t, vs, ve = tbs[i]
            return _der(t, cert[vs:ve])
        sid = _seq(raw(off + 2), raw(off))                        # IssuerAndSerialNumber {issuer, serial}
        ess = _seq(_seq(_seq(_der(0x04, hashlib.sha256(cert).digest()))))   # SigningCertificateV2 {certs}
        attrs = [_seq(_der_oid("1.2.840.113549.1.9.3"), _set(_der_oid(OID_TSTINFO))),
                 _seq(_der_oid("1.2.840.113549.1.9.4"), _set(_der(0x04, hashlib.sha256(tst).digest()))),
                 _seq(_der_oid("1.2.840.113549.1.9.16.2.47"), _set(ess))]
        signed = _set(*attrs)
        sig = self._ssl("dgst", "-sha256", "-sign", key, binary=True, stdin=signed)
        signer = _seq(_der_int(1), sid, alg, b"\xa0" + signed[1:], _seq(_der_oid("1.2.840.10045.4.3.2")),
                      _der(0x04, sig))
        sd = _seq(_der_int(3), _set(alg), _seq(_der_oid(OID_TSTINFO), _der(0xA0, _der(0x04, tst))),
                  _der(0xA0, cert), _set(signer))
        return _seq(_seq(_der_int(0)), _seq(_der_oid(OID_SIGNED_DATA), _der(0xA0, sd)))

    def evidence(self, manifest_hash: str, gen_time: datetime, **kw) -> dict:
        return evidence_from_response(manifest_hash, self.respond(manifest_hash, gen_time, **kw))

    def other_key(self) -> str:
        """A second key the CA never certified (for a forged-signature test)."""
        self._ssl("genpkey", "-algorithm", "EC", "-pkeyopt", "ec_paramgen_curve:P-256", "-out", "rogue.key")
        return "rogue.key"


# ---------------------------------------------------------------- CLI

def main(argv=None) -> int:
    """python -m manhattan.ops.witness query    --manifest-hash H --out request.tsq
       python -m manhattan.ops.witness evidence --manifest-hash H --response r.tsr --out witness.json
       python -m manhattan.ops.witness verify   --manifest-hash H --evidence witness.json --policy policy.json

    ``query`` writes the RFC 3161 request to send to the chosen TSA (e.g. ``curl --data-binary @request.tsq -H
    'Content-Type: application/timestamp-query' URL > r.tsr``); ``evidence`` packs the reply; ``verify`` prints the
    verdict word and reason (no secrets, no outcome values)."""
    import argparse
    from .inputs import read_bytes, read_json
    ap = argparse.ArgumentParser(prog="python -m manhattan.ops.witness")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("query", "evidence", "verify"):
        p = sub.add_parser(name)
        p.add_argument("--manifest-hash", required=True)
        if name == "query":
            p.add_argument("--out", required=True)
        elif name == "evidence":
            p.add_argument("--response", required=True)
            p.add_argument("--out", required=True)
        else:
            p.add_argument("--evidence", required=True)
            p.add_argument("--policy")
    a = ap.parse_args(argv)
    if not re.fullmatch(r"[0-9a-f]{64}", a.manifest_hash):
        print("the manifest hash is 64 lower-case hex characters")
        return 2
    if a.cmd == "query":
        r = subprocess.run(["openssl", "ts", "-query", "-digest", imprint_of(a.manifest_hash), "-sha256", "-cert",
                            "-out", a.out], capture_output=True, env={"PATH": "/usr/bin:/bin",
                                                                       "OPENSSL_CONF": "/dev/null"})
        print("written" if r.returncode == 0 else "failed")
        return r.returncode
    if a.cmd == "evidence":
        Path(a.out).write_text(json.dumps(evidence_from_response(a.manifest_hash,
                                                                 read_bytes(a.response, max_bytes=MAX_RESPONSE_BYTES)),
                                          sort_keys=True) + "\n")
        print("written")
        return 0
    v = verify(read_json(a.evidence), a.manifest_hash, load_policy(a.policy), now=datetime.now(UTC))
    print(json.dumps({"verdict": v.status, "reason": v.reason,
                      "attested_utc": v.record["attested_utc"] if v.record else None}))
    return 0 if v.status == "accepted" else 1


if __name__ == "__main__":
    import sys
    sys.exit(main())
