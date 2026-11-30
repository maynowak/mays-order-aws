# MO RIS-MO-OWNER/1 rollback — execution log

**Date:** 2026-11-30  
**Status:** Reverted, validated, committed and pushed.  
**Classification:** YELLOW — scoped rollback of newly developed candidate code.  
**Branch:** `feature/mo-dsgvo-integration-05-candidate`  
**Starting HEAD:** `3b94711`  
**Scope:** Revert only the three owner-assertion commits and mark their
historical evidence as not current.

## Commit/dependency review

- `deccdd8` introduced the route, verifier, assertion-specific transaction
  handling, synthetic key/test fixture, API/Terraform/docs changes and bundle.
- `22b94c7` and `3b94711` only refreshed test-count/status documentation for
  that temporary feature.
- All three were direct descendants in order of one another. Their parent
  `c0b39d4` contains the existing consolidation work and is retained.

## Reverts applied

- `9adb2fe` reverts `3b94711`.
- `5a55a05` reverts `22b94c7`.
- `83e6c00` reverts `deccdd8`.

The feature branch is retained and has not been reset, force-pushed, or deleted.
The original provider pin `db4f9e79980443de1cd3d5b688a33c0cf0eb771f` is
unchanged. The original pinned integration proof and RIS branch are untouched.
Owner-assertion implementation evidence is retained but marked
**WITHDRAWN / NOT CURRENT**. Provider-side follow-up must be a separate change
request to the independent Mays-Orders development stream; no replacement
functionality was implemented.

## Validation

- Current Mays Lambda suite: **587 tests passed** after removal of the six
  owner-assertion-only tests. `python -m compileall -q src tests` passed.
- `python build_zip.py` passed twice with identical output, 66,075 bytes,
  SHA-256 `f478d046cfadc11b98512f718e04662fd5a6f86f96c5d0d31e2df2b68a6f1906`.
- `terraform fmt -check terraform/modules/api/main.tf` passed;
  `git diff --check` passed. Active API/code/docs have no remaining route,
  feature-flag, or verifier references; only this withdrawal record and the
  explicitly historical report mention the retired contract.
- Secret-pattern scan of changed evidence files found no matches. The
  original pinned integration artifacts and provider pin are unchanged.
- Revert commits and final evidence were pushed to
  `origin/feature/mo-dsgvo-integration-05-candidate`; final HEAD `6b52f50`.
  Local and remote feature branch are aligned and clean.
- Mays `main` remains unchanged. The consolidation branch remains present;
  no branch deletion or force-push occurred. RIS remains on `7e0ec39`, clean
  and unchanged by this rollback.
- No Terraform plan/apply, AWS operation, deployment, main merge or RIS change.
