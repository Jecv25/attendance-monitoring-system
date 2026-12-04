# Representative-user acceptance testing

**Status: Pending Human Participation.** Run this plan with instructor-approved representatives using fictional data. Prepare one isolated class fixture, at least two teacher accounts with separate assignments, a supervisor and an administrator. The instructor or authorized reviewer identifies the decision maker. Each participant can record what they see in the [result sheet](UAT-Records.csv).

## Run and record

1. Write down the date and time in Asia/Manila, build or commit, browser/width, fictional dataset, test roles, and approval reference. Keep personal identifiers and approval records in the instructor's permitted submission channel. A participant code is sufficient for the public evidence package.
2. Give participants the task and expected business outcome. Let them navigate and describe what happened. Preserve observations, errors and safe evidence with the scenario ID.
3. Mark each scenario Pass, Fail, Blocked or Not Run. Record a finding for each difference, including severity, an evidence link and the owner. The reviewer accepts, prioritizes, defers, or rejects the finding with a reason.
4. After an approved fix, repeat the original scenario and appropriate regression cases. Keep the original observation. Record retest build, date, evidence and result in the same finding record.
5. Record accepted, conditionally accepted, or rejected, with who decided, when, scope and conditions. An internal developer test can support the reviewer and has its own evidence source.

| ID | Role and controlled task | Expected result | Evidence and acceptance role |
|---|---|---|---|
| UAT-01 | Admin creates a fictional roster, assigns a teacher and schedules a session. Try an end time earlier than start. | Normal records persist and invalid times are rejected. | Session/roster or safe rejection. Admin representative. |
| UAT-02 | Assigned teacher saves Present, Late, Absent and Excused on four fictional learners and leaves a fifth unmarked. Refresh. | Four selected entries persist. The unmarked learner remains Pending, and the report agrees. | Saved state, refresh and report. Teacher representative. |
| UAT-03 | Teacher attempts finalization with one Pending entry, then finishes attendance and retries. | First attempt is rejected. Complete attendance finalizes and ordinary edits are locked. | Validation and final state. Teacher representative. |
| UAT-04 | Assigned teacher attempts a correction without a reason, then supplies a valid reason. | First mutation is rejected. Valid correction is reflected in report and audit. | Audit and corrected status. Teacher representative. |
| UAT-05 | Supervisor reads a class report and tests permitted/forbidden actions within the controlled scope. | Reports are visible. Ordinary attendance editing remains unavailable or rejected. | Role view and safe denial. Supervisor representative. |
| UAT-06 | Different teacher attempts to access a class assigned to the first teacher. | Roster and attendance data for the other class remain outside access scope. | Safe rejection. Reviewer. |
| UAT-07 | Teacher saves during a controlled interruption, recovers, and retries. | The failure is visible. Entries can be retained or confirmed through recovery. No duplicate logical update. | Before/after UI and API outcome. Teacher representative. |
| UAT-08 | Teacher and supervisor inspect a deliberately overdue class session. | Overdue-submission alert identifies the appropriate owner and does not mark pending students absent. | Notification and unchanged attendance. Supervisor representative. |
| UAT-09 | Teacher uses keyboard and a 390 px browser width for the normal task. | Controls and status remain readable and operable at the stated width. | Viewport, keyboard steps, screenshots. Teacher representative. |
| UAT-10 | Reviewer compares a saved attendance record with report counts. | Totals correspond to recorded statuses within the report scope. | Count comparison. Reviewer. |
| UAT-11 | Teacher finalizes a second and third absence for one fictional student and class within the configured window. | Second is below threshold, third creates exactly one case and a notice. A repeated check produces no duplicate notice. | Two counts, case ID and notice state. Supervisor representative. |
| UAT-12 | Supervisor acknowledges and records a follow-up. A teacher tries the same oversight action. | Supervisor actions persist with audit actor/time. Unauthorized mutation is rejected. | State, note, audit and safe denial. Reviewer. |
| UAT-13 | Assigned teacher corrects the counted third absence to Present with a reason. | Count falls below threshold and the active case resolves while prior actions remain available. | Correction and case/audit history. Supervisor representative. |
| UAT-14 | Leave a fictional notice unacknowledged beyond the configured deadline in a controlled clock exercise. | One escalation reaches the intended authorized recipient. | Escalation audit and repeat-scan result. Supervisor representative. |
| UAT-15 | Admin edits the roster after deactivating a fictional roster member. | Inactive membership can be removed. A previously created session's roster snapshot remains intact. | Roster and prior session comparison. Admin representative. |

Use a threshold value and timing rule recorded from the instructor-approved classroom scenario. The expected counts in UAT-11 and UAT-13 assume the project's proposed defaults. The participant adapts the sequence if a different rule was approved.

## Session and finding record

| Field | Actual entry |
|---|---|
| Session ID, date/time and approved environment | Pending |
| Build/commit, browser, and fictional dataset | Pending |
| Participant codes and represented roles | Pending |
| Instructor-approved scenario and decision authority | Pending |
| Result sheet and observed evidence | Pending |
| Final decision, authority, date and conditions | Pending |

For each finding record its ID and scenario, expected and actual behavior, severity, evidence, owner, decision and reason, fix commit, retest date and result, and reviewer acknowledgment.
