# Project completion report

**Attendance Monitoring System / Presence** is a controlled Flutter Web, FastAPI and SQLite application. It supports administrative setup, teacher attendance recording and correction, supervisor review and intervention follow-up, reports and audit. A separate persistent worker monitors scheduled submissions and intervention cases. The student reports the attendance project change was approved. The official registration details belong in the instructor's private submission record.

| Week | Delivered technical work | Remaining academic or verification item |
|---|---|---|
| 13 · SA7 | Thresholds, notices, duplicate prevention, retries, escalation and audited corrections. Normal, transient, permanent and exhausted local delivery exercised. | Student explains trigger, recovery and ownership decisions. |
| 14 · SA8 and IA5 | Login, server-side authorization, encrypted report exercise and safe errors. The HTTPS API and 11 Firefox checks passed with active certificate validation. | The protected assessment used a temporary local CA and isolated browser profile. |
| 15 · IA6 | 50 backend cases passed, and current artifacts retain 18 passing Flutter tests, successful analysis and a release build. Earlier failures and corresponding fixes are retained. | One pre-existing Starlette TestClient deprecation warning was reported in the backend rerun. |
| 16 · Deployment | Both same-host workload profiles recorded. Verified controlled readiness, actual worker restart and isolated SQLite restoration. | Readiness remains conditional within the measured local test environment and data set. |
| 17 · SA9 and AS3 | UAT plan, OpenAPI, alternatives, maintenance ownership and bounded handover prepared. | Representative observations, dispositions, approved retests and acceptance decision are pending actual participation. |
| 18 · E3 | Timed demonstration, fallback, viva preparation and contribution templates available. | Authorized peer review, student rehearsal, actual exam, defense, viva and personal reflection require participation. |

Run `scripts/setup.ps1` and `scripts/run.ps1` from the repository root. Open `http://127.0.0.1:8000`. Setup configures the `admin`, `teacher` and `supervisor` accounts with locally generated passwords in the ignored `.env`. [Setup and verification](README.md) · [Deployment and recovery](deployment/README.md)

The portfolio was pushed normally to GitHub `main` and the remote returned the exact [portfolio publication commit](https://github.com/Jecv25/attendance-monitoring-system/commit/212aa2d46006e25da44b1bfab1c86da7cab6987f). The [weekly progress history](submission/WEEKLY_PROGRESS.md), [submission package](submission/README.md), [requirements traceability](REQUIREMENTS_TRACEABILITY.md) and [evidence index](EVIDENCE_INDEX.md) link the reports and results. The local prototype uses fictional data, a local inbox adapter, and a single SQLite instance. [Limitations and residual risks](docs/known-limitations-and-risks.md)
