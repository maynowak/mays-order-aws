# RIS-Übergabeauftrag — MOS-PRIVACY-QUICK-WINS-02

**Von:** MOS Commander (`opencode-go/deepseek-v4.1-flash`) · **An:** zuständiges RIS-Team
**Datum:** 2026-12-23
**Referenz:** `maynowak/mays-order-aws` PR #36 (Draft), Kandidat
`dec68d510c914578f20b7726afb0644beee142` (`dec68d5`), Basis
`8d1e836462c24f0bc02ba22672db6a0e93cfa07b`
**Zugriffsart:** RIS ausschließlich read-only geprüft; **keine RIS-Änderung, kein
RIS-Commit, kein RIS-Pin-Upgrade** durch MOS.
**MOS-Integration:** PR #36 am 2026-12-23 regulär gemergt (Merge-Commit
`29b49f04014e9a8a0fb676e5ddc245d908859662`; Main-CI Run `51404102185` success); die
XRepo-Restpunkte sind ausschließlich für die MOS-Quellcode-Integration akzeptiert;
RIS-Produktivkompatibilität bleibt `NOT_VERIFIED`, RIS-Runtime-Aktivierung
`NOT_AUTHORIZED`.

## 1. Ergebnis der read-only-Prüfung

| RIS-Ref | Commit | Ergebnis |
|---|---|---|
| `feature/ris-mo-dsgvo-integration-05` | `ba67effba38d4b891a03694e21c2b934ca200447` | Direkter Consumer-Scope-Caller `tests/test_mo_privacy_owner_contract.py` (inspect/export/erase) **COMPATIBLE**: Test gegen `dec68d5` **1/1 PASS**. Indirekter Producer `lambda/orders_reader.py` schreibt `subjectId`, `consumerId`, `gsi2pk`, `gsi2sk` aus verifizierten JWT-Claims; `tests/test_orders_reader.py` **36/36 PASS**. |
| `feature/ris-mo-dsgvo-owner-subject-03` | `dbf8c3410c9860694b6d98e12d43abb638fa1052` | **ADAPTER_REQUIRED** (falls Branch wiederverwendet): Test pinnt MOS fest auf `80f340b61d6f3e3f8efa3c6acdc82840c6c08f77`; Lauf gegen `dec68d5` scheitert an Pin-Assertion. |
| `main` (remote) | `6c35f0ec05def37440b6511c9b1af271f70a3009` | **NOT_APPLICABLE** für direkte Methodenaufrufer: kein Aufrufer von `inspect_subject`/`export_subject`/`erase_subject`; `lambda/orders_reader.py` schreibt keine Privacy-Subject-/Consumer-Bindung (`subjectId`/`consumerId`/`gsi2*`). |

## 2. Erforderliche RIS-seitige Klärung (Priorität)

### RIS-1 — Legacy-Owner-Assertion-Erwartung im XREPO-CONTRACT-Profil

- **Beobachtung:** `feature/ris-mo-dsgvo-integration-05` @ `ba67eff…` enthält
  `tests/test_ris_mo_owner_contract.py`. Bei gesetztem `MO_ORDERS_SRC` importiert die
  Datei `from owner_assertion import verify_assertion` aus dem MOS-Quellstand.
- **Problem:** Der MOS-Kandidat `dec68d5` enthält die Route aus `ae70aaf` bewusst
  **nicht** (abgelehnte Owner-Assertion-Route; kein `lambda/src/owner_assertion.py`).
  Ein vollständiger RIS-`XREPO_CONTRACT`-Lauf mit `MO_ORDERS_SRC` auf `dec68d5` endet mit
  `ModuleNotFoundError: No module named 'owner_assertion'`.
- **Einordnung:** Kein Aufrufer von `inspect_subject`/`export_subject`/`erase_subject`;
  die Consumer-Scope-Kompatibilität ist davon nicht betroffen. Die Consumer-Scope-Pflicht
  darf nicht abgeschwächt werden.
- **Aufgabe RIS:** Legacy-Erwartung aus dem XREPO-CONTRACT-Profil entfernen, separat
  kennzeichnen oder gegen einen ausdrücklich freigegebenen Vertrag prüfen; keine
  Owner-Assertion-Route im MOS-Kandidaten voraussetzen.
- **Akzeptanz:** `XREPO_CONTRACT` gegen `dec68d5` läuft ohne `owner_assertion`-Import
  bzw. der Test ist nachvollziehbar als separater/nicht anwendbarer Vertrag ausgewiesen.

### RIS-2 — Historischer Branch mit festem MOS-Pin

- **Beobachtung:** `feature/ris-mo-dsgvo-owner-subject-03` @ `dbf8c34…` setzt
  `MO_PIN = "80f340b61d6f3e3f8efa3c6acdc82840c6c08f77"` im Contract-Test.
- **Aufgabe RIS:** Bei Wiederverwendung des Branches nach Freigabe den Pin auf den
  freigegebenen MOS-Stand aktualisieren und den Test erneut fahren; keine Änderung durch
  MOS.

### RIS-3 — Adoption auf RIS `main`

- **Beobachtung:** RIS `main` @ `6c35f0e…` enthält keinen Privacy-Methodenaufrufer; der
  `orders_reader.py` auf `main` schreibt keine `subjectId`/`consumerId`/`gsi2*`-Felder.
- **Aufgabe RIS:** Bei einer späteren Übernahme des MOS-Kandidaten die auf
  `feature/ris-mo-dsgvo-integration-05` vorbereitete JWT-basierte Owner-/Consumer-Bindung
  und den Contract-Test übernehmen und erneut verifizieren. Aktive RIS-Pins bleiben
  unverändert:
  - Builder: `db4f9e79980443de1cd3d5b688a33c0cf0eb771f`
  - Clone: `5cf50a0a8e4221348c264c59432ff4c8dc580c8b`

## 3. Referenz-Evidenz (MOS, read-only)

- PR #36: `https://github.com/maynowak/mays-order-aws/pull/36` (in
  `MOS-PRIVACY-QUICK-WINS-03` regulär gemergt; Head
  `dec68d510c914cc578f20b7726afb0644beee142`; Merge-Commit
  `29b49f04014e9a8a0fb676e5ddc245d908859662`)
- PR-CI: `https://github.com/maynowak/mays-order-aws/actions/runs/51400522429`
  (success; CodeQL, Dependency Detection, Security Gate, Installer Unit Tests PASS;
  0 CRITICAL/HIGH Findings)
- Main-CI auf Merge-Commit:
  `https://github.com/maynowak/mays-order-aws/actions/runs/51404102185` (success;
  `headSha=29b49f04014e9a8a0fb676e5ddc245d908859662`; 0 CRITICAL/HIGH Findings;
  Security-Baseline 62 offene Alerts unverändert)
- Owner-Entscheidung: `XREPO_RESIDUALS=ACCEPTED_FOR_MOS_SOURCE_INTEGRATION_ONLY`;
  `RIS_PRODUCTION_COMPATIBILITY=NOT_VERIFIED`; `RIS_RUNTIME_ACTIVATION=NOT_AUTHORIZED`;
  RIS-Restpunkte RIS-1/RIS-2/RIS-3 bleiben offen; **keine RIS-Änderung/Pin-Upgrade**.
- MOS-Abschlussbericht: `docs/reports/MOS-PRIVACY-QUICK-WINS-02.md`
- MOS-Lambda-ZIP: 47.584 Bytes, SHA-256
  `4edfbdd29ad1b3eebb6ab8370728ac8bfe24c5e676ab731467dedd35bdee606a`

## 4. Grenzen

- Keine RIS-Änderung durch MOS, kein RIS-Merge, kein RIS-Pin-Upgrade, keine
  AWS-/Terraform-Operation.
- Keine Abschwächung der Consumer-Scope-Pflicht; keine Übernahme der abgelehnten
  Owner-Assertion-Route.
- Dieser Übergabeauftrag ist eine Empfehlung/Aufgabenbeschreibung für das RIS-Team, keine
  Freigabe für RIS-Deployment oder produktive Privacy-Aktivierung.
