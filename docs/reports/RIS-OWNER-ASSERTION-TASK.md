# RIS owner assertion verifier — task evidence

**State:** TESTED; not deployed. This task branch is based on provider source
`db4f9e79980443de1cd3d5b688a33c0cf0eb771f`. RIS source and pin/configuration were
not changed.

## Implemented

- `POST /delegated/orders` remains behind the Cognito JWT authorizer and also
  requires a valid `RIS-MO-OWNER/1` RS256 assertion. Missing trust configuration
  fails closed. The actual HTTP method/path, canonical body digest, issuer,
  audience, time claims, required fields and signature are verified.
- Consumer identity is recomputed from the verified service JWT using the RIS
  V1 normalization (`cognito:{issuer-without-scheme-or-trailing-slash}#{client}`);
  owner identity comes only from the verified signed `ownerId` claim.
- The order and hashed idempotency binding are conditionally written atomically
  to the existing Orders table. Exact retries return the stored order;
  conflicting key reuse fails closed. No table or AWS resource was added.
- Configure the non-secret `RIS_OWNER_PUBLIC_JWKS`, `RIS_OWNER_ISSUER`, and
  `RIS_OWNER_AUDIENCE` Lambda environment values through the existing
  `additional_environment` input. Until configured, the route rejects requests.

## Validation evidence

- Lambda compileall: PASS.
- Focused owner-assertion suite: PASS (11 tests).
- Full Lambda unittest suite: PASS (251 tests).
- Exact RIS cross-repository contract node against this provider source: PASS
  (`1 passed`).
- Terraform fmt check: PASS; isolated `init -backend=false` and `validate`: PASS.
- `git diff --check`: PASS. No AWS operation or deployment was performed.
