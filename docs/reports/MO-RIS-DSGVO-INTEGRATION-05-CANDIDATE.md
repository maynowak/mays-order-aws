# MO-RIS-DSGVO-INTEGRATION-05 — provider candidate

**Candidate:** `mo-ris-dsgvo-integration-05` / `0.1.0-alpha.1`
**Branch:** `feature/mo-dsgvo-integration-05-candidate`
**Status:** isolated local candidate; not a release, deployment, or activation
approval.

## Composition

- Privacy implementation source: Package B commit `0cedc20` and Package C
  `f32f2b6` from Mays baseline `64e1341138eaae0107b811e0140db58f229d3e5c`.
- Existing RIS transport source: compatibility commit `fab567f` (includes the
  `dispatch.py`, `result_envelope.py`, dispatch/result consumer and Terraform
  result transport contract). The candidate branch composes those code paths
  with the privacy baseline; it does not alter the active RIS provider pin.
- `provider-candidate.json` is the versioned candidate identity consumed by the
  RIS builder. The generated module manifest records the exact candidate HEAD.
- Erasure ledger and internal privacy secret are default-off. No TTL, retention
  duration, AWS resource, or key is activated/provisioned by this candidate.

## Integration correction

The combined anonymization transaction now removes the complete set of
subject/consumer/owner/actor identity fields, GSI2/GSI3 links, processing/result
data, optional order description, and AgentOrder/dispatch/work binding fields.
The order mutation and pseudonymous ledger event remain in one conditional
DynamoDB transaction. The event stores no raw subject, consumer, or order ID.

The `orders-service` Module Builder preset includes the gated
`privacy_secret`/ledger module wiring, the two ledger inputs, and table name/ARN
outputs. The RIS installer builder separately accepts only a clean local source
whose candidate ID matches `provider-candidate.json`; normal mode continues to
use the unchanged `db4f9e7` pin.

## Local verification

**TESTED** against candidate source `2a35b41387f9479dd3597fc19dd3520da3d831aa`
(before this report-only evidence update):

- Lambda compile and full unit suite: **587 tests passed** (`PYTHONPATH=src`,
  from `lambda/`).
- Combined synthetic Create → Inspect → Export → Erase → atomic ledger →
  offline restore reconciliation: **1 passed**.
- Ledger contract tests: **8 passed**; Orders-Service Module Builder contract:
  **14 passed**.
- `terraform fmt -check -recursive`: **passed** for the Mays source.
- No AWS-backed test or operation was run.

RIS candidate-source builder validation, generated module Terraform checks,
owner-binding contract, and RIS transport tests are recorded in the RIS
integration branch report. These are local-only and do not activate the ledger.

## Boundaries / blockers

- RIS worker token provenance is still unverified: `_token()` can select a
  WorkItem `auth.idToken`, payload auth, or `ORDERS_ID_TOKEN`, but no trusted
  production producer was established. An Orders JWT subject is therefore not
  equated with the DSAR subject. The existing direct RIS API Package A binding
  remains valid only for authenticated direct writes.
- Jobsearch service credentials and human user tokens are distinct. Do not
  substitute a service principal for the end-user identity or accept body
  identity. A trusted delegation/reference contract is a future explicit gate.
- The offline restore planner produces a non-mutating plan only. Cutover remains
  blocked; historical rows are not backfilled or changed.
- Candidate builder support is for local generation/validation only. No module
  was installed into a live target, no Terraform apply/plan against AWS ran, and
  the active provider pin and main branches remain unchanged.
