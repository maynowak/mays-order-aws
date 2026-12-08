# RIS-UPGRADE-CANDIDATE-REMEDIATION-02

## Phase index

| Phase | Status | Evidence |
|---|---|---|
| A — Candidate baseline and compatibility comparison | TESTED | Branch `feature/mo-upgrade-candidate-remediation-02`, base `2b4767dd1413291e686ed939b2ec9b61bf0ea01b`; integrated reference inspected at `C:\Users\DCI-Student\.ris-workdirs\ris-dev-old-src-f4e08eda\installer\projects\mays_order_builder` |
| B — Runtime result transport and privacy | TESTED | Lambda suite 577/577 PASS, including line-ending portability regression |
| C — Terraform and builder contract | TESTED / PARTIAL | Terraform fmt/init-backend=false/validate PASS; Windows Builder 152/152 PASS after portable harness/security fixes; Linux run unavailable on this host (no WSL/container runtime) |
| D — Portable paths and SARIF | TESTED | Focused path/SARIF regressions PASS |
| E – Seed, backup, final audit and Git checkpoint | TESTED / PARTIAL | Cross-platform Builder fixes pass Windows 152/152; Lambda 577/577, Installer 98/98, Seed 28/28, Backup 2/2; Linux run unavailable on this host; final candidate gate pending |

## Scope and implementation

Implemented additive, default-off agent result transport. Agent execution orders are validated and persisted separately from retail order fields; dispatch is sent only when `ORDER_DISPATCH_QUEUE_URL` is configured. A separate consumer Lambda verifies signed result envelopes using a runtime Secrets Manager lookup and applies correlation, execution and idempotency checks. Public projections omit private agent payloads. Privacy anonymization removes agent payload, fingerprint, dispatch and processing data without assuming a retail `customer` object.

Terraform adds the optional transport module, result queue/DLQ, secret container, consumer Lambda and narrow producer-role permissions. Optional dispatch requires an explicit URL/ARN pair; the handler gets only `sqs:SendMessage` on that ARN. Builder exports are explicit; secret material is not passed through `additional_environment`. Portable manifest paths and full source revision identifiers are retained. SARIF absolute POSIX artifact paths normalize correctly on Windows.

The exact integrated generated Mays source was used only as compatibility reference. Candidate ownership/privacy/recovery code was retained; RIS/provider source, provider pins and runtime pins were not changed. No deployment, AWS invocation or live infrastructure operation was performed.

## Evidence

- RIS-UPGRADE-GATE-FINAL-CLOSURE-01: directory-path defense now detects both symlinks and Windows junctions; the security regression creates a real directory symlink where permitted and otherwise an equivalent junction, then asserts `safe_target` rejects traversal. Policy-gate tests use `TemporaryDirectory`; Python subprocesses use `sys.executable`. The Cognito backup ZIP builder normalizes CRLF and lone-CR bytes to LF; deterministic artifact updated to SHA-256 `522cb0d340414d1deeaed5d1de454a7f6c20d4db5e79ded9f5ea2c1f5130dca5`. Windows complete Builder suite: **152/152 PASS**; the six prior failures: **6/6 PASS**. Full Lambda suite: **577 tests PASS**; Installer **98/98**, Seed **28/28**, Cognito backup **2/2**, Terraform `fmt -check -recursive`, offline `init -backend=false` and `validate` PASS. Linux Builder execution remains not run because WSL and container runtimes are unavailable; no environment installation was attempted.

- Lambda compileall and unittest suite after all local changes: **570 passed** (`cd lambda; python -m compileall -q src tests; $env:PYTHONPATH='src'; python -m unittest discover -s tests`). Added race tests for cancellation, fail-closed missing work binding, and execution-ID mismatch under concurrent idempotent writes; idempotent duplicates remain covered.
- Result persistence condition now binds the observed status, version, request correlation, server-bound work id, and absence of an existing processing record in the atomic DynamoDB write. Existing terminal-result idempotency is preserved.
- RIS compatibility: integrated local RIS adapter constructs ORDER_RESULT from the queued work item and includes its `workId`; retries reuse the same work item/work ID (`agents/runtime/pipeline.py` result forwarding). The referenced RIS commit `db4f9e7` was not present in the local RIS git histories; source contract was inspected instead. No RIS files changed.
- Lambda ZIP was stale because its tracked bytes did not match a fresh build from the current `lambda/src/*.py` sources; no build-script issue was found. Rebuilt with `python build_zip.py`: 62,855 bytes, SHA-256 `91bedf53c42ddf094dff01dc394ae810c4bdd474786f2ed8a8c8b32e666fd6c2` in this environment. Added `test_checked_in_artifact_matches_current_sources` to enforce byte equality on subsequent builds; final full Lambda suite passed with this parity test.
- Follow-up corrections: `OrderService.create_order(body, OwnerIdentity|OrderIdentity)` accepts the established positional call, converts trusted identity objects to the canonical identity, and rejects conflicting explicit identity without changing HTTP/JWT identity resolution or body validation. Regression tests cover positional persistence and mismatch denial. ZIP packaging normalizes CRLF/lone-CR to LF while retaining fixed metadata; CRLF fixture test exercises the builder. Full Lambda suite: **573/573 PASS**. Rebuilt artifact: 62,347 bytes, SHA-256 `705314b22d930903877f4d919b3ba4da8e29655e0e961ca6ce1306e68ebaf392`. Disposable local clone at exact commit `1cd450a27ff0408c005ff441968c135ca5be57bf` rebuilt the artifact to the same SHA-256; `git diff --exit-code -- lambda/dist/lambda.zip` PASS.
- Follow-up: `verify_lambda_zip` now hashes LF-normalized bytes identically to `lambda/build_zip.py`; tests cover CRLF sources against LF archives, LF checkout, source mismatch, missing/extra modules and corrupt archives. `get_order(order_id, identity)`, `update_order_status(order_id, status, identity)`, and both candidate and integrated `list_orders` argument orders are accepted; OwnerIdentity/OrderIdentity checks still gate reads/writes. RIS caller audit confirmed positional `get_order` usage; no RIS files changed. Full Lambda suite: **575/575 PASS**; Installer **98/98 PASS**; artifact-integrity **10/10 PASS**; focused Builder artifact/provenance **6/6 PASS**. Full Builder suite: **146/152 PASS**, six known Windows/tooling harness errors. Windows orders-service module build PASS; manifest `source.commit` equals `a2e81e625bb5419f398b4e4d817832189b5a7aa7`; generated Lambda artifact SHA-256 `c95c94e77929743a4ade0a9b15ebca37e79e0c187480a1489661aa096e983627`.
- Result-write review: `apply_result` performs one atomic conditional update binding status/version/correlation/work ID and `attribute_not_exists(processing)`. On a conditional failure it performs a `ConsistentRead=True` reread, returns only a matching idempotent result, and otherwise reports `concurrent_result`. This is fail-closed provider behavior; a fake that rejects/does not evaluate the condition or cannot reflect the concurrent write can spuriously produce `concurrent_result`. No authorization or atomicity condition was weakened.
- Seed suite: 28 passed.
- Terraform `fmt -check -recursive`, offline init, and `validate`: PASS. Provider lock files restored; no provider pin change intended.
- Builder focused no-SQS regression: PASS. Full builder suite: **145 passed / 6 failed of 151**. The six failures are Windows symlink privilege (1), unavailable `python3` executable (1), and missing hard-coded `C:\tmp\opencode` directory (4); no assertions were weakened. WSL is not installed in this environment.
- Installer suite: 98 passed; SARIF Windows POSIX-path case passed.
- Cognito backup: `python -m pytest cognito_backup/tests -q` — 2 passed.
- Local checks do not constitute deployment or live verification. Secret audit, final `git diff --check`, commit and push remain pending until checkpoint completion.

## Follow-up UPGRADE_GATE review (base `2b4767dd1413291e686ed939b2ec9b61bf0ea01b`)

Candidate promotion remains **BLOCKED**. The supplied gate groups were classified without weakening tests or editing RIS:

| Gate group / failures | Classification and evidence |
|---|---|
| Mays Builder `TestApply.test_symlink_rejected` | Environment-specific on Windows where symlink creation requires privileges; do not weaken the test. |
| Mays Builder `test_cognito_backup_artifact_reproducible_in_target` | Environment-only: test invokes `python3`, unavailable in this Windows environment. |
| Mays Builder four `test_policy_gate_*` cases | Environment-only harness assumption: tests write under `/tmp/opencode`, which resolves to missing `C:\tmp\opencode` on this Windows host. |
| Mays Builder `test_lambda_without_sqs_sync_only` | Fixed in `module_builder/builder.py`: generated Lambda wiring defaults to `var.additional_environment` when SQS is not selected, so dispatch URL injection is not implicit; external environment configuration remains possible. Focused test PASS. |
| RIS retail envelope | Fixed in `lambda/src/validation.py`: `agent.execution` without root `agentOrder` follows the established retail schema. `orderDescription` remains validated/stored as opaque text; it is never parsed or executed. Added validator and persistence contract tests. |
| RIS `OwnerIdentity` | Added an in-process compatibility adapter mapping issuer+subject to user owner and issuer+client to consumer. The HTTP handler still resolves only authorizer JWT claims; missing client fails closed. Tests prove foreign issuer, subject, and client are denied by `authorize_order_access`. Full RIS XRepo rerun remains pending. |
| Generated module DynamoDB GSI3 whitespace assertion | Formatting-only assertion mismatch (expected padding differs); not treated as functional correctness. |
| Generated module ZIP file-set assertion (five extra Python modules) | Confirmed artifact-contract mismatch: candidate sources contain `processing_result.py`, `hmac_contract.py`, `secret_provider.py`, `order_handlers.py`, and `recovery.py` beyond the older RIS expected bundle. These modules are runtime dependencies/features and must not be dropped blindly. |

The requested result-write race correction, mandatory server-bound work ID, provider-side contract fixes, No-SQS builder wiring, added coverage, and reproducible checked-in ZIP are locally implemented. Lambda **570**, Installer **98**, Seed **28**, Cognito backup **2**, focused builder, and Terraform fmt/init-backend=false/validate PASS. The complete Builder suite remains blocked by seven environment/tooling failures. UPGRADE_GATE was not rerun because exact-commit execution requires a reviewed commit and local harness blockers remain. No source was committed or pushed. No AWS calls, RIS edits, pin changes, Terraform apply/deploy, or main-branch changes were made.

## State and limits

Implementation is locally TESTED, not deployed or live-verified. Full Builder status is PARTIAL as above. Completion depends on final diff/secret audit and branch checkpoint.
