# RIS-UPGRADE-CANDIDATE-REMEDIATION-02

## Phase index

| Phase | Status | Evidence |
|---|---|---|
| A — Candidate baseline and compatibility comparison | TESTED | Branch `feature/mo-upgrade-candidate-remediation-02`, base `452993aed2f9a1ad313194182de6c79f501dd79c`; integrated reference inspected at `C:\Users\DCI-Student\.ris-workdirs\ris-dev-old-src-f4e08eda\installer\projects\mays_order_builder` |
| B — Runtime result transport and privacy | TESTED | Lambda suite 559/559 PASS |
| C — Terraform and builder contract | TESTED / PARTIAL | Terraform fmt/validate PASS; focused builder contract 14/14 PASS; full suite has host-specific failures (Windows symlink privilege, `/tmp/opencode` assumptions, unavailable `python3`) |
| D — Portable paths and SARIF | TESTED | Focused path/SARIF regressions PASS |
| E — Seed, backup, final audit and Git checkpoint | IN PROGRESS | Seed 28/28 PASS; Cognito backup 2/2 PASS; installer 98/98 PASS; final secret audit and Git checkpoint pending |

## Scope and implementation

Implemented additive, default-off agent result transport. Agent execution orders are validated and persisted separately from retail order fields; dispatch is sent only when `ORDER_DISPATCH_QUEUE_URL` is configured. A separate consumer Lambda verifies signed result envelopes using a runtime Secrets Manager lookup and applies correlation, execution and idempotency checks. Public projections omit private agent payloads. Privacy anonymization removes agent payload, fingerprint, dispatch and processing data without assuming a retail `customer` object.

Terraform adds the optional transport module, result queue/DLQ, secret container, consumer Lambda and narrow producer-role permissions. Optional dispatch requires an explicit URL/ARN pair; the handler gets only `sqs:SendMessage` on that ARN. Builder exports are explicit; secret material is not passed through `additional_environment`. Portable manifest paths and full source revision identifiers are retained. SARIF absolute POSIX artifact paths normalize correctly on Windows.

The exact integrated generated Mays source was used only as compatibility reference. Candidate ownership/privacy/recovery code was retained; RIS/provider source, provider pins and runtime pins were not changed. No deployment, AWS invocation or live infrastructure operation was performed.

## Evidence

- Lambda compileall and unittest suite: 559 passed.
- Lambda artifact `lambda/dist/lambda.zip`: SHA-256 `11b139de8d6a5115c1b0916f8c808e0e45b487d6913712e7b147a59249c50cf9`.
- Seed suite: 28 passed.
- Terraform `fmt -check -recursive`, offline init, and `validate`: PASS. Provider lock files restored; no provider pin change intended.
- Builder `TestOrdersServiceModule`: 14 passed. Full suite: 151 tests run, six environment failures (Windows symlink privilege, absolute `/tmp/opencode` assumptions, unavailable `python3`); remaining tests passed. Tests were not weakened.
- Installer suite: 98 passed; SARIF Windows POSIX-path case passed.
- Cognito backup: `python -m pytest cognito_backup/tests -q` — 2 passed.
- `git diff --check` was clean before documentation changes; rerun required. Secret audit, commit and push pending.

## State and limits

Implementation is locally TESTED, not deployed or live-verified. Full Builder status is PARTIAL as above. Completion depends on final diff/secret audit and branch checkpoint.
