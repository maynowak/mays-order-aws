# MO-DSGVO-LAMBDA-ARTIFACT-RECONCILIATION-01 — Stale Lambda ZIP on the DSGVO branch

**Status: PLANNED / HANDOVER NOTE** · **Owner:** Mays-Orders-Team (DSGVO branch owner) · **Datum:** 2026-12-04
**Origin:** reproduced finding during `MO-RIS-XREPO-BUILDER-CONSOLIDATION-04` (B11)
**Branch affected:** `feature/mo-dsgvo-final-verification-01` (commit `64e1341`; not changed by this ticket)

## Finding

The tracked `lambda/dist/lambda.zip` on the DSGVO branch is stale against the branch sources: the
artifact-integrity gate reports **all 13** `lambda/src/*.py` modules as missing/mismatched, and a
builder run fails closed with `Lambda artifact stale, rebuild required`.

## Why no change here

- The DSGVO branch is outside the scope of the builder consolidation; no source or artifact change was made.
- Orders `main` is unaffected: its tracked ZIP is valid and byte-reproducible
  (`90eb668d0fc0f0ce53d287f22f290037ecde8b324573b621a6d9036683946b77`, two canonical builds).

## Planned resolution (owner of the DSGVO branch)

1. Check out the intended DSGVO source state; confirm no unrelated local changes.
2. Regenerate via the canonical packaging process: `cd lambda && python3 build_zip.py`.
3. Run it twice and compare SHA-256 values (reproducibility).
4. Run `python3 -m module_builder build --preset orders-service --target <empty> --project-name <p> --validate`.
5. Commit only the regenerated ZIP with a message naming the source commit; do not create a retro-fitted manifest.

## Acceptance

- Integrity gate passes on the branch (`Lambda artifact current (13 modules)`).
- Two rebuilds produce the same hash.
- No runtime code changes; no manifest manipulation.

## Update 2026-12-23 — MOS-ARTIFACT-PORTABILITY-01 (local branch only)

Der generische kanonische Packaging-Vertrag für `lambda.zip` und
`cognito_backup.zip` (LF-Normalisierung, `ZIP_STORED`, `create_system=0`,
deterministische Reihenfolge/Metadaten, fail-closed Integritätsprüfung) ist auf
dem lokalen Branch `feature/mo-artifact-portability-01` umgesetzt und dokumentiert
(`docs/contracts/ARTIFACT-PACKAGING-CONTRACT.md`,
`docs/reports/MOS-ARTIFACT-PORTABILITY-01.md`). Der DSGVO-Branch
`feature/mo-dsgvo-final-verification-01` bleibt in diesem Task unverändert; dort
ist weiterhin ein kanonischer Rebuild nach Freigabe erforderlich.
