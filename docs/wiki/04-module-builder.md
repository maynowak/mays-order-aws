# 04 · Module Builder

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
| `orders-service` | festgelegte, wiederverwendbare Sieben-Modul-Komposition |
| `--modules` | explizite Auswahl; erforderliche Abhängigkeiten werden fail-closed geprüft |
| `--with-deps` | fügt benötigte transitive Abhängigkeiten deterministisch hinzu |

Der Modul-Katalog und die vom ausgecheckten Stand unterstützte CLI-Syntax sind
maßgeblich. Verwende vor einem Build `python3 -m module_builder --help` sowie
`python3 -m module_builder presets`.

Der Preset `orders-service` besteht aus genau sieben Modulen:
`api`, `cognito`, `dynamodb`, `iam`, `lambda`, `sqs`, `sqs_worker`. Er ist als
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
5. **Lambda- und Cognito-ZIP-Integrität sind verpflichtende Build-Gates.** Der
   Builder akzeptiert nur ZIPs, die jedes `lambda/src/*.py` bzw. Handler plus
   `cognito_backup/**/*.py` nach kanonischer LF-Normalisierung byte-identisch
   enthalten (`_verify_lambda_artifact`, `_verify_cognito_backup_artifact`).
   Die Gates werden nicht deaktiviert; veraltete oder manipulierte Artefakte
   brechen fail-closed ab.
6. **Historische Artefakte werden nicht nachträglich legitimiert.** Es werden
   keine Manifeste für alte ZIPs „passend" erzeugt. Reproduzierbarkeit wird
   durch einen kanonischen Rebuild aus der Quelle nachgewiesen.
7. **Regeneration erfolgt in leerem Staging mit anschließender Validierung.**
   Frischer Zielordner, kanonischer Packaging-Prozess
   (`cd lambda && python3 build_zip.py` und `python3 build_cognito_backup_zip.py`),
   danach `terraform fmt -check` / `init -backend=false` / `validate`.
8. **Consumer-Pins verwaltet das jeweilige Consumer-Team.** Der Builder liefert
   Commit-Hinweise im Manifest; ein Pin-Upgrade im Consumer-Repo ist dortige
   Verantwortung und nicht Teil eines Orders-Builds.

## Kanonischer Packaging-Vertrag

Beide ZIP-Builder folgen seit `MOS-ARTIFACT-PORTABILITY-01` demselben Vertrag:
Python-Quelltexte werden nur innerhalb des Archivs auf LF normalisiert
(`CRLF`/lone `CR` → `LF`; `.gitattributes` schützt `*.py` mit `eol=lf` und
markiert `*.zip` als binär), Einträge sind deterministisch sortiert,
Zeitstempel (`1980-01-01`), Rechte (`0o644`) und Plattformmarker
(`create_system=0`) sind fest, und `ZIP_STORED` vermeidet hostabhängige
zlib/DEFLATE-Bytes. Vollständiger Vertrag:
[`ARTIFACT-PACKAGING-CONTRACT.md`](../contracts/ARTIFACT-PACKAGING-CONTRACT.md).
**Terraform-Hinweis:** Weil sich die ZIP-Containerbytes ändern, zeigt
`source_code_hash = filebase64sha256(...)` bei Lambda/Worker/Cognito-Backup im
nächsten Plan einen Hash-Drift (Codeinhalt semantisch unverändert); das ist
keine automatische Deployment-Freigabe.

## Manifest und Provenance

`module-builder.manifest.json` enthält `source.commit` (Builder-Quellstand),
`artifacts_sha256` je tatsächlichem Artefakt (Lambda- und ggf. Cognito-ZIP) und
`files_written` sowie im `complete`-Preset die Dateihashes. Das Manifest ist
identisch über wiederholte Builds (ausgenommen zeitabhängige Felder); ein
Artefakt-Hash im Manifest muss zu den tatsächlichen Bytes der erzeugten Datei
passen. Das Manifest ist **kein** Ersatz für die ZIP-Integritätsprüfung und darf
nicht nachträglich erzeugt werden, um ein altes Artefakt zu rechtfertigen.
ZIP-Dateien, Signaturen, Scanner-/SARIF-Artefakte und Manifest-Hashes werden
nicht normalisiert; nur Python-Quelltexte vor dem Packaging.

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
