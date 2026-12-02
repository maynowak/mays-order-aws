# MO-INSTALLER-FINAL-CONSOLIDATION-02 — Execution log (Orders side)

**Date:** 2026-12-01 · **Branch:** `feature/mo-installer-plan-metadata-consolidation-01` (PR #22, draft)
**Base:** `origin/main` `e9e2926681f133b877c069903aff6c8aae6fae8c` · **Integrated:** PR #20
`feature/mo-installer-lifecycle-remediation-01` head `6be8b46229721e60046e3f02997fd179fabf117c`
**Mode:** controlled branch integration. No AWS operation, no remote plan, no apply/destroy, no state
manipulation, no artifact deletion, no provider upgrade, no main merge, no tag change, no republication.

---

## Group A — Orders integration

### A.1 Divergence and conflict surface (measured)

| Item | Value |
|---|---|
| Merge base | `e9e2926` (both branches from `main`) |
| PR #22 only / PR #20 only | 3 / 18 commits |
| Files touched by both since `main` | `docs/AI_AUDITLOG.md`, `installer/cli/main.py`, `installer/terraform/runner.py` |
| Merge conflicts | `docs/AI_AUDITLOG.md` (append-only), `installer/cli/main.py` (4 hunks) |

`installer/terraform/runner.py` merged automatically (PR #22's run-membership change and PR #20's
four-line addition are in disjoint regions).

### A.2 Conflict resolution (principle: never keep one guarantee without the other)

| Hunk | PR #20 side | PR #22 side | Resolution |
|---|---|---|---|
| 1 (deploy, pre-apply) | copies plan **and** manifest into the Terraform dir | no copy; one authoritative path | PR #22: no copy. The manifest stays adjacent to the run-dir plan, which is exactly where the boundary reads it. |
| 2 (deploy, apply) | `init(backend=True)` → `_verify_execution_boundary` → `apply(str(plan_file.resolve()))` | `_make_runner(context, "terraform")` → `apply(str(plan_file))` | Union: `_make_runner(context)` → `init(backend=True)` → `_verify_execution_boundary` → `apply(str(plan_file.resolve()))` |
| 3 (destroy, pre-apply) | copies plan + manifest | no copy | PR #22: no copy |
| 4 (destroy, apply) | init → boundary → `destroy(str(plan_file.resolve()))` | direct `destroy(str(plan_file))` | Union, symmetric to hunk 2 |
| audit log | 22 remediation entries | 1 consolidation entry | Both kept, chronological order, no entry edited or dropped |

### A.3 Guarantees held after integration

- **One execution authority.** The artifact that is verified is the artifact that is executed
  (`str(plan_file.resolve())`), and it is the run-dir copy with its adjacent manifest.
- **No second validation routine.** `_verify_execution_boundary` composes the existing
  `PlanManifest`, `compare_state_baseline`, `load_backend_contract` routines after `init`. It is a
  post-init re-verification (TOCTOU defence), not a parallel implementation; the pre-approval gates
  (`_verify_plan_manifest`, `_verify_version_binding`, `_verify_state_baseline`, `_verify_backup_gate`,
  `_verify_upgrade_readiness`, `_enforce_upgrade_safety`) remain unchanged and still run before the
  human prompt.
- **Run membership preserved.** `verify_plan_integrity` still rejects any plan outside
  `<run-base>/*/plans/`; the boundary cannot admit a foreign plan.
- **Destroy gates present.** Manifest required (missing → `Destroy blocked: manifest missing`),
  drift status evidence required, `DRIFT_UNKNOWN` blocked, complete deletion inventory before
  approval, ownership/scope checks, cleanup contract after destroy.

### A.4 Legacy behaviour against the existing security contract

`--allow-legacy-manifest` survives as a **schema-only** switch (v1 reader). It cannot permit a
missing manifest and cannot relax ownership, state or drift evidence. This closes contract gap G1;
the earlier PR #22 assumption ("destroy accepts legacy plans with a warning") was the `main`
behaviour and is superseded by the remediation contract.

### A.5 H2 version/phase rules vs. implementation

Filename-derived version/phase comparison on deploy/destroy still only warns. The **binding** gate
`_verify_version_binding` (target version, source commit, dirty state, deployment source fingerprint)
blocks before apply/destroy (`Upgrade version binding: BLOCKED`). Contract G2 is therefore a
documentation clarification, not an implementation gap: no code change made.

### A.6 01E edge cases

01E is carried in by the merge unchanged: absent `resource_drift` is `NO_DRIFT` only with refresh
evidence bound to a complete, non-errored plan; missing, disabled or faulty evidence stays
`DRIFT_UNKNOWN` fail-closed. No additional edge-case code was added.

### A.7 Group A evidence

| Check | Result |
|---|---|
| `python3 -m compileall -q installer` | PASS |
| Full installer suite | **775 OK, 2 skipped** (remediation baseline 761 + 14 consolidation regressions) |
| `terraform fmt -check -recursive terraform` | PASS |
| `git diff --check` | PASS (one inherited blank-line-at-EOF normalised in a separate `style:` commit) |
| Secret pattern scan of staged merge | 0 hits |
| Commits | merge `a92039f`, `style` `382d604`, contract `57c0fab`, CI job `17e5ade`/`b3eab3c`, test skip `4f6388f` |

## Group B — RIS contract alignment

Branch `feature/ris-installer-plan-metadata-consolidation-01` (PR #21, draft).

- Reference pin moved `27506ee` → `57c0fab83c7dcb4539acbe9cd8a9e30e28114cfd` (contract after the
  01A–01E integration).
- RIS differences documented as explicit product-specific gaps: no plan manifest, no single
  execution boundary (`init`-then-boundary), no drift-evidence binding, destroy cannot be described
  as contract-conformant.
- RIS routines and plan paths re-verified: `tests/test_plan_metadata_consolidation.py`,
  `test_ris_saved_plan_apply.py`, `test_shared_infra_guard.py`, `test_ris_installer.py` → **94 passed**.
- Full RIS suite on the branch: **3294 passed, 6 failed, 137 skipped** — identical failure set to
  `origin/main` (3286 passed, 6 failed). The six are pre-existing and unrelated:
  missing built `terraform/lambda.zip`, three orchestrator argument-ordering tests, lambda packaging
  exclusions, profile provenance.
- Orders pins (`5cf50a0` clone / `db4f9e7` builder) untouched.

## Group C — CI integration of the installer tests

One job added to an existing workflow in each repository; no new workflow, no second CI architecture,
no AWS credentials.

| Repository | Workflow | Job | Scope |
|---|---|---|---|
| Orders | `.github/workflows/security.yml` | `installer-tests` ("Installer Unit Tests") | `compileall` + full `installer/tests` discovery (push + pull_request) |
| RIS | `.github/workflows/ci-cd.yml` ("Ground Zero CI") | `installer-plan-tests` | `compileall` + 4 installer plan/metadata suites |

Evidence on the exact remote heads:

| Repository | Head | Run | Result |
|---|---|---|---|
| Orders (PR #22) | `4f6388f` | `46575593233` | SUCCESS — 6/6 checks: CodeQL, CodeQL Analysis/python, Dependency Change Detection, Security Dependency Detector, Security Gate, **Installer Unit Tests** |
| RIS (PR #21) | `fb0ad63` | `46575293451` | SUCCESS — 2/2: `terraform-static`, **installer-plan-tests** |

Honest classification details:

- The Orders CI job reports **10 skipped** on a clean runner (2 pre-existing skips + 9
  Terraform-binary tests that skip themselves; 2 further Terraform-dependent tests in
  `test_installer.TestD8CICD` were given the same `skipUnless` guard because the runner has no
  Terraform binary). No test was weakened or removed; the local run with Terraform installed is
  775 OK / 2 skipped.
- First attempt (`b3eab3c`, run `46575288045`) **failed** with exactly those two tests; that failure
  is recorded, not hidden.
- RIS first attempt (`15a98b1`, run `46575259093`) failed on the dependency install step; fixed by
  installing only `pytest pytest-subtests boto3` (all declared in `requirements.txt`).
- The RIS gate deliberately covers only the four installer suites. The full RIS suite is **not**
  green and is not claimed to be.
- Orders skipped checks from the runner: none of the required security contexts.

Coverage mapping for the requested cases (offline):

| Case | Covered by |
|---|---|
| Plan creation and rediscovery | `test_plan_metadata_consolidation`, existing `test_installer` plan tests, `test_plan_manifest` |
| Plan/manifest integrity | `test_plan_manifest`, `test_remediation_phase1_phase2`, boundary tests |
| Deployment and state binding | `test_version_binding`, `test_state_baseline` paths via `_verify_state_baseline` tests, boundary lineage/serial tests |
| External plan exports | `test_plan_metadata_consolidation` (run membership rejects non-run paths) |
| Upgrade and destroy | `test_destroy_policy`, `test_remediation_phase1_phase2`, `test_installer` destroy tests |
| Legacy compatibility | `test_plan_manifest` legacy v1 cases, `test_remediation_phase1_phase2` |
| Parallel projects | existing installer/workspace tests plus run-base isolation tests |
| Faulty metadata / refresh evidence | `test_drift_safety` (`TestRefreshEvidence`), metadata mismatch tests |

## Group D — Documentation

- Contract updated: `docs/contracts/INSTALLER-PLAN-AND-METADATA-CONTRACT.md`
  - destroy manifest is fail-closed (G1 closed), ownership/drift gates present (G9 branch-closed),
    01E drift evidence (G10 closed), G2 clarified as binding-vs-advisory;
  - new §13 consolidation record (conflict surface, resolution rules, evidence, untouched gaps).
- `docs/INSTALLER_GUIDE.md` §8b and `docs/wiki/05-installer.md` aligned with the enforced behaviour.
- Published-release defects identified and corrected text prepared:
  `docs/reports/MO-RC4-SECURITY-PATCH-ERRATA-01.md` (E1–E5, exact locations, drop-in replacements,
  PDF consequence, publication options). No tag, asset, release body or PDF was modified.

## Remaining blockers

1. Consolidation branch is **not merged** to `rc4-security-patch`; release assets unchanged.
2. Destroy/ownership gates are not on `main`; release documentation for `e9e2926` must be corrected
   (errata prepared, publication is an owner action).
3. G3–G8 (metadata `git_commit` null, `manifest_version` default, `expected_run_id` unused, dead
   `plan_integrity.py`, `cleanup_old_runs` retention, sequence base) are documented and untouched.
4. RIS: no plan manifest, no execution boundary, two conflicting Orders pins, dead `artifacts.py`,
   artefact hash check warning-only.
5. Live lifecycle on the consolidated revision not executed (out of scope: no AWS operations).

## Not done

No AWS call, no remote Terraform plan, no apply/destroy, no state change, no artifact deletion, no
provider upgrade, no new PR, no main merge, no tag change, no release republication.
