# RC4 – Security Patch: Security Report

Status: **DOCUMENTED / TAGGED / PUBLISHED AS PRE-RELEASE — PRODUCTION APPROVAL PENDING**
Evidence labels: **HISTORICAL** (earlier run, cited) · **CURRENT SOURCE** (re-executed on `e9e2926` for this package) · **PENDING** · **BLOCKED**

> This report consolidates evidence. It is not a penetration test and not a
> full security audit. No secret, credential, token or raw Terraform state is
> part of this package.

## 1. Summary

> **Correction note (2026-12-02).** This report is updated for the corrected pre-release on
> current `main` `a377ba6`. Statements that describe the published tag `rc4-security-patch`
> (source `e9e2926`) are labelled as such; errata E1–E5 are reflected in §3.4 and the
> operations guide.

| Area | Result | Label |
|---|---|---|
| Code-scanning ERROR / WARNING on `main` | **0 / 0** (down from 1 / 8 at baseline) | HISTORICAL (MO-GH-CODEQL-QUALITY-REMEDIATION-01, 01A/01B main evidence) |
| CodeQL NOTE findings on `main` | **61** remaining, non-blocking, case-by-case | HISTORICAL (SARIF 61/61) |
| Dependency detector | 1 advisory open (#349, `UPDATE_AVAILABLE`); false positive #332 fixed | HISTORICAL |
| Critical / High findings | none reported on `main` | HISTORICAL |
| GitHub Actions | SHA-pinned; verified upstream tags | HISTORICAL (MO-GH-DEPENDABOT-UPGRADE-01) |
| Main CI on release source (`e9e2926`) | run `46274504201` success: CodeQL, Dependency Change Detection, Security Gate | CURRENT SOURCE (run inspected) |
| Security test suite on release source | 74 tests OK | CURRENT SOURCE |
| Installer test suite on release source | 691 tests OK, 2 skipped | CURRENT SOURCE (historical revision) |
| Installer test suite on current main `a377ba6` | **780 tests OK, 2 skipped** (incl. policy guard) | CURRENT MAIN |
| Root Dependabot `terraform /terraform` run after fix | not observed | PENDING |
| Live compatibility of bootstrap provider 6.74.0 | not verified | PENDING |

## 2. Starting point (before the security line)

Recorded in `docs/PROJECT_STATUS.md` (MO-GH-SEC-01 audit, 2026-11-28):

- 257 open code-scanning alerts, 3 of them high.
- `main` without branch protection or rulesets.
- Security Gate in an echo-only state (no findings evaluation).
- Dependency detector defects (`~>`, latest, lock constraint drift).
- GitHub Actions referenced by tags instead of commit SHAs.

Later CodeQL analyses on `main` report a different number (101 results at the
MO-GH-CODEQL-QUALITY-REMEDIATION-01 baseline). The two counts come from different
snapshots and scopes. Both are reported as recorded; neither is reconciled
here.

## 3. Improvements in this patch

### 3.1 CodeQL quality remediation

Source: [MO-GH-CODEQL-QUALITY-REMEDIATION-01](../../reports/MO-GH-CODEQL-QUALITY-REMEDIATION-01-EXECUTION.md) (HISTORICAL).

| Severity | Baseline | After remediation (main) |
|---|---:|---:|
| ERROR | 1 | 0 |
| WARNING | 8 | 0 |
| NOTE | 92 | 61 (main SARIF 61/61) |
| Dependency advisory (warning at baseline) | 1 (#332) | 0 (#332 fixed by detector) / 1 advisory (#349) |

Batches (commits): `01ee270` wrong-arguments test (ERROR), `7288e78` multiple-definition
warnings, `d18fde3` unused imports and globals, `59ffd7b` mixed-returns notes, `216deab`
semantic terraform constraint comparison (false positive #332).

No alert was dismissed, suppressed or excluded. Alert #327 was verified as used
(no removal). Alert #321 was replaced by a signature-based assertion that keeps the
contract check without an intentionally invalid call.

### 3.2 Dependency and Actions supply chain

Source: [MO-GH-DEPENDABOT-UPGRADE-01](../../reports/MO-GH-DEPENDABOT-UPGRADE-01-EXECUTION.md) (HISTORICAL).

| Item | Before | After |
|---|---|---|
| `actions/setup-python` | v5 | 7.1.0, SHA-pinned |
| `actions/checkout` | v4 | 7.0.1, SHA-pinned |
| `actions/upload-artifact` | v4 | 7.0.2, SHA-pinned |
| `actions/download-artifact` | v4 | 8.0.2, SHA-pinned |
| `hashicorp/aws` (bootstrap lockfile) | 6.66.0 | 6.74.0 |
| `hashicorp/aws` (root lockfile) | 6.65.0 | 6.65.0 (unchanged, deliberate) |

Five Dependabot PRs (#8–#12) were consolidated into PR #18 and closed by GitHub as
superseded. No Dependabot PR was merged or modified directly. Workflow permission
blocks were unchanged; no permission escalation.

### 3.3 Security Gate (findings gate)

Sources: `security/findings_gate.py`, `security/run_findings_gate.sh`, `.github/workflows/security.yml`
(MO-GH-SEC-03 series; HISTORICAL negative simulations recorded in the Dependabot report).

- Fail-closed: missing artifact → BLOCKED (exit 1); corrupted SARIF → BLOCKED (exit 1);
  simulated HIGH finding → FAIL (exit 1).
- CodeQL and dependency scans run under one orchestrator in `security.yml`.
- Required checks on `main` (verified by PR evidence, enforce_admins=true):
  `CodeQL Analysis / Analyze (python)`, `Dependency Change Detection / Dependency Change Detection`, `Security Gate`.

### 3.4 Installer security posture (published revision `e9e2926`; remediation integrated in current main)

The installer contract that protects the lifecycle is inherited from the original RC4.
It is verified by the test suite (CURRENT SOURCE: 691 OK) and by QA evidence
(see [QA-VERIFICATION.md](QA-VERIFICATION.md)):

- Dry-run default: `DRY_RUN=true`, `ALLOW_AWS_OPERATIONS=false`. Mutations need both
  plus `--yes` and an explicit human release.
- Plan manifest binding: account, project, environment, region, workspace, backend,
  state key, operation, git commit and SHA-256. `deploy` refuses a plan whose manifest
  does not match; `destroy` refuses a plan whose **present** manifest does not match.
  **Correction (errata E5):** on the published revision `e9e2926` a **missing** destroy
  manifest was accepted with a warning. In current main `a377ba6` a manifest is required
  for destroy (fail-closed) and `--allow-legacy-manifest` relaxes only the schema version.
- State baseline check (serial, lineage, fingerprint) before apply.
- Protected-resource gate and drift classification. `DRIFT_UNKNOWN` is blocking.
- Destroy path (published revision `e9e2926`, errata E3): safety analysis, cleanup-contract
  target validation, complete deletion inventory, protection of known shared/protected
  resources, post-destroy residual state check. **No** manifest-bound ownership/scope gate.
- Destroy path (current main `a377ba6`): the above **plus** required manifest, drift evidence,
  manifest-bound ownership/scope checks from prior state, and `DRIFT_UNKNOWN` blocking.
- Policy Gate (`terraform/policy/validate-plan.py`, rules in `resource-policy.json`).

**Change in this release:** on a Policy Gate FAIL the console output no longer lists
violation details (`details omitted from log output`), and sensitive patterns (AWS key
IDs, private-key blocks, `password|secret|token|…=` values) are redacted before printing.
Operators must review the plan JSON against `resource-policy.json` directly.

### 3.5 Privacy and secret design (decisions, not activations)

| Document | Status |
|---|---|
| ADR-008 / P00-C security re-review 06 | F-01 and F-03 verified fixed (HISTORICAL) |
| Secret provider foundation (P00-B) | implemented; production key transport and rotation open |
| ApprovalEvidence V2 (12A-1) | **PROPOSED — NOT APPROVED** |
| Production secret / KMS activation | **BLOCKED** |

## 4. Findings that remain

| ID | Finding | Severity | Status | Why it stays open |
|---|---|---|---|---|
| CQ-NOTE | 61 CodeQL NOTE findings: 38 `unused-local-variable`, 22 `empty-except`, 1 `unused-global-variable` (#327, verified used) | NOTE | open, non-blocking | Case-by-case behaviour review required; comments added only to silence are disallowed |
| SEC01-UPDATE | Dependency advisory **#349** `SEC01-TERRAFORM_PROVIDER-UPDATE_AVAILABLE` (`terraform/main.tf`) | advisory | open | Provider upgrade needs separate authorisation and compatibility validation |
| DEP-ROOT | Dependabot `terraform /terraform` post-fix run | — | **PENDING** | Last observed run `46253156121` failed on an old head before the fix; no new run observed |
| PROV-LIVE | Live compatibility of bootstrap provider 6.74.0 | — | **PENDING** | Offline init/validate/fmt/schema only; no live plan or state access in that task |
| DRIFT-FP | Drift classifier: absent `resource_drift` → `DRIFT_UNKNOWN` on `main` | operational | **open on `main`**, fix on PR #20 (01E) | Not part of this release revision; see [COMPATIBILITY-KNOWN-ISSUES.md](COMPATIBILITY-KNOWN-ISSUES.md) |
| PRIV-SECRET | `PRIVACY_INTERNAL_SECRET` not provisioned; live privacy E2E P-01 to P-03 blocked | security prerequisite | **BLOCKED** | Requires separate approval of secret provisioning |

## 5. Accepted limitations

- No penetration test, no full IAM policy deep-dive, no external audit (QA-01 explicitly
  recorded the same limitation for its spot checks).
- Scanner results are as recorded in the cited reports. The current CodeQL/SARIF
  counts on `main` were not re-downloaded for this documentation task.
- Security Gate evaluation is only as complete as the scanner artefacts it receives.
- The release does not change any runtime authorisation rule. It does not enable
  privacy functions in production.

## 6. Secrets and sensitive data in this package

- No credentials, tokens, passwords, raw Terraform state, state versions or plan files
  are included. Only hashes, commit identifiers and run identifiers are cited.
- The Policy Gate output redaction in §3.4 is a control in the release code, not a
  claim that the package itself was scanned for every possible pattern.
