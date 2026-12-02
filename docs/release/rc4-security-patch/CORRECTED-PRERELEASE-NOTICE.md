# RC4 – Security Patch — Corrected Pre-Release Notice

**Status: `PREPARED / NOT PUBLISHED`** — no tag created or moved, no asset replaced, no release re-published.
**Prepared:** 2026-12-02 · **Corrected revision:** `origin/main` `a377ba667ebe908372f59091d710a1d2c9dbbc31`

| Item | Value |
|---|---|
| `RELEASE_TITLE` | **RC4 – Security Patch** |
| `PROPOSED_TAG` | **`rc4-security-patch.1`** (annotated; not created) |
| Existing published tag | `rc4-security-patch` → `8d2aeba2bf90d19f0e6119ef6d3828b426ae6777` (source `e9e2926`) — **not moved, not deleted** |
| Superseded documentation | the package text published with `rc4-security-patch` (errata E1–E5) |
| Publication authority | owner approval required; production approval remains separate and is **not** granted |

## 1. Why a corrected pre-release

The published pre-release documentation described destroy safeguards that existed only on the
remediation branch, not on the released source `e9e2926`. The prepared errata
(`docs/reports/MO-RC4-SECURITY-PATCH-ERRATA-01.md`) lists the exact locations E1–E5:

| # | Document | Faulty statement |
|---|---|---|
| E1 | `INSTALLER-OPERATIONS-GUIDE.md` §A.8 | destroy performs manifest-bound ownership and drift checks |
| E2 | same | destroy stops with `Destroy blocked: manifest missing` |
| E3 | `SECURITY-REPORT.md` | destroy control list includes a manifest-bound resource-scope check |
| E4 | dossier HTML §3.6 | same sentence as E3, source of the PDF text |
| E5 | `SECURITY-REPORT.md` | `deploy` / `destroy` refuse a plan whose manifest does not match (misleading: a *missing* destroy manifest was accepted) |

All five statements are corrected in this package for the corrected revision; historical
statements remain labelled as such.

## 2. What the corrected revision contains

| Change | Status |
|---|---|
| Installer hardening 01A–01E (lifecycle binding, ownership gate, partial-state outputs, refresh-evidence drift classifier) | integrated in `main` via PR #20 → PR #22 (`f4d16ff`) |
| Plan/metadata consolidation (single run-dir plan, execution boundary after init, required destroy manifest, contract §13) | integrated |
| Standard lifecycle QA-03A–03D (58/58 deploy, 4/4 functional E2E, 58/58 destroy, residual state 0) | verified on isolated workspace `mays-orders-qa-consolidated-01` |
| Installer suite incl. policy guard | **780 OK, 2 skipped** |
| Ephemeral QA infrastructure policy (contract §14/§14.1: `ris-dev` persistent/protected, `ris-dev2` and temporary QA ephemeral) | integrated |
| CI on the integrated revision | PR head 6/6; `main` push checks 4/4 success |

## 3. Publication checklist (owner actions; none executed)

1. Owner approval for the corrected pre-release and the proposed tag `rc4-security-patch.1`.
2. Create the annotated tag on the exact approved documentation commit; **do not** move or delete
   `rc4-security-patch`.
3. Verify CI on the tagged head (same check set as the integration).
4. Publish a GitHub pre-release titled **RC4 – Security Patch** with the updated
   `RC4-SECURITY-PATCH-DOSSIER.pdf` as asset.
5. Add the outdated-documentation notice to the **existing** pre-release `rc4-security-patch`
   (errata E1–E5; link to this notice) — a note only, no asset replacement, no re-publication of
   `v0.6.0-rc.1`.
6. Verify tag-based links to package README, dossier, security report, release overview and audit log.

## 4. Not part of this correction

- **Privacy E2E** remains open (separate approval/scope).
- **RIS compatibility** remains open: the RIS reference pin still points to contract revision
  `b6ecd5b` without §14.1; refresh in a separate RIS-scoped task.
- **Production approval** remains pending — this document is a pre-release statement only.
- No installer code change, no architecture change, no AWS operation, no lifecycle re-run.
