# MOS-CODEQL-CONSOLIDATION-CANDIDATE-01 — Separater nächster Implementierungskandidat

> **Historischer Vorplanungsstand (2026-12-22):** Die Alert-Zahlen in diesem Bericht sind der datierte
> Vorplanungsstand. Der aktuelle, live verifizierte Stand sowie die Umsetzung stehen in
> `docs/reports/MOS-CODEQL-CONSOLIDATION-01.md` §A.5 (61 CodeQL-NOTEs + 1 Dependency-Advisory = 62 offene Alerts).


| Feld | Wert |
|---|---|
| **TASK_ID** | `MOS-BRANCH-CONSOLIDATION-AUDIT-01` (Resume) / Kandidatenplanung |
| **MODE** | `READ_ONLY_PRODUCT_LOCAL_AUDIT` — Planung, **keine Implementierung** |
| **COMMANDER_MODEL** | `opencode-go/deepseek-v4.1-flash` |
| **ALLOW_EXTRA_BILLING** | `false` |
| **Basis** | `main` `452993a`; Audit `MOS-BRANCH-CONSOLIDATION-AUDIT-01.md` |
| **Datum** | 2026-12-22 |
| **Status** | **`PREPARED — SEPARATE NEXT IMPLEMENTATION CANDIDATE (HOLD until owner approval)`** |

---

## 1. Ausgangslage (verifiziert, read-only)

### 1.1 Main ist bereits konsolidiert

- Security-Workflows auf `main`: zentrale Triggerfläche `security.yml`; `codeql.yml` und
  `dependency-check.yml` sind `workflow_call`-only; Schedule-Filter (`0 3 * * 1` CodeQL,
  `0 6 * * *` Dependency), Concurrency, gepinnte Action-SHAs, SARIF-Normalisierung,
  Findings-Gate, Artifact-Upload und Installer-Unit-Tests sind vorhanden.
- CodeQL-Config-Hotfix ist über PR #4 (`fb451a9`, „MO-GH-SEC-02B: Minimal CodeQL
  configuration hotfix“) und spätere Security-Orchestrierung integriert; die
  Schedule-Condition-Prüfung (`github.event.schedule == '0 3 * * 1'`/`'0 6 * * *'`) ist in
  `main` `.github/workflows/security.yml` vorhanden.
- CodeQL-Qualitätsremediation 01/01B ist über PR #16/#17 integriert
  (`ea3ac33`, `60818d8`); Report
  `docs/reports/MO-GH-CODEQL-QUALITY-REMEDIATION-01-EXECUTION.md`.
- Findings-Gate/Dependency-SARIF-Fixes (`security/findings_gate.py`,
  `security/dependency_detector.py`, `security/sarif_adapter.py`) sind auf `main`.

### 1.2 Stale CodeQL-Branches

| Branch | Ahead/Behind vs. main | Befund | Disposition |
|---|---:|---|---|
| `fix/mo-codeql-configuration-02b` (`ad37e0c`) | 1 / 135 | Alter Hotfix-Stand; direkte Trigger in Child-Workflows, ungepinnte Actions (`@v4`), geänderte SARIF-Uploads/Artefakte; auf `main` durch PR #4 + spätere Härtung abgedeckt | **NICHT mergen**; nach Owner-Freigabe archivieren |
| `fix/mo-codeql-configuration-02b-v2` (`77e61d8`) | 4 / 176 | Folgecommits der alten Hotfix-Linie; Schedule-Condition/Fail-closed-Verhalten auf `main` bereits vorhanden; Branch würde gepinnte Actions, Findings-Gate, SARIF-Normalisierung und Security-Workflow-Struktur regressieren | **NICHT mergen**; nach Owner-Freigabe archivieren |

**Keine einzigartige generisch nutzbare Änderung** verbleibt in diesen Branches; ein Merge
würde `main`-Security-Härtung zurückbauen.

### 1.3 Verbleibender CodeQL-Backlog (Report-Stand 2026-11-29)

Laut `MO-GH-CODEQL-QUALITY-REMEDIATION-01-EXECUTION.md` (Main-Verifikation):

- CodeQL auf `main`: **61 NOTE-Findings** (38 `unused-local-variable`, 22 `empty-except`,
  1 `unused-global-variable` #327 semantisch genutzt/geprüft), 0 CRITICAL/HIGH;
  Dependency: 1 offene Advisory `UPDATE_AVAILABLE` (#349) — kein CodeQL-Qualitätsfinding.
- **Vor Implementierungsstart** ist der aktuelle GitHub-CodeQL-/SARIF-Stand (API/SARIF)
  erneut zu erheben; die Zahl 61 ist datierter Report-Stand, keine Live-Behauptung dieses
  Planungsdokuments.

---

## 2. Kandidaten-Scope (Batch 2, separater Branch)

**Vorgeschlagener Branch (später, nicht jetzt):** `feature/mo-codeql-quality-remediation-02`
auf Basis des dann aktuellen `main` (inkl. P1a/P1b, falls bereits integriert).

**In Scope:**

1. Aktuellen CodeQL-SARIF-/API-Stand read-only erfassen; Findings nach Regel/Datei/Zeile
   gruppieren; semantisch genutzte Symbole (z. B. #327) separat begründen, nicht blind
   entfernen.
2. Case-by-case-Remediation der verbleibenden CodeQL-NOTEs in kleinen, reviewbaren Commits:
   - `unused-local-variable`: entfernen oder Verhalten/Testvertrag erhalten (keine
     Semantikänderung ohne Test);
   - `empty-except`: engere Exception-Klasse oder explizite, begründete Behandlung
     (fail-closed erhalten; keine stillen Fehler);
   - `unused-global-variable` #327: nur ändern, wenn Semantik/Test es belegt; sonst
     dokumentierte Ausnahme ohne Suppression.
3. Tests/Regressionen für jede Verhaltensänderung; Lambda-/Installer-/Builder-/Security-
   Suiten; `compileall`; ggf. `lambda.zip` kanonisch neu bauen (nur bei Quelländerung).
4. CI-Nachweis: CodeQL Analysis, Dependency Change Detection, Security Gate,
   Installer Unit Tests; SARIF-/Findings-Report-Evidence.

**Out of Scope / Guardrails:**

- **Keine** Änderung an Workflow-Triggern, Action-Pins, SARIF-Kategorien,
  Findings-Gate-Policy, Security-Gate-Fail-closed-Verhalten oder Branch Protection.
- **Keine** Suppressions (`# codeql[...]`/Dismissals) und kein Absenken von Regeln/Tests.
- **Keine** AWS-/Terraform-Operation, kein Deployment, kein Push/Merge ohne Owner-Freigabe,
  kein RIS-Pin-Upgrade.
- **Keine** DSGVO-/Agent-Transport-/Builder-Vertragsänderung in diesem Kandidaten; falls
  Dateien überlappen (z. B. `lambda/src/`, `installer/`), nur nach P1/P2-Abschluss und ohne
  deren Fixes zu revertieren.
- **Kein** Merge der alten CodeQL-Branches.

---

## 3. Akzeptanz-/Gate-Matrix für den späteren Kandidaten

| Gate | Kriterium | Evidenz |
|---|---|---|
| C0 | Owner-Freigabe + aktueller `main`-Stand/SARIF-Ausgangsbasis | Owner-Entscheid; SARIF/API-Snapshot (read-only) |
| C1 | Alle Änderungen klein/reviewbar, keine Suppression, keine Workflow-/Gate-Änderung | Diff-Review; `git diff --check` |
| C2 | Tests: Lambda-/Installer-/Builder-/Security-Suiten grün, keine Skips/Abschwächungen | Testlogs mit Commit/Datum |
| C3 | CodeQL/Security Gate/CI auf Kandidaten-Head grün; keine neuen ERROR/WARNING/HIGH/CRITICAL | CI-Runs + SARIF-Evidence |
| C4 | Lambda-Artefakt (falls Quelländerung) reproduzierbar/aktuell; Installer-Gate PASS | `build_zip.py`, `verify_lambda_zip`, Manifest/Hashes |
| C5 | Keine Regression in DSGVO-/Builder-/Installer-Fixes | gezielte Regressionstests + Diff-Abgleich |
| C6 | Doku/Auditlog/Index + Branch-Archivierung der alten CodeQL-Branches (Owner) | Doku-Diff, Auditlog |

---

## 4. Abhängigkeiten / Reihenfolge

- **Start nach P1a** (DSGVO/Privacy Quick-Wins) auf aktuellem `main`; P1b/P2b können
  parallel laufen, solange Dateien disjunkt bleiben; bei Überlappung (z. B.
  `lambda/src/index.py`, `installer/`) sequenziell.
- **Unabhängig** von Agent-Transport C-minimal (`HOLD`); keine C-minimal-Gates lockern.
- **Alt-Branches** `fix/mo-codeql-configuration-02b`/`-v2` erst nach Owner-Freigabe
  archivieren; nicht als Basis verwenden.

---

## 5. Offene Owner-Entscheidungen

1. CodeQL-Batch-2-Kandidaten freigeben und Branch-Namen bestätigen.
2. Aktuellen SARIF-/API-Stand als Ausgangsbasis akzeptieren (Report 61 NOTE ist datiert).
3. Umgang mit semantisch genutzten Notes (z. B. #327) bestätigen: keine Suppression,
   dokumentierte Begründung.
4. Archivierung der alten CodeQL-Branches nach Abschluss/Freigabe.
