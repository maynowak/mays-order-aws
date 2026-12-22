# MOS-CODEQL-CONSOLIDATION-01 — CodeQL-Action-Konsolidierung (v4.39.7)

| Feld | Wert |
|---|---|
| **TASK_ID** | `MOS-CODEQL-CONSOLIDATION-01` |
| **PROJECT** | MOS — Repository `maynowak/mays-order-aws` (eine separate Registry-ID ist in Repo/Config nicht hinterlegt; Owner-Bestätigung offen) |
| **MODE** | `FIX_AND_VERIFY` |
| **EXECUTION_MODE** | `NATIVE_COMMANDER` |
| **COMMANDER_MODEL** | `opencode-go/deepseek-v4.1-flash` (DeepSeek V4.1 Flash) |
| **PREFERRED_REVIEWER / tatsächlich** | `opencode-go/claude-haiku-5-5` (Claude Haiku 5.5), Session `ses_d60a342d5ffexvIzm126ZgDIlZ` |
| **PROFILE / STRATEGY / EXECUTION_PROFILE** | `MAYS-OPENCODE-GO` / `GO_PLUS_FIRST` / `STANDARD` |
| **ALLOW_PAID / ALLOW_EXTRA_BILLING** | `true` / `false` |
| **BASE_MAIN** | `452993aed2f9a1ad313194182de6c79f501dd79c` |
| **TARGET_BRANCH** | `feature/mo-codeql-consolidation-01` (lokal, von `BASE_MAIN`) |
| **WORKTREE (R01-verifiziert)** | `/tmp/opencode/orders-codeql-consolidation-01` |
| **RELEASE_IMPACT / TARGET_VERSION** | `CI_SECURITY_MAINTENANCE` / `UNCHANGED` |
| **OWNER_AUTHORIZATION** | `LOCAL_IMPLEMENTATION_AND_VERIFICATION_ONLY` |
| **Datum** | 2026-12-22 |
| **Zielstatus** | **`CODEQL CONSOLIDATED — LOCAL VERIFIED — READY FOR OWNER REVIEW`** |

**Phasen-Index (Auftrag → Bericht):**

| Phase | Bericht | Status |
|---|---|---|
| **A — Preflight** | [§A](#a--preflight) | `VERIFIED` |
| **B — Isolierte CodeQL-Konsolidierung** | [§B](#b--isolierte-codeql-konsolidierung) | `IMPLEMENTED` |
| **C — Security- und Regression-Gates** | [§C](#c--security--und-regressionsgates) | `LOCAL PASS` / `PENDING_REMOTE_CI` |
| **D — Dokumentation und Übergabe** | [§D](#d--dokumentation-und-übergabe) | `PREPARED` |

**Grenzen eingehalten:** kein Push/PR, keine Schließung bestehender Dependabot-PRs, kein
Main-Merge, keine Terraform-Provider-Änderung, keine Änderungen an DSGVO/Builder/Agent
Transport, kein neuer Tag/Release/Deployment, keine AWS-/RIS-Mutation.

---

## A — Preflight

### A.1 Governance und Vorgaben geprüft

Gelesen: `AGENTS.md`, `docs/AGENTS.md`, `docs/AI_AGENT_PLAYBOOK.md`, `docs/PROJECT_STATUS.md`,
`README.md`, `.opencode/agents/*`, `.github/workflows/*`, `.github/dependabot.yml`, Report
`docs/reports/MOS-CODEQL-CONSOLIDATION-CANDIDATE-01.md` (übernommen).
Regeln: Evidence-basiert, keine Secrets, keine AWS-Mutation, keine Alert-Dismissals/
Suppressions, keine Abschwächung des Security Gates, kein Merge/Push ohne Freigabe,
Wiki-/Auditlog-Pflege, signierter lokaler Checkpoint.

### A.2 Lokaler Docs-Checkpoint und Backup verifiziert

| Prüfung | Ergebnis |
|---|---|
| Branch `docs/mos-branch-consolidation-checkpoint-01` | `ec2cb48b2ba38ed7ddf11ac59996584ed1caebcd` (`ec2cb48`) |
| Signatur Commit + Tag | `Good "git" signature` (SSH/ED25519, `nowakbewerbung@gmail.com`, Key `SHA256:Hu2gnLzluIvhwGuHD9toeQQDFmLq4voRaJu8jSQ4jRs`) |
| Worktree `/tmp/opencode/orders-docs-checkpoint` | clean (`git status --short` leer) |
| `files.sha256` | 18 Dateien `OK` |
| Backup-Archiv | `/tmp/opencode/mos-docs-checkpoint-2026-12-22/mos-docs-checkpoint-2026-12-22.tar.gz`, SHA-256 `7ada2513a98ce15fb2d97a9c344f839a759b662b6bc3003cb83f0bec6a0a9538` (`OK`) |

**Governance-Abweichung (dokumentiert, unverändert belassen):** Der lokale annotierte Tag
`mos-docs-checkpoint-2026-12-22` (Tag-Objekt `dd234b04507143b99434c21228c20409616ea87b`,
zeigt auf `ec2cb48`) existiert zusätzlich lokal aus dem vorherigen Docs-Checkpoint. Er ist
nicht gepusht und wird in diesem Task **nicht verändert**; in diesem Task wird **kein neuer
Tag** erstellt. Owner-Entscheidung über Verbleib/Entfernung bleibt offen.

### A.3 Remote-Main und PR-Heads verifiziert (read-only)

| Element | Verifizierter Wert |
|---|---|
| `git ls-remote origin HEAD refs/heads/main` | `452993aed2f9a1ad313194182de6c79f501dd79c` (beide) = `BASE_MAIN` |
| `gh repo view` Default-Branch | `main` |
| **PR #32** (Dependabot, `github/codeql-action/init` 4.39.5→4.39.7) | OPEN, base `main`, head `893e5b853990d5b7f22af6f78e6536ca5ae4734c`, MERGEABLE; Checks: CodeQL Analysis **fail**, Security Gate **fail**, Dependency/Installer pass |
| **PR #33** (Dependabot, `github/codeql-action/analyze` 4.39.5→4.39.7) | OPEN, base `main`, head `b29f488c90ebab8ca0ce1ef688cd74b40292eb0e`, MERGEABLE; Checks: CodeQL Analysis **fail**, Security Gate **fail**, Dependency/Installer pass |
| **PR #34** (Dependabot, `github/codeql-action/upload-sarif` 4.39.5→4.39.7) | OPEN, base `main`, head `8eb3cd9c00ed9847a4acbf2d37e6fb3e7d3cf308`, MERGEABLE; Checks: CodeQL/Dependency/Installer/Security Gate **pass** |
| **Governance-Hinweis** | Lokaler Stash `stash@{0}` auf `main` („WIP on main: 01aee73 …“) besteht weiter und ist nicht Gegenstand dieses Tasks; unverändert belassen. Der zusätzliche lokale Tag `mos-docs-checkpoint-2026-12-22` bleibt dokumentierte Governance-Abweichung, unverändert. |

**Ursache der Inkompatibilität:** Die Dependabot-PRs bumpen jeweils nur **eine** der drei
zusammengehörigen CodeQL-Actions. PR #32 hebt `init` auf v4.39.7, lässt `analyze` aber auf
v4.39.5; PR #33 umgekehrt; dadurch schlagen CodeQL Analysis und Security Gate fehl. PR #34
(`upload-sarif` allein) ist unabhängig und grün. Die PRs bleiben unverändert/open; keine
Schließung.

### A.4 Autoritative CodeQL-Zielversion

| Prüfung | Ergebnis |
|---|---|
| Autoritative Quelle | `git ls-remote --tags https://github.com/github/codeql-action.git` |
| `refs/tags/v4.39.7` | annotiertes Tag-Objekt `faf3e3d1797bc5b1e86869552ce4a683cbc8d678` |
| `refs/tags/v4.39.7^{}` (Commit) | **`536ab0cf61cdc964bbc218ac93b5274e7c297b2c`** |
| Neueste beobachtete `v4.*`-Tags | bis `v4.39.7` (keine neuere Version; keine eigenmächtige Scope-Erweiterung) |
| Bisheriger Main-Pin `915412ff23e8b7659517e607487dbeae018f2934` | entspricht `v4.39.5^{}` (`915412ff…`) |

### A.5 Aktuelle CI-/Security-Evidenz (read-only, GitHub)

- **Main-Runs auf `452993a`:** `Security & Dependency Analysis` mehrfach **success**, zuletzt
  Run `51069808825` (2026-12-22T13:29:47Z), davor `50819929348`, `50774048021`,
  `50620250975`, `50481910696` — alle success.
- **Open Code-Scanning-Alerts:** 62 = **61 CodeQL NOTE** (37 `py/unused-local-variable`,
  21 `py/empty-except`, 1 `py/unused-import`, 1 `py/unused-global-variable`,
  1 `py/import-and-import-from`) + **1 Dependency-Advisory**
  `SEC01-TERRAFORM_PROVIDER-UPDATE_AVAILABLE`; 0 CRITICAL/HIGH.
  *(Quality-Findings sind nicht Scope dieses Tasks; keine Dismissals/Suppressions.)*
  **Erneut verifiziert (Commander, 2026-12-22):** `gh run list --branch main` → letzte Runs
  `51069808825`/`50819929348`/`50774048021` success; `gh api code-scanning/alerts?state=open`
  → 62 Alerts mit obiger Verteilung. (Reviewer F4: read-only gegenprüft/aktualisiert.)
- **R01 Worktree-Verifikation:** Pfad `/tmp/opencode/orders-codeql-consolidation-01`
  existierte nicht; Branch `feature/mo-codeql-consolidation-01` existierte nicht;
  `BASE_MAIN` `452993a` verifiziert; Worktree sauber von `452993a` angelegt.

---

## B — Isolierte CodeQL-Konsolidierung

### B.1 Änderungen (minimaler Diff)

| Datei | Änderung |
|---|---|
| `.github/workflows/codeql.yml` | `github/codeql-action/init` und `.../analyze` von `915412ff… # v4` auf `536ab0cf61cdc964bbc218ac93b5274e7c297b2c # v4.39.7` konsolidiert; beide identisch |
| `.github/workflows/dependency-check.yml` | `github/codeql-action/upload-sarif` auf denselben Pin `536ab0cf… # v4.39.7` |
| `.github/dependabot.yml` | `github-actions`-Update erhält `groups.codeql-action.patterns: ["github/codeql-action*"]`; Terraform-Updates unverändert/ungruppiert |
| `installer/tests/test_codeql_workflow_contract.py` | neue offline Regressionstests: einheitlicher CodeQL-Pin, SHA-Pinning aller externen Actions, workflow_call-only, zentrale Trigger, stabile SARIF-Kategorien/Findings-Gate-Marker, Least-Privilege-Permissions, Dependabot-CodeQL-Gruppierung |
| `docs/reports/MOS-CODEQL-CONSOLIDATION-CANDIDATE-01.md` | Kandidatenbericht aus vorheriger Planung übernommen |
| Doku | Auditlog, Report-Index, PROJECT_STATUS, Wiki (06/08/11/README/QUELLEN) aktualisiert |

**Bewusst unverändert:** Workflow-Trigger, Action-Pins anderer Actions, Permissions,
SARIF-Kategorien (`/language:${{ matrix.language }}`, `dependency-check`),
Findings-Gate-Policy/`security/*`, Terraform, Lambda, Installer-Logik, DSGVO/Builder/
Agent-Transport, Dependabot-PRs #32/#33/#34, Provider/Versionen, `main`.

### B.2 Historische CodeQL-Branches

`fix/mo-codeql-configuration-02b` (`ad37e0c`) und `fix/mo-codeql-configuration-02b-v2`
(`77e61d8`) wurden **nicht** übernommen/merged; ihr Stand ist durch `main` (PR #4
`fb451a9` + spätere Security-Orchestrierung/Pins/Findings-Gate) überholt und würde
Pins/SARIF-Gate regressieren.

---

## C — Security- und Regressionsgates

### C.1 Lokal ausgeführt (Evidence)

| Gate | Befehl / Prüfung | Ergebnis |
|---|---|---|
| Workflow-/Dependabot-YAML-Syntax | PyYAML `safe_load` auf `.github/dependabot.yml` + 3 Workflows | **PASS** (4/4 gültig) |
| CodeQL-/Workflow-Vertragstests | `python3 -m unittest installer.tests.test_codeql_workflow_contract -v` | **10/10 PASS** |
| Action-Pin-Konsistenz | Skript: alle 16 externen `uses:` 40-hex-SHA; 3 CodeQL-Actions identischer Pin `536ab0cf…` | **PASS** |
| Dependency-Gruppierung | Test: github-actions Gruppe `codeql-action` matcht `github/codeql-action*`; Terraform ungruppiert | **PASS** |
| Workflow-Permissions | Test: keine `write-all`; `contents: read`/`security-events: write` erhalten | **PASS** |
| CodeQL-/SARIF-Verträge | Test: Kategorien + Findings-Gate-Marker + zentrale Trigger + workflow_call-only | **PASS** |
| Security-Regressionstests | `python3 -m unittest discover -s tests/security -p 'test_*.py'` | **74/74 PASS** |
| Installer-/Security-Regression | `python3 -m unittest discover -s installer/tests -p 'test_*.py'` | **790 Tests OK (2 skipped)** |
| Python-Compile | `python3 -m compileall -q installer tests/security security` | **PASS** |
| Diff-Hygiene | `git diff --check` | **PASS** |

### C.2 Nicht lokal ausführbar → `PENDING_REMOTE_CI`

- GitHub Actions auf dem neuen Branch/PR: **CodeQL Analysis / Analyze (python)**,
  **Dependency Change Detection**, **Security Gate**, **Installer Unit Tests** — erst nach
  Push/PR möglich; **PENDING_REMOTE_CI** (kein Push in diesem Task).
- Wirkung der Dependabot-Gruppierung (zukünftige gruppierte CodeQL-PR) —
  **PENDING_REMOTE_CI**; bestehende PRs #32/#33/#34 bleiben offen.
- Keine Findings-Regel abgeschwächt; keine Alert-Dismissals/Suppressions; keine
  Security-Gate-/Workflow-Pin-Regression.

---

## D — Dokumentation und Übergabe

### D.1 Dokumentation

- Neuer Report `docs/reports/MOS-CODEQL-CONSOLIDATION-01.md` + Indexzeile in
  `docs/AI_AUDITLOG.md`; vollständiger Auditlog-Eintrag.
- `docs/PROJECT_STATUS.md`: Checkpoint-Hinweis.
- Wiki: `06-sicherheit-und-datenschutz.md`, `08-entwicklung-und-qualitaet.md`,
  `11-dokumentationsportal.md`, `README.md`, `QUELLEN.md` (betroffene Security-/CI-Doku).
- Übernommen: `docs/reports/MOS-CODEQL-CONSOLIDATION-CANDIDATE-01.md`.

### D.2 Unabhängiger Reviewer

**Reviewer:** `opencode-go/claude-haiku-5-5` (Claude Haiku 5.5), Session
`ses_d60a342d5ffexvIzm126ZgDIlZ`, read-only, abweichendes Modell vom Commander.

**Votum:** `APPROVE WITH CONDITIONS (Bedingungen 1–4 adressiert: signierter Commit 5466449, Session-ID/Votum eingetragen, Kandidatenbericht als historisch markiert, Main-Runs/Alerts erneut verifiziert)`

### D.3 Lokaler signierter Checkpoint

- **Branch:** `feature/mo-codeql-consolidation-01` (lokal, von `452993a`).
- **Worktree:** `/tmp/opencode/orders-codeql-consolidation-01`.
- **Implementierungs-Commit:** `5466449a1e4b97b69cfb853e86d9fd2588933d9d` (`5466449`,
  `fix(ci): consolidate CodeQL actions on v4.39.7`), SSH/ED25519-signiert
  (`~/.ssh/id_ed25519`); Docs-Checkpoint-Commit auf demselben Branch folgt als
  Doku-Commit (HEAD; SHA via `git log -1 feature/mo-codeql-consolidation-01` /
  Abschlussbericht). **Kein Push, kein Merge, kein neuer Tag.**
- **Signatur-Verifikation:** Allowed-Signers-Datei
  `docs/reports/assets/MOS-CODEQL-CONSOLIDATION-01/allowed_signers`;
  `git -c gpg.ssh.allowedSignersFile=docs/reports/assets/MOS-CODEQL-CONSOLIDATION-01/allowed_signers verify-commit 5466449` → Good SSH signature.
- **Minimaler Diff:** 3 Workflow-/Dependabot-Dateien + 1 Regressionstest + Doku.
- **Verbleibende CI-Gates:** `PENDING_REMOTE_CI` (siehe C.2).
- **Grenzen:** keine Schließung der Dependabot-PRs #32/#33/#34; kein Main-Merge; kein
  Tag/Release/Deployment; keine AWS-/RIS-Mutation; keine Terraform-Provider-Änderung.
