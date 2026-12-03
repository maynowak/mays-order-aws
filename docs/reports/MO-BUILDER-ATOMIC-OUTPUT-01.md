# MO-BUILDER-ATOMIC-OUTPUT-01 — Atomic builder output and clean failure behaviour

**Status: PLANNED** · **Priorität:** nicht blockierend · **Origin:** Finding F1 aus `MO-RIS-XREPO-BUILDER-CONSOLIDATION-03`
**Datum:** 2026-12-03 · **Scope:** `module_builder/` (Orders)

## Problem (verifiziert)

Der Orders-Service-Build prüft den Variable-/Wiring-Vertrag erst **nach** dem Kopieren der Kindmodul-Verzeichnisse
(`module_builder/builder.py`: Copy-Loop vor dem Contract-Audit). Bei einem Abbruch

- enthält der Zielordner bereits `modules/` (keine Root-`.tf`),
- meldet die Fehlermeldung „nichts wurde geschrieben", obwohl Verzeichnisse kopiert wurden,
- verlangt ein erneuter Build `--force` (nicht-leerer Zielordner).

Reproduktion: `MO-RIS-XREPO-BUILDER-CONSOLIDATION-02` §C (Fail-closed-Audit mit injizierter undeclared Variable und Fremdmodul-Referenz).

## Ziel

1. **Atomare Ausgabe:** Ein fehlgeschlagener Build hinterlässt keinen Teilzustand (Staging-/Temp-Verzeichnis,
   erst nach vollständiger Prüfung atomar verschieben oder Ziel bei Abbruch bereinigen).
2. **Sauberes Fehlerverhalten:** Exit-Code ≠ 0, keine irreführenden Erfolgs-/Leer-Aussagen.
3. **Präzise Fehlermeldungen:** Klar unterscheiden zwischen „nichts geprüft/geschrieben" und „teilweise kopiert".

## Nicht im Scope

- Keine Änderung der generierten Modulverträge, Variablen oder Presets.
- Keine neuen Builder-Features, keine Agent-Transport-/RIS-Themen.
- Keine Änderung an `complete`-Semantik.

## Akzeptanzkriterien

- Fail-closed-Tests für undeclared `var` und Fremdmodul-Referenz: Zielordner bleibt leer (oder wird vollständig entfernt).
- Fehlermeldung beschreibt den tatsächlichen Zustand; kein „nichts wurde geschrieben" bei vorhandenem Teilzustand.
- Kein `--force`-Zwang nach einem fehlgeschlagenen Erstlauf.
- Bestehende Builder-Tests (≥136) und beide Presets (`fmt/init/validate`) bleiben grün.

## Referenzen

- `docs/reports/MO-RIS-XREPO-BUILDER-CONSOLIDATION-02.md` §C (F1)
- `docs/reports/MO-RIS-XREPO-BUILDER-CONSOLIDATION-03.md` §2 (Owner-Entscheidung)
