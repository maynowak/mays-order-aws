# 08 · Entwicklung und Qualität

## Repository-Karte

| Pfad | Zweck |
|---|---|
| `lambda/` | Python-Laufzeitcode, Handler, Builder der Deploy-Artefakte und Lambda-Tests |
| `terraform/` | Root-Infrastruktur, Child-Module und Plan-Policy |
| `module_builder/` | Presets, Katalog, Generator, Upgrade und Tests |
| `installer/` | CLI, Kontext-/Plan-/State-/Artefakt-Schutz und Tests |
| `api/`, `database/`, `order-lifecycle/`, `security/` | fachliche Verträge / Single Sources of Truth |
| `architecture/` | Diagramme, Architekturentscheidungen und Installationskonzept |
| `docs/features/` | Feature-Status und Belege |
| `docs/reports/` | ausführliche Arbeits- und Verifikationsberichte |
| `docs/release/` | Releases, RC-Dossiers und Gates |
| `docs/runbooks/` | operative Abläufe |

## Fachliche Quellen vor einer Änderung

Lies zuerst `docs/AGENTS.md`, `docs/PROJECT_STATUS.md` und das relevante
Fachgebiet. Für API-Änderungen gilt `api/endpoints.md`, für Modell/Indices
`database/`, für Übergänge `order-lifecycle/`, für IAM `security/`, für
Architekturentscheidungen `architecture/architecture-decisions.md`.

Der Status in `PROJECT_STATUS.md` kann gegenüber Code und jüngsten Berichten
verzögert sein. Prüfe Zeitstempel, Git-Verlauf, Feature-Bericht und konkrete
Nachweise gegeneinander und dokumentiere die Grenze transparent.

## Prüfebenen

| Ebene | Was sie zeigt | Was sie allein nicht zeigt |
|---|---|---|
| Unit-Tests mit Fakes/Mocks | lokale Handler-/Regellogik | AWS-Service-Verhalten |
| Build und Hash | reproduzierbares/identisches ZIP | dass genau dieses ZIP live läuft |
| Terraform `validate` | Konfiguration ist syntaktisch/konsistent | Kosten, Ownership, erfolgreiche Bereitstellung |
| Terraform Plan + Policy Gate | geplante Änderungen und Regelprüfung | menschliche Freigabe oder Live-Erfolg |
| AWS-Live-E2E | tatsächlich getestete AWS-Pfade im genannten Testkontext | Produktion oder andere Konten/Regionen |
| Workflow-Vertrag | Trigger, Reusable-Aufrufe, Permissions, Kategorien und Gate-Verhalten | einen GitHub-Runner-Lauf oder Findings-Auswertung |
| Production Evidence | nur den nachgewiesenen Produktionsumfang | nicht getestete Pfade oder Zukunftszustände |

RC4-Tests enthalten viele lokale Fakes. Die konsolidierte Testsuite ist daher
kein Ersatz für authentifizierte Live-Tests zu DLQ/Retry, GSI3, Recovery,
Cleanup und Consumer-Verhalten. Siehe insbesondere
`docs/reports/MO-RC4-TESTSUITE-CONSOLIDATION-13A.md` und späteren Live-/Release-
Nachweis. Historische Testberichte nicht als gerade eben erneut ausgeführte
Tests beschreiben.

## Lokale Prüfbefehle

Beispiele anhand der Repository-Anweisungen; Voraussetzungen und exakte
Versionen im aktuellen Checkout prüfen:

```bash
# Lambda
cd lambda
python3 -m compileall -q src tests
PYTHONPATH=src python3 -m unittest discover -s tests
python3 build_zip.py
python3 build_cognito_backup_zip.py

# Installer: release-weite Suite (aktuell 691 Tests, 2 Skips)
python3 -m unittest discover -s installer/tests
# Fokussiertes Installer-Modul (aktuell 98 Tests)
python3 -m unittest installer.tests.test_installer
# Dependency Detector + SARIF Adapter (offline, 33 Tests)
python3 -m unittest installer.tests.test_installer.TestDependencyDetector installer.tests.test_installer.TestSarifAdapter
# Policy Gate (aktuell 23 Tests)
python3 -m unittest installer.tests.test_policy_gate

# E2E-Harness (lokal; 36 Tests, einige Live-Skips)
python3 -m unittest discover -s tests

# Terraform (passendes Modul/Root)
terraform fmt -check -recursive
terraform init -backend=false
terraform validate
```

> **Für Einsteiger:** Die Zahlen sind keine Note, sondern eine Landkarte:
> 691 Installer-Tests bedeuten „viele Schutzfälle geprüft“, 98 fokussierte Tests
> bedeuten „das gerade geänderte Installer-Modul geprüft“. Keine dieser Zahlen
> ist ein AWS-Live- oder Produktionsnachweis.

AWS-Live-Tests sind gesondert vorzubereiten und benötigen passende Identität,
Testdaten, Cleanup-Konzept und Freigabe. `plan` ist kein `apply`, und
`validate` ist kein Live-E2E.

## Privacy Quick Wins (MOS-PRIVACY-QUICK-WINS-01, 2026-12-23)

Auf dem lokalen Branch `feature/mo-privacy-quick-wins-01` wurden drei selektive
Privacy-Bausteine konsolidiert: Log-Redaction in Handler-/Worker-Fehlerpfaden,
verpflichtender Consumer-Scope für Privacy-Inspect/Export/Erase und ein reiner lokaler
Retention-Deadline-Rechner (`execution_authorized=false`). Lokale Evidenz: Lambda
469/469, Installer 790 OK (2 skipped), Module Builder 151/151, Security 74/74,
`tests` 45 OK (5 skipped), Retention-Rechner 9/9, Workflow-Vertrag 10/10,
Artefaktintegrität 8/8; `lambda/dist/lambda.zip` 47.584 Bytes, SHA-256
`4edfbdd2…dee606a`, zwei Builds identisch. Kein Packaging-Refactoring (`54828b1`
nicht übernommen), keine Aktivierung von Retention/Erasure, kein Push/Deploy/AWS.
Report: `docs/reports/MOS-PRIVACY-QUICK-WINS-01.md`.

## Artifact Portability (MOS-ARTIFACT-PORTABILITY-01, 2026-12-23)

Auf dem lokalen Branch `feature/mo-artifact-portability-01` (Basis `bd886c87`)
wurde der kanonische Packaging-Vertrag für `lambda/dist/lambda.zip` und
`lambda/dist/cognito_backup.zip` konsolidiert: LF-Normalisierung von
Python-Quelltexten nur innerhalb des Archivs (`CRLF`/lone `CR` → `LF`;
`.gitattributes` schützt `*.py` und markiert `*.zip` als binär),
deterministische Reihenfolge, feste Zeitstempel/Rechte, `create_system=0` und
`ZIP_STORED` für plattformunabhängige Bytes. `installer/core/artifact_integrity.py`
prüft beide ZIPs nach kanonischer LF-Normalisierung fail-closed; der Builder
verifiziert beide Artefakte, bindet Manifest-Hashes an die tatsächlichen Bytes
und prüft beide Presets in leerer Staging-Umgebung mit Terraform-Validierung.
Lokale Evidenz: Lambda 476 OK, Installer 802 OK (2 skipped), Module Builder
155 OK, Security 74 OK, `tests` 45 OK (5 skipped), Cognito-Package 2/2,
Workflow-Vertrag 10/10; `lambda.zip` 170.688 B / SHA-256
`3b725031d528dd1e31072a6c7fd367209a9f7485e9153e837a7a4f5957a283d2`;
`cognito_backup.zip` 12.762 B / SHA-256
`ddc814d44532db5bcf1cb6dcbd0eb0c9719e1c0ec3e8bc12aa07256a4026b434`.
Linux- und simulierte CRLF-/lone-CR-Checkouts sind verifiziert; echte
Windows-Ausführung ist **NOT_RUN / PENDING_REMOTE_CI**. Kein Push/PR/Merge/
Deployment/AWS. Report: `docs/reports/MOS-ARTIFACT-PORTABILITY-01.md`; Vertrag:
`docs/contracts/ARTIFACT-PACKAGING-CONTRACT.md`.

## Security-CI-Orchestrierung (Feature-Branch MO-GH-SEC-02)

Auf dem Feature-Branch `feature/mo-github-security-cleanup-01` ist
`security.yml` der einzige Trigger für die Security-Scans:

- Push/PR auf `main`: CodeQL und Dependency-Scan.
- Schedule: CodeQL wöchentlich montags 03:00 UTC, Dependency täglich 06:00 UTC.
- Manueller Dispatch: `run_codeql`/`run_dependency` einzeln oder gemeinsam.
- `codeql.yml` und `dependency-check.yml` sind `workflow_call`-only; direkte
  Trigger würden die frühere Doppelausführung wieder einführen.
- Kategorien bleiben stabil: CodeQL `/language:python`, Dependency
  `dependency-check`.
- Keine Pfad-Filter: Doku-Änderungen überspringen keine künftigen Required
  Checks.
- Der `Security Gate (orchestration only)` prüft nur, ob ausgewählte Scans
  erfolgreich liefen. `failure`, `cancelled` und `skipped` gelten nicht als
  Erfolg; ohne Auswahl schlägt er fehl. Er ist **keine Findings-Freigabe**;
  die vollständige Auswertung bleibt MO-GH-SEC-03.

Lokal geprüft wurden YAML-Vertrag, Trigger-Matrix, `bash -n`, Gate-Smoke-Tests
und die bestehende Regression (33 fokussierte, 98 Modul-, 691 Installer-,
456 Lambda-, 129 Builder-, 28 Seed- und 32 Harness-Tests). Ein GitHub-Runner-
Lauf, die Doppelanalyse-Prüfung und die Auto-Resolution von #296/#298 sind
noch **PENDING**; es gab keinen PR und keinen Main-Merge.

**CodeQL-Action-Konsolidierung (MOS-CODEQL-CONSOLIDATION-01, 2026-12-22):**
`github/codeql-action/init`, `analyze` und `upload-sarif` sind gemeinsam auf
`v4.39.7` (Commit `536ab0cf61cdc964bbc218ac93b5274e7c297b2c`) gepinnt;
Dependabot gruppiert `github/codeql-action*` in `codeql-action`. Lokal
verifiziert (Workflow-Vertragstests 10/10, Security 74/74, Installer 790 OK/2
skipped); GitHub-CI auf Branch/PR bleibt **PENDING_REMOTE_CI**. Kein Push/PR/
Merge, keine Workflow-Pin-/Gate-Lockerung, keine Dependabot-PR-Schließung.
Report: `docs/reports/MOS-CODEQL-CONSOLIDATION-01.md`.

## Security Findings Gate (MO-GH-SEC-03)

Das Security Gate (Orchestrierungs‑Gate, kein Security‑Approved‑Gate) soll
nach Implementierung der Policy (siehe `docs/reports/MO‑GH‑SEC‑03‑SECURITY‑FINDINGS‑GATE.md`)
folgende Entscheidungen treffen:

- **HIGH / CRITICAL** → Gate schlägt fehl (`FAIL`), gefundene Ergebnisse im
  Job‑Summary führen.
- **MEDIUM / LOW** → Gate besteht (`PASS`), Ergebnisse werden als Report
  ausgegeben.
- **Scanner‑ oder Upload‑Fehler** → Gate schlägt fehl (`FAIL`).
- **Fehlende / veraltete Ergebnisse** → Gate blockiert (`BLOCKED`).
- **Bewusst nicht ausgewählte Scans** → Gate besteht, es wird
  `NOT EVALUATED` vermerkt.
- **Keine Security‑Freigabe**: Gate gibt ausdrücklich aus, dass es sich nicht
  um eine Security‑Freigabe handelt; die vollständigen Findings‑Entscheidungen
  liegen in der Nachfolge (MO‑GH‑SEC‑03‑Nachfolge‑task).

Lokal geprüfte Szenarien (ohne echte SARIF‑Daten im Run): Gate‑Skript
bestätigt das Vorhandensein/Fehlen von SARIF‑Dateien und die korrekte
Policy‑Rahmen‑Bedingung; die finale Schweregrad‑Klassifikation erfolgt,
wenn SARIF‑Daten im GitHub‑Actions‑Run vorliegen.

## Dokumentations- und Git-Checkpoint

Das Projekt verlangt nachvollziehbare Evidenz: Report, tatsächlich gelaufene
Prüfungen, Build/Validierung, Git-Status, `git diff --check`, Secret-Audit,
Commit und Push. Feature-Doku und `PROJECT_STATUS.md` werden fortlaufend
aktualisiert. Statuswerte wie `IMPLEMENTED`, `TESTED`, `VERIFIED`, `BLOCKED`
oder `NOT TESTED` verwenden und nicht überdehnen.

## Wiki pflegen

Diese Wiki ist **Teil des Repositorys** (`docs/wiki/`) und wird wie Code
behandelt. Bei Änderungen an API, Architektur, Status, Release, Tests, Installer,
Module Builder oder Privacy:

1. betroffene Wiki-Seite (01–11) aktualisieren,
2. `README.md`, `QUELLEN.md` und `11-dokumentationsportal.md` prüfen,
3. neue Fachbegriffe ins Glossar aufnehmen,
4. Links/Bilder lokal kontrollieren,
5. den normalen Dokumentations-Checkpoint ausführen.

Die verbindliche Regel steht in `AGENTS.md` und `docs/AGENTS.md`. Die Wiki
richtet sich bewusst an **Menschen** (Einstieg, Erklärung, Beispiele); die
kanonische Tiefe bleibt in den verlinkten Fachdokumenten.
