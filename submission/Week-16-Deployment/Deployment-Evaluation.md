# Week 16 · Performance, reliability and deployment evaluation

## Activity 1 · Workload models and interpretation

The workload exercised one Windows host using one fictional class, 12 learners and one session. The two local environment profiles use HTTP for development and locally trusted HTTPS for the protected evaluation. The same declared request mix and dataset permit a profile comparison. The [current environment and version metadata](../../evidence/submission-checks/verification.json) identify the release and operating system.

| Model input | Ordinary classroom use | Peak review |
|---|---:|---:|
| Simulated concurrent users | 3 | 12 |
| Target measurement duration | 20 seconds | 20 seconds |
| Warm-up | 3 seconds | 3 seconds |
| Think time | 0.20 seconds | 0.05 seconds |
| Request weighting | 50% dashboard, 30% session list, 20% reports | Same mix |
| Predetermined targets | p95 < 750 ms, unexpected errors < 1% | Same targets |

Actual same-host results, **December 4, 2026, Asia/Manila**.

| Profile and model | Requests | p50 | p95 | p99 | Throughput | Unexpected errors |
|---|---:|---:|---:|---:|---:|---:|
| HTTP ordinary | 270 | 11.226 ms | 40.417 ms | 51.000 ms | 13.461 req/s | 0 |
| HTTP peak | 2,519 | 39.719 ms | 65.121 ms | 81.947 ms | 125.361 req/s | 0 |
| HTTPS ordinary | 276 | 9.303 ms | 28.479 ms | 37.206 ms | 13.741 req/s | 0 |
| HTTPS peak | 2,504 | 40.732 ms | 63.352 ms | 74.735 ms | 124.289 req/s | 0 |

**Observed.** All four runs met the scripted p95 and error thresholds. Mean API-process CPU and maximum RSS were 10.02% and 59.71 MiB on HTTP ordinary, 120.15% and 62.60 MiB on HTTP peak, 9.76% and 65.87 MiB on HTTPS ordinary, and 112.55% and 71.48 MiB on HTTPS peak. Process CPU values can exceed 100% across logical cores. The host had 12 logical CPUs and about 15.65 GiB of RAM. [HTTP workload](../../evidence/final-evaluation/browser-verified/performance-http.json) · [HTTPS workload](../../evidence/final-evaluation/browser-verified/performance-https.json) · [Measurement script](../../scripts/performance.py)

**Interpretation.** The result supports short, read-heavy local performance for the measured dataset. HTTPS peak p95 was 63.352 ms and HTTP peak p95 was 65.121 ms. Each profile ran sequentially with its own process and connection behavior, so these measurements describe the two configurations on this host. The higher request rate and p95 reflect the peak profile's concurrency and think time. A capacity claim involving concurrent writes or intervention actions would require a targeted workload.

**Recommendation.** Preserve the current result files and repeat the same workload after a meaningful release or deployment change. Use functional concurrency and recovery cases for integrity claims. Extend workload duration or add a separately declared write-heavy scenario when those claims are needed. [Earlier November workload](../../evidence/week16/performance.json)

## Activity 2 · Release tabletop and interpretation

**Exercise scenario.** A fictional release folder includes the UI and API source but omits the worker start command, current migration, configuration example, certificate proof and tested backup.

| Gap | Effect | Disposition | Verification |
|---|---|---|---|
| Migration and prior artifact missing | A release or rollback may open an incompatible schema | Hold the affected release | Record both versions, run migrations in a separate copy, verify the normal workflow |
| Worker missing | Due and overdue work cannot progress | Hold automation readiness | Verify heartbeat, a persisted event and restart |
| TLS trust or configuration missing | Staff can't verify a protected browser workflow | Hold HTTPS readiness | Verify trust and expiry, accepted origin, secure session behavior and real Flutter requests |
| Backup never restored | Recovery time and data integrity are unknown | Hold recovery sign-off | Restore to a separate directory, check integrity and reenact attendance save/finalization |
| Alert owner unspecified | A terminal failure may remain unattended | Assign a staff owner before rehearsal | Review the failed state, queue recovery and capture the action audit |

**Observed.** The fictional incomplete release has no reproducible execution record. The December 4 isolated restore reported integrity `ok`, recovered 12 learners, 36 attendance records and one intervention, and returned 200 for restored readiness and protected reads. The previous restore exercised save and finalize. A real worker replacement advanced the heartbeat and delivered its persisted event on attempt 2. [Tabletop record](../../docs/deployment/tabletop-review.md) · [Current restore](../../evidence/final-evaluation/browser-verified/recovery.json) · [Previous restore](../../evidence/submission-checks/recovery.json) · [Restart verification](../../evidence/final-evaluation/browser-verified/deployment.json)

**Interpretation.** A working HTTP page answers a liveness question. Readiness also depends on the database and a working scheduler. A test can preserve a notification across restart while the system still has a configuration problem in another environment. Separate profiles on one host demonstrate configuration behavior under comparable hardware and have the same host availability limit. An actual database restoration supports recovery of the tested snapshot. Rolling back to an older application needs review of schema compatibility and a reproducible earlier build.

**Recommendation.** Prioritize known-good source and configuration, validated schema and worker signals, then the backup and recovery exercise. For a deliberate rollback, keep the current database protected, stop its writers, restore a consistent snapshot in a separate directory and verify integrity and main flows before promoting it. Record actual results by profile. [Deployment checklist and rollback procedure](../../docs/deployment/runbook.md)

## Conditional readiness

The tested build is ready for a controlled, fictional-data classroom demonstration after a same-day preflight. The protected Firefox workflow passed over trusted HTTPS. The development profile uses loopback HTTP. Check the release version, worker freshness and certificate before the live session. UAT and assessment acceptance depend on actual reviewers. [Browser results](../../evidence/final-evaluation/browser-verified/browser/results.json)

Measurement limits include short reads, a single host, SQLite and the local inbox adapter. Decide any wider data use or release separately with the authorized instructor or reviewer. [Local deployment instructions](../../deployment/README.md) · [Technical limitations](../../docs/known-limitations-and-risks.md) · [Earlier deployment details](../../docs/deployment/verification.md)
