"""Synthetic combined OrderService -> ledger transaction -> restore plan test."""

import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import patch

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from identity import OWNER_TYPE_USER, OrderIdentity
from order_service import OrderService
from installer.core.order_erasure_ledger import (
    RestoreContext,
    RestoredOrder,
    plan_reconciliation,
)


HMAC_KEY = "synthetic-ledger-key-material-for-tests-only-0001"
SUBJECT = "synthetic-integration-subject"
CONSUMER = "cognito:issuer.synthetic.invalid#client-integration"


def _decode_attribute(value):
    kind, raw = next(iter(value.items()))
    if kind == "M":
        return {key: _decode_attribute(item) for key, item in raw.items()}
    if kind == "L":
        return [_decode_attribute(item) for item in raw]
    if kind == "N":
        return int(raw) if raw.isdigit() else float(raw)
    return raw


class SyntheticOrdersTable:
    def __init__(self):
        self.rows = {}
        self.ledger_items = []
        self.transactions = []
        self.meta = SimpleNamespace(client=self)

    def put_item(self, Item, **kwargs):
        self.rows[Item["orderId"]] = dict(Item)
        return {}

    def query(self, **kwargs):
        values = kwargs.get("ExpressionAttributeValues", {})
        subject_pk = values.get(":pk")
        if isinstance(subject_pk, dict):
            subject_pk = _decode_attribute(subject_pk)
        rows = [dict(row) for row in self.rows.values()
                if row.get("gsi2pk") == subject_pk]
        return {"Items": rows}

    def get_item(self, Key, **kwargs):
        row = next((row for row in self.rows.values()
                    if row.get("pk") == Key.get("pk")
                    and row.get("sk") == Key.get("sk")), None)
        return {"Item": dict(row)} if row else {}

    def transact_write_items(self, **kwargs):
        self.transactions.append(kwargs)
        mutations = kwargs["TransactItems"]
        if len(mutations) != 2 or "Put" not in mutations[1]:
            raise AssertionError("order mutation and ledger Put must be atomic")
        event = {key: _decode_attribute(value)
                 for key, value in mutations[1]["Put"]["Item"].items()}
        self.ledger_items.append(event)
        mutation = mutations[0]
        if "Delete" in mutation:
            key = mutation["Delete"]["Key"]
            pk = _decode_attribute(key["pk"])
            self.rows = {order_id: row for order_id, row in self.rows.items()
                         if row.get("pk") != pk}
        return {}


class CombinedPrivacyIntegrationTests(unittest.TestCase):
    def test_create_inspect_export_erase_ledger_and_offline_restore_plan(self):
        table = SyntheticOrdersTable()
        identity = OrderIdentity(
            consumer_id=CONSUMER,
            owner_type=OWNER_TYPE_USER,
            owner_id=SUBJECT,
            actor_type=OWNER_TYPE_USER,
            actor_id=SUBJECT,
        )
        service = OrderService("synthetic-orders", client=table)
        context = {
            "project": "mays-orders",
            "authorized": True,
            "consumerId": CONSUMER,
            "privacy_inspect": True,
            "privacy_export": True,
            "privacy_erase": True,
            "internal_token": "synthetic-internal-token",
        }
        with patch.dict(os.environ, {
            "ORDERS_PROJECT_NAME": "mays-orders",
            "PRIVACY_INTERNAL_SECRET": "synthetic-internal-token",
            "ERASURE_LEDGER_ENABLED": "true",
            "ERASURE_LEDGER_TABLE": "synthetic-erasure-ledger",
            "ERASURE_LEDGER_HMAC_SECRET_ARN": "",
            "ERASURE_LEDGER_HMAC_KEY": HMAC_KEY,
            "ERASURE_LEDGER_HMAC_KEY_ID": "integration-v1",
        }, clear=False):
            created = service.create_order({
                "customer": {"name": "Synthetic Person", "email": "person@example.invalid"},
                "items": [{"sku": "SYN-1", "quantity": 1, "unitPrice": 1}],
                "currency": "EUR",
            }, identity=identity)
            order_id = created["orderId"]

            inspected = service.inspect_subject(SUBJECT, context=context)
            self.assertEqual("COMPLETED", inspected["status"])
            self.assertEqual(1, inspected["affectedRecords"])
            exported = service.export_subject(SUBJECT, context=context)
            self.assertEqual("COMPLETED", exported["status"])
            self.assertEqual(order_id, exported["orders"][0]["orderId"])

            erased = service.erase_subject(
                SUBJECT,
                context=context,
                options={"mode": "EXECUTE", "policy": "ERASE"},
            )
        self.assertEqual("COMPLETED", erased["status"])
        self.assertEqual(1, erased["deletedRecords"])
        self.assertNotIn(order_id, table.rows)
        self.assertEqual(1, len(table.transactions))
        self.assertEqual(2, len(table.transactions[0]["TransactItems"]))

        ledger_item = table.ledger_items[0]
        for raw in (SUBJECT, CONSUMER, order_id):
            self.assertNotIn(raw, repr(ledger_item))
        event = {key: value for key, value in ledger_item.items()
                 if key not in ("pk", "sk", "schemaVersion")}
        ledger = {
            "schemaVersion": 1,
            "ledgerId": "synthetic-ledger",
            "source": "synthetic-integration-test",
            "completeHistory": True,
            "coveredFrom": "2026-01-01T00:00:00+00:00",
            "coveredUntil": "2027-01-01T00:00:00+00:00",
            "createdAt": "2026-11-30T00:00:00+00:00",
            "events": [event],
        }
        restore = RestoreContext.create(
            restore_table_name="synthetic-orders-restore-20261130",
            restore_table_arn="arn:aws:dynamodb:eu-central-1:123456789012:table/synthetic-orders-restore-20261130",
            aws_account="123456789012",
            region="eu-central-1",
            restore_at="2026-11-30T00:00:00+00:00",
            backup_created_at="2026-11-29T00:00:00+00:00",
            source_table_name="synthetic-orders",
            application_detached=True,
            workers_detached=True,
        )
        restored = RestoredOrder(
            order_ref=event["orderRefs"][0],
            consumer_id=event["consumerId"],
            subject_ref=event["subjectRef"],
            customer_anonymized=False,
            has_subject_link=True,
        )
        plan = plan_reconciliation(
            ledger_data=ledger,
            restore_context=restore,
            restored_orders=[restored],
        )
        self.assertEqual("PLAN_VERIFIED", plan.plan_status)
        self.assertFalse(plan.cutover_approved)
        self.assertEqual(1, len(plan.actions))


if __name__ == "__main__":
    unittest.main()
