# RIS-MO-OWNER/1 — local implementation checkpoint

**State:** IMPLEMENTED for isolated candidate code; synthetic TESTED. **Not
enabled, deployed, or released.** Technical owner approval for local
implementation and synthetic validation was confirmed by the requester.

## Implemented contract

- Additive `POST /delegated/orders` API Gateway `AWS_IAM` route; the four
  existing Cognito-JWT routes are unchanged. Lambda requires
  `RIS_MO_OWNER_ENABLED=true` and fails closed by default.
- Compact `RS256` assertion verification with a configured public JWK set,
  unique `kid`, issuer/audience pins, at most 120 seconds of validity, and
  required `RIS-MO-RESOLVER/1` version. Multiple unique `kid`s permit an
  operator-controlled overlap; private JWKs are rejected by the verifier.
- Versioned canonical request digest covers the exact operation and complete
  parsed request body. Assertions separately bind owner, consumer, tenant,
  service actor, order ID, work ID, stable idempotency key, timestamps, and
  unique `jti`.
- Order item, `jti` replay record, and idempotency record are created in one
  DynamoDB transaction with conditional writes. A retry returns the existing
  order only if body digest and owner/consumer/tenant/operation/order/work/key
  binding are unchanged. The idempotency record stores a pointer, not a second
  copy of the order body. Conflicting reuse fails closed.
- RIS contains an exact-key synthetic resolver, admission-time versioned
  `ownerResolution` binding validator, assertion builder, and separate AWS
  SigV4 service authenticator. Orders create now returns
  `IDENTITY_MAPPING_UNAVAILABLE` unless an assertion provider is explicitly
  injected. Missing/stale mapping or signer fails closed; no user JWT is sent
  in the assertion-path Authorization header.

## Validation evidence

- Mays `lambda/`: full unittest discovery **593 passed**; `compileall` passed;
  deterministic `build_zip.py` completed (artifact SHA
  `4a7aa6ce062d8f2f0eaad2ae4c24c6c686c33c251575ba9ebc2795fef3a40f82`).
- Mays focused identity/owner-verifier tests include positive synthetic
  signature, invalid signature/tampering, request/operation/body binding,
  assertion expiry, key-rotation `kid` overlap, disabled-by-default route, and
  transactional replay/idempotency collision outcomes.
- RIS focused Orders/XRepo suite: **52 passed**; cross-repository contract test
  **3 passed** with `MO_ORDERS_SRC` explicitly set. Without that integration
  source, only the cross-repo test skips; no global source-path mixing.
- Terraform formatting check for the changed API module passed. No Terraform
  init/plan/apply or AWS API was run.

## Still blocked / explicit safety boundaries

- Resolver is synthetic test data only. No production RIS/Jobsearch-to-Mays
  Cognito account-linking or user mapping was created. Ingress does not enable
  a real resolver; the worker path remains fail-closed unless explicitly
  injected with a verified resolver and signer.
- No production private key was generated, stored, or provisioned. Test RSA
  material in `lambda/tests/fixtures/ris-mo-owner-test-key.json` and the matching
  RIS fixture is synthetic only and must not be deployed. Production signer
  custody, rotation operator, revocation, and compromise recovery remain
  release gates. `kid` overlap is implemented/tested, not operationally
  provisioned.
- Candidate Mays Terraform adds an IAM route, but an exact RIS caller role
  policy and approved route deployment are not wired. The route remains disabled
  by default. The active RIS provider pin remains unchanged.
- Replay/idempotency table rows have no TTL and retain order reference/binding
  hashes. No retention duration or deletion process has been authorized. Keep
  the route disabled until retention, erasure interaction, and backfill/recovery
  semantics are approved.
- No production activation, user mapping, key deployment, AWS mutation, provider
  pin change, main merge, or release occurred.
