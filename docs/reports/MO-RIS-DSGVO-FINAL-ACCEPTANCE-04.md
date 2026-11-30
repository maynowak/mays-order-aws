# MO-RIS-DSGVO-FINAL-ACCEPTANCE-04 — P0 contract and readiness review

**State:** review completed against the supplied immutable baselines; preparation
only. No implementation round, AWS call/mutation, deployment, ledger activation,
provider-pin change, main merge, or live operation.

| Decision / owner | Concrete recommendation | Why | Technical impact | Required approval |
|---|---|---|---|---|
| **Data-subject identity / Orders owner + RIS privacy owner** | Retain Package A's verified `sub` + issuer/client-derived `consumerId` for new direct RIS writes only where the Orders JWT principal is confirmed to be the person whose DSAR is being served. If RIS authenticates to Orders as a service principal, block completeness claims and require a provider-owned versioned trusted subject-reference contract; never join by email or accept body identity. | The `MOPrivacyOwnerV1` contract binds the verified caller, but a service JWT is not automatically the RIS end-user. Existing RIS owner/GSI3 keys are not proof of equality with provider `subjectId`. | Keep existing Package A fields/index additive. No generalized map or provider CR is assumed. A different principal requires an approved resolver/delegation design plus exact-pin create/inspect/export/erase tests. | Named Orders API/data owner and RIS identity/privacy owner; Security review of service invocation and scope. |
| **Legal purpose, data classes, retention triggers / Legal + data owners** | Approve a per-data-class schedule and explicit start event for order/customer fields, embedded AgentOrder/input, processing/result fields, erasure ledger, backups/PITR, logs and evidence. Until then leave retention calculator non-authoritative and all TTL/automated deletion off. | Package C only computes from explicit caller-supplied rules; it cannot choose a lawful period. Order and result payloads can contain personal/derived data. | Populate an approved policy configuration only in a separately authorized change. Define exemptions with reason/audit controls and separate backup/ledger expiry. No legacy records receive inferred deadlines. | Legal/privacy counsel plus accountable data/service owners; written purpose, lawful basis, periods, triggers, exemptions and review date. |
| **Ledger HMAC custody / key owner + Security** | Use a separately managed high-entropy key, versioned key IDs, least-privilege read access and tested historical-key availability; choose Secrets Manager KMS mode only after approving exact-key IAM/key policy. Do not enable Package B yet. | Package B's default-off ledger emits HMAC subject/consumer/order references; key loss or premature rotation/deletion breaks rediscovery and restore reconciliation. Current Terraform does not grant CMK decrypt. | Key payload/version, generation, access logging, rotation overlap, compromise recovery, export protection and deletion must be specified. Keep `erasure_ledger_enabled=false`; no key is provisioned by this task. | Named key custodian, Security/IAM reviewer and privacy owner; key lifecycle and (if chosen) CMK key-policy approval. |
| **Legacy mapping/migration / Orders data owner + RIS identity owner** | Begin with a read-only, provenance-preserving inventory and classify only rows whose subject and consumer can be tied to a verified server-side identity. Otherwise mark `UNRESOLVED/BLOCKED`; do not infer from email, profile, `ownerKey`, actor, or client-supplied fields. No automatic backfill. | Legacy rows may have no GSI2/subject fields. RIS `ownerIssuer/ownerSubject` and GSI3 are separate authorization semantics unless an approved mapping proves equivalence. | Prepare dry-run counts/conflict report, deterministic target-index derivation, duplicate handling, idempotent conditional-write plan, rollback and post-write reconciliation. Keep raw identifiers out of reports; no scan/write occurred. | Data owner and privacy/legal approval for discovery scope, mapping source, migration/cutover/rollback, retention and evidence. Separate execution authorization required. |
| **Restore reconciliation / Operations + privacy owner** | Require an isolated restore table, detached application/workers, complete ledger export plus approved historical keys, conflict-free offline plan, and signed evidence before any restore cutover. Keep cutover blocked. | The Package B event contract is locally compatible with the offline planner, but no operational export/reconciliation command or live restore evidence exists. | Rebuild pseudonymous `orderRef`, `subjectRef`, and `consumerId` from restored source records using the exact key version; fail closed on absent identity, key, conflict or unsupported legacy row. Apply planned actions only in a separately approved execution step. | Operations/recovery owner, privacy owner and independent release approver; per-restore plan and execution approval. |
| **Live privacy acceptance / environment owner + release approver** | First approve a disposable, already-provisioned isolated stack and the exact synthetic-only run plan below. Run the existing Mays privacy harness only after all preflight fields are independently verified. Do not use this request as permission to provision, deploy, mutate, or run it. | Existing Mays harness performs direct Lambda invokes and synthetic creates/erase/anonymize plus exact cleanup; it is opt-in and stack-destructive within its declared test data. Package A is a local fake-storage contract, not live RIS/provider evidence. | Exact code SHA, table/queues empty, tokens' subjects, account/region, cleanup flags and stack provenance must match. Current RIS installer builder pin is `db4f9e7`; Package B is not in that pinned source, so a B-ledger live acceptance is impossible without a separately approved provider version/integration. | Named account/stack owner and release approver, bounded window, exact targets, cleanup/cost acceptance, Security/privacy review. Live operation remains NOT AUTHORIZED. |

## Joint A/B/C contract compatibility

- **A → pinned Orders:** Package A adds raw verified JWT subject and consumer
  scope to RIS direct writes and derives GSI2 keys. This is structurally
  compatible with the pinned provider's subject-index lookup when both sides
  refer to the same verified person/client. It does not establish service-to-end-
  user delegation, cover every RIS/Mays writer, or migrate legacy rows.
- **A ↔ B:** Package A stores the raw index inputs on the order. Package B's
  atomic event stores domain-separated HMAC references and requires matching
  source identity to construct them. The runtime event passes the offline
  planner schema tests. The A synthetic cross-repo test injects a fake ledger;
  it does **not** exercise Package B's DynamoDB transaction or deployed key.
- **C ↔ B:** Package C supplies no default retention values and never authorizes
  execution. Package B has no TTL. Therefore the code contracts do not silently
  activate retention; actual ledger/backup/key durations remain a blocking
  policy decision.
- **Combined conclusion:** local contracts are conditionally compatible, not
  end-to-end integrated. No claim of complete DSAR, legal compliance, deployed
  owner binding, or restore-safe live deletion is supported.

## E2E import investigation — exact provider source

The two historical failures were `test_addition_order_round_trip_and_authorized_read_back`
(`from result_envelope import sign`) and
`test_internal_agent_order_is_mo_compatible` (`import dispatch`). The previous
7/2 result used comparison checkout `80f340b61d6f3e3f8efa3c6acdc82840c6c08f77`,
whose `lambda/src` has neither top-level module. That checkout is not the
integrated RIS provider pin. The exact pinned checkout
`db4f9e79980443de1cd3d5b688a33c0cf0eb771f` contains both
`lambda/src/dispatch.py` and `lambda/src/result_envelope.py`. With
`MO_ORDERS_SRC` set to that exact checkout, both previously failing tests PASS;
direct imports resolve to those pinned files. No replacement module/mock was
added. This resolves the import attribution, not the other data-boundary gaps.

## Legacy migration and restore preparation (no execution)

1. Freeze exact source/table schema and approved identity semantics; preserve an
   immutable, access-controlled source snapshot only after separate discovery
   approval. This task ran no live scan.
2. Read-only classify: (a) already-valid `subjectId` + `consumerId` + matching
   GSI2 values; (b) Package-A versioned RIS rows with verified issuer/subject
   provenance; (c) partial/mismatched/duplicate rows; (d) no trustworthy link.
   Keep category counts and pseudonymous references only in dry-run artifacts.
3. For (b), map only through a proven same-principal rule. `ownerKey`, actor,
   customer email/name, profile, or order payload alone are not identity proof.
   Unresolved/conflicting rows remain unindexed and DSAR status stays partial.
4. Before any separately approved write: issue a schema-versioned manifest,
   expected counts/hash, duplicate/conflict set, deterministic index values,
   idempotent conditional-update plan, throttling window, rollback snapshot,
   and before/after reconciliation. No TTL is backfilled.
5. For restore, export the complete independent ledger and key-version access
   evidence; normalize restored records to planner inputs using the matching
   pseudonym helpers; require no missing mappings/keys, conflicts or unresolved
   erasures. The planner remains non-mutating and `cutoverApproved=false`.

## Installer and live acceptance preparation

- RIS builder records Mays pin `db4f9e79980443de1cd3d5b688a33c0cf0eb771f`; the
  checked pinned source contains the existing `additional_environment` extension
  and forbids reserved `PRIVACY_*` overrides. This is compatible with current
  RIS-owned `ORDER_DISPATCH_QUEUE_URL` integration, not proof of Package B
  support. The pin's Terraform does not create Package B's ledger table/IAM/key
  wiring; B's Terraform changes live only on the separate Mays feature branch.
- Existing Mays live harness: `python -m unittest tests.test_privacy_e2e -v`.
  Required gates/config are in
  `MO-DSGVO-FINAL-VERIFICATION-02-LIVE-APPROVAL-REQUEST.md`: approved account,
  `eu-central-1`, disposable project/table, Active handler and exact
  `CodeSha256`, API URL, empty table/queues, two synthetic subjects/tokens,
  matching consumer/project, local internal token, cleanup approval and cost
  acceptance. Preflight verifies caller/account, handler artifact, table/queues
  and JWT `sub`; teardown verifies registered keys and empty table/queues.
  Current harness covers auth/scope, inspect/export, preview, execute/idempotent
  erase, retain, one-order anonymize, and missing-secret behavior only on a
  separate secret-absent stack (X13 otherwise skips).
- **Synthetic XRepo cases to prepare:** RIS retail and AgentOrder create using
  verified synthetic JWT; assert subject/consumer/GSI2 and spoof rejection;
  provider inspect/export finds only same principal/consumer; preview leaves
  storage unchanged; explicit execute acts only on registered synthetic rows;
  foreign subject/consumer isolation; legacy-unbound returns blocked/404;
  absent/invalid invoke authorization and timeout become blocked/unknown, never
  false success; result/retry preserves linkage; teardown checks exact registered
  keys and empty queues/table. Add persistent-ledger transaction/restore case
  only after Package B is integrated in an approved provider source. No test was
  run against AWS.

## Evidence executed for this acceptance review

- Exact pinned provider import check: `dispatch.py` and `result_envelope.py`
  import from the `db4f9e7` checkout.
- Exact pin, focused RIS AgentOrder E2E cases above: **2 PASS**.
- Existing Package B focused suites: ledger **8 PASS**, OrderService **75 PASS**,
  runtime/planner/Terraform contract **2 PASS**.
- Existing Package C focused suite: **8 PASS**.
- Existing Package A cross-repo report: **1 synthetic contract PASS** against
  Mays comparison baseline `80f340b`; not a pin or live test.
- No full suite, installer build/plan, AWS operation, live test, migration,
  restore, or cutover was run.
