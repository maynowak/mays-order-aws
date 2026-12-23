# RIS Module Builder — Integration Hands-on

**Status: `FINAL — VERIFIED ON MAIN` · für RIS-Team-Übergabe freigegeben**
Stand: 2026-12-04 · **Verbindlicher Builder-Code-SHA: `41c3c2b52af8ed760aa103490134fda1e144ca0a`**
(Orders `main`, Merge von PR #27; enthält B4/B5/B10/B11). Der **Dokumentations-Main-SHA** ist der
Merge dieses Docs-PR und wird im Auditlog geführt (bewusst nicht hier eingetragen, um zirkuläre
SHA-Referenzen zu vermeiden).

> **Ownership:** Orders besitzt Builder, Presets, Variablenvertrag und Artefakt-Gate.
> RIS besitzt Wrapper, Transport-Contract, Pin-Datei und Modul-Austausch. Dieses Dokument beschreibt
> ausschließlich die RIS-seitige Anwendung; es ändert keinen RIS-Code und keinen Pin.

## 1. Ausgangslage und Grenzen

- Der RIS-Wrapper (`installer/build_mays_orders_module.py`) klont `mays-order-aws` und checkt den
  Pin aus `installer/mays-orders-builder.pinned.json` aus; er ruft den Builder mit
  `--preset orders-service` auf und injiziert RIS-Transport-Outputs additiv.
- **Pin-Upgrade ist RIS-Aufgabe** und nicht Teil dieses Hands-on.
- Kein AWS-Zugriff, kein `terraform apply`, kein Deployment in dieser Anleitung.
- Der Builder-Stand ist auf `main` gemergt und CI-verifiziert; der RIS-Wrapper kann ihn über ein
  Pin-Upgrade konsumieren (RIS-Aufgabe). Der Wrapper hat keinen `--source`-Schalter; der
  **Wrapper-E2E gegen den neuen Pin liegt beim RIS-Team**.

## 2. Voraussetzungen

| Tool | Mindestversion / Hinweis |
|---|---|
| Python | 3.12+ lokal (Lambda-Runtime bleibt 3.14, AWS-provided) |
| Terraform | 1.5+ (verifiziert mit 1.16.1) |
| Git | beliebig aktuell; `git` und `terraform` über PATH oder `GIT_EXE`/`TERRAFORM_EXE` |
| AWS | **nicht erforderlich** für Build/Validate (nur `-backend=false`) |

## 3. Reproduzierbarer Packaging- und Builder-Prozess

```bash
# 1) Quelle exakt auf den freigegebenen Orders-Stand bringen
git clone https://github.com/maynowak/mays-order-aws.git
cd mays-order-aws
git checkout <ORDERS_CANDIDATE_OR_MAIN_SHA>

# 2) Kanonisches Packaging (verpflichtend; Builder-Gates prüfen byte-identisch)
cd lambda
python3 build_zip.py
python3 build_cognito_backup_zip.py
cd ..
sha256sum lambda/dist/lambda.zip lambda/dist/cognito_backup.zip
# zweimal bauen → jeweils identischer Hash; kanonischer Vertrag:
# docs/contracts/ARTIFACT-PACKAGING-CONTRACT.md (LF-Normalisierung, ZIP_STORED,
# create_system=0, feste Zeitstempel/Rechte, deterministische Reihenfolge)

# 3) Builder in LEEREM Staging ausführen
rm -rf /tmp/ris-orders-module
python3 -m module_builder build \
  --target /tmp/ris-orders-module \
  --project-name <RIS_PROJECT> \
  --preset orders-service \
  --validate
```

Erwartete Ausgabe: `Build OK`, `Validierung: terraform fmt -check / init -backend=false / validate PASS`.
`--validate` ist read-only und kontaktiert kein AWS-Backend.

**Verifiziert auf `main` `41c3c2b` (2026-12-04):** 151 Builder-Tests PASS; `orders-service` und
`complete` `fmt -check`/`init -backend=false`/`validate` PASS in leeren Staging-Ordnern;
Installer 780 OK/2 skipped, Lambda 456 OK (CI 6/6 auf PR #27, Main-CI success).

## 4. Manifest- und Provenance-Prüfung

```bash
python3 - <<'PY'
import hashlib, json, pathlib
root = pathlib.Path("/tmp/ris-orders-module")
m = json.loads((root / "module-builder.manifest.json").read_text())
for rel in ("lambda/dist/lambda.zip",):
    actual = hashlib.sha256((root / rel).read_bytes()).hexdigest()
    assert m["artifacts_sha256"][rel] == actual, "artifact hash mismatch"
assert m["source"]["commit"], "source commit missing"
print("manifest OK", m["source"]["commit"], actual)
PY
```

Regeln: Manifest nie nachträglich erzeugen, um ein altes ZIP zu rechtfertigen; bei Abweichung
Regeneration aus der Quelle (Schritt 3), nicht Manifest-Anpassung.

**Artefakt-Nachweis (B11, historischer Main-Stand):** Auf `main` `41c3c2b` war
`lambda/dist/lambda.zip` gültig und byte-reproduzierbar — zwei kanonische Builds
ergaben `90eb668d0fc0f0ce53d287f22f290037ecde8b324573b621a6d9036683946b77`.
Dieser Hash bleibt als historischer B11-Nachweis dokumentiert und ist durch den
neuen Packaging-Vertrag überholt.

**Artefakt-Nachweis (MOS-ARTIFACT-PORTABILITY-01, lokaler Task-Branch):** Der
kanonische Packaging-Vertrag (`LF`-Normalisierung, `ZIP_STORED`,
`create_system=0`, feste Zeitstempel/Rechte, deterministische Reihenfolge) ist
in `docs/contracts/ARTIFACT-PACKAGING-CONTRACT.md` dokumentiert. Auf
`feature/mo-artifact-portability-01` ergeben zwei kanonische Builds:
- `lambda/dist/lambda.zip`: 170.688 Bytes, SHA-256 `3b725031d528dd1e31072a6c7fd367209a9f7485e9153e837a7a4f5957a283d2`
- `lambda/dist/cognito_backup.zip`: 12.762 Bytes, SHA-256 `ddc814d44532db5bcf1cb6dcbd0eb0c9719e1c0ec3e8bc12aa07256a4026b434`

Ein stale/manipuliertes ZIP (Lambda oder Cognito Backup) bricht fail-closed ab
(Builder-Gates + Tests). Wegen `source_code_hash = filebase64sha256(...)` zeigt
ein späterer Terraform-Plan nach einem RIS-Pin-Upgrade einen Hash-Drift der
Lambda-/Worker-/Backup-Artefakte, obwohl der Code semantisch unverändert ist;
das ist vor einem Deployment separat zu prüfen/freizugeben. Der reproduzierte
stale Befund des DSGVO-Branches ist als
`MO-DSGVO-LAMBDA-ARTIFACT-RECONCILIATION-01` dokumentiert und **nicht** Teil
dieses Handson; der DSGVO-Branch bleibt unverändert.

## 5. HMAC- und IAM-Boundary-Vertragsprüfung

```bash
python3 - <<'PY'
import re, pathlib
vars_tf = pathlib.Path("/tmp/ris-orders-module/variables.tf").read_text()
boundary = re.search(r'variable "lambda_execution_boundary" \{.*?default\s*=\s*(.+)', vars_tf, re.S).group(1).strip()
assert boundary == "null", f"boundary default must be null, got {boundary!r}"
if 'variable "erasure_ledger_hmac_secret_arn"' in vars_tf:
    hmac = re.search(r'variable "erasure_ledger_hmac_secret_arn" \{.*?default\s*=\s*(.+)', vars_tf, re.S).group(1).strip()
    assert hmac == '""', f"HMAC default must stay empty, got {hmac!r}"
print("variable contract OK")
PY
```

**Hintergrund (B10):** Die frühere dateiweite IAM-Boundary-Regex konnte bei `default = null` den
Default der nächsten Variable (Erasure-Ledger-HMAC `""`) auf `null` setzen. Der blocklokale Helper
`_replace_variable_default` verhindert das; 12 Regressionstests decken null/ARN-Boundary,
HMAC-Erhalt, Nachbarvariablen, Reihenfolge, mehrzeilige Blöcke, Idempotenz und fail-closed ab.

## 6. Terraform-Validierung ohne produktives Backend

```bash
cd /tmp/ris-orders-module
terraform fmt -check
terraform init -backend=false
terraform validate
```

## 7. Kontrollierter Austausch des RIS-Moduls

1. RIS-Arbeitskopie auf den freigegebenen RIS-Stand bringen (sauberer Worktree).
2. Generiertes Modul **nicht** manuell editieren; Wrapper erzeugt es aus dem Pin.
3. Neuen Orders-Pin im RIS-Repo setzen (RIS-Team) und Wrapper laufen lassen.
4. Vor dem Austausch: Diff des generierten Moduls gegen den bisherigen Stand prüfen
   (nur erwartete Vertrags-/Wiring-Änderungen).
5. Historisch getrackte Stubs (falls vorhanden) gegen das generierte Modul prüfen; keine
   manuellen Overrides stehen lassen.

## 8. RIS-Pin-Upgrade (RIS-Aufgabe)

- `installer/mays-orders-builder.pinned.json` auf den freigegebenen Orders-Main-SHA setzen.
- Pin nur nach bestandenem Orders-CI und bestätigtem Merge erhöhen.
- Kein Pin-Upgrade in diesem Auftrag.

## 9. Wrapper-E2E und RIS-Regression

```bash
python -m installer.build_mays_orders_module --project-name <RIS_PROJECT> --check
python -m installer.build_mays_orders_module --project-name <RIS_PROJECT> --force
python -m pytest tests/test_build_mays_orders_portability.py tests/test_build_mays_orders_transport_outputs.py -q
```

Das Pin-Upgrade und die Wrapper-E2E-Verifikation sind **RIS-Team-Aufgaben** (dieses Dokument ändert
weder RIS-Code noch Pin). Der Orders-Stand ist auf `main` verifiziert; ein Wrapper-E2E kann erst nach
dem RIS-Pin-Upgrade laufen und ist bis dahin als RIS-seitig offen zu führen.

## 10. Stop-Kriterien

- ZIP-Gate schlägt fehl (stale/tampered) → STOP, Regeneration aus Quelle, keine Manifest-Korrektur.
- Boundary-Default ≠ `null` oder HMAC-Default ≠ `""` → STOP, Vertragsverletzung melden.
- `fmt/init/validate` fehlgeschlagen → STOP, kein Modulaustausch.
- Unerwartete Modul-Diffs außerhalb des dokumentierten Vertrags → STOP, Rücksprache.
- Wrapper-E2E nicht ausführbar → als BLOCKED dokumentieren, keinen Pin aktivieren.

## 11. Rollback

- RIS-Pin auf den vorherigen Commit zurücksetzen (Pin-Datei), Modul im Staging neu generieren.
- Da kein AWS-/State-Zugriff Teil dieses Prozesses ist, bleiben produktive Stacks unberührt;
  ein Rollback betrifft ausschließlich das generierte RIS-Modul und den Pin.
