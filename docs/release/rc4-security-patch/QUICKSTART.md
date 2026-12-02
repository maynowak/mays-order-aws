# RC4 – Security Patch: Quick Start

Operational reference. Commands are taken from `./Mays-Order-AWS-installer --help`
of the release revision. No option is invented. Read the
[installer operations guide](INSTALLER-OPERATIONS-GUIDE.md) before any mutation.

> **Safe by default.** Without `ALLOW_AWS_OPERATIONS=true` and `DRY_RUN=false` the
> installer does not mutate AWS. Mutations additionally need a human-approved plan.
> **Production is not approved.**

## 0. Read-only orientation

```bash
./Mays-Order-AWS-installer --help
./Mays-Order-AWS-installer --guide        # handbook path and contents, no AWS contact
aws sts get-caller-identity --profile <PROFILE>
```

## 1. Validate (local and read-only AWS checks)

```bash
./Mays-Order-AWS-installer validate
```

## 2. Plan

```bash
# offline dry run, no AWS statement
./Mays-Order-AWS-installer plan

# controlled remote plan: backend + workspace, manifest, never applies
./Mays-Order-AWS-installer \
  --profile <PROFILE> --region eu-central-1 \
  --project-name <PROJECT> --environment Development \
  plan --remote --out .mays-installer/runs/<RUN>/plans
```

## 3. Approve (human decision)

Check the plan path, its SHA-256, the manifest, the Policy Gate result and the plan
summary. Approval is for **this exact plan only**.

## 4. Deploy (approved plan only)

```bash
export ALLOW_AWS_OPERATIONS=true
export DRY_RUN=false
./Mays-Order-AWS-installer deploy --plan <APPROVED_PLAN> --yes
```

## 5. Verify

```bash
./Mays-Order-AWS-installer identity
./Mays-Order-AWS-installer output
./Mays-Order-AWS-installer state list
```

Then run the functional checks and remove test data.

## 6. Upgrade readiness (never applies)

```bash
./Mays-Order-AWS-installer \
  --profile <PROFILE> --region eu-central-1 --project-name <PROJECT> --environment Development \
  plan --remote --upgrade --out .mays-installer/runs/<RUN>/plans \
  --backup-evidence <order-backup-evidence.json> --backup-arn <BACKUP_ARN>
```

`BLOCKED` is a stop. Known blocker in this release: `UPGRADE_DRIFT_UNVERIFIED`
([K1 in known issues](COMPATIBILITY-KNOWN-ISSUES.md)).

## 7. Backup

```bash
./Mays-Order-AWS-installer backup --help
```

## 8. Destroy (separate approval, separate plan)

```bash
./Mays-Order-AWS-installer \
  --profile <PROFILE> --region eu-central-1 --project-name <PROJECT> --environment Development \
  --terraform-dir <TERRAFORM_DIR> --run-dir <RUN_DIR> \
  plan-destroy --remote --out <RUN_DIR>/plans

export ALLOW_AWS_OPERATIONS=true
export DRY_RUN=false
./Mays-Order-AWS-installer destroy --plan <APPROVED_DESTROY_PLAN> --yes
```

## 9. Residual verification after destroy

```bash
./Mays-Order-AWS-installer state list        # in the correct workspace: 0 resources
./Mays-Order-AWS-installer validate          # interpret the collision scan again
```

Also check: lock released, state history kept, no other workspace changed, and search
the account namespace for leftovers (name-based; see
[QA-VERIFICATION §10](QA-VERIFICATION.md)).

## 10. Local test commands (no AWS)

```bash
python3 -m unittest discover -s installer/tests -p 'test_*.py'
cd lambda && python3 build_zip.py && cd ..          # rebuild artefacts before planning
cd lambda && PYTHONPATH=src python3 -m unittest discover -s tests && cd ..
python3 -m unittest discover -s module_builder/tests
python3 -m unittest discover -s tests/security
cd scripts && python3 -m unittest discover -s tests
```

## Stop conditions

- Account, region, project, workspace or backend differs from the plan.
- Manifest missing or not matching.
- Policy Gate `FAIL`.
- Any `BLOCKED` result, `DRIFT_UNKNOWN` or unexpected `create`, `update` or `replace` on a destroy.
- A lock held by a process you cannot identify.

In any of these cases, stop and report. Do not retry or bypass.
