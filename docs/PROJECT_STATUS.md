# Project Status — May's Orders

## RIS–Mays DSGVO evidence reconciliation 09 (2026-11-30)

- Consolidated candidate code baseline is `dc4d4a3` (latest documentation-only
  checkpoint `8af486e`); active RIS pin remains
  `db4f9e79980443de1cd3d5b688a33c0cf0eb771f`. They are separate evidence
  baselines. Provider native inspect/export/erase actions exist at the active
  pin; the persistent HMAC ledger and expanded anonymization exist only in
  the consolidated candidate and remain default-off without approved
  retention.
- Mays candidate post-revert Lambda suite: **587 passed**. Existing provider
  test source includes `test_order_service.py` privacy inspect/export/erase,
  `test_index.py`, and `test_ownership.py`. Exact-pin RIS XREPO: **134 passed,
  0 failed/skipped, 4 subtests**; this is RIS XRepo evidence, not a Mays
  source-suite result.
- Temporary `RIS-MO-OWNER/1` implementation and its earlier evidence are
  withdrawn/not current. No replacement route or provider functionality was
  implemented. Separate documentation handoffs CR-MO-DSGVO-09A/09B are in
  `docs/reports/MO-RIS-DSGVO-INTEGRATION-05-CANDIDATE.md`.

## RIS-MO-OWNER/1 withdrawal from consolidation branch (2026-11-30)

- The newly developed Mays-side `POST /delegated/orders` / RIS-MO-OWNER/1
  feature was reverted from this consolidation branch in commits `9adb2fe`,
  `5a55a05`, and `83e6c00`. The branch retains the pre-existing consolidated
  Mays extensions; it was not deleted or rewritten.
- The pinned integration provider remains
  `db4f9e79980443de1cd3d5b688a33c0cf0eb771f`; historical integration evidence
  and that pin were not modified. RIS repository/branch was not changed.
- Historical owner-assertion implementation/test evidence is retained at
  `docs/reports/MO-RIS-MO-OWNER-IMPLEMENTATION-01.md`, explicitly marked
  **WITHDRAWN / NOT CURRENT** and not evidence for this branch's current code.
- No replacement provider functionality was implemented. Any future provider
  requirement must be submitted as a separate change request to the independent
  Mays-Orders development stream.

## DSGVO Implementation 03 — Package B checkpoint (2026-11-30)

- Mays Package B lokal implementiert auf `feature/mo-dsgvo-final-verification-01`:
  atomare Order-/Ledger-Transaktionen, HMAC-pseudonyme Event-Referenzen,
  deterministische Retry-Keys und fail-closed Erasure ohne Ledger.
- Fokusnachweise: Ledger **8 PASS**, OrderService **75 PASS**, Runtime-/Restore-
  Vertrags-/Terraform-Statikprüfung **2 PASS**, Lambda `compileall` PASS, Terraform fmt/validate
  PASS. Keine AWS-/Backend-Operation, kein Plan, kein Deployment.
- Terraform-Ledger, IAM und Lambda-Wiring bleiben `erasure_ledger_enabled=false`;
  keine TTL oder Retention-Frist. Persistenz-/Key-Retention und Restore-Export/
  Ausführung benötigen weitere Freigabe und Implementierung.
- Evidenz: `docs/reports/MO-RIS-DSGVO-IMPLEMENTATION-03-PACKAGE-B.md`;
  Feature-Fortschritt: `docs/features/MO-RIS-DSGVO-IMPLEMENTATION-03-PACKAGE-B.md`.

## DSGVO Implementation 03 — unabhängige Arbeitspakete

- Package A ist auf RIS-Follow-on-Branch `feature/ris-mo-dsgvo-owner-subject-03`
  als `dec6fdb519f9c6798b855c7b74c8ff00bbc81572` gemeldet; synthetische
  Cross-Repo-Tests **41 PASS**, ein separates AgentOrder-E2E-Limit ist berichtet.
  Noch nicht in diesen Mays-Branch integriert oder unabhängig reviewed.
- Package C ist auf `feature/mo-retention-policy-03` als
  `f1e3c018aea069779ea450d1b4bc09ced4e72191` gemeldet; fokussiert **8 PASS**;
  lokaler Calculator, nicht aktive Löschung. Noch nicht integriert/reviewed.
- RIS-Pin bleibt `db4f9e79980443de1cd3d5b688a33c0cf0eb771f`; keine Main-Merges,
  AWS-Mutationen oder Deployments.

## Datenschutz-Prüfcheckpoint 2026-11-30 — Verification 02

- Ausgangs-HEAD `f27f1bc`; Branch `feature/mo-dsgvo-final-verification-01` weiterverwendet.
- Restore-Planer verlangt getrennte Quell-/Restore-Tabelle plus explizite
  App-/Worker-Detachment-Atteste; gezielte Suite **51 PASS**. Keine AWS- oder
  Restore-Ausführung. Persistenter unabhängiger Erasure-Ledger fehlt weiterhin;
  Restore-feste Löschung/Cutover bleiben **BLOCKED**.
- Retention-Empfehlungen in `docs/security/ORDER-ERASURE-RETENTION-DECISIONS.md`
  Abschnitt 7; keine Owner-/Legal-Entscheidung oder Frist wurde gesetzt.
- RIS-Pin `db4f9e79980443de1cd3d5b688a33c0cf0eb771f` unverändert. RIS schreibt
  issuer-scoped Owner/GSI3, nicht MO-`subjectId`/GSI2; Datenschutz-Lookup bleibt
  inkompatibel ohne versioniertes vertrauenswürdiges Mapping.
- Live-Approval-Vorlage erstellt; keine Freigabe/Stackwerte vorhanden, keine
  AWS-Aufrufe. PR #20 bleibt OPEN/DRAFT/CLEAN und ist Installer-Evidence, nicht
  Privacy-Evidence. Keine Merge-/Deployment-Freigabe.
- Bericht: `docs/reports/MO-DSGVO-FINAL-VERIFICATION-02.md`.

## Datenschutz-Prüfcheckpoint 01 — 2026-11-30

- `MO-DSGVO-FINAL-VERIFICATION-01`: Prüfbranch basiert auf main
  `e9e2926681f133b877c069903aff6c8aae6fae8c`; Matrix:
  `docs/reports/MO-DSGVO-FINAL-VERIFICATION-01.md`.
- Lambda `compileall` PASS; Lambda **460/460**, Privacy-Harness **16/16** PASS.
  Opt-in Live-E2E sicher blockiert/übersprungen (0 Live-Tests; Voraussetzungen
  und konkrete Freigaben fehlen). Keine AWS-Aufrufe oder Mutationen.
- Gezielte Fehlerlog-Redaktion und synthetische Regression ergänzt; keine
  Privacy-/Auth-Semantik geändert. Technische Gesamt-/Cross-Repo-Abnahme bleibt
  **BLOCKED**: aktuelle Live-Evidence, Retention-Entscheidung, Restore-Ledger,
  RIS Subject/Consumer-Bindung und Jobsearch-Evidence fehlen.
- RIS-Pin bleibt `db4f9e79980443de1cd3d5b688a33c0cf0eb771f`; Mays-Orders PR #20
  bleibt offen und ungemergt. Keine Deployment-/Merge-Freigabe.

> **Single Source of Truth für den Entwicklungsstand.**
> Nach jedem Checkpoint aktualisieren. Fachliche Entscheidungen liegen in den
> jeweiligen Bereichs-Dokumenten (`requirements/`, `architecture/`, `api/`, …).

## Aktueller Stand (zuletzt aktualisiert: 2026-11-28)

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
→ GitHub-Security-Baseline 2026-11-28: MO-GH-SEC-01 auditiert; 257 offene
  Code-Scanning-Alerts (3 high), `main` ohne Protection/Rulesets, Security Gate
  echo-only, Dependency-Detector-`~>`/Latest-/Lock-Defekte, Actions-Tags statt
  SHA; WPs 02–10 definiert; keine Code-/AWS-/Terraform-/RIS-Mutation
→ Dependency/SARIF-Remediation 2026-11-28: MO-GH-SEC-04 lokal verifiziert
  (`dd5ff62`/`1534a98`/`e2bfe88`): Terraform-`~>`/SemVer/combined Constraints,
  Lock-basierte Declared-/Locked-/Latest-/Compatible-Auflösung mit
  Drift/Missing/Violation/Registry-Fehler, repository-relative SARIF-URIs,
  stabile Rule-IDs/Fingerprints, `dependency-check`-Kategorie, keine
  `CURRENT`-Findings; 33 fokussierte + 691 Installer + 456 Lambda + 129
  Builder + 28 Seed + 32 Harness PASS; #296/#298-Auto-Resolution vorbereitet,
  GitHub-Scan-Verifikation PENDING; AWS-Constraint-Drift (`>=6.0` vs.
  `~>6.0`) bleibt separater Reconcile-Task; keine Dependency-/Workflow-/
  AWS-/Terraform-/Alert-Änderung
→ CI-Orchestrierung 2026-11-28: MO-GH-SEC-02 lokal verifiziert

→ MO-GH-SEC-02A 2026-11-28: kontrollierter GitHub‑Security‑Verification‑Entwurf
PR #2 geöffnet (draft) gegen `main`; Verifikation läuft (Run ID
`46131208709`); erwartete Ergebnisse siehe

→ MO-GH-SEC-03 2026-11-28: Security Gate Policy definiert und
→ MO-GH-SEC-03A 2026-11-28: Implementation & Verification
→ MO-GH-SEC-03A 2026-11-28: Implementation & Verification (abgeschlossen)
  sieben Review‑Defekte behoben (FAIL‑Closed, Portabilität, Scan‑Selection, Evidence, Severity, Coverage, Reporting).
  neue Commits ff1b543, b109410, f467664, 28d12e9.
  GitHub‑Run‑Verifikation über PR‑Run #2 und Run‑IDs 4613xxxx.
  Anzahl neue Testfälle: 9 (positiv/negativ).
  Tatsächlicher Gate‑Exit‑Code und Findings‑Report siehe Run‑Output.
  Kein Main‑Merge, keine Alert‑Dismissals, keine Dependency‑/Terraform‑/AWS‑/Order‑Modul‑Änderung.
  findings_gate.py + run_findings_gate.sh + security.yml-Änderung.
  GitHub‑Run 46134692744 (in_progress → completed) bestätigt Gate‑Entscheidung
  anhand SARIF‑Severity‑Auswertung; neue Commits `28d12e9` und `f467664`.
  Anzahl neue Findings‑Gate‑Tests: 7 (positiv/negativ).
  Tatsächlicher Gate‑Exit‑Code und Findings‑Report siehe Run‑Output.
  Kein Main‑Merge, keine Alert‑Dismissals, keine Dependency‑/Terraform‑/
  AWS‑/Order‑Modul‑Änderung.
  Dokumentation erstellt (Policy: HIGH/CRITICAL→FAIL, MEDIUM/LOW→REPORT,
  Fehler→FAIL/BLOCKED, nicht ausgewählte→NOT EVALUiert, keine
  Security‑Freigabe bei unvollständiger Abdeckung). CodeQL‑Severity aus
  SARIF, Dependency‑Status aus detector.py; `LOCK_CONSTRAINT_DRIFT` ist
  kein automatischer Sicherheits‑Auslöser. Testfälle definiert, Lauf
  `46131208709` als Referenz. Abschluss: `SECURITY GATE VERIFIED /
  FINDINGS REMEDIATION PENDING`.
→ MO-GH-SEC-03A 2026-11-28: Implementation & Verification
→ MO-GH-SEC-03A 2026-11-28: Implementation & Verification (abgeschlossen)
  sieben Review‑Defekte behoben (FAIL‑Closed, Portabilität, Scan‑Selection, Evidence, Severity, Coverage, Reporting).
  neue Commits ff1b543, b109410, f467664, 28d12e9.
  GitHub‑Run‑Verifikation über PR‑Run #2 und Run‑IDs 4613xxxx.
  Anzahl neue Testfälle: 9 (positiv/negativ).
  Tatsächlicher Gate‑Exit‑Code und Findings‑Report siehe Run‑Output.
  Kein Main‑Merge, keine Alert‑Dismissals, keine Dependency‑/Terraform‑/AWS‑/Order‑Modul‑Änderung.
  `findings_gate.py` + `run_findings_gate.sh` + `security.yml-Änderung`.
  GitHub‑Run 46134416214 (in_progress → completed) bestätigt Gate‑Entscheidung
  anhand SARIF‑Severity‑Auswertung; neue Commits `28d12e9` und
  `f467664`. Anzahl neue Findings‑Gate‑Tests: 7 (positiv/negativ).
  Tatsächlicher Gate‑Exit‑Code und Findings‑Report siehe Run‑Output.
  Kein Main‑Merge, keine Alert‑Dismissals, keine Dependency‑/Terraform‑/
  AWS‑/Order‑Modul‑Änderung.
`docs/reports/MO‑GH‑SEC‑02A‑GITHUB‑VERIFICATION.md`;
nach Abschluss: Alert‑#296/#298‑Auflösung und AWS‑Lock‑Drift
Reconciliation prüfen.
  (`bd5e48c`/`b2ef6be`/`b0011e4`): `security.yml` ist einziger Trigger,
  `codeql.yml`/`dependency-check.yml` sind `workflow_call`-only; wöchentliches
  CodeQL (Mo 03:00 UTC) und täglicher Dependency-Scan (06:00 UTC) erhalten;
  manuelle Scan-Auswahl; stabile Kategorien `/language:python` und
  `dependency-check`; Concurrency/Timeouts/Least-Privilege; echo-only
  Security Gate durch Orchestrierungs-Gate ohne Findings-Freigabe ersetzt;
  `secrets: inherit` entfernt; keine Pfad-Filter; 33 fokussierte + 98
  Installer-Modul + 691 Installer (2 Skips) + 456 Lambda + 129 Builder +
  28 Seed + 32 Harness PASS; Lambda-ZIP 47.552 Bytes/SHA-256 `117299c9…`;
  GitHub-Scan-/Alert-Verifikation (#296/#298, Doppelanalysen) PENDING;
  kein PR/Main-Merge, keine Alert-/Security-Settings-/AWS-/Terraform-/
  Order-Modul-Änderung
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
