# MO-RIS-DSGVO-IMPLEMENTATION-03 — Package B: Restore-safe erasure ledger

**Status:** IN PROGRESS — local implementation and focused tests complete; not
activated or deployed.
**Baseline:** Mays-Orders `80f340b61d6f3e3f8efa3c6acdc82840c6c08f77`
**Branch:** `feature/mo-dsgvo-final-verification-01`

## Scope and implementation

- `lambda/src/erasure_ledger.py` builds a single conditional DynamoDB
  `TransactWriteItems` request for order DELETE/ANONYMIZE plus an append-only
  independent ledger event.
- Order, subject and consumer refs use purpose-separated HMAC-SHA256; event IDs
  are deterministic by owner/order/action/version. Mutation conditions bind
  subject, consumer and observed version; duplicate event writes are
  conditional, and DynamoDB transactions make order and ledger writes atomic.
- `OrderService.erase_subject` requires the independent ledger for EXECUTE ERASE
  and ANONYMIZE. Missing/disabled configuration returns BLOCKED before any write.
- Terraform prepares an independent, encrypted, PITR-enabled table, exact-ARN
  transaction/secret permissions, and Lambda references behind
  `erasure_ledger_enabled = false` by default. No TTL is configured; ledger
  destruction is prevented after creation.
- Runtime ledger events satisfy the existing offline `ErasureEvent` verifier.
  The offline restore planner remains non-mutating and cutover remains blocked.

## Decisions deliberately left open

No retention duration, HMAC key lifecycle, custom KMS key, secret value, AWS
resource, restore, cutover, or production activation is selected. The secret
payload shape and Terraform gate are technical preparation, not approval. An
operator must preserve historical key versions for reconciliation. A separate
operational export/reconciliation execution and approval is still required.

## Evidence

- `lambda/tests/test_erasure_ledger.py`: 8 focused PASS.
- `lambda/tests/test_order_service.py`: 75 focused PASS.
- `installer/tests/test_erasure_ledger_runtime_contract.py`: 2 focused PASS;
  event accepted by existing offline planner and Terraform gates/IAM statically
  checked.
- Lambda `compileall`: PASS.
- Terraform `fmt -check`: PASS; `init -backend=false` and `validate`: PASS.
  No plan/backend/AWS operation was run.

## Remaining work

Review IAM transaction authorization and approved secret/KMS/key-history rules;
provide a controlled ledger export format for restore planning; decide ledger
retention; run broader tests only if technically required; integrate Package A/C
after branch review. Keep feature `IN PROGRESS` until those boundaries and
cross-package evidence are resolved. No production rollout is authorized.
