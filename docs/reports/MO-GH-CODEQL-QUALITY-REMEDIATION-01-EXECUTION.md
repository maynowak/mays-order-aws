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
| NOTE | 92 | 31 | 61 |
| **CodeQL total** | **101** | **40** | **61** |
| Dependency advisory (warning) | 1 | 0 | 1 (#332, unchanged) |

> Default-branch alert state remains unchanged until main integration and successful rescanning. Counts above are baseline minus remediated alerts; final PR CI/SARIF confirms no new CRITICAL/HIGH.

## Remaining Findings (documented)

- **#332** `SEC01-TERRAFORM_PROVIDER-LOCK_CONSTRAINT_DRIFT` (Dependency Detector, warning, terraform/main.tf:1): advisory/provider constraint drift; no provider upgrade authorized. Non-blocking.
- **61 CodeQL NOTE findings remain** (not blindly remediated for correctness/risk control):
  - `py/unused-local-variable` (38): includes assignments where RHS may have side effects or removal needs deeper semantic review; to be remediated case-by-case.
  - `py/empty-except` (22): several are best-effort cleanup paths; adding comments solely to silence is disallowed, and behavior-preserving refactors need case review.
  - `py/unused-global-variable` (1): #327 `_default_provider_key` appears used by grep (6 refs) — requires CodeQL/semantic confirmation before change.
  - `py/unused-import` (0 remaining from targeted set) / `py/import-and-import-from` (0) — targeted alerts remediated; any residuals require fresh scan confirmation.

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
- 61 CodeQL NOTE findings remain (case-by-case remediation needed; correctness over zero-findings). Non-blocking per quality severity.
- #332 dependency advisory remains (separate authorization required for provider upgrade).
- Dependabot terraform /terraform post-fix execution: PENDING_EXTERNAL_VERIFICATION.
- Default-branch alert counts will update only after main integration + rescan.

## Final Classification
**READY WITH DOCUMENTED NON-BLOCKING EXCEPTIONS**
