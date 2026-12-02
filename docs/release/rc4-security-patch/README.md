# RC4 – Security Patch (`rc4-security-patch`) — Release Documentation

**Mays Orders AWS** · Pre-Release · Documentation date: 30 November 2026

| Item | Value |
|---|---|
| Release name | **RC4 – Security Patch** |
| Git tag | `rc4-security-patch` (annotated, new; no existing tag overwritten) |
| Baseline release | `v0.6.0-rc.1` (RC4, release commit `5bc154e`, in `main`) |
| Source revision (deployment code) | `origin/main` `e9e2926681f133b877c069903aff6c8aae6fae8c` (tree `906e2c0ac23e00ade4eac70ceabf7455b003603d`) |
| Tagged revision | the single documentation commit on top of the source revision (documentation only, no code change). The exact commit is recorded in the GitHub release notes and in `docs/AI_AUDITLOG.md`. |
| Status | **DOCUMENTED / CORRECTED PRE-RELEASE PREPARED — PUBLICATION PENDING OWNER APPROVAL** |
| Correction revision | `origin/main` `a377ba667ebe908372f59091d710a1d2c9dbbc31` (includes installer hardening 01A–01E, plan/metadata consolidation, QA-03A–03D, ephemeral QA policy) |
| Proposed tag | `rc4-security-patch.1` (not created; the published tag `rc4-security-patch` is not moved) |

> **Production is not approved.** This package documents an engineering and
> security baseline. It does not authorise a production deployment, real personal
> data processing, or a live privacy release.

> **Correction status (2026-12-02).** The published pre-release `rc4-security-patch`
> (source `e9e2926`, tag on `8d2aeba`) described destroy safeguards that existed only on
> the remediation branch (errata E1–E5, `docs/reports/MO-RC4-SECURITY-PATCH-ERRATA-01.md`).
> This package is updated for the corrected pre-release on current `main` `a377ba6`, where
> the installer hardening is integrated and the standard lifecycle was verified end-to-end
> (QA-03A–03D). Historical and current evidence are labelled separately; see
> [CORRECTED-PRERELEASE-NOTICE.md](CORRECTED-PRERELEASE-NOTICE.md).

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
| [CORRECTED-PRERELEASE-NOTICE.md](CORRECTED-PRERELEASE-NOTICE.md) | Correction notice, proposed tag, outdated-documentation warning, publication checklist |
| [RELEASE-OVERVIEW.md](RELEASE-OVERVIEW.md) | Product, RC4 architecture, scope and changes against the original RC4 |
| [SECURITY-REPORT.md](SECURITY-REPORT.md) | Security cleanup, CodeQL, dependency and provider evidence, open findings |
| [INSTALLER-OPERATIONS-GUIDE.md](INSTALLER-OPERATIONS-GUIDE.md) | Normal operation and exceptional recovery of the installer lifecycle |
| [QA-VERIFICATION.md](QA-VERIFICATION.md) | Historical, current-source and pending verification, QA-01/02 and QA-03 |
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
| **CURRENT MAIN** | Re-executed on current `main` `a377ba6` (QA-03A–03D) and bound by its CI |
| **PENDING** | Not yet verified or awaiting an external decision or run |
| **BLOCKED** | Cannot be verified until a stated prerequisite exists |

## Related historical documents (not duplicated here)

- Previous release: [RELEASE-v0.6.0-rc.1.md](../RELEASE-v0.6.0-rc.1.md) / [PDF](../RELEASE-v0.6.0-rc.1.pdf)
- Canonical project status: [PROJECT_STATUS.md](../../PROJECT_STATUS.md), [RELEASE_NOTES.md](../../RELEASE_NOTES.md)
- Security evidence: [MO-GH-CODEQL-QUALITY-REMEDIATION-01](../../reports/MO-GH-CODEQL-QUALITY-REMEDIATION-01-EXECUTION.md), [MO-GH-DEPENDABOT-UPGRADE-01](../../reports/MO-GH-DEPENDABOT-UPGRADE-01-EXECUTION.md)
- Lifecycle evidence: [MO-RC4-AWS-LIFECYCLE-FINAL-01](../../reports/MO-RC4-AWS-LIFECYCLE-FINAL-01.md), [QA-03 final report](../../reports/MO-AWS-STANDARD-LIFECYCLE-QA-03-FINAL-REPORT.md) (current main)
- QA-02 evidence: branch `test/mo-aws-full-lifecycle-qa-02` (not merged; no report file in `main`)
- Audit trail: [AI_AUDITLOG.md](../../AI_AUDITLOG.md)

Historical reports are kept unchanged. This package links to them and does not
copy their complete execution logs.
