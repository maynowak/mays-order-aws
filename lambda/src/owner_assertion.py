"""RIS-MO-OWNER/1 verification primitives (stdlib-only RS256/JWK subset)."""
from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import time
from typing import Any, Dict, Mapping

from errors import unauthorized_error, validation_error

SCHEMA = "RIS-MO-OWNER/1"
MAX_ASSERTION_LIFETIME = 120
_B64URL = re.compile(r"^[A-Za-z0-9_-]+$")
_SHA256_DIGEST_INFO = bytes.fromhex("3031300d060960864801650304020105000420")


def _b64decode(value: str) -> bytes:
    if not isinstance(value, str) or not _B64URL.fullmatch(value):
        raise ValueError("invalid base64url")
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def canonical_request_digest(operation: str, body: Mapping[str, Any]) -> str:
    """Hash exact versioned semantic request bytes; no implicit field omission."""
    envelope = {"schema": SCHEMA, "operation": operation, "body": body}
    encoded = json.dumps(envelope, sort_keys=True, separators=(",", ":"),
                         ensure_ascii=False, allow_nan=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _verify_rs256(signing_input: bytes, signature: bytes, jwk: Mapping[str, str]) -> bool:
    if jwk.get("kty") != "RSA" or jwk.get("alg") != "RS256" or jwk.get("use", "sig") != "sig":
        return False
    n, e = int.from_bytes(_b64decode(jwk["n"]), "big"), int.from_bytes(_b64decode(jwk["e"]), "big")
    size = (n.bit_length() + 7) // 8
    if size < 256 or len(signature) != size:
        return False
    encoded = pow(int.from_bytes(signature, "big"), e, n).to_bytes(size, "big")
    digest_info = _SHA256_DIGEST_INFO + hashlib.sha256(signing_input).digest()
    padding_size = size - len(digest_info) - 3
    expected = b"\x00\x01" + b"\xff" * padding_size + b"\x00" + digest_info
    return padding_size >= 8 and encoded == expected


def verify_assertion(token: str, *, operation: str, body: Mapping[str, Any],
                     path_order_id: str | None = None, now: int | None = None) -> Dict[str, Any]:
    """Verify detached-in-effect compact signed assertion and exact request binding."""
    try:
        head, payload_part, signature_part = token.split(".")
        header = json.loads(_b64decode(head))
        claims = json.loads(_b64decode(payload_part))
        if header != {"alg": "RS256", "kid": header.get("kid"), "typ": "JWT"}:
            raise ValueError("unsupported header")
        kid = header.get("kid")
        keys = json.loads(os.environ["RIS_OWNER_PUBLIC_JWKS"])
        matches = [key for key in keys["keys"] if key.get("kid") == kid]
        if len(matches) != 1 or "d" in matches[0]:
            raise ValueError("unknown, ambiguous, or private verification key")
        jwk = matches[0]
        if not _verify_rs256(f"{head}.{payload_part}".encode("ascii"),
                             _b64decode(signature_part), jwk):
            raise ValueError("signature mismatch")
        if claims.get("schema") != SCHEMA:
            raise ValueError("schema mismatch")
        if claims.get("resolverVersion") != "RIS-MO-RESOLVER/1":
            raise ValueError("unsupported resolver version")
        if claims.get("iss") != os.environ["RIS_OWNER_ISSUER"]:
            raise ValueError("issuer mismatch")
        if claims.get("aud") != os.environ["RIS_OWNER_AUDIENCE"]:
            raise ValueError("audience mismatch")
        instant = int(time.time()) if now is None else now
        issued, not_before, expires = (claims["iat"], claims["nbf"], claims["exp"])
        if not all(type(value) is int for value in (issued, not_before, expires)):
            raise ValueError("invalid time claims")
        if issued > instant + 5 or not_before > instant + 5 or expires <= instant or expires - issued > MAX_ASSERTION_LIFETIME:
            raise ValueError("assertion expired or outside lifetime")
        expected = {
            "operation": operation,
            "requestDigest": canonical_request_digest(operation, body),
        }
        if any(claims.get(key) != value for key, value in expected.items()):
            raise ValueError("request binding mismatch")
        if path_order_id and claims.get("orderId") != path_order_id:
            raise ValueError("order binding mismatch")
        for name in ("ownerId", "consumerId", "tenantId", "actorId", "orderId",
                     "workId", "idempotencyKey", "jti"):
            value = claims.get(name)
            if not isinstance(value, str) or not value or len(value) > 512:
                raise ValueError(f"missing {name}")
        if claims.get("actorType") != "service" or claims.get("ownerType") != "user":
            raise ValueError("unsupported owner/actor types")
        return claims
    except Exception as exc:
        raise unauthorized_error("Invalid RIS-MO-OWNER/1 assertion") from exc


def synthetic_jwk_sign(claims: Mapping[str, Any], private_jwk: Mapping[str, str]) -> str:
    """Test-only deterministic helper; private material must never be deployed."""
    header = {"alg": "RS256", "kid": private_jwk["kid"], "typ": "JWT"}
    encode = lambda value: base64.urlsafe_b64encode(json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
        allow_nan=False).encode()).rstrip(b"=").decode()
    first, second = encode(header), encode(dict(claims))
    signing_input = f"{first}.{second}".encode("ascii")
    n, d = int.from_bytes(_b64decode(private_jwk["n"]), "big"), int.from_bytes(_b64decode(private_jwk["d"]), "big")
    size = (n.bit_length() + 7) // 8
    digest_info = _SHA256_DIGEST_INFO + hashlib.sha256(signing_input).digest()
    padding_size = size - len(digest_info) - 3
    encoded = b"\x00\x01" + b"\xff" * padding_size + b"\x00" + digest_info
    signature = pow(int.from_bytes(encoded, "big"), d, n).to_bytes(size, "big")
    return f"{first}.{second}.{base64.urlsafe_b64encode(signature).rstrip(b'=').decode()}"
