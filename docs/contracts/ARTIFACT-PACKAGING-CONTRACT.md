# Artifact Packaging Contract — Lambda & Cognito Backup (MOS-ARTIFACT-PORTABILITY-01)

**Status:** lokaler, kanonischer Packaging-Vertrag auf Branch
`feature/mo-artifact-portability-01`; kein Push/PR/Merge/Deployment/AWS.

## 1. Geltungsbereich

Der Vertrag gilt für die beiden ausgelieferten Python-Lambda-Archive:

| Artefakt | Kanonischer Builder | Quellen |
|---|---|---|
| `lambda/dist/lambda.zip` | `lambda/build_zip.py` | `lambda/src/*.py` |
| `lambda/dist/cognito_backup.zip` | `lambda/build_cognito_backup_zip.py` | `lambda/cognito_backup_handler.py`, `cognito_backup/**/*.py` (ohne `__pycache__`/`tests`) |

Er ändert keine Lambda-Handler-Logik, keinen Orders-Service-Modulvertrag, kein
Terraform, kein Agent-Transport-/Owner-Assertion-/Ledger-Verhalten und keine
AWS-Ressource.

## 2. Kanonische Regeln

| Eigenschaft | Verbindliche Regel |
|---|---|
| Python-Quelltexte | Innerhalb des ZIPs werden `CRLF` (`\r\n`) und lone `CR` (`\r`) zu `LF` (`\n`) normalisiert. Die Arbeitsbaumdateien werden nicht verändert. `.gitattributes` setzt `*.py text eol=lf` und `*.zip binary` als Checkout-Schutz. |
| Archiv-Reihenfolge | Lambda: `src/*.py` nach Dateiname sortiert. Cognito: `cognito_backup_handler.py` zuerst, danach `cognito_backup/**/*.py` nach relativem POSIX-Pfad sortiert. |
| ZIP-Zeitstempel | Fest `1980-01-01 00:00:00` (`ZIP_DATE_TIME`). |
| Plattform-Metadaten | Explizit `create_system = 0` (unabhängig vom Build-Host). |
| Dateirechte | Explizit `external_attr = 0o644 << 16` (`ZIP_FILE_MODE`). |
| Kompression | `zipfile.ZIP_STORED` für beide Archive. Keine Abhängigkeit von der zlib-/DEFLATE-Implementierung des Build-Hosts. |
| ZIP-Pfade | Relativ, POSIX-separiert, keine absoluten Pfade, kein `..`, keine Verzeichniseinträge, keine Duplikate. Lambda-Einträge liegen am ZIP-Root; Cognito-Paket unter `cognito_backup/`. |
| Manifest / Provenance | `module-builder.manifest.json` bindet `artifacts_sha256` und `files` an die tatsächlichen Bytes der kopierten Dateien. Keine nachträgliche Manifest-Erzeugung zur Legitimation alter ZIPs. |
| SHA-256 | Exakter SHA-256 der tatsächlichen ZIP-Datei; im Manifest und in der Build-Ausgabe nachvollziehbar. |
| Inkonsistente Artefakte | Fail-closed: fehlendes, corruptes, veraltetes, manipuliertes, unvollständiges oder zusätzliche Dateien enthaltendes ZIP wird abgelehnt (`verify_lambda_zip`, `verify_cognito_backup_zip`, Builder-Gates). |

## 3. ZIP_STORED-Bewertung

`ZIP_STORED` wurde nicht pauschal, sondern nach Bewertung gewählt:

- **Größe:** `lambda.zip` 47.584 → 170.688 Bytes; `cognito_backup.zip`
  4.812 → 12.762 Bytes. Beide liegen weit unter den AWS-Lambda-Grenzen
  (50 MB ZIP / 250 MB entpackt) und ändern keine Runtime-Kompatibilität.
- **Kompatibilität:** Python `zipfile` und AWS Lambda unterstützen `ZIP_STORED`
  und `ZIP_DEFLATED`; die bestehenden Build-/Installer-Verträge prüfen Inhalte,
  byte-identische Rebuilds und SHA-256, nicht ein bestimmtes Kompressionsverfahren.
- **Reproduzierbarkeit:** `ZIP_STORED` eliminiert host-/zlib-abhängige
  DEFLATE-Streams; zusammen mit Normalisierung, fester Reihenfolge, festem
  Zeitstempel, `0o644`-Metadaten und `create_system=0` entstehen identische
  Bytes auf unterstützten Build-Hosts.

## 4. Abgrenzung: Quelltext vs. Evidenz

Normalisiert werden ausschließlich Python-Quelltexte vor dem Packaging.
**Nicht** normalisiert werden ZIP-Dateien, Signaturen, SARIF-/Scanner-Artefakte
oder Manifest-Hashes; diese bleiben auf ihre tatsächlichen Bytes gebunden
(SHA-256 über unveränderte Dateibytes).

## 5. Verifikation und CI

- `python3 lambda/build_zip.py` und `python3 lambda/build_cognito_backup_zip.py`
  sind die einzigen kanonischen Builder; zwei Läufe liefern identische SHA-256.
- `ci/buildspecs/validate.yml` prüft beide committed ZIPs **vor** einem Rebuild
  fail-closed, baut beide deterministisch neu und vergleicht sie byte-identisch
  (`cmp`).
- `module_builder/builder.py` verifiziert `lambda.zip` und (im `complete`-Preset)
  `cognito_backup.zip` vor dem Schreiben; `orders-service` bleibt unverändert.
- **Installer ValidationLayer:** `installer/core/context.py::_check_lambda_artifact`
  prüft weiterhin ausschließlich `lambda.zip`; `verify_cognito_backup_zip` ist
  über das Builder-Gate (`complete`-Preset) und die CI-Buildspec verdrahtet
  (keine stille Erweiterung der ValidationLayer).
- Plattform-Evidenz: Linux-CI/lokale Tests und simulierte CRLF-/lone-CR-Checkouts
  unter Linux sind belegt; echte Windows-Ausführung ist
  **NOT_RUN / PENDING_REMOTE_CI**, solange kein Windows-Runner/Windows-Host
  ausgeführt wurde.

## 5a. Terraform-/Deployment-Auswirkung

Die ZIP-Containerbytes ändern sich durch den neuen Vertrag, obwohl der
Python-Inhalt semantisch identisch bleibt (nur LF-Normalisierung bei
abweichendem Checkout und Container-Metadaten/Kompression). Terraform bindet
`source_code_hash = filebase64sha256(...)` in
`terraform/modules/lambda/main.tf`, `terraform/modules/sqs-worker/main.tf` und
`terraform/modules/cognito_backup_automation/main.tf` an die tatsächlichen
ZIP-Bytes. Ein späterer `terraform plan`/`apply` wird daher einen Lambda-Code-
Update (Hash-Drift) anzeigen, selbst wenn der Handler-Code unverändert ist.
Dieser Task ändert kein Terraform und führt keinen Plan/Apply/Deploy aus; ein
Deployment bleibt eine separate, ausdrücklich freizugebende Aktion. RIS-Pins
werden nicht verändert.

## 6. Quellcommit-Bezug

Die selektive Konsolidierung basiert auf den vorhandenen Fixes `54828b1`
(LF-Normalisierung + `artifact_integrity`), `9b9371e`/`a2e81e6` (CRLF + lone CR),
`900c3de` (Cognito-LF), `ceebff2` (Cognito `ZIP_STORED`), `d3209d8`
(`create_system=0`) und `6a52bb3` (Cognito-Normalisierungstests, portable
Testaufrufe, Windows-Junction-Schutz). Keine vollständigen Branch-Merges.
