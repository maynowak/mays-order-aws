from __future__ import annotations

import base64
import json
import os
import secrets
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from errors import conflicted_update, invalid_transition, json_default, order_not_found, validation_error
from processing_result import (
    FIELD_PROCESSING_ATTEMPT_ID,
    FIELD_PROCESSING_ERROR,
    FIELD_PROCESSING_STATE,
    FIELD_RESULT,
    PROCESSING_FIELDS,
    processing_summary,
)
from identity import (
    IDENTITY_ITEM_FIELDS,
    OwnerIdentity,
    OrderIdentity,
    OWNER_TYPE_USER,
    authorize_order_access,
    item_in_privacy_scope,
    privacy_scope_consumer,
)
from state_machine import can_transition
from order_types import GSI1_PK, GSI2_NAME, GSI2_PK_PREFIX, ORDER_ID_PREFIX, ORDER_SK
from secret_provider import (
    SecretProvider,
    SecretProviderError,
    configured_provider_name,
    get_default_secret_provider,
    log_secret_provider_failure,
)
from validation import validate_create_order
from agent_order import ORDER_TYPE_AGENT, fingerprint as agent_order_fingerprint
from dispatch import DispatchRejected, build_dispatch_envelope, new_work_id
from result_envelope import ORDER_RESULT, ResultRejected

# version = Optimistic-Locking-Feld (intern); isTestData = reiner Seed-Marker,
# darf in API-Antworten niemals auftauchen (nur Demo-Seed setzt es).
INTERNAL_FIELDS = {
    "pk", "sk", "gsi1pk", "gsi1sk", "gsi2pk", "gsi2sk", "version", "isTestData", "subjectId",
    "agentOrder", "agentOrderFingerprint", "expectedWorkId", "dispatch", "processing",
} | set(IDENTITY_ITEM_FIELDS) | set(PROCESSING_FIELDS)

# MO-RC4-P02: Eigentuemer-Identitaet ist Pflicht. Der Wert stammt aus dem
# verifizierten JWT-Kontext (index.extract_subject_id) und wird hier erneut
# geprueft (Defense in Depth, damit kein interner Aufruf ohne Eigentuemer
# durchkommt).
MAX_SUBJECT_ID_LENGTH = 256

# Schutz vor unbegrenzten Query-Schleifen bei starker Filterung (P02H-A).
MAX_LIST_PAGES = 10

# MO-RC4-P02F: Zustellzustand (additiv, KEIN fachlicher Order-Status).
DELIVERY_PENDING = "pending"
DELIVERY_SENDING = "sending"
DELIVERY_SENT = "sent"
DELIVERY_FAILED = "failed"
DELIVERY_STATES = (DELIVERY_PENDING, DELIVERY_SENDING, DELIVERY_SENT, DELIVERY_FAILED)


def _require_valid_subject_id(subject_id: Any) -> str:
    if not isinstance(subject_id, str):
        raise validation_error("Missing order owner identity")
    candidate = subject_id.strip()
    if not candidate or len(candidate) > MAX_SUBJECT_ID_LENGTH:
        raise validation_error("Invalid order owner identity")
    if any(ord(char) < 0x20 or ord(char) == 0x7F for char in candidate):
        raise validation_error("Invalid order owner identity")
    return candidate

_dynamodb_resource = None


def _get_dynamodb_resource():
    """Boto3-Ressource lazy erzeugen und über Warm-Starts hinweg wiederverwenden.

    Der Import von boto3 erfolgt bewusst erst hier (Lambda-Runtime stellt boto3
    bereit; die Unit-Tests injizieren einen Fake-Client und brauchen boto3 nicht).
    """
    global _dynamodb_resource
    if _dynamodb_resource is None:
        import boto3  # type: ignore[reportMissingImports]  # von der Lambda-Runtime bereitgestellt, lokal nicht installiert

        _dynamodb_resource = boto3.resource(
            "dynamodb", region_name=os.environ.get("AWS_REGION", "eu-central-1")
        )
    return _dynamodb_resource


def generate_order_id() -> str:
    return f"{ORDER_ID_PREFIX}{secrets.token_hex(12)}"


def now_iso() -> str:
    now = datetime.now(timezone.utc)
    return f"{now:%Y-%m-%dT%H:%M:%S}.{now.microsecond // 1000:03d}Z"


def to_public_order(item: Dict[str, Any]) -> Dict[str, Any]:
    return {key: value for key, value in item.items() if key not in INTERNAL_FIELDS}


def to_public_agent_order(agent_order: Any) -> Dict[str, Any]:
    """Return only the owner-visible, revalidated agent-order contract fields."""
    from agent_order import AgentOrderValidationError, validate_agent_order

    try:
        value = validate_agent_order(agent_order)
    except AgentOrderValidationError:
        return {}
    target = value.get("target") or {}
    body = value.get("input") or {}
    metadata = value.get("metadata") or {}
    contract = value.get("resultContract") or {}
    return {
        "schemaVersion": value.get("schemaVersion"),
        "target": {key: target.get(key) for key in ("agentId", "capability", "agentVersion")},
        "input": {"schemaVersion": body.get("schemaVersion"), "data": body.get("data", {})},
        "metadata": {key: metadata[key] for key in ("source", "requestId") if metadata.get(key) is not None},
        "resultContract": {key: contract.get(key) for key in ("schemaVersion", "format", "expectedCapability", "delivery")},
    }


def to_public_processing(processing: Any) -> Dict[str, Any]:
    if not isinstance(processing, dict):
        return {}
    public = {key: processing[key] for key in ("status", "attempt", "completedAt") if processing.get(key) is not None}
    if isinstance(processing.get("result"), dict):
        public["result"] = processing["result"]
    error = processing.get("error")
    if isinstance(error, dict) and isinstance(error.get("message"), str):
        public["error"] = {"message": error["message"][:500]}
    return public


def to_list_item(item: Dict[str, Any]) -> Dict[str, Any]:
    if item.get("orderType") == ORDER_TYPE_AGENT:
        return {key: item[key] for key in ("orderId", "orderType", "status", "createdAt", "updatedAt") if key in item}
    return {
        "orderId": item["orderId"],
        "status": item["status"],
        "customer": {"name": item["customer"]["name"]},
        "totalAmount": item["totalAmount"],
        "createdAt": item["createdAt"],
        "updatedAt": item["updatedAt"],
    }


def encode_next_token(last_evaluated_key: Optional[Dict[str, Any]]) -> Optional[str]:
    if not last_evaluated_key:
        return None
    raw = json.dumps(last_evaluated_key, separators=(",", ":"), default=json_default)
    return base64.b64encode(raw.encode("utf-8")).decode("utf-8")


def decode_next_token(next_token: str) -> Dict[str, Any]:
    try:
        raw = base64.b64decode(next_token.encode("utf-8")).decode("utf-8")
        parsed: Any = json.loads(raw)
        if not isinstance(parsed, dict):
            raise ValueError("not an object")
        return parsed
    except Exception as exc:
        raise validation_error(
            "Query parameter 'nextToken' is not a valid pagination token",
            {"path": "nextToken"},
        ) from exc


def is_client_error(err: Any, code: str) -> bool:
    return hasattr(err, "response") and err.response.get("Error", {}).get("Code") == code


def is_conditional_check_failed(err: Any) -> bool:
    return is_client_error(err, "ConditionalCheckFailedException")


def is_validation_exception(err: Any) -> bool:
    return is_client_error(err, "ValidationException")


MAX_INTERNAL_TOKEN_LENGTH = 1024


def _constant_time_token_match(token: Any, secret: Any) -> bool:
    """Compare internal tokens without leaking a Python TypeError.

    Python's compare_digest rejects non-ASCII strings. Provider material may
    come from Secrets Manager, so the boundary must fail closed instead of
    allowing an unhandled TypeError to become HTTP 500.
    """
    try:
        token_text = str(token)
        secret_text = str(secret)
    except Exception:
        return False
    if not token_text or not secret_text:
        return False
    if len(token_text) > MAX_INTERNAL_TOKEN_LENGTH:
        return False
    if len(secret_text) > MAX_INTERNAL_TOKEN_LENGTH:
        return False
    if not token_text.isascii() or not secret_text.isascii():
        return False
    try:
        return secrets.compare_digest(token_text, secret_text)
    except (TypeError, ValueError):
        return False


class OrderService:
    def __init__(
        self,
        table_name: str,
        client: Any = None,
        secret_provider: Optional[SecretProvider] = None,
    ) -> None:
        self._table_name = table_name
        self._table = client if client is not None else _get_dynamodb_resource().Table(table_name)
        self._secret_provider = secret_provider

    def _resolve_privacy_secret(self) -> str:
        """Resolve the internal privacy secret through the process-wide provider.

        Provider selection comes only from configuration, never from request
        data. The default provider/cache survives multiple invocations in the
        same Lambda execution environment; injected providers remain scoped to
        their service instance. Provider errors map to the fail-closed 400 path.
        """
        try:
            provider = self._secret_provider
            if provider is None:
                provider = get_default_secret_provider()
                self._secret_provider = provider
            material = provider.resolve()
        except SecretProviderError as exc:
            log_secret_provider_failure(exc, configured_provider_name())
            raise validation_error(exc.public_message) from None
        if not material.value:
            raise validation_error("Internal secret not configured")
        return material.value

    def _require_privacy_auth(self, context: Optional[Dict[str, Any]], permission: str) -> None:
        if not context or not context.get("project"):
            raise validation_error("Missing project context")
        expected_project = os.environ.get("ORDERS_PROJECT_NAME")
        if not expected_project:
            raise validation_error("Project not configured")
        if context.get("project") != expected_project:
            raise validation_error("Project mismatch")
        if not context.get("authorized"):
            raise validation_error("Unauthorized privacy operation")
        if not context.get(permission):
            raise validation_error(f"Missing permission {permission}")
        # Internal trust boundary: secret must be configured and token must match.
        # The provider remains ENV by default; no request field can select it.
        internal_secret = self._resolve_privacy_secret()
        token = context.get("internal_token")
        if not token:
            raise validation_error("Internal token missing")
        # Use the existing constant-time privacy contract, with a fail-closed
        # ASCII/length guard for provider-supplied material.
        if not _constant_time_token_match(token, internal_secret):
            raise validation_error("Internal trust boundary violation")

    def create_order(
        self,
        raw_body: Any,
        subject_id: Optional[str | OwnerIdentity | OrderIdentity] = None,
        identity: Optional[OrderIdentity] = None,
    ) -> Dict[str, Any]:
        # MO-RC4-P02: Jede Bestellung gehoert genau einem verifizierten Benutzer.
        # Der Body kann die Zuordnung nicht setzen (validate_create_order lehnt
        # Fremdfelder wie "subjectId" mit 400 ab).
        # MO-RC4-P02A: Aufgeloeste Identitaet (Consumer/Owner/Actor) ist optional
        # additiv; ohne sie bleibt der P02-Vertrag (nur subjectId) gueltig.
        identity_fields: Dict[str, Any] = {}
        if isinstance(subject_id, (OwnerIdentity, OrderIdentity)):
            positional_identity = subject_id
            if isinstance(positional_identity, OwnerIdentity):
                positional_identity = OrderIdentity(
                    consumer_id=positional_identity.consumer_id,
                    owner_type=positional_identity.owner_type,
                    owner_id=positional_identity.owner_id,
                    actor_type=positional_identity.actor_type,
                    actor_id=positional_identity.actor_id,
                    identity_version=positional_identity.identity_version,
                    verification_context=positional_identity.verification_context,
                )
            if identity is not None and identity != positional_identity:
                raise validation_error("Order owner identity mismatch")
            identity = positional_identity
            subject_id = None
        if identity is not None:
            if identity.owner_type != OWNER_TYPE_USER:
                raise validation_error(
                    f"Unsupported order owner type '{identity.owner_type}'"
                )
            if subject_id is not None and subject_id != identity.owner_id:
                raise validation_error("Order owner identity mismatch")
            subject_id = identity.owner_id
            identity_fields = identity.to_item_fields()
        subject_id = _require_valid_subject_id(subject_id)
        input_data = validate_create_order(raw_body)
        now = now_iso()
        order_id = generate_order_id()

        if "agentOrder" in input_data:
            item: Dict[str, Any] = {
                "pk": f"{ORDER_ID_PREFIX}{order_id}", "sk": ORDER_SK,
                "orderId": order_id, "orderType": ORDER_TYPE_AGENT,
                "status": "PENDING", "agentOrder": input_data["agentOrder"],
                "agentOrderFingerprint": agent_order_fingerprint(input_data["agentOrder"]),
                "createdAt": now, "updatedAt": now, "version": 1,
                "gsi1pk": GSI1_PK, "gsi1sk": now,
                "deliveryState": DELIVERY_PENDING,
            }
            item["subjectId"] = subject_id
            item["gsi2pk"] = f"{GSI2_PK_PREFIX}{subject_id}"
            item["gsi2sk"] = f"{ORDER_ID_PREFIX}{order_id}#{now}"
            item.update(identity_fields)
            self._table.put_item(Item=item)
            return to_public_order(item)

        items = [
            {**item, "lineTotal": item["quantity"] * item["unitPrice"]}
            for item in input_data["items"]
        ]
        total_amount = sum(item["lineTotal"] for item in items)

        item: Dict[str, Any] = {
            "pk": f"{ORDER_ID_PREFIX}{order_id}",
            "sk": ORDER_SK,
            "orderId": order_id,
            "status": "PENDING",
            # MO-RC4-P02E: fachlicher Verarbeitungstyp (Default "generic").
            "orderType": input_data["orderType"],
            "customer": input_data["customer"],
            "items": items,
            "currency": input_data["currency"],
            "totalAmount": total_amount,
            "createdAt": now,
            "updatedAt": now,
            "version": 1,
            "gsi1pk": GSI1_PK,
            "gsi1sk": now,
            # Zustellung ist von der fachlichen Verarbeitung getrennt.
            "deliveryState": DELIVERY_PENDING,
        }
        if "orderDescription" in input_data:
            item["orderDescription"] = input_data["orderDescription"]

        # Ownership ist ab MO-RC4-P02 garantiert (siehe oben) und wird dauerhaft
        # gespeichert; GSI2 macht die Bestellung fuer Privacy-Lookups auffindbar.
        item["subjectId"] = subject_id
        item["gsi2pk"] = f"{GSI2_PK_PREFIX}{subject_id}"
        item["gsi2sk"] = f"{ORDER_ID_PREFIX}{order_id}#{now}"
        # P02A: Consumer-/Owner-/Actor-Trennung (nur bei aufgeloester Identitaet).
        # subjectId und GSI2 bleiben unveraendert -> Privacy-Abfragen bleiben gueltig.
        if identity_fields:
            item.update(identity_fields)

        self._table.put_item(Item=item)

        return to_public_order(item)

    def mark_delivery_state(self, order_id: str, state: str) -> None:
        """Setzt den Zustellzustand nach einem Sendeversuch (MO-RC4-P02F).

        Bewusst OHNE Bedingung: Der Aufrufer besitzt in diesem Moment keinen
        Lease-Anspruch (POST-Pfad). Der Recovery-Pfad nutzt eigene Claims.
        Ein Fehler hier darf die API-Antwort nicht veraendern (Aufrufer faengt).
        """
        if state not in DELIVERY_STATES:
            raise validation_error(f"Invalid delivery state '{state}'")
        self._table.update_item(
            Key={"pk": f"{ORDER_ID_PREFIX}{order_id}", "sk": ORDER_SK},
            UpdateExpression=(
                "SET deliveryState = :state, lastDeliveryAt = :now, "
                "deliveryAttempts = if_not_exists(deliveryAttempts, :zero) + :one"
            ),
            ExpressionAttributeValues={":state": state, ":now": now_iso(), ":zero": 0, ":one": 1},
        )

    def _get_raw_order(self, order_id: str) -> Optional[Dict[str, Any]]:
        """Vollstaendiges Order-Item (ConsistentRead), ohne Autorisierung."""
        result = self._table.get_item(
            Key={"pk": f"{ORDER_ID_PREFIX}{order_id}", "sk": ORDER_SK},
            ConsistentRead=True,
        )
        return result.get("Item")

    def prepare_dispatch(self, order_id: str, identity: OrderIdentity) -> Dict[str, Any]:
        """Bind one server-generated work id before sending the stored order."""
        item = self._get_raw_order(order_id)
        if item is None or not authorize_order_access(item, identity):
            raise order_not_found(order_id)
        if item.get("orderType") != ORDER_TYPE_AGENT:
            raise DispatchRejected("not_agent_order", "Order is not an agent execution order")
        if item.get("status") == "CANCELLED":
            raise DispatchRejected("order_cancelled", "Cancelled orders are not dispatched")
        agent_order = item.get("agentOrder") or {}
        stored_fingerprint = item.get("agentOrderFingerprint")
        if not stored_fingerprint:
            raise DispatchRejected("fingerprint_missing", "Order has no execution fingerprint")
        if stored_fingerprint != agent_order_fingerprint(agent_order):
            raise DispatchRejected("fingerprint_mismatch", "Stored execution definition changed")
        if item.get("expectedWorkId"):
            return {"orderId": order_id, "workId": item["expectedWorkId"], "reused": True,
                    "dispatchStatus": (item.get("dispatch") or {}).get("status")}
        work_id = new_work_id()
        try:
            self._table.update_item(
                Key={"pk": f"{ORDER_ID_PREFIX}{order_id}", "sk": ORDER_SK},
                UpdateExpression="SET expectedWorkId = :w, #d = :d, updatedAt = :u",
                ConditionExpression="attribute_exists(pk) AND attribute_not_exists(expectedWorkId)",
                ExpressionAttributeNames={"#d": "dispatch"},
                ExpressionAttributeValues={":w": work_id, ":d": {"status": "PENDING", "boundAt": now_iso()}, ":u": now_iso()},
            )
        except Exception as err:
            if is_conditional_check_failed(err):
                current = self._get_raw_order(order_id) or {}
                if current.get("expectedWorkId"):
                    return {"orderId": order_id, "workId": current["expectedWorkId"], "reused": True}
                raise DispatchRejected("dispatch_bind_failed", "Work id could not be bound") from err
            raise
        return {"orderId": order_id, "workId": work_id, "reused": False,
                "dispatchStatus": "PENDING"}

    def dispatch_envelope(self, order_id: str, work_id: str) -> Dict[str, Any]:
        item = self._get_raw_order(order_id)
        if item is None:
            raise order_not_found(order_id)
        if item.get("expectedWorkId") != work_id:
            raise DispatchRejected("work_mismatch", "Work id is not bound to this order")
        return build_dispatch_envelope(item, work_id)

    def mark_dispatch_sent(self, order_id: str, work_id: str, message_id: str) -> Dict[str, Any]:
        item = self._get_raw_order(order_id)
        if item is None or item.get("expectedWorkId") != work_id:
            raise DispatchRejected("work_mismatch", "Work id is not bound to this order")
        current = item.get("dispatch") or {}
        if current.get("status") == "SENT":
            if current.get("messageId") == message_id:
                return dict(current)
            raise DispatchRejected("dispatch_conflict", "Order was already dispatched")
        record = {"status": "SENT", "messageId": message_id,
                  "sentAt": now_iso(), "boundAt": current.get("boundAt")}
        self._table.update_item(
            Key={"pk": f"{ORDER_ID_PREFIX}{order_id}", "sk": ORDER_SK},
            UpdateExpression="SET #d = :d, updatedAt = :u",
            ConditionExpression="attribute_exists(pk) AND expectedWorkId = :w",
            ExpressionAttributeNames={"#d": "dispatch"},
            ExpressionAttributeValues={":d": record, ":u": now_iso(), ":w": work_id},
        )
        return record

    def apply_result(self, envelope: Dict[str, Any]) -> Dict[str, Any]:
        order_id = envelope["orderId"]
        item = self._get_raw_order(order_id)
        if item is None:
            raise order_not_found(order_id)
        if item.get("orderType") != ORDER_TYPE_AGENT:
            raise ResultRejected("not_agent_order", "Order is not an agent execution order")
        if item.get("status") == "CANCELLED":
            raise ResultRejected("order_cancelled", "Order was cancelled; result is not accepted")
        expected_correlation = ((item.get("agentOrder") or {}).get("metadata") or {}).get("requestId")
        if not expected_correlation:
            raise ResultRejected("missing_correlation", "Order has no correlation reference")
        if expected_correlation != envelope["correlationId"]:
            raise ResultRejected("correlation_mismatch", "Result does not belong to this order")
        execution = envelope["execution"]
        expected_work = item.get("expectedWorkId")
        if not expected_work:
            raise ResultRejected("work_not_bound", "Order has no server-bound work id")
        if expected_work != execution["workId"]:
            raise ResultRejected("work_mismatch", "Result does not belong to this execution")
        existing = item.get("processing")
        if isinstance(existing, dict):
            if existing.get("status") in ("COMPLETED", "FAILED"):
                if existing.get("idempotencyKey") == envelope["idempotencyKey"]:
                    stored_execution = existing.get("executionId")
                    incoming_execution = execution.get("executionId")
                    if (
                        stored_execution
                        and incoming_execution
                        and stored_execution != incoming_execution
                    ):
                        raise ResultRejected("execution_mismatch", "Result execution does not match the stored one")
                    return dict(existing)
                raise ResultRejected("already_finalised", "Order already carries a terminal result")
            if int(existing.get("attempt") or 0) > int(execution["attempt"]):
                raise ResultRejected("stale_attempt", "A newer attempt was already recorded")
        record: Dict[str, Any] = {
            "schemaVersion": "1.0",
            "status": "COMPLETED" if envelope["messageType"] == ORDER_RESULT else "FAILED",
            "attempt": execution["attempt"], "workId": execution["workId"],
            "idempotencyKey": envelope["idempotencyKey"], "messageId": envelope["messageId"],
            "completedAt": now_iso(),
        }
        if execution.get("executionId"):
            record["executionId"] = execution["executionId"]
        if envelope["messageType"] == ORDER_RESULT:
            record["result"] = envelope["payload"]
        else:
            error = envelope["payload"].get("error")
            record["error"] = error if isinstance(error, dict) else {"message": "Agent execution failed"}
        try:
            self._table.update_item(
                Key={"pk": f"{ORDER_ID_PREFIX}{order_id}", "sk": ORDER_SK},
                UpdateExpression="SET #p = :p, updatedAt = :u, #v = #v + :one",
                ConditionExpression=(
                    "attribute_exists(pk) AND attribute_not_exists(#p) "
                    "AND #status = :status AND #v = :version "
                    "AND #agentOrder.#metadata.#requestId = :correlation "
                    "AND expectedWorkId = :workId"
                ),
                ExpressionAttributeNames={
                    "#p": "processing", "#v": "version", "#status": "status",
                    "#agentOrder": "agentOrder",
                    "#metadata": "metadata", "#requestId": "requestId",
                },
                ExpressionAttributeValues={
                    ":p": record, ":u": now_iso(), ":one": 1,
                    ":status": item["status"], ":version": item["version"],
                    ":correlation": expected_correlation, ":workId": expected_work,
                },
                ReturnValues="ALL_NEW",
            )
        except Exception as err:
            if is_conditional_check_failed(err):
                refreshed = self._get_raw_order(order_id) or {}
                current = refreshed.get("processing") or {}
                if current.get("idempotencyKey") == envelope["idempotencyKey"]:
                    stored_execution = current.get("executionId")
                    incoming_execution = execution.get("executionId")
                    if (
                        stored_execution
                        and incoming_execution
                        and stored_execution != incoming_execution
                    ):
                        raise ResultRejected(
                            "execution_mismatch",
                            "Result execution does not match the stored one",
                        ) from err
                    return dict(current)
                raise ResultRejected("concurrent_result", "A result was stored concurrently") from err
            raise
        return record

    def get_order(
        self, order_id: str, identity: OrderIdentity | OwnerIdentity
    ) -> Dict[str, Any]:
        """Liest eine Order nur bei passender Owner- UND Consumer-Identitaet.

        Fremde und Legacy-Orders ohne vollstaendige Identitaet liefern 404
        (keine Existenzoffenlegung).
        """
        if not isinstance(identity, (OrderIdentity, OwnerIdentity)):
            raise order_not_found(order_id)
        item = self._get_raw_order(order_id)
        if item is None or not authorize_order_access(item, identity):
            raise order_not_found(order_id)
        public = to_public_order(item)
        if item.get("orderType") == ORDER_TYPE_AGENT and item.get("agentOrder"):
            public["agentOrder"] = to_public_agent_order(item["agentOrder"])
        if isinstance(item.get("processing"), dict):
            public["processing"] = to_public_processing(item["processing"])
        return public

    def list_orders(
        self,
        *args: Any,
        limit: Optional[int] = None,
        next_token: Optional[str] = None,
        identity: Optional[OrderIdentity | OwnerIdentity] = None,
    ) -> Dict[str, Any]:
        """Listet ausschliesslich Orders des verifizierten Owners+Consumers.

        GSI2 partitioniert nach `SUBJECT#<subjectId>`; da der Index `consumerId`
        nicht projiziert, wird jedes Item vollstaendig geladen und gefiltert
        (P02G-A-Muster). Der Cursor ist ein GSI2-`LastEvaluatedKey`.
        """
        # Integrated Mays callers use list_orders(identity, limit, token);
        # preserve the candidate form list_orders(limit, token, identity=...).
        if len(args) > 3:
            raise validation_error("Invalid order list arguments")
        if args and isinstance(args[0], (OrderIdentity, OwnerIdentity)):
            if identity is not None:
                raise validation_error("Order owner identity mismatch")
            identity = args[0]
            if len(args) > 1:
                if limit is not None:
                    raise validation_error("Conflicting order list limits")
                limit = args[1]
            if len(args) > 2:
                if next_token is not None:
                    raise validation_error("Conflicting pagination tokens")
                next_token = args[2]
        else:
            if args:
                if limit is not None:
                    raise validation_error("Conflicting order list limits")
                limit = args[0]
            if len(args) > 1:
                if next_token is not None:
                    raise validation_error("Conflicting pagination tokens")
                next_token = args[1]
            if len(args) > 2:
                if identity is not None:
                    raise validation_error("Order owner identity mismatch")
                identity = args[2]
        if not isinstance(identity, (OrderIdentity, OwnerIdentity)):
            raise validation_error("Verified order identity required")
        if not isinstance(limit, int) or isinstance(limit, bool):
            raise validation_error("Invalid order list limit")
        if next_token is not None and not isinstance(next_token, str):
            raise validation_error("Invalid pagination token")

        last_key = decode_next_token(next_token) if next_token else None
        collected: List[Dict[str, Any]] = []
        seen = set()
        pages = 0

        try:
            while len(collected) < limit and pages < MAX_LIST_PAGES:
                pages += 1
                query_kwargs: Dict[str, Any] = {
                    "IndexName": GSI2_NAME,
                    "KeyConditionExpression": "gsi2pk = :pk",
                    "ExpressionAttributeValues": {
                        ":pk": f"{GSI2_PK_PREFIX}{identity.owner_id}"
                    },
                    # Nur projizierte Attribute anfragen (P02G-A-Befund).
                    "ProjectionExpression": "orderId",
                    "ScanIndexForward": False,
                    "Limit": limit,
                }
                if last_key:
                    query_kwargs["ExclusiveStartKey"] = last_key
                result = self._table.query(**query_kwargs)

                for entry in result.get("Items", []):
                    order_id = entry.get("orderId")
                    if not order_id or order_id in seen:
                        continue
                    seen.add(order_id)
                    item = self._load_order_item(order_id)
                    if item is None or not authorize_order_access(item, identity):
                        continue
                    collected.append(item)
                    if len(collected) >= limit:
                        break

                last_key = result.get("LastEvaluatedKey")
                if not last_key:
                    break
        except Exception as err:
            if is_validation_exception(err):
                # z. B. alter GSI1-Cursor, der zu GSI2 nicht passt
                raise validation_error(
                    "Invalid pagination token or query",
                    {"path": "nextToken"},
                ) from err
            raise

        collected.sort(key=lambda entry: entry.get("createdAt", ""), reverse=True)
        orders = [to_list_item(item) for item in collected]

        response: Dict[str, Any] = {"orders": orders, "count": len(orders)}
        encoded = encode_next_token(last_key)
        if encoded:
            response["nextToken"] = encoded
        return response

    def update_order_status(
        self, order_id: str, status: str, identity: OrderIdentity | OwnerIdentity
    ) -> Dict[str, Any]:
        """Aendert den Status nur bei passender Owner- UND Consumer-Identitaet.

        Die Autorisierung ist Teil DERSELBEN Conditional-Expression wie Status
        und Version (kein TOCTOU, kein ungeschuetzter Fallback-Write).
        """
        if not isinstance(identity, (OrderIdentity, OwnerIdentity)):
            raise order_not_found(order_id)
        item = self._get_raw_order(order_id)
        if item is None or not authorize_order_access(item, identity):
            raise order_not_found(order_id)

        current_status = item.get("status")
        if not can_transition(current_status, status):
            raise invalid_transition(current_status, status)

        try:
            result = self._table.update_item(
                Key={"pk": f"{ORDER_ID_PREFIX}{order_id}", "sk": ORDER_SK},
                UpdateExpression=(
                    "SET #status = :newStatus, updatedAt = :now, "
                    "#version = if_not_exists(#version, :zero) + :one"
                ),
                ConditionExpression=(
                    "attribute_exists(pk) AND #status = :currentStatus "
                    "AND #subjectId = :owner AND #consumerId = :consumer"
                ),
                ExpressionAttributeNames={
                    "#status": "status",
                    "#version": "version",
                    "#subjectId": "subjectId",
                    "#consumerId": "consumerId",
                },
                ExpressionAttributeValues={
                    ":newStatus": status,
                    ":currentStatus": current_status,
                    ":owner": identity.owner_id,
                    ":consumer": identity.consumer_id,
                    ":now": now_iso(),
                    ":zero": 0,
                    ":one": 1,
                },
                ReturnValues="ALL_NEW",
            )
            return to_public_order(result["Attributes"])
        except Exception as err:
            if is_conditional_check_failed(err):
                fresh = self._get_raw_order(order_id)
                # Kein Fallback-Write: fremd/verschwunden -> 404, sonst 409.
                if fresh is None or not authorize_order_access(fresh, identity):
                    raise order_not_found(order_id) from err
                raise conflicted_update() from err
            raise

    def _load_order_item(self, order_id: str) -> Optional[Dict[str, Any]]:
        """Laedt das vollstaendige Order-Item (ConsistentRead).

        GSI2 projiziert nur einen Teil der Attribute (kein `consumerId`, keine
        Verarbeitungsfelder). Eine Query mit nicht projizierten Feldern wuerde
        in DynamoDB fehlschlagen; deshalb wird nach der Query je Order geladen.
        """
        result = self._table.get_item(
            Key={"pk": f"{ORDER_ID_PREFIX}{order_id}", "sk": ORDER_SK},
            ConsistentRead=True,
        )
        return result.get("Item")

    def inspect_subject(self, subject_id: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        self._require_privacy_auth(context, "privacy_inspect")

        if not subject_id or not isinstance(subject_id, str):
            raise validation_error("Invalid subjectId")

        # Query GSI2 for orders linked to subject (vollstaendig paginiert:
        # MO-RC4-P02 — ein Benutzer kann mehr Bestellungen haben als eine
        # DynamoDB-Seite (1 MB) zurueckgibt).
        scope = privacy_scope_consumer(context)
        items = []
        last_evaluated_key = None
        try:
            while True:
                query_kwargs: Dict[str, Any] = {
                    "IndexName": GSI2_NAME,
                    "KeyConditionExpression": "gsi2pk = :pk",
                    "ExpressionAttributeValues": {":pk": f"{GSI2_PK_PREFIX}{subject_id}"},
                    # Nur projizierte Attribute anfragen (GSI2 kennt die
                    # Verarbeitungsfelder nicht) und je Order vollstaendig laden.
                    "ProjectionExpression": "orderId",
                }
                if last_evaluated_key:
                    query_kwargs["ExclusiveStartKey"] = last_evaluated_key
                result = self._table.query(**query_kwargs)
                for entry in result.get("Items", []):
                    order_id = entry.get("orderId")
                    if not order_id:
                        continue
                    item = self._load_order_item(order_id)
                    if item is None:
                        continue
                    if not item_in_privacy_scope(item, scope):
                        continue
                    items.append(item)
                last_evaluated_key = result.get("LastEvaluatedKey")
                if not last_evaluated_key:
                    break
        except Exception:
            # Technical failure must not be reported as successful empty result
            return {
                "subjectId": subject_id,
                "status": "BLOCKED",
                "affectedRecords": 0,
                "orderReferences": [],
                "dataCategories": [],
                "limitations": ["GSI2 query failed"],
            }
        order_refs = []
        for item in items:
            oid = item.get("orderId")
            if oid:
                order_refs.append(oid)

        data_categories = []
        if any("orderDescription" in entry for entry in items):
            data_categories.append("orderDescription")
        if items:
            # Determine which personal data fields exist in first item
            cust = items[0].get("customer", {})
            if isinstance(cust, dict):
                if "name" in cust:
                    data_categories.append("customer.name")
                if "email" in cust:
                    data_categories.append("customer.email")

        # MO-RC4-P02G-A: datensparsame Kennzeichnung, KEINE Ergebnisinhalte.
        summary = processing_summary(items)
        if summary["hasProcessingResult"]:
            data_categories.append("processing.result")
        if summary["hasProcessingError"]:
            data_categories.append("processing.error")

        return {
            "subjectId": subject_id,
            "status": "COMPLETED",
            "affectedRecords": len(order_refs),
            "orderReferences": order_refs,
            "dataCategories": data_categories,
            "hasProcessingResult": summary["hasProcessingResult"],
            "hasProcessingError": summary["hasProcessingError"],
            "processingStates": summary["processingStates"],
            "limitations": [],
        }

    def export_subject(self, subject_id: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        self._require_privacy_auth(context, "privacy_export")

        if not subject_id or not isinstance(subject_id, str):
            raise validation_error("Invalid subjectId")

        operation_id = str(uuid.uuid4())
        scope = privacy_scope_consumer(context)
        orders = []
        last_evaluated_key = None
        limitations = []
        # Pagination loop
        try:
            while True:
                query_kwargs = {
                    "IndexName": GSI2_NAME,
                    "KeyConditionExpression": "gsi2pk = :pk",
                    "ExpressionAttributeValues": {":pk": f"{GSI2_PK_PREFIX}{subject_id}"},
                    # Nur projizierte Attribute anfragen; Details je Order laden.
                    "ProjectionExpression": "orderId",
                }
                if last_evaluated_key:
                    query_kwargs["ExclusiveStartKey"] = last_evaluated_key
                result = self._table.query(**query_kwargs)
                for entry in result.get("Items", []):
                    order_id = entry.get("orderId")
                    if not order_id:
                        continue
                    item = self._load_order_item(order_id)
                    if item is None:
                        continue
                    if not item_in_privacy_scope(item, scope):
                        continue
                    # Build minimal export view, exclude internal fields
                    export_item = {
                        "orderId": item.get("orderId"),
                        "status": item.get("status"),
                        "createdAt": item.get("createdAt"),
                        "customer": {
                            "name": item.get("customer", {}).get("name"),
                            "email": item.get("customer", {}).get("email"),
                        },
                    }
                    # Optional fields
                    if "totalAmount" in item:
                        export_item["totalAmount"] = item["totalAmount"]
                    if "currency" in item:
                        export_item["currency"] = item["currency"]
                    if "orderDescription" in item:
                        export_item["orderDescription"] = item["orderDescription"]
                    # MO-RC4-P02G-A: Ergebnis-/Verarbeitungsfelder vollstaendig
                    # in die Auskunft aufnehmen (nur vorhandene Felder).
                    for field in (
                        FIELD_PROCESSING_STATE,
                        FIELD_PROCESSING_ATTEMPT_ID,
                        FIELD_RESULT,
                        "completedAt",
                        FIELD_PROCESSING_ERROR,
                    ):
                        if field in item:
                            export_item[field] = item[field]
                    orders.append(export_item)
                last_evaluated_key = result.get("LastEvaluatedKey")
                if not last_evaluated_key:
                    break
        except Exception as err:
            # Technical failure must be explicit, do not return partial data as complete
            return {
                "schemaVersion": "1.0",
                "operationId": operation_id,
                "subjectId": subject_id,
                "status": "BLOCKED",
                "exportedAt": now_iso(),
                "recordCount": 0,
                "orders": [],
                "limitations": ["GSI2 query failed"],
            }

        return {
            "schemaVersion": "1.0",
            "operationId": operation_id,
            "subjectId": subject_id,
            "status": "COMPLETED" if not limitations else "PARTIALLY_COMPLETED",
            "exportedAt": now_iso(),
            "recordCount": len(orders),
            "orders": orders,
            "limitations": limitations,
        }

    def erase_subject(self, subject_id: str, context: Optional[Dict[str, Any]] = None, options: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        self._require_privacy_auth(context, "privacy_erase")

        if not subject_id or not isinstance(subject_id, str):
            raise validation_error("Invalid subjectId")

        opts = options or {}
        mode = opts.get("mode", "PREVIEW").upper()
        policy = opts.get("policy")
        if policy:
            policy = policy.upper()
        else:
            policy = None

        if mode not in ("PREVIEW", "EXECUTE"):
            raise validation_error("Invalid mode")
        if policy and policy not in ("ERASE", "ANONYMIZE", "RETAIN"):
            raise validation_error("Invalid policy")

        operation_id = str(uuid.uuid4())
        affected = []
        last_evaluated_key = None

        # Collect items via GSI2
        try:
            while True:
                query_kwargs = {
                    "IndexName": GSI2_NAME,
                    "KeyConditionExpression": "gsi2pk = :pk",
                    "ExpressionAttributeValues": {":pk": f"{GSI2_PK_PREFIX}{subject_id}"},
                    # consumerId is not projected by GSI2. Only the orderId is
                    # read from the index; the complete item (including
                    # consumerId/version) is loaded consistently below before
                    # the optional consumer-scope filter is applied.
                    "ProjectionExpression": "orderId",
                }
                if last_evaluated_key:
                    query_kwargs["ExclusiveStartKey"] = last_evaluated_key
                result = self._table.query(**query_kwargs)
                items = result.get("Items", [])
                for entry in items:
                    order_id = entry.get("orderId")
                    if not order_id:
                        continue
                    item = self._load_order_item(order_id)
                    if item is None:
                        continue
                    affected.append({
                        "pk": item.get("pk"),
                        "sk": item.get("sk"),
                        "orderId": item.get("orderId"),
                        "subjectId": item.get("subjectId"),
                        "version": item.get("version"),
                        "orderType": item.get("orderType"),
                        # P02B: fuer den optionalen Consumer-Scope-Filter
                        "consumerId": item.get("consumerId"),
                    })
                last_evaluated_key = result.get("LastEvaluatedKey")
                if not last_evaluated_key:
                    break
        except Exception:
            return {
                "operationId": operation_id,
                "subjectId": subject_id,
                "status": "BLOCKED",
                "affectedRecords": 0,
                "deletedRecords": 0,
                "anonymizedRecords": 0,
                "retainedRecords": 0,
                "failedRecords": 0,
                "limitations": ["GSI2 not available"],
                "completedAt": now_iso(),
            }

        scope = privacy_scope_consumer(context)
        if scope is not None:
            in_scope = [entry for entry in affected if item_in_privacy_scope(entry, scope)]
            excluded = len(affected) - len(in_scope)
            affected = in_scope
        else:
            excluded = 0
        scope_limitations = (
            [f"{excluded} record(s) outside consumer scope were not touched"]
            if excluded
            else []
        )

        if mode == "PREVIEW":
            planned_deletes = 0
            planned_retentions = 0
            if policy == "ERASE":
                planned_deletes = len(affected)
            elif policy == "ANONYMIZE":
                planned_deletes = 0  # anonymize counts separately
            elif policy == "RETAIN":
                planned_retentions = len(affected)
            return {
                "operationId": operation_id,
                "subjectId": subject_id,
                "status": "PREVIEW",
                "affectedRecords": len(affected),
                "plannedDeletes": planned_deletes if policy == "ERASE" else 0,
                "plannedAnonymizations": len(affected) if policy == "ANONYMIZE" else 0,
                "plannedRetentions": planned_retentions,
                "limitations": list(scope_limitations),
                "completedAt": now_iso(),
            }

        # EXECUTE mode - policy must be explicitly provided
        if not policy:
            return {
                "operationId": operation_id,
                "subjectId": subject_id,
                "status": "BLOCKED",
                "affectedRecords": len(affected),
                "deletedRecords": 0,
                "anonymizedRecords": 0,
                "retainedRecords": 0,
                "skippedRecords": 0,
                "failedRecords": 0,
                "limitations": ["Missing explicit retention policy"],
                "completedAt": now_iso(),
            }
        # EXECUTE mode
        deleted = 0
        anonymized = 0
        retained = 0
        failed = 0
        skipped = 0
        for item in affected:
            pk = item.get("pk")
            sk = item.get("sk")
            if not pk or not sk:
                failed += 1
                continue
            try:
                if policy == "RETAIN":
                    retained += 1
                    continue
                if policy == "ERASE":
                    version = item.get("version")
                    cond_values = {":sid": subject_id}
                    cond_expr = "subjectId = :sid"
                    if version is not None:
                        cond_values[":ver"] = version
                        cond_expr += " AND version = :ver"
                    self._table.delete_item(
                        Key={"pk": pk, "sk": sk},
                        ConditionExpression=cond_expr,
                        ExpressionAttributeValues=cond_values,
                    )
                    deleted += 1
                elif policy == "ANONYMIZE":
                    version = item.get("version")
                    cond_values = {":sid": subject_id}
                    cond_expr = "subjectId = :sid"
                    if version is not None:
                        cond_values[":ver"] = version
                        cond_expr += " AND version = :ver"
                    if item.get("orderType") == ORDER_TYPE_AGENT:
                        update_expression = (
                            "REMOVE subjectId, gsi2pk, gsi2sk, gsi3pk, gsi3sk, "
                            "agentOrder, agentOrderFingerprint, expectedWorkId, "
                            "dispatch, processing"
                        )
                        expression_names = {}
                        expression_values = dict(cond_values)
                    else:
                        update_expression = (
                            "SET #c.#n = :anon, #c.#e = :anon_email "
                            "REMOVE subjectId, gsi2pk, gsi2sk, #result, #perr, #patt, "
                            "gsi3pk, gsi3sk, #desc"
                        )
                        expression_names = {
                            "#c": "customer", "#n": "name", "#e": "email",
                            "#desc": "orderDescription", "#result": "result",
                            "#perr": "processingError", "#patt": "processingAttemptId",
                        }
                        expression_values = {
                            ":anon": "ANONYMIZED",
                            ":anon_email": "anonymized@example.com",
                            **cond_values,
                        }
                    self._table.update_item(
                        Key={"pk": pk, "sk": sk},
                        UpdateExpression=update_expression,
                        ConditionExpression=cond_expr,
                        ExpressionAttributeNames=expression_names,
                        ExpressionAttributeValues=expression_values,
                    )
                    anonymized += 1
            except Exception as err:
                # MO-RC4-P02: Idempotenz. Wurde der Datensatz zwischen Query und
                # Schreiboperation bereits geloescht oder parallel geaendert,
                # ist das KEIN Fehler — es wurde nichts Fremdes veraendert.
                # Der Aufruf bleibt gefahrlos wiederholbar.
                if is_conditional_check_failed(err):
                    skipped += 1
                else:
                    failed += 1

        status = "COMPLETED"
        if failed > 0 or retained > 0:
            status = "PARTIALLY_COMPLETED"

        return {
            "schemaVersion": "1.0",
            "operationId": operation_id,
            "subjectId": subject_id,
            "status": status,
            "affectedRecords": len(affected),
            "deletedRecords": deleted,
            "anonymizedRecords": anonymized,
            "retainedRecords": retained,
            "skippedRecords": skipped,
            "failedRecords": failed,
            "limitations": list(scope_limitations),
            "completedAt": now_iso(),
        }


def create_order_service(
    table_name: str,
    client: Any = None,
    secret_provider: Optional[SecretProvider] = None,
) -> OrderService:
    return OrderService(table_name, client, secret_provider=secret_provider)
