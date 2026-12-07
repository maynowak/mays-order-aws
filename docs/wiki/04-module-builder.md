# 04 · Module Builder

Der aktuelle Candidate erweitert den `orders-service`-Vertrag um einen optionalen, standardmäßig deaktivierten `agent_transport`-Baustein. Outputs: `results_queue_url`, `results_queue_arn` und `result_hmac_secret_arn`; Producer-Rollen müssen explizit erlaubt sein. Siehe [Remediation-Evidence](../features/RIS-UPGRADE-CANDIDATE-REMEDIATION-02.md).

> **Kurz erklärt:** Der Builder kopiert ausgewählte Bausteine in einen neuen
> Ordner. Du bekommst ein eigenes Terraform-Projekt — aber noch keine
> AWS-Umgebung.

## Was der Builder macht

Der Module Builder erstellt aus ausgewählten, versionierten Projektbausteinen
ein eigenständiges Terraform-Zielprojekt. Er übernimmt unter anderem
Terraform-Module, Root-Wiring, Policy-Dateien und erforderliche
Lambda-Build-Artefakte. Das Ergebnis ist ein überprüfbarer Projektordner;
**es ist noch keine AWS-Bereitstellung**.

## Auswahlmöglichkeiten

| Auswahl | Wofür sie gedacht ist |
|---|---|
| `complete` | vollständiger Stack mit Order-API, Authentifizierung, Datenbank, Lambda, Queue/Worker und optionalen Ergänzungen gemäß Projektkonfiguration |
| `orders-service` | festgelegte, wiederverwendbare Komposition; optionales `agent_transport` bleibt standardmäßig deaktiviert |
| `--modules` | explizite Auswahl; erforderliche Abhängigkeiten werden fail-closed geprüft |
| `--with-deps` | fügt benötigte transitive Abhängigkeiten deterministisch hinzu |

Der Orders-Service-Vertrag exportiert außerdem `results_queue_url`,
`results_queue_arn` und `result_hmac_secret_arn`. Diese Werte sind nur aktiv,
wenn `enable_agent_transport=true`; dafür müssen die erlaubten RIS-Produzenten-
Rollen explizit konfiguriert werden. `additional_environment` ist für nicht-
geheime Werte gedacht, nicht zum Übergeben von Schlüsseln.

Der Modul-Katalog und die vom ausgecheckten Stand unterstützte CLI-Syntax sind
maßgeblich. Verwende vor einem Build `python3 -m module_builder --help` sowie
`python3 -m module_builder presets`.

Der Preset `orders-service` enthält die Kernmodule `api`, `cognito`, `dynamodb`,
`iam`, `lambda`, `sqs`, `sqs_worker` und den optionalen Baustein
`agent_transport`. Er ist als
lokales Terraform-Modul gedacht; die Composition ist fest, keine freie Auswahl.

### Verifizierte CLI-Beispiele

```bash
python3 -m module_builder presets

python3 -m module_builder build \
  --target ./generated/my-orders \
  --project-name my-orders \
  --preset complete \
  --validate

# Freie Auswahl mit Pflicht-Abhängigkeiten (fail-closed):
python3 -m module_builder build \
  --target ./generated/orders-core \
  --project-name orders-core \
  --modules dynamodb,iam,lambda \
  --with-deps

# Upgrade-Vorschau / kontrolliertes Upgrade:
python3 -m module_builder upgrade --project ./generated/my-orders --dry-run
python3 -m module_builder upgrade --project ./generated/my-orders --apply
```

`--validate` führt `terraform fmt -check`, `init -backend=false` und `validate`
aus (read-only, kein AWS-Kontakt). `--force` überschreibt nur Builder-eigene
Dateien und löscht niemals fremde Dateien.

## Typischer Offline-Start

```bash
git clone https://github.com/maynowak/mays-order-aws.git
cd mays-order-aws
git checkout v0.6.0-rc.1

python3 -m module_builder presets
python3 -m module_builder --help

python3 -m module_builder build \
  --target ./generated/my-orders \
  --project-name my-orders \
  --preset complete \
  --validate
```

Die konkrete CLI-Version am Tag prüfen: neuere `main`-Änderungen können nach
dem Release-Tag hinzugekommen sein. Für ein wiederverwendbares Service-Modul
den `orders-service`-Preset wählen. Eine Modulauswahl nicht anhand des Namens
allein als sicher oder vollständig annehmen; die Dependency-Prüfung und den
erzeugten Inhalt kontrollieren.

## Nach dem Build

1. Das Manifest und die erzeugten Module prüfen.
2. Variablen, AWS-Konto, Region, Identity-Modus, State-Backend und Kosten
   verstehen.
3. Terraform formatieren, initialisieren und validieren.
4. Den erzeugten Plan mit dem Policy Gate auswerten.
5. Nur einen geprüften und ausdrücklich freigegebenen Plan bereitstellen.

Deterministische Builds helfen beim Vergleich: Die gleichen Eingaben sollen
identische Artefakte erzeugen. Das ersetzt weder Artifact-Integrity-Prüfung
noch eine Prüfung des tatsächlichen Zielprojekts.

## Upgrades

Der Builder schützt fremde Nutzerdaten und prüft Fingerprints/Upgrade-Kontext.
Ein Upgrade ist trotzdem eine Änderung am Zielprojekt. Vor Ausführung immer
die Upgrade-Vorschau (`--dry-run`), Drift- und Kompatibilitätsprüfung und das
Backup-/Recovery-Verfahren lesen. Release-Kompatibilität nicht aus der
Versionsnummer des Builders allein ableiten: Das Repository unterscheidet
Release-Label, Builder-Version, Installer-Version und Deployment-/Teststack-
Version.

## Verbindliche Regeln für generierte Module (B5/B10/B11)

1. **Orders ist die verbindliche Builder-Quelle.** Das Source-Repository
   `maynowak/mays-order-aws` besitzt Katalog, Presets, Vertrag und
   Artefakt-Gate. Es gibt keine zweite Builder-Definition in Consumer-Repos.
2. **Generierte Consumer-Module sind regenerierbare Artefakte.** Zielordner
   werden aus der Quelle neu gebaut; handgeschriebene Änderungen am generierten
   Modul sind keine Quelle der Wahrheit.
3. **Variablen-Transformationen erfolgen blocklokal.** Default-Änderungen
   (Projektname, IAM-Permissions-Boundary) werden ausschließlich im jeweiligen
   `variable "<name>"`-Block angewendet (HCL-Block-Splitter), nie dateiweit.
   Fehlende, mehrdeutige oder nicht-literale Defaults brechen fail-closed ab.
4. **Nicht betroffene Defaults bleiben unverändert.** Insbesondere der
   Erasure-Ledger-HMAC-Default (`""`) und benachbarte Variablen dürfen durch
   eine Boundary-Neutralisierung nicht verändert werden. Die Transformation ist
   idempotent.
5. **Lambda-ZIP-Integrität ist ein verpflichtendes Build-Gate.** Der Builder
   akzeptiert nur ZIPs, die jedes `lambda/src/*.py` byte-identisch enthalten
   (`_verify_lambda_artifact`). Das Gate wird nicht deaktiviert; veraltete oder
   manipulierte Artefakte brechen fail-closed ab.
6. **Historische Artefakte werden nicht nachträglich legitimiert.** Es werden
   keine Manifeste für alte ZIPs „passend" erzeugt. Reproduzierbarkeit wird
   durch einen kanonischen Rebuild aus der Quelle nachgewiesen.
7. **Regeneration erfolgt in leerem Staging mit anschließender Validierung.**
   Frischer Zielordner, kanonischer Packaging-Prozess
   (`cd lambda && python3 build_zip.py`), danach
   `terraform fmt -check` / `init -backend=false` / `validate`.
8. **Consumer-Pins verwaltet das jeweilige Consumer-Team.** Der Builder liefert
   Commit-Hinweise im Manifest; ein Pin-Upgrade im Consumer-Repo ist dortige
   Verantwortung und nicht Teil eines Orders-Builds.

## Manifest und Provenance

`module-builder.manifest.json` enthält `source.commit` (Builder-Quellstand),
`artifacts_sha256` je Artefakt und `files_written`. Das Manifest ist identisch
über wiederholte Builds (ausgenommen zeitabhängige Felder); ein Artefakt-Hash
im Manifest muss zur erzeugten Datei passen. Das Manifest ist **kein** Ersatz
für die ZIP-Integritätsprüfung und darf nicht nachträglich erzeugt werden, um
ein altes Artefakt zu rechtfertigen.

## HMAC- und IAM-Boundary-Vertrag (generiertes Orders-Service-Modul)

- `lambda_execution_boundary` erhält im generierten Modul `default = null`
  (keine kontospezifische ARN); Consumer können eine Boundary explizit setzen.
- Ein Erasure-Ledger-HMAC-Default (`erasure_ledger_hmac_secret_arn = ""`) bleibt
  unverändert, wenn er im Variablenvertrag des Builds enthalten ist.
- Beide Regeln werden durch Regressionstests abgesichert (blocklokale
  Transformation, unveränderte Nachbarvariablen, Reihenfolge, mehrzeilige
  Blöcke, Idempotenz, fail-closed bei mehrdeutigen Blöcken).

## Was der Builder nicht macht

- Kein AWS-Deployment, kein `terraform apply`, kein State-Zugriff.
- Keine Laufzeit-Abhängigkeit des Zielprojekts zum Quellrepository.
- Keine Freigabe für Kosten, IAM oder Produktion; das bleibt beim Betreiber.
- Keine automatische Übernahme fremder Dateien oder Nutzerdaten.

### Quellen

- `module_builder/cli.py`, `module_builder/catalog.py`, `module_builder/spec.py`
- `docs/reports/MAYS-ORDERS-MODULE-BUILDER-FOUNDATION-01.md`
- `docs/reports/MAYS-ORDERS-MODULE-BUILDER-HARDENING-01.md`
- `docs/reports/MAYS-ORDERS-MODULE-BUILDER-OPTIONS-01.md`
- `docs/reports/MAYS-ORDERS-MODULE-CONTRACT-01.md`
- `docs/MAYS_ORDERS_TERRAFORM_MODUL_INTEGRATION_TEST_GUIDE_2026-10-19.md`
- [Dokumentationsportal](11-dokumentationsportal.md)
