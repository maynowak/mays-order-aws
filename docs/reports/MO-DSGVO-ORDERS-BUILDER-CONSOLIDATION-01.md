# MO-DSGVO Orders-Builder Consolidation 01

## Phasenindex

| Phase | Status | Nachweis |
|---|---|---|
| A — Inputs/Defaults minimal erweitern | IMPLEMENTED | `module_builder/spec.py`, `module_builder/builder.py` |
| B — Fail-closed-/Sicherheitsvertrag | TESTED | `module_builder/tests/test_module_builder.py` |
| C — Candidate-Artefakt und Provenienz | VERIFIED | Candidate-Branch `feature/mo-dsgvo-builder-integration-06` @ `922e7e9`; Manifest-SHA `26bef413…` |
| D — RIS-Wrapper/XRepo | IN PROGRESS | QA-SHA registriert; offizielle XRepo-Läufe stehen aus |
| E — Abnahme/Rückintegration | BLOCKED | Linux-CI und offizielle XRepo-Läufe noch ausstehend; keine Main-Integration |

## Ergebnis

Der feste Orders-Service-Vertrag bleibt für Standard-Builds unverändert. Drei
eng begrenzte optionale DSGVO-Inputs werden nur dann in das generierte Modul
übernommen, wenn das Root-Wiring sie referenziert:
`additional_environment`, `erasure_ledger_enabled` und
`erasure_ledger_hmac_secret_arn`. Unbekannte Referenzen bleiben fail-closed.
Die Quellvalidierung blockiert reservierte Runtime-Keys, einschließlich
`HOME`, `LD_LIBRARY_PATH`, `NODE_PATH` und `X_AMZN_TRACE_ID`; Ledger-Default ist
`false`, HMAC-ARN-Default bleibt `""`, Environment-Map-Default `{}`.

## Verifikation

- Main-basierte gezielte Builder-/Default-/Contract-Tests: 29 PASS.
- Ursache der zwei Windows-Fehler isoliert: Git-CRLF-Bytes sowie plattform-/zlib-
  abhängige Metadaten/DEFLATE im Cognito-Backup-ZIP; der erste Test veränderte
  dadurch das gemeinsame generierte Fixture und ließ den zweiten determinism test
  ebenfalls scheitern.
- `build_cognito_backup_zip.py` auf kanonische LF-Nutzdaten, ZIP_STORED und
  festes DOS-Metadatenfeld ausgerichtet; neue Cross-Platform-Metadatenregression.
  Cognito-Backup-Artefakt SHA-256 `ddc814d4…`.
- Vollständige Main-Builder-Suite nach dem Fix unter Windows: 119/119 PASS;
  Linux-CI-Gegenprüfung ist noch ausstehend.
- Candidate-Builder-Suite nach Runtime-Key-Schutz: 114 PASS; zwölf fokussierte
  Default-/Block-Transformationstests nach Änderung ebenfalls PASS.
- Candidate-Lambda-Suite: 600 PASS; Compileall erfolgreich.
- Candidate regulär durch Builder generiert; `terraform fmt -check`,
  `terraform init -backend=false` und `terraform validate` PASS.
- Candidate-Branch gepusht; B10/B11, Test-Fix und Runtime-Key-Schutz sind committed.
- RIS-QA-Registrierung aktualisiert auf vollständigen Candidate-SHA `922e7e9…`;
  vorheriger Provenienz-Blocker wurde unverändert separat archiviert.
- RIS-Wrapper hat Candidate-ID/sauberen Commit geprüft und das patch-freie
  Modul installiert; Contract, 26 Outputs, acht Moduladressen und sämtliche
  Resource-/Data-Adressen der gewählten Module sind paritätisch, SQS-IAM-Gate,
  fmt/init/validate PASS.
- RIS Root Terraform: `fmt -check -recursive`, `init -backend=false` und
  `validate` erfolgreich; Terraform meldet vorhandene Deprecated-Argument-
  Warnungen. RIS Transport-Output-Tests: 18 PASS.
- Die vorherige XRepo-Ausführung war wegen der veralteten Registrierung blockiert;
  nach kontrollierter Registrierung folgen offizielle XREPO_CONTRACT- und
  XREPO_E2E-Läufe. Der aktive Runtime-Pin bleibt unverändert.

## Grenzen / nächster Schritt

Keine AWS-Mutation, kein Main-Merge und keine Runtime-Pin-Aktivierung. Vor
technischer Abnahme müssen der Linux-CI-Lauf sowie XRepo-Contract und XRepo-E2E
mit gültiger Provenienz bestanden werden. Bis dahin lautet der Status
**BLOCKED — NOT READY FOR DSGVO REINTEGRATION**.
