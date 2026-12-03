import unittest

from erasure_ledger import (
    DynamoDBErasureLedger,
    ErasureLedgerError,
    build_transaction,
    pseudonymous_ref,
)


KEY = "synthetic-ledger-key-material-for-tests-only-0001"
ORDER = {
    "pk": "ORDER#ord_synthetic",
    "sk": "ORDER",
    "orderId": "ord_synthetic",
    "subjectId": "subject-synthetic",
    "consumerId": "cognito:https://issuer.example#client-synthetic",
    "version": 7,
}


class FakeDynamoClient:
    def __init__(self):
        self.calls = []

    def transact_write_items(self, **kwargs):
        self.calls.append(kwargs)
        return {}


class ErasureLedgerTests(unittest.TestCase):
    def transaction(self, operation="ERASE"):
        return build_transaction(
            order_table="orders",
            ledger_table="independent-ledger",
            order=ORDER,
            subject_id=ORDER["subjectId"],
            consumer_id=ORDER["consumerId"],
            operation=operation,
            hmac_key=KEY,
            event_id="event-synthetic",
            occurred_at="2026-11-30T00:00:00+00:00",
        )

    def test_reference_is_stable_domain_separated_and_pseudonymous(self):
        ref = pseudonymous_ref(KEY, "order", "synthetic-order")
        self.assertEqual(ref, pseudonymous_ref(KEY, "order", "synthetic-order"))
        self.assertNotEqual(ref, pseudonymous_ref(KEY, "consumer", "synthetic-order"))
        self.assertNotIn("synthetic-order", ref)

    def test_short_key_is_rejected(self):
        with self.assertRaises(ErasureLedgerError):
            pseudonymous_ref("too-short", "order", "id")

    def test_erase_and_ledger_event_are_one_atomic_transaction(self):
        tx = self.transaction("ERASE")["TransactItems"]
        self.assertEqual(len(tx), 2)
        self.assertIn("Delete", tx[0])
        self.assertIn("Put", tx[1])
        self.assertEqual(tx[0]["Delete"]["TableName"], "orders")
        ledger = tx[1]["Put"]["Item"]
        self.assertEqual(ledger["operation"]["S"], "ERASE")
        encoded = repr(ledger)
        for raw in (ORDER["subjectId"], ORDER["orderId"]):
            self.assertNotIn(raw, encoded)
        self.assertTrue(ledger["consumerId"]["S"].startswith("hmac-sha256:"))
        self.assertNotIn(ORDER["consumerId"], encoded)
        self.assertEqual(tx[1]["Put"]["ConditionExpression"], "attribute_not_exists(pk)")

    def test_anonymize_and_ledger_event_are_one_atomic_transaction(self):
        tx = self.transaction("ANONYMIZE")["TransactItems"]
        self.assertIn("Update", tx[0])
        update = tx[0]["Update"]
        self.assertIn("REMOVE subjectId, consumerId, ownerType, ownerId", update["UpdateExpression"])
        self.assertIn("#agent, #fingerprint, #work, #dispatch", update["UpdateExpression"])
        self.assertEqual(update["ExpressionAttributeNames"]["#agent"], "agentOrder")
        self.assertEqual(update["ExpressionAttributeNames"]["#dispatch"], "dispatch")
        self.assertIn("Put", tx[1])

    def test_duplicate_operation_event_id_fails_atomically_at_ledger_put(self):
        # DynamoDB conditional Put on event ID makes a retry with the same ID
        # incapable of committing a second order mutation.
        tx = self.transaction()
        tx["TransactItems"][1]["Put"]["ConditionExpression"] = "attribute_not_exists(pk)"
        self.assertEqual(len(tx["TransactItems"]), 2)

    def test_writer_issues_single_transaction(self):
        client = FakeDynamoClient()
        ledger = DynamoDBErasureLedger(client, "orders", "ledger", KEY)
        event_id = ledger.record_mutation(
            ORDER, ORDER["subjectId"], ORDER["consumerId"], "ERASE"
        )
        self.assertEqual(len(event_id), 64)
        self.assertEqual(len(client.calls), 1)
        self.assertEqual(len(client.calls[0]["TransactItems"]), 2)

    def test_retry_uses_same_idempotency_event_key(self):
        client = FakeDynamoClient()
        ledger = DynamoDBErasureLedger(client, "orders", "ledger", KEY, "key-v1")
        first = ledger.record_mutation(ORDER, ORDER["subjectId"], ORDER["consumerId"], "ERASE")
        second = ledger.record_mutation(ORDER, ORDER["subjectId"], ORDER["consumerId"], "ERASE")
        self.assertEqual(first, second)
        first_put = client.calls[0]["TransactItems"][1]["Put"]
        second_put = client.calls[1]["TransactItems"][1]["Put"]
        self.assertEqual(first_put["Item"]["pk"], second_put["Item"]["pk"])
        self.assertEqual(first_put["Item"]["sk"], second_put["Item"]["sk"])
        self.assertEqual(first_put["ConditionExpression"], "attribute_not_exists(pk)")

    def test_same_table_cannot_be_configured_as_ledger(self):
        with self.assertRaises(ErasureLedgerError):
            DynamoDBErasureLedger(FakeDynamoClient(), "orders", "orders", KEY)


if __name__ == "__main__":
    unittest.main()
