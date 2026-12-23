# MOS-ARTIFACT-PORTABILITY-01 — Kanonischer Packaging- und Artefaktintegritätsvertrag

| Feld | Wert |
|---|---|
| **TASK_ID** | `MOS-ARTIFACT-PORTABILITY-01` |
| **PROJECT / REPOSITORY** | `mays-orders-aws` / `maynowak/mays-order-aws` |
| **MODE** | `FIX_AND_VERIFY` |
| **EXECUTION_MODE** | `NATIVE_COMMANDER` |
| **COMMANDER_MODEL** | `opencode-go/deepseek-v4.1-flash` (DeepSeek V4.1 Flash) |
| **PREFERRED_REVIEWER** | `opencode-go/claude-haiku-5-5` (Claude Haiku 5.5), abweichendes Modell |
| **PROFILE / STRATEGY / EXECUTION_PROFILE** | `MAYS-OPENCODE-GO` / `GO_PLUS_FIRST` / `STANDARD` |
| **ALLOW_PAID / ALLOW_EXTRA_BILLING** | `true` / `false` |
| **BASE_MAIN** | `bd886c873bba0f23bd31d27e1b53cb4d3639771c` (Docs-Checkpoint Privacy Quick Wins) |
| **TARGET_BRANCH / WORKTREE** | `feature/mo-artifact-portability-01` / `/tmp/opencode/orders-artifact-portability-01` |
| **OWNER_AUTHORIZATION** | `LOCAL_IMPLEMENTATION_AND_VERIFICATION_ONLY` |
| **RELEASE_IMPACT / TARGET_VERSION** | `PATCH_PROPOSED` / `UNCHANGED` |
| **RIS_ACCESS / RIS_PIN_CHANGE** | `READ_ONLY_IF_REQUIRED` / `false` (nicht benötigt) |
| **AGENT_TRANSPORT_IMPLEMENTATION** | `HOLD` |
| **RETENTION_ACTIVATION / ERASURE_ACTIVATION** | `false` / `false` |
| **Datum** | 2026-12-23 |
| **Zielstatus** | **`MOS ARTIFACT PORTABILITY CONSOLIDATED — LOCAL VERIFIED — READY FOR OWNER REVIEW`** |

**Phasen-Index (Auftrag → Bericht):**

| Phase | Bericht | Status |
|---|---|---|
| **P0 — Preflight und Routine Engine** | [§P0](#p0--preflight-und-routine-engine) | `VERIFIED` |
| **P1 — Artifact Integrity Discovery** | [§P1](#p1--artifact-integrity-discovery) | `COMPLETE` |
| **P2 — Kanonischer Packaging-Vertrag** | [§P2](#p2--kanonischer-packaging-vertrag) | `IMPLEMENTED` |
| **P3 — Selektive Implementierung** | [§P3](#p3--selektive-implementierung) | `DONE` |
| **P4 — Plattformübergreifende Testmatrix** | [§P4](#p4--plattformübergreifende-testmatrix) | `LOCAL PASS / WINDOWS NOT_RUN` |
| **P5 — Vollständige Regression** | [§P5](#p5--vollständige-regression) | `PASS` |
| **P6 — Dokumentation und unabhängiger Review** | [§P6](#p6--dokumentation-und-unabhängiger-review) | `REVIEWED / DOCUMENTED` |

**Sicherheitsgrenzen eingehalten:** kein Push, kein PR, kein Main-Merge, kein Tag,
kein Release, kein Deployment, keine AWS-Operation, kein RIS-Pin-Upgrade, keine
produktive Retention-/Erasure-Aktivierung, kein Agent Transport, keine
künstlichen Manifeste, keine Branch-Löschung.

---

## P0 — Preflight und Routine Engine

| Prüfung | Ergebnis |
|---|---|
| `BASE_MAIN` / Remote-Main | `bd886c873bba0f23bd31d27e1b53cb4d3639771c`; `git ls-remote origin refs/heads/main` = `bd886c87…` |
| Isolierter Worktree | `/tmp/opencode/orders-artifact-portability-01` neu angelegt; Branch `feature/mo-artifact-portability-01` existierte nicht |
| Planungs-/Branch-Audit | `MOS-CONSOLIDATION-ROADMAP.md` und `MOS-BRANCH-CONSOLIDATION-AUDIT-01.md` read-only übernommen; keine Discovery-Wiederholung |
| Verbindliche Baseline | B4/B5/B10/B11 (`41c3c2b`/`90cb6cb`/`77b2c00`), CodeQL-Vertrag PR #35, Privacy Quick Wins (`dec68d5`, gemergt via PR #36/#37) erhalten |
| Signing | Lokale Commits mit SSH/ED25519 signiert; Allowed-Signers-Datei `docs/reports/assets/MOS-CODEQL-CONSOLIDATION-01/allowed_signers` vorhanden |
| Unabhängige Evidenz | Bestehende lokale Tests und Staging-/Terraform-Evidenz wiederverwendet und für den neuen Stand erneut ausgeführt |

### P0.1 Relevante Quellcommits vollständig aufgelöst

| Quellcommit | Inhalt | Patch-Äquivalenz / Entscheidung |
|---|---|---|
| `4a33f4d` / `122ec65` | Frühere deterministische Zeitstempel/Modus + LF-Fix auf alter Linie | Bereits äquivalent im heutigen Main-Stand (`293cea8` Basis: feste Timestamps/Rechte, sortierte Einträge); kein erneuter Cherry-Pick |
| `54828b1` | Lambda-LF-Normalisierung + `artifact_integrity`-Normalisierung | **Übernommen und erweitert**: CRLF + lone CR, Pfad-/Duplikat-Fail-closed, gemeinsame Verifier-Basis |
| `7bf0ad2` | Doku-Evidenz Ubuntu-Portabilität | Nur historische Evidenz; nicht übernommen |
| `9b9371e` | `normalized_source_bytes()` inkl. lone CR, Test | **Übernommen**: kanonische LF-Normalisierung Lambda + Test |
| `a2e81e6` | `artifact_integrity` CRLF+lone CR + Tests | **Übernommen**: Normalisierung im Installer-Verifier + Tests |
| `900c3de` | Cognito-Backup LF-Normalisierung | **Übernommen und vereinheitlicht**: kanonische LF inkl. lone CR |
| `ceebff2` | Cognito ZIP auf `ZIP_STORED` (hostunabhängig) | **Übernommen für beide ZIPs** nach Größen-/Kompatibilitätsbewertung |
| `d3209d8` | Cognito `create_system = 0` | **Übernommen für beide ZIPs** |
| `6a52bb3` | Cognito `_normalize_newlines`, portable Testaufrufe, Windows-Junction-Schutz | **Selektiv übernommen**: Tests, `sys.executable`/Tempdir, `_is_link_or_junction` |
| `c937550` / `0709a7e` | Doku-Evidenz hostunabhängige Cognito-ZIP-Prüfung | Nur historische Evidenz; nicht übernommen |
| `293cea8` / `92be267` | Basisfixes reproduzierbarer Lambda-/Cognito-Builds | Bereits auf Main; unverändert erhalten |

Keine vollständigen Feature-Branch-Merges; keine Übernahme von Agent Transport,
Owner Assertion, Ledger-Runtime oder Orders-Service-Vertragsänderungen.

---

## P1 — Artifact Integrity Discovery

| Komponente | Main-Stand vor Task | Fehlender Umfang | Befund |
|---|---|---|---|
| `lambda/build_zip.py` | sortiert `src/*.py`, feste Timestamps/`0o644`, aber `ZIP_DEFLATED`, kein explizites `create_system`, rohe Bytes | LF-Normalisierung (CRLF/lone CR), hostunabhängige Kompression, explizite Plattformmetadaten | behoben im Workstream A |
| `lambda/build_cognito_backup_zip.py` | feste Timestamps/`0o644`, aber `ZIP_DEFLATED`, keine LF-Normalisierung, kein `create_system` | LF-Normalisierung, `ZIP_STORED`, `create_system=0`, deterministische Reihenfolge | behoben im Workstream B |
| `installer/core/artifact_integrity.py` | `verify_lambda_zip` prüft Rohbytes per SHA-256; ignoriert Verzeichnisse, kollabiert Basenames, keine Duplikat-Prüfung; keine Cognito-Prüfung | LF-Normalisierung, exakte ZIP-Pfad-/Duplikat-Fail-closed, `verify_cognito_backup_zip` | behoben im Workstream A |
| `module_builder/builder.py` | prüft `lambda.zip` contentbasiert; kopiert `cognito_backup.zip` nur auf Existenz; Manifest-Hashes aus tatsächlichen Bytes | Cognito-Backup-Gate, Manifest-/Byte-Bindungstests für beide Artefakte | behoben im Workstream B |
| Manifest / Provenance | `artifacts_sha256` + `files`/`files_written` vorhanden; `complete`-Preset bindet beide Artefakte, `orders-service` nur `lambda.zip` | Tests für tatsächliche Byte-Bindung beider Artefakte; keine nachträgliche Manipulation | erhalten + Tests ergänzt; kein Modulvertragswechsel |
| Git-Konfiguration | keine `.gitattributes`; CRLF-Checkout konnte Quellbytes verändern | `*.py text eol=lf` und `*.zip binary`; Packaging-Normalisierung als Defense-in-Depth | `.gitattributes` ergänzt |
| CI | `ci/buildspecs/validate.yml` prüfte/verglich nur `lambda.zip`; nur `test_build_zip`/`artifact_integrity` | Cognito-Verify vor Rebuild, Rebuild + `cmp`, `test_cognito_backup_zip` | ergänzt; CodeQL-Workflows unverändert |

**Quelltext vs. Evidenz:** Normalisiert werden ausschließlich Python-Quelltexte
beim Packaging. ZIP-Dateien, Signaturen, SARIF-/Scanner-Artefakte und
Manifest-/Dateihashes bleiben auf ihre tatsächlichen Bytes gebunden.

---

## P2 — Kanonischer Packaging-Vertrag

Vollständiger Vertrag: `docs/contracts/ARTIFACT-PACKAGING-CONTRACT.md`.

| Eigenschaft | Ziel | Umsetzung |
|---|---|---|
| Python-Quelltexte | Definierte LF-Normalisierung | `CRLF` (`\r\n`) und lone `CR` (`\r`) → `LF` nur im Archiv; `.gitattributes` `*.py eol=lf` |
| Archiv-Reihenfolge | Deterministisch | Lambda: sortierte `src/*.py`; Cognito: Handler zuerst, danach `cognito_backup/**/*.py` sortiert nach POSIX-Pfad |
| ZIP-Zeitstempel | Fest und reproduzierbar | `1980-01-01 00:00:00` in beiden Buildern |
| Plattform-Metadaten | Explizit festgelegt | `create_system = 0` in beiden Buildern |
| Dateirechte | Definiert | `external_attr = 0o644 << 16` |
| Kompression | Plattformübergreifend reproduzierbar | `zipfile.ZIP_STORED` in beiden Buildern |
| ZIP-Pfade | Relativ und portabel | Lambda flache Root-Namen; Cognito `cognito_backup/...` POSIX; Verifier lehnt Duplikate/Zusatz/Nested-Pfade ab |
| Manifest | An tatsächliche Artefaktbytes gebunden | Builder kopiert und hasht echte Dateien; Tests prüfen `artifacts_sha256` und `files` |
| SHA-256 | Exakt und nachvollziehbar | Build-Ausgabe + Manifest + Tests gegen tatsächliche ZIP-Bytes |
| Inkonsistente Artefakte | Fail-closed | fehlend/corrupt/stale/tampered/extra/duplicate/ungültige Pfade → Fehler, Builder bricht vor Schreiben ab |

### ZIP_STORED-Bewertung

| Artefakt | DEFLATED alt | STORED neu | Differenz | Bewertung |
|---|---:|---:|---:|---|
| `lambda/dist/lambda.zip` | 47.584 B | 170.688 B | +123.104 B | weit unter Lambda-Grenze (50 MB ZIP / 250 MB unpacked), ZIP_STORED von Python/AWS Lambda unterstützt, keine Build-Vertragsanforderung an DEFLATE |
| `lambda/dist/cognito_backup.zip` | 4.812 B | 12.762 B | +7.950 B | weit unter Lambda-Grenze; identische Inhalte/Kompatibilität; host-/zlib-unabhängig |

Entscheidung: **`ZIP_STORED` für beide Artefakte** nach Größen-/Kompatibilitäts-/
Vertragsprüfung; bestehende Integritäts- und Byte-Vergleichstests bleiben
erhalten und werden nicht abgeschwächt.

### Deployment-/Terraform-Auswirkung

`terraform/modules/lambda/main.tf`, `terraform/modules/sqs-worker/main.tf` und
`terraform/modules/cognito_backup_automation/main.tf` binden
`source_code_hash = filebase64sha256(...)` an die tatsächlichen ZIP-Bytes. Die
neuen ZIP-Containerbytes (Kompression/Metadaten; Python-Inhalt semantisch
unverändert) ändern diesen Hash. Ein späterer `terraform plan`/`apply` wird
daher einen Lambda-Code-Update-Hashdrift anzeigen, selbst bei identischem
Handler-Code. Dieser Task ändert kein Terraform und führt keinen Plan/Apply/
Deploy aus; ein Deployment bleibt eine separate Owner-Freigabe. RIS-Pins werden
nicht verändert. Die ValidationLayer (`_check_lambda_artifact`) prüft weiterhin
nur `lambda.zip`; `verify_cognito_backup_zip` ist über Builder-Gate
(`complete`-Preset) und CI-Buildspec verdrahtet.

---

## P3 — Selektive Implementierung

| Workstream / Commit | Inhalt |
|---|---|
| A — `832df28f8894f1aa37a6ec62382b1053cd7bff44` | `lambda/build_zip.py` kanonisch; `.gitattributes`; `installer/core/artifact_integrity.py` mit LF-Normalisierung, Duplikat-/Pfad-Fail-closed und `verify_cognito_backup_zip`; `lambda/dist/lambda.zip` kanonisch neu gebaut; Tests `lambda/tests/test_build_zip.py`, `installer/tests/test_artifact_integrity.py` |
| B — `8caed8181e00d7fc363e6388b5376ee861e68560` | `lambda/build_cognito_backup_zip.py` gleicher Vertrag; `lambda/dist/cognito_backup.zip` neu gebaut; `_verify_cognito_backup_artifact` in `module_builder/builder.py`; Manifest-/Byte-/Cognito-Tests; `ci/buildspecs/validate.yml` Cognito-Verify/Rebuild/`cmp`; `test_cognito_backup_zip.py`; portable Testaufrufe |
| C — `2df850b6817de11fd378783a29aff3393b9f7c40` | `module_builder/upgrade.py` Windows-Junction-Schutz; Test-Fallback in `test_builder_upgrade.py` (Quelle `6a52bb3`) |
| Doku | Eigener signierter Docs-Checkpoint-Commit auf demselben Branch (HEAD; SHA nach Commit) |

Unverändert: `lambda/src/**` (keine Handler-Fachlogik), `terraform/**`,
`api/**`, Order-Service-Vertrag, Security Gate/Workflows, Agent Transport,
Owner Assertion, Ledger-Runtime, Retention/Erasure. Artefakte ausschließlich
über die kanonischen Builder regeneriert.

**Artefakt-Hashes (kanonisch, zwei Builds jeweils identisch):**

- `lambda/dist/lambda.zip`: 170.688 Bytes, SHA-256
  `3b725031d528dd1e31072a6c7fd367209a9f7485e9153e837a7a4f5957a283d2`
- `lambda/dist/cognito_backup.zip`: 12.762 Bytes, SHA-256
  `ddc814d44532db5bcf1cb6dcbd0eb0c9719e1c0ec3e8bc12aa07256a4026b434`

---

## P4 — Plattformübergreifende Testmatrix

| Test | Ergebnis | Evidenz |
|---|---|---|
| Zwei unabhängige Lambda-Builds | **PASS** — identische SHA-256 | Zwei Läufe `lambda/build_zip.py` → `3b725031…`; `test_archive_is_deterministic` |
| Zwei unabhängige Cognito-Backup-Builds | **PASS** — identische SHA-256 | Zwei Läufe `lambda/build_cognito_backup_zip.py` → `ddc814d4…`; `test_cognito_backup_zip` |
| LF-Checkout | **PASS** | Linux-Arbeitsbaum-Builds, Tests |
| CRLF-Checkout (Linux-Simulation) | **PASS** | Temp-Kopie aller 21 gepackten Python-Quellen (13 `lambda/src`, 1 Handler, 7 `cognito_backup`-Module; zusätzlich 2 Testdateien im simulierten Checkout) auf CRLF/lone CR umgestellt; beide ZIPs byte-identisch zu LF-Builds (`cmp` + SHA-256); Tests |
| Windows/Linux-Parität | **NOT_RUN / PENDING_REMOTE_CI** | Kein Windows-Host/Runner verfügbar; Linux + CRLF-Simulation ersetzt keine vollständige Windows-Abnahme |
| Manifest-/Artefakt-Hash | **PASS** | Builder 155 Tests inkl. `artifacts_sha256`/`files` für beide ZIPs, `complete`- und `orders-service`-Preset |
| Veraltetes ZIP | **FAIL-CLOSED PASS** | `test_modified_source_detected`, `test_cognito_stale_and_extra_entries_rejected`, Builder-Tests |
| Manipuliertes ZIP | **FAIL-CLOSED PASS** | `test_stale_archive_fails_closed`, `test_tampered_archive_fails_closed`, `test_tampered_cognito_archive_fails_closed` |
| Fehlende oder zusätzliche Quelldateien | **FAIL-CLOSED PASS** | `test_missing_module_detected`, `test_missing_handler_module_detected`, `test_extra_archive_file_rejected`, `test_nested_archive_path_rejected`, `test_duplicate_archive_entry_rejected`; Cognito missing/extra Tests |
| Generierte Module | **PASS** (reproduzierbar) | Builder 155 Tests; `orders-service` zweimal gebaut: identische ZIP-Hashes; vollständige Staging-Builds |
| Privacy Quick Wins | **PASS** (unverändert) | Lambda 476 (inkl. Privacy-Tests), Security 74, `tests` 45 (5 skipped); keine Privacy-Datei geändert |
| B4/B5/B10/B11 | **PASS** (unverändert) | Module Builder 155 Tests inkl. Block-lokal/HMAC/Artifact/Manifest-Regression |
| CodeQL-Workflow-Vertrag | **PASS** (unverändert) | 10/10 Workflow-Vertragstests; `.github/workflows` unverändert |

---

## P5 — Vollständige Regression

| Suite / Prüfung | Ergebnis |
|---|---|
| Lambda-Testsuite (`PYTHONPATH=src python3 -m unittest discover -s tests`) | **476 OK** (inkl. `test_build_zip` 8/8, `test_cognito_backup_zip` 4/4) |
| Cognito-Backup-Package-Tests (`test_manifest.py`, `test_restore.py`) | **2/2 PASS** (manuell mit `PYTHONPATH=.` ausgeführt; vorbestehend nicht in `unittest discover`/CI gebunden) |
| Installer-Testsuite (`discover -s installer/tests -p 'test_*.py'`) | **802 OK (2 skipped)** (inkl. `test_artifact_integrity` 18/18, `test_ci_buildspec` 8/8) |
| Module-Builder-Testsuite inkl. Upgrade-Tests | **155 OK** — erneuter Lauf nach Bereinigung generierter `.terraform`-Caches im isolierten Worktree; ein Zwischenlauf traf Host-`ENOSPC` (kein Code-/Testfehler) |
| Security- und Policy-Regression (`tests/security`; Policy-Gate in Installer) | **74 OK**; Installer 802 inkl. Policy-Gate |
| E2E-lokale Suite (`tests`) | **45 OK (5 skipped)** |
| `orders-service` in leerem Staging | **Build OK**, `terraform fmt -check` / `init -backend=false` / `validate` **PASS**; Lambda-ZIP `3b725031…` |
| `complete` in leerem Staging | **Build OK** (70 Dateien), `terraform fmt -check` / `init -backend=false` / `validate` **PASS**; Lambda `3b725031…`, Cognito `ddc814d4…` |
| Workflow-Vertragstests | **10/10 PASS**; `.github/workflows` unverändert |
| `compileall` / `git diff --check` | **PASS** |
| Terraform `fmt/init/validate` | auf generierten Presets PASS (Toolchain Terraform 1.16.1 verfügbar); keine AWS-Backend-/Apply-Operation |

---

## P6 — Dokumentation und unabhängiger Review

### P6.1 Dokumentation

- `docs/reports/MOS-ARTIFACT-PORTABILITY-01.md` (dieser Bericht)
- `docs/contracts/ARTIFACT-PACKAGING-CONTRACT.md` (neuer kanonischer Vertrag)
- `docs/INSTALLER_GUIDE.md` (Packaging-/Artefaktintegrität)
- `docs/INSTALLER-LIFECYCLE.md` (Upgrade-/Artefakt-/Manifestbindung)
- `docs/handover/RIS-MODULE-BUILDER-INTEGRATION-HANDSON.md` (generische RIS-Packaging-Aufrufe)
- `docs/reports/MO-DSGVO-LAMBDA-ARTIFACT-RECONCILIATION-01.md` (Aktualisierungshinweis, DSGVO-Branch unverändert)
- `docs/wiki/04-module-builder.md`, `05-installer.md`, `08-entwicklung-und-qualitaet.md`, `11-dokumentationsportal.md`, `README.md`, `QUELLEN.md`
- `docs/PROJECT_STATUS.md`, `docs/AI_AUDITLOG.md` (Indexzeile + Eintrag)
- Root-`README.md`

### P6.2 Unabhängiger Review

- **Reviewer:** `opencode-go/claude-haiku-5-5`, read-only, abweichendes Modell vom Commander.
- **Session:** `ses_d5ba55a99ffe2LbLxb7vnwEFIp`
- **Votum Runde 1:** `APPROVE WITH CONDITIONS` — ausdrücklich bestätigt, dass der neue
  Packaging-Vertrag **keine** Artefaktintegritätsprüfung abschwächt (Duplikate/Pfade
  strenger fail-closed; Normalisierung nur auf Python-Quellseite; ZIP/SARIF/Signaturen/
  Manifest-Hashes roh verglichen).
- **Adressierte Bedingungen:**
  1. Builder-Suite nach Bereinigung der generierten `.terraform`-Caches erneut
     ausgeführt: **155/155 OK**; Host-`ENOSPC`-Zwischenlauf transparent dokumentiert.
  2. Terraform-`source_code_hash`-/Deployment-Auswirkung in Vertrag, Report,
     Installer-Doku, Handover und Wiki dokumentiert.
  3. Historische Hashes/Checkpoints wiederhergestellt bzw. als historisch markiert
     (Handover `90eb668d…`, README `46,929 B / 20f4bab…`, PROJECT_STATUS
     `MOS-CODEQL-CONSOLIDATION-01`).
  4. Quellenzahl auf **21 gepackte Python-Quellen** korrigiert.
  5. ValidationLayer-Abgrenzung (nur `lambda.zip`; Cognito über Builder/CI) im Vertrag,
     Report und Installer-Guide präzisiert.
  6. Cognito-Package-Tests als manuell/`PYTHONPATH=.`, nicht CI-gebunden dokumentiert;
     Docs-Commit nach Adressierung signiert erstellt.
- **Votum Runde 2 (final):** **`APPROVE`** — alle Bedingungen geschlossen, keine
  blockierenden Findings; ausdrücklich bestätigt: keine Abschwächung der
  Artefaktintegritätsprüfung. Nicht-blockierender Hinweis: der Builder-Lauf
  155/155 wurde in Runde 2 nicht unabhängig wiederholt (Commander-Evidenz);
  Code/Artefakte seit `2df850b` unverändert, Doku-Only-Delta.
- **Ergebnis:** keine offenen Code-/Blockerbedingungen; Review bestätigt unveränderte
  Artefaktintegrität und keine Testabschwächung.

### P6.3 Lokaler signierter Checkpoint

- Branch: `feature/mo-artifact-portability-01` (lokal, von `bd886c87`).
- Worktree: `/tmp/opencode/orders-artifact-portability-01`.
- Implementierungs-Commits: `832df28f8894f1aa37a6ec62382b1053cd7bff44`,
  `8caed8181e00d7fc363e6388b5376ee861e68560`,
  `2df850b6817de11fd378783a29aff3393b9f7c40` (SSH/ED25519-signiert;
  Verifikation mit `allowed_signers` → `G`).
- Docs-Commit: HEAD auf demselben Branch (SHA nach Commit); kein Push, kein PR,
  kein Merge, kein Tag, kein Release, kein Deployment, keine AWS-Operation.

**Status:** `MOS ARTIFACT PORTABILITY CONSOLIDATED — LOCAL VERIFIED — READY FOR OWNER REVIEW`
(Windows-Ausführung separat `NOT_RUN / PENDING_REMOTE_CI`).
