import json
import base64
import os
import pathlib
import sys
import types
import unittest
from unittest.mock import patch

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from identity import resolve_internal_order_identity
from owner_assertion import canonical_request_digest, synthetic_jwk_sign, verify_assertion

ROOT = pathlib.Path(__file__).resolve().parents[1]
KEY = json.loads((ROOT / "tests/fixtures/ris-mo-owner-test-key.json").read_text())
PUBLIC = {key: value for key, value in KEY.items() if key != "d"}
PUBLIC_JWKS = json.dumps({"keys": [PUBLIC]})
BODY = {"customer": {"name": "Synthetic", "email": "synthetic@example.test"},
        "items": [{"sku": "synthetic", "quantity": 1, "unitPrice": 2}],
        "currency": "EUR"}


def token(**updates):
    claims = {
        "schema": "RIS-MO-OWNER/1", "iss": "ris-test", "aud": "mays-test",
        "ownerType": "user", "ownerId": "synthetic-owner",
        "consumerId": "cognito:synthetic-issuer#synthetic-client",
        "tenantId": "tenant-synthetic", "actorType": "service",
        "actorId": "ris-worker-test", "operation": "POST /delegated/orders",
        "orderId": "ord_synthetic_01", "workId": "work-synthetic-01",
        "idempotencyKey": "idem-synthetic-01",
        "requestDigest": canonical_request_digest("POST /delegated/orders", BODY),
        "resolverVersion": "RIS-MO-RESOLVER/1",
        "iat": 1000, "nbf": 1000, "exp": 1090, "jti": "jti-synthetic-01",
    }
    claims.update(updates)
    return synthetic_jwk_sign(claims, KEY)


def tamper_claim(assertion, name, value):
    head, payload, signature = assertion.split(".")
    claims = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
    claims[name] = value
    altered = base64.urlsafe_b64encode(json.dumps(
        claims, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
        allow_nan=False).encode()).rstrip(b"=").decode()
    return f"{head}.{altered}.{signature}"


class TestOwnerAssertion(unittest.TestCase):
    def verify(self, assertion, **kwargs):
        env = {"RIS_OWNER_PUBLIC_JWKS": PUBLIC_JWKS,
               "RIS_OWNER_ISSUER": "ris-test", "RIS_OWNER_AUDIENCE": "mays-test"}
        with patch.dict(os.environ, env):
            return verify_assertion(assertion, operation="POST /delegated/orders",
                                    body=BODY, now=1040, **kwargs)

    def test_ris_minted_assertion_verifies_and_resolves_internal_identity(self):
        claims = self.verify(token())
        identity = resolve_internal_order_identity({
            "verificationContext": "verified_internal_signed",
            "consumerId": claims["consumerId"], "ownerType": claims["ownerType"],
            "ownerId": claims["ownerId"], "actorType": claims["actorType"],
            "actorId": claims["actorId"],
        })
        self.assertEqual(identity.owner_id, "synthetic-owner")
        self.assertEqual(identity.actor_type, "service")
        self.assertEqual(identity.actor_id, "ris-worker-test")

    def test_signature_content_scope_and_age_are_bound(self):
        original = token()
        for name, value in (("ownerId", "foreign"), ("consumerId", "foreign-client"),
                            ("operation", "DELETE /orders"),
                            ("requestDigest", "0" * 64), ("aud", "other-api")):
            with self.subTest(claim=name), self.assertRaises(Exception):
                self.verify(tamper_claim(original, name, value))
        for claim in ({"operation": "DELETE /orders"}, {"requestDigest": "0" * 64},
                      {"exp": 1121}, {"aud": "other-api"}, {"iss": "other-ris"}):
            with self.subTest(claim=claim), self.assertRaises(Exception):
                self.verify(token(**claim))
        with self.assertRaises(Exception):
            self.verify(token(), path_order_id="ord_foreign")

    def test_missing_key_configuration_fails_closed(self):
        with patch.dict(os.environ, {}, clear=True), self.assertRaises(Exception):
            verify_assertion(token(), operation="POST /delegated/orders", body=BODY, now=1040)

    def test_key_rotation_uses_kid_and_accepts_overlap(self):
        next_key = {**PUBLIC, "kid": "ris-mo-owner-test-2026-02"}
        rotated_private = {**KEY, "kid": next_key["kid"]}
        assertion = synthetic_jwk_sign({
            "schema": "RIS-MO-OWNER/1", "resolverVersion": "RIS-MO-RESOLVER/1",
            "iss": "ris-test", "aud": "mays-test", "ownerType": "user",
            "ownerId": "synthetic-owner", "consumerId": "consumer-test",
            "tenantId": "tenant-test", "actorType": "service", "actorId": "ris",
            "operation": "POST /delegated/orders", "orderId": "ord_rotate",
            "workId": "work-rotate", "idempotencyKey": "idem-rotate",
            "requestDigest": canonical_request_digest("POST /delegated/orders", BODY),
            "iat": 1000, "nbf": 1000, "exp": 1090, "jti": "jti-rotate",
        }, rotated_private)
        env = {"RIS_OWNER_PUBLIC_JWKS": json.dumps({"keys": [PUBLIC, next_key]}),
               "RIS_OWNER_ISSUER": "ris-test", "RIS_OWNER_AUDIENCE": "mays-test"}
        with patch.dict(os.environ, env):
            self.assertEqual(verify_assertion(
                assertion, operation="POST /delegated/orders", body=BODY, now=1040
            )["jti"], "jti-rotate")


class TestAtomicOrderPersistence(unittest.TestCase):
    def test_order_replay_and_idempotency_are_one_transaction(self):
        class Serializer:
            def serialize(self, value):
                return {"S": str(value)} if isinstance(value, str) else {"N": str(value)}

        fake_boto = types.ModuleType("boto3")
        fake_dynamo = types.ModuleType("boto3.dynamodb")
        fake_types = types.ModuleType("boto3.dynamodb.types")
        fake_types.TypeSerializer = Serializer
        fake_client = types.SimpleNamespace(transact_write_items=lambda **kw: calls.append(kw))

        class Table:
            name = "orders"
            meta = types.SimpleNamespace(client=fake_client)
            def get_item(self, **kwargs):
                key = kwargs["Key"]
                return {"Item": saved.get("idem")} if key["pk"].startswith("OWNER_IDEMPOTENCY#") and saved.get("idem") else (
                    {"Item": saved.get("order")} if saved.get("order") else {})

        calls, saved = [], {}
        collision = {"enabled": False}
        from order_service import OrderService
        service = object.__new__(OrderService)
        service._table = Table()
        # Exercise the real method without AWS/boto3; emulate transaction storage.
        original = fake_client.transact_write_items
        def transact(**kwargs):
            calls.append(kwargs)
            operations = kwargs["TransactItems"]
            self.assertEqual(len(operations), 3)
            if collision["enabled"]:
                raise RuntimeError("conditional transaction collision")
            idem_record = operations[1]["Put"]["Item"]
            saved["idem"] = {"requestDigest": "a" * 64,
                              "bindingDigest": idem_record["bindingDigest"]["S"],
                              "orderId": "ord_synthetic_01"}
            saved["order"] = {"pk": "ORDER#ord_synthetic_01", "sk": "ORDER",
                               "orderId": "ord_synthetic_01", "status": "PENDING"}
        fake_client.transact_write_items = transact
        sys.modules.update({"boto3": fake_boto, "boto3.dynamodb": fake_dynamo,
                            "boto3.dynamodb.types": fake_types})
        try:
            assertion = {"orderId": "ord_synthetic_01", "idempotencyKey": "idem",
                         "jti": "jti-1", "requestDigest": "a" * 64,
                         "ownerId": "owner-a", "consumerId": "consumer-a",
                         "tenantId": "tenant-a", "operation": "POST /delegated/orders",
                         "workId": "work-a"}
            item = {"pk": "ORDER#ord_synthetic_01", "sk": "ORDER",
                    "orderId": "ord_synthetic_01", "status": "PENDING"}
            OrderService._persist_order(service, item, assertion)
            self.assertEqual(len(calls[0]["TransactItems"]), 3)
            self.assertTrue(all("ConditionExpression" in entry["Put"]
                                for entry in calls[0]["TransactItems"]))
            collision["enabled"] = True
            self.assertEqual(OrderService._persist_order(service, item, assertion),
                             {"orderId": "ord_synthetic_01", "status": "PENDING"})
            with self.assertRaises(Exception):
                OrderService._persist_order(
                    service, item, {**assertion, "requestDigest": "b" * 64})
            with self.assertRaises(Exception):
                OrderService._persist_order(
                    service, item, {**assertion, "ownerId": "owner-foreign"})
        finally:
            fake_client.transact_write_items = original
            for name in ("boto3.dynamodb.types", "boto3.dynamodb", "boto3"):
                sys.modules.pop(name, None)


class TestRouteGate(unittest.TestCase):
    def test_delegated_route_is_disabled_by_default(self):
        import index
        event = {"routeKey": "POST /delegated/orders", "headers": {},
                 "body": json.dumps(BODY), "isBase64Encoded": False}
        with patch.dict(os.environ, {"ORDERS_TABLE": "synthetic-orders"}, clear=True), \
                patch.object(index, "create_order_service"):
            response = index.handler(event, None)
        self.assertEqual(response["statusCode"], 401)
        self.assertIn("not enabled", response["body"])


if __name__ == "__main__":
    unittest.main()
