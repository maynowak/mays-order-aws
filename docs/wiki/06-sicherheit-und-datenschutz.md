# 06 · Sicherheit und Datenschutz

> **Kurz erklärt:** Der Code kann Daten auskunften, exportieren und löschen.
> Ob und wie das produktiv genutzt werden darf, ist eine separate Entscheidung;
> diese Wiki behauptet keine DSGVO-Konformität.

> Diese Seite beschreibt technische Funktionen und bekannte Freigabegrenzen.
> Sie ist keine Rechtsberatung und keine Erklärung der DSGVO-Konformität.

## Sicherheitsprinzipien

- Benutzer authentifizieren sich mit Cognito/JWT; AWS-Dienstrechte laufen über
  IAM-Rollen.
- Zugriff wird nicht allein aus einem gültigen Login abgeleitet: Eigentümer-
  und Consumer-Kontext wird geprüft.
- IAM folgt dem Least-Privilege-Prinzip und verwendet enge Ressourcen-ARNs.
- Installer prüft Kontext, Plan, State, Terraform-Policy und Artefaktintegrität.
- Die CI orchestriert CodeQL und den Dependency-Scan über `security.yml`;
  der aktuelle `Security Gate (orchestration only)` prüft nur die Ausführung,
  **nicht** die Findings. Die vollständige Findings-Auswertung ist
  MO-GH-SEC-03 und noch nicht implementiert.
- Es werden keine Zugangsdaten oder Secret-Werte in Git eingecheckt.
- Ein Release/Modul-Tag aktualisiert kein unabhängiges Consumer-Projekt
  automatisch.

## Privacy-Funktionen

Das Order-Modul enthält interne Funktionen für **Inspect**, **Export** und
**Erase/Anonymize** in einer abgesicherten internen Vertrauensgrenze. Ihre
Fähigkeiten sind in Lambda- und Integrationstests dokumentiert. Es gibt daraus
keinen Schluss auf eine öffentliche Datenschutz-API oder eine freigegebene
Produktivbedienung.

Jede dieser internen Privacy-Operationen muss einen Consumer-Kontext mit
`consumerId` (oder dem bestehenden `consumer` Alias) erhalten. Fehlt der Scope,
wird die Anfrage abgelehnt; es gibt keinen deployment-weiten Fallback. Mit
Scope werden gleichartige Subject-Datensätze anderer Consumer und Legacy-Daten
ohne `consumerId` nicht offengelegt oder verändert. Das beweist nicht, dass der
aufrufende Dienst den Consumer kryptografisch delegiert hat; der interne
Aufrufer bleibt für die vertrauenswürdige Kontextbildung verantwortlich.
Details und lokale Tests: [`MO-PRIVACY-CONSUMER-SCOPE-FIX-01`](../reports/MO-PRIVACY-CONSUMER-SCOPE-FIX-01.md).

Für RIS-bestellte Orders ist im lokalen DSGVO-Kandidaten die additive Route
`POST /delegated/orders` vorgesehen. Sie verlangt API-Gateway `AWS_IAM`/SigV4,
eine exakte Principal-zu-Consumer-Zuordnung und eine RS256-Assertion, die Owner,
Actor, Operation, Methode, Pfad und Body bindet. Die bestehende
`POST /orders`-Route bleibt Cognito-JWT-geschützt. Order und Replay-Bindung
werden atomar geschrieben; nach Erasure bleibt nur ein Idempotency-Key-Hash-
Tombstone (pseudonym, keine Owner-/Consumer-/Order-Felder). Die lokale Lambda-
Suite ist mit 600 Tests grün; der exact-candidate XRepo-Lauf ist wegen der
absichtlich geänderten Arbeitskopie provenance-blocked. Das ist weder
Integrationsabnahme noch Deployment-/Aktivierungsfreigabe. Details:
[`MO-DSGVO-PROVIDER-CANDIDATE-CONSOLIDATION-02`](../reports/MO-DSGVO-PROVIDER-CANDIDATE-CONSOLIDATION-02.md).

Technische Funktionen können Betreiberpflichten unterstützen, bestimmen aber
nicht automatisch:

- den konkreten Zweck und die Rechtsgrundlage;
- verantwortliche Stelle, Auftragsverarbeitung und Empfänger;
- Aufbewahrungsdauer und gesetzliche Ausnahmen;
- den Umgang mit Backups, Logs, Wiederherstellung und Nebenwirkungen;
- einen Prozess für Betroffenenanfragen und menschliche Kontrolle.

### Datenkategorien und Erasure-Verhalten

| Feld/Kategorie | Einordnung | Inspect/Export | ANONYMIZE | ERASE |
|---|---|---|---|---|
| `customer.name`, `customer.email` | personenbezogen | ja | auf `ANONYMIZED`/`anonymized@example.com` gesetzt | Item wird gelöscht |
| `orderDescription` | Freitext, PII-Potenzial | ja | Attribut wird entfernt | Item wird gelöscht |
| `subjectId`, `gsi2pk`, `gsi2sk` | Owner-/Indexbindung, pseudonym | ja (Referenz) | entfernt | Item wird gelöscht |
| `ownerId`, `actorId`, `consumerId` | Identitätsbindung, pseudonym | ja | **bleiben** (vorbestehende Grenze) | Item wird gelöscht |
| `result`, `processingError`, `processingAttemptId` | Verarbeitung, kann Fach-/PII-Daten enthalten | ja | entfernt | Item wird gelöscht |
| `gsi3pk`, `gsi3sk` | Claim-Index | nein | entfernt | Item wird gelöscht |
| `items[].sku`, `quantity`, `unitPrice` | Positionsdaten; SKU kann freier Text sein | ja | bleiben | Item wird gelöscht |

Wichtige Grenzen:

- Nach `ANONYMIZE` ist die Order nicht mehr über GSI2 auffindbar; `GET` liefert
  404. `ownerId`/`actorId`/`consumerId` können jedoch eine vorbestehende
  Rest-Verknüpfung zum Benutzer ermöglichen — kein vollständiger
  Re-Identifikationsschutz.
- Ein unabhängiger, transaktionaler Erasure-Ledger ist auf dem DSGVO-Feature-
  Branch lokal implementiert und gezielt getestet. Das Terraform-Gate bleibt
  `false`; keine Ressource oder Aktivierung wurde ausgerollt. Backups/PITR
  können gelöschte oder anonymisierte Daten wiederbringen. Restore-Reconciliation
  bleibt vorgeschrieben und Cutover gesperrt, bis eine freigegebene Ausführung
  samt Evidence vorliegt.
- `orderDescription` und freie `sku`-Konventionen sind keine Einladung, unnötige
  personenbezogene oder sensible Daten zu speichern. Siehe
  `api/endpoints.md` §2.1.1 und [Orders und API](03-orders-und-api.md).

## Retention und Secrets

Der aktuelle RC4-Stand lässt Retention/TTL wegen offener fachlicher Fragen
bewusst deaktiviert. Produktions-Secrets, optionale KMS-/Secrets-Manager-
Konfiguration und operative Aktivierung sind separate Freigabe-Gates. Die
Entwicklung von Secret-Providern und Rotationsmechanik ist nicht mit der
Freigabe ihres produktiven Betriebs gleichzusetzen.

**Produktions-Privacy und Produktionsdeployment sind BLOCKED/nicht erfolgt.**
Keinen Secret-Wert zu Testzwecken in Doku, Chat, Logs oder CLI-History
einfügen.

## Datenminimierung in der API

### Aktueller technischer Prüfstand (2026-11-30)

Die lokale Privacy-Regression auf Mays-Orders `main` `e9e2926` besteht mit
460 Lambda-Tests und 16 Harness-Tests. Der aktuelle Live-E2E wurde wegen
fehlender expliziter Freigaben/Ressourcenbindung nicht ausgeführt. Der historische
B2-Live-Bericht auf `7b6c3afe` ist kein Nachweis für den aktuellen Quellstand
oder den RIS-Pin. Restore-feste Löschung bleibt wegen fehlender persistenter
Erasure-Ledger-/Reconciliation-Verifikation gesperrt. RIS-Direktschreibungen ohne
MO-`subjectId`/`consumerId` sind für MO-Privacy-Funktionen nicht auffindbar.
Details und die vollständige Nachweismatrix: [MO-DSGVO-FINAL-VERIFICATION-01](../reports/MO-DSGVO-FINAL-VERIFICATION-01.md).
Der Restore-Planer weist Quell-/Restore-Trennung und App-/Worker-Detachment jetzt
fail-closed aus; die Atteste werden nicht live verifiziert. Persistenter Ledger,
Restore-Ausführung und Cutover bleiben gesperrt. Siehe [Blocker Closure 02](../reports/MO-DSGVO-FINAL-VERIFICATION-02.md).
Package B ergänzt jetzt atomare Order-/Ledger-Writes und eine pseudonyme
Event-Referenz; 8 Ledger-, 75 OrderService- und 1 Restore-Vertragstest bestehen.
Das ersetzt weder Retention-/Schlüsselentscheidungen noch AWS-/Restore-Evidence:
[Package-B-Bericht](../reports/MO-RIS-DSGVO-IMPLEMENTATION-03-PACKAGE-B.md).

`customer.name`, `customer.email` und `orderDescription` können personenbezogen
sein. Freitext nur mit erforderlichen Informationen füllen. Tokens, interne
Secrets, unnötige Gesundheits-/Bewerbungsdaten oder sonstige sensible Inhalte
gehören nicht in SKU oder Beschreibung.

`orderDescription` ist optional, maximal 1.024 Zeichen nach Trimmen; es wird
bei Privacy-Inspect/-Export berücksichtigt und durch ANONYMIZE entfernt. Die
kompakte Order-Liste enthält dieses Feld nicht. Vor Client-Rollout prüfen, ob
F012 in der Zielumgebung tatsächlich deployed wurde.

## Sicherheits-Check vor einem Einsatz

1. Release-Tag und Git-Commit kontrollieren.
2. AWS-Konto, Identität, Region, Projekt/Workspace und Backend kontrollieren.
3. Datenkategorien und Testdaten bewusst festlegen.
4. IAM- und Terraform-Plan sowie Policy-Gate-Ergebnis prüfen.
5. Kosten, Backup, Recovery, Logs und Retention für genau diese Umgebung
   bewerten.
6. Menschliche Freigabe für jeden Apply, Destroy oder Produktionsbetrieb
   einholen.
7. Evidence versioniert sichern und offene Punkte sichtbar lassen.

### Security Gate (MO-GH-SEC-03)

Das Security Gate (Orchestrierungs‑Gate, kein Security‑Approved‑Gate) wertet
bei erfolgreichem Scan‑Completion die Ergebnisse nach der Policy von
MO‑GH‑SEC‑03 aus:

- **HIGH / CRITICAL** → Gate schlägt fehl (`FAIL`), Ergebnisse werden im
  Job‑Summary geführt.
- **MEDIUM / LOW** → Gate besteht (`PASS`), Ergebnisse werden als Report
  ausgegeben.
- **Scanner‑ oder Upload‑Fehler** → Gate schlägt fehl (`FAIL`).
- **Fehlende / veraltete Ergebnisse** → Gate blockiert (`BLOCKED`).
- **Bewusst nicht ausgewählte Scans** → Gate besteht, es wird
  `NOT EVALUATED` vermerkt.
- **Keine Security‑Freigabe**: Das Gate gibt ausdrücklich aus, dass es sich
  nicht um eine Security‑Freigabe handelt (siehe MO‑GH‑SEC‑03).

Weitere Details finden sich in `docs/reports/MO‑GH‑SEC‑03‑SECURITY‑FINDINGS‑GATE.md`.

### Quellen

- `security/`, `docs/security/`
- `docs/diagnostics/dynamodb/security-and-iam.md`
- `docs/reports/MAYS-ORDERS-DSGVO-*.md`
- `docs/reports/MO-RC4-P00-*.md`
- `docs/reports/MO-PRIVACY-CONSUMER-SCOPE-FIX-01.md`
- `docs/reports/MO-ORDER-DESCRIPTION-01…05`
- `docs/roadmap/ROADMAP.md`
- `docs/RELEASE_NOTES.md`
- [Dokumentationsportal](11-dokumentationsportal.md)
