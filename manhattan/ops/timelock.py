"""Time-locked outcome custody (prototype): the private key that opens the sealed forward outcomes
(``manhattan.ops.seal``) is encrypted to a future drand round, so nobody can open the outcomes before a fixed date,
Ethan included, and anyone holding the ledger can after it.

**Design.** Per-value sealing does not change: values are sealed deterministically to an X25519 public key, so
dedupe and ``manhattan.access`` checks are unaffected. What changes is who holds the private key. A one-off key
ceremony:
1. generates the recording keypair;
2. time-locks the private key with tlock to round R, the first round after the evaluation date;
3. optionally escrows a copy to a custodian (the hybrid);
4. publishes the public key and the envelope;
5. wipes the private key.

Opening after R: fetch round R's beacon signature, unlock the private key, then ``seal.open_values``.

**tlock** (Gailly, Melissaris and Romailler 2023; drand/tlock, the ``tle`` CLI): identity-based encryption to the
League of Entropy's threshold BLS beacon. The ciphertext for round R can be decrypted only with R's signature,
which the network publishes at R's time. Chain: quicknet (unchained, 3-second rounds, BLS12-381 G1 signatures).
Its hash ``52db9ba7...e971`` is the ``tle`` default. Genesis and period: verify with
``https://api.drand.sh/<hash>/info`` before the ceremony.

The real provider shells out to ``tle`` (Go; ``go install github.com/drand/tlock/cmd/tle@latest``) at the ceremony
and at opening only: the nightly runner never needs it. Tests use ``FakeBeacon`` (no network).
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import math
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

QUICKNET_HASH = "52db9ba70e0cc0f6eaf7803dd07447a1f5477735fd3f661792ba94600c84e971"
QUICKNET_GENESIS = 1692803367          # UNVERIFIED here: check /info before the ceremony
QUICKNET_PERIOD = 3


class TimelockError(RuntimeError):
    pass


def round_at(t: datetime, *, genesis: int = QUICKNET_GENESIS, period: int = QUICKNET_PERIOD) -> int:
    """The first round whose time is at or after ``t`` (rounds start at 1 at genesis). ``t`` must carry its time
    zone: a naive time would be read in the machine's local zone (review R10)."""
    if t.tzinfo is None or t.utcoffset() is None:
        raise TimelockError("the opening time needs an explicit time zone")
    s = t.astimezone(timezone.utc).timestamp()
    if s <= genesis:
        return 1
    return int(math.ceil((s - genesis) / period)) + 1


def round_time(r: int, *, genesis: int = QUICKNET_GENESIS, period: int = QUICKNET_PERIOD) -> datetime:
    return datetime.fromtimestamp(genesis + (r - 1) * period, tz=timezone.utc)


class TleProvider:
    """drand/tlock through the ``tle`` CLI (flags as documented for tlock v1.x; check ``tle --help``)."""
    name = "tlock-quicknet"

    def __init__(self, exe: str = "tle", chain: str = QUICKNET_HASH, endpoint: str = "https://api.drand.sh/"):
        self.exe, self.chain, self.endpoint = exe, chain, endpoint

    def _need(self):
        if shutil.which(self.exe) is None:
            raise TimelockError("the tlock CLI 'tle' is not installed (go install github.com/drand/tlock/cmd/tle@latest)")

    def lock(self, secret: bytes, rnd: int) -> bytes:
        """The secret goes to ``tle`` on stdin and never touches the disk (review R9); only the ciphertext does."""
        self._need()
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "out"
            subprocess.run([self.exe, f"-n={self.endpoint}", f"-c={self.chain}", f"-r={rnd}", "-a", f"-o={out}"],
                           input=secret, check=True, capture_output=True, timeout=120)
            return out.read_bytes()

    def info(self) -> dict:
        """The chain's ``/info`` (genesis_time, period, hash), checked by the ceremony (review R10)."""
        import json as _json
        import urllib.request
        with urllib.request.urlopen(f"{self.endpoint.rstrip('/')}/{self.chain}/info", timeout=30) as r:
            return _json.loads(r.read().decode())

    def unlock(self, blob: bytes, rnd: int) -> bytes:
        self._need()
        with tempfile.TemporaryDirectory() as d:
            src, out = Path(d) / "in", Path(d) / "out"
            src.write_bytes(blob)
            p = subprocess.run([self.exe, "-d", f"-n={self.endpoint}", f"-o={out}", str(src)], capture_output=True,
                               timeout=120)
            if p.returncode != 0 or not out.exists():
                raise TimelockError("tle could not decrypt: the round is not reached yet, or the network is down")
            return out.read_bytes()


class FakeBeacon:
    """A beacon stand-in for tests: round R's 'signature' exists only once the fake clock reaches R's time. It
    holds a master secret to encrypt (real tlock needs none), which is the only liberty taken: the property tested
    is that unlocking needs the round's signature."""
    name = "fake-beacon"

    def __init__(self, master: bytes, now: datetime, *, genesis: int = QUICKNET_GENESIS, period: int = QUICKNET_PERIOD):
        self.master, self.now, self.genesis, self.period = master, now, genesis, period
        self.halted_from: int | None = None          # a network that stops producing rounds from this one on

    def signature(self, rnd: int) -> bytes:
        if round_time(rnd, genesis=self.genesis, period=self.period) > self.now:
            raise TimelockError(f"round {rnd} is in the future")
        if self.halted_from is not None and rnd >= self.halted_from:
            raise TimelockError(f"round {rnd} was never produced (network halted)")
        return hmac.new(self.master, str(rnd).encode(), hashlib.sha256).digest()

    def _stream(self, sig: bytes, n: int) -> bytes:
        out, k = b"", 0
        while len(out) < n:
            out += hashlib.sha256(sig + k.to_bytes(4, "big")).digest()
            k += 1
        return out[:n]

    def lock(self, secret: bytes, rnd: int) -> bytes:
        sig = hmac.new(self.master, str(rnd).encode(), hashlib.sha256).digest()
        body = bytes(a ^ b for a, b in zip(secret, self._stream(sig, len(secret))))
        tag = hmac.new(sig, body, hashlib.sha256).digest()[:16]
        return base64.b64encode(tag + body)

    def unlock(self, blob: bytes, rnd: int) -> bytes:
        sig = self.signature(rnd)
        raw = base64.b64decode(blob)
        tag, body = raw[:16], raw[16:]
        if not hmac.compare_digest(tag, hmac.new(sig, body, hashlib.sha256).digest()[:16]):
            raise TimelockError("the time-locked key does not open with this round's signature")
        return bytes(a ^ b for a, b in zip(body, self._stream(sig, len(body))))


@dataclass
class Envelope:
    """What the key ceremony publishes: everything needed to open the outcomes after ``round``, and nothing that
    opens them before it."""
    public_key: str
    key_id: str
    round: int
    opens_at_utc: str
    provider: str
    chain: str
    locked_private_key: str          # base64 of the provider's ciphertext
    escrow: dict                     # custodian name -> base64 ciphertext of the private key (the hybrid), or {}

    def to_json(self) -> str:
        return json.dumps(self.__dict__, sort_keys=True, indent=1)

    @classmethod
    def from_json(cls, text: str) -> "Envelope":
        return cls(**json.loads(text))


def ceremony(provider, opens_at: datetime, *, escrow: dict | None = None, genesis: int = QUICKNET_GENESIS,
             period: int = QUICKNET_PERIOD) -> Envelope:
    """Generate the recording keypair, time-lock its private key to the first round at or after ``opens_at``, and
    escrow it to ``escrow`` ({custodian: callable(bytes) -> bytes}, e.g. age to the custodian's key). The private
    key is never returned and is dropped when this function ends: nobody holds it before the round."""
    from . import seal
    if hasattr(provider, "info"):                                     # the real network: check its parameters
        info = provider.info()
        got = (int(info.get("genesis_time", -1)), int(info.get("period", -1)), info.get("hash"))
        if got != (genesis, period, getattr(provider, "chain", QUICKNET_HASH)):
            raise TimelockError(f"the chain's /info {got} is not the constants ({genesis}, {period}): refused")
    rnd = round_at(opens_at, genesis=genesis, period=period)          # refuses a naive time before any key exists
    priv, pub = seal.generate_keypair()
    locked = provider.lock(priv.encode(), rnd)
    esc = {name: base64.b64encode(fn(priv.encode())).decode() for name, fn in (escrow or {}).items()}
    env = Envelope(public_key=pub, key_id=seal.key_id(pub), round=rnd,
                   opens_at_utc=round_time(rnd, genesis=genesis, period=period).isoformat(), provider=provider.name,
                   chain=getattr(provider, "chain", QUICKNET_HASH),
                   locked_private_key=base64.b64encode(locked).decode(), escrow=esc)
    del priv
    return env


def unlock_private_key(env: Envelope, provider) -> str:
    """The recording private key, once ``env.round`` has been published (``TimelockError`` before)."""
    from . import seal
    priv = provider.unlock(base64.b64decode(env.locked_private_key), env.round).decode()
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey
    k = X25519PrivateKey.from_private_bytes(base64.b64decode(priv))
    pub = base64.b64encode(k.public_key().public_bytes(serialization.Encoding.Raw,
                                                      serialization.PublicFormat.Raw)).decode()
    if seal.key_id(pub) != env.key_id:
        raise TimelockError("the unlocked key is not the envelope's")
    return priv
