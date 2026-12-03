"""Verification of RIS-MO-OWNER/1 assertions for delegated order creation."""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import re
import time
from typing import Any, Mapping

SCHEMA = "RIS-MO-OWNER/1"
_DIGEST_INFO_PREFIX = bytes.fromhex("3031300d060960864801650304020105000420")
_B64URL_RE = re.compile(r"^[A-Za-z0-9_-]+$")


class AssertionError(ValueError):
    """An owner assertion is missing, malformed, untrusted, or mis-bound."""


def canonical_request_digest(operation: str, body: Mapping[str, Any]) -> str:
    envelope = {"schema": SCHEMA, "operation": operation, "body": body}
    wire = json.dumps(envelope, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")
    return hashlib.sha256(wire).hexdigest()


def _decode_segment(value: str) -> bytes:
    if not isinstance(value, str) or not _B64URL_RE.fullmatch(value):
        raise AssertionError("Malformed assertion encoding")
    try:
        return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))
    except (ValueError, TypeError) as exc:
        raise AssertionError("Malformed assertion encoding") from exc


def _uint(value: Any, field: str) -> int:
    if not isinstance(value, str) or not value:
        raise AssertionError(f"Invalid signing key {field}")
    try:
        raw = _decode_segment(value)
    except AssertionError as exc:
        raise AssertionError(f"Invalid signing key {field}") from exc
    return int.from_bytes(raw, "big")


def _verify_rs256(signing_input: bytes, signature: bytes,
                  jwk: Mapping[str, Any]) -> None:
    if jwk.get("kty") != "RSA" or jwk.get("alg") != "RS256":
        raise AssertionError("Unsupported signing key")
    modulus, exponent = _uint(jwk.get("n"), "n"), _uint(jwk.get("e"), "e")
    size = (modulus.bit_length() + 7) // 8
    if size < 256 or len(signature) != size or exponent < 3:
        raise AssertionError("Invalid signing key or signature")
    signed_value = int.from_bytes(signature, "big")
    if signed_value >= modulus:
        raise AssertionError("Invalid signature")
    encoded = pow(signed_value, exponent, modulus).to_bytes(size, "big")
    digest_info = _DIGEST_INFO_PREFIX + hashlib.sha256(signing_input).digest()
    padding_size = size - len(digest_info) - 3
    expected = b"\x00\x01" + b"\xff" * padding_size + b"\x00" + digest_info
    if padding_size < 8 or not hmac.compare_digest(encoded, expected):
        raise AssertionError("Invalid signature")


def _trusted_keys() -> tuple[str, str, dict[str, Mapping[str, Any]]]:
    issuer = os.environ.get("RIS_OWNER_ISSUER")
    audience = os.environ.get("RIS_OWNER_AUDIENCE")
    encoded = os.environ.get("RIS_OWNER_PUBLIC_JWKS")
    if not issuer or not audience or not encoded:
        raise AssertionError("Owner assertion verification is not configured")
    try:
        document = json.loads(encoded)
        keys = document["keys"]
        if not isinstance(keys, list):
            raise ValueError("keys is not a list")
        selected = {key["kid"]: key for key in keys
                    if isinstance(key, dict) and isinstance(key.get("kid"), str)
                    and key.get("use", "sig") == "sig"
                    and not any(field in key for field in
                                ("d", "p", "q", "dp", "dq", "qi", "oth"))}
    except (TypeError, ValueError, KeyError) as exc:
        raise AssertionError("Invalid trusted signing-key configuration") from exc
    if not selected:
        raise AssertionError("No trusted signing keys are configured")
    return issuer, audience, selected


def verify_assertion(assertion: str, *, operation: str,
                     body: Mapping[str, Any], path_order_id: str | None = None,
                     method: str | None = None, path: str | None = None,
                     require_actual_request: bool = False,
                     now: int | None = None) -> dict[str, Any]:
    """Verify signature, trust, validity, and exact request binding.

    ``method`` and ``path`` are supplied from the actual gateway event. Defaults
    keep the public verifier compatible with the RIS cross-repository contract
    test; the HTTP handler always supplies both explicitly.
    """
    issuer, audience, keys = _trusted_keys()
    if not isinstance(assertion, str) or len(assertion) > 32768:
        raise AssertionError("Missing or oversized owner assertion")
    parts = assertion.split(".")
    if len(parts) != 3:
        raise AssertionError("Malformed owner assertion")
    try:
        header = json.loads(_decode_segment(parts[0]))
        claims = json.loads(_decode_segment(parts[1]))
        signature = _decode_segment(parts[2])
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise AssertionError("Malformed owner assertion") from exc
    if not isinstance(header, dict) or not isinstance(claims, dict):
        raise AssertionError("Malformed owner assertion")
    if (header.get("alg") != "RS256" or header.get("typ") != "JWT"
            or set(header) != {"alg", "kid", "typ"}):
        raise AssertionError("Unsupported assertion algorithm or type")
    key = keys.get(header.get("kid"))
    if key is None:
        raise AssertionError("Untrusted signing key")
    _verify_rs256(f"{parts[0]}.{parts[1]}".encode("ascii"), signature, key)

    required = (
        "schema", "iss", "aud", "ownerType", "ownerId", "consumerId",
        "tenantId", "actorType", "actorId", "operation", "orderId",
        "workId", "idempotencyKey", "requestDigest", "resolverVersion",
        "iat", "nbf", "exp", "jti",
    )
    if any(field not in claims for field in required):
        raise AssertionError("Required assertion claim is missing")
    for field in ("ownerId", "consumerId", "tenantId", "actorId", "orderId",
                  "workId", "idempotencyKey", "requestDigest", "resolverVersion",
                  "jti"):
        if not isinstance(claims[field], str) or not claims[field]:
            raise AssertionError(f"Invalid assertion claim: {field}")
    if claims["schema"] != SCHEMA or claims["iss"] != issuer:
        raise AssertionError("Assertion issuer or schema mismatch")
    audiences = claims["aud"] if isinstance(claims["aud"], list) else [claims["aud"]]
    if audience not in audiences:
        raise AssertionError("Assertion audience mismatch")
    if claims["ownerType"] != "user" or claims["actorType"] != "service":
        raise AssertionError("Unsupported owner or actor type")
    instant = int(time.time()) if now is None else now
    for field in ("iat", "nbf", "exp"):
        if not isinstance(claims[field], int) or isinstance(claims[field], bool):
            raise AssertionError(f"Invalid assertion claim: {field}")
    if claims["iat"] > instant or claims["nbf"] > instant or claims["exp"] <= instant:
        raise AssertionError("Owner assertion is not currently valid")
    if claims["exp"] <= claims["iat"] or claims["exp"] - claims["iat"] > 120:
        raise AssertionError("Invalid assertion lifetime")

    actual_operation = f"{method} {path}" if method and path else operation
    if require_actual_request and (not method or not path):
        raise AssertionError("Actual HTTP method and path are required")
    if operation != actual_operation or claims["operation"] != actual_operation:
        raise AssertionError("Assertion operation mismatch")
    if path_order_id is not None and claims["orderId"] != path_order_id:
        raise AssertionError("Assertion order path mismatch")
    if not isinstance(body, Mapping):
        raise AssertionError("Request body must be an object")
    try:
        digest = canonical_request_digest(actual_operation, body)
    except (TypeError, ValueError) as exc:
        raise AssertionError("Request body cannot be canonically encoded") from exc
    if claims["requestDigest"] != digest:
        raise AssertionError("Assertion request digest mismatch")
    return claims


__all__ = ["AssertionError", "canonical_request_digest", "verify_assertion"]
