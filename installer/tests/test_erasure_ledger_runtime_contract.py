import sys
import unittest
from pathlib import Path

LAMBDA_SRC = Path(__file__).resolve().parents[2] / "lambda" / "src"
if str(LAMBDA_SRC) not in sys.path:
    sys.path.insert(0, str(LAMBDA_SRC))

from erasure_ledger import build_transaction
from installer.core.order_erasure_ledger import (
    ErasureEvent,
    pseudonymize_ledger_consumer,
    pseudonymize_ledger_order_ref,
    pseudonymize_ledger_subject,
)


KEY = b"synthetic-ledger-key-material-for-tests-only-0001"
SUBJECT = "synthetic-subject-not-real"
CONSUMER = "cognito:https://issuer.example#synthetic-client"
ORDER_ID = "ord_synthetic-not-real"


def decode_attribute(attribute):
    kind, value = next(iter(attribute.items()))
    if kind == "L":
        return [decode_attribute(entry) for entry in value]
    if kind == "M":
        return {key: decode_attribute(entry) for key, entry in value.items()}
    if kind == "N":
        return int(value)
    return value


class RuntimeLedgerContractTests(unittest.TestCase):
    def test_runtime_event_is_accepted_by_restore_planner(self):
        transaction = build_transaction(
            order_table="synthetic-orders",
            ledger_table="synthetic-ledger",
            order={
                "pk": "ORDER#not-stored-in-ledger",
                "sk": "ORDER",
                "orderId": ORDER_ID,
                "version": 4,
            },
            subject_id=SUBJECT,
            consumer_id=CONSUMER,
            operation="ERASE",
            hmac_key=KEY.decode(),
            key_id="test-v1",
            event_id="a" * 64,
            occurred_at="2026-11-30T12:00:00+00:00",
        )
        item = transaction["TransactItems"][1]["Put"]["Item"]
        event_data = {
            key: decode_attribute(value)
            for key, value in item.items()
            if key not in ("pk", "sk", "schemaVersion")
        }
        event = ErasureEvent.from_dict(event_data)
        self.assertEqual(event.order_refs[0], pseudonymize_ledger_order_ref(
            ORDER_ID, SUBJECT, CONSUMER, key=KEY
        ))
        self.assertEqual(event.subject_ref, pseudonymize_ledger_subject(
            SUBJECT, key=KEY, key_id="test-v1"
        ))
        self.assertEqual(event.consumer_id, pseudonymize_ledger_consumer(
            CONSUMER, key=KEY, key_id="test-v1"
        ))
        self.assertNotIn(CONSUMER, repr(item))
        self.assertEqual(event.operation, "ERASE")
        self.assertEqual(event.status, "COMPLETED")

    def test_terraform_gate_is_off_and_permissions_are_exactly_scoped(self):
        root = Path(__file__).resolve().parents[2]
        variables = (root / "terraform" / "variables.tf").read_text(encoding="utf-8")
        iam = (root / "terraform" / "modules" / "iam" / "main.tf").read_text(encoding="utf-8")
        table = (root / "terraform" / "modules" / "dynamodb" / "main.tf").read_text(encoding="utf-8")
        self.assertRegex(variables, r'variable "erasure_ledger_enabled"\s*\{[^}]*default\s*=\s*false')
        self.assertIn('resources = [var.dynamodb_table_arn, var.erasure_ledger_table_arn]', iam)
        self.assertIn('resources = [var.erasure_ledger_hmac_secret_arn]', iam)
        self.assertNotIn('"dynamodb:Scan"', iam[iam.index('data "aws_iam_policy_document" "erasure_ledger"'):])
        self.assertIn("prevent_destroy = true", table)
        self.assertNotIn("ttl {", table.lower())


if __name__ == "__main__":
    unittest.main()
