# MO-RC4-SECURITY-PATCH-DOCUMENTATION-01 — EXECUTION LOG

**Status:** documentation package built and pushed; publication gate in progress (see §7).
**Mode:** CONSOLIDATED_RELEASE_DOCUMENTATION. No source-code change, no installer change, no AWS operation, no main merge, no production deployment.
**Release:** RC4 – Security Patch · tag `rc4-security-patch` · pre-release · production approval pending.

## 1. Scope and governance

- Read `AGENTS.md`, `docs/AI_AUDITLOG.md` (execution-log rules), the RC4 cleanup contract and historical RC4 release documents.
- Constraints observed: no source/installer change, no AWS call, no main merge, no tag overwrite, no secret in any artefact.

## 2. Release source (verified)

| Item | Value | How verified |
|---|---|---|
| Source commit | `e9e2926681f133b877c069903aff6c8aae6fae8c` (`origin/main`) | `git rev-parse origin/main` |
| Source tree | `906e2c0ac23e00ade4eac70ceabf7455b003603d` | `git rev-parse HEAD^{tree}` in isolated worktree |
| Baseline release | `v0.6.0-rc.1` → `5bc154e` (ancestor of `origin/main`) | `git merge-base --is-ancestor` |
| Main CI | run `46274504201` on `e9e2926`: success (CodeQL, Dependency Change Detection, Security Gate) | `gh run view` |
| Deployment fingerprint | `eb7051c52b4334cb00ef7a4ca37d386901c60c204ecb23c415923112dd142640` (PR #20 algorithm applied to this tree; function not present on `main`) | computed, not comparable with `3d00e6a0…` (includes 01E) |
| Lambda artefact | `90eb668d0fc0f0ce53d287f22f290037ecde8b324573b621a6d9036683946b77` (47462 B) | `build_zip.py` in worktree |
| Cognito backup artefact | `0da16f87246340028fd1a380f248a6b130a426f2b926126585cd0f2e2ad8cde1` (4812 B) | `build_zip.py` in worktree |

Documentation changes do not touch deployment-relevant paths, so the fingerprint is expected to stay identical for the tagged commit. This is re-verified in §7.

## 3. Current source verification (executed on `e9e2926`)

| Suite | Result |
|---|---|
| `python3 -m unittest discover -s installer/tests -p 'test_*.py'` | 691 tests, OK, skipped 2 (exit 0) |
| `cd lambda && compileall` + `PYTHONPATH=src python3 -m unittest discover -s tests` | 456 tests, OK |
| `python3 -m unittest discover -s module_builder/tests` | 129 tests, OK |
| `python3 -m unittest discover -s tests/security` | 74 tests, OK |
| `cd scripts && python3 -m unittest discover -s tests` | 28 tests, OK |

Terraform was not executed for this documentation task (no plan, no apply, no init against AWS).

## 4. Historical evidence used (cited, not re-executed)

CodeQL and dependency remediation reports, Dependabot upgrade report, RC4 lifecycle reports, QA-01 and QA-02 reports (branches as listed in the package), PR #20 CI at head `6be8b46`. Each claim in the package carries a `HISTORICAL`, `CURRENT SOURCE`, `PENDING` or `BLOCKED` label.

## 5. Documentation groups (committed and pushed)

| Group | Commit | Content |
|---|---|---|
| A | `238cf7e` | `docs/release/rc4-security-patch/` — README, RELEASE-OVERVIEW, SECURITY-REPORT, INSTALLER-OPERATIONS-GUIDE, QA-VERIFICATION, COMPATIBILITY-KNOWN-ISSUES, QUICKSTART, `RC4-SECURITY-PATCH-DOSSIER.pdf` (17 pages, A4), `dossier/` (HTML source, `build-pdf.sh`) |
| B | `ac16716` | links in root `README.md`, `docs/release/README.md` (documented subdirectory exception), wiki portal `11`, wiki `07`, `QUELLEN.md` |
| C | this commit | `docs/PROJECT_STATUS.md`, `docs/AI_AUDITLOG.md`, this log |

Checks before commit A/B: `git diff --cached --check` OK; secret pattern scan on staged text: one descriptive hit (`password/secret/token=` as a rule description), no secret; PDF text scan: 0 hits.

PDF verification: 17 pages, A4; cover, table of contents, two diagrams, tables and page breaks rendered and inspected; 28 URI link annotations; page numbers in footer.

## 6. Known decisions and deviations

- **Source revision:** the release documents `origin/main` `e9e2926`. Installer hardening 01A–01E (PR #20, draft) is **not** included. This is documented in every release document.
- **Subdirectory:** the release-directory policy forbade new subdirectories. The owner explicitly requested `docs/release/rc4-security-patch/`. The policy now lists this single exception.
- **Language:** the package is in English, as requested. Wiki additions are short German entries that link to it.
- **Asset:** `MAYS-ORDERS-AWS-v0.6.0-rc.1.pdf` is not replaced. The new PDF is an additional asset of the new pre-release.

## 7. Publication gate (status)

| Step | Status |
|---|---|
| Final documentation commit | pending (group C) |
| Draft PR for CI on the exact head (no merge) | pending |
| CI on the exact head | pending |
| Fingerprint re-verified on final head | pending |
| Annotated tag `rc4-security-patch` on the documented commit | pending |
| Workflow trigger check (no tag or release trigger exists) | verified: `.github/workflows/` contains no `tags:`, `release:` or `workflow_run` trigger |
| GitHub pre-release with notes and PDF asset | pending |

## 8. Open questions and risks

- Publishing a pre-release from a documentation commit on top of `main` is a deliberate choice of this package. The release owner may prefer another target.
- PR #20 merge decision outstanding; it determines whether the drift-classifier fix (K1) is part of a later release.
- Live bootstrap provider compatibility, root Dependabot post-fix run, live privacy E2E and production approval remain open.

## 9. Resume point

Continue with §7 in order: CI on the pushed head via a draft PR, fingerprint check, annotated tag, pre-release with PDF, then a post-publication audit entry.
