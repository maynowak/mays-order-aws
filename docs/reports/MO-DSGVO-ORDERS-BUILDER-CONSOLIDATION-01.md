# MO-DSGVO Orders-Builder Consolidation 01

## Phasenindex

| Phase | Status | Nachweis |
|---|---|---|
| A — Inputs/Defaults minimal erweitern | IMPLEMENTED | `module_builder/spec.py`, `module_builder/builder.py` |
| B — Fail-closed-/Sicherheitsvertrag | TESTED | `module_builder/tests/test_module_builder.py` |
| C — Candidate-Artefakt und Provenienz | VERIFIED | Candidate-Branch `feature/mo-dsgvo-builder-integration-06` @ `922e7e9`; Manifest-SHA `26bef413…` |
| D — RIS-Wrapper/XRepo | VERIFIED | XREPO_CONTRACT 140/0 + 4 subtests; XREPO_E2E 39/0; exact provenance VERIFIED |
| E — Abnahme/Rückintegration | READY TO PREPARE | Linux CI and both XRepo profiles passed; no merge or pin change performed |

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
- Vollständige Main-Builder-Suite nach dem Fix unter Windows: 119/119 PASS.
- Supported Linux CI run [47330405947](https://github.com/maynowak/mays-order-aws/actions/runs/47330405947), Orders HEAD `0af27509ee71ad7843277a7a4912295f2cd26bc3`: Linux Module Builder **119 tests PASS**, Terraform-dependent test executed (no skip); canonical artifacts rebuilt unchanged; CodeQL, dependency scan and security gate successful.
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
- RIS registration commit `173044fea94bf2116b4b48b0e4b93a450ff2398c` updates only the QA candidate map and preserves the earlier provenance-blocked report byte-for-byte.
- Exact-candidate `XREPO_CONTRACT`: **140 passed / 0 failed / 0 skipped / 4 subtests**; `XREPO_E2E`: **39 passed / 0 failed / 0 skipped**. Successful reports are `dsgvo-xrepo-contract-922-results-retry.json` and `dsgvo-xrepo-e2e-922-results-retry.json`; initial Windows setup failures are retained in the non-retry reports.
- First XRepo attempts exposed only local test preparation: absent ignored RIS bundles and CRLF materialization of the hash-bound addition-agent report. Supported bundle generation plus exact tracked LF bytes resolved the environment issue without changing RIS code, test assertions, or privacy evidence.
- Exact candidate source/provenance, RIS wrapper/Terraform/module/transport evidence, Linux builder CI, and both XRepo profiles are verified. No active runtime pin change, AWS mutation, deployment, Main merge, or original DSGVO-branch change.

## Grenzen / nächster Schritt

Keine AWS-Mutation, kein Main-Merge, keine Runtime-Pin-Aktivierung und keine
Änderung am ursprünglichen DSGVO-Branch. Status: **ISOLATED ORDERS INTEGRATION
VERIFIED — READY FOR DSGVO REINTEGRATION PREPARATION**. Dies ist keine
Autorisierung für Merge, Pin-Änderung, Deployment oder AWS-Operation.
