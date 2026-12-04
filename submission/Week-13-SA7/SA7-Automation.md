# SA7 · Advanced automation and scripting case

## Workflow and responsibility

Presence records attendance for a fictional class and routes recurring absences for review. The administrator prepares accounts, roster and sessions. An assigned teacher records attendance, finalizes after all entries are marked, and gives a reason for any later correction. The backend keeps the authoritative state. A designated supervisor reviews interventions and records follow-up within the proposed controlled scope. Existing session-reminder alerts are issued when a staff submission is overdue and use a separate timing rule.

```mermaid
flowchart TD
    A[Admin prepares a class and roster] --> B[Teacher records and finalizes attendance]
    B --> C[Evaluate finalized absences per student and class]
    C -->|Below threshold| D[Keep the attendance record]
    C -->|Threshold reached| E[Store intervention and notice]
    E --> F[Worker attempts delivery]
    F -->|Delivered| G[Authorized staff acknowledge and record follow-up]
    F -->|Temporary error| H[Retry within attempt limit]
    F -->|Permanent error or exhausted| I[Escalate for human action]
    H --> F
    E -->|Unacknowledged past deadline| I
    B -->|Reasoned correction| C
```

The configured prototype rule is three finalized explicit `Absent` records for the same student and class in the past 30 days. `Pending`, `Late` and `Excused` do not add to that count. Treat those values as a proposed classroom rule. The student reports approval for the attendance project. Record the registered scope and any approved policy values privately.

One ongoing case retains its identity when the worker repeats its scan. The lifecycle is Open → Acknowledged → Followed up. A case can resolve when a correction or the rolling window reduces the absence count below the threshold. The historical case is preserved when a later crossing opens another case. Teachers can view their assigned classes' cases with restricted note visibility. Admin and Supervisor manage acknowledgments and follow-up. [Data flow and trust boundary](../../docs/architecture/boundary-and-data-flow.md) · [API reference](../../docs/api/openapi.json)

The Interventions page reads `GET /api/interventions`. An authorized user acknowledges with `POST /api/interventions/{id}/acknowledge` and records a note with `POST /api/interventions/{id}/follow-up`. The notice routes to active supervisors, with admins as fallback if there are no active supervisors. An open case escalates to admins after the configured deadline, 24 hours by default. Review `ATTENDANCE_ABSENCE_THRESHOLD`, `ATTENDANCE_INTERVENTION_WINDOW_DAYS`, and `ATTENDANCE_INTERVENTION_ESCALATION_SECONDS` in the example configuration. [Intervention screen](../../frontend/lib/workspace.dart) · [Domain rules](../../backend/app/interventions.py) · [Configuration example](../../.env.example)

The December 3 backend run observed a single case opening at three finalized absences, repeat-scan deduplication, rejected teacher follow-up, valid supervisor acknowledgment and follow-up, case resolution after correction, and a later new crossing. It verified one overdue-case escalation, recovered intervention delivery on attempt 2 after a transient failure, and routed a permanent failure for action on attempt 1. [Focused intervention tests](../../backend/tests/test_submission_workflow.py) · [Actual result](../../evidence/submission-checks/backend-tests.xml) · [Structured intervention transitions](../../evidence/submission-checks/intervention-delivery.json)

| Case | Acceptance criteria |
|---|---|
| SA7-N1 | Save and finalize a complete class session. Confirm the report and audit history reflect the actual record. |
| SA7-N2 | Finalize a learner's second counted absence, then their third. Observe zero intervention notices before the crossing and one on crossing. Repeated evaluation leaves one active case and one logical notice. |
| SA7-N3 | An authorized reviewer acknowledges an open case and adds a follow-up note. Audit records show the actor, action and time. A valid correction can lower the count and resolve the case. |
| SA7-A1 | Invalid forms, pending entries and unauthorized class or role writes are rejected with state preserved. |
| SA7-A2 | Controlled temporary provider failure recovers within the attempt budget. Unavailable or permanently rejected delivery becomes visible for staff action. Attendance stays stored. |
| SA7-A3 | A notice left unacknowledged past the configured deadline escalates once. A subsequent restart retains persisted notices and audit records. |

## Activity 1 · Three trigger decisions and interpretation

| Scenario | Chosen trigger | Why it fits | Rejected alternative and remaining cost |
|---|---|---|---|
| Attendance threshold crossing | Recompute from saved, finalized attendance and reasoned corrections, with periodic reconciliation for the rolling window and delayed escalation | The trigger reacts to meaningful attendance changes and scheduled deadlines. Persistent case identity allows reevaluation without repeat notices. | A browser timer stops when the tab closes. A worker needs an operational owner and a health signal. |
| Received and validated office request | Event on committed request with a persistent queue | Each request can notify promptly and retry independently. Staff can examine a rejected request separately. | A single nightly export delays feedback. The event path requires an authorized event source and stable ID. |
| Daily office totals | Scheduled aggregation with explicit time zone and one result per date | Staff receive a predictable batch report without recomputing for every change. | Cross-record updates on every write can create a report before other transactions complete. The scheduled job needs a policy for late corrections. |

**Observed.** The project stores attendance, alerts and work state in SQLite. Earlier controlled-clock tests recorded one delivery per logical event after repeat processing. The office request and aggregate examples are design comparisons constrained by their stated latency, volume, access and support needs.

**Interpretation.** The absence rule and overdue-session rule have distinct inputs. Counting saved absences uses a student's explicit status and the class window. An overrun uses a staff submission deadline. Treating unfinished records as absence would create incorrect intervention notices. The database lets a scan detect both kinds of work after a browser disconnects. Finite attempts bound delivery work while retaining enough state to review failures. The same approach would add delay to a time-critical request system if scans ran infrequently. A receiver-aware event offers faster feedback in that case. Daily reporting has a different goal and benefits from a fixed cutoff.

**Recommendation.** Keep one approved threshold and one ownership path for the classroom build. Record the configured rule at execution, test the boundary and a correction, and give supervisors a way to see when the worker last ran. Decide how late entries change the daily report before deploying any additional workflow. [Automation design and comparison](../../docs/automation/automation-design.md)

## Activity 2 · Controlled delivery failure and interpretation

Actual controlled run, **December 3, 2026, Asia/Manila**. The worker was driven with a controlled clock, and the provider was a local inbox.

| Scenario | Predicted result | Observed result |
|---|---|---|
| Normal | One successful attempt and one inbox item | Delivered, attempt 1, one item |
| Transient | Retry once and recover without duplicate inbox item | Delivered, attempt 2, one item |
| Permanent rejection | Stop retries and mark for review or escalation | Human action required, attempt 1, no inbox item |
| Continued unavailability | Stop after three attempts with review state | Human action required, attempt 3, no inbox item |

**Observed.** The result includes recorded transitions and stable event IDs. The worker tests also cover repeat scans, leases, readiness and persisted work. The temporary failure ran against a controlled adapter on a separate database. [Current controlled results](../../evidence/submission-checks/automation.json) · [Earlier worker logs](../../evidence/week13/worker-structured.jsonl) · [Executable worker tests](../../backend/tests/test_worker.py)

**Interpretation.** The delivered and terminal counts give an operator a way to check where a case ended. The transient path's single inbox entry supports duplicate-delivery prevention for the local adapter. The permanent and unavailable paths end at one and three attempts respectively, supporting the retry budget under the tested conditions. Stored error and attempt state make a failed delivery visible after the request ends. A source review and targeted API tests are needed to establish which database changes are atomic with attendance finalization. The controlled clock moves directly between due states, so elapsed retry seconds in that run do not measure real wall-clock response.

**Recommendation.** During manual recovery, check the recipient, error category and last attempt, correct the dependency and queue a new controlled recovery. Preserve earlier attempts. If a future implementation adds email or SMS, require the external adapter to honor timeouts and unique delivery keys, then verify that integration separately.

## Implementation, configuration and maintainability

Use a separate fictional database for controlled failure injection. The backend separates domain rules, persistence, request processing and delivery. Take the retry settings and roles from the source and current configuration when rehearsing. Use the documented health endpoint, worker heartbeat, and notification history to find overdue and failed work. Attach source version, test scenario, expected and actual behavior, and safe correlation or event identifiers. [Worker implementation](../../backend/app/worker.py) · [Configuration example](../../.env.example) · [Operations runbook](../../docs/deployment/runbook.md) · [Maintenance plan](../../docs/maintenance.md)
