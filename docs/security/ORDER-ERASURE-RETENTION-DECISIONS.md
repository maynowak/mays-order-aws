# Order-Erasure — Retention- und Lösch-Entscheidungen (P3E-01)

**Status:** Entscheidungsvorlage. **Alle Fristen sind OFFEN.** Es werden keine
gesetzlichen Fristen erfunden und keine TTL konfiguriert.

---

## 1. Ausgangslage (belegt)

| Datenklasse | Ist-Zustand | Beleg |
|---|---|---|
| Order-Daten | DynamoDB Single-Table, keine Retention-Felder/TTL | `terraform/modules/dynamodb/main.tf` |
| Erasure-Ledger | Runtime-/Terraform-Implementierung auf DSGVO-Feature-Branch vorhanden, Gate default-off; **keine aktive/deployed Ledger-Ressource** | `docs/security/ORDER-ERASURE-LEDGER-PERSISTENCE.md` |
| On-Demand-Backup | **nicht vorhanden** (P3A nur lokal) | `docs/ORDER-BACKUP-LIFECYCLE.md` |
| PITR | Terraform `enabled = true`, AWS-Fenster nicht verifiziert | `main.tf:108-110` |
| Restore-Tabellen | **nicht vorhanden** | P3A/P3B |
| Diagnose-/Evidenzdateien | lokal im Run-Verzeichnis, keine Frist | `.mays-installer/runs/` |
| CloudWatch Logs | Retention über `log_retention_days` konfigurierbar | Terraform |
| CloudTrail | Management-Events, kein Lifecycle definiert | `docs/reports/BACKUP-01...` |

ADR-008 (Retention/Privacy) ist **ACCEPTED** (Q-10, 2026-11-13), aber nicht
umgesetzt. Es gibt keine genehmigten Löschfristen und keine TTL; die optionale
Ledger-Implementierung bleibt deaktiviert und stellt keine deployed Ressource dar.

---

## 2. Entscheidungsmatrix

| Datenklasse | Zweck | Aufbewahrung | Löschung | Entscheidung |
|---|---|---|---|---|
| Order-Daten | Fachlicher Betrieb | **OFFEN** | Zu definieren (Erasure/Retention) | **OPEN** |
| Erasure-Ledger | Restore-Schutz/Nachweis | **OFFEN** (mind. so lange wie Backups) | Zu definieren, append-only | **OPEN** |
| On-Demand-Backup | Recovery | **OFFEN** | Zu definieren (manuell/Lifecycle) | **OPEN** |
| PITR | Recovery | AWS-Fenster **prüfen** | AWS-Lifecycle | **OPEN** |
| Restore-Tabelle | Migration/Recovery | **OFFEN** | Nach validiertem Cutover | **OPEN** |
| Diagnose-/Evidenzdateien | Audit/Nachweis | **OFFEN** | Zu definieren | **OPEN** |
| CloudWatch Logs | Betrieb/Audit | `log_retention_days` (bestehend) | Log-Group-Lifecycle | **EXISTING, fachlich prüfen** |
| CloudTrail | Audit | unbegrenzt (Ist) | kein Lifecycle | **OPEN** |

**Keine Zelle darf ohne fachlich-rechtliche Freigabe als Frist interpretiert werden.**

---

## 3. Erforderliche Entscheidungen

| ID | Frage | Entscheider | Status |
|---|---|---|---|
| R-01 | Aufbewahrungsfrist Order-Daten (aktiv) | Betreiber/Recht | OPEN |
| R-02 | Frist für Erasure-Ledger (muss Backups überdauern) | Recht/Technik | OPEN |
| R-03 | Aufbewahrung/Löschung On-Demand-Backups | Betrieb/Recht | OPEN |
| R-04 | PITR-Fenster und Wiederherstellungsstrategie | Betrieb | OPEN (AWS prüfen) |
| R-05 | Lebensdauer Restore-Tabellen | Betrieb | OPEN |
| R-06 | Aufbewahrung von Diagnose-/Evidenzdateien | Audit/Betrieb | OPEN |
| R-07 | Löschverfahren für Ledger-Einträge (nur nach Frist) | Technik/Recht | OPEN |
| R-08 | Key-Rotation und Aufbewahrung alter HMAC-Schlüssel | Security | OPEN |
| R-09 | Umgang mit gelöschten PII in Backups/Restores | Recht/Technik | OPEN |
| R-10 | Nachweisformat für Betroffenenrechte | Recht | OPEN |

---

## 4. Löschmechanik (Entwurf, nicht implementiert)

- **Aktive Order:** ERASE = `DeleteItem` (bestehend); ANONYMIZE = Felder entfernen
  (bestehend). Ein Ledger-Eintrag dokumentiert Entscheidung + Anwendung.
- **Ledger:** append-only; Löschung nur nach R-02 und mit Nachweis. Ein Ledger, das
  zusammen mit der Order-Tabelle restauriert wird, ist als Schutz ungeeignet.
- **Backups/PITR:** Ein Restore kann gelöschte PII wiederherstellen. Vor jedem
  produktiven Restore muss P3E-Reconciliation laufen; ein Backup ist **keine**
  DSGVO-Ausnahme.
- **Restore-Tabellen:** nach erfolgreicher Prüfung/Cutover löschen; bis dahin
  isoliert und ohne App-Bindung.
- **Evidenz:** nur Metadaten; keine Order-Inhalte/PII.
- **TTL:** **nicht konfigurieren**, solange R-01/R-02 offen sind.

---

## 5. DSGVO-Risiken

| Risiko | Bewertung | Maßnahme |
|---|---|---|
| Zweckbindung Ledger | Ledger dient Lösch-/Restore-Nachweis | Zweck dokumentieren, keine Werbung/Analytics |
| Datenminimierung | Order-IDs + pseudonyme Subject-Refs | keine Payloads, keine Namen/E-Mails |
| Zugriffsschutz | Ledger enthält pseudonyme personenbezogene Daten | eigene Rolle, Least Privilege, Audit |
| Integrität | Selbst-Hash ist keine Signatur | unabhängiger Store, Zugriffskontrolle |
| Löschbarkeit | Ledger soll Backups überdauern | Frist/Löschverfahren R-02/R-07 |
| Backup-Retention | PII in Backups | R-03/R-09, keine Pauschalaussage |
| Wiederherstellung gelöschter Daten | hohes Risiko | Reconciliation + Re-Erase vor Cutover |
| Pseudonymisierung | HMAC bleibt personenbeziehbar | Key-Management, Rotation, keine Anonymitätsbehauptung |
| Betroffenenrechte | Auskunft/Löschung | Ledger als Nachweis, keine Roh-Subjects |
| Nachweisbarkeit | keine Signatur/keine Persistenz | P3E-01 nur Plan; produktiver Store offen |

**Keine DSGVO-Konformität behaupten.** Die abschließende Bewertung von Fristen und
Rechtsgrundlagen bleibt eine fachlich-rechtliche Entscheidung.

---

## 6. Empfehlung (ohne Entscheidung vorwegzunehmen)

1. R-02 vor jeder produktiven Ledger-Persistenz entscheiden; Ledger muss länger als
   das längste Backup/PITR-Fenster verfügbar sein.
2. Ledger unabhängig von der Order-Tabelle speichern (Option C/B).
3. Erst danach P3B-Restore und P3E-Reconciliation produktiv verdrahten.
4. Keine TTL, bis R-01/R-02 freigegeben sind.
5. Löschungen im Ledger nur als neue, geprüfte Ereignisse dokumentieren; keine
   stillen Löschungen.

## 7. Konkrete Entscheidungsempfehlungen (2026-11-30; nicht genehmigt)

Diese Empfehlungen schließen keine Rechts-/Owner-Entscheidung. Bis ein
zuständiger Owner und die Rechtsfunktion sie schriftlich freigeben, bleiben
Retention-Felder, TTL und automatische Löschung deaktiviert.

| Offene Entscheidung | Empfehlung zur Vorlage an Owner/Recht | Umsetzung bis Freigabe |
|---|---|---|
| Zweck, Rechtsgrundlage, Datenklassen; insbesondere `orderDescription` und Worker-Resultate | Pro Zweck/Feld eine erlaubte Datenklasse, minimale notwendige Inhalte und zuständige Rolle festlegen; Freitext und Resultate nicht pauschal als PII-frei einstufen. | Keine neue Nutzung; aktuelle Validierung ist keine PII-Erkennung. |
| Q-06 / R-01 Order-Aufbewahrung | Für aktive Orders, abgeschlossene Orders und Kunden-/Freitext-/Result-Felder getrennte Frist plus Start-Ereignis und begründete Ausnahme schriftlich festlegen. Keine universelle Default-Tageszahl ohne Fach-/Rechtsgrundlage. | Keine TTL/automatische Order-Löschung; manuelle ERASE bleibt Betroffenenrechtsfunktion, keine Fristautomatik. |
| Q-07 Storno | Vorzugsoption zur Entscheidung: opt-in pro fachlich freigegebenem Prozess; keine sofortige automatische Anonymisierung als Default. Falls notwendige Nachweise erhalten bleiben, Datenumfang und Frist getrennt genehmigen. | Bestehende Semantik unverändert; kein neuer Automatismus. |
| Q-14 Legacy-Orders | Vorzugsoption: separat genehmigter, inventarisierter Backfill mit Test-/Rollback-Plan; kein „first access“-Zeitstempel und keine stille rückwirkende Fristsetzung. | Kein Backfill/keine Mutation von Altbestand. |
| Q-05 Tenant/Consumer-Bindung | Für einen einzelnen, isolierten Consumer optional/null nur nach dokumentierter Isolation akzeptieren; für gemeinsam genutzte Tabelle verpflichtende, serverseitig verifizierte Bindung und Migration beschließen. Diese Wahl ist Architektur-/Owner-Entscheidung. | Multi-Consumer-Abnahme bleibt blockiert; keinen Request-Body als vertrauenswürdige Identität behandeln. |
| R-02 / R-07 Ledger-Frist und spätere Löschung | Ledger-Frist mindestens bis nach Ablauf des längsten relevanten Backup-/PITR-Fensters **plus** abgeschlossener Restore-Prüfung festlegen; separate Frist, Löschberechtigung und Löschprotokoll gemeinsam genehmigen. Längere Frist erhöht Pseudonymdatenhaltung; kürzere Frist kann sichere Wiederherstellung verhindern. | Kein persistenter Ledger-Store, bis Frist und Schlüssel-/Zugriffsmodell freigegeben sind. |
| R-03/04/05/09 Backup, PITR und Restore | Betriebsverantwortliche müssen tatsächliche PITR-/Backup-Dauer, Lösch-/Ablaufverfahren und isolierte Restore-Tabelle benennen; jeder Restore bleibt offline, getrennt von Anwendung/Workern, bis Reconciliation nachgewiesen ist. | Kein Live-Restore/Cutover; Quell-Terraform-Konfiguration ist kein AWS-Istnachweis. |
| R-06/R-08 Logs, Diagnose/Evidenz und HMAC-Schlüssel | Je Store (CloudWatch, CloudTrail, lokale Evidence, Ledger) Zweck, Zugriff, Dauer, Löschweg und HMAC-Key-Rotation samt Verifizierbarkeit älterer Events festlegen. Bestehende 7-Tage-Logkonfiguration ist technische Obergrenze/Default, keine Rechtsfreigabe. | Keine pauschale Retention-Aussage; deployed Werte und CloudTrail-Lifecycle unverified. |

**Entscheidungsstatus:** alle obigen Empfehlungen `PROPOSED / OWNER+LEGAL APPROVAL REQUIRED`.
Das löst keine offene Frage und ist keine Anweisung, eine konkrete Tageszahl zu
konfigurieren.
