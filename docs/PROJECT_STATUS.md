# Project Status — May's Orders

## RIS delegated-owner follow-up (2026-12-03; local, not activated)

On the full DSGVO candidate based at `0709a7e99c07dc3e69f5e1138fb97cfdc4f997b9`,
added the separate `POST /delegated/orders` SigV4 route, RS256 owner assertion
validation, exact IAM-principal-to-consumer binding, atomic order/idempotency
write, and hash-only erasure tombstone. Ordinary `POST /orders` remains
Cognito-JWT protected. Lambda regression: **600 passed**; deterministic ZIP
build passed (70,770 bytes, SHA-256
`26bef41399a9692433728a343a6005ff1e3d6ba776a7fc57fff39539aebd555d`). The
official XRepo runner was **BLOCKED** because the candidate checkout has local
edits and exact provenance requires a clean `0709a7e` checkout. A separate
process-isolated run of the exact 16-node allowlist against the modified source
passed **16/16**; this is not official provenance acceptance. The unfiltered
contract profile had 137 pass / 3 addition-agent return-shape failures outside
that allowlist. No pin activation, deployment, AWS mutation, or Main merge.
See the existing `docs/reports/MO-DSGVO-PROVIDER-CANDIDATE-CONSOLIDATION-02.md`
and `docs/reports/MO-RIS-MO-OWNER-IMPLEMENTATION-01.md` task follow-up sections.

## Current checkpoint (2026-12-03)

`MO-DSGVO-PROVIDER-CANDIDATE-CONSOLIDATION-02` is IN PROGRESS on
`feature/mo-privacy-provider-contract-01` at provider checkpoint `d97f985`. The existing `ae24b696` implementation
(persistent restore-safe ledger, opt-in Terraform/IAM wiring, complete
anonymization, retention calculator and Orders-Service builder contract) is
being consolidated with consumer-scope fix `18364b9`. Provider Lambda suite:
**591 passed**. Deterministic artifact: 66,089 bytes, SHA-256
`0e349d281e840f637d60a2fc9361ceb1c1c405a508d4dfae4ce3cccc009c071a`.
Provider Module Builder remediation is TESTED: **99/99** pass. Fixes address
custom-selection ledger variable mapping, privacy-secret exclusion from the
reusable Orders-Service contract, deterministic Cognito-backup rebuild, and
stale exact-count/whitespace-sensitive expectations. Lambda suite: **591/591**.
Candidate `lambda/dist/lambda.zip` is cross-platform LF-normalized: 65,631
bytes, SHA-256 `fb531413775a131745aa94aeb4d3029597783b4dfca1fd5880e7dd41057a2da4`.
Hosted Ubuntu run `47074575579` verified candidate provenance, generated-module
build/validation, and 19-module artifact, but found two Module Builder failures:
the Cognito-backup ZIP rebuild did not normalize Windows CRLF. The builder fix
line-ending regression alone was insufficient: Windows and Ubuntu set
different ZIP creator-platform metadata. Cognito backup ZIP now pins creator
metadata, uses stored entries, and normalizes line endings; artifact is 12,855 bytes, SHA-256
`785d4bdff914e551620c7b5de95077cfe80e5c3be853fe8fb5897968796f6a83`. On the
clean Orders source, Module Builder **99/99 PASS**, Lambda **593/593 PASS**,
artifact-integrity **9/9 PASS**. Exact-HEAD Ubuntu candidate gate remains
BLOCKED pending a clean rerun.
RIS exact-candidate XRepo Contract/E2E pass, but candidate full `UPGRADE_GATE`
and supported Ubuntu run remain pending; no acceptance claim. All ledger and
transport gates remain default-off.
No AWS/Terraform mutation, deployment, erasure activation, tag, or Main merge.
See `docs/reports/MO-DSGVO-PROVIDER-CANDIDATE-CONSOLIDATION-02.md`.

> **Single Source of Truth für den Entwicklungsstand.**
> Nach jedem Checkpoint aktualisieren. Fachliche Entscheidungen liegen in den
> jeweiligen Bereichs-Dokumenten (`requirements/`, `architecture/`, `api/`, …).

## Aktueller Stand (zuletzt aktualisiert: 2026-11-23)

```text
May's Orders — AWS Serverless Order Management System
──────────────────────────────────────────────────────

Current Phase:
RC4 v0.6.0-rc.1 — released; post-release feature MO-ORDER-DESCRIPTION-01
integrated into `main` (no deployment)

Current Feature:
MO-ORDER-DESCRIPTION-01 (F012) — additives optionales `orderDescription`

Current Task:
MO-ORDER-DESCRIPTION-01 — implementiert/getestet/verifiziert und in `main`
integriert (Fast-Forward 12d8963, Review-Cherry-Pick 0ef73db, Evidence 0fc8972);
kein Deployment. Zusätzlich WIKI-CONSISTENCY-01: `docs/wiki/` geprüft und
menschenlesbar erweitert.

Hinweis Release:
v0.6.0-rc.1 ist als RC4-Release-Label freigegeben. Deployment-/Teststack-Version
bleibt 0.2.0; Installer und Module Builder bleiben 0.1.0. Der AWS-Development-
Lifecycle (58 create, Live-E2E, 58 destroy, State 0) ist verifiziert. Produktion,
P00-G Retention und produktive Secret-/KMS-Aktivierung bleiben BLOCKED.
Historisch: letzter tatsaechlicher Tag ist v0.5.0-rc.2; v0.5.0-rc.3 wurde nie
getaggt.

RC.3 Status (historisch):
[x] P00 Git-Baseline, P01 Merge-Readiness, P02 Merge nach main
[x] P03 Release-Baseline / Builder-Inventar / Gate-Matrix
[x] P04 Builder-Verifikation (90/90 Builder, 76/76 Lambda, 81/81 Installer, validate PASS)
[x] P05/P06 RIS-Evidence: F-03 RESOLVED, IAM-Portabilitaet im Fremdkonto belegt
[x] P07/P08 Packaging: Dossier (MD+PDF, 5 S. A4), Release Notes, Changelog, Gate-Report
[!] v0.5.0-rc.3: Dokumentationsstand, kein Git-Tag
[!] Produktionsfreigabe: BLOCKED (Privacy/Secret-Management; F-01 als Betriebsfrage)

RC4 v0.6.0-rc.1 Status:
[x] Q-12 Release-Label APPROVED
[x] AWS-Development-Lifecycle: 58 create, Live-E2E, 58 destroy, State 0
[x] Lokale Regression: Lambda 440 / Installer 674+1 Skip / Builder 129 /
    Policy 23 / E2E 36 (5 Skip) / Seed 28
[x] Release-Dokumentation aktualisiert
[x] Annotierter Tag v0.6.0-rc.1 auf Release-Commit 5bc154e
[x] Release-Branch und Tag veröffentlicht
[x] GitHub Pre-Release veröffentlicht
[x] README und PDF veröffentlicht
[x] Main-Merge abgeschlossen (82f7ae1)
[x] Main-Push abgeschlossen
[!] Produktivdeployment: NICHT durchgeführt

Current Checkpoint:
main 0fc8972 — RC4 v0.6.0-rc.1 released; feature `MO-ORDER-DESCRIPTION-01`
(F012) integrated into `main` (Fast-Forward 12d8963, review cherry-pick 0ef73db,
evidence 0fc8972); no deployment
→ MO-ORDER-DESCRIPTION-01: additives optionales `orderDescription` (max. 1.024
  Zeichen nach Trim) in Modell/Validierung/Persistenz/POST/GET; Privacy-Inspect,
  -Export und ANONYMIZE berücksichtigen das Feld; Altbestand unverändert;
  nicht in der kompakten GET /orders-Projektion
→ Regression: Lambda 456/456 (Baseline 440), Installer 81, Builder 129,
  Seed 28 PASS; ZIP reproduzierbar (sha256 117299c9…)
→ MO-ORDER-DESCRIPTION-02: Controlled Merge Review READY (konfliktfreier
  Fast-Forward, keine Terraform-/CI-/RIS-Änderung, ZIP byte-identisch)
→ MO-ORDER-DESCRIPTION-03: in `main` integriert; D8-Pipeline weiterhin nur
  Source-Fail (Bucket fehlt), kein Build/Plan/Deploy; `directAWSGit` nicht
  getriggert; keine AWS/Terraform/RIS-Mutation
→ Dokumentations-Konsistenzabgleich 2026-11-24: PROJECT_STATUS, F012, Changelog,
  ADR-Nachtrag, Phase-1-Modell, Schema-Datum, Test-Results, API-Testfälle,
  Roadmap und Auditlog nachgezogen
→ Wiki-Konsistenz 2026-11-25: `docs/wiki/**` gegen Code/Tests/Reports geprüft;
  Dokumentationsportal (11), FAQ (12), Glossar, Kurz-Erklärungen, Release-Bilder,
  Privacy-Grenzen und CI/CD-Lage ergänzt; Wiki-Pflege in AGENTS verankert; keine
  Code-/AWS-/Terraform-/RIS-Mutation
→ CI-Audit 2026-11-25: Re-Runs nach GitHub-Incident grün (CodeQL 143/143 +
  SARIF-Upload complete; Dependency/Security Gate success); separater
  Dependency-Scanner-Fehlalarm `time ~> 0.11`/Lock 0.14.2 dokumentiert (Fix offen)
→ Q-12 APPROVED: v0.6.0-rc.1; Tag v0.6.0-rc.1 → Release-Commit 5bc154e
→ GitHub Release-Paket: README, Release Notes, Hero-Bild und PDF veröffentlicht
→ Main-Merge: 82f7ae1 (Eltern f597d14 + 76f7b3b); Main-Push abgeschlossen
→ Main-Historie enthält zusätzlich autorisierte Release-Dokumente:
  RELEASE-v0.6.0-rc.1.md/.pdf und Hero-Bild
→ Kanonische Release-Dateien sind erhalten; Post-Tag-/Post-Merge-Status
  wird in Release Notes und PROJECT_STATUS geführt
→ Kein Produktivdeployment, keine Retention-Aktivierung, kein RIS-Rollout
→ Kanonische Roadmap: docs/roadmap/ROADMAP.md; Future-Extensions historisch
→ MO-RELEASE-DIRECTORY-FIX-02: sechs interne Dokumente nach docs/adr/,
  docs/reports/ und docs/roadmap/ verschoben; historische Altpfade dokumentiert
→ AWS dev lifecycle: mays-orders-rc4 @ 0.2.0; 58 create, live E2E PASS, 58 destroy,
  Terraform state 0; pre-existing mays-orders-rc4-test stack untouched
→ Git consolidation inventory: canonical `.git` in Mays-Orders-AWS; 15 clean
  project worktrees + 5 /tmp worktrees + 1 non-Git snapshot; RC4 HEAD 720e458
  reachable via release/rc4-integration
→ MO-GIT-CONSOLIDATION-02: 18 worktrees regular entfernt (kein --force);
  nur Mays-Orders-AWS + Mays-Orders-AWS-rc4-integration verbleiben; Branches/Tags
  unverändert; RC4 720e458 erreichbar
→ MO-RC4-PUBLISH-01: release/rc4-integration nach exakter Zählung von 99
  Commits gepusht; Upstream gesetzt, Remote-Tip e73cd8a; main unverändert
→ P00-B merge e71f3ed; P00-C e743170 + 442d296; P00-D 3d32738 + 21ff5d3
→ P00-E merge 3b0de2f (parents 2dbbd3f + 44c3900); feature a6667ec + 44c3900
→ P00-F rotation/revocation: dad5b16
→ Installer stabilization: 7a72c46 + 85ef5fb
→ Builder/P00-H: cc6ab71; Lambda artifact ed17c12
→ Final merge: 0620044 (parents 51df736 + 85ef5fb)
→ P00-D Review-05 docs: c0d8d719
→ Q-11 P00-D contract APPROVED; APP_MANAGED HMAC foundation integrated,
  default-off; production key transport/P00-F rotation open
→ P00-D tests: 429 Lambda / 667 Installer + 1 live deferred + 1 harness failure /
  128 Builder / 32 E2E; ZIP b70e5c94…
→ P00-E-SIMPLE-01: `feature/mo-rc4-p00-e-simple` @ a6667ec; minimal
  AWS_MANAGED Secret-Container, count-gated IAM/Lambda, optional externer CMK;
  default-off; kein Secret-Wert, kein KMS-Key, kein Plan/Apply
→ P00-E-INTEGRATION-02: merge 3b0de2f; lokal integriert, Verifikation
  INCOMPLETE (2 bekannte Installer-Harness-Failures + 1 Live-Test deferred;
  erster Full-Lauf inkludierte den Live-Test einmal read-only/STS — Deviation)
→ P00-E Post-Merge: 429 Lambda / 128 Builder / 23 Policy-Gate / 36 E2E
  (5 skipped) / 28 Seed / terraform fmt+init+validate PASS; kein Plan/Apply
→ MO-RC4-FINAL-01: 440 Lambda / 674 Installer (1 skipped) / 129 Builder /
  23 Policy / 36 E2E (5 skipped) / 28 Seed / Terraform validate PASS
→ AWS Post-Deploy: 4/4 Live-E2E PASS; 36 E2E gesamt OK (1 Privacy-Live-Skip);
  Testbenutzer angelegt/getestet/gelöscht; 58 Ressourcen destroyed; State 0
→ Lambda ZIP 46.929 B, SHA-256 20f4bab5…; zwei Builds byte-identisch
→ P00-F: APP_MANAGED Rotation/Revocation default-off lokal implementiert;
  P00-G: Retention/TTL wegen Q-05/Q-06/Q-07/Q-14 sicher deaktiviert
→ P00-C-M01/F-01/F-03: verified fixed; F-09 integriert; F-02/F-04/F-05/F-06/
  F-08/F-10/F-11 offen
→ Eine AWS_MANAGED/APP_MANAGED-Produktionsaktivierung ist nicht freigegeben
→ DDB/SQS-CMK, Secret-Value-Provisionierung, Terraform Plan/Apply und
  AWS-Live-Verifikation offen
→ Verlauf: feature/lambda-python-cleanup (T011-04-CLEANUP) → Recovery T011-06 → T011-07 Review → Seed T011-10 → Monitoring T011-11
→ P02I-E1B: Cognito-Backup-Bucket projektgebunden benannt (Default-Name unverändert), Workspace fail-closed,
  Destroy-Plan mit Projektkontext, Backup-IAM nutzt Bucket-ARN statt Namensrekonstruktion
→ P02I-E2B: Installer `plan --remote` (S3-Backend, explizite Identität, `-input=false`), Plan-Manifest
  (sha256 + Account/Projekt/Region/Workspace/Backend), Recovery-Flags explizit false, Cleanup-Vertrag
→ RC4-Lifecycle-Test (2026-11-02): Apply 58 Ressourcen, E2E 9/9 PASS, Policy-Gate- und Timeout-Fix,
  Destroy 58/58, RC4-State entfernt; Main-Integration offen (Pipeline-Sicherheitsgate)

AWS Resources:
NONE

Application Code:
IMPLEMENTED und in `main` integriert (Lambda-Handler Python 3.14, `lambda/src/*.py`)
— NICHT deployed (kein apply)
Node.js/TypeScript T011-04: historische Baseline, aus aktivem Repo entfernt (Cleanup T011-04-CLEANUP; via Git `449cdd7` nachvollziehbar)

Terraform:
DynamoDB (T011-02) + IAM (T011-03) + Lambda (T011-04, runtime python3.14) + Cognito (T011-05) + API GW (T011-06) konfiguriert
+ DynamoDB Demo-Seed opt-in (T011-10: variable seed_example_data=false, terraform_data.seed_orders; 50 Demo-Orders)
+ CloudWatch Monitoring IaC (T011-11: Dashboard, 6 Alarme, Log-Retention 7 Tage — terraform/monitoring.tf; kein apply)
+ CloudTrail Audit Layer IaC (T011: Trail + S3-Log-Bucket, SSE-S3, Public-Access-Block, Bucket-Policy — module.cloudtrail; security/cloudtrail-design.md; kein apply)

Authentication:
CONFIGURED (Terraform T011-05 — Pool, Client, Gruppe `staff`) — NOT CREATED (kein apply)

API Gateway:
CONFIGURED (Terraform T011-06 — HTTP API V2, vier Routen, JWT Authorizer) — NOT CREATED (kein apply)

Lambda:
CONFIGURED (Terraform + Python-3.14-Code) — NOT CREATED (kein apply)

DynamoDB:
CONFIGURED (Terraform) — NOT CREATED (kein apply)
Seed: 50 Demo-Orders vorbereitet (database/seed/orders_seed_demo_50.json, version=1, isTestData=true) — NICHT importiert (opt-in seed_example_data, kein apply); 1.000er-Seed optional (orders_seed_1000.jsonl)

IAM:
CONFIGURED (Terraform) — NOT CREATED (kein apply)

Cognito Authentication:
CONFIGURED (Terraform T011-05) — NOT CREATED (kein apply)

CloudWatch Monitoring:
IMPLEMENTED (IaC T011-11: Dashboard + 6 Alarme + Log-Retention 7 Tage, terraform/monitoring.tf) — NOT CREATED (kein apply; Live-Test übernächste Woche)

CloudTrail Audit Layer (T011):
IMPLEMENTED (IaC: module.cloudtrail — Trail + S3-Log-Bucket, SSE-S3, Public-Access-Block, Bucket-Policy; security/cloudtrail-design.md) — NOT CREATED (kein apply)

Tests:
Terraform init/validate PASS (T011-01…T011-06, T011-11; AWS-Provider ~> 6.0 / 6.60.0);
terraform plan RUN (T011-07): 16 to add, 0 to change, 0 to destroy — EXPECTED/CLEAN;
terraform plan (T011-10): default 16 add; `-var="seed_example_data=true"` → 17 add (nur Seed-Ressource);
terraform plan (T011-11): default 24 add (16 + 8 Monitoring: 1 Dashboard, 6 Alarme, 1 Log-Group);
  `-var="monitoring_enabled=false"` → 16 add; `-var="dashboard_enabled=false"` → 23 add;
Python unittest 49/49 → 51/51 PASS (Lambda) · compileall PASS · ZIP-Build/Integrität PASS;
Seed-Tests 28/28 PASS (scripts/tests; TEST 1-10 + Normalisierung + dry-run + Delete-Range + Demo 50);
Seed-Data-Schema-Prüfung PASS (1.000 Zeilen);
Node-Baseline: entfernt (Cleanup T011-04-CLEANUP; historisch via Git `449cdd7`)
```

## Verlauf der Checkpoints

| Checkpoint | Commit | Inhalt | Push | Status |
|------------|--------|--------|------|--------|
| W1-S1 | `4515029` | Woche-1-Analyse (Requirements, Architektur, Lifecycle, API, DB, Security, Cost, Strategien) + Merge `origin/main` (LICENSE) | SUCCESS | COMPLETE |
| DOC-TRANSFER | `2a89e73` | Dokumentationsübernahme nach Mays-Jobsearch-Muster (Projektakte, Features, Weekly Reports) | SUCCESS | COMPLETE |
| DOC-STATUS | `729ae73` | Statusnachzug Checkpoint `2a89e73` in Status/Changelog/Reports | SUCCESS | COMPLETE |
| DOC-CORRECTION | `4a0a6e7` + `7c12fc0` | Korrektur Review-Inkonsistenzen (Checkpoint 729ae73 als aktuell, WEEK-1 COMPLETE, Commit-/Push-Regel vereinheitlicht) + Statusnachzug | SUCCESS | COMPLETE |
| WORKFLOW-RULE | `7f37340` | Persistent Feature Progress & Crash-Recovery-Regel in Projektakte verankert | SUCCESS | COMPLETE |
| W2-T011-01 | `67f02a3` | F011/T011-01 Terraform-Grundgerüst (main/variables/outputs/README) + `init`/`validate` PASS | SUCCESS | COMPLETE |
| W2-T011-02 | `5d291bd` | F011/T011-02 DynamoDB-Tabelle + GSI1 (PK `pk`/`sk`, GSI1, On-Demand, Outputs) + `init`/`validate` PASS | SUCCESS | COMPLETE |
| W2-PROV-UPGRADE | `fc89aef` | AWS-Provider `~> 5.0` → `~> 6.0` (6.60.0), GSI1 auf `key_schema`-Syntax + `validate` PASS | SUCCESS | COMPLETE |
| W2-T011-03 | `21ed0f4` | F011/T011-03 IAM Lambda Execution Role + Least-Privilege Policy (DynamoDB Tabelle+GSI1, Logs) + `validate` PASS | SUCCESS | COMPLETE |
| W2-DIAG-COMPAT | `a4061e0` (+`6976bd0`) | Provider 6.x Compatibility & Toolchain Verification: Schema autoritativ (CLI 6.60.0), 5.100.0-Altlast bereinigt, `validate` PASS, Checkpoint-Nachzug | SUCCESS | COMPLETE |
| W2-DIAG-FINAL | `e1fd58b` | Final Diagnostic: VS Code/terraform-ls stale 5.100.0-Schema belegt (LSP-Test: SchemaModuleValidation/ReferenceValidation err=nil, `key_schema` in Completion; Root Cause: GSI-`key_schema` ab Provider 6.29.0) | SUCCESS | COMPLETE |
| W2-T011-04 | `449cdd7` | F011/T011-04 Lambda Order Handler (TypeScript, nodejs22.x, Zip-Build `dist/lambda.zip`, Execution Role T011-03, AP1..AP4) + Vitest 45/45 + init/validate PASS | SUCCESS | COMPLETE |
| W2-LAMBDA-PY-314 | `64130a9` (Branch `feature/lambda-python-314`) | Lambda-Migration auf Python 3.14: Handler funktional portiert (AP1..AP4), boto3 (Runtime), ZIP-Build `build_zip.py`, unittest 49/49, `runtime = "python3.14"`, Terraform fmt/init/validate PASS; Node-Baseline bleibt | SUCCESS | COMPLETE |
| W2-PY314-INTEGRATION | `20bfb05` | Python-3.14-Migration nach `main` integriert (`merge --no-ff` von `feature/lambda-python-314`) — Pflicht-Voraussetzung für T011-05; Branch bleibt erhalten | SUCCESS | COMPLETE |
| W2-T011-05 | `be79c5f` (Branch `feature/cognito`) | F011/T011-05 Cognito: User Pool (`mays-orders-users`), App Client (`mays-orders-client`, USER_PASSWORD_AUTH + Refresh, Public Client), Gruppe `staff` (`aws_cognito_user_group`) + Outputs; `fmt`/`init`/`validate` PASS, diff-check PASS, Secret-Audit PASS; gemerged nach main (`dd9bb58`) | SUCCESS | COMPLETE |
| W2-T011-06 | `9a332bf` (Branch `feature/http-api`) | F011/T011-06 HTTP API V2 (`mays-orders-api`) + `$default`-Stage (auto_deploy) + JWT-Authorizer (Cognito: Issuer aus `users.endpoint`, Audience = Client-ID) + Integration (AWS_PROXY, Payload 2.0) + 4 Routen (alle JWT) + Invoke-Permission (nur API GW); `fmt`/`init`/`validate` PASS, diff-check PASS, Secret-Audit PASS; gemerged nach main (`8a85b5e`) | SUCCESS | COMPLETE |
| W2-T011-04-CLEANUP | Cleanup (Branch `feature/lambda-python-cleanup`) | Node.js/TypeScript-Baseline (T011-04) aus aktivem Lambda-Projekt entfernt (`lambda/src/*.ts`, `tests/*.test.ts`, `package.json`, `package-lock.json`, `tsconfig.json`, `vitest.config.ts`; lokal `node_modules/`, `dist/index.js`); Python 3.14 bleibt aktiv; Baseline via Git `449cdd7`; Tests/Build/Terraform-Validation PASS; gemerged nach main | SUCCESS | COMPLETE |
| W2-T011-07 | `…` (Branch `feature/t011-07-plan-review`) | F011/T011-07 Terraform validate + plan (Review, read-only): `fmt -check`/`init`/`validate` PASS; `plan` RUN — **16 to add, 0 to change, 0 to destroy**, exakt die dokumentierten Ressourcen, Klassifikation **A) EXPECTED/CLEAN**, keine unexpected changes/REPLACE, keine Discrepancies; Secret-Audit PASS; **kein apply**; Report `T011-07-TERRAFORM-PLAN-REVIEW.md`; gemerged nach main | SUCCESS | COMPLETE |
| W2-T011-10 | `df046bc`/`e7347c6` (Branch `feature/dynamodb-seed-finalization`) | F011/T011-10 Demo-Seed-Finalisierung: 50 Demo-Orders `database/seed/orders_seed_demo_50.json` (Storage-Modell-konform: `version=1`, `isTestData=true`, `lineTotal`), Importer `scripts/seed_orders.py` (JSON+JSONL, minimale Normalisierung, boto3-**resource**-API → Marshalling wie Produktivpfad, idempotent), Cleanup `scripts/delete_seed_orders.py` (nur Demo-Keys mit `isTestData=true`), Terraform `seed_example_data=false` + `terraform_data.seed_orders` (Trigger = Seed-Datei-SHA256); Tests Seed 28/28 + Lambda 51/51 PASS, `fmt`/`init`/`validate` PASS, `plan` default **16 add** / `seed_example_data=true` **17 add** (nur Seed-Ressource, keine Replaces/Deletes); `version` als reguläres Order-Feld bestätigt, `isTestData` nur Seed-Marker (aus API-Antworten gestrippt); **kein apply**; Report `DYNAMODB-SEED-DEMO-50.md` | SUCCESS | COMPLETE |
| W2-T011-11 | `…` (Branch `feature/t011-11-cloudwatch-monitoring`) | F011/T011-11 CloudWatch Monitoring as Code: `terraform/monitoring.tf` (Dashboard `mays-orders-overview` mit SYSTEM HEALTH/ORDER OPERATIONS/ERROR ANALYSIS; 6 Alarme `api-5xx`, `api-4xx`, `lambda-errors`, `lambda-duration`, `lambda-throttles`, `dynamodb-throttled`; Lambda-Log-Group Retention 7 Tage) + Monitoring-Variablen (`monitoring_enabled`, `dashboard_enabled`, `log_retention_days`, Alarm-Schwellwerte als „Initial threshold / starting value"): nur echte AWS-Namespaces (ApiGateway/Lambda/DynamoDB), Business-Metriken als GAP/PLANNED dokumentiert, kein SNS; `fmt`/`init`/`validate` PASS, `plan` default **24 add** (16+8), Toggles **16/23 add**, keine Replaces/Deletes, bestehende Infrastruktur unverändert; **kein apply**; Report `T011-11-CLOUDWATCH-MONITORING.md` | SUCCESS | COMPLETE |
## Phase-Level-Übersicht

| Bereich | Design | Implementierung | Tests | Live-Verifizierung |
|---------|--------|-----------------|-------|--------------------|
| Requirements | ✅ COMPLETE | – | – | – |
| Order Lifecycle / State Machine | ✅ COMPLETE | ⏳ PLANNED (W2/3) | ⏳ PLANNED | ⏳ PLANNED |
| API Design | ✅ COMPLETE | ⏳ PLANNED (W2) | ⏳ PLANNED | ⏳ PLANNED |
| DynamoDB | ✅ COMPLETE | 🟡 IMPLEMENTED (Terraform T011-02, kein apply) | ⏳ PLANNED | ⏳ PLANNED |
| Cognito Authentication | ✅ COMPLETE | 🟡 IMPLEMENTED (Terraform T011-05, kein apply) | ⏳ PLANNED | ⏳ PLANNED |
| IAM / Security | ✅ COMPLETE | 🟡 IMPLEMENTED (Terraform T011-03, kein apply) | ⏳ PLANNED | ⏳ PLANNED |
| API Gateway (HTTP API) | ✅ COMPLETE | 🟡 IMPLEMENTED (Terraform T011-06, kein apply) | ⏳ PLANNED | ⏳ PLANNED |
| CloudWatch Monitoring | ✅ COMPLETE | 🟡 IMPLEMENTED (IaC T011-11, kein apply) | ⏳ PLANNED (übernächste Woche) | ⏳ PLANNED |
| Terraform | ✅ COMPLETE (Design) | 🔵 IN PROGRESS (T011-06 HTTP API konfiguriert; T011-07 plan-validiert — 16 Ressourcen; T011-10 Seed opt-in vorbereitet; T011-11 Monitoring IaC; apply ausstehend) | ⏳ PLANNED | ⏳ PLANNED |
| Skalierung / Kosten / Well-Architected | ⏳ PLANNED (W4) | – | – | – |

## Feature-Status

| Feature | Status | Details |
|---------|--------|---------|
| F001 — Project Foundation | ✅ COMPLETE | Woche-1-Analyse, Docs, Git-Setup |
| F002 — Cognito Authentication | 🟡 DESIGNED | T002-01…03 COMPLETE (Terraform, via F011/T011-05); Design: `security/authentication-decision.md` |
| F003 — API Gateway | 🟡 DESIGNED | T003-01…06 COMPLETE (Terraform, via F011/T011-06); Design: `architecture/architecture-decisions.md` (ADR-004) |
| F004 — Order Creation | ⏳ PLANNED | Design: `api/endpoints.md`, `database/access-patterns.md` |
| F005 — Order Retrieval | ⏳ PLANNED | Design: `api/endpoints.md` |
| F006 — Order Listing | ⏳ PLANNED | Design: `database/access-patterns.md` (GSI1) |
| F007 — Status Transition | ⏳ PLANNED | Design: `order-lifecycle/transition-rules.md` |
| F008 — Concurrent Update Protection | ⏳ PLANNED | Design: `reliability/consistency-and-failure-handling.md` |
| F009 — IAM / Security | ⏳ PLANNED | Design: `security/iam-design.md` |
| F010 — CloudWatch Monitoring | 🟡 IMPLEMENTED (IaC T011-11, kein apply) | Design: `monitoring/monitoring-design.md`; Dashboard/Alarme/Log-Retention als Terraform beschrieben; Live-Test übernächste Woche |
| F011 — Terraform Infrastructure | 🔵 IN PROGRESS | T011-01 ✅ · T011-02 ✅ · T011-03 ✅ · T011-04 ✅ (+ Cleanup) · T011-05 ✅ · T011-06 ✅ · T011-07 ✅ (plan: 16 add, 0 change, 0 destroy) · T011-10 ✅ (Testdaten-Seed, opt-in) · T011-11 ✅ (CloudWatch Monitoring IaC, plan: 24 add). Design: `terraform/README.md` |

Detaillierte Feature-Dokumentation: `docs/features/`.

## Status-Konvention

| Status | Bedeutung |
|--------|-----------|
| ✅ COMPLETE | Design/Implementierung abgeschlossen, gepusht |
| ⏳ PLANNED | Geplant, noch nicht begonnen |
| 🔵 IN PROGRESS | Begonnen, Checkpoint offen |
| 🟡 DESIGNED | Design dokumentiert, Implementierung offen |
| 🚧 BLOCKED | Hindernis, Ursache im Report dokumentiert |
| ⚪ NOT VERIFIED | Implementiert, nicht (live) geprüft |

## Recovery-Einstieg

```
git HEAD
   ↓
docs/PROJECT_STATUS.md      (dieses Dokument — aktueller Gesamtstand)
   ↓
docs/reports/WEEK-NN.md     (Wochenreport)
   ↓
docs/features/README.md     (Feature-Index)
   ↓
Aktive Feature-Doku         (docs/features/FXXX-*.md — laufender Arbeitsstand,
   ↓                         Current Task, Changes, Tests, Next Step)
docs/reports/recovery-checkpoint-strategy.md
```

> Der semantische Arbeitsstand eines aktiven Features steht in der Feature-Dokumentation —
> nicht im Chatverlauf. Template: `docs/features/_progress-template.md`.
