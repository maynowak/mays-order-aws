# MO-RIS-DSGVO-IMPLEMENTATION-03 — Package B report

**Status:** local implementation/test checkpoint; activation, deployment, and
restore execution remain blocked.
**Date:** 2026-11-30
**Branch / baseline:** `feature/mo-dsgvo-final-verification-01` / Mays baseline
`80f340b61d6f3e3f8efa3c6acdc82840c6c08f77`
**Scope:** independent persistent erasure ledger; no AWS mutation, provider
upgrade, retention activation, or main merge.

## Delivered

1. `lambda/src/erasure_ledger.py` constructs transaction requests that atomically
   DELETE or ANONYMIZE an order and append its event to a separate DynamoDB
   ledger. Subject, consumer, and order references use purpose-separated HMAC;
   raw subject/order/consumer values are not written to the event. Stable event
    keys use owner/order/action/version, and a conditional ledger Put prevents
    repeat application. Order conditions bind the verified subject, consumer
    and observed version; transaction atomicity keeps a failed ledger write
    from committing the data mutation.
2. `lambda/src/order_service.py` routes EXECUTE ERASE and ANONYMIZE through this
   transaction. If the ledger, key, consumer identity, or runtime configuration
   is unavailable, the operation fails closed; disabled ledger returns BLOCKED
   before writes. PREVIEW remains read-only; RETAIN remains non-mutating.
3. Terraform defines an independent encrypted, PITR-enabled ledger table with
   `prevent_destroy`, and narrowly gated DynamoDB transaction plus exact-secret
   ARN permissions. `erasure_ledger_enabled` defaults false. Lambda receives
   only table/secret references; key material is loaded out-of-band from
   Secrets Manager. No TTL or arbitrary retention is set.
4. Runtime event shape is accepted by the existing offline
   `ErasureEvent`/integrity verifier. The restore planner remains offline and
   cutover stays blocked pending reconciliation evidence and separate release.

## Validation

- `python -m unittest discover -s tests -p test_erasure_ledger.py -v` from
  `lambda/`: **8 PASS**.
- `python -m unittest discover -s tests -p test_order_service.py -q` from
  `lambda/`: **75 PASS**.
- `python -m unittest installer.tests.test_erasure_ledger_runtime_contract -v`:
  **2 PASS** (runtime event and Terraform gate/IAM contract).
- `python -m compileall -q src tests` from `lambda/`: **PASS**.
- `lambda/build_zip.py`: **PASS**; deterministic bundle SHA-256
  `8ebc903fa103448ac3f37a0f3f2c5b76c6e39258bc426b5b3506dcb257ca765a`.
- `terraform fmt -check` on changed files: **PASS**.
- `terraform init -backend=false -input=false`; `terraform validate`:
  **PASS**. Init reported the pre-existing deprecated `dynamodb_table`
  backend parameter; no backend or AWS access was used. Terraform init added
  platform hashes to the lock file. Only provider checksum hashes changed;
  provider versions/selections did not change and no provider upgrade was run.
- One exploratory attempt to run `test_processing_lifecycle.py` hit an existing
  Python 3.15 test import problem (`unittest.mock` not loaded by that test
  module); it is unrelated and no code in that area was changed. It is not
  counted as a package test result.

## Boundaries and open blockers

- The ledger resource and IAM/Lambda wiring are **disabled by default**. Turning
  the gate on requires an approved retention/key policy and separate release;
  merely committing this Terraform does not activate it.
- Expected Secrets Manager JSON shape is
  `{"activeKeyId":"v1","keys":{"v1":"<key>"}}`. This shape is technical
  preparation only. Key generation, minimum entropy assurance, access review,
  historical-key retention/rotation/deletion, and any CMK policy remain open.
- The event captures pseudonymous IDs and raw `consumerId` is not stored; event
  consumer scope is HMAC pseudonymized. Restore-plan inputs must use the matching
  helper-derived pseudonymous consumer and subject references.
- Terraform currently grants `GetSecretValue` on one exact secret ARN but does
  not add customer-managed KMS decrypt permissions for a CMK-encrypted key
  secret. If a CMK is selected, its exact key policy/permission must be added
  under separate approval before enabling the feature.
- No AWS resource was created; no backup/restore, ledger export, reconciliation
  execution, or cutover occurred. The local planner still cannot claim live
  restore safety. Ledger retention and durable export lifecycle remain owner
  decisions.

**Classification:** GREEN for scoped local implementation and focused tests;
ORANGE for production activation/restoration, which remains gated. No claim of
legal compliance or production restore-fitness is made.
