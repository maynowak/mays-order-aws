# MO-DSGVO-PROVIDER-CANDIDATE-CONSOLIDATION-02

**Status:** IN PROGRESS — provider functionality consolidated and locally tested;
RIS full candidate generation and cross-repository acceptance still pending.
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
- The complete candidate generation through the RIS builder, installer tests,
  and Cross-Repository compatibility checks remain pending and are required
  before this report can change to READY.

## Boundaries

The older candidate commit and branch are unchanged. No AWS/Terraform apply,
deployment, privacy/erasure activation, tag, RIS pin update, or Main merge was
performed. This report does not imply legal or live-data acceptance.
