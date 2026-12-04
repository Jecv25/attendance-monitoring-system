# Evidence index

Use the [current verification](submission/00-START-HERE/Current-Verification.md) and [evidence map](submission/00-START-HERE/Evidence-Map.md) for requirement IDs, execution records and scope. Each execution record identifies the version and environment it actually tested. Earlier failed runs are kept beside the corresponding retests.

| Evidence | Record |
|---|---|
| Reports and academic checks | [Separate weekly documents](submission/README.md) · [Traceability matrix](REQUIREMENTS_TRACEABILITY.md) · [Lab chronology](docs/laboratory-log.md) |
| PDF export and publication | [Final PDF verification](evidence/submission-checks/final-pdf-review.json) records the exact file hashes, page counts and validated paths. The [staged release check](evidence/submission-checks/final-publish-review.json) records the targeted secret scan and repository link results. |
| Automation, security and regression | [Current raw results](evidence/submission-checks) · [Automation history](evidence/week13) · [Security history](evidence/week14) · [Original failures and regression history](evidence/week15) |
| Deployment and recovery | [Local controlled release runs](evidence/final-evaluation) · [Earlier monitoring and restore evidence](evidence/week16) |
| UAT and defense | [Actual participation record](submission/Week-17-SA9-AS3/UAT-Records.csv) · [Individual records](submission/Week-18-E3/Individual-Records.md) · [Earlier browser fallback](evidence/week18/browser/results.json) |
| Run and maintain | [README](README.md) · [OpenAPI](docs/api/openapi.json) · [Runbook](docs/deployment/runbook.md) · [Maintenance plan](docs/maintenance.md) |

The source version and Flutter bundle fingerprint in a run identify the tested inputs. Use the [weekly Git history](submission/WEEKLY_PROGRESS.md) to locate the corresponding code changes and report delivery. Representative UAT and individual assessment are pending the actual sessions.
