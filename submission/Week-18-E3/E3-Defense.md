# E3 · Final demonstration and technical defense

Bring the [approved scope and version](../00-START-HERE/README.md), [evidence map](../00-START-HERE/Evidence-Map.md) and an isolated fictional dataset. Verify the release build, account access, API health, worker freshness, browser API origin, approved absence threshold and certificate lifetime. Record your rehearsal date and build in [individual records](Individual-Records.md). Use local account passwords privately when signing in.

## Ten-minute demonstration sequence

| Time | Show | Evidence to point to |
|---|---|---|
| 0:00–1:00 | Explain the registered project, problem, scope and roles. Show preflight health and worker status. | Approved scope, browser, health result |
| 1:00–2:00 | As Admin, show the fictional roster and teacher assignment and open the prepared class sessions. | Roster, schedule, class assignment |
| 2:00–4:00 | As Teacher, mark and save attendance, demonstrate one validation rejection and finalize. Use a prepared below-threshold learner to show the final crossing. | Saved entry, finalized report, expected and observed threshold case |
| 4:00–5:30 | As authorized Supervisor, review the case, acknowledge and add a fictional follow-up. Show a role-specific denial through a prepared technical result. | Case state and associated timestamps, audit row, denial evidence |
| 5:30–6:30 | Apply a justified attendance correction and review its effect on the count and alert history. | Before/after count, reason, actor and case history |
| 6:30–8:00 | Explain the local worker's temporary recovery, permanent failure and bounded attempts using a controlled fixture or recorded run. Show one recovery action. | Correlation ID, original attempts, review outcome |
| 8:00–9:00 | Show safe protected-exchange and HTTPS results plus recovery verification. | Approved test output, trusted transport, isolated restore integrity and workflow |
| 9:00–10:00 | Point to your evidence, explain an architecture trade-off and a limitation, and identify your own contribution. | Source/test/commit references and individual record |

Rehearse with one fictional learner in one class. For the default rule, schedule three sessions whose start dates already fall inside the same 30-day window. Finalize the first two with that learner explicitly Absent, and keep the third available for the live crossing. Mark the other roster members before finalizing. Open **Interventions** as Supervisor to see the new case, acknowledge it, then use **Record follow-up**. A reasoned correction in the third session can decrease the count to two. Decide beforehand whether to show an escalation with a controlled clock or use dated evidence. Show the actual version, environment, outcome and dependency limits when using historical artifacts as fallback.

| Fallback artifact | Scenario it supports |
|---|---|
| [Finalized attendance](../../evidence/week18/browser/04-attendance-finalized.png) and [audit](../../evidence/week18/browser/06-audit-desktop.png) | Earlier recorded save/finalize/report path |
| [Unavailable service](../../evidence/week18/browser/07-unavailable-service.png) and [browser summary](../../evidence/week18/browser/results.json) | Earlier network failure with retry |
| [Controlled failure cases](../../evidence/week13/automation.json) | Retry count and terminal state |
| [Trusted API TLS](../../evidence/week16/tls.json) and [exchange checks](../../evidence/week14/security.json) | Earlier HTTPS API exchange and safe rejections |
| [SQLite restore and workflow](../../evidence/week16/recovery.json) | Earlier isolated restored workflow |
| [Current HTTPS browser journey](../../evidence/final-evaluation/browser-verified/browser/results.json) and [supervisor follow-up](../../evidence/final-evaluation/browser-verified/browser/11-intervention-follow-up.png) | December 4 protected workflow, intervention and authorized follow-up |

## Activity 1 · Peer review of evidence and interpretation

**Record status: Pending Human Participation.** Use an instructor-authorized review with a classmate. Review only the approved evidence map and demonstration plan. Record the artifact version, scope, a reproducible check, and the actual result in [individual records](Individual-Records.md).

| Review question | Expected verification |
|---|---|
| Does a submission claim point to a matching build and result? | Evidence identifies environment, version, test and observed outcome. |
| Is each adverse case reproducible? | The recorded inputs, expected safe behavior and resulting state are understandable. |
| Can staff identify the next action after a failure? | Ownership, notification status and recovery trigger are explicit. |
| Can the presenter proceed safely during an outage? | Fallback comes from a real earlier execution and preserves its date and scope. |
| Is protected data handled safely? | Any example configuration, screenshot and report omit credentials and real attendance. |

**Observed.** The repository's earlier internal review provides example findings and disposition fields. That review supplies the format for evidence checks. Populate the peer review observations only after the authorized session. [Historical internal review](../../evidence/week18/internal-review.md)

**Interpretation to complete from the session.** Select one observed case and compare it with the evidence that supports the original claim. Explain how source version and environment affect what can be asserted. For example, an API client's recovery result answers a different question from whether the browser controls recovered safely. Explain any missed failure case in terms of who sees it and whether the system records a safe state.

**Recommendation to record.** Use the actual finding and decide with the authorized participant whether to fix it, defer it or narrow the claim. Attach the changed evidence or a documented reason. Record a passing original-case retest only after it runs.

## Activity 2 · Timed mock defense and interpretation

**Record status: Pending Human Participation.** Schedule a five-minute rehearsal and record actual timing, questions and evidence used.

| Time box | Prompt and preparation artifact |
|---|---|
| 1 minute | Explain why a durable worker and SQLite fit one controlled host, and what would change at higher write concurrency. [Architecture decision](../../docs/decisions/architecture.md) |
| 90 seconds | Diagnose a temporary provider failure using an event ID, attempts and terminal state. [Automation cases](../Week-13-SA7/SA7-Automation.md) |
| 90 seconds | Interpret one actual regression, HTTPS or performance result and identify its tested scope. [Evidence map](../00-START-HERE/Evidence-Map.md) |
| 1 minute | Identify one remaining risk and a concrete verification step. [Residual risks](../../docs/known-limitations-and-risks.md) |

**Observed.** The prompt sequence has a total time budget of five minutes. The actual student rehearsal, answers and feedback are to be recorded.

**Interpretation to complete from the session.** Compare the time and completeness of each answer with the plan. Name one point explained clearly and one claim that needed more evidence or clarification. Explain what your review of the issue taught you about the application's role boundaries or failure handling.

**Recommendation to record.** Identify a question to practice again and an evidence artifact you can reproduce personally. Record any follow-up timed result.

## Individual examination and reflection

Complete the actual E3 examination, live demonstration, panel defense and technical viva with the course reviewer. Explain one normal path, one adverse decision, one recorded fix and one limitation with source or tests you have reviewed. Record your actual contribution and reflection in the [individual records](Individual-Records.md). [Viva preparation](../../docs/defense/viva.md)
