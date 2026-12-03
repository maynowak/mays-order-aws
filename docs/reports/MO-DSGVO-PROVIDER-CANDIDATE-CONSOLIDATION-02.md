# MO-DSGVO-PROVIDER-CANDIDATE-CONSOLIDATION-02

## RIS delegated-owner local follow-up — 2026-12-03

- On the full DSGVO candidate checkout based at `0709a7e99c07dc3e69f5e1138fb97cfdc4f997b9`,
  implemented an additive `POST /delegated/orders` API Gateway `AWS_IAM` route;
  existing `POST /orders` remains JWT-authenticated. Handler verifies the
  RS256 assertion against configured public keys/issuer/audience and binds it to
  exact method, path, body digest, expiry and claims. It maps the verified
  gateway IAM principal exactly to a consumer and requires assertion consumer
  equality; owner/actor are taken only from verified claims.
- Order and idempotency binding are conditional puts in one transaction on the
  existing Orders table. Same binding retries resolve the existing order;
  conflicts reject. Erasure/anonymization atomically replaces the active
  binding with a hash-only tombstone (still pseudonymous; no owner, consumer, or
  order fields), blocking replay after order removal.
- Validation: Lambda `unittest discover` **600 passed**, `compileall` passed,
  deterministic archive **70,770 bytes**, SHA-256
  `26bef41399a9692433728a343a6005ff1e3d6ba776a7fc57fff39539aebd555d`.
  The official exact-candidate unified-runner invocation was **BLOCKED at
  provenance** because the source checkout is modified; it requires a clean
  checkout at exact SHA `0709a7e`. Separately, the runner's same child-process
  isolation/support wrapper executed the allowlisted `XREPO_CONTRACT_16` nodes
  against the modified source worktree: **16 passed, 0 failed, 0 skipped**,
  including the RIS assertion-verifier/request-binding node. This is local
  test evidence, not official provenance acceptance. The unfiltered
  `XREPO_CONTRACT` profile was also run in isolation: **137 passed / 3 failed**;
  the three failures are two addition-agent return-shape expectations and one
  corresponding end-to-end expectation, outside the 16-node allowlist. They
  remain visible and are not represented as a pass.
- Local branch only; no provider pin update/activation, deployment, AWS
  mutation, erasure activation, or Main merge. The registered candidate
  baseline and active RIS pin remain unchanged. The superseded historical
  report `MO-RIS-MO-OWNER-IMPLEMENTATION-01.md` remains a record of the earlier
  withdrawn attempt; the current local task status is separately documented
  there.

**Status:** IN PROGRESS — provider Module Builder remediation passes; RIS
candidate `UPGRADE_GATE` and supported Ubuntu acceptance remain pending.
**Branch:** `feature/mo-privacy-provider-contract-01`
**Reference candidate:** `ae24b696da17cff0d0896577c9f1857853bcec8b`
**Consumer-scope fix:** `18364b9405cb630bbff94c392437a972fbfeb195`

## Consolidated existing implementation

This revision composes the prior, already implemented DSGVO candidate with the
consumer-scope correction. It does not reimplement the ledger or weaken its
contracts.

- Provider runtime uses the existing persistent erasure ledger: ERASE and
  ANONYMIZE mutations are atomic with a pseudonymized ledger event; disabled or
  invalid ledger configuration fails closed. HMAC references are
  purpose-separated; no raw subject, consumer, or order ID is written to ledger
  events.
- Existing Terraform and IAM wiring is retained: separate DynamoDB ledger with
  PITR/encryption/no TTL and `prevent_destroy`; exact resource permissions and
  Secrets Manager reference; `erasure_ledger_enabled` defaults false.
- Existing complete anonymization removes subject/consumer/owner/actor identity,
  GSI links, processing/result data, descriptions, and AgentOrder/dispatch/work
  bindings. Consumer scope remains mandatory for inspect/export/erase and
  filters each same-subject operation by exact persisted `consumerId`.
- Existing restore-contract verifier, ledger/runtime integration tests,
  retention-deadline calculator (non-executing), RIS transport components, and
  `orders-service` Module Builder ledger inputs/outputs/tests are included.
- The ledger secret value, retention deadline, erasure activation, AWS mutation,
  and deployment remain unauthorized/default-off.

## Candidate revision

- Candidate ID/version: `mo-ris-dsgvo-integration-05` / `0.1.0-alpha.2`, using
  the prior candidate identity with a new alpha revision.
- Manifest: [`provider-candidate.json`](../../provider-candidate.json).
- Provenance references the prior candidate `ae24b696…`, implementation
  commits `0cedc20…`, `99cd8e0…`, `a0ea4ad…`, `fe6d7a7…`, `3b0bdbc…`, and the
  consumer-scope commit `18364b9…`. The manifest does not contain its own
  candidate commit.
- Reproducible Lambda ZIP: `lambda/dist/lambda.zip`, 66,089 bytes; SHA-256
  `0e349d281e840f637d60a2fc9361ceb1c1c405a508d4dfae4ce3cccc009c071a`.
- Provider Lambda suite: **591 passed**. `compileall` passed. Terraform
  `fmt -check -recursive` passed. Retention calculator: **8 passed**.
- RIS candidate module generation using the existing builder: PASS. The exact
  candidate checkout was verified; all ledger inputs and output contracts
  validated; `terraform fmt`, `init -backend=false`, and `validate` passed.
- Installer regression suite: **81 passed**.
- Provider `module_builder.tests.test_module_builder`: **99 tests, 11 failed**.
  Failures include stale output/input expectations for ledger additions,
  unfiltered `privacy_secret` wiring in the generated `orders-service` module,
  and other deterministic-artifact/count/format expectations. No test was
  deselected or weakened.
- RIS XRepo Contract: **131 passed, 4 failed, 4 subtests passed**. Failures
  include three AgentBody/dispatch expectation failures and a version assertion
  still hard-coded to candidate `0.1.0-alpha.1`.
- RIS XRepo E2E: **24 passed, 15 failed**; addition-agent eligibility failures
  prevent the existing partner/bridge flows from producing results.
- Official RIS `UPGRADE_GATE` invocation is BLOCKED at provenance before test
  execution: `installer/mays-orders-test-versions.json` still requires
  `ae24b696…` / `0.1.0-alpha.1`, not this new candidate commit. The RIS pin and
  its contracts were not modified to manufacture a pass.
- Accordingly this revision is **not READY for RIS adoption**. The builder
  generation pass proves only artifact/module validity, not XRepo acceptance.

## Boundaries

The older candidate commit and branch are unchanged. No AWS/Terraform apply,
deployment, privacy/erasure activation, tag, RIS pin update, or Main merge was
performed. This report does not imply legal or live-data acceptance.

## Provider Module Builder remediation — 2026-12-03

The 11 reproduced Builder failures were corrected in Orders only:

- `module_builder/catalog.py` maps `erasure_ledger_enabled` to selected DynamoDB,
  IAM and Lambda modules, and `erasure_ledger_hmac_secret_arn` to IAM and Lambda.
- `module_builder/spec.py` excludes `privacy_secret` and its privacy-only inputs
  from the reusable `orders-service` module. This follows the binding
  `MAYS-ORDERS-MODULE-CONTRACT-01` boundary: the fixed Orders-Service module
  contains the Orders API/handler, worker, SQS, DynamoDB, IAM and Cognito; the
  complete-stack preset continues to include the separately opt-in secret module.
- The tracked Cognito-backup archive was regenerated with its existing fixed-
  timestamp builder. A generated-project rebuild now matches the source archive.
- Tests were corrected to assert exact current output/module/variable membership
  and counts, while Terraform assignment matching no longer depends on padding.
  No assertions were deleted, skipped, or relaxed.

Verified at the clean candidate descendant: Module Builder **99/99 PASS**;
Lambda compileall PASS; Lambda suite **591/591 PASS**. Updated candidate manifest
SHA-256 `f25eed52c64ca6d7b642ec7e78dba978c141bfda475e5ce9b14c467a2581996d`; candidate
Lambda ZIP remains 66,089 bytes, SHA-256
`0e349d281e840f637d60a2fc9361ceb1c1c405a508d4dfae4ce3cccc009c071a`.
Provider code commits: `f5ab155`, `0ceaeb6`, `d97f985`. The RIS QA-only source
map and candidate gate must now bind the final pushed Orders HEAD. Overall
candidate acceptance remains BLOCKED until the existing RIS `UPGRADE_GATE` and
supported Ubuntu CI pass. See
`MAYS-XREPO-DSGVO-CANDIDATE-ACCEPTANCE-11-ORDERS-EXECUTION_LOG.md`.

### Ubuntu artifact-portability follow-up — 2026-12-03

The first hosted candidate module build found that Windows CRLF checkout bytes
made the committed Lambda ZIP stale on Ubuntu. `lambda/build_zip.py` now
normalizes CRLF to LF and `installer/core/artifact_integrity.py` compares using
the same canonical bytes. Regression tests cover both directions; no handler
behavior or Terraform contract changed. The refreshed candidate artifact is
65,631 bytes / SHA-256
`fb531413775a131745aa94aeb4d3029597783b4dfca1fd5880e7dd41057a2da4`; updated
candidate manifest SHA-256 is
`bb05ace9f6a7da870c37c4232961fa1d56f0f096ba438b1ae92b94af680daddf`. Lambda
suite **592/592 PASS**, artifact-integrity tests **9/9 PASS**. Clean source
Builder regression and pushed-HEAD Linux candidate `UPGRADE_GATE` rerun remain
pending; candidate acceptance stays BLOCKED.
