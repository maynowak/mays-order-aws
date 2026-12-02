# MO-RC4-SECURITY-PATCH-ERRATA-01 — Release documentation correction (prepared)

**Status:** `PREPARED / NOT PUBLISHED` — no tag change, no asset replacement, no release re-publication.
**Affected release:** tag `rc4-security-patch` (annotated) → commit `8d2aeba2bf90d19f0e6119ef6d3828b426ae6777`;
deployment source revision `origin/main` `e9e2926681f133b877c069903aff6c8aae6fae8c`.
**Prepared:** 2026-12-01 · **Evidence base:** code read on `e9e2926`, consolidated branch
`feature/mo-installer-plan-metadata-consolidation-01`, and the contract
`docs/contracts/INSTALLER-PLAN-AND-METADATA-CONTRACT.md` §9–§10, §13.

---

## 1. What is wrong

The published package states that the **destroy** path of the release revision performs
manifest-bound ownership and drift checks and refuses to run without a plan manifest. On the
release revision that is not the case. The checks exist only on the remediation branch, which
is integrated into the consolidated plan/metadata branch — not into `e9e2926`.

Verified code evidence on `e9e2926`:

| Claim in the release package | Code on `e9e2926` | Verdict |
|---|---|---|
| "`destroy` stops with `Destroy blocked: manifest missing`" | String does not exist in `installer/cli/main.py` on `e9e2926` (`grep` → 0 hits) | **WRONG** |
| Destroy requires a manifest | `installer/cli/main.py:1786-1787`: `require_manifest=False`, `allow_legacy_manifest=True` | **WRONG** |
| Destroy performs manifest-bound ownership/scope checks | `inspect_destroy_plan_resources` is not called in `installer/cli/main.py` on `e9e2926` (0 hits); the function is added by the remediation branch | **WRONG** |
| Destroy prints a full deletion inventory | Present on `e9e2926` (inventory block before approval) | correct |
| Destroy validates the cleanup-contract target and residual state | Present on `e9e2926` (`validate_cleanup_target`, `residual_resources`) | correct |
| Missing manifest during destroy is refused | `installer/cli/main.py:1132-1141` prints `WARNING: Plan has no manifest (legacy artifact); destroy continues with filename/context/cleanup checks only.` and returns `True` | **WRONG** (opposite behaviour) |

The package is internally inconsistent: `QA-VERIFICATION.md` (rows 01C/01E) and
`COMPATIBILITY-KNOWN-ISSUES.md` (K1/K3) correctly state that these capabilities are
"on PR #20, not merged", while `INSTALLER-OPERATIONS-GUIDE.md` and `SECURITY-REPORT.md`
describe them as release behaviour.

## 2. Exact locations (as published, tag `rc4-security-patch`)

| # | File | Location | Faulty text |
|---|---|---|---|
| E1 | `docs/release/rc4-security-patch/INSTALLER-OPERATIONS-GUIDE.md` | §A.8, checklist | "manifest-bound ownership and drift checks (`DRIFT_UNKNOWN` blocks);" and "resource-scope check against account, region, workspace, backend and state key;" |
| E2 | same file | §A.8, paragraph after the checklist | "In the release code, `destroy` stops with `Destroy blocked: manifest missing` when the plan manifest cannot be loaded. QA-01 ran an older installer version that accepted a legacy destroy artefact without a manifest; that behaviour is not part of this release." |
| E3 | `docs/release/rc4-security-patch/SECURITY-REPORT.md` | security-controls list, destroy bullet | "Destroy path: safety analysis, cleanup-contract target validation, deletion inventory, manifest-bound resource-scope check, post-destroy residual state check." |
| E4 | `docs/release/rc4-security-patch/dossier/RC4-SECURITY-PATCH-DOSSIER.html` | §3.6 controls list | `<li>Destroy: safety analysis, cleanup-contract target, deletion inventory, manifest-bound scope check, post-destroy state check.</li>` (this is the source of the same sentence in the PDF) |
| E5 | `docs/release/rc4-security-patch/SECURITY-REPORT.md` | plan-manifest bullet | "`deploy` / `destroy` refuse a plan whose manifest does not match." — true for a *present but mismatching* manifest; misleading because a *missing* manifest is accepted by destroy |

Not faulty (verified, keep as published): drift classification `DRIFT_UNKNOWN` blocking on
`e9e2926`; `UPGRADE_DRIFT_UNVERIFIED` blocker; Policy Gate behaviour; deploy manifest
requirement; state-baseline check.

## 3. Prepared replacement text (drop-in, no structural change)

### E1 + E2 — `INSTALLER-OPERATIONS-GUIDE.md`, §A.8

Replace the checklist entries and the paragraph with:

> Checks the installer performs before and during destroy:
>
> - safety analysis of the destroy plan (`PASS` required);
> - cleanup-contract validation of the target state key;
> - full deletion inventory printed before execution;
> - protection of known shared/protected resources by name and address pattern;
> - post-destroy: `state list` must show **0 resources**, otherwise the installer reports
>   the cleanup contract as not satisfied.
>
> **Manifest behaviour in this release revision (`e9e2926`):** destroy accepts a legacy
> destroy plan **without** a manifest and continues with filename, context and cleanup checks
> only; the installer prints `WARNING: Plan has no manifest (legacy artifact); destroy
> continues with filename/context/cleanup checks only.` A manifest-bound ownership, scope and
> drift gate for destroy is **not** part of this release. It is prepared on the remediation
> line and is described in `docs/contracts/INSTALLER-PLAN-AND-METADATA-CONTRACT.md` §9/§13.

### E3 — `SECURITY-REPORT.md`, destroy bullet

> - Destroy path (this release revision): safety analysis, cleanup-contract target validation,
>   complete deletion inventory, protection of known shared/protected resources, post-destroy
>   residual state check. The manifest-bound ownership/scope gate described in §9/§13 of the
>   plan-and-metadata contract is **not** part of this revision; destroy accepts a legacy plan
>   without a manifest, with a warning.

### E4 — dossier HTML, §3.6

> `<li>Destroy: safety analysis, cleanup-contract target, deletion inventory, protected-resource patterns, post-destroy state check. Manifest-bound ownership/scope is <em>not</em> in this revision (legacy plan without manifest accepted with a warning).</li>`

### E5 — `SECURITY-REPORT.md`, plan-manifest bullet

> - Plan manifest binding: account, project, environment, region, workspace, backend, state key,
>   operation, git commit and SHA-256. `deploy` requires a manifest. `destroy` refuses a
>   *mismatching* manifest but accepts a *missing* one with a warning (legacy path).

## 4. PDF consequence

The dossier PDF `RC4-SECURITY-PATCH-DOSSIER.pdf` (asset of the pre-release, 17 pages) contains
E4 in §3.6. Correcting the PDF requires rebuilding it from the corrected HTML and replacing the
release asset — a publication action, therefore **not performed**. The errata text above is
sufficient to correct the statement in a release note or in a re-issued asset.

## 5. Publication options (owner decision, none executed)

| Option | Effect | Constraint |
|---|---|---|
| A. Publish this errata as a note on the existing pre-release | No asset/tag change; readers see the correction | Requires editing the GitHub release body (publication action) |
| B. Re-issue the documentation package as a new pre-release on the consolidated revision | Correction becomes the primary document | New tag/asset; the consolidated branch is not merged to `main` |
| C. Fold the correction into the next release of the installer | Correction ships with the revision that contains the gates | Depends on the integration of the consolidated branch |

Recommendation: **A now, C as the durable fix.** B only after the consolidated branch is merged
and a full installer lifecycle is re-verified on that revision.

## 6. Not done

No tag change, no asset replacement, no release-body edit, no PDF rebuild, no republication, no
AWS operation, no Terraform plan/apply/destroy, no state change.
