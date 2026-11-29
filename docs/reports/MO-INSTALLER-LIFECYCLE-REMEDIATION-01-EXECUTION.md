# MO-INSTALLER-LIFECYCLE-REMEDIATION-01 — Execution Report (Partial)

## Scope / Governance
- Repository: `maynowak/mays-order-aws`
- Branch: `feature/mo-installer-lifecycle-remediation-01` (from `origin/main` `e9e2926681f133b877c069903aff6c8aae6fae8c`)
- Baseline main CI: [46274504201](https://github.com/maynowak/mays-order-aws/actions/runs/46274504201) SUCCESS (head e9e29266)
- Evidence branch: `test/mo-aws-full-lifecycle-qa-01` @ `f4b905eeb390b70dbb0c5bb57892c44928c421cf`
- Mode: CONTROLLED_AUTONOMOUS_LIFECYCLE_REMEDIATION; no AWS mutations, no live plan/apply/destroy, no remote state manipulation, no main merge.
- Constraints preserved: ALLOW_AWS_OPERATIONS gate unchanged; no provider/dependency upgrades; no safety-gate weakening; no direct Terraform fallback as installer substitute.

## Phase 0 — Baseline / Root Cause / Evidence Reconciliation

| Check | Result | Evidence |
|---|---|---|
| origin/main | `e9e2926681f133b877c069903aff6c8aae6fae8c` | `git rev-parse origin/main` |
| main CI 46274504201 | SUCCESS | `gh run view 46274504201 --repo maynowak/mays-order-aws` |
| Branch protection main | required checks: CodeQL Analysis / Analyze (python), Dependency Change Detection / Dependency Change Detection, Security Gate; enforce_admins=true; required_reviews=0 | `gh api repos/.../branches/main/protection` |
| evidence branch | `test/mo-aws-full-lifecycle-qa-01` @ `f4b905eeb390b70dbb0c5bb57892c44928c421cf` | `git rev-parse origin/test/mo-aws-full-lifecycle-qa-01` |
| remediation branch (actual, verified) | local=`b509c28fc4758e65eb861e8c0b2b800c15ff6af3`, remote=`origin/feature/mo-installer-lifecycle-remediation-01` same, clean working tree before this batch | `git fetch origin --prune`; `git rev-parse HEAD`; `git rev-parse origin/feature/mo-installer-lifecycle-remediation-01`; `git status --short` |

**Evidence correction (2026-11-29):** A previously reported full HEAD `b509c28d3009130e2b290b5260f0bf96e1e8ac9f` could not be resolved via GitHub/Git. Actual verified HEAD at resume is `b509c28fc4758e65eb861e8c0b2b800c15ff6af3` (local and remote). No full SHA invented; report uses verified SHAs only.

### Observations reconciled (QA-01/01A/01B)

| # | Observation | Classification | Disposition |
|---|---|---|---|
| 1 | ALLOW_AWS_OPERATIONS safety gate blocked unauthorized execution | Intended safety behavior | Preserved; no change. |
| 2 | UPGRADE_VERSION_BINDING_MISSING when plan in /tmp without adjacent manifest | Confirmed defect / ergonomics gap | Mitigated: plan generation and run-dir->terraform copy now copy manifest adjacent to plan; manifest still required/verified. |
| 3 | UPGRADE_VERSION_BINDING_MISMATCH after documentation-only commits | Confirmed defect | Fixed: deployment source fingerprint added to manifest; commit drift allowed only when deployment source fingerprint unchanged; changed deployment source still blocks. |
| 4 | Terraform backend/workspace init missing in installer temp execution dir; deploy passed gates then apply failed | Confirmed defect | Fixed: deploy/destroy run `terraform init -backend=true` in context terraform_dir before apply; runner uses `context.terraform_dir`; resolved plan path used. |
| 5 | Direct execution of approved Terraform Apply plan succeeded | Evidence of plan validity / installer execution gap | Addressed by #4; live installer execution not yet re-verified in AWS. |
| 6 | Installer destroy succeeded despite earlier destroy-readiness BLOCKED classification | Policy consistency gap | Partially mitigated: remote destroy plan generation no longer adds UPGRADE_BLOCKED_MIGRATION_REQUIRED for expected protected-resource delete findings or protected-drift findings in destroy plans; DRIFT_UNKNOWN remains blocking. Full destroy readiness/ownership/protected-scope alignment still required. |
| 7 | Destroy accepted legacy artifact without a manifest (warning only) | Documented backward compatibility / risk | Preserved as explicit warning; newly generated plans receive manifests. Legacy destroy remains constrained by identity/context/cleanup checks; further tightening requires separate compatibility decision. |
| 8 | Privacy live E2E prerequisites missing | Environment/prereq gap | Not fixed in code; readiness procedure not fully authored. Live E2E not executed. |
| 9 | One test-owned DLQ message observed | Evidence limitation / unresolved diagnostic | Not reproduced locally; original isolated DLQ destroyed. No root cause invented. Bounded read-only diagnostics procedure not yet authored. |

## Implemented corrections

### Phase 1 — Plan manifest / version binding (partial)
- `installer/core/source_identity.py`: added `compute_deployment_source_fingerprint()` over deployment-relevant paths (`terraform`, `lambda`, `installer`, `module_builder`, `scripts`, `Mays-Order-AWS-installer`), excluding docs/tests/caches/artifacts.
- `installer/core/plan_manifest.py`: added optional `deployment_source_fingerprint` field (v2-compatible, backward readable).
- `installer/core/version_binding.py`: `check_version_binding` accepts commit drift only when manifest and current deployment source fingerprints are present and equal; missing/different fingerprint keeps strict `UPGRADE_VERSION_BINDING_MISMATCH`.
- `installer/cli/main.py`: plan generation writes manifest adjacent to run-dir plan and terraform-dir plan copy; deploy copies manifest with run-dir plan copy.
- Tests: added version-binding regressions for docs-only commit same fingerprint, deployment change different fingerprint, missing fingerprint strictness, fingerprint roundtrip/stability.

### Phase 2 — Backend/workspace initialization (core defect fixed)
- `installer/cli/main.py`: deploy/destroy now use `_make_runner(context)` (context terraform dir, explicit workspace) and run `init(backend=True)` before apply/destroy. Fail-closed on init failure.
- Deploy/destroy apply resolved plan by absolute path, not `cwd/parsed.plan` with hardcoded `terraform` runner.
- Not yet fully covered: TF_DATA_DIR explicit handling, full workspace/state-lineage/lockfile regression matrix, backend init failure matrix tests.

### Phase 3 — Deploy/Destroy policy consistency (partial, hardened)
- `installer/cli/main.py`: remote destroy plan generation no longer treats expected protected-resource delete findings and protected drift as `UPGRADE_BLOCKED_MIGRATION_REQUIRED` blockers. `DRIFT_UNKNOWN` remains blocking.
- Destroy execution now fail-closes when plan JSON is unreadable/unparseable; prints complete deletion inventory (address + actions) before approval; inspects `resource_changes` for delete-only actions and rejects known shared/protected/RIS/state/lock patterns (`installer/core/cleanup_contract.py:inspect_destroy_plan_resources`).
- Missing-manifest destroy artifacts are **fail-closed blocked** (ownership/drift/binding not provable). Manifest-bound destroy requires `drift_status` evidence and blocks `DRIFT_UNKNOWN`/missing drift status. `--yes` cannot bypass protected-resource, scope, identity, manifest, or drift checks.
- Still required: full ownership verification beyond protected-pattern/static checks, shared/production/RIS scope proof for all resource types, readiness classification harmonization, actionable error-message pass, and complete Phase 3 regression matrix coverage.

### Phase 4 — Privacy live E2E readiness (not implemented)
- No live gates enabled. No credentials created/exposed. Readiness procedure and offline harness regressions not yet added.

### Phase 5 — DLQ diagnostics (not implemented)
- No root cause invented. Original isolated DLQ destroyed during QA-01B; historical evidence insufficient for confirmed root cause from this session. Bounded read-only diagnostic procedure not yet authored.

## Regression tests / validation

| Suite | Result | Evidence |
|---|---:|---|
| installer.tests.test_version_binding + test_plan_manifest (targeted) | 55 OK | `PYTHONPATH=. python3 -m unittest installer.tests.test_version_binding installer.tests.test_plan_manifest` |
| installer.tests.test_destroy_policy (Step 3) | 10 OK | `PYTHONPATH=. python3 -m unittest installer.tests.test_destroy_policy` |
| installer.tests.test_remediation_phase1_phase2 (Step 1/2 matrix) | 11 OK | `PYTHONPATH=. python3 -m unittest installer.tests.test_remediation_phase1_phase2` |
| installer full discover | 706 OK, 2 skipped | `PYTHONPATH=. python3 -m unittest discover -s installer/tests` |
| lambda compileall | PASS | `python3 -m compileall -q lambda/src lambda/tests` |
| lambda unit tests | 456 OK | `PYTHONPATH=lambda/src python3 -m unittest discover -s lambda/tests` |
| module_builder tests | 129 OK | `PYTHONPATH=. python3 -m unittest discover -s module_builder/tests` |
| scripts tests | 28 OK | `cd scripts && python3 -m unittest discover -s tests` |
| security tests | 74 OK | `PYTHONPATH=. python3 -m unittest discover -s tests/security` |
| cognito_backup tests | 2 PASS (script-style) | `PYTHONPATH=. python3 cognito_backup/tests/test_manifest.py`; `PYTHONPATH=. python3 cognito_backup/tests/test_restore.py` |
| e2e harness unit tests | 20 OK, 4 skipped | `PYTHONPATH=. python3 -m unittest discover -s tests -p 'test_e2e_*.py'` |
| privacy harness unit tests | 16 OK, 1 skipped | `PYTHONPATH=. python3 -m unittest discover -s tests -p 'test_privacy_*.py'` |
| terraform fmt -check (root, recursive) | PASS | `terraform fmt -check -recursive` in `terraform/` |
| terraform init -backend=false/validate (root, temp copy) | PASS | clean temp copy; needed `lambda/dist/cognito_backup.zip` present in temp layout |
| terraform init -backend=false/validate (bootstrap, temp copy) | PASS | clean temp copy |

## Not run / blocked in this session
- Full Phase 6 matrix as written (backup/restore, order lifecycle/recovery, HMAC/auth, privacy/erasure, RC4/RIS contract, workflow/packaging suites) not exhaustively enumerated/run beyond suites above; many are covered by lambda/installer/module_builder/security suites but not explicitly mapped here.
- Live installer deploy/destroy against isolated AWS — **not executed** (no AWS mutation authorized).
- Privacy live E2E — **not executed**.
- DLQ root cause confirmation — **unresolved** (insufficient historical evidence).
- Draft PR creation and final-HEAD CI/Security Gate log verification — **not completed**.

## Compatibility / safety assertions
- ALLOW_AWS_OPERATIONS, identity, manifest, version binding, backup, upgrade safety gates remain present.
- No provider/dependency upgrades made. Root lock 6.65.0 and bootstrap lock 6.74.0 unchanged by this remediation.
- No AWS mutations performed. No remote state manipulation. No main merge/push.

## Remaining blockers / next required work
1. Complete Phase 3: align destroy readiness/safety/ownership/protected-scope/drift classification and messages; add required regression matrix.
2. Complete Phase 1/2 regression matrices listed in task (manifest missing/modified/plan modified/incorrect account-workspace-region/legacy handling; fresh temp dir/existing dir/workspace mismatch/missing backend config/init failure/provider init failure/state mismatch/apply+destroy paths).
3. Phase 4: author gated privacy live E2E readiness procedure and offline harness regressions; do not claim live PASS.
4. Phase 5: author bounded read-only DLQ diagnostics procedure for next lifecycle test; confirm root cause only with evidence.
5. Phase 6: run full required regression matrix and terraform checks as specified; document exact next full AWS lifecycle QA procedure.
6. Phase 7: finalize consolidated report, update AI_AUDITLOG/report indexes, create draft PR, verify 5 CI checks and Security Gate logs on final remote HEAD.

## Final classification
**BLOCKED — CONCRETE EVIDENCE REQUIRED**

Rationale: core installer init/path and manifest/fingerprint binding defects have local fixes and local regression evidence, but live installer execution is not yet verified in AWS; Phase 3-7 required outputs (full destroy policy consistency, privacy readiness, DLQ diagnostics procedure, full regression matrix, draft PR + CI/Security Gate verification) are incomplete.
