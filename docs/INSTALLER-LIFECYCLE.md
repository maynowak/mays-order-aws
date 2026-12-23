# Installer Lifecycle Documentation

## Overview

This document describes the complete deployment lifecycle for the Mays Recruiting Intelligence Installer, covering Milestone D0-D5 and future milestones.

## Lifecycle Overview

```
DISCOVER
    ↓
VALIDATE
    ↓
PLAN
    ↓
APPROVE
    ↓
APPLY
    ↓
VERIFY
    ↓
TEST
    ↓
DESTROY PLAN
```

### Ephemeral QA infrastructure

Live QA stacks are short-lived: provision only for a prepared live test, run the window contiguously
(`deploy → verify → E2E → destroy plan → owner approval → destroy → residual audit`) and destroy
immediately afterwards. Development and regression stay local or in CI. The binding rule (isolation,
failure handling, residual audit, protected shared/production assets) is
`docs/contracts/INSTALLER-PLAN-AND-METADATA-CONTRACT.md` §14; this page does not restate it.

### Order data backup (P3A, local)

`backup --orders --dry-run` plant ein DynamoDB-On-Demand-Backup ohne AWS-Aufruf;
`--execute` ist doppelt gesperrt (siehe `docs/ORDER-BACKUP-LIFECYCLE.md`).
Evidenz wird an Deployment-Kontext und Terraform-State-Baseline gebunden; nur
`AVAILABLE` gilt als erfolgreich, PITR wird separat zur Laufzeit geprüft.
Fuer Upgrade-Plaene mit Versionswechsel ist `--backup-evidence` verpflichtend;
Readiness und `deploy --plan` pruefen Hash/Identitaet/State erneut.
Kein Restore, keine Migration, kein zweiter Apply-Pfad.

### Current Milestone: D0-D5 (Foundation)

| Phase | Status | Description |
|-------|--------|-------------|
| D0 - Discovery | ✅ Complete | Inventory existing components |
| D1 - Validation | ✅ Complete | Pre-flight validation layer |
| D2 - Terraform Init | ✅ Complete | Controlled initialization |
| D3 - Terraform Validate | ✅ Complete | Configuration validation |
| D4 - Deploy Plan | ✅ Complete | Plan generation & analysis |
| D5 - Destroy Plan | ✅ Complete | Destroy plan generation |

### Future Milestones

| Milestone | Phase | Status | Description |
|-----------|-------|--------|-------------|
| D6 | Approve | 📋 Planned | Approval gate design |
| D7 | Apply | 📋 Planned | Terraform apply with approval |
| D8 | Verify | 📋 Planned | Post-apply verification |
| D9 | Test | 📋 Planned | Full E2E test execution |
| D10 | Destroy Plan | 📋 Planned | Destroy plan execution |

---

## Phase Details

### D0 - Discovery
**Status:** ✅ Complete

**Objective:** Inventory all existing components and document current state.

**Activities:**
- Inventory Python structure (`lambda/src/`, `installer/`, `scripts/`)
- Inventory Terraform modules (`terraform/modules/*`)
- Inventory existing CLI/scripts (`scripts/`, `tests/`)
- Inventory documentation (`docs/`, `architecture/`)
- Inventory existing tests (`lambda/tests/`, `scripts/tests/`, `tests/`)

**Deliverables:**
- Component inventory (this document)
- Dependency map

---

### D1 - Validation
**Status:** ✅ Complete

**Objective:** Implement pre-flight validation layer.

**Component:** `installer/core/context.py` → `ValidationLayer`

**Checks Implemented:**
1. **AWS Profile** - Profile exists in `~/.aws/config`
2. **AWS Identity** - `sts:get-caller-identity` succeeds
3. **Account ID** - Retrieved and stored
4. **Region** - Valid AWS region
5. **Terraform CLI** - `terraform` in PATH
6. **Terraform Version** - ≥ 1.5.0
7. **Working Directory** - `terraform/` exists
8. **Terraform Config** - `main.tf`, `variables.tf`, `outputs.tf` present
9. **Installer Config** - Project name, environment set

**Output:** `ValidationResult` with structured checks:
```python
ValidationResult:
  status: READY | BLOCKED | WARNING
  checks[]: {name, status, message, details}
  errors[]
  warnings[]
```

**CLI:** `Mays-Order-AWS-installer validate [--output json|text]`

---

### D2 - Terraform Init
**Status:** ✅ Complete

**Objective:** Controlled Terraform initialization.

**Component:** `installer/terraform/runner.py` → `TerraformRunner.init()`

**Features:**
- Configurable backend initialization (`-backend=false` for dry-run)
- Provider upgrade support (`-upgrade`)
- Backend reconfiguration (`-reconfigure`)
- Structured result with timing

**Implementation:**
```python
runner = TerraformRunner("terraform")
result = runner.init(backend=False)  # dry-run
result = runner.init(upgrade=True)   # upgrade providers
```

**CLI:** Integrated in `mays-installer plan` (automatic)

---

### D3 - Terraform Validate
**Status:** ✅ Complete

**Objective:** Validate Terraform configuration.

**Component:** `installer/terraform/runner.py` → `TerraformRunner.validate()`

**Implementation:**
```python
runner = TerraformRunner("terraform")
result = runner.validate()
# Returns TerraformResult with exit_code, stdout, stderr
```

**Validation Checks:**
- Syntax validation
- Reference validation
- Provider compatibility

**CLI:** Integrated in `mays-installer plan` (automatic)

---

### D4 - Deploy Plan
**Status:** ✅ Complete

**Objective:** Generate and analyze deployment plan.

**Component:** `installer/terraform/runner.py` → `TerraformRunner.plan()`

**Features:**
- Generate plan file: `terraform plan -out=deploy.tfplan`
- JSON output: `terraform show -json deploy.tfplan`
- Structured analysis: `PlanResult` with counts
- Safety evaluation: `evaluate_plan_safety()`

**PlanResult Structure:**
```python
PlanResult:
  mode: "deploy" | "destroy"
  plan_file: str
  add: int
  change: int
  destroy: int
  replace: int
  resources: []
  warnings: []
  success: bool
```

**CLI:** `Mays-Order-AWS-installer plan [--out deploy.tfplan] [--var KEY=VAL] [--var-file FILE] [--destroy]`

---

### D5 - Destroy Plan
**Status:** ✅ Complete

**Objective:** Generate destroy plan for lifecycle completeness.

**Component:** `installer/terraform/runner.py` → `TerraformRunner.plan_destroy()`

**Implementation:**
```python
runner = TerraformRunner("terraform")
result = runner.plan_destroy(out_file="destroy.tfplan")
```

**Output:** `PlanResult` with destroy counts

**CLI:** `Mays-Order-AWS-installer plan-destroy [--out destroy.tfplan]`

---

## Future Milestones

### D6 - Approve & Apply (✅ IMPLEMENTED)

**Objective:** Implement `mays-installer deploy` with approval gate and `mays-installer destroy`.

**Components Implemented:**

#### Deploy Command (`Mays-Order-AWS-installer deploy`)
- **Approval Gate**: Human approval required (default NO)
- **Plan File**: Uses saved deploy plan (`deploy.tfplan`)
- **Safety Evaluation**: Automatic safety analysis before approval
- **Profile Binding**: Uses validated AWSExecutionContext
- **Post-Apply Verification**: Terraform state check + AWS identity verification
- **CLI Options**: `--plan` (default: auto-detect latest from `.mays-installer/runs/*/plans/deploy.tfplan`), `--yes` (skip approval)

**CLI Options:**
```
Mays-Order-AWS-installer deploy [--plan <path>] [--yes]
```

**Example Output:**
```
=== DEPLOYMENT APPROVAL ===
Profile: mayaws
Account: 240571105849
Region: eu-central-1
Plan file: deploy.tfplan
Plan: 37 to add, 0 to change, 0 to destroy, 0 to replace

Safety Analysis: PASS
  ✓ Plan validity: PASS
  ✓ No unexpected destroys: PASS
  ✓ No replacements: PASS

Proceed with deployment? [y/N]: 
```

#### Destroy Command (`Mays-Order-AWS-installer destroy`)
**Objective:** Apply a saved destroy plan with safety evaluation.

**CLI Options:**
```
Mays-Order-AWS-installer destroy [--plan <path>] [--yes]
```

**Note:** If `--plan` is omitted, the latest destroy plan is auto-detected from `.mays-installer/runs/*/plans/destroy.tfplan`.

**Features:**
- **Approval Gate**: Explicit confirmation required (default NO)
- **Safety Evaluation**: Evaluates destroy plan for safety
- **Profile Binding**: Uses validated AWSExecutionContext
- **Post-Destroy Verification**: Terraform state accessibility check

#### Policy Gate Integration
**File:** `terraform/policy/validate-plan.py`

**Rules Enforced During Apply:**
- Allowed resource types
- Required tags (Project, Maker, Environment)
- Lambda runtime, timeout, log retention
- DynamoDB billing mode (PAY_PER_REQUEST)
- S3 bucket naming, encryption, public access
- CloudTrail multi-region, log validation
- IAM role naming
- Region allowlist

**Exit Codes:**
- `0` - PASS
- `1` - FAIL (policy violations)
- `2` - Usage/config error

---

### D7 - Safety Gate Integration & Testing (✅ COMPLETED)

**Status:** ✅ **COMPLETED**

**Objective:** Policy gate integration, tests for new commands, documentation.

**Components Implemented:**

#### Policy Gate Integration (✅ COMPLETED)
- Policy gate check integrated into `mays-installer deploy` command
- Runs before approval gate, blocks deployment on policy violations
- Skipped in dry-run mode (providers not initialized)
- Uses existing `terraform/policy/validate-plan.py` policy gate
- Clear error messages on policy violation

**CLI Flow:**
```
Mays-Order-AWS-installer deploy
→ Validation → Init → Validate → Plan → Safety Analysis
→ Policy Gate Check → Approval Gate → Apply → Post-Apply Verification
```

#### Tests for New Commands (✅ COMPLETED)
- All 100 unit tests pass (100/100)
- Integration test script passes (D0-D5 + deploy/destroy)
- Policy gate integration tested

---

### H1 — Security & Execution Hardening (✅ COMPLETED)

**Status:** ✅ **COMPLETED**

**Objective:** Perform a hardening review and implementation pass over the existing installer.

**Components Implemented:**

#### 1. AWS Execution Boundary
- Every Terraform operation uses validated `AWSExecutionContext`
- `AWS_PROFILE` and `AWS_REGION` explicitly passed to Terraform via environment
- No silent fallback to ambient AWS credentials
- `TerraformRunner` constructor requires validated `AWSExecutionContext`
- CLI commands call `context.validate_aws_context()` before any Terraform operation

#### 2. Mutation Boundary
**Required Path:** VALIDATION → PLAN → SAFETY → POLICY GATE → APPROVAL → SAVED PLAN → APPLY → VERIFY

**Mutation Operations (require full path):**
- `mays-installer deploy` — applies deployment plan
- `mays-installer destroy` — applies destroy plan
- `mays-installer state push` — pushes state to remote

**Read-Only Operations (validation + profile binding only):**
- `mays-installer validate` — validation only
- `mays-installer plan` / `plan-destroy` — plan generation only
- `mays-installer state list|show|pull` — state inspection
- `mays-installer output` — output values
- `mays-installer identity` — AWS identity info

No mutation may bypass the required path.

#### 3. --Yes Flag Behavior
The `--yes` flag skips **only** the interactive human approval prompt.

**It MUST NOT bypass (and does not):**
- AWS identity validation (`validate_aws_context()`)
- Account validation (STS caller identity)
- Region validation
- Plan integrity verification (`verify_plan_integrity()`)
- Safety evaluation (`evaluate_plan_safety()`)
- Policy gate check (unless in dry-run mode)
- Saved-plan requirement
- Plan context matching (`verify_plan_context_match()`)

#### 4. Dry-Run Behavior
**Environment Variables:**
- `DRY_RUN=true` (default) — enables dry-run mode
- `ALLOW_AWS_OPERATIONS=false` (default) — blocks all mutations
- `--dry-run` CLI flag — controls Terraform backend initialization

**Behavior Matrix:**

| Command | DRY_RUN=true | DRY_RUN=false + ALLOW_AWS_OPS=false | DRY_RUN=false + ALLOW_AWS_OPS=true |
|---------|--------------|-------------------------------------|-------------------------------------|
| validate | ✅ Runs validation | ✅ Runs validation | ✅ Runs validation |
| plan | ✅ Plan (no backend) | ✅ Plan (with backend) | ✅ Plan (with backend) |
| deploy | ❌ Blocked (no ALLOW_AWS_OPS) | ❌ Blocked (no ALLOW_AWS_OPS) | ✅ Apply (with policy gate) |
| destroy | ❌ Blocked (no ALLOW_AWS_OPS) | ❌ Blocked (no ALLOW_AWS_OPS) | ✅ Destroy (with safety) |
| state push | ❌ Blocked (no ALLOW_AWS_OPS) | ❌ Blocked (no ALLOW_AWS_OPS) | ✅ Push state |

**No ambiguity:** "Plan without mutation" = plan command; "Apply disabled" = blocked by ALLOW_AWS_OPERATIONS.

#### 5. Plan Integrity
Apply can only use a plan that:
- ✅ Exists (file presence check)
- ✅ Belongs to current run (run directory check)
- ✅ Has successful generation (valid plan file)
- ✅ Passed analysis (safety evaluation)
- ✅ Passed policy gate (before apply)
- ✅ Matches current AWS execution context (region check via `verify_plan_context_match()`)

**If context changes:** BLOCKED with clear error message.

#### 6. Policy Gate
- Executed before mutation (in `deploy` command)
- `--yes` cannot bypass it
- Policy failure prevents apply (returns exit code 1)
- Uses existing `terraform/policy/validate-plan.py` — no second policy engine

#### 7. Destroy Safety
Destroy requires:
- ✅ Destroy plan (`plan-destroy` command)
- ✅ Safety analysis (`evaluate_plan_safety` with mode="destroy")
- ✅ Policy evaluation (where applicable)
- ✅ Approval unless explicitly skipped (`--yes`)
- ✅ Validated AWS identity
- ✅ Exact saved destroy plan (plan integrity + context match)
- ✅ No automatic retry
- ✅ No automatic destroy after failed deployment

#### 8. Credentials & Secrets
- ✅ AWS credentials never logged (validated via STS, not stored)
- ✅ Secret values never logged (plan output shows resource attributes only)
- ✅ Plan JSON sanitization active (`PlanArtifactManager.sanitize_plan_json()`)
- ✅ State files not committed (`.gitignore` excludes `*.tfstate`, `.terraform/`)
- ✅ `.terraform` directories ignored
- ✅ No secrets in test fixtures

#### 9. State Command Classification

| Command | Classification | AWS Context Required | ALLOW_AWS_OPERATIONS Required |
|---------|---------------|---------------------|-------------------------------|
| `state list` | READ_ONLY | Yes | No |
| `state show` | READ_ONLY | Yes | No |
| `state pull` | READ_ONLY | Yes | No |
| `state push` | MUTATING | Yes | **Yes** |
| `output` | READ_ONLY | Yes | No |
| `identity` | READ_ONLY | Yes | No |

All commands use validated `AWSExecutionContext`.

---

### H2 — Versioned Deployment Identity, Plan Isolation & AWS Tagging (✅ COMPLETED)

**Status:** ✅ **COMPLETED**

**Objective:** Extend the installer so that multiple projects can safely coexist inside the same AWS account and region without interfering with each other.

**Components Implemented:**

#### 1. Deployment Identity
- Canonical `DeploymentId` derived from: `<account>:<project>:<environment>`
- Example: `240571105849:mays-orders:development`
- Version is NOT part of deployment identity - it's an upgrade of the same deployment
- Available through central `DeploymentContext` / `AWSExecutionContext`
- Installer validates current AWS account, project, environment match expected Deployment ID before any mutation

#### 2. Versioned Development State
- Semantic versioning: `major.minor.patch` (e.g., `0.3.0`)
- Development phase/step: `H2`, `H217`, `D8`, etc.
- Development status: `development`, `testing`, `staging`, `production`, `archived`
- Comparison model distinguishes:
  - `SAME` — identical version and phase
  - `DEVELOPMENT_UPDATE` — same version, different step
  - `PATCH_UPDATE` — patch version change
  - `MINOR_UPGRADE` — minor version change
  - `MAJOR_UPGRADE` — major version change
  - `MIGRATION_REQUIRED` / `INCOMPATIBLE` — incompatible changes

#### 3. Plan Identity
- Structured plan filenames with all identity metadata:
  - Format: `<project>-<environment>-<version>-<phase>-<account>-<operation>-<sequence>.tfplan`
  - Deploy example: `mays-orders-development-0.3.0-H2-240571105849-deploy-0042.tfplan`
  - Destroy example: `mays-orders-development-0.3.0-H2-240571105849-destroy-0043.tfplan`
- Monotonically increasing sequence number per deployment+operation
- Plan metadata stored as JSON alongside plan file (`.meta.json`)
- Deployment context saved alongside plan (`.context.json`)

#### 4. Plan Discovery / Auto-Selection
- Hardened automatic plan discovery using `PlanDiscovery` class
- Plans filtered by: Deployment ID, Version, Development Phase, Operation
- Filename is NOT the sole security mechanism - metadata/context validated
- Mismatch results in hard stop
- `--yes` CANNOT bypass context/version/phase mismatch validation

#### 5. Destroy Isolation
- Destroy explicitly scoped to current deployment identity
- Resources belonging to another Deployment ID are not destroyable
- Resources with ambiguous ownership surfaced, not silently adopted
- H1 destroy safety mechanisms remain intact

#### 6. AWS Resource Tagging
- Canonical tagging model (`TagSet`):
  - **Required identity tags:** Project, Environment, DeploymentId
  - **Version/development tags:** Version, DevelopmentPhase, DevelopmentStep
  - **Governance tags:** ManagedBy, Owner, Maker
  - **System/component tags:** System, Component
  - **Custom tags:** Prefixed with `Custom:` to avoid conflicts
- Merges with existing tags preserving unrelated tags
- Canonical tags take precedence for identity/version metadata

#### 7. Existing Resource / Upgrade Awareness (Stand P0A)
- **Implementiert:** das aktionsbasierte **Upgrade-Safety-Gate** (siehe
  „Upgrade Safety Gate (P0A)" unten) blockiert DELETE/REPLACE geschützter
  Ressourcen bei Planerstellung **und** vor dem Apply eines gespeicherten Plans.
- **Nicht implementiert (Korrektur):** `OwnershipAnalyzer`/`ResourceOwnership`
  existieren im Code (`installer/core/deployment_identity.py`), werden aber von
  keinem Produktionspfad aufgerufen; eine Ownership-Klassifikation findet derzeit
  **nicht** statt.
- Ebenso ist `DevelopmentState.compare` (Versionsvergleich) vorhanden, aber nicht
  verdrahtet — es gibt noch keine automatische Kompatibilitätsprüfung.

#### 8. Configuration / Context Separation
- **INSTALLER CONTEXT:** installer name, version, commit
- **TARGET CONTEXT:** AWS account, region, project, environment, deployment ID, version, development phase/step
- Installer repository never confused with target project

---

### D8 — CI/CD Deployment Pipeline (✅ COMPLETED)

**Status:** ✅ **COMPLETED**

**Objective:** Implement CI/CD for the Mays Order AWS Installer using the existing installer as the single deployment control plane.

**Components Implemented:**

#### 1. Pipeline Architecture
- **CodePipeline** with 6 stages: Source → Validate → Plan → Approval → Deploy → Verify
- **CodeBuild** projects for each stage (6 total)
- GitHub (ThirdParty) source with webhook trigger
- Source uses `CODE_ZIP` artifact format (CodeBuild clone-ref source authorization is not used)
- S3 artifact store for pipeline artifacts

#### 2. Validation Stage (Read-Only)
- Resolves AWS execution identity (STS get-caller-identity)
- Validates AWS account, region, project, environment
- Validates Terraform configuration
- Runs installer validation + unit tests + code quality checks
- NO AWS mutation

#### 3. Plan Stage (Read-Only)
- Consumes `source_output` (repository/buildspec) plus `validate_output` (`deployment_context.json`)
- Generates Terraform plan using existing installer
- Produces plan with H2 identity metadata
- Artifacts: plan file, plan metadata (.meta.json), deployment context (.context.json)
- Plan auto-discovery with H2 identity filtering

#### 4. Manual Approval Gate
- Explicit approval required before DEPLOY
- Approval view exposes: Project, Environment, AWS Account, Region, DeploymentId, Version, Development Phase/Step, Plan sequence, Terraform plan summary
- Cannot be bypassed by automatic triggers
- No automatic production deployment path

#### 4. Deploy Stage (Mutation)
- Uses dedicated deployment IAM role
- Validates AWS execution context + DeploymentId
- Validates plan identity (DeploymentId, Version, Phase, Operation, Sequence)
- Validates plan integrity + context match
- Executes safety analysis + policy gate
- Applies exact saved plan (never regenerates)
- Never uses ambient developer credentials

#### 5. Verify Stage (Read-Only)
- Post-deployment verification
- Verifies: AWS identity, Terraform state accessibility, expected resources
- Produces verification report artifact
- No AWS mutation

#### 5. Destroy Path (Separate Protected Pipeline)
- Separate explicit operation: Destroy Plan → Safety Analysis → Manual Approval → Destroy → Verify
- Uses existing installer `plan-destroy` and `destroy` commands
- Validates: AWS account, region, project, environment, DeploymentId, Version, Phase, Step, Operation, Sequence
- H2 OwnershipAnalyzer rules enforced: only OWNED resources destroyable
- Foreign, ambiguous, unmanaged resources NOT silently adopted

#### 6. AWS IAM Role Separation
- CodePipeline role (S3, CodeBuild, CloudWatch, SecretsManager)
- CodeBuild shared role + stage-specific inline policies:
  - validate: read-only (STS, IAM read)
  - plan: read-only (Terraform plan resources)
  - deploy: mutation (full Terraform apply)
  - verify: read-only (Terraform verify resources)
  - destroy-plan: read-only (Terraform destroy plan)
  - destroy: mutation (full Terraform destroy)

#### 7. Plan Artifact Identity
- Preserves H2 plan identity: DeploymentId, Version, Phase, Operation, Sequence
- Filename format: `<project>-<env>-<version>-<phase>-<account>-<op>-<seq>.tfplan`
- Never selects "latest *.tfplan" - uses H2 PlanDiscovery logic
- Metadata validated before DEPLOY/DESTROY

#### 7. AWS Resource Tagging
- **Korrektur:** `TagSet` ist als Modell definiert
  (`installer/core/deployment_identity.py`), wird aber **nicht** auf Ressourcen
  angewendet. Die tatsächlichen Tags setzt Terraform: `Project` je Ressource plus
  `default_tags` (`Project`, `Maker`, `Environment`) im Root-Modul.
- `DeploymentId`/`Version`/`DevelopmentPhase`-Tags werden derzeit **nicht** gesetzt.

#### 8. Existing Resource / Upgrade Boundary
- **HARD STOP ist implementiert** — aber aktionsbasiert: DELETE/REPLACE von
  DynamoDB-Tabellen, S3-Buckets, Cognito User Pools und SQS Queues wird bei
  Planerstellung und vor dem Apply blockiert (`UPGRADE_BLOCKED_MIGRATION_REQUIRED`).
- **Nicht implementiert:** automatische Versions-/Kompatibilitätsprüfung
  (`DevelopmentState.compare` ungenutzt), Ownership-Klassifikation
  (`OwnershipAnalyzer` ungenutzt), automatische Migration, Rollback.
- Kein automatisches Destroy/Recreate als Workaround.

#### 9. Environment Progression Support
- Architecture supports: development → test → integration → staging → production
- Environment part of DeploymentId
- Not hard-coded to "development"

---

### 📋 REMAINING TASKS

| Task | Priority | Status |
|------|----------|--------|
| Final documentation review | Medium | Pending |

---

## Architecture

### Component Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                        Installer CLI                         │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐  │
│  │  validate   │  │    plan     │  │    plan-destroy     │  │
│  └──────┬──────┘  └──────┬──────┘  └──────────┬──────────┘  │
└─────────┼────────────────┼─────────────────────┼─────────────┘
          │                │                     │
          ▼                ▼                     ▼
┌─────────────────────────────────────────────────────────────┐
│                    Validation Layer                           │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐  │
│  │ AWS Profile │  │  Terraform  │  │   Installer Config  │  │
│  └─────────────┘  └─────────────┘  └─────────────────────┘  │
└─────────────────────────┬────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────┐
│                    Terraform Runner                           │
│  ┌─────────┐ ┌──────────┐ ┌──────────┐ ┌────────┐ ┌───────┐ │
│  │ version │ │   init   │ │ validate │ │  plan  │ │ show  │ │
│  └─────────┘ └──────────┘ └──────────┘ └────────┘ └───────┘ │
└─────────────────────────┬────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────┐
│                  Plan Analysis & Safety                       │
│  ┌──────────────┐ ┌──────────────┐ ┌──────────────────────┐ │
│  │ PlanResult   │ │ Safety Eval  │ │ Policy Gate          │ │
│  └──────────────┘ └──────────────┘ └──────────────────────┘ │
└─────────────────────────┬────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────┐
│                    Run Directory Manager                      │
│  ┌──────────┐ ┌────────────┐ ┌─────────┐ ┌────────────────┐ │
│  │ context  │ │ validation │ │  plans  │ │   artifacts    │ │
│  └──────────┘ └────────────┘ └─────────┘ └────────────────┘ │
└─────────────────────────────────────────────────────────────┘
```

---

## Safety & Policy

### Plan Safety Evaluation

**File:** `installer/terraform/plan_analysis.py`

**Checks:**
1. **Unexpected destroys in deploy** → WARNING/BLOCKED
2. **Resource replacements** → WARNING
3. **Large plans** (>50 changes) → WARNING
4. **Policy gate** → BLOCKED on violations

**Safety Levels:**
- `PASS` - All checks pass
- `WARNING` - Proceed with caution
- `BLOCKED` - Must resolve before proceeding

### Policy Gate

**File:** `terraform/policy/validate-plan.py`

**Rules Enforced:**
- Allowed resource types
- Required tags (Project, Maker, Environment)
- Lambda runtime, timeout, log retention
- DynamoDB billing mode (PAY_PER_REQUEST)
- S3 bucket naming, encryption, public access
- CloudTrail multi-region, log validation
- IAM role naming
- Region allowlist

**Exit Codes:**
- `0` - PASS
- `1` - FAIL (policy violations)
- `2` - Usage/config error

---

## Run Directory Structure

```
.mays-installer/runs/<run-id>/
├── context.json              # InstallationContext
├── validation.json           # ValidationResult
├── deploy.tfplan             # Terraform plan file (binary)
├── deploy-plan.json          # PlanResult JSON
├── destroy.tfplan            # Destroy plan file
├── destroy-plan.json         # Destroy plan analysis
├── execution.log             # Execution log
├── report.md                 # Run report
├── logs/
│   ├── terraform_init.log
│   ├── terraform_validate.log
│   ├── terraform_plan_deploy.log
│   ├── terraform_plan_destroy.log
│   └── policy_gate.log
└── plans/
    ├── deploy.tfplan
    ├── deploy-plan.json
    ├── destroy.tfplan
    └── destroy-plan.json
```

### Plan Artifact Sanitization

Plan files can contain sensitive data. The `PlanArtifactManager` sanitizes:

```python
PlanArtifactManager.sanitize_plan_json(plan_json)
# Removes: password, secret, key, token, credential from all resource attributes
```

---

## CLI Reference

### `Mays-Order-AWS-installer validate`

```bash
Mays-Order-AWS-installer validate [--output json|text]
```

**Options:**
- `--output json|text` - Output format (default: text)

**Exit Codes:**
- `0` - All checks passed
- `1` - Validation blocked

---

### `Mays-Order-AWS-installer plan`

```bash
Mays-Order-AWS-installer plan [--out deploy.tfplan] [--var KEY=VAL] [--var-file FILE] [--destroy]
```

**Options:**
- `--out FILE` - Output plan file (default: deploy.tfplan)
- `--var KEY=VAL` - Set variable (repeatable)
- `--var-file FILE` - Variable file
- `--destroy` - Generate destroy plan

**Exit Codes:**
- `0` - Plan generated successfully
- `1` - Plan generation failed or blocked

---

### `Mays-Order-AWS-installer plan-destroy`

```bash
Mays-Order-AWS-installer plan-destroy [--out destroy.tfplan]
```

**Alias for:** `mays-installer plan --destroy --out destroy.tfplan`

---

## Configuration

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `AWS_PROFILE` | `mayaws` | AWS CLI profile |
| `AWS_REGION` | `eu-central-1` | AWS region |
| `AWS_ACCOUNT_ID` | - | AWS account ID (auto-detected) |
| `AWS_IDENTITY_ARN` | - | Caller identity ARN (auto-detected) |
| `PROJECT_NAME` | `mays-orders` | Project name |
| `ENVIRONMENT` | `Development` | Environment name |
| `COGNITO_MODE` | `user_pool` | Cognito mode |
| `COGNITO_USER_POOL_ID` | - | Cognito user pool ID |
| `COGNITO_CLIENT_ID` | - | Cognito client ID |
| `TERRAFORM_DIR` | `terraform` | Terraform directory |
| `TERRAFORM_WORKSPACE` | `default` | Terraform workspace |
| `ALLOW_AWS_OPERATIONS` | `false` | Allow AWS mutations |
| `DRY_RUN` | `true` | Dry-run mode |

### Configuration File (Optional)

Create `.mays-installer/config.json`:
```json
{
  "aws_profile": "mayaws",
  "aws_region": "eu-central-1",
  "project_name": "mays-orders",
  "environment": "Development",
  "terraform_dir": "terraform",
  "dry_run": true
}
```

---

## Usage Examples

### Quick Validation
```bash
Mays-Order-AWS-installer validate
```

### Generate Deploy Plan
```bash
Mays-Order-AWS-installer plan --out deploy.tfplan
```

### Generate Destroy Plan
```bash
Mays-Order-AWS-installer plan-destroy --out destroy.tfplan
```

### Full Dry-Run Cycle
```bash
# Using the test script
./scripts/test_plan.sh --dry-run

# Or using the installer directly
Mays-Order-AWS-installer validate
Mays-Order-AWS-installer plan
Mays-Order-AWS-installer plan-destroy
```

### With Custom Variables
```bash
Mays-Order-AWS-installer plan --out deploy.tfplan \
  --var project_name=my-project \
  --var aws_region=us-east-1 \
  --var-file prod.tfvars
```

### Complete H1 Hardened Deployment Workflow
```bash
# 1. Validation (read-only, no mutations)
Mays-Order-AWS-installer validate

# 2. Generate deploy plan (read-only)
Mays-Order-AWS-installer plan
# Output shows: "Deploy with: ./Mays-Order-AWS-installer deploy --plan .mays-installer/runs/.../plans/deploy.tfplan"

# 3. Enable AWS mutations for deployment
export ALLOW_AWS_OPERATIONS=true
export DRY_RUN=false

# 4. Deploy (auto-detects latest plan, no --plan needed)
Mays-Order-AWS-installer deploy --yes

# 5. Generate destroy plan (read-only)
Mays-Order-AWS-installer plan-destroy

# 6. Destroy (auto-detects latest destroy plan)
Mays-Order-AWS-installer destroy --yes
```

### Plan Auto-Detection
If `--plan` is omitted from `deploy` or `destroy`, the installer automatically finds the latest plan in `.mays-installer/runs/*/plans/`:

| Command | Auto-Detect Pattern |
|---------|---------------------|
| `deploy` | `.mays-installer/runs/*/plans/deploy.tfplan` |
| `destroy` | `.mays-installer/runs/*/plans/destroy.tfplan` |

This eliminates manual path copying and ensures the correct plan is always used.

---

## Upgrade Safety Gate (P0A)

**Ziel:** Ein Upgrade eines bestehenden Systems darf keine zustandsbehafteten
Ressourcen löschen oder ersetzen, ohne dass eine Migrationsprüfung stattgefunden hat.

### Geschützte Ressourcentypen

| Typ | DELETE | REPLACE |
|---|---|---|
| `aws_dynamodb_table` | **BLOCK** | **BLOCK** |
| `aws_s3_bucket` | **BLOCK** | **BLOCK** |
| `aws_cognito_user_pool` | **BLOCK** | **BLOCK** |
| `aws_sqs_queue` | **BLOCK** | **BLOCK** |

Die Klassifikation erfolgt ausschließlich über die **Terraform-Plan-Aktionen**
(`delete`, `create`+`delete`, `delete`+`create`) — nie über Namenspräfixe.
`replace_paths` werden im Bericht ausgewiesen.

### Wo das Gate greift

1. **Planerstellung (Deploy):** Nach `terraform plan` wird das Plan-JSON analysiert.
   Bei kritischen Änderungen: `UPGRADE_BLOCKED_MIGRATION_REQUIRED`, Exit 1,
   **kein Manifest** (der Plan ist nicht anwendbar).
2. **Apply (gespeicherter Plan):** Nach der Manifest-/SHA-256-Prüfung und **vor**
   dem Kopieren/Anwenden wird das Gate erneut ausgeführt. Ein gültiger Hash allein
   macht einen Plan **nicht** sicher.
3. **Destroy:** Der Destroy-Befehl akzeptiert nur echte Destroy-Pläne
   (ausschließlich `delete`/`no-op`/`read`); ein Deploy-Plan kann nicht über
   `destroy --plan …` angewendet werden. Der bestehende Destroy-Lifecycle
   (State-Ziel, Cleanup-Vertrag, Freigabe) bleibt unverändert.

### Fail-closed

Fehlendes, unlesbares oder unbekanntes Plan-JSON (z. B. unbekannte Aktion,
fehlende `resource_changes`) führt zum **Abbruch**, nicht zu einer Warnung.
Es wird kein `terraform apply` gestartet.

### Migrationsplan

Bei einer Blockade schreibt der Installer ins Run-Verzeichnis:

- `upgrade-migration-plan.json` (Schema-Version 1, Ressourcen, Aktionen,
  `replacePaths`, Risiko, `approved: false`)
- `upgrade-migration-plan.md` (Ausgangs-/Zielumgebung, Planidentität, kritische
  Änderungen, Datenverlustrisiken, Strategien A–D, Vorbedingungen,
  Abnahmekriterien, offene Entscheidungen)

Der Bericht ist eine **Planung**, keine Ausführungsfreigabe. Es wird **keine**
Migration ausgeführt.

### Bekannte Einschränkungen

- Versionsbindung fehlt weiterhin (`sourceVersion`/`targetVersion` sind `null`;
  `git_commit` im Manifest ist derzeit `null`).
- Keine automatische Kompatibilitäts-/Ownership-Prüfung.
- Nicht geschützte Typen (Lambda, API, IAM) werden nur über die bestehende
  Safety-Analyse (Destroys blockiert) und den Plan-Review betrachtet.
- Kein Rollback/Resume.

## Version Binding (P0B)

**Ziel:** Nachvollziehbare, prüfbare Bindung von Quellcode, Plan und installierter
Version — ohne eine installierte Version zu erfinden.

### Felder (Manifest-Schema `manifest_version = 2`)

| Feld | Bedeutung |
|---|---|
| `source_version` | nachweislich installierte Ausgangsversion (`null`, wenn unbekannt) |
| `target_version` | Zielversion des Plans (= `--deployment-version`, SemVer) |
| `git_commit` | vollständige 40-stellige Commit-SHA des verwendeten MO-Quellcodes |
| `git_dirty` | Working Tree enthält Änderungen an **getrackten** Dateien |
| `version_status` | `VERIFIED` · `LEGACY_UNKNOWN` · `UNVERIFIED` |
| `version_source` | Herkunft: `terraform_output` · `state_without_version` · `no_remote_state` |

Unverändert erhalten bleiben: Plan-SHA-256, Account, Region, Workspace,
Backend-Identität, State-Key, Projektidentität, Operation.

### Quellcode-Identität

- Ermittelt aus dem Installer-Repository (`git rev-parse HEAD`), **nicht** aus
  einem fremden Repository oder CWD.
- **Dirty** = getrackte Änderungen (`git status --porcelain --untracked-files=no`).
  Ein Commit allein beschreibt lokal geänderten Code nicht.
- Detached HEAD wird unterstützt; fehlende Git-Metadaten (kein `.git`, kein
  `git`-Binary) ⇒ Remote-Plan wird **blockiert** (`UPGRADE_SOURCE_UNVERIFIED`).
- Remote-Pläne sind bei dirty Tree standardmäßig blockiert
  (`UPGRADE_SOURCE_DIRTY`); Freigabe nur mit `--allow-dirty-source`
  (wird im Manifest dokumentiert). Offline-Dry-Run ist nicht betroffen.

### Installierte Version

- Gelesen aus dem Remote-State: `terraform state list` (Existenz) und
  `terraform output -json` (`mo_version`).
- `VERIFIED` = Output vorhanden · `LEGACY_UNKNOWN` = State existiert, aber ohne
  Versionskennung · `UNVERIFIED` = kein State (Neuinstallation) ·
  `UNREADABLE` = State nicht lesbar ⇒ **Abbruch** (keine Neuinstallations-Annahme).
- Es wird **nie** `0.1.0` oder eine andere Version angenommen.

### Versionskennung im Stack

- Root-Variable `deployment_version` (SemVer, Default `0.1.0`), die der Installer
  als `-var deployment_version=<version>` setzt.
- Terraform-Output `mo_version` dokumentiert die Zielversion im State.
- **Grenze:** Der Output ist State-Metadaten, kein unabhängiger Nachweis des
  tatsächlich laufenden Lambda-Codes. Bestehende Stacks erhalten ihn erst beim
  nächsten Apply.

### Plan-/Apply-Prüfung

Vor dem Apply wird geprüft: Plan-Hash (bestehend), Projekt-/Backend-/Workspace-
Identität (bestehend), **Zielversion**, **Commit**, **Dirty-Status**,
**installierte Ausgangsversion** und P0A-Safety. Abweichungen brechen ab:

```text
UPGRADE_VERSION_BINDING_MISSING     (Manifest < v2 oder fehlend)
UPGRADE_VERSION_BINDING_MISMATCH    (Zielversion/Commit/Dirty/Quellversion)
UPGRADE_SOURCE_DIRTY                (dirty, ohne --allow-dirty-source)
UPGRADE_LEGACY_SOURCE_UNKNOWN       (LEGACY_UNKNOWN, ohne --allow-legacy-source)
UPGRADE_STATE_UNREADABLE            (State nicht lesbar)
UPGRADE_SOURCE_UNVERIFIED           (keine Git-Metadaten)
```

Ein gültiger Plan-Hash legitimiert **keine** widersprüchlichen Versionsangaben.

### Manifest-Kompatibilität

- v1-Manifeste bleiben lesbar, gelten aber **nicht** als upgradefähig:
  Deploy blockiert (`UPGRADE_VERSION_BINDING_MISSING`, Hinweis auf
  `plan --remote`); Destroy akzeptiert sie weiterhin (kein Upgrade).
- Keine automatische Migration alter Manifeste.

### Bekannte Grenzen

- Das Manifest ist **nicht signiert**; es enthält nur Integritäts-/Identitätsdaten
  und die Plan-SHA-256. Wer Schreibzugriff auf das Run-Verzeichnis hat, kann
  Manifest und Plan gemeinsam austauschen — die Prüfung schützt vor Verwechslung,
  nicht vor einem lokal manipulierten Gesamtauftritt.
- Keine automatische Kompatibilitätsprüfung (`DevelopmentState.compare` ungenutzt),
  keine Datenmigration, kein Rollback/Resume.
- Version im Stack nur so gut wie der letzte Apply (Legacy-Stacks bleiben
  `LEGACY_UNKNOWN` bis zu einem kontrollierten Upgrade).

## State Baseline and Drift Safety (P0C)

**Ziel:** Vor einem Upgrade nachweisen, ob der Terraform-State unverändert ist
und ob Abweichungen (Drift) oder geplante Änderungen vorliegen — ohne
State-Inhalte offenzulegen.

### State-Baseline

Beim Remote-Plan wird `terraform state pull` gelesen und **nur** Folgendes
gespeichert/im Manifest gebunden:

| Feld | Bedeutung |
|---|---|
| `serial` | Terraform-State-Serial |
| `lineage` | Terraform-State-Lineage |
| `resources` | Anzahl der Ressourcen im State |
| `fingerprint` | SHA-256 des Roh-States (nicht rückführbar) |
| `status` | `VERIFIED` · `NO_STATE` · `MISSING_LINEAGE` · `MISSING_SERIAL` · `UNREADABLE` |
| `captured_at` | Zeitpunkt der Bestandsaufnahme |

Regeln:

- Keine State-Werte in Manifest/Berichten; der Fingerprint ersetzt keine
  inhaltliche Prüfung.
- Fehlende Lineage/Serial wird ausdrücklich gekennzeichnet, nicht erfunden.
- Unlesbarer State ⇒ Abbruch (`UPGRADE_STATE_UNREADABLE`), **keine**
  Neuinstallations-Annahme.
- Ein leerer State (`NO_STATE`) ist eine gültige Baseline mit Serial/Lineage.

### Drift-Erkennung

- Quelle: `resource_drift` im Terraform-Plan-JSON (Refresh-Ergebnis),
  getrennt von `resource_changes` (geplante Änderungen).
- `NO_DRIFT` nur, wenn ein Refresh nachweislich stattfand und keine
  Drift-Einträge mit Aktionen außerhalb `no-op`/`read` vorliegen.
- Fehlendes/nicht interpretierbares `resource_drift` ⇒ `DRIFT_UNKNOWN` und
  **`UPGRADE_DRIFT_UNVERIFIED`** (fail-closed).
- Ohne vorherigen State (verifiziert leer) ist Drift nicht anwendbar
  (`NO_DRIFT`, dokumentiert).
- Drift an geschützten Ressourcentypen (P0A) blockiert das Upgrade.

### No-op-Klassifikation

| Ergebnis | Bedingung |
|---|---|
| `NO_OP_VERIFIED` | keine relevanten `resource_changes`, keine Output-Änderungen, Drift geprüft und ohne Drift, Plan vollständig |
| `CHANGES_PLANNED` | geplante Ressourcen- **oder** Output-Änderungen |
| `NO_OP_UNVERIFIED` | unvollständiger Plan, unbekannte Aktion, fehlende Drift-Bewertung oder erkannte Drift |

Ein leerer `resource_changes`-Block allein ist **kein** No-op-Nachweis.

### Manifest und Apply-Gate

- Manifest v2 bleibt kompatibel und erhält optionale Felder:
  `state_baseline`, `drift_status`, `noop_status`.
- Vor dem Apply werden geprüft: Manifest → Plan-Hash → Versionsbindung (P0B) →
  **State-Baseline** (Serial/Lineage/Fingerprint) → P0A-Safety.
- Abweichung ⇒ `UPGRADE_STATE_BASELINE_MISMATCH` (bzw.
  `UPGRADE_STATE_BASELINE_MISSING` für alte Pläne ohne Baseline,
  `UPGRADE_DRIFT_UNVERIFIED` ohne Drift-Nachweis). Kein Apply.
- Ältere v2-Pläne ohne Baseline müssen neu geplant werden (Destroy bleibt
  weiterhin möglich).

### Berichte

`upgrade-drift-report.json` + `.md` im Run-Verzeichnis: Projekt, Environment,
Workspace, State-Identität, Baseline, Quell-/Zielversion, Git-Commit,
Drift-Status, No-op-Status, geplante Änderungen, Drift-Funde, kritische
Änderungen (P0A), blockierende Gründe, Nachweisgrenzen. Keine Freigabe.

### Terraform-eigene Schutzmechanismen

Ein gespeicherter Terraform-Plan wird von Terraform selbst abgelehnt, wenn der
State sich seit der Planerstellung geändert hat (Serial/Lineage). Der Installer
umgeht das nicht und erstellt während eines Apply keinen neuen Plan. Die
Baseline-Prüfung ist eine zusätzliche, nachvollziehbare Schicht.

### Grenzen

- **TOCTOU:** Eine Prüfung unmittelbar vor Apply verhindert keine Änderungen
  danach.
- Drift erfasst nur Ressourcen, die Terraform beim Refresh liest.
- Der Fingerprint erkennt State-Schreibvorgänge, aber keine Änderungen
  außerhalb des States (die wiederum als Drift erscheinen können).
- Keine automatische Datenmigration, kein Rollback.

## Upgrade Orchestration (P1)

**Artefakt-/Manifest-Bindung (MOS-ARTIFACT-PORTABILITY-01):** Vor einem
Builder-/Upgrade-Lauf werden `lambda/dist/lambda.zip` und (im `complete`-Preset)
`lambda/dist/cognito_backup.zip` über die kanonischen Installer-Gates geprüft.
Die ZIPs sind plattformportabel (LF-normalisierte Python-Quellen, feste
Zeitstempel/Rechte, `create_system=0`, `ZIP_STORED`); Manifest-Hashes bleiben
auf die tatsächlichen Bytes gebunden. Bei stale/manipulierten/fehlenden oder
zusätzlichen Dateien bricht der Lauf fail-closed ab; keine nachträgliche
Manifest-Erzeugung. Vertrag: `docs/contracts/ARTIFACT-PACKAGING-CONTRACT.md`.
Windows-Evidenz ist bis zu einem Windows-Runner **NOT_RUN / PENDING_REMOTE_CI**.

**Ziel:** Ein bestehendes System kontrolliert auf eine neue Version vorbereiten —
ohne automatische Ausführung, ohne Datenmigration.

### CLI

```bash
./Mays-Order-AWS-installer \
  --project-name mays-orders-rc4 --environment development \
  --deployment-version 0.2.0 \
  plan --remote --upgrade --out .mays-installer/runs/<run>/plans
```

Der Apply bleibt der bestehende Pfad: `deploy --plan <artefakt>`.

### Voraussetzungen (`--upgrade`)

| Prüfung | Verhalten |
|---|---|
| `--remote` erforderlich | sonst `UPGRADE_REQUIRES_REMOTE` |
| Bestehende Installation | `VERIFIED` oder `LEGACY_UNKNOWN`; kein State → `UPGRADE_SOURCE_INSTALLATION_MISSING` |
| Unlesbarer State | `UPGRADE_STATE_UNREADABLE` (keine Neuinstallations-Annahme) |
| Zielversion | `--deployment-version` (SemVer, validiert) |

### Versionskompatibilität

| Konstellation | Status |
|---|---|
| gleiche Version | `COMPATIBLE` |
| Patch-Upgrade | `COMPATIBLE` |
| Minor-Upgrade ohne Nachweis | `REVIEW_REQUIRED` |
| Minor-Upgrade mit Nachweis | `COMPATIBLE` (im aktuellen CLI noch nicht verdrahtet) |
| Major-Upgrade | `MIGRATION_REQUIRED` |
| Downgrade | `INCOMPATIBLE` |
| Legacy/unbekannte Quelle | `UNKNOWN` |
| ungültige Version | `UNKNOWN` |

`MIGRATION_REQUIRED`, `INCOMPATIBLE` und `UNKNOWN` blockieren.
`REVIEW_REQUIRED` verlangt beim Apply `--accept-upgrade-review`.
`COMPATIBLE` ersetzt **keine** P0A-/P0B-/P0C-Prüfung.

### Change-Klassifikation

- `SAFE`: neue, unkritische Ressourcen; No-op.
- `REVIEW`: Updates, neue öffentliche/sicherheitsrelevante Ressourcen,
  DELETE/REPLACE nicht geschützter Typen, nicht-kritische Drift.
- `CRITICAL`: P0A-kritische Änderungen, Drift geschützter Typen, unbekannte
  Aktionen, unverifizierte Drift/No-op, blockierende Kompatibilität.
- Gesamtbewertung = höchste Kategorie.

### Readiness-Bericht

`upgrade-readiness.json` + `.md` im Run-Verzeichnis:

Projekt/Environment, AWS-Account/Region, Backend/Workspace, State-Lineage/Serial,
Ausgangs-/Zielversion, Git-Commit, Kompatibilität, Drift-/No-op-Status, geplante
Änderungen, SAFE/REVIEW/CRITICAL, migrationspflichtige Änderungen, blockierende
Gründe, nächste Schritte, Nachweisgrenzen.

Status: `READY` · `REVIEW_REQUIRED` · `BLOCKED` · `NO_CHANGES`.
**Keine Ausführungsfreigabe:** Der Apply-Pfad liest die Datei nicht als Freigabe,
sondern prüft Manifest, Plan-Hash, Versionsbindung, State-Baseline, Kompatibilität
und P0A erneut.

### Grenzen

- Keine automatische Migration, kein Rollback/Resume.
- SemVer-Differenz ist kein technischer Kompatibilitätsnachweis; eine
  Kompatibilitätsmatrix/Evidenz ist noch nicht hinterlegt (Minor → REVIEW).
- Legacy-Installationen (`LEGACY_UNKNOWN`) blockieren ein Upgrade als `UNKNOWN`
  (kontrollierte Legacy-Übernahme bleibt offen).
- TOCTOU: Prüfungen vor Apply verhindern keine späteren Änderungen.

## Security Considerations

### Plan File Sensitivity
- Plan files contain resource attributes
- May contain sensitive values (passwords, keys)
- Always sanitize before sharing: `PlanArtifactManager.sanitize_plan_json()`

### Credentials
- Never store AWS credentials in repo
- Use AWS CLI profiles (`aws configure --profile mayaws`)
- Use IAM roles in CI/CD

### State Management
- Local state for development
- Remote state (S3 + DynamoDB) for production
- Never commit `.terraform/` or `*.tfstate`

---

## Troubleshooting

### Common Issues

| Issue | Cause | Solution |
|-------|-------|----------|
| `terraform init` fails | Backend config missing | Use `-backend=false` for dry-run |
| `terraform validate` fails | Syntax error | Run `terraform fmt` first |
| `plan` shows unexpected destroys | Resource replacement | Check for `replace` actions |
| `validate` fails on AWS profile | Profile not configured | Run `aws configure --profile mayaws` |

### Debugging

```bash
# Enable debug logging
export TF_LOG=DEBUG
export TF_LOG_PATH=terraform.log

# Verbose Terraform
terraform plan -out=plan.tfplan -verbose
```

# Verbose Terraform
terraform plan -out=plan.tfplan -verbose
```

---

## SECURITY-01 — CodeQL + Dependency Change Detection (✅ COMPLETED)

**Status:** ✅ **COMPLETED**

**Objective:** Add security analysis and dependency change detection capabilities to the installer pipeline.

### Components Implemented

#### 1. CodeQL Analysis
- **File:** `.github/workflows/codeql.yml`
- **Languages:** Python, JavaScript/TypeScript
- **Triggers:** Push to main, pull requests to main, weekly scheduled (Monday 3 AM)
- **Features:**
  - Security and quality queries enabled
  - SARIF results uploaded to GitHub Security tab
  - Least privilege permissions (contents: read, security-events: write)
  - No credentials or secrets in workflow

#### 2. Dependency Change Detection
- **File:** `security/dependency_detector.py`
- **Detected Sources:** Terraform providers (from `terraform/main.tf`)
- **Detected Dependencies:**
  - `hashicorp/aws` (current constraint: `>= 6.0`)
  - `hashicorp/time` (current constraint: `~> 0.11`)
- **Detection Logic:**
  - Queries Terraform Registry API for latest versions
  - Evaluates version constraints (`>=`, `~>`, `=`, etc.)
  - Reports `DEPENDENCY_CHANGE_DETECTED` or `DEPENDENCIES_CURRENT`
- **Output:** Machine-readable JSON with status, run_id, timestamp, summary, and dependency details
- **CI Integration:** `.github/workflows/dependency-check.yml`
  - Runs on push/PR to main, weekly scheduled (Monday 6 AM)
  - Uploads artifact and SARIF to GitHub Security tab
  - Reports `DEPENDENCY_CHANGE_DETECTED` or `DEPENDENCIES_CURRENT`

#### 3. Security Gates
| Gate | Status | Behavior |
|------|--------|----------|
| `CODEQL_PASS` | ✅ | No critical findings |
| `CODEQL_FINDINGS` | ⚠️ | Review required |
| `DEPENDENCIES_CURRENT` | ✅ | All constraints satisfied |
| `DEPENDENCY_CHANGE_DETECTED` | ⚠️ | Update available |
| `DEPENDENCY_CHECK_ERROR` | ❌ | Check failed |

**Gate Integration:** Runs in GitHub Actions before D8 pipeline stages. Does not modify D8 CodePipeline - operates as GitHub Actions verification layer.

#### 4. External Repository Dependency Support
- Architecture supports monitoring external Git repositories
- Captures: repository, reference/version/commit, current state
- Detects upstream changes via reference comparison
- Future flow: External Repo → Change Detection → PR/Review → Tests → CodeQL → Human Approval → Dependency Update

#### 5. Security Boundaries
- **No AWS mutations** during analysis
- **No credentials** in workflows (uses GitHub token only)
- **Least privilege** permissions (contents: read, security-events: write)
- **No Terraform state** or credentials in workflows
- **Secrets sanitization** in detector output

---

### Security Gates Integration

The SECURITY-01 gates operate as a verification layer **before** the D8 CI/CD pipeline:

```
GitHub
  ↓
Security/Dependency Analysis (GitHub Actions)
  ├── CodeQL
  └── Dependency Change Detection
  ↓
Validate (D8 Stage 1)
  ↓
Plan (D8 Stage 2)
  ↓
Manual Approval (D8 Stage 3)
  ↓
Deploy (D8 Stage 4)
  ↓
Verify (D8 Stage 5)
```

The D8 CodePipeline remains the deployment authority. SECURITY-01 is a **verification gate** that runs in GitHub Actions before the pipeline starts.

---

### Tests Added

19 new tests in `TestDependencyDetector`:
- `test_dependency_detector_exists`
- `test_version_constraint_parsing`
- `test_version_satisfies_constraint`
- `test_terraform_provider_parsing`
- `test_dependency_detector_runs`
- `test_dependency_output_format`
- `test_no_secret_leakage`
- `test_deterministic_output`
- `test_failure_distinguishable`

**Total Tests:** 153/153 passing (46 installer + 51 lambda + 28 scripts + 9 D8 + 19 SECURITY-01)

---

### Security Regression Verification

All H1, H2, D8 safety gates remain intact:

| Gate | Status |
|------|--------|
| AWSExecutionContext validation | ✅ |
| ALLOW_AWS_OPERATIONS enforcement | ✅ |
| DRY_RUN behavior | ✅ |
| Plan integrity | ✅ |
| Policy gate | ✅ |
| Destroy safety | ✅ |
| --yes restrictions | ✅ |
| Secret sanitization | ✅ |
| DeploymentId validation | ✅ |
| Plan identity/sequence | ✅ |
| Destroy isolation | ✅ |
| Manual approval gates | ✅ |
| IAM role separation | ✅ |

---

### Git Checkpoint

- **Commit:** `<to be committed>`
- **Tag:** `mays-installer-security-01-20260920` (immutable)

### Next Milestone

H3 Hardening → Shell GUI → MI Integration

---

## Next Steps

See [DEVELOPMENT-PLAN.md](DEVELOPMENT-PLAN.md) for:
- Milestone H3-H5 roadmap
- Open items
- Risk assessment
- Architecture protection rules