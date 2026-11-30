# Installer Plan, Run and Metadata Contract

**Status:** AUTHORITATIVE for Mays Orders AWS (`mays-order-aws`).
**Mirrored by reference:** Mays Recruiting Intelligence System (RIS) — `docs/installer/PLAN-AND-METADATA-CONTRACT-REF.md` pins this file by commit.
**Scope:** local directory layout, saved-plan artefact identity, manifest and metadata sources, plan lifecycle, compatibility rules.
**Out of scope:** Terraform design, remote backend paths, provider versions, AWS operations.
**Evidence date:** 30 November 2026 (code on `origin/main` `e9e2926`; see §9 for the remaining gaps).

Labels: **ENFORCED** = checked by code and tests · **DOCUMENTED** = written contract, not fully enforced · **GAP** = known difference, see §9.

---

## 1. Directory layout (local, logical)

Orders product root: `.mays-installer/runs/` (`--run-dir` default). RIS product root: `.ris-installer/runs/` (see §8). Only the product root differs. The run structure below is the common logical contract.

```text
<run-base>/                       # default .mays-installer/runs (--run-dir)
  <run-id>/                       # run identity: YYYYMMDD-HHMMSS (timestamp)
    context.json                  # run context (ENFORCED: written by plan)
    plans/                        # AUTHORITATIVE saved plans
      <identity>.tfplan           # saved plan (identity filename)
      <identity>.tfplan.manifest.json   # adjacent manifest (remote plans)
      <identity>.tfplan.meta.json       # plan metadata (written; read only for display, see GAP)
      <identity>.tfplan.context.json    # deployment context (written; see GAP)
    logs/                         # run logs (DOCUMENTED; not yet populated by Orders)
    artifacts/                    # sanitized analysis outputs (DOCUMENTED)
```

Temporary working directories (not authoritative, may be recreated):

| Location | Role | Authority |
|---|---|---|
| `<terraform-dir>/` (e.g. `terraform/`) | Terraform execution directory. `plan` writes the raw `-out` file here before it is saved into `plans/`. | **none** — never an execution source for deploy or destroy (ENFORCED) |
| `<run-base>/<run-id>/plans/` | saved plan + manifest | **authoritative** (ENFORCED) |
| external `--out` path | explicit output of `plan` | **not** an execution authority (see §3.3) |

### 1.1 Rules

1. One plan has **one** authoritative artefact: `<run-base>/<run-id>/plans/<identity>.tfplan` plus its adjacent manifest. (ENFORCED since 01/Consolidation: the timestamp-directory duplicate copy was removed.)
2. Executing commands (`deploy`, `destroy`) act **only** on a run-membership plan. A plan outside `<run-base>/*/plans/` is rejected fail-closed. (ENFORCED: `TerraformRunner.verify_plan_integrity`.)
3. Deploy and destroy apply the **same path** they verified. No copy into the Terraform directory is made. (ENFORCED.)
4. Historical plans and manifests are never moved, overwritten or deleted by the installer as part of this contract. Retention is a separate decision (§6).

## 2. Run identity and sequence

| Item | Rule | Status |
|---|---|---|
| Run ID | `YYYYMMDD-HHMMSS` generated per invocation (`context.run_id`) | ENFORCED |
| Run directory | `<run-base>/<run-id>`; `--run-dir` selects `<run-base>` | ENFORCED (fixed in this consolidation; previously ignored) |
| Plan sequence `-NNN` | in `PlanMetadata` filename; computed by `PlanSequenceManager.get_next_sequence` | DOCUMENTED; GAP (scans relative `.mays-installer/runs` of the working directory) |
| Discovery | `PlanDiscovery.find_plans` sorts by sequence; auto-detect uses run directories | DOCUMENTED; GAP (ties resolved by directory order if duplicates exist — duplicates removed in §1.1) |

## 3. Saved-plan selection and `--out` semantics

### 3.1 Commands

| Command | Input | Resolution | Authority check |
|---|---|---|---|
| `plan` (offline) | `--out` optional | canonical name in terraform dir | none (offline dry run) |
| `plan --remote` | `--out <dir or identity .tfplan>` required | `resolve_plan_output` (`installer/core/plan_contract.py`) | manifest written beside the saved run copy |
| `deploy` | `--plan <path>` or auto-detect latest in run base | path must be run-membership | manifest required; identity, version binding, state baseline, drift, policy |
| `destroy` | `--plan <path>` or auto-detect latest | path must be run-membership | manifest **optional with warning** (legacy allowed — GAP, §9) |
| `plan-destroy` | as `plan --destroy` | as `plan` | as `plan` |

### 3.2 `--run-dir`, `--out`, `--terraform-dir`

- `--run-dir` = **base** of run directories (not a run). Default `.mays-installer/runs`.
- `--terraform-dir` = Terraform working directory; relative `--out` resolves against it.
- `--out` = output of a **plan**; for `--remote` it names the canonical identity file or a directory that receives it. It is a copy target, not a second authority: the run-dir copy is the authority.

### 3.3 External copies

An external copy (e.g. a plan written to `/tmp/...` with `--out`) is **not** an execution authority:

- `deploy --plan <external>` is rejected (run membership fail-closed).
- Operators must use the run-dir copy printed by `plan`.

## 4. Metadata source-of-truth matrix

Identity, resource metadata and approval metadata are kept logically separate.

| Concern | Field | Authoritative source | Producer (code) | Enforced by | Notes |
|---|---|---|---|---|---|
| **Identity** | repository / product | repository remote | — | DOCUMENTED | product named in this contract only |
| **Identity** | git revision | `git rev-parse HEAD` (`SourceIdentity`) | `core/source_identity.py` | manifest `git_commit`, version binding | `PlanMetadata.git_commit` always `null` — GAP |
| **Identity** | deployment source fingerprint | `compute_deployment_source_fingerprint` (PR #20 module; not on `main`) | `core/source_identity.py` (branch) | manifest `deployment_source_fingerprint` | on `main` the function is absent — GAP |
| **Identity** | deployment version / phase / status | CLI / env (`DeploymentVersion`, `DevelopmentState`) | `cli/main.py` context | version binding, filename | version/phase mismatch **warns** on deploy and destroy; documented H2 says blocking — GAP |
| **Identity** | AWS account, region, STS ARN | STS (`AWSExecutionContext`) | `core/aws_context.py` | `validate_aws_context`, manifest `deployment_id` | live, read-only |
| **Identity** | project, environment | CLI (`--project-name`, `--environment`) | `core/context.py` | manifest `deployment_id`, filename | required explicitly for `--remote` |
| **Identity** | `DeploymentId` = `account:project:environment` | derived | `core/deployment_identity.py` | filename match, manifest | version excluded by design |
| **Backend** | bucket, key, region, type, workspace_key_prefix | `terraform/backend.tf` | `core/plan_contract.py` (`BackendContract`) | manifest `backend` | the Orders backend object is `BackendContract`; no `BackendConfig` class exists in Orders |
| **Backend** | workspace | `project_name` | `core/context.py` | manifest `workspace` | must not be `default` for remote |
| **Backend** | remote state key | `BackendContract.state_key(workspace)` | `core/plan_contract.py` | manifest `state_key`, cleanup contract | `env:/<workspace>/terraform.tfstate` |
| **State** | serial, lineage, fingerprint | `terraform state pull` (live) | `core/state_baseline.py` (`StateBaseline`) | `compare_state_baseline` before apply; manifest `state_baseline` | baseline is captured at plan time; compared before apply |
| **Plan** | operation | CLI (`--destroy`) | `core/deployment_identity.py` (`PlanOperation`) | filename, manifest `operation` | |
| **Plan** | sequence | local run scan | `PlanSequenceManager` | filename only | **not** in manifest (GAP) |
| **Plan** | artefact SHA-256 | file bytes | `core/plan_manifest.py` (`sha256_file`) | manifest `plan_sha256` verify | authoritative binding of bytes |
| **Plan** | run ID | `context.run_id` | `core/context.py` | run directory name | `expected_run_id` parameter exists but is not enforced — GAP |
| **Manifest** | schema version | `MANIFEST_VERSION = 2` | `core/plan_manifest.py` | `verify` | missing `manifest_version` defaults to 2 — GAP |
| **Manifest** | key style | snake_case top-level; camelCase only for read-compatibility aliases | `plan_manifest.py` (`to_dict`, `from_dict`) | `from_dict` | nested `StateBaseline` / backup payloads are camelCase |
| **Drift** | drift status | `resource_drift` in plan JSON (refresh) | `core/drift.py` | manifest `drift_status`, deploy/destroy gate | PR #20 (01E): absent field is `NO_DRIFT` only with bound refresh evidence; otherwise `DRIFT_UNKNOWN` (fail-closed) |
| **Readiness** | readiness, compatibility | `core/upgrade_readiness.py` | upgrade report | `--upgrade` only, never applies | |
| **Approval** | human approval | explicit operator decision; `--yes` only skips the prompt | CLI | none in code beyond prompt | approval is not stored as a machine record |
| **Ownership** | protected resources, ownership | plan JSON + prior state | `core/cleanup_contract.py` / `drift.py` | destroy safety evaluation | the manifest-bound ownership gate is on PR #20 (01C), not on `main` — GAP |

## 5. Plan lifecycle

```text
          ┌──────────────────────── plan --remote ───────────────────────┐
          │ validate identity, backend, state baseline, version, drift   │
          │ terraform plan -out  → <terraform-dir>/<identity>.tfplan      │
          │ save copy → <run-base>/<run-id>/plans/<identity>.tfplan       │
          │ write manifest beside the run copy                            │
          └───────────────────────────────┬───────────────────────────────┘
                                          ▼
                          Policy Gate (plan JSON)  ── FAIL → stop
                                          ▼
                       human approval of the exact plan
                                          ▼
   deploy --plan <run-membership plan>  ── verify manifest, identity, context,
                                           state baseline, drift, policy
                                          ▼
                        terraform apply <the same verified path>
                                          ▼
   verify: identity · output · state list · functional checks
                                          ▼
   plan-destroy --remote ─► destroy --plan <run-membership plan> (approved)
                                          ▼
                   residual state check (0 resources) and lock release
```

Plans are never applied from the Terraform directory and never from an external path.

## 6. Retention and historical evidence

- Run directories are **not** deleted automatically by any step of this contract.
- Historical plans, manifests and metadata are retained unchanged (historical evidence).
- `RunDirectoryManager.cleanup_old_runs` exists but ignores its `keep_last` argument (`runs[10:]`). It must not be called until the owner decides retention (GAP §9).
- Evidence for QA and releases is kept in reports (`docs/reports`, `docs/release`), not in run directories.

## 7. Compatibility rules

1. **Legacy artefacts.** A plan without manifest is not deployable (ENFORCED). Destroy accepts it with a warning (GAP §9, owner decision pending).
2. **Snake/camel.** Writers emit snake_case top-level manifest keys. Readers accept the listed camelCase aliases (`from_dict`). Nested payloads keep their documented camelCase. New readers must accept both for any key already in use. No new schema version is introduced by this contract.
3. **Filename.** The identity filename is a locator and a consistency check. It is **never** the sole identity authority. Deploy requires the manifest; destroy currently accepts filename + context checks when no manifest exists (GAP).
4. **Schema changes.** A change to manifest semantics requires a `MANIFEST_VERSION` bump, a reader for the old version, and tests. None is proposed here.
5. **Cross-repository.** RIS consumes Orders artefacts only through pinned commits and documented markers. RIS must not copy this contract's rules into a second definition. It references this file.
6. **Remote backend paths** are not changed by local consolidation.

## 8. Routine responsibilities (existing components, no new manager)

| Responsibility | Routine (Orders) | Notes |
|---|---|---|
| Run directory creation | `installer/run/manager.py` `RunDirectoryManager.create_run_dir` | honours base dir; the single creation point |
| Saved plan save | `RunDirectoryManager.save_plan_file` | copies the plan into `plans/` |
| Plan path resolution | `installer/core/plan_contract.py` `resolve_plan_output` | `--out` semantics (§3.2) |
| Backend / state key | `installer/core/plan_contract.py` `BackendContract` | the only backend object |
| Identity filename + discovery | `installer/core/deployment_identity.py` `PlanMetadata`, `PlanDiscovery`, `PlanSequenceManager` | filename parse requires expected DeploymentId |
| Manifest write / load / verify | `installer/core/plan_manifest.py` `PlanManifest` | single manifest engine |
| Run membership and context | `installer/terraform/runner.py` `verify_plan_integrity`, `verify_plan_context_match` | fail-closed |
| State baseline | `installer/core/state_baseline.py` | captured at plan, compared before apply |
| Source identity | `installer/core/source_identity.py` | git revision and dirty state |

RIS equivalents (to be used by reference, not duplicated): `installer/artifacts.py` (`RunArtifacts`), `installer/identity_context.py` (`AwsExecutionContext`), `installer/terraform_runner.py` (`BackendConfig`, runner), `installer/orchestrator.py` (pins and drift of components). See §8 of the RIS reference.

## 9. Known gaps and discrepancies (explicit)

| ID | Gap | Impact | Decision owner / status |
|---|---|---|---|
| G1 | Destroy accepts a legacy plan without manifest (`allow_legacy_manifest=True`, existing test asserts it) | a destroy without manifest-bound identity can run | owner decision; not changed in this consolidation |
| G2 | Version/phase mismatch on deploy and destroy only warns; H2 documentation states it blocks | identity-metadata mismatch is not blocking | owner decision; code change needs tests |
| G3 | `PlanMetadata.git_commit` always `null` | metadata incomplete; manifest carries the real commit | low risk; fix when metadata is next touched |
| G4 | `manifest_version` missing → defaults to 2 | legacy manifest passes the version gate | small change pending decision on legacy readers |
| G5 | `verify_plan_integrity` ignores `expected_run_id` | run-id binding is not enforced | candidate for next hardening |
| G6 | `plan_integrity.py` `verify_plan_with_context` uses undefined names (dead code) | none at runtime (no production caller) | delete or repair in a separate change |
| G7 | `cleanup_old_runs` ignores `keep_last` | retention behaviour differs from its signature | owner retention decision; no automatic deletion allowed by this task |
| G8 | `PlanSequenceManager` default base is the relative `.mays-installer/runs` of the working directory | sequence not bound to `--run-dir` | candidate with G5 |
| G9 | Destroy ownership and drift gates (manifest-bound resource scope, deletion inventory, `DRIFT_UNKNOWN` block) exist on PR #20 (01C), **not** on `main` | release documentation of the `main` revision must not claim them | correction required in release documentation (see §10) |
| G10 | Drift classifier: absent `resource_drift` is `DRIFT_UNKNOWN` on `main` | blocks plans with `UPGRADE_DRIFT_UNVERIFIED` | fix 01E on PR #20 (refresh evidence bound to a complete, non-errored plan; invalid field content stays fail-closed) |
| G11 | `verify_plan_context_match` and `verify_plan_integrity` were fail-open | **fixed in this consolidation** (fail-closed + tests) | closed |
| G12 | Deploy/destroy applied the original path while the copy was verified | **fixed in this consolidation** (apply the verified path, no copy) | closed |
| G13 | A second plan copy was written into a timestamp run dir without manifest | **fixed in this consolidation** (removed) | closed |
| G14 | `--run-dir` was ignored for run creation | **fixed in this consolidation** | closed |

## 10. Documentation correction (release `rc4-security-patch`)

The published `rc4-security-patch` documentation states, for destroy, a manifest-bound ownership and drift gate and a refusal without manifest. On the release revision `e9e2926` those gates are **not** present (G1, G9). The correct statement for that revision is: destroy requires a valid plan in run membership, runs the safety analysis and cleanup-contract checks, and accepts a legacy plan without manifest with a warning. The manifest-bound gate belongs to PR #20. A correction in the release package is pending owner decision (no republication performed).

## 11. CLI examples (existing commands only)

```bash
# plan (offline dry run) — no AWS statement
./Mays-Order-AWS-installer plan

# remote plan — stores run copy + adjacent manifest; never applies
./Mays-Order-AWS-installer --profile <PROFILE> --region eu-central-1 \
  --project-name <PROJECT> --environment Development \
  --run-dir .mays-installer/runs \
  plan --remote --out <TERRAFORM_DIR>/<IDENTITY>.tfplan

# deploy the run-membership plan (human approval first)
ALLOW_AWS_OPERATIONS=true DRY_RUN=false \
./Mays-Order-AWS-installer --run-dir .mays-installer/runs \
  deploy --plan .mays-installer/runs/<RUN-ID>/plans/<IDENTITY>.tfplan --yes

# destroy plan and destroy (separate approval)
./Mays-Order-AWS-installer --profile <PROFILE> --region eu-central-1 \
  --project-name <PROJECT> --environment Development \
  --terraform-dir <TERRAFORM_DIR> --run-dir .mays-installer/runs \
  plan-destroy --remote --out .mays-installer/runs/<RUN-ID>/plans
ALLOW_AWS_OPERATIONS=true DRY_RUN=false \
./Mays-Order-AWS-installer destroy --plan .mays-installer/runs/<RUN-ID>/plans/<IDENTITY>.tfplan --yes
```

Placeholders in angle brackets are operator inputs. No value in this file is a credential.

## 12. Change control

- Changes to this contract need an entry in `docs/AI_AUDITLOG.md`, a test change, and an update of the RIS reference pin.
- Historical reports are not rewritten. New reports reference this contract.
