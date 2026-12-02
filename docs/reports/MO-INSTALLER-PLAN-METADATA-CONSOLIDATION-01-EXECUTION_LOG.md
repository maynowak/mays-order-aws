# MO-INSTALLER-PLAN-METADATA-CONSOLIDATION-01 — EXECUTION LOG (Mays Orders AWS side)

**Date:** 2026-11-30 · **Branch:** `feature/mo-installer-plan-metadata-consolidation-01` · **Base:** `origin/main` `e9e2926`
**Mode:** EXISTING_CONTRACT_CONSOLIDATION. No Terraform redesign, no provider upgrade, no backend migration, no AWS operation, no remote plan, no apply, no destroy, no state manipulation, no artefact deletion, no main merge, no tag change.

## Phase A — historical reconciliation (verified)

Read: MAYS-INSTALLER-METADATA-PARALLEL-CONSISTENCY-01, MAYS-INSTALLER-METADATA-Vergleich-Orders-RIS, MAYS-ORDERS-PLAN-METADATA-LIFECYCLE-CONSOLIDATION-01, MAYS-ORDERS-INSTALLER-METADATA-LIFECYCLE-FIX-01, MO-RC4-PLAN-METADATA-PARSER-FIX-05, INSTALLER-H1-FINAL, INSTALLER-H2-DEPLOYMENT-IDENTITY, docs/INSTALLER-LIFECYCLE.md (P0A/P0B/P0C/P1), BACKUP-08.3 remote-state lifecycle, RC4 cleanup contract, MO-INSTALLER-LIFECYCLE-REMEDIATION-01 (01A–01E on PR #20).

Contradictions found between documents and code (all recorded in the contract §9):

| # | Finding | Evidence |
|---|---|---|
| 1 | H2 states version/phase mismatch blocks; code only warns | `cli/main.py` mismatch branches (`WARNING ... Don't block`) |
| 2 | H1 and LIFECYCLE show `--out deploy.tfplan`; code requires identity filenames | `plan_contract.py` identity check; `run/manager.py` identity names |
| 3 | PARALLEL-01 rates PlanDiscovery yellow/blocked; CONSOLIDATION-01 rates it green | two reports, same items |
| 4 | Missing `manifest_version` defaults to 2 | `plan_manifest.py` `from_dict` |
| 5 | Destroy manifest-bound ownership and drift gates are on PR #20 only, not on `main` | `origin/main` `_cmd_destroy` vs PR #20 `cli/main.py` (`Destroy blocked: manifest missing`) |

Important consequence: the published `rc4-security-patch` release documentation describes gates from PR #20 as present on the release revision. This is corrected in the contract §10. No republication was performed.

## Phase B — directory contract

Defined in `docs/contracts/INSTALLER-PLAN-AND-METADATA-CONTRACT.md` §1–3. Authoritative artefact: `<run-base>/<run-id>/plans/<identity>.tfplan` plus adjacent manifest. Temporary Terraform directory: not an authority. External `--out`: not an execution authority.

## Phase C — metadata source of truth

Matrix in contract §4 (identity, backend, state, plan, manifest, drift, readiness, approval, ownership kept separate). Reused existing objects: `InstallationContext`, `DeploymentId`, `AWSExecutionContext`, `BackendContract`, `PlanMetadata`, `PlanSequenceManager`, `PlanDiscovery`, `PlanManifest`, `StateBaseline`, `SourceIdentity`. No `BackendConfig` class exists in Orders (the RIS term is not used here).

## Phase D — routine consolidation (minimal, existing routines only)

| Change | File | Reason |
|---|---|---|
| Run membership fail-closed; str/`is_relative_to` fail-open removed | `installer/terraform/runner.py` `verify_plan_integrity` | a plan outside run membership passed when the check raised |
| Unreadable plan fails closed | `installer/terraform/runner.py` `verify_plan_context_match` | previously returned True |
| Apply/destroy the verified path; no Terraform-dir copy | `installer/cli/main.py` deploy and destroy | verified copy and applied original could differ |
| Duplicate plan copy removed | `installer/cli/main.py` plan flow | second artefact identity in a timestamp run dir |
| `--run-dir` honoured | `installer/cli/main.py`, `installer/run/manager.py` `create_run_dir` | previously hard-coded |

Not changed (existing contract, decision pending): destroy legacy manifest allowance (test `test_destroy_verifies_destroy_operation_only` asserts it); version/phase mismatch warnings; `cleanup_old_runs` retention; sequence base; `manifest_version` default.

## Phase E — regression and compatibility (executed locally)

| Check | Result |
|---|---|
| New regression file `installer/tests/test_plan_metadata_consolidation.py` on the change | 14 tests OK |
| Same file against the unchanged `origin/main` code (stash of source only) | 12 of 14 fail (expected; shows regression value) |
| Full installer suite | 705 tests OK, 2 skipped (691 baseline + 14 new) |
| `python3 -m compileall -q installer` | OK |
| `git diff --check` | OK |
| Secret pattern scan on staged change | 0 hits |

Not executed: live AWS regression (out of scope); Terraform plan/apply; CI on the exact remote head (see §Publication below).

Coverage notes: normal and parallel run directories, hyphenated project/environment names and foreign plan rejection are covered at the level of run membership and filename-independent checks. Hyphen-ambiguous filename parsing is covered by the existing `MO-RC4-PLAN-METADATA-PARSER-FIX-05` tests and was not re-run as a new case.

## Phase F — documentation

- Created: `docs/contracts/INSTALLER-PLAN-AND-METADATA-CONTRACT.md` (authoritative contract).
- Updated: `AGENTS.md` (topic SoT pointer), `docs/INSTALLER_GUIDE.md` (section 8b pointer and rules).
- RIS pins this contract by reference (see RIS branch `feature/ris-installer-plan-metadata-consolidation-01`).

## Gaps that remain (owner decisions)

G1 destroy legacy manifest; G2 version/phase blocking; G3 `git_commit` null; G4 `manifest_version` default; G5 `expected_run_id` unused; G6 dead `plan_integrity.py`; G7 `keep_last` ignored; G8 sequence base; G9 PR #20 destroy gates not on main; G10 drift classifier fix on PR #20. Release correction for `rc4-security-patch` documentation (§10) awaits owner decision.

## Resume point

CI on the exact pushed head via draft PR; then decide G1–G2 and the release correction.
