import base64
import hashlib
import json
import os
import threading
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from errors import OrderError
from identity import OrderIdentity, VERIFICATION_INTERNAL
import index
from order_service import create_order_service
from owner_assertion import (AssertionError as OwnerAssertionError,
                             canonical_request_digest, verify_assertion)
from erasure_ledger import build_transaction


FIXTURES = Path(__file__).parent / "fixtures"
PRIVATE_KEY = json.loads((FIXTURES / "ris-mo-owner-test-key.json").read_text())
PUBLIC_KEY = {key: value for key, value in PRIVATE_KEY.items() if key != "d"}
BODY = {
    "customer": {"name": "Synthetic", "email": "synthetic@example.test"},
    "items": [{"sku": "synthetic", "quantity": 1, "unitPrice": 2}],
    "currency": "EUR",
}
OWNER_ID = "synthetic-provider-owner"
CONSUMER_ID = "cognito:synthetic-pool#synthetic-client"
TENANT_ID = "tenant-synthetic"
OPERATION = "POST /delegated/orders"
PRINCIPAL = "arn:aws:iam::111122223333:role/ris-orders"
NOW = 1040


def _b64(value):
    return base64.urlsafe_b64encode(value).rstrip(b"=").decode("ascii")


def _integer(value):
    return int.from_bytes(base64.urlsafe_b64decode(
        value + "=" * (-len(value) % 4)), "big")


def make_assertion(**overrides):
    instant = int(time.time())
    claims = {
        "schema": "RIS-MO-OWNER/1", "iss": "ris-test", "aud": "mays-test",
        "ownerType": "user", "ownerId": OWNER_ID, "consumerId": CONSUMER_ID,
        "tenantId": TENANT_ID, "actorType": "service", "actorId": "ris-worker",
        "operation": OPERATION, "orderId": "ord_synthetic01",
        "workId": "work-synthetic01", "idempotencyKey": "idem-synthetic01",
        "requestDigest": canonical_request_digest(OPERATION, BODY),
        "resolverVersion": "RIS-MO-RESOLVER/1", "iat": instant, "nbf": instant,
        "exp": instant + 90, "jti": "nonce-synthetic01",
    }
    claims.update(overrides)
    header = {"alg": "RS256", "kid": PRIVATE_KEY["kid"], "typ": "JWT"}
    encoded_header = _b64(json.dumps(header, separators=(",", ":")).encode())
    encoded_claims = _b64(json.dumps(
        claims, sort_keys=True, separators=(",", ":")).encode())
    signing_input = f"{encoded_header}.{encoded_claims}"
    modulus, private_exponent = _integer(PRIVATE_KEY["n"]), _integer(PRIVATE_KEY["d"])
    size = (modulus.bit_length() + 7) // 8
    digest_info = bytes.fromhex("3031300d060960864801650304020105000420")
    digest_info += hashlib.sha256(signing_input.encode("ascii")).digest()
    padding = size - len(digest_info) - 3
    encoded = b"\x00\x01" + b"\xff" * padding + b"\x00" + digest_info
    signature = pow(int.from_bytes(encoded, "big"), private_exponent,
                    modulus).to_bytes(size, "big")
    return f"{signing_input}.{_b64(signature)}"


def verifier_env():
    return {
        "RIS_OWNER_PUBLIC_JWKS": json.dumps({"keys": [PUBLIC_KEY]}),
        "RIS_OWNER_ISSUER": "ris-test", "RIS_OWNER_AUDIENCE": "mays-test",
    }


def decode_attribute(value):
    for kind, raw in value.items():
        if kind == "S":
            return raw
        if kind == "N":
            return int(raw) if "." not in raw else float(raw)
        if kind == "BOOL":
            return raw
        if kind == "NULL":
            return None
        if kind == "M":
            return {key: decode_attribute(item) for key, item in raw.items()}
        if kind == "L":
            return [decode_attribute(item) for item in raw]
    raise AssertionError("unsupported DynamoDB attribute")


class AtomicTable:
    def __init__(self):
        self.items = {}
        self.lock = threading.Lock()
        self.fail_after_commit = False
        self.meta = SimpleNamespace(client=SimpleNamespace(
            transact_write_items=self.transact_write_items))

    def get_item(self, *, Key, ConsistentRead=False):
        with self.lock:
            item = self.items.get((Key["pk"], Key["sk"]))
            return {"Item": dict(item)} if item else {}

    def transact_write_items(self, *, TransactItems):
        with self.lock:
            writes = []
            for entry in TransactItems:
                put = entry["Put"]
                item = {key: decode_attribute(value)
                        for key, value in put["Item"].items()}
                key = (item["pk"], item["sk"])
                if key in self.items:
                    raise RuntimeError("ConditionalCheckFailed")
                writes.append((key, item))
            self.items.update(writes)
            if self.fail_after_commit:
                self.fail_after_commit = False
                raise TimeoutError("simulated response loss")


IDENTITY = OrderIdentity(
    consumer_id=CONSUMER_ID, owner_type="user", owner_id=OWNER_ID,
    actor_type="service", actor_id="ris-worker",
    verification_context=VERIFICATION_INTERNAL)


class DelegatedOrderTests(unittest.TestCase):
    def setUp(self):
        self.table = AtomicTable()
        self.service = create_order_service("orders", client=self.table)
        self.claims = {
            "orderId": "ord_synthetic01", "idempotencyKey": "idem-synthetic01",
            "ownerId": OWNER_ID, "consumerId": CONSUMER_ID,
            "tenantId": TENANT_ID, "operation": OPERATION,
            "requestDigest": canonical_request_digest(OPERATION, BODY),
            "ownerType": "user", "actorType": "service", "actorId": "ris-worker",
        }

    def create(self, claims=None, body=None, identity=IDENTITY):
        return self.service.create_delegated_order(
            BODY if body is None else body, identity,
            self.claims if claims is None else claims)

    def test_concurrent_retries_and_ambiguous_transaction_response_are_atomic(self):
        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(lambda _: self.create(), range(16)))
        self.assertEqual({result[0]["orderId"] for result in results},
                         {"ord_synthetic01"})
        self.assertEqual(sum(created for _, created in results), 1)
        self.assertEqual(len(self.table.items), 2)

    def test_ambiguous_transaction_response_resolves_to_existing_order(self):
        self.table.fail_after_commit = True
        first, created = self.create()
        self.assertFalse(created)
        second, created_again = self.create()
        self.assertFalse(created_again)
        self.assertEqual(first, second)
        self.assertEqual(len(self.table.items), 2)

    def test_same_idempotency_key_with_different_request_or_identity_conflicts(self):
        self.create()
        changes = [
            ({**self.claims, "ownerId": "foreign-owner"}, BODY, IDENTITY),
            ({**self.claims, "tenantId": "tenant-other"}, BODY, IDENTITY),
            ({**self.claims, "orderId": "ord_other"}, BODY, IDENTITY),
            (self.claims, {**BODY, "currency": "USD"}, IDENTITY),
        ]
        for claims, body, identity in changes:
            with self.subTest(claims=claims, body=body):
                if body != BODY:
                    claims = {**claims, "requestDigest": canonical_request_digest(OPERATION, body)}
                with self.assertRaises(OrderError) as raised:
                    self.create(claims, body, identity)
                self.assertEqual(raised.exception.code, "IDEMPOTENCY_CONFLICT")
        self.assertEqual(len(self.table.items), 2)

    def test_erasure_transaction_replaces_binding_with_hash_only_tombstone(self):
        order, _ = self.create()
        stored = self.table.get_item(
            Key={"pk": f"ord_{order['orderId']}", "sk": "#ORDER"},
            ConsistentRead=True)["Item"]
        transaction = build_transaction(
            order_table="orders", ledger_table="ledger", order=stored,
            subject_id=OWNER_ID, consumer_id=CONSUMER_ID, operation="ERASE",
            hmac_key="k" * 32, event_id="event-1", occurred_at="2026-01-01T00:00:00Z")
        self.assertEqual(len(transaction["TransactItems"]), 3)
        tombstone = transaction["TransactItems"][1]["Put"]["Item"]
        decoded = {key: decode_attribute(value) for key, value in tombstone.items()}
        self.assertEqual(decoded["pk"], "IDEMPOTENCY#" + hashlib.sha256(
            b"idem-synthetic01").hexdigest())
        self.assertEqual(decoded["state"], "ERASED")
        self.assertNotIn("ownerId", decoded)
        self.assertNotIn("consumerId", decoded)
        self.assertNotIn("orderId", decoded)

        binding_key = (decoded["pk"], decoded["sk"])
        self.table.items[binding_key] = {"pk": decoded["pk"],
                                         "sk": decoded["sk"],
                                         "state": "ERASED"}
        del self.table.items[(f"ord_{order['orderId']}", "#ORDER")]
        with self.assertRaises(OrderError) as raised:
            self.create()
        self.assertEqual(raised.exception.code, "IDEMPOTENCY_CONFLICT")
        self.assertEqual(len(self.table.items), 1)

    def test_verifier_rejects_tampered_signature_body_path_and_expiry(self):
        token = make_assertion(iat=1000, nbf=1000, exp=1090)
        with patch.dict(os.environ, verifier_env()):
            claims = verify_assertion(
                token, operation=OPERATION, body=BODY, method="POST",
                path="/delegated/orders", require_actual_request=True, now=1040)
            self.assertEqual(claims["ownerId"], OWNER_ID)
            for args in (
                {"body": {**BODY, "currency": "USD"}, "method": "POST",
                 "path": "/delegated/orders", "now": 1040},
                {"body": BODY, "method": "PUT", "path": "/delegated/orders",
                 "now": 1040},
                {"body": BODY, "method": "POST", "path": "/delegated/orders",
                 "now": 1090},
            ):
                with self.subTest(args=args), self.assertRaises(OwnerAssertionError):
                    verify_assertion(token, operation=OPERATION,
                                     require_actual_request=True, **args)
            parts = token.split(".")
            altered = f"{parts[0]}.{parts[1]}.{('A' if parts[2][0] != 'A' else 'B')}{parts[2][1:]}"
            with self.assertRaises(OwnerAssertionError):
                verify_assertion(altered, operation=OPERATION, body=BODY,
                                 method="POST", path="/delegated/orders", now=1040)


class DelegatedRouteTests(unittest.TestCase):
    def setUp(self):
        self.env = {
            **verifier_env(), "ORDERS_TABLE": "orders",
            "RIS_IAM_CONSUMER_MAP": json.dumps({PRINCIPAL: CONSUMER_ID}),
        }
        self.event = {
            "routeKey": OPERATION, "rawPath": "/delegated/orders",
            "headers": {"X-RIS-Owner-Assertion": make_assertion()},
            "body": json.dumps(BODY),
            "requestContext": {
                "http": {"method": "POST", "path": "/delegated/orders"},
                "authorizer": {"iam": {"userArn": PRINCIPAL}},
            },
        }

    def test_signed_consumer_must_match_gateway_iam_principal_mapping(self):
        class FakeService:
            def create_delegated_order(self, body, identity, claims):
                self.saved = (body, identity, claims)
                return {"orderId": claims["orderId"]}, False

            def mark_delivery_state(self, *_args):
                pass

        service = FakeService()
        with patch.dict(os.environ, self.env), \
             patch("index.create_order_service", return_value=service):
            response = index.handler(self.event, None)
        self.assertEqual(response["statusCode"], 201)
        self.assertEqual(service.saved[1].owner_id, OWNER_ID)
        self.assertEqual(service.saved[1].consumer_id, CONSUMER_ID)

        for mutation in (
            {"requestContext": {"http": {"method": "POST"},
                                 "authorizer": {"iam": {"userArn": "arn:aws:iam::111122223333:role/other"}}}},
            {"headers": {}},
            {"rawPath": "/wrong/path"},
        ):
            changed = {**self.event, **mutation}
            with patch.dict(os.environ, self.env), \
                 patch("index.create_order_service", return_value=service):
                rejected = index.handler(changed, None)
            self.assertEqual(rejected["statusCode"], 401)
        mismatched_assertion = {**self.event, "headers": {
            "X-RIS-Owner-Assertion": make_assertion(
                consumerId="cognito:foreign#client")}}
        with patch.dict(os.environ, self.env), \
             patch("index.create_order_service", return_value=service):
            rejected = index.handler(mismatched_assertion, None)
        self.assertEqual(rejected["statusCode"], 401)

    def test_api_gateway_route_is_sigv4_only_and_normal_route_stays_jwt(self):
        root = Path(__file__).resolve().parents[2]
        source = (root / "terraform" / "modules" / "api" / "main.tf").read_text()
        delegated = source.split('resource "aws_apigatewayv2_route" "create_delegated_order"', 1)[1]
        delegated = delegated.split('\n}', 1)[0]
        ordinary = source.split('resource "aws_apigatewayv2_route" "create_order"', 1)[1]
        ordinary = ordinary.split('\n}', 1)[0]
        self.assertIn('route_key          = "POST /delegated/orders"', delegated)
        self.assertIn('authorization_type = "AWS_IAM"', delegated)
        self.assertNotIn("authorizer_id", delegated)
        self.assertIn('route_key          = "POST /orders"', ordinary)
        self.assertIn('authorization_type = "JWT"', ordinary)


if __name__ == "__main__":
    unittest.main()
