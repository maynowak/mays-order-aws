# MO-GH-DEPENDABOT-UPGRADE-01 — Execution Report

## Scope / Governance
- Repository: `maynowak/mays-order-aws`
- Task branch: `feature/mo-gh-dependabot-upgrade-01` (from verified `origin/main`)
- Baseline main: `60818d82ab1b627de27b48bbcfe0ffd276181480`
- Verified baseline main CI: [46264932149](https://github.com/maynowak/mays-order-aws/actions/runs/46264932149) SUCCESS (Security & Dependency Analysis, head 60818d82)
- Constraints observed: no main merge/direct push, no original Dependabot PR merge/closure, no unrelated dependency upgrades, no root Terraform provider upgrade, no AWS mutations, no Terraform apply/destroy/remote state modification, no deployments, no RC4 upgrade/RIS deployment, no repo settings/Branch Protection changes, no alert dismissals/suppressions/scanner exclusions, no unrelated refactoring/architecture changes.
- Audit history preserved; each completed phase tested/committed/pushed.

## Phase 0 — Baseline / Dependabot Inventory

| PR | Dependency | Update | PR Head | Base | CI (PR) | Verified Target SHA (upstream tag) | Disposition (this task) |
|---:|---|---|---|---|---|---|---|
| #8 | `actions/setup-python` | 5.6.0 -> 7.1.0 | `690f051d55c0767f70a4040762ad4e360534e022` | `main` | 5/5 SUCCESS | `6d4fd22b20465ccc0f7354476588e8df7c9ca0e0` (v7.1.0, commit) | VERIFIED AND CONSOLIDATED |
| #9 | `actions/checkout` | 4.4.0 -> 7.0.1 | `27211e098286f3f98db529072f4725951d87c4c9` | `main` | 5/5 SUCCESS | `3d3c42e5aac5ba805825da76410c181273ba90b1` (v7.0.1, commit) | VERIFIED AND CONSOLIDATED |
| #10 | `actions/upload-artifact` | 4.6.2 -> 7.0.2 | `898375eb0d5083925bc260d94c9ec4af6db2d8b6` | `main` | 5/5 SUCCESS | `cf430e030ddbb5b0abf93d22962f4752f3646cd9` (v7.0.2, commit) | VERIFIED AND CONSOLIDATED |
| #11 | `actions/download-artifact` | 4.3.0 -> 8.0.2 | `0542077885d1c1c104f4146876fc3d4e864d6e03` | `main` | 5/5 SUCCESS | `9000827ccba6bdab643e8b6fd33ac0654aef8333` (v8.0.2, commit) | VERIFIED AND CONSOLIDATED |
| #12 | `hashicorp/aws` (bootstrap) | 6.66.0 -> 6.74.0 | `bb1d3cbf5f8f19d5b70b4f8f3d25530d33f8f1f2` | `main` | 5/5 SUCCESS | lockfile v6.74.0 + official registry hashes | VERIFIED AND CONSOLIDATED |

Notes: PR heads/diffs/CI reviewed via GitHub API; original PRs not merged/modified/closed. PR #12 scope limited to `terraform/bootstrap/.terraform.lock.hcl`.

## Phase 1 — Python Setup (PR #8)
- Commit: `a552a92` (`chore(ci): upgrade actions/setup-python to v7.1.0 (PR #8)`)
- Files: `.github/workflows/dependency-check.yml`, `.github/workflows/security.yml`
- Change: `actions/setup-python@a26af69be951a213d495a4c3e4e4022e16d87065 # v5` -> `@6d4fd22b20465ccc0f7354476588e8df7c9ca0e0 # v7.1.0`
- Breaking-change assessment: v6 requires Node 24 / runner >= v2.327.1 (ubuntu-latest compatible); v7 removes `pip-install` input (not used), ESM/mirror inputs only; `python-version: "3.12"` unchanged.
- Evidence: SHA verified against upstream tag v7.1.0. `tests/security` 74 PASS. No Python package upgrades.

## Phase 2 — Checkout (PR #9)
- Commit: `30ab716` (`chore(ci): upgrade actions/checkout to v7.0.1 (PR #9)`)
- Files: `.github/workflows/codeql.yml`, `.github/workflows/dependency-check.yml`, `.github/workflows/security.yml`
- Change: `actions/checkout@11d5960a326750d5838078e36cf38b85af677262 # v4` -> `@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1`
- Breaking-change assessment: v6 persist-credentials stored in separate file under `$RUNNER_TEMP` (behavior preserved); v7 blocks fork PR checkout on `pull_request_target`/`workflow_run`/`issue_comment` - workflows use `pull_request`/`push`/`schedule`/`workflow_call` only; runner >= v2.327.1 compatible.
- Evidence: SHA verified against upstream tag v7.0.1. No permission escalation; token scopes/persist-credentials defaults unchanged. `tests/security` 74 PASS.

## Phase 3 — Artifact Transport (PR #10, #11)
- Commit: `8b8edef` (`chore(ci): upgrade artifact actions to upload v7.0.2 / download v8.0.2 (PR #10,#11)`)
- Files: `.github/workflows/codeql.yml`, `.github/workflows/dependency-check.yml`, `.github/workflows/security.yml`
- Changes: `actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02 # v4` -> `@cf430e030ddbb5b0abf93d22962f4752f3646cd9 # v7.0.2`; `actions/download-artifact@d3f86a106a0bac45b974a628896c90dbdf5c8093 # v4` -> `@9000827ccba6bdab643e8b6fd33ac0654aef8333 # v8.0.2`
- Breaking-change assessment: upload v5+ immutable artifact backend and Node 24; download v4+ cannot download v3 artifacts (not applicable). Coordinated batch preserves upload/download interoperability; artifact names/paths/if-no-files-found/retention unchanged. Download v8 stricter hash checks acceptable (transport integrity).
- Negative simulations (local, `security/run_findings_gate.sh`): missing artifact=BLOCKED(exit 1), corrupted SARIF=BLOCKED(exit 1), simulated HIGH finding=FAIL(exit 1). No Security Gate weakening.
- Evidence: SHAs verified against upstream tags. `tests/security` 74 PASS.

## Phase 4 — Terraform Bootstrap Provider (PR #12)
- Commit: `9a80d41` (`chore(terraform): upgrade bootstrap AWS provider lock to 6.74.0 (PR #12)`)
- File: `terraform/bootstrap/.terraform.lock.hcl` only
- Change: `hashicorp/aws` 6.66.0 -> 6.74.0; constraint `>= 6.0.0` unchanged; official registry hashes updated.
- Compatibility evidence:
  - `terraform init -backend=false -input=false -no-color` PASS (installed hashicorp/aws v6.74.0, signed by HashiCorp)
  - `terraform validate -no-color` PASS
  - `terraform fmt -check -no-color` clean
  - Provider schema inspection: `aws_s3_bucket`, `aws_s3_bucket_public_access_block`, `aws_s3_bucket_versioning`, `aws_s3_bucket_server_side_encryption_configuration`, `aws_dynamodb_table` present.
  - Release review (6.66.0->6.74.0): warnings/deprecations noted upstream; no breaking removal affecting bootstrap resources used. No bootstrap resource attribute changes required.
- Limitation: no remote backend access, no live Terraform plan/state refresh, no AWS credentials used. Meaningful infrastructure compatibility established via isolated init/validate/fmt/schema/resource compatibility; live plan remains external if separately authorized.
- Root lockfile unchanged: `terraform/.terraform.lock.hcl` remains `hashicorp/aws 6.65.0`.
- Evidence: `installer.tests.test_installer` 98 PASS, `module_builder/tests` 129 PASS.

## Phase 5 — Dependabot Post-Fix Verification

| Ecosystem / Directory | Latest observed run | Head | Created | Conclusion | Status |
|---|---:|---|---|---|---|
| `github_actions /` | [46253156082](https://github.com/maynowak/mays-order-aws/actions/runs/46253156082) | `0a18ee56b5327a46d80ddd2b1f3d2fa051472cc7` | 2026-11-29T10:36:29Z | success | Historical (pre-main-fix head) |
| `terraform /terraform/bootstrap` | [46253156158](https://github.com/maynowak/mays-order-aws/actions/runs/46253156158) | `0a18ee56b5327a46d80ddd2b1f3d2fa051472cc7` | 2026-11-29T10:36:29Z | success | Historical (pre-main-fix head) |
| `terraform /terraform` | [46253156121](https://github.com/maynowak/mays-order-aws/actions/runs/46253156121) | `0a18ee56b5327a46d80ddd2b1f3d2fa051472cc7` | 2026-11-29T10:36:29Z | failure | **PENDING_EXTERNAL_VERIFICATION** |

No new Dependabot update runs observed after main fixes/merges (`60818d82` baseline; PR #14 normalized root lockfile constraint). Root cause for 46253156121 was fixed on main; actual post-fix Dependabot execution remains unobserved. No Dependabot settings modified; no dependency updates triggered.

## Phase 6 — Consolidated QA

### Test Results
| Suite | Result |
|---|---|
| `tests/security` | 74 PASS |
| `installer.tests.test_installer` | 98 PASS |
| `lambda` (`cd lambda && PYTHONPATH=src python3 -m unittest discover -s tests`) | 456 PASS |
| `module_builder/tests` | 129 PASS |
| `scripts/tests` (`cd scripts && python3 -m unittest discover -s tests`) | 28 PASS |
| `cognito_backup/tests` (script-style tests) | 2 PASS (`test_manifest.py`, `test_restore.py`) |

### Invariants / Evidence
- External Actions SHA-pinned in workflows: verified (no unpinned `uses:` action refs with version comments only).
- Required CI check names unchanged: `CodeQL Analysis / Analyze (python)`, `Dependency Change Detection / Dependency Change Detection`, `Security Gate`.
- Branch Protection verified active on main: required contexts present, `enforce_admins=true`.
- No permission escalation: workflow permission blocks unchanged.
- Both scanners remain independently configured; artifact names/paths/SARIF normalization/hash provenance/gate logic unchanged.
- Lambda zip unchanged: `90eb668d0fc0f0ce53d287f22f290037ecde8b324573b621a6d9036683946b77`
- Cognito backup zip unchanged: `0da16f87246340028fd1a380f248a6b130a426f2b926126585cd0f2e2ad8cde1`
- No application/lifecycle behavior changes; no AWS/Terraform mutations.

### Baseline Security Posture (unchanged by this task)
- CodeQL: 61/61 NOTE findings (38 unused-local-variable, 22 empty-except, 1 unused-global-variable #327 semantically used) — non-blocking, no new findings introduced.
- Dependency Detector: 1/1 advisory `SEC01-TERRAFORM_PROVIDER-UPDATE_AVAILABLE` (#349) — provider upgrade separately authorized.
- Security Gate: SUCCESS on baseline main CI 46264932149.

## Phase 7 — PR / CI Evidence
- Draft PR: [#18](https://github.com/maynowak/mays-order-aws/pull/18) (`feature/mo-gh-dependabot-upgrade-01` -> `main`), no auto-merge.
- PR CI run [46266814981](https://github.com/maynowak/mays-order-aws/actions/runs/46266814981) on head `3279bbe3936228b91f0224d38dfdbcd7c0b7aa29`: **SUCCESS** (5/5 checks).
  - CodeQL Analysis / Analyze (python): SUCCESS
  - Dependency Change Detection / Dependency Change Detection: SUCCESS
  - Security Gate: SUCCESS
  - CodeQL: SUCCESS
  - Mays-Orders-AWS Security Dependency Detector: SUCCESS
- PR CI run [46267037415](https://github.com/maynowak/mays-order-aws/actions/runs/46267037415) on head `59605add5a4c68d1e7bf6760d1b85b0bdc2dd6e3`: **SUCCESS** (5/5 checks).
- Final PR head (approved/merged): `7b4b847d072c68d7d80f0af4aaa306a183ecf9fb` (corrected full SHA). PR CI run [46267229880](https://github.com/maynowak/mays-order-aws/actions/runs/46267229880): **SUCCESS** (5/5 checks).

## 01A — Controlled Main Integration

- **Preflight:** PR #18 OPEN/DRAFT/CLEAN, head `7b4b847d072c68d7d80f0af4aaa306a183ecf9fb`, base `main`, EXPECTED_MAIN `60818d82ab1b627de27b48bbcfe0ffd276181480` verified. Branch Protection verified (required checks present, strict=false, enforce_admins=true, no force push/deletion). Diff limited to 6 authorized files. PR CI 46267229880 SUCCESS (5/5). PR SARIF artifacts: CodeQL 61/61 REPORT, input sha256 `77d6340408246a4630726de439e3931e07b9777e773bf70da1d0736c0c4b0b50`; Dependency 1/1 REPORT, input sha256 `c4a72b9e4db60ca056d775ff0ac2e697b5f0e99838a3205796413e1e0cedacbb`; 0 CRITICAL/HIGH. Action SHAs pinned as specified; root provider 6.65.0, bootstrap 6.74.0; lambda/cognito zip hashes unchanged. Bootstrap offline compatibility evidence verified (init -backend=false, validate, fmt-check, schema); live infrastructure compatibility remains unverified.
- **Merge:** PR #18 marked ready and merged via protected GitHub PR merge (`--merge`, `--match-head-commit 7b4b847d072c68d7d80f0af4aaa306a183ecf9fb`). Merge commit `b6b90acba81d8655c9f79d605e1337ac9f7247e7` at 2026-11-29T14:22:07Z. `origin/main`=`b6b90acba81d8655c9f79d605e1337ac9f7247e7`. No bypass/direct main push.
- **Main verification:** Main CI [46272442791](https://github.com/maynowak/mays-order-aws/actions/runs/46272442791) (Security & Dependency Analysis, head b6b90acb) **SUCCESS**. Jobs: CodeQL Analysis / Analyze (python) SUCCESS, Dependency Change Detection / Dependency Change Detection SUCCESS, Security Gate SUCCESS.
- **Main SARIF/artifact evidence:** CodeQL 61/61 REPORT, input sha256 `5ee850e202356920dcb2cbd5e4cdde83f5332be8e4e541e79240413102454c5c`; Dependency 1/1 REPORT, input sha256 `c4a72b9e4db60ca056d775ff0ac2e697b5f0e99838a3205796413e1e0cedacbb`; 0 CRITICAL/HIGH, no new actionable ERROR/WARNING.
- **Main invariants:** actions/setup-python 7.1.0 (`6d4fd22...`), actions/checkout 7.0.1 (`3d3c42e...`), actions/upload-artifact 7.0.2 (`cf430e0...`), actions/download-artifact 8.0.2 (`9000827...`) present on main. Bootstrap AWS Provider 6.74.0; root AWS Provider 6.65.0 unchanged. Lambda zip `90eb668d0fc0f0ce53d287f22f290037ecde8b324573b621a6d9036683946b77`; Cognito Backup zip `0da16f87246340028fd1a380f248a6b130a426f2b926126585cd0f2e2ad8cde1` unchanged.
- **Dependabot post-fix evidence:** New dynamic runs on b6b90acb: github_actions checkout [46272576028](https://github.com/maynowak/mays-order-aws/actions/runs/46272576028) SUCCESS, github_actions upload-artifact [46272576184](https://github.com/maynowak/mays-order-aws/actions/runs/46272576184) SUCCESS, github_actions download-artifact [46272577604](https://github.com/maynowak/mays-order-aws/actions/runs/46272577604) SUCCESS, terraform/bootstrap [46272578869](https://github.com/maynowak/mays-order-aws/actions/runs/46272578869) SUCCESS. No new root `terraform /terraform` Dependabot run observed; last observed failure remains [46253156121](https://github.com/maynowak/mays-order-aws/actions/runs/46253156121) on old head `0a18ee56`. **PENDING_EXTERNAL_VERIFICATION** retained for root terraform /terraform.

## Original Dependabot PR Disposition (post-merge)

| PR | State | Head | Disposition |
|---:|---|---|---|
| #8 | CLOSED (2026-11-29T14:22:09Z), not merged | `690f051d55c0767f70a4040762ad4e360534e022` | **SUPERSEDED / AUTO-CLOSED BY GITHUB-DEPENDABOT** - changes consolidated in PR #18/main b6b90acb. No manual action. |
| #9 | CLOSED, not merged | `27211e0de0f0988f82955c1cb918507faa12de34` | **SUPERSEDED / AUTO-CLOSED BY GITHUB-DEPENDABOT** - checkout 7.0.1 present on main. No manual action. |
| #10 | CLOSED, not merged | `86968470be8eb245d6e36e5e0dd12e558df8df6a` | **SUPERSEDED / AUTO-CLOSED BY GITHUB-DEPENDABOT** - upload-artifact 7.0.2 present on main. No manual action. |
| #11 | CLOSED, not merged | `da88ab59029e8a4215b2188ce99431058615bc45` | **SUPERSEDED / AUTO-CLOSED BY GITHUB-DEPENDABOT** - download-artifact 8.0.2 present on main. No manual action. |
| #12 | CLOSED, not merged | `6f1e7b41da68bb2fda695c774972aa71b340bf6f` | **SUPERSEDED / AUTO-CLOSED BY GITHUB-DEPENDABOT** - bootstrap aws 6.74.0 lockfile present on main. No manual action. |

## Remaining Exceptions / Blockers
- Dependabot `terraform /terraform` post-fix re-run on main: **PENDING_EXTERNAL_VERIFICATION** (no new run observed; old failure 46253156121 on 0a18ee56 pre-fix).
- 61 CodeQL NOTE findings remain on main (38 unused-local-variable, 22 empty-except, 1 unused-global-variable #327 semantically used) — case-by-case, separate authorization.
- Dependency advisory #349 `SEC01-TERRAFORM_PROVIDER-UPDATE_AVAILABLE` remains open — separate authorization/compatibility validation.
- Live infrastructure compatibility for bootstrap provider 6.74.0 remains **unverified** (no live Terraform plan/apply/remote state; offline init/validate/fmt/schema only).
- E2E tests not run locally (deployed infrastructure/credentials required).

## Final Classification
**INTEGRATED / READY WITH DOCUMENTED NON-BLOCKING EXCEPTIONS**
