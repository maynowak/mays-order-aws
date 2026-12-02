# RC4 – Security Patch: QA & Verification

Status: **DOCUMENTED / CORRECTED PRE-RELEASE PREPARED — PUBLICATION PENDING OWNER APPROVAL**

> **Important classification.** QA-02 is **not** a successful complete fresh-install
> lifecycle. QA-02 never reached the planned 58-resource deployment. It was recovered
> with several exceptional, separately approved steps and ended with a controlled
> destroy of the 41 managed resources that existed at that time. The QA-02 result is
> recorded as **recovery test completed / cleanup verified**. The complete fresh-install
> lifecycle of the original RC4 is documented in §2 (historical, `v0.6.0-rc.1`).

## 1. Verification classes

| Class | Meaning | Used for |
|---|---|---|
| **HISTORICAL** | Run and recorded in an earlier report or branch; not re-executed here | RC4 lifecycle, CodeQL and Dependabot runs, QA-01, QA-02 A–O |
| **CURRENT SOURCE** | Re-executed on the release source `e9e2926` during the original package task | unit test suites, Lambda artefact hashes, main CI run inspection (historical revision) |
| **CURRENT MAIN** | Re-executed on current `main` `a377ba6` for the corrected pre-release | QA-03A–03D lifecycle, 780 installer tests, main CI |
| **PENDING** | Not yet verified, or waiting for a human decision or an external run | PR #20 merge, root Dependabot run, live privacy E2E, production |

## 2. Historical RC4 lifecycle (`v0.6.0-rc.1`) — HISTORICAL

Sources: [MO-RC4-AWS-LIFECYCLE-FINAL-01](../../reports/MO-RC4-AWS-LIFECYCLE-FINAL-01.md),
[MO-RC4-DEV-INSTALL-LIFECYCLE-TEST-01 log](../../reports/MO-RC4-DEV-INSTALL-LIFECYCLE-TEST-01-EXECUTION_LOG.md),
[RELEASE-v0.6.0-rc.1](../RELEASE-v0.6.0-rc.1.md).

| Step | Result |
|---|---|
| Validate | 12 PASS, 1 WARN, 0 FAIL (final lifecycle report) |
| Deploy plan | 58 add, 0 change, 0 destroy; Policy Gate PASS |
| Deploy | applied in the development account; post-apply identity and state verified |
| Live E2E | Lifecycle final report: 4 / 4 PASS. Install lifecycle log: 9 / 9 steps PASS. **The two reports use different E2E scopes; both are recorded, neither is merged into a new number.** |
| Destroy plan | 58 delete; Policy Gate PASS |
| Destroy | 58 removed; Terraform state 0 resources |

**Historical finding F-05** (recorded in the install lifecycle log, 2026-11-02): a
workflow on push to `main` ran `terraform apply -auto-approve` without approval, marked
as a blocker for main integration. **CURRENT SOURCE:** no `apply`, `auto-approve` or
tag/release trigger exists in `.github/workflows/` on `e9e2926`. The removal commit is
not restated here.

## 3. Release revision verification (`e9e2926`) — HISTORICAL REVISION (published tag)

Environment: local Linux, Python 3.12, isolated git worktree of `origin/main`.
No AWS calls.

| Suite | Command (from repository root unless noted) | Result |
|---|---|---|
| Installer | `python3 -m unittest discover -s installer/tests -p 'test_*.py'` | **691 tests, OK, 2 skipped** |
| Lambda | `cd lambda && PYTHONPATH=src python3 -m unittest discover -s tests` (after `compileall`) | **456 tests, OK** |
| Module Builder | `python3 -m unittest discover -s module_builder/tests` | **129 tests, OK** |
| Security | `python3 -m unittest discover -s tests/security` | **74 tests, OK** |
| Seed tools | `cd scripts && python3 -m unittest discover -s tests` | **28 tests, OK** |
| Lambda artefact | `cd lambda && python3 build_zip.py` | `lambda.zip` `90eb668d…946b77` (matches documented hash) |
| Cognito backup artefact | same build | `cognito_backup.zip` `0da16f87…d8cde1` (matches) |
| Main CI | run `46274504201` on `e9e2926` | **success**: CodeQL Analysis (python), Dependency Change Detection, Security Gate |

The release source was not modified by these runs. The worktree used for them is
removed after the release.

## 4. Installer remediation 01A–01E — integrated into current main (historical: PR #20)

Source branch `feature/mo-installer-lifecycle-remediation-01`; PR #20 was integrated through PR #22 and is part of current `main` `a377ba6`. It was **not** part of the published `e9e2926` revision.
Report: [MO-INSTALLER-LIFECYCLE-REMEDIATION-01-EXECUTION](../../reports/MO-INSTALLER-LIFECYCLE-REMEDIATION-01-EXECUTION.md) on the branch.

| Step | Content (as recorded in the branch report) | Status |
|---|---|---|
| 01A | Baseline and root-cause reconciliation; implemented corrections for lifecycle binding | HISTORICAL, on PR #20 |
| 01B | Targeted mandatory safety completion (local batch) | HISTORICAL, on PR #20 |
| 01C | Targeted final ownership gate (prior-state-derived inventory, fail-closed identity, protected checks) | HISTORICAL, on PR #20 |
| 01D | Partial-state output hardening (count-guarded `try(…, null)` on 9 outputs) | HISTORICAL, on PR #20; used by QA-02J |
| 01E | Drift classifier: absent `resource_drift` may be `NO_DRIFT` only with refresh evidence bound to a complete, non-errored plan; otherwise `DRIFT_UNKNOWN` (fail-closed) | Integrated in current main; covered by the 780-test suite and QA-03 |
| PR #20 CI | head `6be8b46229721e60046e3f02997fd179fabf117c` | HISTORICAL: 5/5 checks success; merged via PR #22 (`f4d16ff`) |

**Status:** the decision was taken; 01A–01E are integrated in current `main` `a377ba6` and
superseded the earlier "not merged" state for the corrected pre-release. The published
`e9e2926` revision does not contain them (historical statement).

## 4a. Current main `a377ba6` — standard lifecycle QA-03A–03D — CURRENT MAIN

Isolated workspace `mays-orders-qa-consolidated-01` (`Development`), account `240571105849`,
region `eu-central-1`, no reuse of earlier QA workspaces.

| Phase | Result | Evidence |
|---|---|---|
| Preflight + validate | 13/13 checks PASS; fresh state key | QA-03A report |
| Remote plan | 58 add / 0 change / 0 destroy / 0 replace; Policy Gate PASS; manifest v2 | plan `90e546e3…` |
| Deploy | 58/58 added, exit 0, all gates PASS; no retry | run `20261202-100555` |
| Post-deploy verification | 58 managed, 23/23 REVIEW resources, 401 smoke, tags/outputs verified | QA-03B report |
| Functional E2E | 4/4 PASS (12.8 s), synthetic user, subject-bound cleanup | QA-03C report |
| Destroy plan | 58 delete / 0 other; inventory from prior state; ownership/scope 0 errors; safety + policy PASS | plan `e756f43d…` |
| Destroy | 58/58 removed, exit 0, post-destroy state empty | run `20261202-103406` |
| Residual audit | state 0 managed, serial 8, lineage unchanged; 0 resources in 16 audited services; shared backend/production/RIS states unchanged | QA-03D report |
| Installer suite on integrated main | **780 OK, 2 skipped** (incl. policy guard) | integration report |

Reports: `docs/reports/MO-AWS-STANDARD-LIFECYCLE-QA-03A/03B/03C-EXECUTION.md` and
`MO-AWS-STANDARD-LIFECYCLE-QA-03-FINAL-REPORT.md`. Audit limits: name/prefix inventory, no cost
API, no CloudTrail forensics, single region, empty QA state object retained.

## 5. QA-01 — historical partial lifecycle — HISTORICAL

Source: `docs/reports/MO-AWS-FULL-LIFECYCLE-QA-01-EXECUTION.md` on branch
`test/mo-aws-full-lifecycle-qa-01` @ `f4b905eeb390b70dbb0c5bb57892c44928c421cf` (**not merged**).

| Item | Recorded result |
|---|---|
| Deploy plan | 64 changes: **58 create**, 0 update, 0 delete, 6 read (data sources); Policy Gate PASS |
| Installer deploy | **Blocked three times** (safety gate; missing manifest next to the plan; commit binding mismatch) and once by a workspace-initialisation error in a temporary directory |
| Apply | **Deviation:** applied with direct `terraform apply` of the exact approved plan (SHA-256 `f923c522…`), same workspace, backend and identity. The report explicitly states that this is not an installer-driven success. |
| Live E2E | 4 async-order tests PASS (report) |
| Destroy | Installer `destroy --plan` with `ALLOW_AWS_OPERATIONS=true DRY_RUN=false`; Safety Analysis PASS; one explicitly approved, test-owned DLQ message removed by queue deletion |
| Post-destroy | state serial 9, lineage `dac41cff-…`, 0 resources; QA-01 state prefix retained |
| Final classification | **PARTIAL LIFECYCLE QA — CLEANUP VERIFIED** |

**Lesson recorded for operations:** the installer blocks were correct. The direct
apply was a documented exception and is **not** a procedure. Do not repeat it.

**QA-01 cleanup remains a historical statement.** The QA-01 state prefix
`env:/mo-aws-full-lifecycle-qa-01/` was still present and unchanged on 30 November 2026
(LastModified `2026-11-29T16:43:17Z`), as checked during QA-02O.

## 6. QA-02 A–O — recovery test (HISTORICAL, branch `test/mo-aws-full-lifecycle-qa-02`)

Authoritative report: `docs/reports/MO-AWS-FULL-LIFECYCLE-QA-02-EXECUTION.md` on the QA branch.

| Phase | Purpose | Outcome |
|---|---|---|
| A / B | Preflight, remote plan | plan generated; apply authorised |
| C | Controlled installer apply | **interrupted** by an external tool timeout; no retry; partial stack |
| D | Recovery preflight (read-only) | stop; orphaned lock and untracked lifecycle configuration identified |
| E | Controlled lock removal (once) and recovery plan | `terraform force-unlock -force` succeeded once; recovery plan **BLOCKED** (no manifest, protected drift) |
| F | Read-only drift reconciliation (19 findings) | recovery options analysed; no action |
| G | Single-resource import (once) | import succeeded: 40 → 41 managed; fresh plan still **BLOCKED** |
| H | Refresh-only saved plan | plan written but terraform exit 1 (`Invalid index` in 6 output expressions); **not applyable** |
| I | Root-cause analysis of the six output errors | cause confirmed; options recorded; no action |
| J | Source re-acceptance (01D) and one refresh-only plan | plan `applyable=true`, 0 resource changes |
| K | Exact refresh-only plan applied once | state-only; serial 7 → 8; lineage unchanged; 41 managed; fresh installer plan **BLOCKED** by `UPGRADE_DRIFT_UNVERIFIED` |
| L | Read-only blocker analysis | root cause: classifier treats absent `resource_drift` as missing evidence; 12 planned updates classified; no update authorised |
| M | Destroy plan (first attempt) | installer **BLOCKED** (`UPGRADE_DRIFT_UNVERIFIED`); no manifest; no destroy |
| N | Destroy re-acceptance | 01E merged into the QA branch; `plan-destroy --remote` exit 0; plan **41 delete / 0 add / 0 update / 0 replace**; manifest created; readiness `BLOCKED` with protected-delete classification `CRITICAL` (expected for a destroy) |
| O | Controlled destroy and final verify | `destroy --plan … --yes` exit 0; installer reports state empty (**0 resources**); residual audit clean (see §8) |

### 6.1 What QA-02 demonstrates

- The installer blocks gave correct stop points at each recovery step.
- Partial state, a stale lock and an untracked resource were recovered without a state push or manual state edit.
- The drift classifier defect was reproduced, root-caused and corrected on PR #20 (01E).
- The final destroy was manifest-bound, Policy-Gate-checked and removed exactly the 41 managed resources in state.

### 6.2 What QA-02 does not demonstrate

- A complete fresh installation of the 58-resource stack. At destroy time 41 managed
  resources existed; 17 planned creates were never applied.
- A successful installer-only lifecycle without exceptional steps.
- Operation of the release revision (`e9e2926`) with the 01E fix. The fix is on PR #20 only.
- Live privacy E2E. It was not executed (see §9).

## 7. Partial-state recovery, controlled import and refresh-only reconciliation

Summary of the exceptional procedures, all HISTORICAL (QA-02E, G, H, K):

| Procedure | Command | Constraint held |
|---|---|---|
| Lock removal | `terraform force-unlock -force <LOCK_ID>` once | ownership proof first; no lock-table deletion |
| Import | `terraform import '<one address>' '<one id>'` once | one address only; no `state push` |
| Refresh-only | `terraform plan -refresh-only -out=…`, then `terraform apply <exact saved plan>` once | state-only; exact saved file |

These are exceptions for a single test workspace. They are **not** a general recovery
procedure. See [INSTALLER-OPERATIONS-GUIDE.md](INSTALLER-OPERATIONS-GUIDE.md) Part B.

## 8. Successful destroy of the 41 managed QA-02 resources — HISTORICAL (QA-02N/O)

| Item | Value |
|---|---|
| Account / region / workspace | `240571105849` / `eu-central-1` / `mo-aws-full-lifecycle-qa-02` |
| State before | serial 8, lineage `1e25b69a-d3bf-db10-e218-9fdc78f865a8`, 41 managed |
| Destroy plan | 41 delete / 0 add / 0 update / 0 replace; SHA-256 `6527390e53d19d44347e08597e3dc11c2bdaa6e105d7e365cc8514337631f50b` |
| Manifest | SHA-256 `ee4722dd3182ec8286d4099c19ef3d4137ac7dfa9fd043f88493a4bcc0c1745a` |
| Policy Gate | **PASS** (exit 0) |
| Safety analysis | PASS |
| Destroy | `destroy --plan … --yes`, exit 0, one run, no retry |
| State after | serial 11, same lineage, **0 resources**; state object history retained (11 object versions under the QA-02 key) |
| Lock | none, regular release |

## 9. State and backend preservation

Checked read-only during QA-02O:

- The QA-02 state key was not deleted. Its history remains.
- Other state objects unchanged in last-modified time: `mo-aws-full-lifecycle-qa-01`
  (`2026-11-29T16:43:17Z`), `mays-orders-rc4` (`2026-11-14T21:27:12Z`), `mays-orders-rc4-test`
  (`2026-11-11T17:52:56Z`).
- Lock table contains only the four `-md5` digest records; no active lock.
- No shared backend resource was deleted or modified in QA-02O.

## 10. Residual audit and its limit

| Check | Result |
|---|---|
| Terraform state | empty (0 resources) |
| Lock | released |
| QA-02-named resources in Lambda, DynamoDB, SQS, Cognito, API Gateway, S3, CloudWatch logs, SNS, alarms, IAM, CloudTrail | no match |

**Limit:** the residual search is name- and pattern-based and paginated only where the
CLI returned a single page (Cognito used `max-results 60`). Billable resources without the
project name or outside these services are not excluded by this search. The empty state
is the authoritative result. A separate inventory with tag-based search is recommended
before any cost-sensitive claim.

## 11. RIS, production and other systems

- No RIS, production or QA-01 resource was mutated in QA-02 or in this documentation task.
- RIS runs its own installation under the same project name in the same account (collision
  scan `WARNING`, documented in the operations guide). It is not owned by this repository.

## 12. Verification gaps (explicit)

| Gap | Status |
|---|---|
| Fresh complete installer lifecycle on the released revision `e9e2926` | **PENDING** (not performed; the corrected main revision is covered by QA-03A–03D) |
| Live privacy E2E (P-01 to P-03) | **BLOCKED** (secret provisioning not approved) |
| Live bootstrap provider 6.74.0 compatibility | **PENDING** |
| Root Dependabot `terraform /terraform` post-fix run | **PENDING** |
| PR #20 integration | **DONE** — merged through PR #22 into `main` `f4d16ff`; released? **PENDING** (corrected pre-release) |
| Production readiness | **PENDING** (separate approval; not granted) |
| RIS contract alignment for policy §14.1 | **PENDING** — RIS reference pin still `b6ecd5b` (separate RIS task) |
