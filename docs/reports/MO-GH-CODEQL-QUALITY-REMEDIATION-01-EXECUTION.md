# MO-GH-CODEQL-QUALITY-REMEDIATION-01 — Execution Report

## Scope / Governance
- Repository: `maynowak/mays-order-aws`
- Branch: `feature/mo-codeql-quality-remediation-01` (from `origin/main` `4a3be09e3ef4a84e179c7da4c62bfe21a728f1da`)
- Baseline main CI: [46258275270](https://github.com/maynowak/mays-order-aws/actions/runs/46258275270) SUCCESS
- Constraints observed: no main merge/direct push, no alert dismissals/suppressions, no settings/branch protection changes, no dependency/provider upgrades, no Dependabot PR merges, no AWS/Terraform mutations/deployments, no RC4/RIS changes, no new scanners.
- Audit history preserved; batches tested/committed/pushed.

## Baseline (Phase 0)
- Open code-scanning alerts (main, paginated): **102** total.
  - **CodeQL:** 101 (ERROR 1, WARNING 8, NOTE 92)
  - **Dependency Detector:** 1 WARNING (`SEC01-TERRAFORM_PROVIDER-LOCK_CONSTRAINT_DRIFT`, #332, terraform/main.tf:1) — advisory, not CodeQL quality.
- Branch Protection verified: required checks CodeQL Analysis / Analyze (python), Dependency Change Detection / Dependency Change Detection, Security Gate; enforce_admins=true.
- Scanner analyses (API): CodeQL `/language:python` latest 2026-11-29T11:40:05Z, 101 results, no error/warning; Dependency Detector 2026-11-29T11:39:03Z, 1 result, no error/warning.

## Remediation Batches

| Batch | Commit | Scope | Tests | Alerts remediated |
|---|---|---|---|---|
| Phase 1 | `01ee270` | Wrong-args test fix (signature assertion preserves intent) | order_backup 53 PASS | #321 (ERROR py/call/wrong-arguments) |
| Phase 2 | `7288e78` | Multiple-definition warnings | security 67, installer 98, lambda 456 PASS | #274,#214,#213,#182,#181,#180,#179,#46 (WARNING py/multiple-definition) |
| Phase 3a | `d18fde3` | Unused imports/globals (safe) | security 67, installer 98, lambda 456 PASS | #217,#225,#226,#227,#228,#229,#230,#77,#280,#64,#202,#207,#362,#314,#304,#305,#310,#312,#279,#302,#303,#287,#288,#308,#309,#307 (unused-import/import-and-import-from), #326,#273 (unused-global-variable) |
| Phase 3b | `59ffd7b` | Mixed-returns notes (explicit unreachable raises) | installer 98, module_builder 129 PASS | #330,#275,#268 (NOTE py/mixed-returns) |
| Phase 5 | `f1176e0` | Rebuild lambda.zip after source changes | module_builder 129 PASS | artifact consistency (no alert) |

## Before / After (CodeQL quality)

| Severity | Baseline | Remediated | Remaining (PR-head, pre-rescan) |
|---:|---:|---:|---:|
| ERROR | 1 | 1 | 0 |
| WARNING | 8 | 8 | 0 |
| NOTE | 92 | 28 | 64 (PR SARIF 46262608578) |
| **CodeQL total** | **101** | **37** | **64** (PR SARIF 46262608578) |
| Dependency advisory (warning) | 1 | 0 | 1 (#332, unchanged) |

> Default-branch alert state remains unchanged until main integration and successful rescanning. Counts above are baseline minus remediated alerts; final PR CI/SARIF confirms no new CRITICAL/HIGH.

## Remaining Findings (documented)

- **#332** `SEC01-TERRAFORM_PROVIDER-LOCK_CONSTRAINT_DRIFT` (Dependency Detector, warning, terraform/main.tf:1): advisory/provider constraint drift; no provider upgrade authorized. Non-blocking.
- **64 CodeQL NOTE findings remain in PR SARIF 46262608578** (net -37 from baseline 101; line-shifted/moved locations counted as present in SARIF):
  - `py/unused-local-variable` (38): includes assignments where RHS may have side effects or removal needs deeper semantic review; to be remediated case-by-case.
  - `py/empty-except` (22): several are best-effort cleanup paths; adding comments solely to silence is disallowed, and behavior-preserving refactors need case review.
  - `py/unused-global-variable` (1): #327 `_default_provider_key` appears used by grep (6 refs) — requires CodeQL/semantic confirmation before change.
  - `py/unused-import` (3 in PR SARIF: `installer/cli/gui.py:17`, `installer/core/plan_integrity.py:19`, `installer/tests/test_order_backup.py:11`) — `re` in test_order_backup.py is a new note introduced during remediation; gui/plan_integrity residuals fixed in 01A.
  - `py/import-and-import-from` (0).

## Phase 4 — Scanner Tool Status
- CodeQL analysis: `/language:python`, latest 2026-11-29T11:40:05Z, results 101, error/warning empty. No active configuration error observed via API.
- Dependency Detector analysis: latest 2026-11-29T11:39:03Z, results 1, error/warning empty.
- Dependabot terraform `/terraform` post-fix re-run: **PENDING_EXTERNAL_VERIFICATION** (no new run after fix merge; last observed terraform /terraform run 46253156121 failed on old head 0a18ee5, pre-fix). Not a repository config defect fixed here.
- No repository settings/scanner changes made.

## Phase 5 — Artifact Consistency
- Packaged source changed: `lambda/src/hmac_contract.py`, `lambda/src/index.py`.
- Rebuilt: `cd lambda && python3 build_zip.py`. `lambda/dist/lambda.zip` sha256 `90eb668d0fc0f0ce53d287f22f290037ecde8b324573b621a6d9036683946b77`.
- `cognito_backup` source unchanged; no rebuild required.
- module_builder artifact gate PASS (129 tests). No unexpected files/secrets/dependency changes.

## Phase 6 — Consolidated QA / Evidence
- `python3 -m unittest discover -s tests/security`: **67 PASS**
- `python3 -m unittest installer.tests.test_installer`: **98 PASS**
- `cd lambda && PYTHONPATH=src python3 -m unittest discover -s tests`: **456 PASS**
- `python3 -m unittest discover -s module_builder/tests`: **129 PASS**
- `cd scripts && python3 -m unittest discover -s tests`: **28 PASS**
- `git diff --check`: PASS on batches. `py_compile`: PASS on touched files.
- RC4/RIS: no API/lifecycle/ownership/delivery semantic changes; test-signature/import/dead-code cleanup only.

## Remaining Blockers / Non-Blocking Exceptions
- 61 CodeQL NOTE findings remain on main (38 unused-local-variable, 22 empty-except, 1 unused-global-variable #327 semantically verified used). Case-by-case remediation required; correctness over zero-findings. Non-blocking per quality severity.
- Dependency advisory `SEC01-TERRAFORM_PROVIDER-UPDATE_AVAILABLE` #349 (terraform/main.tf:1, note) remains open; provider upgrade requires separate authorization/compatibility validation. No upgrade performed.
- Dependabot terraform `/terraform` post-fix re-run: **PENDING_EXTERNAL_VERIFICATION** (last observed 46253156121 failed on old head 0a18ee5 pre-fix; no new run observed after merges).
- No CRITICAL/HIGH findings; no actionable ERROR/WARNING.

## 01A Targeted Final Corrections
- **Evidence reconciliation:** corrected final PR head SHA to `5c98876d2c50f8f65c70b20d9d080e162a667445`; corrected PR SARIF count to 64/64 (CodeQL) per CI 46262608578 artifacts. Identified 1 new note: `py/unused-import` `installer/tests/test_order_backup.py:11` (`re`) introduced during remediation - removed in 01A.
- **Residual unused-imports from PR SARIF:** `installer/cli/gui.py:17` deployment_identity block and `installer/core/plan_integrity.py:19` `PlanMetadata` removed in 01A (verified unused).
- **Alert #327 (`py/unused-global-variable`, `lambda/src/secret_provider.py:747`, `_default_provider_key`):** semantically verified as used (defined line 682; read line 736; written lines 747,756; global declared in get/clear). No code removal.
- **Alert #321 review:** original test intentionally triggered TypeError for missing injected client; CodeQL flagged wrong arg count. Replacement uses `inspect.signature` to assert `client` and `expected` are required parameters, preserving the contract check without an intentionally invalid call. Runtime behavior remains fail-closed by signature; coverage is meaningful but less direct than runtime invocation.
- **Task 2 detector false positive:** `security/dependency_detector.py` now compares lock/declared constraints semantically (`_constraints_semantically_equal`), normalizing version padding while preserving `~>` component-count semantics. Equivalent `>= 6.0` vs `>= 6.0.0` no longer classifies as `LOCK_CONSTRAINT_DRIFT`; genuine drift, combined constraints, invalid constraints, and legitimate drift detection preserved. Regression tests added in `tests/security/test_dependency_detector.py` (7 PASS). Security suite 74 PASS.
- **LOCK_CONSTRAINT_DRIFT #332:** root-cause false positive addressed in detector; default-branch alert resolved on main rescan.

## 01B Controlled Main Integration
- **Preflight:** PR #16 head `92131f0383d314d4e16c79cdf17c4cd937962dde`, base main `4a3be09e3ef4a84e179c7da4c62bfe21a728f1da`, branch protection/enforce_admins verified, 5/5 PR checks SUCCESS (CI 46263806250). PR SARIF: CodeQL 61/61 (`c05150d4d18af82b356efd1ea9476669d41978e289418b803c6d527f50da03d8`), Dependency 1/1 `SEC01-TERRAFORM_PROVIDER-UPDATE_AVAILABLE` (`c4a72b9e4db60ca056d775ff0ac2e697b5f0e99838a3205796413e1e0cedacbb`). No CRITICAL/HIGH, no actionable ERROR/WARNING. Lambda zip reproducible (`90eb668d0fc0f0ce53d287f22f290037ecde8b324573b621a6d9036683946b77`); cognito_backup unchanged. No provider/dependency upgrades; no RC4/RIS/API/lifecycle changes.
- **Merge:** PR #16 merged via protected PR mechanism (merge commit) `ea3ac33fc972e16e152e39fe76f3ed7ae2879b43` at 2026-11-29T12:50:27Z. No bypass/direct main push.
- **Main verification:** `origin/main` = `ea3ac33fc972e16e152e39fe76f3ed7ae2879b43`. Main CI [46264354658](https://github.com/maynowak/mays-order-aws/actions/runs/46264354658) SUCCESS. Main SARIF: CodeQL 61/61 (`5b43b79f33a01cb33758ae4dfa4785a9e86ccd9ff100db0eb9319523bd477522`), Dependency 1/1 `SEC01-TERRAFORM_PROVIDER-UPDATE_AVAILABLE` (`c4a72b9e4db60ca056d775ff0ac2e697b5f0e99838a3205796413e1e0cedacbb`).
- **Alert reconciliation:** #332 `SEC01-TERRAFORM_PROVIDER-LOCK_CONSTRAINT_DRIFT` = **fixed** (not dismissed). #349 `SEC01-TERRAFORM_PROVIDER-UPDATE_AVAILABLE` = **open** (note/advisory). Default-branch open code-scanning: 62 (61 CodeQL NOTE, 1 dependency UPDATE_AVAILABLE). No CRITICAL/HIGH.
- **Dependabot:** terraform `/terraform` post-fix re-run still PENDING_EXTERNAL_VERIFICATION (last observed 46253156121 failure on 0a18ee5).

## Final Classification
**INTEGRATED WITH DOCUMENTED NON-BLOCKING EXCEPTIONS**
