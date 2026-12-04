# RIS Module Builder — Integration Hands-on

**Status: `CANDIDATE — NOT FOR PIN ACTIVATION`**
Stand: 2026-12-04 · Orders-Branch `feature/mo-builder-hmac-artifact-integrity-01`
Orders-Basis `main`: `bfa5a8435046f808bc6ea20c092e1f82198a742d` (gemergter Builder-Stand B4/B5)
**Finaler Orders-Main-SHA: erst nach Merge des Candidate-PR verbindlich** — dieser Text wird dann
aktualisiert; bis dahin gilt ausschließlich der Candidate-SHA.

> **Ownership:** Orders besitzt Builder, Presets, Variablenvertrag und Artefakt-Gate.
> RIS besitzt Wrapper, Transport-Contract, Pin-Datei und Modul-Austausch. Dieses Dokument beschreibt
> ausschließlich die RIS-seitige Anwendung; es ändert keinen RIS-Code und keinen Pin.

## 1. Ausgangslage und Grenzen

- Der RIS-Wrapper (`installer/build_mays_orders_module.py`) klont `mays-order-aws` und checkt den
  Pin aus `installer/mays-orders-builder.pinned.json` aus; er ruft den Builder mit
  `--preset orders-service` auf und injiziert RIS-Transport-Outputs additiv.
- **Pin-Upgrade ist RIS-Aufgabe** und nicht Teil dieses Hands-on.
- Kein AWS-Zugriff, kein `terraform apply`, kein Deployment in dieser Anleitung.
- Der Orders-Candidate ist bis zum Merge **nicht** über den Remote-Pin konsumierbar
  (Wrapper hat keinen `--source`-Schalter) → Wrapper-E2E ist bis dahin **BLOCKED**.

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

# 2) Kanonisches Lambda-Packaging (verpflichtend; Builder-Gate prüft byte-identisch)
cd lambda
python3 build_zip.py
cd ..
sha256sum lambda/dist/lambda.zip      # zweimal bauen → identischer Hash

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

## 4. Manifest- und Provenance-Prüfung

```bash
python3 - <<'PY'
import hashlib, json, pathlib
root = pathlib.Path("/tmp/ris-orders-module")
m = json.loads((root / "module-builder.manifest.json").read_text())
actual = hashlib.sha256((root / "lambda/dist/lambda.zip").read_bytes()).hexdigest()
assert m["artifacts_sha256"]["lambda/dist/lambda.zip"] == actual, "artifact hash mismatch"
assert m["source"]["commit"], "source commit missing"
print("manifest OK", m["source"]["commit"], actual)
PY
```

Regeln: Manifest nie nachträglich erzeugen, um ein altes ZIP zu rechtfertigen; bei Abweichung
Regeneration aus der Quelle (Schritt 3), nicht Manifest-Anpassung.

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

Bis zum Orders-Merge: **BLOCKED** (Candidate nicht remote konsumierbar; Pin unverändert).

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
