# MO-INSTALLER-FINAL-ACCEPTANCE-03 — Abnahme & Lifecycle-Vorbereitung

**Status: `ACCEPTED FOR STANDARD LIFECYCLE QA` — READY FOR STANDARD LIFECYCLE QA**
**Datum:** 2026-12-01 · **Branch:** `feature/mo-installer-plan-metadata-consolidation-01` (PR #22, draft)
**HEAD:** `cae8decdf5c5214849ca2c4f16d4f96b2539ee45` · **Basis:** `origin/main` `e9e2926681f133b877c069903aff6c8aae6fae8c`
**Integriert:** PR #20 `6be8b46229721e60046e3f02997fd179fabf117c`

**Modus:** Read-only-Abnahme + Lifecycle-Vorbereitung. Kein AWS-Aufruf, kein Remote-Plan, kein Apply/Destroy,
kein Main-Merge, keine Tag-/Release-Änderung, keine Installer-Weiterentwicklung.

---

## 1. Abnahmematrix (alle Punkte belegt)

| Kriterium | Evidenz | Status |
|---|---|---|
| **PR #20 vollständig enthalten** | `6be8b46` ist Ancestor von `cae8dec`; Merge-Commit `a92039f` (2 Parents); PR20-Inhalte im Baum (`core/drift.py`, `test_drift_safety.py`, …) | **PASS** |
| **CI 6/6 auf exakt `cae8dec`** | CodeQL · CodeQL Analysis/python · Dependency Change Detection · **Installer Unit Tests** · Security Dependency Detector · Security Gate — alle `success` (Run `46576034342`) | **PASS** |
| **Historische Installer-Verträge** | Contract §7 (Legacy/Snake-Camel/Filename/Schema/Cross-Repo); lokale Suite **775 OK, 2 skipped** (Terraform 1.16.1), `compileall` PASS, `terraform fmt -check -recursive` PASS; CI-Skips (10 auf Clean-Runner) dokumentiert und nicht abgeschwächt (`4f6388f`) | **PASS** |
| **Eine autoritative Plan-Ablage** | Contract §1.1/§3.3: nur `<run-base>/<run-id>/plans/<identity>.tfplan` + Manifest; Code: `main.py:1647/1794/1796` (deploy) und `1927/2111/2113` (destroy) — verifiziert wird der Run-Pfad, ausgeführt wird `plan_file.resolve()`, kein Kopieren ins Terraform-Dir | **PASS** |
| **Plan-/Manifest-Integrität** | `TerraformRunner.verify_plan_integrity` (Run-Membership fail-closed), Manifest adjacent + SHA-256, `_verify_execution_boundary` nach `init` (TOCTOU), 14 Consolidation-Regressionstests | **PASS** |
| **Workspace-/State-/Deployment-Bindung** | `_verify_execution_boundary` prüft Deployment-Identität, State-Baseline und Manifest nach `init`; Destroy verlangt Manifest (`Destroy blocked: manifest missing`), `--allow-legacy-manifest` nur Schema v1 | **PASS** |
| **Upgrade-/Cleanup-Sicherheit** | Upgrade-Readiness/Safety unverändert vor der Freigabe; Destroy-Policy + Cleanup-Contract + Ownership/Scope; Retention (`cleanup_old_runs`) bewusst unangetastet (G7) | **PASS** |
| **Dokumentierte Metadata-/Drift-Randfälle** | Contract §9 G1–G14; G1/G9/G10/G11/G12/G13/G14 geschlossen, G2 klargestellt; G3–G8 offen und dokumentiert | **PASS** |

## 2. Bewusst offene, dokumentierte Punkte (keine Abnahmeblocker)

| ID | Punkt | Status |
|---|---|---|
| G3 | `PlanMetadata.git_commit` immer `null` | offen (Manifest trägt den Commit) |
| G4 | fehlendes `manifest_version` defaultet auf 2 | offen (Entscheidung Legacy-Reader) |
| G5 | `expected_run_id` in `verify_plan_integrity` ungenutzt | offen |
| G6 | `plan_integrity.py` toter Code | offen |
| G7 | `cleanup_old_runs` ignoriert `keep_last` | offen (Retention-Entscheidung Owner) |
| G8 | Sequence-Basis relativ zum CWD | offen |
| — | Release-Doku-Korrektur `rc4-security-patch` (E1–E5) | **vorbereitet**, Veröffentlichung = Owner-Aktion |
| — | RIS-Gaps (kein Manifest, keine Boundary, widersprüchliche Orders-Pins) | dokumentiert, außerhalb dieses Scopes |

## 3. Lifecycle-QA-Vorbereitung (neuer isolierter Workspace)

**Isolation:** neues Projekt/Workspace **`mays-orders-qa-consolidated-01`** (`Development`), Region
`eu-central-1`, Profil `mayaws` (Account `240571105849`). Eigener State-Key
`env:/mays-orders-qa-consolidated-01/terraform.tfstate`; **keine** Wiederverwendung von
`mays-orders-rc4`, kein Löschen historischer Runs/States.

**Externes Prozess-Timeout:** **1 200 000 ms** (20 min) je Prozess; Installer-intern: Plan/State 180 s,
Apply/Destroy 900 s (Env-Overrides, fail-closed).

**Verfahren (RC4-konform, konsolidierter Vertrag):**

| Schritt | Kommando / Aktion | Gate |
|---|---|---|
| S0 Preflight | `git status` clean, HEAD-Abgleich, `./Mays-Order-AWS-installer --profile mayaws --region eu-central-1 identity` | Identität/Region |
| S1 Validate | `./Mays-Order-AWS-installer --profile mayaws --region eu-central-1 --project-name mays-orders-qa-consolidated-01 --environment Development --run-dir .mays-installer/runs validate --output text` | `terraform init/validate` PASS |
| S2 Plan | `./Mays-Order-AWS-installer --profile mayaws --region eu-central-1 --project-name mays-orders-qa-consolidated-01 --environment Development --run-dir .mays-installer/runs plan --remote --out terraform/mays-orders-qa-consolidated-01.tfplan` — Autorität ist die **Run-Dir-Kopie**, nicht `--out` (Contract §3.2/§3.3) | Policy Gate PASS; erwartet **~58 create**, 0 update/replace/delete |
| S3 **Approval Plan** | Menschliche Freigabe des exakten Run-Plans | Plan-JSON, Policy, Identität, State-Baseline, Manifest-SHA |
| S4 Deploy | `ALLOW_AWS_OPERATIONS=true DRY_RUN=false ./Mays-Order-AWS-installer --profile mayaws --region eu-central-1 --project-name mays-orders-qa-consolidated-01 --environment Development --run-dir .mays-installer/runs deploy --plan .mays-installer/runs/<run-id>/plans/mays-orders-qa-consolidated-01.tfplan --yes` | Manifest/Boundary/State-Baseline vor Apply |
| S5 Verify | `state list`, `output`, `identity`; AWS-Spot-Checks (STS-Account, Workspace, Tags, ~58 managed, keine Fremdressource) | keine Drift/Fremdressourcen |
| S6 E2E | `tests/test_e2e_async_order.py` (Auth, API, DDB, Worker, DLQ, Observability, Backup-Config) + Cleanup | 9/9 PASS |
| S7 **Privacy-E2E (separat)** | `tests/test_privacy_e2e.py` + Harness, **eigene Freigabe und eigene Evidenz** | Erasure/Consent checks, getrennt von S6 |
| S8 Destroy-Plan | `./Mays-Order-AWS-installer --profile mayaws --region eu-central-1 --project-name mays-orders-qa-consolidated-01 --environment Development --run-dir .mays-installer/runs plan-destroy --remote --out terraform/mays-orders-qa-consolidated-01-destroy.tfplan` | Policy Gate; erwartet ~58 delete, keine Fremdressource |
| S9 **Approval Destroy** | Menschliche Freigabe des exakten Destroy-Plans | vollständige Deletion-Inventory, Ownership/Scope |
| S10 Destroy | `ALLOW_AWS_OPERATIONS=true DRY_RUN=false ./Mays-Order-AWS-installer --profile mayaws --region eu-central-1 --project-name mays-orders-qa-consolidated-01 --environment Development --run-dir .mays-installer/runs destroy --plan .mays-installer/runs/<run-id>/plans/mays-orders-qa-consolidated-01-destroy.tfplan --yes` | Manifest/Boundary/Drift-Ownership |
| S11 Residual Audit | `terraform state list` = 0; AWS-Spot-Checks: keine `mays-orders-qa-consolidated-01-*`; Buckets leer/entfernt; Lock frei; Shared Backend + RIS unverändert | 0 Restressourcen |

**Abbruchkriterien (STOP, keine Retries/Force):** Policy FAIL, unerwartete Plan-Diffs/Fremdressourcen,
Identitäts-/State-/Version-Mismatch, Timeout, fehlende Freigabe → Run-Evidenz unverändert erhalten.

**Evidenz:** Run-Verzeichnisse `.mays-installer/runs/<run-id>/` (gitignored, nicht löschen);
Abschlussbericht + Auditlog nach realer Ausführung.

## 4. Konkrete nächste Plan-Freigabe (Owner)

**Freigabegegenstand:** Ausführung von S0–S2 für `mays-orders-qa-consolidated-01` (gelesen: AWS
STS/Backend, geschrieben: nur Run-Dir-Artefakte). **Kein Apply.**

1. Freigabe erteilen zu: `validate` + `plan --remote` mit dem oben genannten Kommando (S1/S2).
2. Prüfkriterien nach dem Plan: Diff = **~58 create / 0 update / 0 replace / 0 delete**; Policy Gate
   `PASS`; Manifest-SHA-256 und Run-ID im Run-Verzeichnis; State-Baseline `0 Ressourcen` (neuer
   Workspace, kein Altstate); Deployment-Identität `240571105849:mays-orders-qa-consolidated-01:Development`.
3. Erst danach **separate** Deploy-Freigabe (S4), danach getrennte Destroy-Freigabe (S10).
4. Bei Abweichung (Fremdressource, unerwartete Diffs, Identity-Mismatch): STOP, keine Wiederholung.

## 4a. Evidenz-Commit

`451ec49` (Bericht + Auditlog + Status-Notiz); CI ist auf dem exakten Head
**6/6 `success`** (Run `46716176282`). PR #22 bleibt `draft` / `MERGEABLE`.

## 5. Nicht durchgeführt

Kein AWS-Aufruf, kein Remote-Plan, kein Apply/Destroy, keine State-Manipulation, keine Artefakt-Löschung,
kein Provider-Upgrade, kein Main-Merge, keine Tag-/Release-Änderung, keine Installer-Codeänderung.
