# MO-RIS-DSGVO-IMPLEMENTATION-03 — Package C: Local retention policy calculator

**Status:** local decision calculator only; not active retention, deletion, or legal advice.

## Contract

`security/retention_policy.py` is a Python-standard-library-only pure function. The caller
must explicitly provide a mapping of data class to exactly one `trigger` and a positive
integer `duration_seconds`. There are no built-in periods or implicit classes. An
unconfigured class returns `NOT_CONFIGURED` with no deadline. Start and current times must
be timezone-aware; the computed deadline is rendered in UTC, and the due boundary is
inclusive (`now >= deadline`). Repeated inputs produce the same result.

An unknown/mismatching event, malformed rule, invalid duration, or ambiguous rule fails
closed with `PolicyError`. Explicit exemptions require a non-empty reason; only reason and
an optional caller-provided reference are returned as audit metadata. Callers must keep
those values free of personal data. This function neither persists the metadata nor
identifies an individual.

Every result includes `execution_authorized: false`. A calculated deadline is a decision
input, not authorization to execute. This module has no TTL integration, scheduler,
storage, deletion, legacy/backfill mutation, or AWS interaction.

## Activation gate

Retention periods, data classes, start events, exceptions, backup/restore treatment, and
responsible owners remain subject to explicit owner and legal approval (see
`ORDER-ERASURE-RETENTION-DECISIONS.md`, R-01–R-10). None is implied by this calculator.
Any future activation requires a separately reviewed change, documented approvals,
operational safeguards and tests; this package does not implement or authorize activation.
No AWS service or dependency is introduced.

Focused test command: `python -m unittest tests.test_retention_policy`.
