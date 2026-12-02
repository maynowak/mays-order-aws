# MO-RC4-SECURITY-PATCH-FINAL-06 — Release Documentation Reconciliation

**Status: `READY FOR CORRECTED RELEASE PUBLICATION` (no tag, no publication executed)**
**Datum:** 2026-12-02 · **Basis:** `main` `a377ba667ebe908372f59091d710a1d2c9dbbc31` · **Branch:** `docs/rc4-security-patch-release-01` (PR #21, draft)
**Vorher:** Branch-Head `b309ed74…` (published pre-release docs) · **Konsolidierung:** Merge `1a0d285`

## Phasen-Index (Auftrag → Bericht)

| Prompt-Phase | Abschnitt | Status |
|---|---|---|
| **A — Dokumentation** | §A | DONE — PR #21 mit Main konsolidiert, Paket aktualisiert |
| **B — Release-Dossier** | §B | DONE — HTML + PDF aktualisiert, Evidenz getrennt |
| **C — Publication Preparation** | §C | DONE — Notice, Titel, Tag-Vorschlag, kein Tag bewegt |
| **D — Acceptance** | §D | DONE — PDF/Links/Checks, Auditlog, Push |

## A — Dokumentation

- PR #21 mit aktuellem `main` `a377ba6` konsolidiert (Merge `1a0d285`), Auditlog-Konflikt chronologisch
  gelöst; Branch war zuvor `CONFLICTING`.
- Bestehendes Paket aktualisiert (keine Neuentwicklung):
  - `README.md`: Status `CORRECTED PRE-RELEASE PREPARED`, Korrektur-Hinweis, neue Labels (`CURRENT MAIN`).
  - `RELEASE-OVERVIEW.md`: §0 Revisionsstatus (veröffentlicht `e9e2926` vs. korrigiert `a377ba6`),
    QA-03-Lifecycle-Tabelle.
  - `QA-VERIFICATION.md`: §3 als historische Revision markiert, §4 (01A–01E) als integriert,
    neue §4a mit QA-03A–03D (58/58 Deploy, 4/4 E2E, 58/58 Destroy, Residual 0, 780 Tests).
  - `SECURITY-REPORT.md`: Errata E3/E5 version-aware korrigiert, Korrektur-Hinweis, 780-Test-Evidenz.
  - `INSTALLER-OPERATIONS-GUIDE.md`: Errata E1/E2 version-aware korrigiert (Destroy-Manifest-Gate).
  - `COMPATIBILITY-KNOWN-ISSUES.md`: 01A–01E integriert, K1/K2 als „fixed in current main“, K16 Policy
    §14/§14.1, K17 RIS-Pin, Produktionsstatus.
- Berücksichtigt: Installer-Härtung 01A–01E, Verzeichnis-/Metadata-Konsolidierung, QA-03A–03D,
  58 Deploy / 58 Destroy, E2E 4/4, Residual 0, 780 Installer-Tests, Ephemeral-QA-Policy.

## B — Release-Dossier

- `dossier/RC4-SECURITY-PATCH-DOSSIER.html`: Cover-Badge **RC4 – Security Patch** mit Korrektur-Revision
  `a377ba6`, vorgeschlagenem Tag `rc4-security-patch.1`, Datum 2026-12-02; Korrektur-Banner in §1;
  Errata E4 in §3.6 korrigiert; §6.2 als historisch markiert; neue §6.2a QA-03; §6.4 integriert;
  §9 um korrigierte Pre-Release-Zeile ergänzt.
- PDF neu gebaut (`dossier/build-pdf.sh`, headless Chrome, offline): **17 Seiten A4**,
  `RC4-SECURITY-PATCH-DOSSIER.pdf` SHA-256 `be1cb714d5ad7a585ea920db1ce471da9078a3ec1e9d406e69c0e91fdf732d3f`.
- Historische und aktuelle Evidenz getrennt: `HISTORICAL`, `CURRENT SOURCE` (`e9e2926`),
  `CURRENT MAIN` (`a377ba6`), `PENDING`; Errata E1–E5 ausgewiesen.

## C — Publication Preparation

- Neue `CORRECTED-PRERELEASE-NOTICE.md`: `RELEASE_TITLE=RC4 – Security Patch`,
  `PROPOSED_TAG=rc4-security-patch.1`, bestehender Tag `rc4-security-patch` (→ `8d2aeba`) bleibt unverändert.
- Hinweis auf überholte Dokumentation des bisherigen Pre-releases inkl. E1–E5-Tabelle, Checkliste für die
  Owner-Veröffentlichung (Tag auf freigegebenem Stand, CI, Pre-Release mit neuem PDF, Notiz am alten
  Pre-Release, Linkprüfung). **Nichts davon ausgeführt.**
- `docs/release/README.md` und Paket-Index verweisen auf die Korrektur.

## D — Acceptance

| Prüfung | Ergebnis |
|---|---|
| PDF | 17 Seiten A4, Text enthält `CORRECTED PRE-RELEASE`, `rc4-security-patch.1`, `QA-03A`, `780 OK` |
| Relative Links im Paket | **0 gebrochen** (ein vorbestehender toter Link auf ein nicht existierendes QA-02-Report-File korrigiert → QA-03-Report + Branch-Hinweis) |
| `git diff --check` | PASS |
| Code-/Installer-Änderungen | keine (`terraform`, `lambda`, `installer`, `module_builder`, `scripts` unverändert vs. `main`) |
| CI | **6/6 success** auf `d5a501a` (Run `46867339122`); dieser Doku-Commit wird auf demselben Check-Set verifiziert |

**Verbleibend:** Privacy-E2E offen; RIS-Kompatibilität offen (RIS-Pin `b6ecd5b` ohne §14.1);
Produktionsfreigabe nicht erteilt; Tag/Veröffentlichung ausschließlich Owner-Aktion.
