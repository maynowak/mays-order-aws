# RC4 – Security Patch: Compatibility & Known Issues

Status: **DOCUMENTED / CORRECTED PRE-RELEASE PREPARED — PUBLICATION PENDING OWNER APPROVAL**

## 1. Compatibility matrix

| Component | Status for this release | Evidence label | Source |
|---|---|---|---|
| Mays-Orders core (API, status machine, worker) | Unchanged API contract since RC4; tests pass on the release source | CURRENT SOURCE (Lambda 456 OK) | §3 of [QA-VERIFICATION](QA-VERIFICATION.md) |
| Installer `0.1.0` | Published revision `e9e2926`: 691 tests OK, 2 skipped; 01A–01E not included. Current main `a377ba6`: **780 tests OK, 2 skipped**; hardening 01A–01E, consolidation and policy §14 integrated | CURRENT MAIN | [INSTALLER-OPERATIONS-GUIDE](INSTALLER-OPERATIONS-GUIDE.md) |
| Module Builder `0.1.0` | Release-source tests OK (129); presets `complete` and `orders-service` | CURRENT SOURCE | `module_builder/` |
| Terraform root | AWS provider `6.65.0` (unchanged) | CURRENT SOURCE (lockfile) | `terraform/.terraform.lock.hcl` |
| Terraform bootstrap | AWS provider `6.74.0` (offline validation only) | HISTORICAL offline; live **PENDING** | MO-GH-DEPENDABOT-UPGRADE-01 |
| Lambda artefacts | `lambda.zip` `90eb668d…`, `cognito_backup.zip` `0da16f87…` reproduced | CURRENT SOURCE | `lambda/build_zip.py` |
| Policy Gate | Rule file unchanged; output changed (details suppressed on FAIL) | CURRENT SOURCE (code) | `terraform/policy/validate-plan.py` |

## 2. RIS compatibility

**Status:** a synthetic RIS-DEV2 addition round trip is documented as complete on the
RIS side. The RIS technical acceptance covers **synthetic data only**. It is **not** a
privacy or product approval for real personal data.

| Item | Status | Label |
|---|---|---|
| RIS integration reference | Documentation pointer. RIS pins Mays-Orders source `db4f9e7…`. That pin is **not** this release revision and not `5bc154e`. | HISTORICAL ([RIS reference](../../reports/RIS-MAYS-ORDERS-INTEGRATION-REFERENCE-01.md)) |
| RIS write path analysis | RIS writes orders through its own path with an IAM-based `orders_reader` role that can create and update. The owner binding between RIS-created orders and the MO privacy model is **BLOCKED** pending a contract decision. | HISTORICAL ([MO-RC4-P02B-RIS-COMPATIBILITY](../../reports/MO-RC4-P02B-RIS-COMPATIBILITY.md)) |
| Parallel installation | RIS operates its own Mays-Orders installation under the same project name in the same AWS account. The collision scan reports matches as `WARNING` (ownership to be confirmed before plan or apply). | HISTORICAL (installer guide §9a, snapshot 2026-10-14) |
| Ownership of this repository | RIS resources are **not** managed by this repository. Do not mutate them from here. | policy |

**Consequence:** this release does not change the RIS contract. Any RIS-facing
ownership or privacy binding requires a separate decision and a RIS-side change.

## 3. Module Builder compatibility

- The generated stacks are validated by the release test suite (129 tests OK, CURRENT SOURCE).
- The Module Builder is independent of the RIS installation. Its generated projects must
  be planned and checked on their own state.
- IAM portability for a foreign-account consumer was documented in
  `MAYS-ORDERS-MODULE-IAM-PORTABILITY-FIX-02` (HISTORICAL). That report does not
  establish a live cross-account test for this release.
- Generated artefacts must be rebuilt from the source before planning. The staleness gate
  (`build_zip.py`, hash comparison) is part of the operations procedure.

## 4. Privacy E2E prerequisites

Privacy functions (inspect, export, erase, anonymise) exist in code. They are **not**
productively enabled.

| Prerequisite | Status |
|---|---|
| Unit tests for privacy paths | pass in the release suite (CURRENT SOURCE, part of 456 Lambda tests) |
| Tenant isolation / negative authentication (P-04) | VERIFIED on a test table (HISTORICAL) |
| `PRIVACY_INTERNAL_SECRET` provisioned for the live invoke path | **BLOCKED** — not in the Lambda module; secret provisioning needs separate approval |
| Live inspect / export / erase (P-01 to P-03) | **BLOCKED** (HISTORICAL, final acceptance report) |
| Live E2E harness gates | `MO_PRIVACY_LIVE=1`, `MO_E2E_LIVE_CLEANUP=1`, `PRIVACY_E2E_INVOKER_APPROVED=1`, plus account, table, handler, code SHA256, project, consumer and queue identifiers. Without them the harness reports BLOCKED. |
| Secret and KMS production activation | **BLOCKED** (`docs/PROJECT_STATUS.md`) |
| Retention policy P00-G | **BLOCKED** |

## 5. Known issues

| # | Issue | Impact | Workaround / rule | Status |
|---|---|---|---|---|
| K1 | **Drift classifier (published revision):** absent `resource_drift` in a Terraform 1.16.1 plan was classified `DRIFT_UNKNOWN`. | Blocked plan/destroy generation even for clean plans (QA-02K/M). | Fixed source required. | **FIXED in current main** (01E integrated); historical in published `e9e2926`. |
| K2 | **Output evaluation on partial state (published revision):** six `Invalid index` errors in refresh-only plans (lambda/monitoring outputs). | Refresh-only and plan on partial state failed or produced incomplete output. | Count-guarded outputs (`try(…, null)`, 9 outputs). | **FIXED in current main** (01D integrated); historical in published `e9e2926`. |
| K3 | **Edge case of the drift fix:** the fix accepts absent `resource_drift` only with refresh evidence for a complete, non-errored plan. Invalid field content stays fail-closed (checked in QA-02N). | None known. | — | Tests on PR #20 cover missing, disabled and faulty evidence. |
| K4 | **Benign update classification:** QA-02L classified 12 planned updates on the stack. 10 are tag normalisation (`tags_all`). 2 are policy `after_unknown` changes. The plan JSON alone does not prove the policy outcome. | Boundary between benign and non-benign updates is not fully provable from plan JSON. | Review manually. No update was authorised. | Open, documented in QA-02L. |
| K5 | **Policy Gate output:** details are suppressed on FAIL. | Operators cannot read the violation text from the console. | Review `plan` JSON against `resource-policy.json`. | Known behaviour in this release. |
| K6 | **Parallel installation** under the same project name (RIS). | Collision warnings; ownership ambiguity. | Confirm ownership before any plan or apply. | Open by design. |
| K7 | **Stack partially applied in QA-02** (40 of 58 managed before recovery). | Recovery history is complex. | See QA-VERIFICATION §6–7. | Closed by controlled destroy (QA-02O). |
| K8 | **DLQ message in QA-01:** one test-owned message was present before the destroy and removed by queue deletion. | The origin of the message is not analysed in the recorded evidence. | No purge or manual deletion was performed. | Open (no root-cause analysis recorded). |
| K9 | **Residual-audit limits:** name-based and partly paginated search. | Billable resources outside the search could remain undetected. | Use a tag-based inventory before any cost claim. | Open. |
| K10 | **Root Dependabot `terraform /terraform`:** no successful post-fix run observed. | Supply-chain evidence incomplete for the root directory. | Observe the next scheduled run; do not claim PASS. | PENDING |
| K11 | **Dependency advisory #349:** `UPDATE_AVAILABLE` for the Terraform provider. | Advisory only. | No upgrade without separate authorisation. | Open. |
| K12 | **61 CodeQL NOTE findings** on `main`. | Quality, non-blocking. | Case-by-case; no suppression. | Open. |
| K13 | **Bootstrap provider 6.74.0:** live compatibility not verified. | Unknown behaviour in a live bootstrap run. | Live plan only with separate authorisation. | PENDING |
| K14 | **Feature `orderDescription` (F012)** is in `main` but not deployed. | Not part of any tested deployment. | Treat as undeployed. | Open. |
| K15 | **Historic auto-apply workflow (F-05)** was recorded on 2 Nov 2026. | None in the current workflows (checked). | Keep the apply-free workflow set. | Closed by evidence (§2 of QA-VERIFICATION). |
| K16 | **Ephemeral QA policy** (contract §14/§14.1): QA stacks are short-lived; `ris-dev` stays persistent/protected; `ris-dev2` and temporary QA installs are torn down after the test window. | Unused QA stacks would incur cost and drift. | Follow §14 sequence: deploy → verify → E2E → destroy plan → owner approval → destroy → residual audit. | Policy **integrated**; no automation by design. |
| K17 | **RIS reference pin** in the RIS repository still points to contract revision `b6ecd5b`, which does **not** include §14.1 (RIS target state). | RIS docs lag the Orders contract by one revision. | Refresh the RIS pin in a separate RIS-scoped task; do not edit RIS from this repository. | PENDING |

## 6. Production approval status

| Item | Status |
|---|---|
| Production deployment | **Not performed** |
| Production approval | **PENDING** — no approval has been given |
| Privacy functions in production | **BLOCKED** |
| Secret and KMS activation | **BLOCKED** |
| Retention policy P00-G | **BLOCKED** |
| Pre-release (this package) | Published pre-release `rc4-security-patch` (historical) and **corrected pre-release prepared** for `rc4-security-patch.1`; neither is a production statement. |

Production approval needs a separate decision that covers at least: K1 and K2 resolution
(or an explicit accepted-risk decision), the privacy prerequisites in §4, the RIS
ownership contract, and a fresh complete installer lifecycle on the approved revision.
