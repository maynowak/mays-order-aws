# RC4 – Security Patch: Installer Operations Guide

Status: **DOCUMENTED / TAGGED / PUBLISHED AS PRE-RELEASE — PRODUCTION APPROVAL PENDING**

This guide uses only the commands that exist in the release revision
(`./Mays-Order-AWS-installer --help` on `e9e2926`). Where the installer has no
command for a step, this guide says so and names the exceptional procedure that
was used in QA, under its own approval.

Canonical installer handbook: [docs/INSTALLER_GUIDE.md](../../INSTALLER_GUIDE.md)
(also shown by `./Mays-Order-AWS-installer --guide`). Lifecycle contract:
[docs/INSTALLER-LIFECYCLE.md](../../INSTALLER-LIFECYCLE.md).

---

## Part A — Normal operation

### A.0 Prerequisites

| Requirement | Check |
|---|---|
| Git, Python 3, Terraform (constraints in `terraform/`) | local tools |
| AWS CLI with a **named profile**; credentials stay outside the repository | `aws sts get-caller-identity --profile <PROFILE>` |
| Region matches backend (`eu-central-1` in this project) | `terraform/backend.tf` |
| Remote state backend: S3 with `encrypt = true` and DynamoDB locking | `terraform/backend.tf` |
| Clean working tree of the release source | `git status`, `git rev-parse HEAD` |
| Lambda artefact matches source | `cd lambda && python3 build_zip.py` (compare SHA-256) |

Account, region, project, workspace, backend and state key must all match before any mutation.

### A.1 Validate

```bash
./Mays-Order-AWS-installer validate
```

`validate` runs local checks, `terraform validate` and the read-only collision
scan `aws_project_collision` (duplicate or matching names in the target account).
A `WARNING` from the collision scan does not block, but it must be explained before
`plan` or `deploy`.

### A.2 Plan

**Offline dry run (no AWS statement):**

```bash
./Mays-Order-AWS-installer plan
```

**Controlled remote plan (uses backend and workspace, stores a manifest-bound artefact, never applies):**

```bash
./Mays-Order-AWS-installer \
  --profile <PROFILE> --region eu-central-1 \
  --project-name <PROJECT> --environment Development \
  plan --remote --out .mays-installer/runs/<RUN>/plans
```

`--project-name`, `--environment` and `--out` are required for remote plans. The
artefact is `<plan>.tfplan` plus `<plan>.manifest.json` (account, project,
environment, region, workspace, backend, state key, operation, git commit, SHA-256,
state baseline and drift status).

**Policy Gate** runs on the plan JSON. A `FAIL` must not be bypassed. In this release
the console no longer lists violation details; review the plan JSON against
`terraform/policy/resource-policy.json` before deciding.

### A.3 Approval

Approval is a **human decision for one exact plan**. It is not a flag. Before approving, check:

- the plan path and its SHA-256 match the record;
- the manifest exists and matches the current context;
- the plan summary (add / change / destroy / replace) is what was intended;
- Policy Gate is `PASS`;
- the state baseline (serial, lineage) is unchanged since the plan.

The installer enforces these checks itself. Approval does not replace them.

### A.4 Deploy

```bash
export ALLOW_AWS_OPERATIONS=true
export DRY_RUN=false
./Mays-Order-AWS-installer deploy --plan <APPROVED_PLAN> --yes
```

`--yes` skips only the interactive question. It does not skip the identity,
manifest, state-baseline, drift or policy checks. Without `ALLOW_AWS_OPERATIONS=true`
and `DRY_RUN=false` the installer refuses to mutate.

### A.5 Verify

```bash
./Mays-Order-AWS-installer identity
./Mays-Order-AWS-installer output
./Mays-Order-AWS-installer state list
./Mays-Order-AWS-installer state show <ADDRESS>
```

Then run the functional checks of the release (order API, JWT authentication,
status transitions, DynamoDB indexes, worker, logs). Remove test data afterwards.

### A.6 Upgrade

Upgrades use an explicit mode on top of an existing remote installation:

```bash
./Mays-Order-AWS-installer \
  --profile <PROFILE> --region eu-central-1 --project-name <PROJECT> --environment Development \
  plan --remote --upgrade --out .mays-installer/runs/<RUN>/plans \
  --backup-evidence <order-backup-evidence.json> --backup-arn <BACKUP_ARN>
```

- `--upgrade` writes an upgrade readiness report. It never applies.
- `--backup-evidence` and `--backup-arn` are required for plans with a version change
  and are bound into the manifest.
- Review-required upgrades need `--accept-upgrade-review` after manual review. This flag
  is a documented global option; it does not bypass a `BLOCKED` result.
- A `BLOCKED` readiness result is a stop. Do not force the plan through.

Known blocking situation in this release: `UPGRADE_DRIFT_UNVERIFIED` when Terraform
omits `resource_drift` (see [COMPATIBILITY-KNOWN-ISSUES.md](COMPATIBILITY-KNOWN-ISSUES.md)).

### A.7 Backup

```bash
./Mays-Order-AWS-installer backup --help
```

The `backup` command plans or creates a verified DynamoDB on-demand backup (P3A).
Use its help output for the exact arguments of the checked-out version.

### A.8 Destroy

Destroy is a separate, approved operation with its own plan:

```bash
./Mays-Order-AWS-installer \
  --profile <PROFILE> --region eu-central-1 --project-name <PROJECT> --environment Development \
  --terraform-dir <TERRAFORM_DIR> --run-dir <RUN_DIR> \
  plan-destroy --remote --out <RUN_DIR>/plans

# only after explicit destroy approval of this exact plan:
export ALLOW_AWS_OPERATIONS=true
export DRY_RUN=false
./Mays-Order-AWS-installer destroy --plan <APPROVED_DESTROY_PLAN> --yes
```

Checks the installer performs before and during destroy:

- safety analysis of the destroy plan (`PASS` required);
- cleanup-contract validation of the target state key;
- full deletion inventory printed before execution;
- execution boundary check (workspace, state binding, plan integrity);
- post-destroy: `state list` must show **0 resources**, otherwise the installer reports
  the cleanup contract as not satisfied.

**Revision behaviour (corrected pre-release, current main `a377ba6`):**

- destroy requires a plan **manifest**; a missing manifest is refused with
  `Destroy blocked: manifest missing`;
- `--allow-legacy-manifest` relaxes only the manifest **schema** version (v1), never its presence;
- manifest-bound drift evidence is required; `DRIFT_UNKNOWN` blocks;
- ownership/scope is checked against prior-state identities, account, region, workspace,
  backend and state key (`inspect_destroy_plan_resources`).

**Published revision `e9e2926` (historical, errata E1/E2):** destroy accepted a legacy
plan **without** a manifest and continued with filename, context and cleanup checks only
(warning: `WARNING: Plan has no manifest (legacy artifact); ...`). That behaviour is **not**
the corrected pre-release behaviour and is documented here only for historical accuracy.

### A.9 Residual verification (after destroy)

1. `./Mays-Order-AWS-installer state list` in the **correct workspace** → 0 resources.
2. Check the state object history is retained (do not delete the state key).
3. Search the project's namespace in the account for remaining resources (Lambda, DynamoDB,
   SQS, Cognito, API Gateway, S3, CloudWatch, SNS, IAM, CloudTrail).
4. Verify that the state lock is released.
5. Verify that other workspaces and the shared backend are unchanged.
6. Run `./Mays-Order-AWS-installer validate` again and interpret the collision scan.

**Limitation:** step 3 is name- and pattern-based and depends on pagination. It is
supporting evidence. The empty state is the authoritative result. See
[QA-VERIFICATION.md](QA-VERIFICATION.md) §5.

---

## Part B — Exceptional recovery (not normal operation)

Recovery steps change state or locks outside the normal lifecycle. Each needs its
own written authorisation, a preflight and a stop condition. None of them are retried
automatically.

| Situation | What happened in QA (historical) | Rule for this release |
|---|---|---|
| Apply interrupted by an external timeout | QA-02C: partial stack (40 of 58 managed) | Stop. No retry. Inspect state and AWS read-only first. |
| Stale state lock | QA-02E: one orphaned lock removed once with `terraform force-unlock -force <LOCK_ID>` after ownership proof | Exceptional. Requires proof that no process holds the lock. No manual lock-table deletion. |
| Untracked but existing AWS resource | QA-02G: one lifecycle configuration imported once with `terraform import '<ADDRESS>' '<ID>'` | Exceptional. Import exactly one address after read-only verification. No `state push`. |
| Stored state representation differs from AWS | QA-02H/K: saved refresh-only plan `terraform plan -refresh-only -out=…`, applied once as exact file | Exceptional. State-only change; new manifest-bound plan must follow. |
| Plan blocked for drift evidence | QA-02K/M: `DRIFT_UNVERIFIED`, no manifest | Stop. Fix is a source change (PR #20), not a bypass. |
| Direct Terraform apply after installer blocks | QA-01: 73 resources applied with `terraform apply <exact plan>` after installer deploy attempts were blocked | **Historical deviation. Not an approved procedure.** Do not repeat. |

General recovery rules:

- No `terraform state push`, no manual state edit, no manual deletion of digest or lock records.
- No `terraform` fallback for installer-blocked **mutations** without a separate approval.
- Every recovery step is written to the run evidence and to `docs/AI_AUDITLOG.md`.
- If a step fails, stop and report. Do not improvise a second step.

---

## Part C — What the installer does not offer (as of this release)

- No import subcommand; no refresh-only subcommand; no lock-release subcommand.
- `state` offers `list`, `show`, `pull` and `push`. `push` is not part of any approved
  procedure in this guide.
- The installer does not decide production readiness. Production approval is separate.

## Part D — Run evidence

Run artefacts land in `.mays-installer/runs/<RUN>/` (git-ignored). Plans and
manifests may contain sensitive values. They must not be committed. Share hashes,
run identifiers and summaries, not raw artefacts.
