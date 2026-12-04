# SA9 and AS3 · Solution evaluation and technical report

## Project and evidence

This Flutter Web and FastAPI solution helps a teacher record attendance and authorized staff review repeated absences. It stores roster snapshots, attendance, intervention decisions, audit history and notification processing in a controlled local database. The proposed classroom scope uses one fictional class lifecycle. See the [approved-scope checklist](../00-START-HERE/README.md) and [evidence map](../00-START-HERE/Evidence-Map.md).

| Quality | Evidence and interpretation |
|---|---|
| Functionality and user flow | Earlier browser artifacts show save, finalize, reporting and audit. Current API results verify threshold crossing, correction, acknowledgement and follow-up. Use the latest browser evidence for UI coverage. [SA7 report](../Week-13-SA7/SA7-Automation.md) · [Current verification](../00-START-HERE/Current-Verification.md) |
| Interoperability and contract | Back up response/schema claims with controlled response evidence for success, invalid input, forbidden, conflict and error paths. [OpenAPI](../../docs/api/openapi.json) · [IA6 report](../Week-15-IA6/IA6-Testing.md) |
| Access and privacy | Map roles, class scope and record visibility to positive and negative results. Include approved data and a safe configuration example. [Security case](../Week-14-SA8-IA5/SA8-IA5-Security.md) |
| Reliability and recovery | Earlier artifacts exercised retry exhaustion, local deduplication, restart and SQLite recovery. Review the selected release and environment before asserting readiness. [Deployment evaluation](../Week-16-Deployment/Deployment-Evaluation.md) |
| Usability and acceptance | Developer tests support scenario preparation. Representative-role observations, decisions, and approved-fix retests remain **Pending Human Participation**. [UAT plan and criteria](UAT-Plan.md) · [Result sheet](UAT-Records.csv) |

## Activity 1 · Measurable acceptance and interpretation

| Vague statement | Acceptance criterion | Authority and evidence |
|---|---|---|
| Attendance saves correctly | Four recorded marks persist after reload. The fifth learner remains Pending with no attendance record. Summary counts agree. | Teacher and reviewer. UAT-02 and UAT-10. |
| It prevents incorrect access | A teacher assigned elsewhere receives rejection without class details. The same authorized teacher can complete their own class. | Authorized reviewer. UAT-05 and UAT-06. |
| Alerts work | Below threshold there is no case. Crossing creates one notice. Authorized staff's acknowledgement and follow-up persist and are present in the audit. | Supervisor and reviewer. UAT-11 through UAT-14. |
| It works on a small screen | At 390 px, the teacher can reach controls, select fields and complete the normal task with keyboard navigation. | Teacher representative. UAT-09. |
| It is easy to recover | A controlled service interruption produces visible feedback. A repeated operation creates only one logical update. | Teacher and reviewer. UAT-07. |

**Observed.** The dated earlier browser results and reports provide technical observations for selected role and failure cases. The acceptance sheet has no completed observations or decision. The linked plan and CSV use the same scenario IDs, including intervention workflows.

**Interpretation.** Quantities, start state, role and outcome make a claim testable. “Alerts work” alone could refer to an overdue staff deadline or a repeat-absence threshold. The criteria distinguish the two and give a reviewer a specific case to verify. Observing a duplicate-notice count shows one result of repeat evaluation. Watching a supervisor work through a new case tests usability and handover. Developer outputs help reproduce a technical bug, while a representative can identify whether the available actions match their intended responsibility.

**Recommendation.** Have each participant perform the agreed tasks using fictional data. Attach the role, build, actual outcome, and their disposition or acknowledgment. Preserve the original finding after implementing and verifying an approved fix. Submit the actual decision through the course's permitted channel. [UAT plan](UAT-Plan.md) · [Developer verification reference](../../docs/uat/developer-verification.md)

## Activity 2 · Architecture comparison and interpretation

| Candidate | Strength and constraint | Weighted score |
|---|---|---:|
| A. Flutter Web, FastAPI, SQLite, one worker | Supports transactions with simple local provisioning. Write contention and one host limit broader operation. | 4.00 |
| B. Flutter Web, FastAPI, PostgreSQL, managed queue | Better paths for simultaneous writes and distribution, with more services, credentials and deployment overhead. | 3.45 |

**Observed.** The design record scores candidates against effort (.30), reliability (.25), security (.20), scale (.10) and ownership (.15). A change to scale-focused weighting (.10, .30, .20, .30, .10) produces 3.30 for A and 4.20 for B. These scores are reasoned assessments. The measured performance dataset is a short, single-host read workload. [Detailed decision and scores](../../docs/decisions/architecture.md)

**Interpretation.** A single-host application reduces setup demands and provides durable, transactional records for a controlled project. SQLite serializes competing writes, and the worker needs health checks and persistent work state. A separate database and queue may provide operational flexibility at larger scale, but connecting and administering them adds independent failure modes. The sensitivity result shows that the recommendation depends on scope and weighting. The score cannot measure actual reliability or privacy. Those conclusions depend on tested role access, real adoption context and meaningful workload evidence.

**Recommendation.** Keep candidate A within the controlled classroom scope. Reconsider the architecture if there is a validated need for multi-host deployment or more concurrent writes. First record the needed scale, run an appropriate workload and assign operational ownership.

## Handover and maintenance

The [README](../../README.md) contains local setup and run commands, and the [maintenance plan](../../docs/maintenance.md) assigns tasks by role. The administrator should review startup health, certificate lifetime and protected configuration. Teachers should confirm entries and audit corrections. The designated reviewer should check unacknowledged or failed notices, document follow-up, and escalate unresolved cases. Before a migration, preserve a consistent backup and verify a restored copy. Review storage, retention, access and dependency changes with the owner. [Known limitations and residual risks](../../docs/known-limitations-and-risks.md)

Recommend a conditional handover for the fictional classroom scope after current technical evidence and acceptance decisions are attached. Local inbox delivery, single-host availability, short workload measurements, and actual user authorization remain bounded by the demonstrated project.
