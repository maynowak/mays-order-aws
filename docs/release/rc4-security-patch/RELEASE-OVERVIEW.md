# RC4 – Security Patch: Release Overview

Status: **DOCUMENTED / TAGGED / PUBLISHED AS PRE-RELEASE — PRODUCTION APPROVAL PENDING**

## 1. What Mays Orders AWS is

Mays Orders AWS is a modular, serverless order-management system on AWS. An order
moves through the lifecycle `PENDING → CONFIRMED → PROCESSING → SHIPPED → DELIVERED`.
Terraform builds the infrastructure. A Python installer wraps Terraform with
validation, plan binding, a policy gate and human approval. A Module Builder
generates standalone Terraform projects from the same components.

| Building block | Role | Version in this release |
|---|---|---|
| Order service | API, status machine, persistence, async worker | Lambda runtime Python 3.14 (provided by AWS) |
| Terraform root + 7 child modules | `dynamodb`, `iam`, `lambda`, `cognito`, `api`, `monitoring`, `cloudtrail` | root AWS provider `6.65.0` (unchanged) |
| Bootstrap | State bucket and lock table | AWS provider `6.74.0` (lockfile, PR #12) |
| Installer | Lifecycle CLI (`validate`, `plan`, `deploy`, `destroy`, …) | `0.1.0` |
| Module Builder | Generates standalone Terraform projects (presets `complete`, `orders-service`) | `0.1.0` |
| Policy Gate | `terraform/policy/validate-plan.py` on the plan JSON | unchanged rule file, changed output handling (§4) |
| Deployment version | Deployment identity of the test stack | `0.2.0` (RC4 test stack); release label is RC4 |

## 2. RC4 architecture

```text
 Client (JWT from Cognito)
        │ HTTPS
        ▼
 Cognito User Pool ──JWT──► API Gateway HTTP API (JWT authorizer on all routes)
                                   │ AWS_PROXY
                                   ▼
                            Order Lambda (Python 3.14)
                              │          │
                 DynamoDB ◄───┘          └──► SQS orders queue ──► Worker Lambda
              (orders table,                                    │
               GSI1 / GSI2)                                     ▼
                                                     status transitions
                                                     DLQ on repeated failure
 CloudWatch: logs, alarms, dashboard · CloudTrail → S3 audit trail
```

Ownership boundaries (documented contracts, verified by the existing reports):

- The installer owns the Terraform lifecycle, but never bypasses approval.
- Terraform state lives in a shared S3 backend with a DynamoDB lock table, separated
  by workspace (`env:/<workspace>/terraform.tfstate`).
- Cognito handles user authentication. IAM handles service-to-service access only.
- The privacy functions (inspect / export / erase / anonymise) exist in code but
  are **not** productively enabled (see [COMPATIBILITY-KNOWN-ISSUES.md](COMPATIBILITY-KNOWN-ISSUES.md)).

## 3. Lifecycle

```text
validate → plan --remote → Policy Gate → human approval → deploy --plan
        → verify (state, outputs, identity, tests) → [upgrade readiness]
        → plan-destroy → destroy --plan → residual verification → state check
```

The full procedure is in [INSTALLER-OPERATIONS-GUIDE.md](INSTALLER-OPERATIONS-GUIDE.md).

## 4. What changed compared with the original RC4 (`v0.6.0-rc.1`)

The original RC4 (`v0.6.0-rc.1`, release commit `5bc154e`) was verified with an
AWS development lifecycle (58 resources created, live E2E, 58 destroyed, state
empty). This patch changes the security and quality baseline of the same code
line. It does not change the order API contract.

| Area | Original RC4 `v0.6.0-rc.1` | RC4 Security Patch (`e9e2926`) |
|---|---|---|
| CodeQL results (main) | 101 open at baseline of MO-GH-CODEQL-QUALITY-REMEDIATION-01 (ERROR 1, WARNING 8, NOTE 92) | **0 ERROR, 0 WARNING; 61 NOTE** (non-blocking, see [SECURITY-REPORT.md](SECURITY-REPORT.md)) |
| Dependency detector | 1 advisory, one false positive (`LOCK_CONSTRAINT_DRIFT`, #332) | false positive fixed by semantic constraint comparison; **#349 `UPDATE_AVAILABLE` remains open** (advisory) |
| GitHub Actions | tag-referenced actions (`checkout v4`, `setup-python v5`, …) | **SHA-pinned** actions; setup-python 7.1.0, checkout 7.0.1, upload-artifact 7.0.2, download-artifact 8.0.2 |
| Dependency automation | not configured for Actions/Terraform in CI | Dependabot config for `github-actions` and `terraform`; 5 Dependabot PRs consolidated and superseded (PR #8–#12) |
| Security Gate | echo-only gate (before MO-GH-SEC-03) | **Findings gate**: fail-closed on missing, corrupt or HIGH/CRITICAL SARIF; negative simulations verified |
| Main branch protection | not verified | required checks (`CodeQL Analysis / Analyze (python)`, `Dependency Change Detection`, `Security Gate`), `enforce_admins=true` verified |
| Bootstrap provider | `hashicorp/aws` 6.66.0 | `hashicorp/aws` **6.74.0** (lockfile; offline init/validate/schema verified; live compatibility **not** verified) |
| Policy Gate output | detailed violation text on FAIL | **details omitted from log output on FAIL**; redaction of sensitive patterns added (operators must review the plan JSON directly) |
| Order description (F012) | not present | optional `orderDescription` field integrated into `main` (not deployed in this release) |
| Installer lifecycle hardening (01A–01E) | not present | **on PR #20 (draft, not merged)** — **not part of this release revision** |

Also merged into `main` after `v0.6.0-rc.1` but unrelated to security: documentation,
wiki consolidation, RIS integration reference (documentation pointer only).

## 5. Scope and non-scope

**In scope**

- Security and quality remediation of the existing `main` line (CodeQL, dependency
  and Actions supply chain, provider lock, Security Gate).
- Documentation package for the release, consolidated evidence, PDF dossier.

**Not in scope of this release**

- Production deployment or production approval.
- Live privacy E2E against real infrastructure.
- Provider upgrades beyond the bootstrap lockfile; root provider stays on 6.65.0.
- Installer lifecycle remediation 01A–01E (PR #20) — pending separate merge decision.
- Any AWS resource creation, apply or destroy as part of this documentation task.

## 6. Verified source revision and deployment fingerprint

| Identity | Value | Verification |
|---|---|---|
| Source commit | `e9e2926681f133b877c069903aff6c8aae6fae8c` (`origin/main`) | `git rev-parse origin/main` |
| Source tree | `906e2c0ac23e00ade4eac70ceabf7455b003603d` | `git rev-parse HEAD^{tree}` |
| Main CI | run `46274504201` on `e9e2926` — success (CodeQL, Dependency Change Detection, Security Gate) | `gh run view` |
| Lambda artefact | `lambda/dist/lambda.zip` `90eb668d0fc0f0ce53d287f22f290037ecde8b324573b621a6d9036683946b77` (47462 B) | rebuilt with `build_zip.py` in an isolated worktree |
| Cognito backup artefact | `lambda/dist/cognito_backup.zip` `0da16f87246340028fd1a380f248a6b130a426f2b926126585cd0f2e2ad8cde1` (4812 B) | rebuilt, identical to documented hash |
| Deployment source fingerprint (`canonical`, PR #20 algorithm applied to this tree) | `eb7051c52b4334cb00ef7a4ca37d386901c60c204ecb23c415923112dd142640` | **the fingerprint function is not present on `main`**; value computed with the PR #20 module on this tree; it is therefore not comparable with fingerprints from the PR #20 QA evidence (`3d00e6a0…`, which includes 01E) |

The documentation commit changes no deployment-relevant path, so the fingerprint
stays identical for the tagged revision. The tag is therefore a documentation
checkpoint on the same deployment source.
