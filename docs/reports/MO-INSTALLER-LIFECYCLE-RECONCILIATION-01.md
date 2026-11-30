# MO-INSTALLER-LIFECYCLE-RECONCILIATION-01 — Historical Contract Reconciliation

- **Status:** `READ-ONLY / DOCUMENTATION CONSOLIDATION — STOP (CONSOLIDATED LIFECYCLE DECISION REQUIRED)`
- **Date:** 2026-11-30
- **Branch/HEAD:** `test/mo-aws-full-lifecycle-qa-02` @ `5c722b5e9f869d2e875de4d5ddf84b2646263d7a` (local=remote, clean at start)
- **Scope:** historical contract reconciliation only. **No** source-code change, AWS apply/destroy/import/state mutation, provider upgrade, main merge, safety-policy relaxation.
- **Authorities read:** `AGENTS.md`, `docs/AI_AUDITLOG.md`, `docs/INSTALLER-LIFECYCLE.md`, `docs/INSTALLER_GUIDE.md`, `docs/reports/MO-RC4-AWS-LIFECYCLE-FINAL-01.md`, `docs/reports/MO-RC4-DEV-INSTALL-LIFECYCLE-TEST-01-EXECUTION_LOG.md` (present in repo history/reports set; key lifecycle evidence taken from RC4 final + lifecycle docs), `docs/reports/BACKUP-08.6-FINAL-REMOTE-STATE-RECOVERY-AUDIT.md`, `docs/reports/MO-INSTALLER-UPGRADE-DRIFT-SAFETY-P0C-01.md`, `docs/reports/MO-INSTALLER-UPGRADE-ORCHESTRATION-P1-01.md`, `docs/reports/MO-RC4-P0C-DRIFT-FIX-01.md`, `docs/reports/MO-RC4-P0C-DRIFT-FORENSIC-01.md`, `docs/runbooks/MO-RC4-CLEANUP-CONTRACT.md`, `docs/reports/MO-INSTALLER-LIFECYCLE-REMEDIATION-01-EXECUTION.md`, QA-02H–L reports.

## 1. Historisch vorgesehene Verfahren (A–E)

| Fall | Historischer Vertrag / Verfahren | Beleg | QA-02 Einordnung |
|---|---|---|---|
| **A. Reguläre Erstinstallation** | Validate → Plan (`plan --remote`, manifest-bound) → Approval/Policy Gate → Deploy (`deploy --plan --yes` with explicit gates) → Verify → E2E → Destroy Plan → Approval → Destroy → Cleanup Verify. | `INSTALLER-LIFECYCLE.md`, `INSTALLER_GUIDE.md` §2/10/11, RC4 final: 58 add/0/0, deploy, 4/4 live E2E, 58 destroy, state 0. | QA-02 war als isolierter full lifecycle gestartet; Erstinstallation wurde durch QA-02C partial apply + stale lock unterbrochen. |
| **B. Reguläres Upgrade bestehender Installation** | Manifest/state-baseline bound plan, `--upgrade` for remote plan, version binding, drift/no-op assessment, compatibility/change classification, readiness; P0A/P0B/P0C/P1 gates remain binding; no second apply mechanism. | `INSTALLER-LIFECYCLE.md` P0A/P0B/P0C/P1, `MO-INSTALLER-UPGRADE-DRIFT-SAFETY-P0C-01.md`, `MO-INSTALLER-UPGRADE-ORCHESTRATION-P1-01.md`, `MO-RC4-P0C-DRIFT-FIX-01.md`. | QA-02 recovery currently uses installer remote plan path; blocked plan0004 is assessed by drift/readiness gates. Not a normal upgrade of a complete install. |
| **C. Wiederherstellung unterbrochener Installation** | No ad-hoc state mutation. Use existing evidence, state preflight, supported Terraform recovery (import where supported), refresh-only reconciliation only with explicit authorization, then fresh installer plan+manifest and separate apply approval. Protected-resource drift / DRIFT_UNKNOWN fail closed. | `BACKUP-08.6`, cleanup contract/state identity rules, P0C, QA-02E–L evidence. | QA-02 is in Case C. Import (QA-02G) and refresh-only apply (QA-02K) were executed with explicit authorizations and succeeded; recovery plan remains blocked. |
| **D. Kontrollierter Destroy & Cleanup** | Destroy plan + manifest, explicit destroy approval, protected/shared/state/lock resources excluded, residual audit `state list` empty, state cleanup only with separate approval, no name-prefix deletion. | `MO-RC4-CLEANUP-CONTRACT.md`, INSTALLER_GUIDE §10/11, RC4 final destroy evidence. | Valid fallback if safe completion cannot be demonstrated. Requires separate explicit destroy approval and manifest-bound destroy plan per contract. |
| **E. Separater Privacy-/Security-Lifecycle** | Privacy live E2E is a separate gated phase; synthetic subjects only, no real PII, explicit env/prereqs, no mutation without approval. Security gates (CodeQL/Dependency/Security Gate) remain required; no suppression. | INSTALLER_GUIDE/Privacy reports, remediation 01 Phase 4, Security Gate workflow. | Not part of QA-02 recovery completion. Remains blocked by missing live prereqs/authorization. |

**Verbindlicher Grundsatz:** bestehender Upgrade-Sicherheitsvertrag bleibt verbindlich; keine neue Installer-Architektur, keine parallelen Sicherheitsmechanismen, keine Funktion doppelt implementieren.

## 2. PR #20 / 01A–01E Konsolidierung

**PR #20:** OPEN, draft, base `main`, head `feature/mo-installer-lifecycle-remediation-01` @ `473884e321c55c2f0cf6fa2e360d6c4bb94c6daa`, merge state CLEAN, required checks 5/5 SUCCESS. No merge performed.

| Änderung | Nachgewiesener Defekt | Historisch/Vertrag konform | Für regulären Betrieb erforderlich | Upgrade/State/Cleanup kompatibel | Bewertung |
|---|---|---|---|---|---|
| **01A** (manifest/version binding, init before apply, destroy policy partial, tests) | Ja: binding mismatch, missing backend init, destroy policy inconsistency. | Ja: stärkt P0B/P0C/manifest-bound apply. | Ja. | Ja. | **Notwendig / behalten**. |
| **01B** (destroy ownership proof, context binding, source/artifact integrity, legacy manifest consistency) | Ja: ownership/context/legacy gaps. | Ja: fail-closed destroy/manifest. | Ja für sicheren Destroy/Recovery. | Ja, konservativ bei legacy. | **Notwendig / behalten**. |
| **01C** (independent ownership proof, no circular plan-to-manifest, protected identity checks, deletion inventory, drift evidence required) | Ja: ownership proof gaps. | Ja: cleanup/ownership contract. | Ja. | Ja. | **Notwendig / behalten**. |
| **01D** (9 count-guarded outputs `try(...,null)`, Terraform regression tests) | Ja: QA-02H/02I Invalid index on partial-state refresh-only. | Ja: removes real planning defect; preserves names/types/complete values; mandatory outputs untouched. | Ja für partial-state recovery/refresh planning. | Ja; no provider/state/ZIP/lock change. | **Notwendig / behalten**. |
| **01E** | **Nicht vorhanden** auf PR #20/source branch (`473884e`) und nicht auf QA branch. | n/a | n/a | n/a | **Nicht implementiert / nicht erneut ausführen.** |

**Nicht erforderliche / zu vermeidende Änderungen:** keine neue Installer-Architektur, kein generelles Refactoring, keine Lockerung von DRIFT_UNKNOWN/protected-drift/manifest gates, keine Manifest-Rekonstruktion, keine Unterdrückung legitimer plan changes. Der in QA-02L identifizierte Drift-Classifier-False-Positive ist ein **realer Defekt**, aber seine Korrektur ist noch nicht in PR #20 enthalten; sie wäre nur als kleinster gezielter Fix mit den 6 Regressionen zulässig.

## 3. QA-02 aktueller Zustand (read-only geprüft)

- **QA branch HEAD:** `5c722b5e9f869d2e875de4d5ddf84b2646263d7a` (clean). **Source:** `473884e…` (PR #20). **Main:** `e9e29266…`.
- **State (S3 head, read-only):** `env:/mo-aws-full-lifecycle-qa-02/terraform.tfstate`, VersionId `2cUfcF_eHaxF5_lJpzIf7WqHcN32L4m3`, ETag `cfdd7559c8d3a853df54427b00d43333`, 132278 B, LastModified `2026-11-30T13:22:28Z`. **No active lock.** Unchanged since QA-02K.
- **State identity (from QA-02K post-apply, consistent):** serial **8**, lineage `1e25b69a-d3bf-db10-e218-9fdc78f865a8`, **41 managed** instances, 0 identity/address diffs, imported lifecycle config present.
- **Outstanding:** 17 expected create targets remain uncreated (same set as QA-02G/02K). Refresh-only reconciliation applied (0/0/0) and is complete.
- **Blocker:** installer plan0004 (`2e8e4c0abe965af19981ec38cfdea17c823457c1bb49ef57af7cc26821e4b294`) BLOCKED `UPGRADE_DRIFT_UNVERIFIED` (no refresh proof; `resource_drift` absent under TF 1.16.1). Plan has 17 create / 12 update / 0 destroy / 0 replace / 2 read / 29 no-op; no manifest. Not authorization-ready.

## 4. QA-02L Befund (relevant für Abschlussweg)

- **Classifier defect confirmed:** absent `resource_drift` is ambiguous in TF 1.16.1; installer treats absent as DRIFT_UNKNOWN. Fix must be fail-closed and evidence-based.
- **12 updates:** 10 benign tag-normalization updates (`tags` Project→`{}` while `tags_all` unchanged by provider default_tags; no effective AWS tag change) = **B**. 2 policy updates (scheduler IAM policy, SNS topic policy) are `after_unknown` due data-source reads; before matches declared module statements and no privilege expansion is evident, but semantic equivalence is **not provable from plan JSON alone** = **A/B boundary**. **No update authorized.**
- **Critical implication:** even after a correct classifier fix, the 12 updates remain real `resource_changes` unless config/state converges differently. Therefore a classifier fix alone may not yield the required 17/0/0/0.

## 5. Empfohlener Abschlussweg (kürzester sicherer)

**Kein weiterer experimenteller Recovery-Loop. Keine Mutation ohne separate konkrete Freigabe.**

1. **Classifier fix (separater, kleinster Source-PR/Branch, nicht 01E-erneut):** nur wenn als eigener nachgewiesener Defekt behandelt; 6 Regressionen; fail-closed erhalten. *Nicht in diesem Task ausgeführt.*
2. **Nach Fix: ein frischer Installer-Remote-Plan** (neues Manifest, neuer SHA) unter akzeptiertem Fingerprint. 
3. **Entscheidung nach Plan-Ergebnis:**
   - *Wenn* 17/0/0/0, manifest, kein DRIFT_UNKNOWN/protected-drift/CRITICAL blocker, und alle Policy-Änderungen vollständig überprüfbar/sicher → separate **GATE B-RECOVERY-APPLY** kann angefragt werden. 
   - *Wenn* 12 updates (oder andere nicht vollständig überprüfbare Änderungen) bleiben → **nicht fertigstellen durch Unterdrückung**. Stattdessen kontrollierter Rückbau nach Cleanup-Vertrag vorbereiten (Destroy plan + manifest + explicit approval + residual audit + state cleanup separate approval). Dies ist der konservativ sichere Abschluss bei fehlender vollständiger Überprüfbarkeit der IAM/Policy-Updates.
4. **QA-02 Abschlussdokumentation** in jedem Fall aktualisieren; QA-01/RIS/Prod unberührt lassen.

**Empfehlung jetzt:** controlled teardown preparation is the safer default unless/until a fresh, manifest-bound plan proves 17/0/0/0 with fully reviewable/no-expansion IAM/resource-policy outcomes under the existing installer contract.

## 6. Regulärer Regressionstest (vorbereiten, nicht ausführen)

Nächster regulärer Lifecycle (nach QA-02 Abschlussentscheidung), orientiert an historischem RC4-Verfahren:

`Validate → Plan → Approval → Deploy → Verify → E2E → Destroy Plan → Approval → Destroy → Cleanup Verify`

- **Isoliert:** neuer Test-Workspace/Namespace, kein QA-02/QA-01/RIS/Prod reuse.
- **Timeouts:** explizites Installer-Zeitbudget pro Schritt (mind. 1200000 ms für plan/apply/destroy wie in QA-Evidenz), keine stillen Hänger.
- **Gates:** P0A/P0B/P0C/P1, Policy Gate, manifest/state binding, protected-resource checks, DRIFT_UNKNOWN fail-closed.
- **Keine Vermischung:** kein Upgrade/Recovery-Experiment im regulären Lauf.
- **Privacy E2E:** eigene Phase, gated, synthetic only, separate approval.
- **Keine automatische Ausführung.**

## 7. Verbleibende tatsächliche Defekte / Risiken

| Item | Status | Risiko |
|---|---|---|
| Drift classifier absent `resource_drift` false positive (TF 1.16.1) | Bestätigt, nicht gefixt in PR #20 | Hoch für Recovery/Upgrade planning; blockiert legitime Pläne. |
| QA-02 plan0004 12 updates / 2 policy after_unknown | Offen | Mittel/hoch: Policy-Änderungen nicht aus Plan allein beweisbar; keine Privilege-Expansion evident, aber Review nötig. |
| Privacy live E2E prereqs | Offen | Blockiert Live-Privacy-Phase nur. |
| DLQ root cause | UNKNOWN/UNRESOLVED | Niedrig/mittel operativ; read-only Diagnose nur. |
| Dependabot #349 Terraform provider update | Offen | Niedrig; separate Kompatibilitätsprüfung. |
| Bootstrap AWS provider 6.74.0 live compat | Unverified | Niedrig; offline only. |
| CodeQL 60 LOW quality findings | Offen, unter Baseline akzeptiert | Niedrig; separate case-by-case. |

## 8. Konkrete nächste Freigabe (eine Entscheidung anfordern)

**STOP — CONSOLIDATED LIFECYCLE DECISION REQUIRED.**

Bitte genau eine der folgenden Freigaben erteilen:

1. **Freigabe A — Classifier-Fix Track:** Separate Feature-Branch/PR für kleinsten Drift-Classifier-Fix (6 Regressionen, fail-closed), danach **ein** frischer installer remote plan in isoliertem QA-02 Kontext; Ergebnis entscheidet über B1 oder B2. Keine Apply/Destory.
2. **Freigabe B1 — Recovery Apply Track (nur bei nachweislich sauberem Plan):** Nur wenn frischer Plan 17/0/0/0 + manifest + keine CRITICAL/unresolved blocker + IAM/Policy-Änderungen vollständig überprüfbar; dann separate GATE B-RECOVERY-APPLY für exakten Plan/Manifest.
3. **Freigabe B2 — Controlled Teardown Track:** Vorbereitung/Ausführung des kontrollierten QA-02 Rückbaus nach Cleanup-Vertrag (destroy plan, manifest, explicit approval, residual audit, separate state cleanup approval). Kein Apply.

Keine Mutation ohne die gewählte konkrete Freigabe.
