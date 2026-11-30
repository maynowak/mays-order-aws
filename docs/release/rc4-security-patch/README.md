# RC4 – Security Patch (`rc4-security-patch`) — Release Documentation

**Mays Orders AWS** · Pre-Release · Documentation date: 30 November 2026

| Item | Value |
|---|---|
| Release name | **RC4 – Security Patch** |
| Git tag | `rc4-security-patch` (annotated, new; no existing tag overwritten) |
| Baseline release | `v0.6.0-rc.1` (RC4, release commit `5bc154e`, in `main`) |
| Source revision (deployment code) | `origin/main` `e9e2926681f133b877c069903aff6c8aae6fae8c` (tree `906e2c0ac23e00ade4eac70ceabf7455b003603d`) |
| Tagged revision | the single documentation commit on top of the source revision (documentation only, no code change). The exact commit is recorded in the GitHub release notes and in `docs/AI_AUDITLOG.md`. |
| Status | **DOCUMENTED / TAGGED / PUBLISHED AS PRE-RELEASE — PRODUCTION APPROVAL PENDING** |

> **Production is not approved.** This package documents an engineering and
> security baseline. It does not authorise a production deployment, real personal
> data processing, or a live privacy release.

## Who this is for

| Reader | Start here |
|---|---|
| Decision makers | [Release overview](RELEASE-OVERVIEW.md) and [Compatibility & known issues](COMPATIBILITY-KNOWN-ISSUES.md) |
| Security reviewers | [Security report](SECURITY-REPORT.md) |
| Operators | [Quick start](QUICKSTART.md), then [Installer operations guide](INSTALLER-OPERATIONS-GUIDE.md) |
| QA and auditors | [QA & verification](QA-VERIFICATION.md) |
| Everyone | [PDF dossier](RC4-SECURITY-PATCH-DOSSIER.pdf) (consolidated, 12–18 pages) |

## Package contents

| Document | Purpose |
|---|---|
| [README.md](README.md) | This index, release identity and status |
| [RELEASE-OVERVIEW.md](RELEASE-OVERVIEW.md) | Product, RC4 architecture, scope and changes against the original RC4 |
| [SECURITY-REPORT.md](SECURITY-REPORT.md) | Security cleanup, CodeQL, dependency and provider evidence, open findings |
| [INSTALLER-OPERATIONS-GUIDE.md](INSTALLER-OPERATIONS-GUIDE.md) | Normal operation and exceptional recovery of the installer lifecycle |
| [QA-VERIFICATION.md](QA-VERIFICATION.md) | Historical, current-source and pending verification, QA-01 and QA-02 |
| [COMPATIBILITY-KNOWN-ISSUES.md](COMPATIBILITY-KNOWN-ISSUES.md) | RIS, Module Builder, privacy prerequisites, open issues, approval status |
| [QUICKSTART.md](QUICKSTART.md) | Compact operational reference with the existing verified commands |
| [RC4-SECURITY-PATCH-DOSSIER.pdf](RC4-SECURITY-PATCH-DOSSIER.pdf) | Consolidated release dossier (same content, print layout) |
| [dossier/](dossier/) | Source HTML and build script of the PDF dossier |

## Evidence labels

Claims in this package use the following labels. Nothing is labelled `PASS`
without a referenced run or artefact.

| Label | Meaning |
|---|---|
| **HISTORICAL** | Verified in an earlier run or branch; not re-executed for this release |
| **CURRENT SOURCE** | Re-executed on the release source revision during this documentation task |
| **PENDING** | Not yet verified or awaiting an external decision or run |
| **BLOCKED** | Cannot be verified until a stated prerequisite exists |

## Related historical documents (not duplicated here)

- Previous release: [RELEASE-v0.6.0-rc.1.md](../RELEASE-v0.6.0-rc.1.md) / [PDF](../RELEASE-v0.6.0-rc.1.pdf)
- Canonical project status: [PROJECT_STATUS.md](../../PROJECT_STATUS.md), [RELEASE_NOTES.md](../../RELEASE_NOTES.md)
- Security evidence: [MO-GH-CODEQL-QUALITY-REMEDIATION-01](../../reports/MO-GH-CODEQL-QUALITY-REMEDIATION-01-EXECUTION.md), [MO-GH-DEPENDABOT-UPGRADE-01](../../reports/MO-GH-DEPENDABOT-UPGRADE-01-EXECUTION.md)
- Lifecycle evidence: [MO-RC4-AWS-LIFECYCLE-FINAL-01](../../reports/MO-RC4-AWS-LIFECYCLE-FINAL-01.md), [MO-AWS-FULL-LIFECYCLE-QA-02 report](../../reports/MO-AWS-FULL-LIFECYCLE-QA-02-EXECUTION.md)
- Audit trail: [AI_AUDITLOG.md](../../AI_AUDITLOG.md)

Historical reports are kept unchanged. This package links to them and does not
copy their complete execution logs.
