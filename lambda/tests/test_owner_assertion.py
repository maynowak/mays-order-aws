import base64
import json
import os
import pathlib
import threading
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace
from unittest.mock import Mock, patch

from errors import OrderError
from identity import OwnerIdentity
import index
from order_service import create_order_service
from owner_assertion import AssertionError, canonical_request_digest, verify_assertion

ROOT = pathlib.Path(__file__).resolve().parents[1]
PRIVATE_KEY = json.loads((pathlib.Path(__file__).parent / "fixtures" /
                         "ris-mo-owner-test-key.json").read_text())
PUBLIC_KEY = {key: value for key, value in PRIVATE_KEY.items() if key != "d"}
BODY = {
    "customer": {"name": "Synthetic", "email": "synthetic@example.test"},
    "items": [{"sku": "synthetic", "quantity": 1, "unitPrice": 2}],
    "currency": "EUR",
}
ISSUER = "https://cognito.synthetic/issuer"
CLIENT_ID = "synthetic-client"
CONSUMER_ID = "cognito:cognito.synthetic/issuer#synthetic-client"
OWNER_ID = "synthetic-provider-owner"
NOW = 1040
OPERATION = "POST /delegated/orders"


def _b64(value):
    return base64.urlsafe_b64encode(value).rstrip(b"=").decode("ascii")


def _decode(value):
    return int.from_bytes(base64.urlsafe_b64decode(
        value + "=" * (-len(value) % 4)), "big")


def make_assertion(_header_overrides=None, **overrides):
    instant = overrides.pop("_now", NOW)
    claims = {
        "schema": "RIS-MO-OWNER/1", "iss": "ris-test", "aud": "mays-test",
        "ownerType": "user", "ownerId": OWNER_ID, "consumerId": CONSUMER_ID,
        "tenantId": "tenant-synthetic", "actorType": "service",
        "actorId": "ris-worker-test", "operation": OPERATION,
        "orderId": "ord_synthetic01", "workId": "work-synthetic-01",
        "idempotencyKey": "idem-01",
        "requestDigest": canonical_request_digest(OPERATION, BODY),
        "resolverVersion": "RIS-MO-RESOLVER/1", "iat": instant, "nbf": instant,
        "exp": instant + 90, "jti": "synthetic-nonce-01",
    }
    claims.update(overrides)
    header = {"alg": "RS256", "kid": PRIVATE_KEY["kid"], "typ": "JWT"}
    header.update(_header_overrides or {})
    signing_input = f"{_b64(json.dumps(header, separators=(',', ':')).encode())}." \
        f"{_b64(json.dumps(claims, sort_keys=True, separators=(',', ':')).encode())}"
    n, d = _decode(PRIVATE_KEY["n"]), _decode(PRIVATE_KEY["d"])
    size = (n.bit_length() + 7) // 8
    digest_info = bytes.fromhex("3031300d060960864801650304020105000420")
    import hashlib
    digest_info += hashlib.sha256(signing_input.encode("ascii")).digest()
    pad = size - len(digest_info) - 3
    encoded = b"\x00\x01" + b"\xff" * pad + b"\x00" + digest_info
    signature = pow(int.from_bytes(encoded, "big"), d, n).to_bytes(size, "big")
    return f"{signing_input}.{_b64(signature)}"


def env():
    return {
        "RIS_OWNER_PUBLIC_JWKS": json.dumps({"keys": [PUBLIC_KEY]}),
        "RIS_OWNER_ISSUER": "ris-test", "RIS_OWNER_AUDIENCE": "mays-test",
    }


def decode_attribute(value):
    if "S" in value:
        return value["S"]
    if "N" in value:
        number = value["N"]
        return int(number) if "." not in number else float(number)
    if "BOOL" in value:
        return value["BOOL"]
    if "NULL" in value:
        return None
    if "M" in value:
        return {key: decode_attribute(item) for key, item in value["M"].items()}
    if "L" in value:
        return [decode_attribute(item) for item in value["L"]]
    raise AssertionError(value)


class AtomicTable:
    """In-memory model of DynamoDB's atomic TransactWriteItems conditions."""
    def __init__(self):
        self.items = {}
        self.lock = threading.Lock()
        self.fail_after_commit = False
        self.meta = SimpleNamespace(client=SimpleNamespace(
            transact_write_items=self.transact_write_items))

    def get_item(self, *, Key, ConsistentRead=False):
        with self.lock:
            value = self.items.get((Key["pk"], Key["sk"]))
            return {"Item": dict(value)} if value else {}

    def transact_write_items(self, *, TransactItems):
        with self.lock:
            writes = []
            for operation in TransactItems:
                put = operation["Put"]
                item = {key: decode_attribute(value)
                        for key, value in put["Item"].items()}
                key = (item["pk"], item["sk"])
                if key in self.items:
                    raise RuntimeError("ConditionalCheckFailed")
                writes.append((key, item))
            self.items.update(writes)
            if self.fail_after_commit:
                self.fail_after_commit = False
                raise TimeoutError("simulated response loss after commit")


SERVICE_IDENTITY = OwnerIdentity(issuer=ISSUER, subject="ris-service-sub",
                                 client_id=CLIENT_ID)


class TestAssertionVerifier(unittest.TestCase):
    def test_accepts_ris_v1_and_binds_actual_method_path_and_body(self):
        with patch.dict(os.environ, env()):
            claims = verify_assertion(
                make_assertion(), operation=OPERATION, body=BODY,
                method="POST", path="/delegated/orders", now=NOW,
            )
        self.assertEqual(claims["ownerId"], OWNER_ID)
        self.assertEqual(claims["consumerId"], CONSUMER_ID)
        self.assertNotIn("sub", claims)

    def test_rejects_missing_or_untrusted_signer_and_bad_signature(self):
        token = make_assertion()
        head, payload, signature = token.split(".")
        with patch.dict(os.environ, env()):
            with self.assertRaises(AssertionError):
                verify_assertion(None, operation=OPERATION, body=BODY, now=NOW)
            with self.assertRaises(AssertionError):
                verify_assertion(f"{head}.{payload}.A{signature[1:]}",
                                 operation=OPERATION, body=BODY, now=NOW)
            bad_kid = make_assertion(_header_overrides={"kid": "untrusted-key"})
            with self.assertRaises(AssertionError):
                verify_assertion(bad_kid, operation=OPERATION, body=BODY,
                                 method="POST", path="/delegated/orders", now=NOW)

    def test_rejects_claim_expiry_issuer_audience_and_binding_mismatches(self):
        cases = [
            (make_assertion(exp=NOW), OPERATION, BODY, "POST", "/delegated/orders", NOW),
            (make_assertion(iss="untrusted"), OPERATION, BODY, "POST", "/delegated/orders", NOW),
            (make_assertion(aud="other"), OPERATION, BODY, "POST", "/delegated/orders", NOW),
            (make_assertion(), "POST /other", BODY, "POST", "/other", NOW),
            (make_assertion(), OPERATION, {**BODY, "currency": "USD"}, "POST", "/delegated/orders", NOW),
            (make_assertion(), OPERATION, BODY, "PUT", "/delegated/orders", NOW),
        ]
        with patch.dict(os.environ, env()):
            for token, operation, body, method, path, now in cases:
                with self.subTest(operation=operation, method=method, now=now):
                    with self.assertRaises(AssertionError):
                        verify_assertion(token, operation=operation, body=body,
                                         method=method, path=path, now=now)

    def test_missing_verification_configuration_fails_closed(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(AssertionError):
                verify_assertion(make_assertion(), operation=OPERATION,
                                 body=BODY, now=NOW)

    def test_requires_public_key_material_and_actual_http_binding_when_requested(self):
        private_jwks = json.dumps({"keys": [PRIVATE_KEY]})
        with patch.dict(os.environ, {**env(), "RIS_OWNER_PUBLIC_JWKS": private_jwks}):
            with self.assertRaises(AssertionError):
                verify_assertion(make_assertion(), operation=OPERATION,
                                 body=BODY, now=NOW)
        with patch.dict(os.environ, env()):
            with self.assertRaises(AssertionError):
                verify_assertion(make_assertion(), operation=OPERATION,
                                 body=BODY, require_actual_request=True, now=NOW)


class TestDelegatedOrderIdempotency(unittest.TestCase):
    def setUp(self):
        self.table = AtomicTable()
        self.service = create_order_service("orders", client=self.table)
        self.claims = {
            "orderId": "ord_synthetic01", "idempotencyKey": "idem-01",
            "ownerId": OWNER_ID, "consumerId": CONSUMER_ID,
            "tenantId": "tenant-synthetic", "operation": OPERATION,
            "requestDigest": canonical_request_digest(OPERATION, BODY),
        }

    def create(self, claims=None, body=None, identity=SERVICE_IDENTITY):
        return self.service.create_delegated_order(
            BODY if body is None else body, identity,
            self.claims if claims is None else claims)

    def test_concurrent_identical_requests_return_one_original_order(self):
        with ThreadPoolExecutor(max_workers=12) as pool:
            results = list(pool.map(lambda _: self.create(), range(24)))
        self.assertEqual(len({result["orderId"] for result in results}), 1)
        self.assertEqual(len([key for key in self.table.items
                             if key[0].startswith("IDEMPOTENCY#")]), 1)
        self.assertEqual(len([key for key in self.table.items
                             if key[0].startswith("ord_")]), 1)
        stored = next(item for item in self.table.items.values()
                      if item.get("orderId") == "ord_synthetic01")
        self.assertEqual(stored["ownerId"], OWNER_ID)
        self.assertEqual(stored["consumerId"], CONSUMER_ID)
        self.assertEqual(stored["tenantId"], "tenant-synthetic")

    def test_same_key_with_changed_digest_owner_consumer_or_tenant_conflicts(self):
        variants = [
            {**self.claims, "ownerId": "foreign-owner"},
            {**self.claims, "consumerId": OwnerIdentity(
                issuer=ISSUER, subject="other-service", client_id="other-client").consumer_id},
            {**self.claims, "tenantId": "foreign-tenant"},
            {**self.claims, "orderId": "ord_other"},
        ]
        self.create()
        for variant in variants:
            with self.subTest(variant=variant):
                identity = (OwnerIdentity(issuer=ISSUER, subject="other-service",
                                          client_id="other-client")
                            if variant["consumerId"] != self.claims["consumerId"]
                            else SERVICE_IDENTITY)
                with self.assertRaises(OrderError) as ctx:
                    self.create(claims=variant, identity=identity)
                self.assertEqual(ctx.exception.code, "IDEMPOTENCY_CONFLICT")
        changed_body = {**BODY, "currency": "USD"}
        changed = {**self.claims,
                   "requestDigest": canonical_request_digest(OPERATION, changed_body)}
        with self.assertRaises(OrderError) as ctx:
            self.create(claims=changed, body=changed_body)
        self.assertEqual(ctx.exception.code, "IDEMPOTENCY_CONFLICT")
        altered_order = {**self.claims, "orderId": "ord_other"}
        with self.assertRaises(OrderError) as ctx:
            self.create(claims=altered_order)
        self.assertEqual(ctx.exception.code, "IDEMPOTENCY_CONFLICT")
        self.assertNotIn(("ord_ord_other", "#ORDER"), self.table.items)
        self.assertEqual(len(self.table.items), 2)

    def test_transaction_response_loss_and_partial_failure_retry_are_atomic(self):
        self.table.fail_after_commit = True
        first = self.create()
        second = self.create()
        self.assertEqual(first, second)
        self.assertEqual(len(self.table.items), 2)

    def test_existing_legacy_order_without_binding_is_not_overwritten(self):
        key = ("ord_ord_synthetic01", "#ORDER")
        self.table.items[key] = {"pk": key[0], "sk": key[1],
                                 "orderId": "ord_synthetic01",
                                 "status": "PENDING", "legacy": True}
        with self.assertRaises(Exception):
            self.create()
        self.assertTrue(self.table.items[key]["legacy"])
        self.assertEqual(len(self.table.items), 1)


class TestDelegatedOrderRoute(unittest.TestCase):
    def test_handler_binds_verified_service_identity_and_actual_http_request(self):
        captured = {}

        class FakeService:
            def create_delegated_order(self, body, identity, claims):
                captured.update(body=body, identity=identity, claims=claims)
                return {"orderId": claims["orderId"], "status": "PENDING"}

        token = make_assertion(_now=int(time.time()))
        envvars = {
            **env(), "ORDERS_TABLE": "orders",
            "ORDERS_COGNITO_ISSUER": ISSUER,
            "ORDERS_COGNITO_CLIENT_ID": CLIENT_ID,
        }
        event = {
            "routeKey": OPERATION,
            "headers": {"X-RIS-Owner-Assertion": token},
            "body": json.dumps(BODY),
            "requestContext": {"http": {"method": "POST",
                                           "path": "/delegated/orders"}},
        }
        with patch.dict(os.environ, envvars), \
             patch("index.create_order_service", return_value=FakeService()), \
             patch("index.extract_identity", return_value=SERVICE_IDENTITY):
            response = index.handler(event, None)
        self.assertEqual(response["statusCode"], 201)
        self.assertEqual(captured["claims"]["ownerId"], OWNER_ID)
        self.assertEqual(captured["claims"]["consumerId"], CONSUMER_ID)

    def test_handler_rejects_consumer_mismatch_and_missing_assertion(self):
        envvars = {
            **env(), "ORDERS_TABLE": "orders",
            "ORDERS_COGNITO_ISSUER": "https://other.example/issuer",
            "ORDERS_COGNITO_CLIENT_ID": CLIENT_ID,
        }
        event = {
            "routeKey": OPERATION,
            "headers": {"X-RIS-Owner-Assertion": make_assertion(
                _now=int(time.time()))},
            "body": json.dumps(BODY),
            "requestContext": {"http": {"method": "POST",
                                           "path": "/delegated/orders"}},
        }
        service = Mock()
        other_identity = OwnerIdentity(issuer="https://other.example/issuer",
                                       subject="ris-service-sub",
                                       client_id=CLIENT_ID)
        with patch.dict(os.environ, envvars), \
             patch("index.create_order_service", return_value=service), \
             patch("index.extract_identity", return_value=other_identity):
            response = index.handler(event, None)
            self.assertEqual(response["statusCode"], 401)
            event["headers"] = {}
            response = index.handler(event, None)
            self.assertEqual(response["statusCode"], 401)
            event["headers"] = {"X-RIS-Owner-Assertion": make_assertion(
                _now=int(time.time()))}
            event["requestContext"] = {}
            response = index.handler(event, None)
            self.assertEqual(response["statusCode"], 401)
        service.create_delegated_order.assert_not_called()


if __name__ == "__main__":
    unittest.main()
