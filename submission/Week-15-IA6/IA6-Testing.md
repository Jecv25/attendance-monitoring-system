# IA6 · Integration testing and security hardening

Run automated checks with controlled users, classes, sessions and a temporary database. Link every final claim to an expected result, actual result and versioned artifact. The API suite is the executable equivalent of a Postman collection for the tested endpoints.

From the repository root:

```powershell
.\.tools\python\python.exe -m pytest -q
.\.tools\python\python.exe -m ruff check backend scripts
Set-Location frontend
flutter analyze
flutter test
flutter build web --no-web-resources-cdn
```

Use the evaluated browser workflow with an isolated fixture database. Consult the [project run instructions](../../README.md) before rerunning an evaluator that writes evidence files. Keep previous recorded runs for your comparison.

## Activity 1 · Traceability and interpretation

| ID | Type | Procedure and expected result | Evidence |
|---|---|---|---|
| IA6-F1 | Positive, interoperability | Add class and roster, schedule, mark and finalize one session. Report counts and audit reflect saved state after reload. | [Backend API tests](../../backend/tests/test_api.py), [browser workflow](../../evidence/week18/browser/results.json) |
| IA6-F2 | Boundary, reliability | Finalize the second then the third counted absence for one fictional learner in one class. Only the third crosses a default threshold of three. Evaluate again and keep one logical notice. | [Intervention cases](../../backend/tests/test_submission_workflow.py) |
| IA6-F3 | Positive, correction | Acknowledge a case and store authorized follow-up. Correct the third absence with a reason. Count and case state reflect the adjustment and audit retains the history. | [UAT steps 11–14](../Week-17-SA9-AS3/UAT-Plan.md) and automated intervention tests |
| IA6-I1 | Invalid, not-found | Submit reversed schedule times, a partial roster, missing fields, and a nonexistent session. Controlled errors, with no partially written attendance. | [API cases](../../docs/testing/test-catalog.md) |
| IA6-B1 | Boundary | Try an oversized identifier or pagination value and a maximum valid date. Expect a controlled client error for invalid range or valid response at an accepted limit. | [Boundary and contract tests](../../backend/tests/test_api.py) |
| IA6-P1 | Authentication | Access a protected route without a valid session, with an expired session, and after logout. Document rejection and safe response fields. | [Security cases](../../backend/tests/test_security.py) |
| IA6-P2 | Authorization | Change a class ID as a teacher assigned to a different class and try an oversight action as a teacher. Expect forbidden or scope-safe rejection and no mutation. | [Role cases](../../backend/tests/test_security.py) and intervention tests |
| IA6-R1 | Duplicate and recovery | Save or finalize, then repeat the same operation after simulated response loss. Expect the saved result and a single logical state change. | [API cases](../../backend/tests/test_api.py), [Flutter state suite](../../frontend/test/workflow_test.dart) |
| IA6-R2 | Timeout or broken dependency | Controlled adapter timeout retries within three attempts and surfaces terminal failure for staff action. No attendance is silently changed. | [Worker tests](../../backend/tests/test_worker.py), [recorded transitions](../../evidence/week13/automation.json) |
| IA6-U1 | UI states | Check loading, empty, validation, signed-out, forbidden, unavailable/retry, and 390/768/1440 layouts. A late response must leave the intended current page consistent. | [Flutter state suite](../../frontend/test/workflow_test.dart), [historical widget run](../../evidence/week15/flutter-tests.log) |
| IA6-U2 | UI usability | Edit a roster when an existing member is inactive. The entry can be removed, and earlier session snapshots remain intact. | [UAT scenario 15](../Week-17-SA9-AS3/UAT-Plan.md) · [Current widget tests](../../evidence/submission-checks/flutter-tests.log) |
| IA6-S1 | Security and contract | Fresh protected exchange succeeds. Tampered or expired reports and replay return safe errors. Match actual JSON fields with OpenAPI. | [Secure exchange](../../backend/tests/test_security.py), [API contract](../../docs/api/openapi.json) |

**Observed.** The retained original run on November 8 had 40 passing backend tests and 11 passing Flutter tests. A later audit reproduced timing and workflow defects outside those cases, including a delayed-navigation crash and a finalization retry conflict. The December 3 runs added backend coverage for interventions, response/disposition feedback, inactive roster handling, reassignment and date/number boundaries, along with 18 passing Flutter checks. The latter include delayed navigation and reuse of finalization and correction operation keys. [Before findings](../../evidence/submission-checks/previous-findings.json) · [Current backend results](../../evidence/submission-checks/backend-tests.xml) · [Current Flutter results](../../evidence/submission-checks/flutter-tests.log)

**Interpretation.** An end-to-end success can coexist with unexpected states after a slow response or concurrent operation. Checking two interacting features at once is valuable because a form can pass its own tests and still fail after another page's response arrives. An isolated fake API can control timing and verify client behavior. A browser run against the real API then verifies the routing, transport and data integration. Both results should identify whether the client used a fake API, a local server or a trusted HTTPS deployment. Required expectations become traceable when a failed test identifies the exact state or status that failed.

**Recommendation.** Retain the earliest meaningful failing test output, then rerun it on the corrected build with nearby cases such as an expired session and a current-page success response. Record remaining gaps explicitly rather than inferring full coverage from the number of passing tests. [Earlier API results](../../evidence/week15/backend-tests.xml) · [Earlier Flutter results](../../evidence/week15/flutter-tests.log)

## Activity 2 · Hardening priorities and before/after record

| Risk in an intentionally weak classroom fixture | Priority and improvement | Evidence expected |
|---|---|---|
| Browser chooses its own permissions | High. Resolve account role on server and check class ownership. | Wrong-role and wrong-class rejection with state unchanged |
| Encryption key shipped with Web assets or logs expose credentials | High. Use protected backend configuration and safe audit fields. | Scan and source inspection with redacted results |
| Disable certificate verification | High. Trust the intended local CA and validate hostname and expiry. | Valid local certificate accepted, untrusted path rejected |
| Retry every error indefinitely | High. Classify failures, use a bounded attempt budget and surface human review state. | Transient recovery, permanent rejection, exhaustion |
| Assume a copied database is recoverable | High. Use a consistent snapshot and verify it in a separate recovery directory. | Recorded integrity checks and successful restored workflow |

Three earlier, recorded fixes:

| ID | Before | Fix and corresponding retest |
|---|---|---|
| HARD-01 | Dashboard and report-exchange paths returned 500. | Separated report construction from route defaults. Dashboard and exchange succeed or reject with their intended statuses. |
| HARD-02 | Rejected Origin or oversized-body paths missed expected response headers/correlation. | Apply common response decoration after these controlled rejections. Original 403/413 checks pass. |
| HARD-03 | Password normalization accepted a different secret. | Preserve supplied password whitespace semantics. A valid exact value succeeds and the trimmed alternative returns 401. |

December 3 fixes and corresponding regressions:

| Prior finding | Actual after-fix check |
|---|---|
| AUD-01 · Delayed Overview response could overwrite Students state | A late response leaves the current Students page consistent. |
| AUD-02 · Finalization retry conflicted after an uncertain response | Flutter retains the operation key on unchanged finalization and correction retries. |
| AUD-03 · Inactive roster member remained selected but invisible | Admin can remove the entry. Existing snapshots retain their members, while new sessions exclude inactive students. |
| AUD-06 · Extreme inputs returned 500 | Oversized numbers receive 422. The upper supported report date returns 200. |
| AUD-08 · Undelivered reminder went to the former teacher | Delivery goes to the new teacher after reassignment. |
| AUD-10 · Repeat recovery said a new job was queued | Second request shows the existing recovery state and the queue has a single recovery event. |

[Before findings](../../evidence/submission-checks/previous-findings.json) · [Current added API tests](../../backend/tests/test_submission_workflow.py) · [Current Flutter suite](../../frontend/test/workflow_test.dart) · [Verification record](../00-START-HERE/Current-Verification.md)

**Observed.** The original backend and password failure outputs are preserved, and the hardening log links the corresponding passing cases. The weak-configuration matrix is an analysis using a separate fictional configuration scenario. It describes priorities and the evidence each control requires. [Original backend results](../../evidence/week15/backend-before.xml) · [Original password result](../../evidence/week15/password-before.xml) · [After-fix results](../../evidence/week15/backend-tests.xml) · [Detailed hardening record](../../docs/testing/hardening-record.md)

**Interpretation.** The three fixes qualify as traceable improvements because their failures have a visible runtime symptom and an expected target. Direct function and route execution need different inputs, which explains the report-default defect. Early rejection can skip shared response code, so assertions must check both the error status and safety headers. Password whitespace is part of credential semantics, so implicit normalization changes authorization behavior even when the hash algorithm is sound. An initial passing regression does not cover each later route or feature. The newer intervention endpoints add role, state and duplicate-processing behavior to verify.

**Recommendation.** Test the bounded configuration decisions on the real application build, preserve source and environment references, and use corrective tests for each new defect before marking it resolved. Record whether the controlled HTTPS browser path and local recovery were actually run. [Hardening exercise and executive risk notes](../../docs/testing/hardening.md) · [Known limitations](../../docs/known-limitations-and-risks.md)
