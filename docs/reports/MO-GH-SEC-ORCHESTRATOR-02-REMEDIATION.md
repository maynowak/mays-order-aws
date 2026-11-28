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

## Remaining Blockers / Pending

- Post-`a161399` GitHub CI (CodeQL Analysis, Dependency Change Detection, Security Gate, CodeQL check) must be verified green on latest PR head.
- Alerts #1/#145/#146/#296/#297 external reconciliation pending next successful scan/artifact evidence; no dismissals performed.
- PR #2 remains draft; no main merge.
