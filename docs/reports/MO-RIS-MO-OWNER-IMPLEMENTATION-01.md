# RIS-MO-OWNER/1 — withdrawn implementation evidence

> **Status: WITHDRAWN / NOT CURRENT.** This report records a temporary local
> candidate implementation that was explicitly reverted from the Mays
> consolidation branch. It does not describe or validate the current Mays
> Orders API or code. Do not use it as an integration contract or release
> evidence.

## Historical record

The candidate was introduced in commit `deccdd8` and its evidence counts were
refreshed in `22b94c7` and `3b94711`. It added `POST /delegated/orders` with
`AWS_IAM`, an RS256 RIS-MO-OWNER/1 assertion verifier, and transactional replay
and idempotency persistence. That was new provider-side functionality, outside
the approved consolidation scope, and was removed by the non-destructive
revert commits `9adb2fe`, `5a55a05`, and `83e6c00`.

The historical candidate run reported 593 Mays Lambda tests passing, including
six owner-assertion tests; RIS cross-repository tests were run against that
temporary candidate. These results are **historical only** and do not apply to
the reverted branch. After the revert, the current Mays Lambda suite passed
587 tests, `compileall` passed, and the deterministic bundle was rebuilt at
SHA-256 `f478d046cfadc11b98512f718e04662fd5a6f86f96c5d0d31e2df2b68a6f1906`.
The synthetic private-key fixture, verifier, added route, feature gate, and
transaction extensions were all removed by the revert.

## Preserved boundary

- Existing consolidated Mays-Orders extensions remain on
  `feature/mo-dsgvo-integration-05-candidate`; the branch itself is retained.
- The original integrated provider pin remains
  `db4f9e79980443de1cd3d5b688a33c0cf0eb771f` in `provider-candidate.json`.
- The original pinned integration proof remains unchanged and remains the
  evidence for that pinned provider version.
- No substitute provider functionality was developed here. Any future
  provider-side requirement belongs in a separate change request for the
  independent Mays-Orders development stream.

## Separate RIS-approved candidate task — 2026-12-03

The preceding WITHDRAWN status remains accurate for the earlier reverted
implementation and its commits. A later, separately approved task now contains
local source changes on the full DSGVO candidate checkout based at
`0709a7e99c07dc3e69f5e1138fb97cfdc4f997b9`: `POST /delegated/orders` is
API-Gateway `AWS_IAM`/SigV4 protected, validates the RS256 owner assertion,
binds the gateway principal exactly to its configured consumer, and atomically
persists order plus idempotency binding in the existing Orders table. Erasure
replaces the binding with a hash-only tombstone. Ordinary `/orders` remains
Cognito JWT protected. Delegated-order regressions are included in the **600
passing** Lambda tests. The official exact-candidate runner rejected the dirty
checkout at provenance. Separately, the same process-isolation/support wrapper
ran the exact 16-node XRepo allowlist against the modified source: **16 passed**;
this is not official provenance acceptance. The broader unfiltered XRepo
profile reported 137 pass / 3 addition-agent return-shape failures outside the
allowlist. This work remains local and does not activate or change any provider
pin. See the current consolidation report for full evidence and the deterministic
artifact hash.
