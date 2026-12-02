# MO-PRIVACY-CONSUMER-SCOPE-FIX-01

**Status:** Implemented and locally tested; no deployment or activation.\
**Branch:** `feature/mo-privacy-provider-contract-01`\
**Implementation commit:** `18364b9405cb630bbff94c392437a972fbfeb195`\
**Consumer request:** RIS `RIS-MAYS-ORDERS-PROVIDER-OWNER-CHANGE-REQUEST-01`
**Scope:** enforce the existing internal consumer scope consistently for privacy inspect/export/erase. No signed delegation, new privacy architecture, infrastructure, or public API change.

## Provider candidate registration

- **Candidate ID/version:** `mo-privacy-consumer-scope-fix-01` / `0.1.0-alpha.1`.
- **Manifest:** [`provider-candidate.json`](../../provider-candidate.json), following the existing RIS provider-candidate manifest contract and the prior candidate version convention.
- **Code provenance:** manifest binds the already verified implementation commit `18364b9405cb630bbff94c392437a972fbfeb195`; the candidate/manifest commit remains a separate Git object, avoiding self-referential commit binding.
- **Artifact:** reproducible `lambda/dist/lambda.zip`, 47,839 bytes; SHA-256 `bdbc302855656e8f6ad2abc5b960792bb009cf03347616ec0da25a045b7018f4`. Two consecutive builds produced the same digest.
- **Manifest SHA-256:** `6a9c7a577298e64feef87d9f6982fdfc836a936de2c395adac45c3b7630172c3`.
- **Candidate manifest commit:** `5ce1f2975c623253c2e8732c5e119c09cca04a22` (candidate snapshot; the manifest binds the earlier code commit, not itself).
- **RIS candidate builder:** manifest ID/version and exact clean checkout were accepted; module build then **BLOCKED** because the existing RIS builder treats every candidate manifest as the separately versioned erasure-ledger candidate and requires `erasure_ledger_enabled` and `erasure_ledger_hmac_secret_arn`, absent from this provider source. No builder or generated-module patch was made.
- Candidate is registered as local verification input only. **RIS adoption readiness remains BLOCKED** pending resolution under the existing builder contract. It does not change the RIS active pin and does not authorize deployment, AWS mutation, or privacy activation.

## Change

`OrderService.inspect_subject`, `export_subject`, and `erase_subject` now reject
an internal privacy request that has no `consumerId`/`consumer` scope rather
than treating it as deployment-wide. With scope present, each operation filters
the subject-index results by the exact persisted `consumerId`; legacy rows
without a consumer ID and rows owned by another consumer are excluded. Erasure
continues to report excluded rows as a limitation, loads complete items after
the GSI projection, and uses the existing subject/version conditional mutation.
The provider still trusts the already-established internal caller/auth context
to supply consumer scope; this change does not add or claim a signed RIS
delegation protocol.

## Verification

- Provider Lambda original suite: **460 passed** (`PYTHONPATH=src python -m
  unittest discover -s tests`); build reproducibility checks ran within suite.
- Privacy-scope regression selection: inspect and export return only A for A
  and only B for B; execute erase under A deletes only A and under B only B;
  missing consumer scope is rejected for inspect/export/erase before mutation.
- RIS `test_mo_privacy_owner_contract::test_ris_fixture_is_discoverable_and_scoped_by_pinned_mays_service` against exact provider commit `18364b9405cb630bbff94c392437a972fbfeb195`: **1 passed** (`MO_ORDERS_SRC=lambda/src`; `MO_ORDERS_EXPECTED_COMMIT` matched that SHA).
- No AWS, Terraform, deployment, live invocation, or Main merge was performed.

## Boundary

This verifies the local provider privacy scope contract. It does not update the
RIS provider pin, establish full RIS upgrade acceptance, certify legal
sufficiency, or authorize production use. RIS controlled adoption and final
DSGVO acceptance remain separate follow-up work.
