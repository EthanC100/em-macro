"""Sealed forward outcomes: the values of a forward observation are encrypted before they exist anywhere in the
ledger (records, journal, mirror), so that neither hypothesis authors nor the owner in the freeze role can read
forward performance. Only the outcome custodian, who holds the private key, can open them (FORWARD_RECORDING_
CAMPAIGN.md section 2: "test that outcome access is denied to hypothesis authors and the owner in the freeze role").

**Who holds what.**
- **Runner (the writer):** the custodian's X25519 **public** key (``MANHATTAN_OUTCOME_PUBLIC_KEY``, a variable) and a
  32-byte pepper (``MANHATTAN_SEAL_PEPPER``, an environment secret). It can seal, never open.
- **Custodian:** the private key and a copy of the pepper. The custodian opens the outcomes only for the evaluation
  under the validated protocol.
- **Owner in the freeze role, and hypothesis authors:** neither. A ledger read shows ciphertext and identities only.

**Deterministic sealing.** The runner re-plans every past session each night, and ``manhattan.access`` recomputes
the values to check them. Sealing therefore has to be a function of its input:
- The ephemeral key and nonce are derived (HKDF-SHA256) from the pepper, the record's label and the canonical
  plaintext.
- Recomputing gives the identical ciphertext, so dedupe and ``_bound_values_ok`` work unchanged.
- Without the pepper, equal ciphertexts cannot be produced from a guessed value. With it, a guess can at most be
  confirmed, so the pepper is a secret.
- The custodian proves an opening by re-deriving the ephemeral key from the opened plaintext (``open_values``
  checks it).

Algorithms: X25519, HKDF-SHA256, ChaCha20-Poly1305 (``cryptography``). Sealing is off unless ``configure`` is
called, or ``from_env`` finds both settings: then the behaviour is the existing plaintext one.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os

VERSION = 1
_ACTIVE: dict = {}


class SealError(RuntimeError):
    pass


def _crypto():
    try:
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey, X25519PublicKey
        from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305
        from cryptography.hazmat.primitives.kdf.hkdf import HKDF
    except ImportError as e:                                  # pragma: no cover - the runner lock must carry it
        raise SealError("sealing needs the 'cryptography' package (runner lock, R06)") from e
    return hashes, serialization, X25519PrivateKey, X25519PublicKey, ChaCha20Poly1305, HKDF


def _b64(b: bytes) -> str:
    return base64.b64encode(b).decode()


def _unb64(s: str) -> bytes:
    return base64.b64decode(s.encode())


def _canon(x) -> bytes:
    return json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def _hkdf(material: bytes, info: bytes, n: int = 32) -> bytes:
    hashes, _, _, _, _, HKDF = _crypto()
    return HKDF(algorithm=hashes.SHA256(), length=n, salt=None, info=info).derive(material)


def generate_keypair() -> tuple[str, str]:
    """(private, public) X25519 keys, base64 raw bytes. The custodian runs this on their own machine."""
    _, serialization, X25519PrivateKey, _, _, _ = _crypto()
    k = X25519PrivateKey.generate()
    raw = serialization.Encoding.Raw
    priv = k.private_bytes(raw, serialization.PrivateFormat.Raw, serialization.NoEncryption())
    pub = k.public_key().public_bytes(raw, serialization.PublicFormat.Raw)
    return _b64(priv), _b64(pub)


def key_id(public_key: str) -> str:
    return hashlib.sha256(_unb64(public_key)).hexdigest()[:16]


def configure(public_key: str, pepper: str) -> None:
    """Turn sealing on in this process (the runner). ``pepper``: base64 of at least 32 random bytes."""
    _, _, _, X25519PublicKey, _, _ = _crypto()
    pk = _unb64(public_key)
    X25519PublicKey.from_public_bytes(pk)                     # refuses a malformed key
    pep = _unb64(pepper)
    if len(pep) < 32:
        raise SealError("the pepper is at least 32 random bytes")
    _ACTIVE.clear()
    _ACTIVE.update(public_key=public_key, pepper=pep)


def disable() -> None:
    _ACTIVE.clear()


def active() -> bool:
    return bool(_ACTIVE)


def from_env(env=os.environ) -> bool:
    """Configure from ``MANHATTAN_OUTCOME_PUBLIC_KEY`` and ``MANHATTAN_SEAL_PEPPER``; refuse half a configuration.
    With ``MANHATTAN_REQUIRE_SEAL=1`` (set on the recording environment) a run without sealing is refused, so a
    real recording can never start with outcomes in the clear."""
    pk, pep = env.get("MANHATTAN_OUTCOME_PUBLIC_KEY"), env.get("MANHATTAN_SEAL_PEPPER")
    if bool(pk) != bool(pep):
        raise SealError("set both MANHATTAN_OUTCOME_PUBLIC_KEY and MANHATTAN_SEAL_PEPPER, or neither")
    if pk:
        configure(pk, pep)
    if env.get("MANHATTAN_REQUIRE_SEAL") == "1" and not active():
        raise SealError("MANHATTAN_REQUIRE_SEAL=1 but outcome sealing is not configured: nothing recorded")
    return active()


def _derive(public_key: str, pepper: bytes, label: str, plaintext: bytes):
    _, serialization, X25519PrivateKey, X25519PublicKey, _, _ = _crypto()
    seed = _hkdf(pepper, b"manhattan-seal-eph|" + label.encode() + b"|" + hashlib.sha256(plaintext).digest())
    eph = X25519PrivateKey.from_private_bytes(seed)
    raw = serialization.Encoding.Raw
    eph_pub = eph.public_key().public_bytes(raw, serialization.PublicFormat.Raw)
    pub = X25519PublicKey.from_public_bytes(_unb64(public_key))
    return eph, eph_pub, pub


PAD_TO = 256          # plaintext bytes are padded to a multiple of this: equal lengths across outcomes (review R4)


def seal_values(values: dict, label: str, *, public_key: str | None = None, pepper: bytes | None = None,
                pad_to: int = PAD_TO) -> dict:
    """The sealed form of ``values``: {"sealed": {...}} with no plaintext. Deterministic in (values, label, key,
    pepper). The canonical JSON is padded with trailing spaces to a multiple of ``pad_to`` bytes (JSON ignores
    them), so the ciphertext length says nothing about the values within a bucket (review R4)."""
    _, _, _, _, ChaCha20Poly1305, _ = _crypto()
    public_key = public_key or _ACTIVE.get("public_key")
    pepper = pepper if pepper is not None else _ACTIVE.get("pepper")
    if not public_key or pepper is None:
        raise SealError("sealing is not configured")
    pt = _canon(values)
    pt += b" " * ((-len(pt)) % max(1, int(pad_to)))
    eph, eph_pub, pub = _derive(public_key, pepper, label, pt)
    shared = eph.exchange(pub)
    key = _hkdf(shared, b"manhattan-seal-key|" + eph_pub + _unb64(public_key))
    nonce = _hkdf(shared, b"manhattan-seal-nonce|" + eph_pub, 12)
    aad = _canon({"v": VERSION, "label": label, "key_id": key_id(public_key)})
    ct = ChaCha20Poly1305(key).encrypt(nonce, pt, aad)
    return {"sealed": {"v": VERSION, "key_id": key_id(public_key), "label": label, "eph": _b64(eph_pub),
                       "ct": _b64(ct)}}


def digest(obj) -> str:
    """A public digest of sealed content: HMAC-SHA256 under the pepper, so a guess cannot be confirmed without the
    runner's secret (review R5). Needs sealing configured."""
    import hmac
    pep = _ACTIVE.get("pepper")
    if pep is None:
        raise SealError("sealing is not configured")
    return hmac.new(pep, _canon(obj), hashlib.sha256).hexdigest()


def maybe_seal(values: dict, label: str) -> dict:
    """``values`` unchanged when sealing is off; else their sealed form (``manhattan.access.observation_values``)."""
    return seal_values(values, label) if active() else values


def open_values(sealed: dict, private_key: str, pepper: str | bytes) -> dict:
    """The custodian's opening: decrypt, then prove the ciphertext is the deterministic sealing of this plaintext
    (the ephemeral key re-derives from it). Raises ``SealError`` on a wrong key or a forged record."""
    _, serialization, X25519PrivateKey, _, ChaCha20Poly1305, _ = _crypto()
    from cryptography.exceptions import InvalidTag
    s = sealed["sealed"] if "sealed" in sealed else sealed
    k = X25519PrivateKey.from_private_bytes(_unb64(private_key))
    pub = _b64(k.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw))
    if key_id(pub) != s["key_id"]:
        raise SealError("this private key is not the one the outcomes were sealed to")
    from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PublicKey
    eph_pub = _unb64(s["eph"])
    shared = k.exchange(X25519PublicKey.from_public_bytes(eph_pub))
    key = _hkdf(shared, b"manhattan-seal-key|" + eph_pub + _unb64(pub))
    nonce = _hkdf(shared, b"manhattan-seal-nonce|" + eph_pub, 12)
    aad = _canon({"v": s["v"], "label": s["label"], "key_id": s["key_id"]})
    try:
        pt = ChaCha20Poly1305(key).decrypt(nonce, _unb64(s["ct"]), aad)
    except InvalidTag as e:
        raise SealError("the sealed outcome does not decrypt (wrong key or altered record)") from e
    pep = pepper if isinstance(pepper, bytes) else _unb64(pepper)
    _, eph_pub2, _ = _derive(pub, pep, s["label"], pt)
    if eph_pub2 != eph_pub:
        raise SealError("the sealed outcome is not the deterministic sealing of its plaintext")
    return json.loads(pt)
