# Restore-safe Erasure Ledger — local implementation contract

**State:** locally implemented and tested; **activation remains disabled**.
No AWS resource was created, no key/retention rule was approved, and no restore
or cutover was performed.

## Data and write contract

- When explicitly enabled, Lambda writes one independent DynamoDB ledger event
  in the same `TransactWriteItems` call as the order DELETE or ANONYMIZE update.
  A failed transaction commits neither side. An ERASE/ANONYMIZE EXECUTE request
  returns `BLOCKED` before mutation if the ledger is disabled or key/table
  configuration cannot be resolved.
- The ledger table is separate from the Orders table, has point-in-time recovery
  and server-side encryption, and has **no TTL**. It is count-gated off by
  default; Terraform marks it `prevent_destroy` once provisioned.
- Event `orderRefs`, `subjectRef`, and consumer scope are purpose-separated
  HMAC-SHA256 pseudonyms. The event also contains the action, deterministic
  event/idempotency key, completion timestamps/status, counts, and an integrity
  digest. It does not store raw order ID or subject ID. `consumerId` in the
  ledger payload is likewise pseudonymized.
- The deterministic event key is derived from ledger key, consumer, subject,
  order and operation/version. The conditional ledger Put and order condition
  are in one transaction: retry cannot mutate the order twice, and a duplicate
  event causes the entire transaction to cancel.
- The HMAC key is a separate out-of-band Secrets Manager secret, never managed
  or output by Terraform. Expected `SecretString` structure is
  `{"activeKeyId":"v1","keys":{"v1":"<at-least-32-byte-key>"}}`.
  This is an implementation shape only, not approval of rotation or retention.
  Keep historical key IDs/material available for reconciliation until approved
  deletion; the actual policy remains open.
- Prepared IAM wiring grants no KMS `Decrypt` permission for a customer-managed
  key. A CMK-encrypted HMAC secret needs a separately reviewed exact-key
  permission and key-policy change before activation.

## Restore reconciliation and limits

The emitted event fields match the offline `ErasureEvent` contract and can be
validated by `installer.core.order_erasure_ledger`. Restore snapshots must
provide the same purpose-separated pseudonymous order/subject/consumer
references; the offline helper functions in that module define the matching
calculation. Reconciliation remains an offline plan. The existing cutover API
continues to reject cutover; this implementation does not create a production
restore workflow, ledger export command, or independent AWS evidence.

Before any future activation, owner/legal approval must set ledger and backup
retention, key access/rotation/history/deletion, restore evidence and operator
roles. `erasure_ledger_enabled` stays `false` until those decisions and a
separate operational release are documented. Disabling after provisioning is
not a deletion procedure; `prevent_destroy` intentionally blocks silent
removal.

## Validation evidence

- `lambda/tests/test_erasure_ledger.py`: synthetic transaction composition,
  domain-separated pseudonyms, deterministic retry key, and configuration
  invariants.
- `lambda/tests/test_order_service.py`: ledger-enabled synthetic erase and
  anonymize paths, ledger-disabled fail-closed behavior, and transaction
  failure not reported as success.
- `installer/tests/test_erasure_ledger_runtime_contract.py`: runtime event
  parses and verifies under the existing restore planner contract.
- No Terraform apply/plan against a backend, AWS operation, deployment, or
  production data test was run.
