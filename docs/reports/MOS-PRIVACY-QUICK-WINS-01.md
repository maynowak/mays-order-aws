# MOS-PRIVACY-QUICK-WINS-01 — Selektive Privacy-Konsolidierung (P1a)

| Feld | Wert |
|---|---|
| **TASK_ID** | `MOS-PRIVACY-QUICK-WINS-01` |
| **PROJECT** | `mays-orders-aws` (Registry-Eintrag vorhanden, `allowPush=false`) |
| **MODE** | `FIX_AND_VERIFY` |
| **EXECUTION_MODE** | `NATIVE_COMMANDER` |
| **COMMANDER_MODEL** | `opencode-go/deepseek-v4.1-flash` (DeepSeek V4.1 Flash) |
| **PREFERRED_REVIEWER** | `opencode-go/claude-haiku-5-5` (Claude Haiku 5.5), abweichendes Modell |
| **PROFILE / STRATEGY / EXECUTION_PROFILE** | `MAYS-OPENCODE-GO` / `GO_PLUS_FIRST` / `STANDARD` |
| **ALLOW_PAID / ALLOW_EXTRA_BILLING** | `true` / `false` |
| **BASE_MAIN** | `8d1e836462c24f0bc02ba22672db6a0e93cfa07b` (PR #35 CodeQL-Konsolidierung) |
| **TARGET_BRANCH** | `feature/mo-privacy-quick-wins-01` (lokal, von `BASE_MAIN`) |
| **WORKTREE** | `/tmp/opencode/orders-privacy-quick-wins-01` |
| **OWNER_AUTHORIZATION** | `LOCAL_IMPLEMENTATION_AND_VERIFICATION_ONLY` |
| **TARGET_VERSION / RELEASE_IMPACT** | `UNCHANGED` / `PATCH_PROPOSED` |
| **AGENT_TRANSPORT_IMPLEMENTATION / RIS_ACCESS** | `HOLD` / `READ_ONLY_IF_REQUIRED` (nicht benötigt) |
| **RETENTION_ACTIVATION / ERASURE_ACTIVATION** | `false` / `false` |
| **Datum** | 2026-12-23 |
| **Zielstatus** | **`MOS PRIVACY QUICK WINS CONSOLIDATED — LOCAL VERIFIED — READY FOR OWNER REVIEW`** |

**Phasen-Index (Auftrag → Bericht):**

| Phase | Bericht | Status |
|---|---|---|
| **P0 — Preflight** | [§P0](#p0--preflight) | `VERIFIED` |
| **P1 — Selektive Privacy-Konsolidierung (A/B/C)** | [§P1](#p1--selektive-privacy-konsolidierung) | `IMPLEMENTED` |
| **P2 — Fachliche Invarianten (WS-A/B/C)** | [§P2](#p2--fachliche-invarianten) | `LOCAL VERIFIED` |
| **P3 — Abnahmematrix** | [§P3](#p3--abnahmematrix) | `LOCAL PASS` |
| **P4 — Unabhängiger Review, Dokumentation, Checkpoints** | [§P4](#p4--unabhängiger-review-dokumentation-und-checkpoints) | `REVIEWED — CONDITIONS ADDRESSED` |

**Sicherheitsgrenzen eingehalten:** kein Push, kein PR, kein Main-Merge, kein Tag, kein
Release, kein Deployment, keine AWS-Operation, keine produktive Retention-/Erasure-
Aktivierung, keine Erweiterung des Agent-Transport-Vertrags, kein RIS-Pin-Upgrade, keine
Branch-Löschung, keine Änderung am Security Gate, keine Terraform-Änderung.

---

## P0 — Preflight

### P0.1 Governance, Basis und Worktree

| Prüfung | Verifiziertes Ergebnis |
|---|---|
| Repository / Registry | `maynowak/mays-order-aws`; Registry-ID `mays-orders-aws`, `allowPush=false`; keine Registry-Änderung |
| `BASE_MAIN` | `8d1e836462c24f0bc02ba22672db6a0e93cfa07b` = `origin/main` bei Task-Start (Merge PR #35 CodeQL-Konsolidierung); lokaler Haupt-Worktree mit vorbestehenden Planungsdokumenten unberührt |
| Isolierter Worktree | `/tmp/opencode/orders-privacy-quick-wins-01` neu angelegt; Branch `feature/mo-privacy-quick-wins-01` existierte vorher nicht; Worktree vor Start nicht vorhanden |
| Planungsevidenz | Docs-Checkpoint `ec2cb48` und lokaler Tag `mos-docs-checkpoint-2026-12-22` vorhanden; als Planungsevidenz referenziert und unverändert belassen; kein neuer Tag |
| Routinen | Routine Engine, R01-Worktreeprüfung, Guard, Model Contract und SSH/ED25519-Signing verwendet; Commander-Modell `opencode-go/deepseek-v4.1-flash` |
| PR #35 CodeQL-Vertrag | Workflow-/Dependabot-Dateien unverändert (`git diff` gegen Basis = 0 Zeilen); 10/10 Workflow-Vertragstests PASS; Security Gate nicht verändert |
| Konsolidierungsplanung | Vorhandene Roadmap-/Branch-Audit-Evidenz aus der Planung berücksichtigt; keine vollständige Discovery-Wiederholung |

### P0.2 Quellcommits geprüft (nicht blind übernommen)

Die Quellcommits wurden einzeln gegen den aktuellen Main-Stand geprüft. Zusätzlich wurde
`54828b1` (plattformübergreifende ZIP-/LF-Packaging-Normalisierung) **nicht** übernommen:
Dieses Refactoring gehört laut Auftrag zu P3 der Gesamtkonsolidierungsroadmap und ist
nicht Teil der Privacy-Quick-Wins. Ebenso wurde die abgelehnte Owner-Assertion-Route aus
`ae70aaf` nicht übernommen. Das Lambda-ZIP wurde ausschließlich mit dem bestehenden
kanonischen `lambda/build_zip.py` regeneriert.

---

## P1 — Selektive Privacy-Konsolidierung

| Workstream | Quellcommit | Ursprüngliches Ziel | Main-Stand vor Task | Tatsächlich fehlender Umfang | Übernahme |
|---|---|---|---|---|---|
| **A** | `3f9e8e1` | Keine rohen Exception-Texte (PII/Secret-Potenzial) in Privacy-nahen Logs | Handler- und Worker-Fehlerpfade loggten `str(exc)`; `_send_to_sqs` loggte zusätzlich rohe Exception | Redaktion aller relevanten Fehlerpfade auf Exception-Klassennamen; Korrelation über Order-/Message-ID erhalten; zusätzlich bei `_send_to_sqs` Order-ID + Klassennamen statt Rohtext | Code + neue Negativtests `lambda/tests/test_privacy_log_redaction.py` (5 Tests inkl. `_send_to_sqs`) |
| **B** | `18364b9` | Consumer-Scope für Subject-Operationen verbindlich machen | `privacy_scope_consumer` war optional; ohne Scope deployment-weite Sicht/Löschung | Fehlender Scope muss für `inspect_subject`, `export_subject`, `erase_subject` fail-closed abgelehnt werden; Filterung nur exakt passender `consumerId`; Legacy-/fremde Consumer unberührt; widersprüchliche `consumerId`/`consumer`-Angaben ebenfalls fail-closed | Code + angepasste Tests + zusätzliche Negativtests (fehlend, fremd, widersprüchlich; keine Query/Mutation vor Ablehnung) |
| **C** | `f32f2b6` | Reiner lokaler Retention-Deadline-Rechner | Kein Retention-Rechner vorhanden | Deterministische, explizite Regeln, Zeitzonen-Normalisierung, Grenzwerte, Fehlerverhalten, Exemption-Metadaten, dauerhaft `execution_authorized=false`; Zeitkonvertierungs-Overflow als `PolicyError` | `security/retention_policy.py` + `tests/test_retention_policy.py` (9 Tests) |

### P1.1 Workstream A — Privacy Log Redaction

- Geändert: `lambda/src/index.py`, `lambda/src/sqs_handler.py`.
- Alle `print`-/Exception-Pfade in `lambda/src` geprüft: rohe Exception-Texte werden nicht
  mehr ausgegeben; technische Korrelation (`order_id`, `message_id`, `orderType`,
  Exception-Klassenname) bleibt erhalten.
- Zusätzlich zu den sieben Pfaden aus `3f9e8e1` wurde `_send_to_sqs` (`Failed to send
  order {order_id} to SQS: {type(e).__name__}`) gehärtet, da dieser Fehlerpfad noch rohen
  Exception-Text loggte.
- Tests: `test_privacy_log_redaction.py` mit synthetischem Marker
  `SYNTHETIC-PII-MUST-NOT-BE-LOGGED`; 5/5 PASS.
- API-/Consumer-Auswirkung: nur Log-Textformat; keine Funktions- oder API-Änderung.

### P1.2 Workstream B — Privacy Consumer Scope

- Geändert: `lambda/src/order_service.py`; Tests in `test_order_service.py`,
  `test_index_aws_managed.py`, `test_order_description.py`,
  `test_processing_recovery.py`.
- `inspect_subject`, `export_subject`, `erase_subject` lehnen fehlenden Consumer-Scope
  fail-closed mit `validation_error` ab; Filterung erfolgt über exakt passende
  `consumerId`; Legacy-Orders ohne `consumerId` und fremde Consumer bleiben ausgeschlossen.
- Erase lädt weiterhin das vollständige Item nach der GSI2-Projektion (F-PRV-01-Fix
  erhalten); `limitations` nennt ausgeschlossene Datensätze.
- Negative Tests: fehlender Scope wird vor jeder Query/Mutation abgelehnt, fremder
  Consumer sieht/löscht nur eigene Daten, widersprüchliche `consumerId`/`consumer`-Angaben
  werden fail-closed abgelehnt, ebenso widersprüchlicher Projektkontext sowie fehlende
  Berechtigung/falsches Token.
- Keine Übernahme der abgelehnten Owner-Assertion-Route aus `ae70aaf`; keine neue
  Delegations-/Signaturarchitektur.
- API-/Consumer-Auswirkung: öffentliche Order-API unverändert; interner Privacy-Aufruf
  benötigt jetzt zwingend `consumerId` oder `consumer` im internen Auth-Kontext.
  Bestandsconsumer/RIS müssen den Scope liefern; RIS-Pin bleibt unverändert.

### P1.3 Workstream C — Lokaler Retention-Rechner

- Neu: `security/retention_policy.py` (nur Python-Standardbibliothek) und
  `tests/test_retention_policy.py`.
- Explizite Regel-Map (`data_class` → `trigger` + positive ganzzahlige
  `duration_seconds`); keine eingebauten Fristen oder Standardklassen; unbekannte Klasse
  liefert `NOT_CONFIGURED` ohne Deadline.
- Timezone-aware Start-/Jetzt-Zeit erforderlich; Deadline wird in UTC dargestellt;
  Grenzwert ist inklusiv (`now >= deadline`); wiederholte Eingaben liefern dasselbe
  Ergebnis.
- Fehlerfälle (ungültige Dauer, unbekannter Trigger, unvollständige/mehrdeutige Regeln,
  naive Zeit, ungültige Exemption, Zeitkonvertierungs-Overflow) führen zu `PolicyError`
  (fail-closed).
- Exemption akzeptiert nur `reason` und optional `reference` als Audit-Metadaten;
  Ergebnis enthält immer `execution_authorized: false`.
- Keine Persistenz, kein Scheduler, keine TTL, keine Löschung, keine AWS-Interaktion.
- Bestehende Aufbewahrungsverträge geprüft: `docs/security/ORDER-ERASURE-RETENTION-DECISIONS.md`
  (alle Fristen R-01…R-10 OFFEN), `docs/contracts/MO-RC4-P00-IMPLEMENTATION-CONTRACT.md` §10
  und `docs/roadmap/ROADMAP.md` (Q-05/Q-06/Q-07/Q-14). Keine Frist erfunden.

---

## P2 — Fachliche Invarianten

### WS-A: Privacy Log Redaction

- Keine personenbezogenen Order-Payloads oder Secret-/Token-/HMAC-Werte in den geprüften
  Anwendungslogs; rohe Exception-Texte werden durch Klassennamen ersetzt.
- Fehlerpfade, Worker-/Retry-Meldungen und Debug-Ausgaben berücksichtigt; bestehende
  strukturierte Logs (`orderId`, `attemptId`, `outcome`, `reason`) bleiben erhalten.
- Keine Abschwächung bestehender Redaction-Regeln; `secret_provider` und bestehende
  Logging-Helfer unverändert.
- Evidenz: `lambda/tests/test_privacy_log_redaction.py` 5/5 PASS; Quelltext-Audit per
  `grep` über `lambda/src` auf `print`/`logger`/`logging`.

### WS-B: Consumer Scope

- Keine Verarbeitung außerhalb des autorisierten Consumer-Kontexts: fehlender Scope sowie
  widersprüchliche `consumerId`/`consumer`-Angaben werden vor jeder Abfrage/Mutation
  abgelehnt.
- Tenant-/Owner-Isolation erhalten; `item_in_privacy_scope` filtert strikt auf exakte
  `consumerId`; Legacy-Items ohne `consumerId` werden nicht zugeordnet.
- Keine implizite Erweiterung von Zugriffsrechten; keine Owner-Assertion-Route.
- Negative Tests für fehlende, fremde und widersprüchliche Autorisierung vorhanden;
  zusätzlich werden fehlende/falsche Projekt-/Berechtigungs-/Token-Kontexte abgelehnt.
- Evidenz: Lambda-Suite 469/469 PASS (inkl. `TestPrivacyConsumerScopeP02B`).

### WS-C: Retention-Rechner

- Zeitberechnung, Grenzwerte (exakt `now == deadline` → `DUE`, davor `NOT_DUE`) und
  Fehlerverhalten getestet; deterministische Ausgabe über Zeitzonen und Wiederholungen.
- Keine automatische Löschung, TTL-Aktivierung oder AWS-Ressourcenänderung; keine
  Terraform-Änderung.
- Ungeklärte fachliche/rechtliche Aufbewahrungsregeln bleiben Owner-Entscheidung
  (R-01…R-10 in `ORDER-ERASURE-RETENTION-DECISIONS.md`, Q-05/Q-06/Q-07/Q-14).
- Evidenz: `python3 -m unittest tests.test_retention_policy` → 9/9 PASS.

---

## P3 — Abnahmematrix

| Gate | Erwartung | Ergebnis | Evidenz / Befehl |
|---|---|---|---|
| Privacy-Regression | PASS | **PASS** | Lambda 469 OK; Security 74 OK; `tests` 45 OK (5 skipped) |
| Log-Redaction-Negativtests | PASS | **PASS** | `test_privacy_log_redaction` 5/5 |
| Owner-/Tenant-Isolation | PASS | **PASS** | Lambda-Suite inkl. Consumer-Scope-/Subject-Isolationstests |
| Consumer-Scope-Tests | PASS | **PASS** | `TestPrivacyConsumerScopeP02B` + neue Negativtests inkl. Widerspruch/Pre-Query; Lambda 469/469 |
| Retention-Grenzwerttests | PASS | **PASS** | `tests.test_retention_policy` 9/9 |
| Lambda-Regression | PASS | **PASS** | `PYTHONPATH=src python3 -m unittest discover -s tests` → 469 OK |
| Installer-Regression | PASS | **PASS** | `python3 -m unittest discover -s installer/tests -p 'test_*.py'` → 790 OK (2 skipped) |
| Module-Builder-Regression | PASS | **PASS** | `python3 -m unittest discover -s module_builder/tests` → 151 OK |
| Security-Tests | PASS | **PASS** | `python3 -m unittest discover -s tests/security -p 'test_*.py'` → 74 OK |
| Workflow-Vertrag aus PR #35 | Unverändert | **PASS** | `git diff -- .github/workflows .github/dependabot.yml` leer; `test_codeql_workflow_contract` 10/10 |
| Lambda-Artefaktintegrität | PASS | **PASS** | `installer.tests.test_artifact_integrity` 8/8; kanonischer Build; ZIP 47.584 B, SHA-256 `4edfbdd29ad1b3eebb6ab8370728ac8bfe24c5e676ab731467dedd35bdee606a`; zwei Builds identisch |
| Bestehende API-Verträge | Unverändert (öffentliche API); interner Privacy-Kontext dokumentiert | **PASS mit Hinweis** | keine Änderung an `api/`; öffentliche Routen/Verträge unverändert; interner Privacy-Aufrufvertrag bewusst verschärft: Consumer-Scope ist Pflicht (Koordinationspunkt RIS/Consumer, §P4.2) |
| Produktive Retention/Erasure | Nicht aktiviert | **PASS** | keine Terraform-/AWS-Änderung; Rechner `execution_authorized=false`; keine TTL/Löschung |
| Agent Transport | Unverändert HOLD | **PASS** | keine Datei aus Agent-Transport/Ledger geändert; keine Aktivierung |

Zusätzlich: `python3 -m compileall -q lambda/src lambda/tests` PASS; `git diff --check`
PASS. Das Tracking-Artefakt `lambda/dist/lambda.zip` wurde nach den Lambda-Quelländerungen
(A+B) mit dem kanonischen Prozess neu gebaut; `54828b1` (LF-/Packaging-Refactoring) wurde
nicht übernommen.

---

## P4 — Unabhängiger Review, Dokumentation und Checkpoints

### P4.1 Dokumentation

Aktualisiert:

- `docs/reports/MOS-PRIVACY-QUICK-WINS-01.md` (dieser Bericht)
- `docs/AI_AUDITLOG.md` (Indexzeile + vollständiger Eintrag; das Repo führt keine separate
  `AI_AUDITINDEX.md` — die Indexzeile im AI_AUDITLOG ist der Audit-Index)
- `docs/PROJECT_STATUS.md` (Checkpoint/aktueller Stand)
- `docs/security/ORDER-ERASURE-LEDGER.md` (Consumer-Scope verpflichtend, Ist-Stand)
- `docs/security/ORDER-ERASURE-RETENTION-DECISIONS.md` (lokaler Rechner, nicht aktiviert)
- `docs/wiki/06-sicherheit-und-datenschutz.md`
- `docs/wiki/08-entwicklung-und-qualitaet.md`
- `docs/wiki/11-dokumentationsportal.md`
- `docs/wiki/README.md`
- `docs/wiki/QUELLEN.md`
- `README.md` (Security-&-Privacy-Kurzstatus)

Historische Reports und Release-Dokumente bleiben unverändert; sie beschreiben den
jeweiligen früheren Stand.

### P4.2 Abhängigkeiten zu nachfolgenden Arbeitspaketen

- **Erasure-Ledger / Restore-Reconciliation:** Workstream B liefert die verbindliche
  Consumer-Scope-Grenze für künftige Ledger-/Privacy-Aufrufer; Ledger-Persistenz,
  Restore-Schutz und produktive Löschung bleiben separate, nicht aktivierte Arbeitspakete.
  Die abgelehnte Owner-Assertion-Route bleibt ausgeschlossen.
- **Builder / Installer:** keine Änderung; das plattformübergreifende Packaging-Refactoring
  (`54828b1`) bleibt Teil von P3 der Gesamtkonsolidierungsroadmap. Der kanonische
  Lambda-Build bleibt unverändert.
- **Retention-Aktivierung:** Der Rechner ist nur eine geprüfte lokale Entscheidungsfunktion;
  jede Aktivierung (Fristen, TTL, Scheduler, Löschung, Backups/Restore) benötigt
  Owner-/Rechtsfreigabe und ein separates Review.
- **Agent Transport:** bleibt unverändert `HOLD`; keine Vertragserweiterung.
- **Bestandsconsumer/RIS:** interne Privacy-Aufrufe müssen `consumerId`/`consumer`
  mitliefern; RIS-Pin-Upgrade ist nicht Teil dieses Tasks.

### P4.3 Unabhängiger Review

- **Reviewer:** `opencode-go/claude-haiku-5-5` (Claude Haiku 5.5), read-only, abweichendes
  Modell vom Commander (`opencode-go/deepseek-v4.1-flash`).
- **Session:** `ses_d5c72d23fffe9BpSK9JxyeARJK`
- **Votum Runde 1:** `APPROVE WITH CONDITIONS` (keine Blocker; Findings 1–8 als Bedingungen,
  9–10 als Info).
- **Befunde/Korrekturrunde 1:** Widerspruch `consumerId` ≠ `consumer` fail-closed + Test;
  Report-Klassifikation der API-Verträge und `identity.py`-Docstring korrigiert;
  Zeitkonvertierungs-Overflow im Retention-Rechner als `PolicyError` + Test; Platzhalter
  ersetzt; Audit-Index-Aussage präzisiert; Signaturprüfbefehl dokumentiert; fehlende
  Query-/Mutationsprüfung vor Ablehnung für Inspect/Export ergänzt (`7fb1031`, `2888068`).
- **Votum Runde 2:** `APPROVE WITH CONDITIONS` (keine Blocker; B1–B3). Bedingungen
  adressiert: B1 Overflow-Test um `duration_seconds=1` (Zeitzonen-Konvertierungspfad)
  und separaten Additions-Overflow-Fall erweitert (`a31abfd`); B2 Reviewer-Session-ID
  gegen die tatsächlich gestartete Child-Session `ses_d5c72d23fffe9BpSK9JxyeARJK`
  verifiziert; B3 Platzhalter durch dieses Votum ersetzt.

### P4.4 Lokale signierte Checkpoints

| Workstream | Commit | Inhalt |
|---|---|---|
| A | `a9dd8505925be85841cec0cc65c37485288b59a0` (`a9dd850`) | Log-Redaction in `index.py`/`sqs_handler.py` + 5 Negativtests |
| B | `3294c1b55985bdcdbb50578ed0144a79e4a95249` (`3294c1b`) | Consumer-Scope-Pflicht in `order_service.py` + Tests + kanonisch neu gebautes `lambda/dist/lambda.zip` |
| B-Korrektur | `7fb1031cc22972df7ae3f9cd44dde76d92e77415` (`7fb1031`) | widersprüchlichen Consumer-Scope fail-closed ablehnen, Docstring/Tests, Artefakt erneut kanonisch gebaut |
| C | `b95c60bed5a004fe2784dff8ca3f0c2e67e08a23` (`b95c60b`) | lokaler Retention-Rechner + Tests |
| C-Korrektur | `2888068bfc168cbf187566d7ff680164230adbd0` (`2888068`) | Zeitzonen-Overflow als `PolicyError` + Grenzwerttest |
| C-Test-Korrektur | `a31abfd44e667f9c82cd3c328444741eb322e2bf` (`a31abfd`) | Overflow-Test um `duration_seconds=1` (astimezone-Pfad) und Additions-Overflow erweitert |
| Doku | Docs-Checkpoint-Commit auf demselben Branch (HEAD; SHA nach Commit) | Report, Auditlog, Projektstatus, Security-Doku, Wiki |

Alle Commits sind lokal mit SSH/ED25519 signiert (`~/.ssh/id_ed25519.pub`). Die
Signaturprüfung erfolgt mit vorhandener Allowed-Signers-Datei
`docs/reports/assets/MOS-CODEQL-CONSOLIDATION-01/allowed_signers`:

```bash
git -c gpg.ssh.allowedSignersFile=docs/reports/assets/MOS-CODEQL-CONSOLIDATION-01/allowed_signers \
  log --format='%h %G?' 8d1e836..HEAD
```

Erwartung: alle Commits `G` (Good SSH signature). Kein Push, kein Merge, kein neuer Tag.

### P4.5 Verbleibende Grenzen

- Lokale Unit-/Regressionsevidenz ist kein AWS-Live-, Deployment- oder
  Produktionsnachweis; es wurden keine AWS-Aufrufe ausgeführt.
- Keine rechtliche Bewertung, keine DSGVO-Konformitätsbehauptung, keine Erfindung von
  Aufbewahrungsfristen.
- `lambda/dist/lambda.zip` ist lokal neu gebaut und verifiziert, aber nicht deployed.
- Der Branch bleibt lokal für Owner-Review; Push/PR/Merge sind ausdrücklich nicht
  autorisiert.
