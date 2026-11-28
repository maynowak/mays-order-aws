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

- PR #2 checks on `3418564`: CodeQL Analysis / Analyze (python) SUCCESS; Dependency Change Detection SUCCESS; Security Gate (findings evaluation) SUCCESS; Mays-Orders-AWS Security Dependency Detector SUCCESS; **CodeQL check FAILURE** (check run 141094330112) due 5 high `py/insecure-temporary-file` in `tests/security/test_findings_gate.py` + 1 warning/7 notes. These 5 highs are fixed in `b638285`; post-push CI verification pending.
- Post-`b638285` CI: pending at report time.

## Remaining Blockers / Pending

- GitHub CodeQL/Dependency scan on `b638285` must complete and be verified.
- Alerts #1, #145, #146, #296, #297 external reconciliation pending next successful scan/artifact evidence; no dismissals performed.
- PR #2 remains draft; no main merge.
