# Submission checklist

**System:** Attendance Monitoring System (Presence)

**Academic scope:** PFEBSIT 002, Weeks 13–18. The closest option is **Project 12, Attendance Alert System**, subject to your official registration and approved scope.

**Source:** [GitHub repository](https://github.com/Jecv25/attendance-monitoring-system). Record the exact commit used for your demonstration and evidence.

## Confirm the registered scope

The Project Options guide requires one officially registered project per student, with no duplicate titles in a class section. The student reports approval for the switch from the backup-monitor project to Attendance Monitoring System. Use the exact project number, title and approval reference from the official registry or written approval. The prototype rule of three finalized absences in a 30-day window is a proposed classroom rule. Record the approved threshold and permitted recipients if the instructor specified them.

For registration or amendment, prepare your student name and ID, class section, selected project number and title, alternatives if requested for a new selection, one-paragraph bounded workflow, intended users, and submission date and method. Put identifying details in the instructor's private submission channel. Record the approval reference and approved scope in the [individual records](../Week-18-E3/Individual-Records.md).

## Include these items

| Item | Location or action |
|---|---|
| Working Flutter Web client and backend API | [Frontend instructions](../../frontend/README.md), [project setup](../../README.md), [example configuration](../../.env.example), [OpenAPI contract](../../docs/api/openapi.json) |
| Scope, diagrams and design decisions | [Trust boundaries and data flow](../../docs/architecture/boundary-and-data-flow.md), [screens](../../docs/architecture/screen-flow.md), [data model](../../docs/architecture/data-model.md), [architecture decision](../../docs/decisions/architecture.md) |
| Weekly reports and activities | [Weeks 13–18 index](../README.md) |
| Reproducible verification | [Current verification](Current-Verification.md), [evidence map](Evidence-Map.md), original failures, expected and actual outcomes, version, test date, environment, and rerun instructions |
| Representative-user testing | Run the [UAT scenarios](../Week-17-SA9-AS3/UAT-Plan.md) with actual participants. Complete the [result sheet](../Week-17-SA9-AS3/UAT-Records.csv), document dispositions and rerun approved fixes. |
| Individual assessment | Rehearse the [defense](../Week-18-E3/E3-Defense.md). Complete the [individual records](../Week-18-E3/Individual-Records.md) from your actual contribution, reflection, authorized peer review and scheduled assessment. |
| Review and disclosure | Check the instructor's rules on independent work and AI assistance. Review each report and reproduce the cases you will defend. Record actual help received and cite sources. [Acknowledgments](../../docs/acknowledgments.md) |

## Run the project

From the repository root in PowerShell, use `.\scripts\setup.ps1` for a fresh checkout, then `.\scripts\run.ps1`. If the same web build is already available, use `.\scripts\run.ps1 -SkipBuild`. Open **http://127.0.0.1:8000** for local development. Select `admin`, `teacher`, or `supervisor` and use the matching password in the local configuration. For the HTTPS assessment, use the certificate and trust steps in the deployment instructions. [Run commands](../../README.md) · [HTTPS and deployment instructions](../../deployment/README.md)

Use fictional records in reports, screenshots and tests. The submission can include `.env.example` and sanitized results. Keep actual passwords, `.env`, private keys, session cookies and live databases in protected local storage. Identify completed review work, AI-assisted work, and your personal contributions accurately.

**To finish the submission:** confirm the official scope, capture the build and commit identifier, complete representative-user observations and sign-off, record your own contribution and reflection, and follow the teacher's instructions for peer review and the individual defense.

## Submit to the instructor

1. Open the submission folder and check the six weekly reports against the assessment instructions. Fill the registration and actual participation records through the approved method.
2. Confirm your exact submission commit with `git rev-parse HEAD` after the agreed files are committed. Include that value, the repository link, and the result date with the submission.
3. Submit the separate weekly PDFs and the repository link. Include `docs/` and `evidence/` if submitting a local copy of the source. Keep participant identifiers, approval documentation and signatures in the instructor's private submission channel.
4. Use the [E3 sequence](../Week-18-E3/E3-Defense.md) for a rehearsal with your approved scope and test data. Practice opening a report, showing the alert, explaining one corrected defect, and answering how the system protects access and handles failure.
