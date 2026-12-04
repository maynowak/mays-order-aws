# MO-RIS-XREPO-BUILDER-CONSOLIDATION-04 — HMAC Fix & Artifact Integrity

**Status: `ORDERS MODULE BUILDER — HMAC FIX CONSOLIDATED — ARTIFACT INTEGRITY VERIFIED — DOCUMENTATION UPDATED — READY FOR OWNER REVIEW`**
**Datum:** 2026-12-04 · **Repository:** `maynowak/mays-order-aws` · **Branch:** `feature/mo-builder-hmac-artifact-integrity-01`
**Basis:** `origin/main` `bfa5a8435046f808bc6ea20c092e1f82198a742d` (kein Drift) · **RIS-Handson:** `docs/handover/RIS-MODULE-BUILDER-INTEGRATION-HANDSON.md`

## Phasen-Index (Auftrag → Bericht)

| Prompt-Abschnitt | Abschnitt | Status |
|---|---|---|
| **A — Preflight/Konsolidierung** | §A | PASS |
| **B — B10 HMAC-Default** | §B | FIXED (`77b2c00`) |
| **C — B11 Lambda-ZIP** | §C | VERIFIED + TESTS (`90cb6cb`) |
| **D — Quality Gates** | §D | PASS |
| **E — Dokumentationsupgrade** | §E | DONE (`d3edcbc`) |
| **F — RIS Hands-on** | §F | DONE |
| **G — Abschluss/Review** | §G | Draft-PR, CI auf HEAD |

## A — Preflight

| Prüfung | Ergebnis |
|---|---|
| `origin/main` | `bfa5a84…` (= letzter konsolidierter Stand, kein Drift) |
| B4/B5 in main | bestätigt (`ORDERS_SERVICE_EXCLUDED_MODULE_REFS` vorhanden; PR #25/#26 gemergt) |
| Integrationsworktree | **nicht mehr vorhanden** — kein Worktree mit HMAC-Fix/Änderungen gefunden (alle clean); Berichte 01–03 unverändert |
| Fremde Änderungen | vollständig ausgeschlossen (keine Lockfile-/Fremd-Worktree-Übernahme) |
| Vorgehen | Fix eigenständig auf Basis `main` reproduziert und minimal implementiert; keine Branch-Übernahme |

## B — B10: HMAC-Default-Korrektur (`77b2c00`)

**Reproduktion (red):** synthetische Quelle mit Vertragsvariable `erasure_ledger_hmac_secret_arn = ""` nach `lambda_execution_boundary { default = null }`; Build setzte den HMAC-Default auf `null` (Test schlug fehl, bevor der Fix existierte).

**Ursache:** dateiweiter Regex `(variable "lambda_execution_boundary" {…default = )".*?"` überschritt bei `default = null` das Blockende und traf den nächsten quoted Default (HMAC `""`).

**Fix:** `_replace_variable_default()` — blocklokal über den vorhandenen HCL-Block-Splitter (`_split_blocks`/`_render_blocks`), ausschließlich einzeilige Literale, fail-closed bei fehlendem/mehrdeutigem/nicht-literalem Default, idempotent. Angewendet auf `lambda_execution_boundary` (`null`) und `project_name` (ersetzt die frühere dateiweite Substitution).

**Regressionstests (12 neu):** Boundary bereits `null`; Boundary mit ARN-Default; HMAC bleibt `""`; Nachbarvariablen unverändert; umgekehrte Reihenfolge; mehrzeilige Variablendefinitionen; Idempotenz; fail-closed (fehlend/mehrdeutig/nicht-literal); Integrationsbuild mit synthetischer HMAC-Vertragsvariable.

## C — B11: Lambda-ZIP Artifact Integrity (`90cb6cb`)

| Prüfung | Ergebnis |
|---|---|
| Candidate-Reproduktion | DSGVO-Branch `feature/mo-dsgvo-final-verification-01`: getracktes `lambda.zip` stale gegen **alle 13** Quellen → Builder fail-closed (`Lambda artifact stale, rebuild required`) |
| Aktueller Main | ZIP gültig (`verify: True`, 13 Module) und **reproduzierbar**: zwei kanonische Builds (`cd lambda && python3 build_zip.py`) → identisch `90eb668d0fc0f0ce53d287f22f290037ecde8b324573b621a6d9036683946b77` |
| Manifest/Provenance | `source.commit` gesetzt; `artifacts_sha256` = tatsächlicher Datei-Hash; wiederholte Builds erzeugen identische Artefakte/Provenance-Felder |
| Änderung auf main | **keine ZIP-Regeneration erforderlich**; keine Integritätsprüfung deaktiviert |
| Neue Tests (3) | manipuliertes ZIP (gleiche Namen, anderer Inhalt) fail-closed; Manifest-Hash = Datei-Hash; Reproduzierbarkeit zweier Builds |

## D — Quality Gates

| Gate | Ergebnis |
|---|---|
| Module-Builder-Suite | **151 PASS** (Baseline 136; B10 148, B11 151) |
| Presets | `orders-service` und `complete`: `fmt -check` / `init -backend=false` / `validate` **PASS** (leere Staging-Ordner) |
| Installer / Lambda | **780 OK, 2 skipped** / **456 OK** |
| `compileall` / `terraform fmt -check` | PASS |
| Vertragsinvarianten | B4/B5-Tests grün; Privacy-Secret-Strip (0 Refs), Outputs-Filter, Self-contained Wiring, Modul-Parität |
| Fail-closed Wiring-Audit | unverändert aktiv (bestehende Tests) |
| HMAC/IAM-Defaults | Boundary `null`; HMAC `""` (synthetischer Vertrag) |
| RIS-XRepo-Tests | **BLOCKED / RIS_TEAM_OWNERSHIP** für Wrapper-E2E (kein `--source`, Pin-Upgrade untersagt); Branch-07d-Contract-Tests weiterhin 24 PASS (nicht Teil dieses Branch) |

## E/F — Dokumentation und Hands-on

- `docs/wiki/04-module-builder.md`: verbindliche Regeln (Orders als Quelle, regenerierbare Consumer-Module, blocklokale Transformationen, unveränderte Defaults, ZIP-Gate, keine nachträglichen Manifeste, leeres Staging, Consumer-Pins), Manifest/Provenance, HMAC-/Boundary-Vertrag.
- `README.md`: kompakte Contract-/Integritätsregeln im Module-Builder-Abschnitt.
- `docs/handover/RIS-MODULE-BUILDER-INTEGRATION-HANDSON.md`: vollständiges Hands-on, **CANDIDATE — NOT FOR PIN ACTIVATION** bis zum Orders-Merge.
- Keine parallele Doku-Landschaft; historische Berichte 01–03 und Upgrade-Dry-Runs bleiben als historische Evidenz erhalten.

## G — Abschluss

| Commit | Inhalt |
|---|---|
| `77b2c00` | B10 Fix + Regressionstests |
| `90cb6cb` | B11 Artifact-/Provenance-Tests |
| `d3edcbc` | Dokumentationsupgrade |
| `a51c051` | Bericht + Hands-on |
| (dieser Commit) | Auditlog/Index + PR-/CI-Evidenz |

Draft-PR **#27** gegen `main`; CI **6/6 success** auf dem PR-HEAD `a51c051` (Run `47309859120`). **Kein Main-Merge** — Owner Review erforderlich.

## Verbleibende Risiken

- RIS-Wrapper-E2E gegen den Candidate ist nicht ausführbar (Remote-Clone/Pin; RIS-Eigentum).
- Der DSGVO-Candidate muss sein ZIP über den kanonischen Prozess regenerieren (Consumer-Schritt, im Hands-on dokumentiert).
- F1 (`MO-BUILDER-ATOMIC-OUTPUT-01`) bleibt bewusst außerhalb dieses Auftrags.

## Closure (MO-RIS-XREPO-BUILDER-CONSOLIDATION-05)

- PR #27 merged into `main` as **`41c3c2b52af8ed760aa103490134fda1e144ca0a`** (2 parents, history preserved);
  main CI run `47311890608` success. This is the binding **builder code SHA** (B4/B5/B10/B11).
- Hands-on finalized (`docs/handover/RIS-MODULE-BUILDER-INTEGRATION-HANDSON.md`): CANDIDATE marker removed,
  builder SHA pinned, B10/B11 evidence and verified calls recorded, RIS pin/E2E explicitly assigned to
  the RIS team.
- DSGVO stale-ZIP finding documented separately as `MO-DSGVO-LAMBDA-ARTIFACT-RECONCILIATION-01`
  (`docs/reports/MO-DSGVO-LAMBDA-ARTIFACT-RECONCILIATION-01.md`); no change to the DSGVO branch.
- Documentation closure via separate protected docs PR #28; the resulting **documentation main SHA** is
  recorded in the audit log (not inside this report, to avoid circular SHA references).
