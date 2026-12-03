"""Atomic, pseudonymous erasure events for restore reconciliation.

This module is deliberately dormant unless an operator explicitly enables it
and supplies a separately managed HMAC key and ledger table. It never stores
raw subject, consumer, or order identifiers.
"""

from __future__ import annotations

import hashlib
import hmac
import json
from numbers import Number
from datetime import datetime, timezone
from typing import Any, Dict


class ErasureLedgerError(RuntimeError):
    """Fail-closed ledger configuration or write failure."""


def pseudonymous_ref(key: str, purpose: str, value: str) -> str:
    if not isinstance(key, str) or len(key.encode("utf-8")) < 32:
        raise ErasureLedgerError("Ledger HMAC key is missing or too short")
    if not purpose or not value:
        raise ErasureLedgerError("Ledger reference input is invalid")
    payload = f"MO-ERASURE-LEDGER-V1\0{purpose}\0{value}".encode("utf-8")
    return hmac.new(key.encode("utf-8"), payload, hashlib.sha256).hexdigest()


def _attribute(value: Any) -> Dict[str, Any]:
    if value is None:
        return {"NULL": True}
    if isinstance(value, bool):
        return {"BOOL": value}
    if isinstance(value, Number):
        return {"N": str(value)}
    if isinstance(value, (list, tuple)):
        return {"L": [_attribute(entry) for entry in value]}
    if isinstance(value, dict):
        return {"M": _item_attributes(value)}
    return {"S": str(value)}


def _item_attributes(item: Dict[str, Any]) -> Dict[str, Dict[str, str]]:
    return {key: _attribute(value) for key, value in item.items()}


def build_transaction(
    *,
    order_table: str,
    ledger_table: str,
    order: Dict[str, Any],
    subject_id: str,
    consumer_id: str,
    operation: str,
    hmac_key: str,
    event_id: str,
    occurred_at: str,
    key_id: str = "local-v1",
) -> Dict[str, Any]:
    """Build an atomic data mutation + immutable ledger event transaction."""
    if operation not in ("ERASE", "ANONYMIZE"):
        raise ErasureLedgerError("Unsupported ledger operation")
    pk, sk = order.get("pk"), order.get("sk")
    order_id, version = order.get("orderId"), order.get("version")
    if not all(isinstance(value, str) and value for value in (pk, sk, order_id, subject_id, consumer_id)):
        raise ErasureLedgerError("Order identity is incomplete")

    owner_material = f"{consumer_id}\0{subject_id}"
    order_ref = pseudonymous_ref(hmac_key, "order", f"{owner_material}\0{order_id}")
    subject_digest = pseudonymous_ref(hmac_key, "subject", subject_id)
    consumer_digest = pseudonymous_ref(hmac_key, "consumer", consumer_id)
    ledger_order_ref = f"ord_{order_ref[:24]}"
    if not key_id or len(key_id) > 64 or not all(ch.isalnum() or ch in "_.-" for ch in key_id):
        raise ErasureLedgerError("Ledger HMAC key identifier is invalid")
    subject_ref = f"hmac-sha256:{key_id}:{subject_digest}"
    condition = "subjectId = :sid AND consumerId = :consumer"
    values: Dict[str, Any] = {
        ":sid": _attribute(subject_id),
        ":consumer": _attribute(consumer_id),
    }
    names: Dict[str, str] = {}
    if version is not None:
        condition += " AND version = :version"
        values[":version"] = _attribute(version)

    if operation == "ERASE":
        mutation = {
            "Delete": {
                "TableName": order_table,
                "Key": {"pk": _attribute(pk), "sk": _attribute(sk)},
                "ConditionExpression": condition,
                "ExpressionAttributeNames": names,
                "ExpressionAttributeValues": values,
            }
        }
    else:
        mutation = {
            "Update": {
                "TableName": order_table,
                "Key": {"pk": _attribute(pk), "sk": _attribute(sk)},
                "UpdateExpression": (
                    "SET #customer.#name = :anon, #customer.#email = :email "
                    "REMOVE subjectId, consumerId, ownerType, ownerId, actorType, "
                    "actorId, identityVersion, identityVerification, gsi2pk, gsi2sk, "
                    "#result, #perr, #patt, gsi3pk, gsi3sk, #desc, #processing, "
                    "#agent, #fingerprint, #work, #dispatch, "
                    "ownerAssertionTenantId, ownerAssertionOperation, "
                    "ownerAssertionRequestDigest, ownerAssertionIdempotencyHash"
                ),
                "ConditionExpression": condition,
                "ExpressionAttributeNames": {
                    **names,
                    "#customer": "customer", "#name": "name", "#email": "email",
                    "#result": "result", "#perr": "processingError",
                    "#patt": "processingAttemptId", "#desc": "orderDescription",
                    "#processing": "processing", "#agent": "agentOrder",
                    "#fingerprint": "agentOrderFingerprint",
                    "#work": "expectedWorkId", "#dispatch": "dispatch",
                },
                "ExpressionAttributeValues": {
                    **values, ":anon": _attribute("ANONYMIZED"),
                    ":email": _attribute("anonymized@example.com"),
                },
            }
        }

    event = {
        "eventId": event_id,
        "operationId": event_id,
        "operation": operation,
        "consumerId": f"hmac-sha256:{key_id}:{consumer_digest}",
        "subjectRef": subject_ref,
        "orderRefs": [ledger_order_ref],
        "decidedAt": occurred_at,
        "appliedAt": occurred_at,
        "status": "COMPLETED",
        "idempotencyKey": event_id,
        "affectedRecords": 1,
        "deletedRecords": 1 if operation == "ERASE" else 0,
        "anonymizedRecords": 1 if operation == "ANONYMIZE" else 0,
        "retainedRecords": 0,
        "skippedRecords": 0,
        "failedRecords": 0,
    }
    event["integritySha256"] = hashlib.sha256(
        json.dumps(event, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    ).hexdigest()
    ledger_item = {
        "pk": f"ORDER#{ledger_order_ref}",
        "sk": f"EVENT#{event_id}",
        "schemaVersion": 1,
        **event,
    }
    ledger_put = {
        "Put": {
            "TableName": ledger_table,
            "Item": _item_attributes(ledger_item),
            "ConditionExpression": "attribute_not_exists(pk)",
        }
    }
    transaction_items = [mutation]
    idempotency_hash = order.get("ownerAssertionIdempotencyHash")
    if idempotency_hash is not None:
        if (not isinstance(idempotency_hash, str)
                or len(idempotency_hash) != 64
                or any(char not in "0123456789abcdef" for char in idempotency_hash)):
            raise ErasureLedgerError("Delegated idempotency reference is invalid")
        # A hash-only, still-pseudonymous tombstone blocks a still-valid signed
        # assertion from recreating an erased/anonymized order. It retains only
        # the one-way idempotency digest in the partition key, never owner/order IDs.
        transaction_items.append({
            "Put": {
                "TableName": order_table,
                "Item": _item_attributes({
                    "pk": f"IDEMPOTENCY#{idempotency_hash}",
                    "sk": "#OWNER_ASSERTION",
                    "state": "ERASED",
                }),
                "ConditionExpression": "attribute_exists(pk)",
            }
        })
    transaction_items.append(ledger_put)
    return {"TransactItems": transaction_items}


class DynamoDBErasureLedger:
    def __init__(self, client: Any, order_table: str, ledger_table: str, hmac_key: str, key_id: str = "local-v1"):
        if not ledger_table or ledger_table == order_table:
            raise ErasureLedgerError("Ledger must use a separate DynamoDB table")
        if not isinstance(hmac_key, str) or len(hmac_key.encode("utf-8")) < 32:
            raise ErasureLedgerError("Ledger HMAC key is missing or too short")
        self._client = client
        self._order_table = order_table
        self._ledger_table = ledger_table
        self._hmac_key = hmac_key
        self._key_id = key_id

    def record_mutation(self, order: Dict[str, Any], subject_id: str, consumer_id: str, operation: str) -> str:
        order_id = order.get("orderId")
        version = order.get("version", "legacy")
        event_id = pseudonymous_ref(
            self._hmac_key,
            "event",
            f"{consumer_id}\0{subject_id}\0{order_id}\0{operation}\0{version}",
        )
        occurred_at = datetime.now(timezone.utc).isoformat()
        transaction = build_transaction(
            order_table=self._order_table,
            ledger_table=self._ledger_table,
            order=order,
            subject_id=subject_id,
            consumer_id=consumer_id,
            operation=operation,
            hmac_key=self._hmac_key,
            event_id=event_id,
            occurred_at=occurred_at,
            key_id=self._key_id,
        )
        self._client.transact_write_items(**transaction)
        return event_id


def configured_ledger(client: Any, order_table: str, environ: Any = None) -> DynamoDBErasureLedger:
    import os

    env = os.environ if environ is None else environ
    if env.get("ERASURE_LEDGER_ENABLED", "false").strip().lower() != "true":
        raise ErasureLedgerError("Persistent erasure ledger is disabled")
    table = env.get("ERASURE_LEDGER_TABLE", "").strip()
    key = env.get("ERASURE_LEDGER_HMAC_KEY", "")  # injection for isolated local tests only
    key_id = env.get("ERASURE_LEDGER_HMAC_KEY_ID", "local-v1")
    secret_arn = env.get("ERASURE_LEDGER_HMAC_SECRET_ARN", "").strip()
    if secret_arn:
        try:
            import boto3

            response = boto3.client("secretsmanager").get_secret_value(SecretId=secret_arn)
            secret_value = response.get("SecretString", "")
            parsed = json.loads(secret_value)
            key_id = parsed.get("activeKeyId", "")
            key = (parsed.get("keys") or {}).get(key_id, "")
        except Exception as exc:
            raise ErasureLedgerError("Ledger HMAC key could not be resolved") from exc
    return DynamoDBErasureLedger(client, order_table, table, key, key_id)
