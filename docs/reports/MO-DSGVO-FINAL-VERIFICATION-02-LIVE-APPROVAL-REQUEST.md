# MO-DSGVO-FINAL-VERIFICATION-02 — Privacy Live-E2E Approval Request

**Status:** prepared; **not approved and not executed**. This document is not an
AWS authorization. Do not populate it with tokens, passwords, or secret values.

## Requested scope

One opt-in run of the existing `tests.test_privacy_e2e` suite against an isolated,
disposable Mays-Orders test stack, with synthetic subjects/orders only. The suite
uses the API to create/read orders, directly invokes the handler for privacy
inspect/export/erase, writes synthetic DynamoDB fixtures, sends asynchronous
work through SQS, executes one synthetic ERASE and one ANONYMIZE path, and then
deletes all run-owned records and verifies the table and queues are empty.
No production or real-person data. No Terraform apply/destroy, deployment,
resource creation, provider change, backup restore, or cutover is included in
this request.

The current suite explicitly skips X13 (the missing-secret case) because that
case requires a separate secret-absent stack. No change to the configured
Lambda secret is requested.

## Required operator approval

Before setting any live gate, the authorized environment owner must fill in and
approve all of these fields:

| Field | Required value / confirmation |
|---|---|
| Approver and role | Named person authorized for the isolated account/stack |
| Approval date and expiry | Explicit bounded execution window |
| AWS account | Exact 12-digit account ID; must match caller identity |
| AWS profile | Locally configured profile name; credentials remain local |
| Region | Must be `eu-central-1` |
| Project/table | Exact disposable project and DynamoDB table; table must be `ACTIVE` and empty before and after |
| Handler | Exact Lambda function name; state `Active`, update `Successful` |
| Handler artifact | Exact Lambda `CodeSha256` approved for this run |
| API | Exact API base URL for the same isolated stack |
| Main queue and DLQ | Exact URLs; both must be empty before and after |
| Consumer | Exact consumer ID expected by this test stack |
| Test identities | Two synthetic Cognito subjects, with locally available access tokens whose JWT `sub` matches each subject |
| Internal invoke token | Locally available secret value matching the deployed handler; never enter it in this document, Git, chat, shell history, or logs |
| Cleanup | Explicit approval for exact-key deletion of only records created/registered by this run, including cleanup on setup failure |
| Expected cost/impact | Owner confirms existing test resources only and accepts API/Lambda/DynamoDB/SQS invocation costs |

## Exact harness gates

Only after the approval above and independent preflight verification, the test
operator may set:

```text
MO_PRIVACY_LIVE=1
MO_E2E_LIVE_CLEANUP=1
PRIVACY_E2E_INVOKER_APPROVED=1
```

The harness also requires nonempty values for:

```text
AWS_PROFILE
AWS_REGION
PRIVACY_E2E_ACCOUNT_ID
PRIVACY_E2E_TABLE
PRIVACY_E2E_HANDLER
PRIVACY_E2E_CODE_SHA256
PRIVACY_E2E_PROJECT
PRIVACY_E2E_CONSUMER_ID
API_BASE_URL
PRIVACY_E2E_QUEUE_URL
PRIVACY_E2E_DLQ_URL
PRIVACY_E2E_SUBJECT_A
PRIVACY_E2E_SUBJECT_B
PRIVACY_E2E_ACCESS_TOKEN_A
PRIVACY_E2E_ACCESS_TOKEN_B
PRIVACY_E2E_INTERNAL_TOKEN
```

Access tokens and internal token are secret values: provide them only through
the operator's protected local environment/secret injection. Do not copy them
into reports or commit environment files.

## Built-in preflight and abort conditions

`tests/test_privacy_e2e.py::_verify_preflight` verifies caller account, region,
handler state/update status and exact `CodeSha256`, active empty table, empty
main queue/DLQ, and token-subject matches. Any mismatch aborts before fixture
creation. During teardown it checks that registered order keys are gone and
that the table and both queues are empty. Setup failure attempts cleanup before
raising.

Run only the focused command after approval:

```text
python -m unittest tests.test_privacy_e2e -v
```

Capture the approved target identity, handler hash, test result, X13 skip, and
cleanup evidence; redact all token/secret values. If cleanup is incomplete,
stop and have the authorized operator investigate—do not widen deletion scope.

## Existing Installer PR #20

PR #20 is an open installer-lifecycle remediation PR. It is not needed to run
this already-existing privacy harness and provides no privacy live evidence.
Do not merge or deploy it as part of this test. If the operator chooses to
install/recreate the target stack, that is a separate infrastructure action
requiring its own explicit approval and validation; it is outside this request.

**Current decision:** no approval values have been supplied or independently
verified; all live gates remain unset; no AWS call is authorized by this request.
