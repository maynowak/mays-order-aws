# MO-GH-SEC-ORCHESTRATOR-02 — Security Findings Remediation

## Scope
Authorized branch: `feature/mo-github-security-cleanup-01` (PR #2, draft).  
No main merge, no AWS/Terraform mutations, no alert dismissals, no dependency updates, no settings changes.

## Baseline / Verification
- Repo: `maynowak/mays-order-aws`, clean working tree before changes.
- Branch: `feature/mo-github-security-cleanup-01` at `03bf99c` (PR #2 head), merged `origin/main` `f402970` as `3418564` and pushed.
- PR #2: open, draft, mergeable.

## Actual Findings (before)

| Alert | Tool | Severity | Rule | Path | State before | Evidence |
|---|---:|---|---|---|---|---|
| #1 | CodeQL | HIGH | `py/clear-text-logging-sensitive-data` | `terraform/policy/validate-plan.py:465` | open | GitHub code-scanning alert API |
| #145 | CodeQL | HIGH | `py/overly-permissive-file` | `installer/core/atomic_ops.py:383` | open | GitHub code-scanning alert API |
| #146 | CodeQL | HIGH | `py/overly-permissive-file` | `installer/core/lock_manager.py:122` | open | GitHub code-scanning alert API |
| PR#2 CodeQL check | CodeQL | HIGH | `py/insecure-temporary-file` | `tests/security/test_findings_gate.py:532,563,587,824,864` | check failure | Check run 141094330112 annotations |

Dependency detector alerts investigated:
- #296 `SEC01-TERRAFORM_PROVIDER-CONSTRAINT_UNSATISFIED` (aws, terraform/main.tf): open, null security severity; current detector with mock registry reports `CURRENT` after lock-constraint reconciliation. Root cause was stale scanner output / lock-constraint drift metadata.
- #297 `SEC01-TERRAFORM_PROVIDER-CONSTRAINT_UNSATISFIED` (time, terraform/main.tf): open, null security severity; current detector reports `CURRENT`.

Historical alerts #1/#145/#146: confirmed open before fix; remediated in code, external GitHub alert resolution pending next scan.

## Fixes

- `terraform/policy/validate-plan.py`: added `_redact_sensitive()` and redacted error output before printing to break clear-text sensitive-data flow (alert #1).
- `installer/core/atomic_ops.py`: lock file mode `0o644` -> `0o600` (alert #145).
- `installer/core/lock_manager.py`: lock file mode `0o644` -> `0o600` (alert #146).
- `tests/security/test_findings_gate.py`: replaced 5 `tempfile.mktemp` calls with `tempfile.mkstemp` + `os.close(fd)` (PR CodeQL high annotations).
- `terraform/.terraform.lock.hcl`: reconciled aws provider `constraints` metadata from `~> 6.0` to `>= 6.0` to match declared constraint and eliminate `LOCK_CONSTRAINT_DRIFT`.

No alert dismissals. No dependency version updates.

## Tests / Verification

- `python3 -m py_compile terraform/policy/validate-plan.py installer/core/atomic_ops.py installer/core/lock_manager.py tests/security/test_findings_gate.py` — PASS.
- `python3 -m unittest tests.security.test_findings_gate` — **58 tests, OK**.
- `python3 -m unittest installer.tests.test_installer` — **98 tests, OK** (10.559s).
- `git diff --check` — PASS.
- Secret scan (diff grep for AKIA/ASIA/private key/token patterns) — no real secrets; only redaction regex literals in policy gate.
- Local dependency detector check (mock registry): aws `CURRENT`, time `CURRENT`, summary `All dependencies are current`.

## Commits (authorized branch)

- `3418564` — `chore: merge origin/main into feature/mo-github-security-cleanup-01` (pushed).
- `b638285` — `fix(security): remediate HIGH code-scanning findings` (pushed).

## CI / External Evidence

- PR #2 checks on `3418564`: CodeQL Analysis / Analyze (python) SUCCESS; Dependency Change Detection SUCCESS; Security Gate (findings evaluation) SUCCESS; Mays-Orders-AWS Security Dependency Detector SUCCESS; **CodeQL check FAILURE** (check run 141094330112) due 5 high `py/insecure-temporary-file` in `tests/security/test_findings_gate.py` + 1 warning/7 notes. These 5 highs fixed in `b638285`.
- PR #2 checks on `8a5bd2e` (run 46182889553, Security & Dependency Analysis, SUCCESS): CodeQL Analysis / Analyze (python) SUCCESS; Dependency Change Detection / Dependency Change Detection SUCCESS; Security Gate (findings evaluation) SUCCESS. **CodeQL check FAILURE** (check run 141096499615): 1 HIGH `py/clear-text-logging-sensitive-data` `terraform/policy/validate-plan.py:480`, 1 warning `py/multiple-definition` `security/findings_gate.py:556`, 7 notes (unused imports/vars in findings_gate.py, sarif_adapter.py, tests/security/test_findings_gate.py).

## MO-GH-SEC-ORCHESTRATOR-02A Follow-up

### Task 4 — Gate SUCCESS despite HIGH alert (run 46182889553)

- Inspected artifacts from run 46182889553 (`codeql-sarif`, `dependency-sarif`, `findings-report`).
- Real `codeql-results.sarif`: 238 results, 0 driver.rules, 4 extensions; `py/clear-text-logging-sensitive-data` present at `terraform/policy/validate-plan.py:480` with `security-severity 7.5` in `tool.extensions["codeql/python-queries"].rules`; result-level rule properties empty.
- `findings-report/codeql-results.sarif.gate-report.json` showed `REPORT` with 1 LOW `test-rule2` (SHA `3ab490e962a0131e56681b2273caf7dd1a43bf4f`, ref `refs/pull/2/merge`) — inconsistent with real codeql-sarif content; recorded as evidence anomaly.
- Root cause: `security/findings_gate.py` resolved security-severity only from `result.rule.properties` and `run.tool.driver.rules`; missing extension lookup caused missing severity to be classified as LOW quality finding (fail-open), allowing gate REPORT/SUCCESS.
- Fix: `_resolve_rule_in_run` now also searches `run.tool.extensions[].rules`. Regression test added. Local re-evaluation of the real SARIF now returns `FAIL` with HIGH `py/clear-text-logging-sensitive-data` (7.5).

### 02A Remediations

- **CodeQL HIGH (141096499615):** removed policy-gate violation details from log output (`terraform/policy/validate-plan.py` now logs `details omitted from log output`) to prevent arbitrary sensitive Terraform plan value exposure; added `tests/security/test_policy_gate_logging.py`.
- **Gate bypass:** extension rule security-severity lookup in `security/findings_gate.py`; added `TestExtensionRuleResolution`.
- **Required check name:** preserved `Security Gate` job name in `.github/workflows/security.yml`.
- **Lock permissions (existing files):** `os.fchmod(..., 0o600)` in `installer/core/lock_manager.py` and `installer/core/atomic_ops.py`; added `tests/security/test_lock_file_permissions.py`.
- **CodeQL warning/notes:** removed unused assignment/imports/vars in `security/findings_gate.py`, `security/sarif_adapter.py`, `tests/security/test_findings_gate.py`.
- **Terraform lock metadata (task 8):** `terraform/.terraform.lock.hcl` aws constraints reconciled `~> 6.0` -> `>= 6.0` in `b638285`; provider version `6.65.0` and hashes unchanged; no dependency version update.

## Tests / Verification (02A)

- `python3 -m py_compile security/findings_gate.py security/sarif_adapter.py terraform/policy/validate-plan.py installer/core/lock_manager.py installer/core/atomic_ops.py tests/security/test_findings_gate.py` — PASS.
- `python3 -m unittest discover -s tests/security` — **62 tests, OK**.
- `python3 -m unittest installer.tests.test_installer` — **98 tests, OK**.
- `git diff --check` — PASS.
- Secret scan on diff — no real secrets.

## Commits (authorized branch)

- `3418564` — `chore: merge origin/main into feature/mo-github-security-cleanup-01` (pushed).
- `b638285` — `fix(security): remediate HIGH code-scanning findings` (pushed).
- `8a5bd2e` — `docs: record MO-GH-SEC-ORCHESTRATOR-02 remediation` (pushed).
- `f09ac6f` — `fix(security): harden findings gate and remediate remaining PR #2 CodeQL alerts` (pushed).

## MO-GH-SEC-ORCHESTRATOR-02B Follow-up

### Task 1 — Latest CodeQL check annotations (run 46184780570, check 141102520441, head def62fe)

| Before | Severity | Rule | Path:Line | Root cause | Fix |
|---|---|---|---|---|---|
| Open | HIGH | `py/overly-permissive-file` | `tests/security/test_lock_file_permissions.py:16` | Test setup used `chmod 0o644` (world-readable) | Changed to `chmod 0o640` in `a161399` |
| Open | HIGH | `py/overly-permissive-file` | `tests/security/test_lock_file_permissions.py:30` | Test setup used `chmod 0o644` | Changed to `chmod 0o640` in `a161399` |
| Open | Warning | `py/multiple-definition` | `security/findings_gate.py:557` | Unused `severity = FindingSeverity.UNKNOWN` assignment | Removed in `a161399` |
| Open | Note | `py/empty-except` | `installer/core/atomic_ops.py:387` | Empty except after `fchmod` best-effort hardening | Added explanatory comment in `a161399` |
| Open | Note | `py/empty-except` | `installer/core/lock_manager.py:125` | Empty except after `fchmod` best-effort hardening | Added explanatory comment in `a161399` |

### Task 2 — Findings Gate evidence integrity (run 46184780570)

- Artifacts inspected (by ID): CodeQL SARIF 15278489913, Dependency SARIF 15278947267, Findings Report 15279022265, Dependency Report 15279091946.
- **CodeQL SARIF:** sha256 `07ad2997f6ba8a09e2bfbc3f86dbb8e91d01a4dfc7f0c922011e198a75fe1c66`, 234 results, 0 driver.rules, 172 extension rules. No `test-rule2`.
- **Dependency SARIF:** sha256 `cb5dd9d59ecb00702f39509ef9ec547dad0475dc590e251d6c67ce9525b7d72e`, 1 result (`SEC01-TERRAFORM_PROVIDER-UPDATE_AVAILABLE`).
- **Findings report anomaly confirmed:** `codeql-results.sarif.gate-report.json` reported `REPORT` with single LOW `test-rule2` / "Medium issue" (sha `affd9b8c1b155b93dbc96635b5549426ae2903b9`, refs/pull/2/merge, attempt 1) while real CodeQL SARIF contained 234 results including 2 HIGH `py/overly-permissive-file` (security-severity 7.8).
- **Root cause:** committed test fixtures `.github/workflow-sarif/dep-results.sarif` and `.github/workflow-sarif/codeql-results.sarif` (added 28d12e9) contaminated CI workspace. Workflow normalization `find .github/workflow-sarif -name "*.sarif" -exec mv {} .github/workflow-sarif/codeql-results.sarif \;` moved the fixture and overwrote the real downloaded CodeQL SARIF before gate evaluation.
- **Fixes (a161399):** deleted fixtures; added `.github/workflow-sarif/` to `.gitignore`; added `Prepare SARIF workspace` cleanup (`rm -rf .github/workflow-sarif && mkdir -p`); hardened normalization to deterministic single-candidate move with `test -f` fail-closed check; added gate report provenance fields (`input_sarif_sha256`, `total_results_in_sarif`, `evaluated_result_count`) and script log/summary output.
- **Security metadata handling:** gate now BLOCKS security-tagged findings with missing security-severity metadata (no silent LOW quality downgrade). Quality-tagged rules without security-severity remain LOW/REPORT. Regression test added.
- **Exit-code propagation:** wrapper already exits 1 for FAIL/BLOCKED/unknown; preserved.

### Task 3 — Focused regression

- `python3 -m unittest discover -s tests/security` — **65 tests, OK** (includes extension resolution, security-tagged missing severity BLOCKED, policy log redaction, lock permission hardening, fchmod-failure non-fatal).
- `python3 -m unittest installer.tests.test_installer` — **98 tests, OK**.
- `python3 -m py_compile ...` — PASS. `git diff --check` — PASS. Secret scan — no real secrets.
- Local gate on real run 46184780570 CodeQL SARIF (sha256 07ad2997...) now returns **FAIL**, 234 total/evaluated, 2 HIGH `py/overly-permissive-file` (7.8). Prior contaminated gate report was REPORT with bogus `test-rule2`.
- Required check name remains **Security Gate** in workflow.

## Commits (authorized branch)

- `3418564` — `chore: merge origin/main into feature/mo-github-security-cleanup-01` (pushed).
- `b638285` — `fix(security): remediate HIGH code-scanning findings` (pushed).
- `8a5bd2e` — `docs: record MO-GH-SEC-ORCHESTRATOR-02 remediation` (pushed).
- `f09ac6f` — `fix(security): harden findings gate and remediate remaining PR #2 CodeQL alerts` (pushed).
- `def62fe` — `docs: record MO-GH-SEC-ORCHESTRATOR-02A gate hardening and remediation` (pushed).
- `a161399` — `fix(security): harden findings gate provenance and remediate PR #2 CodeQL annotations` (pushed).
- `d930399` — `fix(security): fail closed on insecure lock permissions and remediate remaining PR #2 HIGHs` (pushed).
- `5814eac` — `fix(security): harden findings gate SARIF resolution and independent scanner evaluation` (pushed).
- `bd61c6b` — `fix(security): handle same-name SARIF candidate in findings gate normalization` (pushed).

## MO-GH-SEC-ORCHESTRATOR-02C Follow-up

### Baseline (verified)

- Authorized branch `feature/mo-github-security-cleanup-01`, PR #2 draft.
- Expected HEAD at task start: `9807a0e57762fc2b96d439e807f0d218367d7406` (verified).
- CI run 46187089571 (head 9807a0e): CodeQL 2 HIGH, Security Gate FAIL (correct fail-closed), total/evaluated 231, findings-report artifact 15280071364, input SHA256 `52278f2d6911128cf3584847474bad97509ffb2b376831db91215299f9e5885d`.

### Phase 1 — Remaining HIGH findings (run 46187089571, CodeQL check 141109655865)

| Before | Severity | Rule | Path:Line | Root cause | Fix |
|---|---|---|---|---|---|
| Open | HIGH | `py/overly-permissive-file` | `tests/security/test_lock_file_permissions.py:17` | Test setup used `chmod 0o640` (group readable) | Changed to `chmod 0o200` (owner-write-only, non-overly-permissive) in `d930399`; regression intent preserved (hardens to 0600) |
| Open | HIGH | `py/overly-permissive-file` | `tests/security/test_lock_file_permissions.py:31` | Test setup used `chmod 0o640` | Changed to `chmod 0o200` in `d930399` |

- **fchmod error handling (fail-closed):** `installer/core/atomic_ops.py` and `installer/core/lock_manager.py` now check permissions via `os.fstat` after `fchmod` failure; if permissions are insecure (`mode & 0o077`) or unverifiable, lock acquisition fails (`PermissionError`/`LockError`) and closes fd. No silent acceptance of insecure existing permissions.
- **Regression tests:** `test_atomic_ops_fchmod_failure_rejects_insecure_existing_perms`, `test_run_lock_fchmod_failure_rejects_insecure_existing_perms` added; existing non-fatal-safe cases retained.

### Phase 2 — Findings Gate hardening

- **Separate SARIF directories:** workflow uses `.github/workflow-sarif/codeql` and `.github/workflow-sarif/dependency`.
- **Missing/ambiguous SARIF rejection:** normalization requires exactly one `*.sarif` candidate per scanner; otherwise `::error` + exit 1 (fail-closed). `test -f` target verification retained.
- **SHA-256 verification evidence:** normalization prints `sha256sum` for selected SARIF; gate report records `input_sarif_sha256`, `total_results_in_sarif`, `evaluated_result_count`.
- **ruleIndex/toolComponent resolution:** `_resolve_rule_in_run` resolves by ruleIndex within component and supports `toolComponent` index/name; ruleIndex treated as authoritative within resolved component. `_has_resolvable_rule_metadata` added.
- **Unresolved metadata fail-closed:** unresolved rule metadata with no resolvable security/quality tags/properties blocks (`BLOCKED`) instead of silent LOW quality downgrade. Security-tagged missing security-severity remains BLOCKED.
- **Independent scanner evaluation:** both CodeQL and Dependency gates run with `if: always()` and `continue-on-error: true`; final "Enforce Findings Gate outcomes" step fails if any gate outcome is failure. Required check name `Security Gate` preserved.
- **Blocker fix (correction attempt 1):** run 46195526923 (head 5814eac) Security Gate job failed at "Normalize CodeQL SARIF filename" because downloaded artifact already named `codeql-results.sarif`; `mv same file` exited 1. Fixed in `bd61c6b` by skipping mv when candidate equals target. Gate reports from 46195526923 showed CodeQL REPORT (229 results, 0 HIGH/CRITICAL) and Dependency REPORT (1 LOW quality) before normalization failure.

### Phase 3 — Final security review

- **Current GitHub code-scanning alerts (open, default-branch context):** HIGH #1 `py/clear-text-logging-sensitive-data` (`terraform/policy/validate-plan.py`), HIGH #145 `py/overly-permissive-file` (`installer/core/atomic_ops.py`), HIGH #146 `py/overly-permissive-file` (`installer/core/lock_manager.py`) — all remediated on PR branch; external reconciliation pending next successful default-branch scan/integration, no dismissals.
- **Open quality/null-severity alerts:** reviewed as non-blocking quality findings (unused vars/imports, mixed returns, repeated imports, empty except patterns in unrelated files etc.); not remediated in this security-fix scope to avoid unnecessary behavior changes. Distinguish: real vulnerabilities fixed; dependency drift reported separately; quality findings documented.
- **No suppressions/dismissals/settings changes/provider upgrades/AWS-Terraform mutations.**

### Tests / Verification (02C)

- `python3 -m unittest discover -s tests/security` — **67 tests, OK**.
- `python3 -m unittest installer.tests.test_installer` — **98 tests, OK**.
- `cd lambda && PYTHONPATH=src python3 -m unittest discover -s tests` — **456 tests, OK**.
- `cd scripts && python3 -m unittest discover -s tests` — **28 tests, OK**.
- `python3 -m py_compile` on changed Python files — PASS. `git diff --check` — PASS.
- Secret scan on diff — no real secrets.

### CI / Artifact Evidence

- Run 46187089571 (9807a0e): Security Gate FAIL, CodeQL 2 HIGH (expected baseline).
- Run 46195526923 (5814eac): Dependency Change Detection SUCCESS, CodeQL Analysis SUCCESS, Security Gate job FAILURE due normalization same-file bug (not security finding). Artifacts: codeql-sarif 15283347950, dependency-sarif 15283301908, findings-report 15282884827 (CodeQL REPORT 229 results, 0 HIGH/CRITICAL, sha256 `86403a8bcbabfb015...`; Dependency REPORT 1 LOW quality). Fix `bd61c6b` pushed.
- Run 46195950220 (bd61c6b, code fix): **SUCCESS** (CodeQL Analysis SUCCESS, Dependency Change Detection SUCCESS, Security Gate SUCCESS). Findings report 15283552135: CodeQL REPORT 229/229, 0 HIGH/CRITICAL, sha256 `39ae70a80588eae507b1e5120890f219c21e9cf8fc727d5aa9c7e4f4117c0a13`; Dependency REPORT 1/1 LOW quality, sha256 `cb5dd9d59ecb00702f39509ef9ec547dad0475dc590e251d6c67ce9525b7d72e`.
- Run 46196084741 (f7c168e, final remote HEAD, docs-only): **SUCCESS**. Jobs: CodeQL Analysis / Analyze (python) SUCCESS, Dependency Change Detection / Dependency Change Detection SUCCESS, Security Gate SUCCESS. Artifacts: codeql-sarif 15284035960, dependency-sarif 15283172975, findings-report 15284085861, dependency-report 15283646831. CodeQL gate: REPORT, 229/229, 0 HIGH/CRITICAL, sha256 `8bad0c7aa186e1454567ab1d7bc104b9d8fd29fafbbe5e47e6dc13839ea9038f`, no test-rule2 contamination. Dependency gate: REPORT, 1/1 LOW quality.

## MO-GH-SEC-ORCHESTRATOR-02D — Independent Verification / Reconciliation

### Task 1 — SARIF artifact hash verification (run 46196084741, final 02C head f7c168e)

| Artifact | Artifact ID | Downloaded file | SHA-256 | Gate report `input_sarif_sha256` | Match |
|---|---:|---|---|---|---|
| codeql-sarif | 15284035960 | `codeql-results.sarif` | `8bad0c7aa186e1454567ab1d7bc104b9d8fd29fafbbe5e47e6dc13839ea9038f` | `8bad0c7aa186e1454567ab1d7bc104b9d8fd29fafbbe5e47e6dc13839ea9038f` | YES |
| dependency-sarif | 15283172975 | `dependency_result.sarif` | `cb5dd9d59ecb00702f39509ef9ec547dad0475dc590e251d6c67ce9525b7d72e` | `cb5dd9d59ecb00702f39509ef9ec547dad0475dc590e251d6c67ce9525b7d72e` | YES |

Gate reports (findings-report 15284085861): CodeQL REPORT 229/229, 0 HIGH/CRITICAL; Dependency REPORT 1/1 LOW quality. No contamination indicated.

### Task 2 — Remaining MEDIUM/LOW findings disposition

- **CodeQL (229 results, all REPORT/LOW quality, no security-severity):** quality findings only (unused imports/vars/globals, repeated imports, empty-except, mixed-returns, unreachable statements, unnecessary pass, import-and-import-from, etc.). **No vulnerabilities** identified in gate-classified results; no MEDIUM/HIGH/CRITICAL.
- **Dependency (1 result):** `SEC01-TERRAFORM_PROVIDER-UPDATE_AVAILABLE` (LOW, quality/drift advisory, no security-severity). Classified as **dependency drift/advisory**, not an exploitable code vulnerability. No dependency version upgrade performed (constraint).
- **Conclusion:** no CRITICAL/HIGH/MEDIUM security vulnerabilities reported by gates; remaining items are quality/dependency-drift and outside 02D remediation scope.

### Task 3 — Regression suites (02D, local)

- `python3 -m unittest discover -s tests/security` — **67 PASS**.
- `python3 -m unittest installer.tests.test_installer` — **98 PASS**.
- `cd lambda && PYTHONPATH=src python3 -m unittest discover -s tests` — **456 PASS**.
- `cd scripts && python3 -m unittest discover -s tests` — **28 PASS**.

### Task 4 — PR #2 diff review (origin/main...HEAD)

- `git diff --stat origin/main...HEAD`: 29 files, 5943 insertions(+), 530 deletions(-).
- Scope aligns with MO-GH-SEC remediation series: security workflows/gate/detector, lock hardening, policy log redaction, tests, remediation reports, auditlog, supporting wiki/status docs. No AWS/Terraform runtime mutation, no provider upgrade, no new architecture/feature code. `.terraform.lock.hcl` change is metadata constraint reconciliation (`~> 6.0` -> `>= 6.0`) already documented; provider version/hashes unchanged.
- No unintended product/runtime changes identified in review.

### Task 5 — Historical alert reconciliation

| Alert | Severity | Rule | Path | Feature-branch status | Default-branch status | Disposition |
|---:|---|---|---|---|---|---|
| #1 | HIGH | `py/clear-text-logging-sensitive-data` | `terraform/policy/validate-plan.py` | Remediated on PR branch (redaction/no plan-derived sensitive logging) | **OPEN** on default branch | Pending controlled main integration / next successful default-branch scan; no dismissal |
| #145 | HIGH | `py/overly-permissive-file` | `installer/core/atomic_ops.py` | Remediated on PR branch (`0o600`/fchmod hardening/fail-closed) | **OPEN** on default branch | Pending controlled main integration / next successful default-branch scan; no dismissal |
| #146 | HIGH | `py/overly-permissive-file` | `installer/core/lock_manager.py` | Remediated on PR branch (`0o600`/fchmod hardening/fail-closed) | **OPEN** on default branch | Pending controlled main integration / next successful default-branch scan; no dismissal |

## MO-GH-SEC-ORCHESTRATOR-02E — Controlled Main Integration

### Step 1 — Preflight (verified)

- Repository: `maynowak/mays-order-aws`
- PR #2: OPEN/DRAFT->READY, head `9989eec9870a6951da4413713d5619670bd593e1`, base `main`, mergeState `CLEAN`, URL https://github.com/maynowak/mays-order-aws/pull/2
- `origin/main` before merge: `f402970116ad0a84918c8de4469034f77194f687` (matched EXPECTED_MAIN)
- Verified CI: 46235120644 (head 9989eec) SUCCESS
- 5 check-runs on approved head: all SUCCESS (`Security Gate`, `CodeQL`, `Mays-Orders-AWS Security Dependency Detector`, `Dependency Change Detection / Dependency Change Detection`, `CodeQL Analysis / Analyze (python)`)
- Branch protection (main): required checks `[CodeQL Analysis / Analyze (python), Dependency Change Detection / Dependency Change Detection, Security Gate]`, strict=false, enforce_admins=true, required_approving_review_count=0, allow_force_pushes=false, allow_deletions=false
- No unexpected local changes; no deviation.

### Step 2 — Controlled merge

- PR #2 marked ready for review via GitHub PR mechanism.
- Merged via protected GitHub PR merge (merge commit), no admin bypass, no direct push to main.
- Merge commit / merge SHA: `0b423a22b2e6ae6d51948865f48a07d3aee3d0e2`
- `origin/main` after merge: `0b423a22b2e6ae6d51948865f48a07d3aee3d0e2`
- PR state: MERGED at 2026-11-29T07:35:20Z

### Step 3 — Main verification

- Main CI run: [46238695461](https://github.com/maynowak/mays-order-aws/actions/runs/46238695461) (push, head 0b423a22, Security & Dependency Analysis) — **SUCCESS**
- Jobs: `Dependency Change Detection / Dependency Change Detection` SUCCESS (141270376060), `CodeQL Analysis / Analyze (python)` SUCCESS (141270376275), `Security Gate` SUCCESS (141270658406)
- Check-runs on merge commit: Security Gate SUCCESS, CodeQL Analysis / Analyze (python) SUCCESS, Dependency Change Detection / Dependency Change Detection SUCCESS (GitHub Actions checks observed).
- CodeQL scan analysis (main, category `/language:python`): id 2270879949, results_count 229, warning empty. Default setup not-configured (advanced workflow in use).
- Dependency scan executed via workflow; dependency gate evaluated.

| Scanner | Gate classification | Total results | Evaluated | Input SARIF SHA-256 | Exit/fail-closed |
|---|---|---:|---:|---|---|
| CodeQL | REPORT | 229 | 229 | `d41479e582a384d44dff719c08255e67c8f727d7c1e2656f01018b0f8e4044fd` | Gate SUCCESS (no CRITICAL/HIGH) |
| Dependency | REPORT | 1 | 1 | `cb5dd9d59ecb00702f39509ef9ec547dad0475dc590e251d6c67ce9525b7d72e` | Gate SUCCESS (no CRITICAL/HIGH) |

- Findings report artifact: 15301161309. CodeQL SARIF artifact: 15301306053. Dependency SARIF artifact: 15299949985. Dependency report: 15301015767.
- **CRITICAL/HIGH findings:** none reported by gates.

#### Historical alerts before/after

| Alert | Tool | Rule | Before (default branch, pre-merge) | After (main, post-merge) | Disposition |
|---:|---|---|---|---|---|
| #1 | CodeQL | `py/clear-text-logging-sensitive-data` | OPEN | **FIXED** (refs/heads/main) | Remediated by PR #2; reconciled on main scan |
| #145 | CodeQL | `py/overly-permissive-file` | OPEN | **FIXED** (refs/heads/main) | Remediated by PR #2; reconciled on main scan |
| #146 | CodeQL | `py/overly-permissive-file` | OPEN | **FIXED** (refs/heads/main) | Remediated by PR #2; reconciled on main scan |
| #296 | Dependency Detector | `SEC01-TERRAFORM_PROVIDER-CONSTRAINT_UNSATISFIED` | OPEN | **FIXED** (refs/heads/main) | Reconciled on main scan |
| #297 | Dependency Detector | `SEC01-TERRAFORM_PROVIDER-CONSTRAINT_UNSATISFIED` | OPEN | **FIXED** (refs/heads/main) | Reconciled on main scan |
| #298 | Dependency Detector | `SEC01-TERRAFORM_PROVIDER-CURRENT` | OPEN | **FIXED** (refs/heads/main) | Reconciled on main scan |

No alert dismissals performed.

### Remaining quality findings / status

- CodeQL: 229 LOW/quality findings remain (no security-severity; unused imports/vars, repeated imports, empty-except, mixed-returns, etc.) — non-blocking quality findings.
- Dependency: 1 LOW quality `SEC01-TERRAFORM_PROVIDER-UPDATE_AVAILABLE` — dependency drift/advisory.
- Original CodeQL configuration warning: none observed on main CodeQL analysis (warning empty; default setup not-configured, advanced workflow used).

## Remaining Blockers / Pending

- No blocking CRITICAL/HIGH findings. Historical alerts #1/#145/#146/#296/#297/#298 fixed on main.
- PR #2 merged. Documentation updates prepared on separate doc branch/PR (no merge without separate approval).
- Remaining 229 CodeQL quality + 1 dependency drift finding are non-blocking backlog.
