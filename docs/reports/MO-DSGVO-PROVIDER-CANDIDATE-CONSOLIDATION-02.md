# MO-DSGVO-PROVIDER-CANDIDATE-CONSOLIDATION-02

**Status:** BLOCKED — provider implementation consolidated; RIS candidate module
generation passes, but full builder/XRepo/upgrade gates do not.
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
