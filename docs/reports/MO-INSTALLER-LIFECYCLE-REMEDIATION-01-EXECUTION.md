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

### Phase 4 — Privacy Live E2E Readiness (procedure authored, live not executed)

**Status:** readiness procedure and offline harness coverage documented; **privacy live E2E not executed**. No live gates enabled, no credentials created/exposed, no IAM changes, no AWS mutations.

#### Gated reproducible procedure (synthetic only)
1. **Preconditions/gates (all required):** isolated test stack only; explicit human approval for AWS reads/writes in test account; `ALLOW_AWS_OPERATIONS` and test harness gates set per test policy; no production/shared/RIS resources. Synthetic subject IDs/emails only (no real PII).
2. **Identity/token setup:** create dedicated ephemeral Cognito test user(s) with least privilege in the isolated user pool; obtain tokens via approved test flow; store no tokens in repo/logs; redact in artifacts.
3. **Empty-baseline verification:** confirm no pre-existing records for synthetic subject in Orders/Idempotency/Audit/Backup/Privacy marker locations (read-only checks; record sanitized counts).
4. **Privacy execution:** run `tests/test_privacy_e2e.py` only after gates satisfied; capture sanitized request/response correlation, object keys/counts, deletion/erasure evidence.
5. **Cleanup:** delete synthetic Cognito user(s), created orders, idempotency/audit/erasure artifacts, and local temp files; verify empty baseline restored.
6. **Evidence:** record exact command, env/gates (redacted), sanitized outputs, and cleanup proof in execution report; no PASS claim without evidence.

#### Offline readiness/harness coverage
- `PYTHONPATH=. python3 -m unittest discover -s tests -p 'test_privacy_*.py'` → **16 OK, 1 skipped** (harness regression coverage; live E2E still gated/blocked).

### Phase 5 — DLQ Diagnostics (procedure authored, root cause unresolved)

**Status:** historical root cause remains **UNKNOWN/UNRESOLVED**. No root cause invented. Original isolated QA-01B DLQ was destroyed; insufficient historical evidence for confirmation.

#### Bounded read-only diagnostic procedure (next lifecycle test)
1. **Before teardown, capture read-only evidence** (isolated stack only): DLQ `ApproximateNumberOfMessagesVisible/NotVisible`, message attributes/IDs count only (no body exfiltration of sensitive data), Lambda error/invocation/throttle metrics, CloudWatch log correlation by request/order/trace IDs, retry/DLQ redrive config snapshot.
2. **Correlation:** map DLQ message timestamp/window to order create/worker invocations and API responses; capture sanitized log excerpts.
3. **No mutation:** do **not** consume, delete, replay, purge, or redrive DLQ messages during diagnostics unless separately approved.
4. **Decision rule:** classify root cause only with concrete evidence; otherwise keep `UNRESOLVED` with collected artifacts and blocker.

## Phase 6 — Regression Matrix / QA-02 Procedure

### Required matrix mapping (local/offline where possible)

| Area | Actual suite/command | Result | Notes |
|---|---|---:|---|
| Installer unit/regression | `PYTHONPATH=. python3 -m unittest discover -s installer/tests` | 717 OK, 2 skipped | includes destroy policy and Phase 1/2 matrix |
| Manifest/binding | `installer.tests.test_version_binding`, `test_plan_manifest`, `test_remediation_phase1_phase2` | covered in installer discover | modified/missing manifest, plan checksum, account/workspace/region, op mismatch, fingerprint cases |
| Lambda | `python3 -m compileall -q lambda/src lambda/tests`; `PYTHONPATH=lambda/src python3 -m unittest discover -s lambda/tests` | PASS / 456 OK | covers handler/lifecycle/auth/HMAC paths present in unit tests |
| Module builder | `PYTHONPATH=. python3 -m unittest discover -s module_builder/tests` | 129 OK | packaging/module-builder contracts |
| Scripts | `cd scripts && python3 -m unittest discover -s tests` | 28 OK | seed/cleanup tooling |
| Security | `PYTHONPATH=. python3 -m unittest discover -s tests/security` | 74 OK | security regression suite |
| Cognito backup | `PYTHONPATH=. python3 cognito_backup/tests/test_manifest.py`; `test_restore.py` | 2 PASS | script-style tests |
| E2E harness (offline) | `PYTHONPATH=. python3 -m unittest discover -s tests -p 'test_e2e_*.py'` | 20 OK, 4 skipped | no live AWS |
| Privacy harness (offline) | `PYTHONPATH=. python3 -m unittest discover -s tests -p 'test_privacy_*.py'` | 16 OK, 1 skipped | no live AWS |
| Terraform fmt/validate | `terraform fmt -check -recursive`; `init -backend=false`+`validate` root/bootstrap temp copies | PASS | no remote backend; no plan/apply/destroy |
| Provider locks | root `terraform/.terraform.lock.hcl` 6.65.0; bootstrap 6.74.0 | unchanged | no dependency/provider upgrades |
| RC4/RIS contract | not re-run as dedicated live contract in this batch | NOT RUN | local unit coverage exists in installer/module/lambda suites; live contract verification requires approved environment |

### Not run / blocked
- Live installer deploy/destroy against isolated AWS — **not executed** (no AWS mutation authorized).
- Privacy live E2E — **not executed** (gates/prereqs/approval required).
- DLQ root cause confirmation — **unresolved**.
- Full dedicated RC4/RIS live contract/deployment checks — **not executed**.
- Draft PR creation and final-HEAD CI/Security Gate log verification — **not completed in this batch**.

### Exact MO-AWS-FULL-LIFECYCLE-QA-02 procedure (separate approval gates)

**Scope:** isolated namespace/workspace only; no shared/production/RIS mutation. Reuse QA-01 isolation model unless separately approved.

1. **Preflight (no mutation):** verify clean branch, approved commit SHA, CI green, provider locks unchanged, backend contract, identity bindings, budget/cost guardrails, empty target workspace/prefix expectations. Record evidence.
2. **Plan (remote read-only plan, approval gate A):** run installer `plan --remote` for isolated workspace. Capture plan artifact, manifest, SHA256, resource inventory, safety/drift/binding report. **STOP for explicit human approval** before any apply.
3. **Apply (approval gate B, separate):** only after gate A approved exact plan SHA. Run installer `deploy --plan <approved> --yes` with ALLOW_AWS_OPERATIONS explicitly set for the approved run. Capture init/workspace selection, manifest verification, apply output, state summary. No direct Terraform fallback except evidence-only diagnosis; any fallback is deviation and must be reported.
4. **Smoke + functional (no extra mutation beyond test data):** run approved smoke checks, async E2E, and gated privacy readiness checks as authorized. Capture sanitized evidence and cleanup.
5. **Destroy plan (approval gate C):** run installer remote destroy plan. Capture plan SHA256, complete deletion inventory, protected-scope/ownership/drift checks. **STOP for explicit human approval**.
6. **Destroy (approval gate D, separate):** only after gate C approved exact destroy plan SHA. Run installer `destroy --plan <approved> --yes`. Verify post-destroy state empty, retained shared backend resources untouched, temp credentials cleaned.
7. **Closeout:** update execution report/auditlog, classify PASS/PARTIAL/BLOCKED with evidence, no main merge without required checks.

## Compatibility / safety assertions
- ALLOW_AWS_OPERATIONS, identity, manifest, version binding, backup, upgrade safety gates remain present; destroy execution hardened (fail-closed).
- No provider/dependency upgrades made. Root lock 6.65.0 and bootstrap lock 6.74.0 unchanged.
- No AWS mutations performed. No remote state manipulation. No live plan/apply/destroy. No main merge/push.

## Remaining blockers / next required work
1. **Phase 3 completion:** full ownership/scope/protected-resource authorization alignment beyond static pattern checks; readiness classification harmonization; actionable error-message pass; complete remaining regression matrix cases (shared/prod/RIS outside authorized scope proof, unknown ownership, unresolved drift, legacy artifact handling where safe).
2. **Phase 1/2 completion:** add behavioral init-failure/state-mismatch/TF_DATA_DIR/workspace-mismatch coverage for apply+destroy; keep no remote backend ops.
3. **Phase 4 live:** execute gated privacy live E2E only with explicit approval/prereqs; current state is readiness-only.
4. **Phase 5 evidence:** capture bounded read-only DLQ diagnostics in next approved lifecycle test; do not declare root cause without evidence.
5. **Phase 7:** create consolidated draft PR from `feature/mo-installer-lifecycle-remediation-01`, verify 5 required CI checks and inspect actual Security Gate logs/SARIF evidence on final remote HEAD. No main merge.
6. **Live verification:** separate authorized MO-AWS-FULL-LIFECYCLE-QA-02 required before claiming installer live deploy/destroy fixed.

## 2026-11-29 — MO-INSTALLER-LIFECYCLE-REMEDIATION-01B (targeted mandatory safety completion, local batch)

- **Branch:** `feature/mo-installer-lifecycle-remediation-01` · **PR:** draft #20 retained · **Base main:** `e9e2926681f133b877c069903aff6c8aae6fae8c` · **Expected start HEAD:** `7c9def543acd78141427f5ddb83692bb3093909a` (verified before batch).
- **No AWS mutations / no live Terraform plan/apply/destroy / no remote state manipulation / no safety bypass / no provider upgrade / no main merge.**

### Task 1 — Destroy ownership proof (implemented locally, offline tests added)
- `installer/core/cleanup_contract.py`: `inspect_destroy_plan_resources` now requires/uses `project_name`; enforces delete-only managed actions, rejects data sources/unknown modes/duplicate addresses; reconciles planned deletions against manifest-bound `managed_resource_inventory`; validates identity fingerprints from plan `change.before`; checks account/region/workspace/state_key/backend/project binding; requires manifest lineage/serial and verifies against plan `prior_state` when present; keeps protected shared/RIS/state/lock patterns as defense-in-depth (not sole control).
- `installer/core/plan_manifest.py`: v2-compatible optional fields `state_lineage`, `state_serial`, `managed_resource_inventory` populated at plan generation.
- CLI destroy passes manifest, expected account/region/workspace/state_key/backend into ownership inspection; manifest missing/drift unknown/missing drift evidence/inventory missing remains fail-closed.
- Positive/negative regression coverage added: matching inventory positive case, unknown ownership, identity mismatch, data source rejection, malformed action combination, missing lineage/serial, account/region/workspace/state_key/backend mismatch, inventory completeness mismatch.

### Task 2 — Execution context binding (implemented locally, offline tests added)
- `installer/terraform/runner.py`: added public `ensure_workspace()` wrapper.
- `installer/cli/main.py`: added execution boundary verification: after init, select exact workspace, verify state binding (state baseline compare + manifest lineage/serial), verify approved plan integrity/manifest identity/checksum before execute. Wired into deploy and destroy apply paths.
- Regression tests added: fresh temp dir fails closed, workspace selection failure fails closed, state lineage/serial mismatch blocks, no execution after failed init/verification (mocked), TF_DATA_DIR isolation env preserved, provider lock included in deployment fingerprint. No automatic remote backend migration. Live backend init/workspace behavior not AWS-verified.

### Task 3 — Source/artifact integrity (implemented locally)
- `installer/core/source_identity.py`: deployment fingerprint now requires and binds `lambda/dist/lambda.zip` and `lambda/dist/cognito_backup.zip` (fail-closed if missing/unreadable), while still excluding other dist/build contents. Provider lock files remain included through terraform source path.
- Tests: docs-only change stable, deployment source change blocks, modified deployment ZIP changes fingerprint/blocks binding check, modified provider lock changes fingerprint, missing/unreadable required deployment input fails closed.

### Task 4 — Legacy manifest consistency (implemented locally)
- `allow_missing_manifest` removed from `_verify_plan_manifest` signature/callers/tests; missing manifest remains fail-closed. `--allow-legacy-manifest` limited to legacy v1 manifest schema verification only; missing ownership/state/drift/inventory evidence still blocks destroy execution.
- Existing/updated tests cover v1 schema behavior and missing-manifest fail-closed.

### Task 5 — Readiness completion (offline only)
- Privacy harness: `PYTHONPATH=. python3 -m unittest discover -s tests -p 'test_privacy_*.py'` → **16 OK, 1 skipped**. No live AWS execution. Gated live privacy E2E procedure remains documented but not executed.
- DLQ: bounded read-only diagnostic procedure remains documented; historical root cause **UNKNOWN/UNRESOLVED**; no consume/replay/purge.

### Task 6 — Consolidated QA (local batch)

| Suite | Result |
|---|---:|
| `python3 -m py_compile` (touched files) | PASS |
| `terraform fmt -check -recursive terraform` | PASS |
| `PYTHONPATH=. python3 -m unittest discover -s installer/tests` | 722 OK, 2 skipped |
| `python3 -m compileall -q lambda/src lambda/tests` | PASS |
| `PYTHONPATH=lambda/src python3 -m unittest discover -s lambda/tests` | 456 OK |
| `PYTHONPATH=. python3 -m unittest discover -s module_builder/tests` | 129 OK |
| `cd scripts && python3 -m unittest discover -s tests` | 28 OK |
| `PYTHONPATH=. python3 -m unittest discover -s tests/security` | 74 OK |
| `PYTHONPATH=. python3 cognito_backup/tests/test_manifest.py` + `test_restore.py` | 2 PASS |
| `PYTHONPATH=. python3 -m unittest discover -s tests -p 'test_e2e_*.py'` | 20 OK, 4 skipped |
| `PYTHONPATH=. python3 -m unittest discover -s tests -p 'test_privacy_*.py'` | 16 OK, 1 skipped |

- **CodeQL 61→62 investigation:** prior CI SARIF (46291673231, old HEAD 7c9def5) showed new `py/unused-import` `MagicMock` in `installer/tests/test_remediation_phase1_phase2.py:13`. 01B batch initially used `MagicMock` (removing that import finding) but introduced one `py/unused-local-variable` (`ctx`, `test_remediation_phase1_phase2.py:230`) detected by CI run 46299132453 on HEAD `318515ac7d545af8fde6f32629bcdcec64490366`; that unused variable was removed in follow-up fix commit (see below). No suppressions.
- **CI evidence (HEAD 318515ac7d545af8fde6f32629bcdcec64490366, run [46299132453](https://github.com/maynowak/mays-order-aws/actions/runs/46299132453), SUCCESS):** all 5 PR checks pass (CodeQL, CodeQL Analysis/Analyze python, Dependency Change Detection, Mays-Orders-AWS Security Dependency Detector, Security Gate). Security Gate logs inspected: CodeQL `DEBUG_NUM_FINDINGS:62 TOTAL_RESULTS:62` (39 py/unused-local-variable, 22 py/empty-except, 1 py/unused-global-variable) 0 CRITICAL/HIGH, SARIF `12deb69471009b375fdd0fbb0cf2f0d84f91b84b2a9129aeecfac0eaae4bc06b`; Dependency `DEBUG_NUM_FINDINGS:1 TOTAL_RESULTS:1` 0 CRITICAL/HIGH, SARIF `c4a72b9e4db60ca056d775ff0ac2e697b5f0e99838a3205796413e1e0cedacbb` (advisory #349). The single new unused-local-var vs baseline composition was fixed post-run; final remote-head CI on fix commit required.
- **Phase matrix status:** Task 1/2/3/4 required regression cases added locally as above. Full live behavioral apply/destroy init/workspace/state-mismatch/TF_DATA_DIR/provider-lock matrix against real Terraform backend remains **not AWS-verified**. RC4/RIS live contract not re-run.

## Remaining concrete blockers
1. **Live installer execution not AWS-verified:** MO-AWS-FULL-LIFECYCLE-QA-02 required (separate approval gates A-D) before claiming installer live deploy/destroy fixed.
2. **Final remote-head CI/Security Gate evidence on fix commit pending:** verify required checks and inspect Security Gate logs/SARIF on the exact remote HEAD containing the unused-var fix. Draft PR #20 retained; no main merge.
3. **Phase 3 ownership beyond static patterns is improved but not fully equivalent to live authorization:** no AWS IAM/resource ownership oracle used; proof is manifest/plan/state identity bound and fail-closed. Live isolated execution evidence still required.
4. **Privacy live E2E not executed; DLQ root cause UNKNOWN/UNRESOLVED.**
5. **Legacy v1 manifest destroy execution remains effectively fail-closed** unless manifest carries required ownership/drift/lineage/serial/inventory evidence; this is a safety-conservative behavior and must be treated as compatibility constraint, not bypassed.

## Final classification
**BLOCKED — MANDATORY LIVE/EVIDENCE GATES PENDING**

Rationale: mandatory safety hardening and offline regressions were implemented for ownership proof, execution-boundary binding, artifact integrity, and legacy-manifest fail-closed behavior. Mandatory safety requirements are **not** classified as non-blocking exceptions. Release is blocked pending final remote-head CI/Security Gate evidence on the fix commit and separately authorized live AWS lifecycle verification (MO-AWS-FULL-LIFECYCLE-QA-02), plus gated privacy live E2E and unresolved DLQ root cause.
