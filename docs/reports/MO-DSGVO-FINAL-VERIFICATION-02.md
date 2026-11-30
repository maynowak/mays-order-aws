# MO-DSGVO-FINAL-VERIFICATION-02 — Blocker Closure

**Stand:** 2026-11-30
**Branch:** `feature/mo-dsgvo-final-verification-01`
**Ausgangs-HEAD:** `f27f1bc93dec2061e97b58d1f8d1febf569e3f6f`
**Zielstatus:** konkrete Guard- und Nachweisfortschritte; verbleibende Owner-/Live-/Cross-Repo-Blocker ausdrücklich offen.
**AWS, Deployment, Restore, Main-Merge:** nicht ausgeführt.

## 1. Retention — vorhandene Regeln und nur offene Entscheidungen

Der bestehende Beschluss bleibt maßgeblich: **keine TTL, keine automatisierte
Order-Löschung und keine Retention-Frist werden aktiviert**, solange Owner/Recht
nicht entschieden haben. ADR-008 ist akzeptiert, aber die Werte/Semantik sind
nicht freigegeben. Terraform-Quellwerte sind kein Live-Nachweis.

Die vorhandene Entscheidungsmatrix deckt Order-Daten, Ledger, Backups, PITR,
Restore-Tabelle, Diagnose/Evidence, CloudWatch, CloudTrail und HMAC-Keys ab.
Neu konsolidiert wurden nur konkrete Vorschläge, keine Entscheidung:

| Offen | Empfehlung zur Entscheidung (kein genehmigter Wert) |
|---|---|
| Zweck/Rechtsgrundlage und Datenklassen | Owner/Recht spezifizieren erlaubte Zwecke, notwendige Felder, Rollen und Grenzen für `orderDescription` sowie Result-Daten; Schema-Validierung ist keine PII-Erkennung. |
| Q-06 / R-01 Order-Fristen | Pro Datenklasse und Lebenszyklus getrennte Frist **und Start-Ereignis** beschließen; keine pauschale Tageszahl. Bis dahin keine TTL/Fristautomatik. |
| Q-07 Storno | Zur Entscheidung vorlegen: opt-in je freigegebenem Prozess, keine sofortige Anonymisierung als Default; notwendige Nachweise und deren Dauer separat festlegen. |
| Q-14 Legacy | Separat genehmigter, inventarisierter Backfill mit Test-/Rollback-Plan vorziehen; kein stiller Backfill und keine „first access“-Fristsetzung. |
| Q-05 Tenant/Consumer | Optional nur in nachweislich isoliertem Single-Consumer-Betrieb; für gemeinsame Tabelle erforderliche serverseitige Owner-Bindung plus Migration beschließen. |
| R-02/R-07 Ledger | Ledger mindestens bis nach längstem Backup-/PITR-Fenster und abgeschlossener Restore-Prüfung verfügbar halten; Löschfrist, Berechtigung, Nachweis und Schlüsselmanagement gemeinsam entscheiden. Längere Frist bedeutet längere Haltung pseudonymer Daten. |
| R-03/04/05/09 Backup/Restore | Betrieb benennt tatsächliche PITR-/Backup-Fenster, Ablauf-/Löschweg und Restore-Tabellen-Lebensdauer; jeder Restore offline und isoliert bis zum Reconciliation-Nachweis. |
| R-06/R-08 Logs/Evidence/Keys | CloudWatch, CloudTrail, lokale Evidence, Ledger und HMAC-Key-Retention separat nach Zweck/Zugriff/Dauer/Löschweg freigeben. Die vorhandene CloudWatch-Einstellung (7-Tage-Default/Policy-Cap laut Quellprüfung) ist keine Rechtsfreigabe; deployed Werte bleiben ungeprüft. |

Details und Status `PROPOSED / OWNER+LEGAL APPROVAL REQUIRED` stehen in
`docs/security/ORDER-ERASURE-RETENTION-DECISIONS.md` Abschnitt 7. Es wurde keine
offene Frage als entschieden markiert.

## 2. Restore, Replay und verspätete Ergebnisse

### Verifizierter Bestand

- Aktive Erasure entfernt die Order oder anonymisiert sie und entfernt dabei
  Subject-/GSI- und Processing-Attempt-/Result-Felder.
- Worker-Result-Updates sind bedingt auf existierende `subjectId`, nicht
  `CANCELLED`, aktuellen `processingState=running` und passenden
  `processingAttemptId`; vorhandene Tests decken Löschung/Anonymisierung während
  eines laufenden Handlers ab.
- Installer-Ledger-Planer führt **keine** Reconciliation aus. `approve_cutover()`
  blockiert stets; es gibt keinen freigegebenen Restore-/Cutover-Pfad.
- Kritische Lücke bleibt: ein Backup von vor der Löschung kann PII und einen alten
  Attempt wiederherstellen. Es existiert kein persistenter, unabhängiger Ledger,
  der mit `erase_subject` gekoppelt ist. Ein solches Ledger braucht eine
  genehmigte Frist, einen unabhängigen Store und ein konsistentes Schreib-/Retry-
  Design. Ohne diese Voraussetzungen kann Restore-Festigkeit nicht behauptet
  werden.

### Implementierter lokaler Fail-closed-Schritt

`installer/core/order_erasure_ledger.py` verlangt jetzt beim Erstellen eines
Restore-Kontexts eine Quelltabellenidentität. Der Zielname muss eindeutig
`<source>-restore-*` sein und von der Quelltabelle verschieden sein. Die
Reconciliation-Planung verlangt zusätzlich explizite Atteste, dass Anwendung
und Worker getrennt sind. Fehlende Atteste blockieren den Plan. Diese Werte sind
**Operator-Atteste, keine unabhängig verifizierten AWS-Fakten**. Sie erlauben
weder Ausführung noch Cutover.

Gezielte negative Regressionen decken gleichen Quell-/Zieltabellennamen und
fehlende App-/Worker-Trennung ab. Die bestehende Ledger-Suite besteht mit **51
Tests**. Weitere bestehende Tests decken Restore-PII-Konflikte nach ERASE/
ANONYMIZE und Cutover-Blockade ab. Kein Restore/AWS-Test wurde ausgeführt.

**Verbleibender Blocker:** persistente Ledger-Persistenz und echte Restore-
Reconciliation sind nicht implementiert oder live nachgewiesen. Kein Live-
Restore und kein Cutover.

## 3. RIS-Owner-Bindung am unveränderten Provider-Pin

Der RIS-Pin wurde read-only verifiziert und bleibt
`db4f9e79980443de1cd3d5b688a33c0cf0eb771f`.

- Gepinnter Mays-Orders-Provider schreibt `subjectId` aus der von ihm
  verifizierten Identität und indexiert diese Bindung in GSI2 (`SUBJECT#…`).
  Inspect/Export/Erase suchen anhand dieser `subjectId`.
- RIS-`orders_reader` schreibt issuer-scoped `ownerIssuer`, `ownerSubject`,
  `ownerKey`/GSI3 und `actorId`, jedoch weder MO-`subjectId` noch MO-`gsi2pk`.
- Es gibt keinen belegten vertrauenswürdigen Mapping-/Delegationsvertrag, der
  RIS-`ownerIssuer + ownerSubject` zur selben verifizierten MO-Subject-ID macht.
  `ownerKey`, Actor oder ein Client-Body-Wert darf nicht stillschweigend als
  `subjectId` interpretiert werden.

**Konkrete Vertragslücke:** RIS-erzeugte Orders sind am gepinnten Provider für
MO-Inspect/Export/Erase subject-bezogen nicht auffindbar. Ein leeres Ergebnis
beweist deshalb keine vollständige Betroffenenauskunft/-löschung.

**Nächster Vertragsschritt:** RIS- und MO-Owner legen versioniert fest, wer die
verifizierte Issuer-/Subject-Bindung ableitet, validiert und in welchen Feldern
speichert; additive Tests müssen trusted create → Inspect/Export/Erase für
denselben Principal sowie mismatched/client-supplied identity und Legacy-
unbound-Orders abdecken. Keine RIS-Änderung und kein Providerwechsel in diesem
Checkpoint.

## 4. Live-Evidence und Installer PR #20

Die bestehende Suite wurde nicht live ausgeführt. Konkrete Variablen, Gates und
Operator-Bestätigung stehen in
`MO-DSGVO-FINAL-VERIFICATION-02-LIVE-APPROVAL-REQUEST.md`. Dafür werden unter
anderem drei explizite Opt-in-Flags, exakt bestätigte Account-/Region-/Stack-/
Lambda-Code-SHA-Werte, leere Testtabelle und Queues, zwei synthetische
Subjekte/Access-Tokens sowie ein interner Invoke-Token benötigt. Kein Wert wird
aus dem historischen Lauf übernommen; Token/Secret-Werte gehören nicht in Git
oder Berichte. Ohne diese Angaben bleiben keine AWS-Aufrufe autorisiert.

Der frühere Live-B2-Bericht (2026-11-13) bleibt historische Evidenz auf einem
anderen Quellstand. Mays-Orders PR #20 ist Installer-Lifecycle-Umfang; sein
Diff enthält keine Privacy-Harness-/Live-Evidence-Änderung. Der PR ist kein
Privacy-Nachweis und wurde nicht verändert oder gemergt.

Read-only Status von PR #20: **OPEN, DRAFT, CLEAN**, Head
`c7aa606b330d58962f1b0b6fe282e4a9c430679b`, Base `main` bei
`e9e2926681f133b877c069903aff6c8aae6fae8c`; fünf Checks SUCCESS. Das ändert
die Privacy-Evidence nicht. Eine Installation/Stack-Herstellung wäre eine
separate genehmigungspflichtige Infrastrukturmaßnahme.

## 5. Statusmatrix — Delta

| Blocker | Stand nach diesem Checkpoint | Status |
|---|---|---|
| Retention-Entscheidungen | Konkrete Empfehlungen nach Datenklasse; keine Frist genehmigt oder aktiviert | **OPEN — OWNER/LEGAL** |
| Restore-Tabellen-Isolation | Quell-/Zielbindung plus explizite App-/Worker-Detachment-Atteste im lokalen Planer; 51 Tests | **IMPLEMENTED / TESTED; LIVE-ATTESTATION OPEN** |
| Restore-feste Löschung | Kein persistenter unabhängiger Ledger; kein integrierter Write-ahead/Retry-Consumer | **BLOCKED** |
| Replay/late worker result nach aktiver Löschung | Conditional guards und bestehende gezielte Tests vorhanden | **LOKAL TESTED; Restore-Bypass nicht freigegeben** |
| RIS Owner-Subject-Bindung | Provider pin geprüft; Feld-/Index-Vertrag unvereinbar ohne Mapping | **BLOCKED — CROSS-REPO DECISION/CHANGE** |
| Privacy Live-E2E | Checkliste vorbereitet; keine aktuelle Approval-/Stack-Werte verifiziert | **BLOCKED / NOT RUN** |
| Jobsearch | Nicht Teil der hier verfügbaren Cross-Repo-Prüfung | **NOT VERIFIED** |

## 6. Validierung und Grenzen

- `python -m unittest installer.tests.test_order_erasure_ledger -q`: **51 PASS**.
- Keine vollständige Suite wiederholt; keine technische Notwendigkeit hierfür.
- Keine Terraform-Validierung, AWS-Aufrufe, Restore- oder Live-Tests.
- Änderungen/Commit-SHAs werden im Execution Log fortlaufend erfasst.

**Gesamtentscheidung:** Blocker nur teilweise geschlossen. Der Offline-Restore-
Planer ist strenger, Retention-Empfehlungen und RIS-Vertragslücke sind präzisiert,
und ein konkreter Live-Freigabeantrag ist vorbereitet. Restore-Festigkeit,
Retention-Aktivierung, RIS-Owner-Bindung, Live-Evidence und Jobsearch-Abnahme
bleiben offen. Keine DSGVO-Konformitätsbehauptung.
