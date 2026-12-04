# Attendance Monitoring System

**Presence** is a Flutter Web attendance application with a FastAPI API, persistent SQLite database and separate monitoring worker. It is a controlled academic prototype for PFEBSIT 002 Weeks 13–18, based on the supplied student module.

Admin manages accounts, learners, classes, rosters and sessions. Teachers record and finalize attendance in assigned classes. Supervisors review attendance and can acknowledge and record intervention follow-ups. Attendance supports Present, Late, Absent and Excused. Unmarked learners remain Pending. Finalized records require an audited correction with a reason.

The Interventions page supports attendance review for the Project 12 workflow. The example rule opens a case after three finalized absences in one class within 30 days. An unacknowledged case escalates after 24 hours. The three settings are configurable through `.env.example`. Confirm the rule and authorized participants as part of project approval.

## Run on Windows

Prerequisites: Git, Flutter with web support, PowerShell and an internet connection for initial dependencies. Python is installed **inside this checkout** by setup; no global Python installation is required. Use separate terminal windows when running individual processes.

```powershell
git clone https://github.com/Jecv25/attendance-monitoring-system.git
cd attendance-monitoring-system
.\scripts\setup.ps1
.\scripts\run.ps1
```

Open **http://127.0.0.1:8000**. The API serves the compiled Flutter app and `/api/*` from one origin. Usernames are `admin`, `teacher`, and `supervisor`. Find the corresponding password values under `ATTENDANCE_ADMIN_PASSWORD`, `ATTENDANCE_TEACHER_PASSWORD`, and `ATTENDANCE_SUPERVISOR_PASSWORD` in your local `.env` file. Keep that file out of submissions and screenshots.

```powershell
# Stop only the processes recorded by the startup script:
.\scripts\stop.ps1
# Later starts can reuse an unchanged release build:
.\scripts\run.ps1 -SkipBuild
```

Startup automatically clears a stale run record when its processes have exited (for example, after restarting Windows). If both recorded processes are still active, it prints the existing URL without starting duplicates. For a partial run, use `scripts/stop.ps1` before starting again. Stop the existing run before rebuilding or switching HTTP/HTTPS profiles.

Setup creates one fictional class, twelve learners, one session and three accounts. It preserves existing attendance records and passwords on subsequent runs. To start with a fresh class, configure a separate database path and seed it. Each evaluation run already uses a separate database.

## Development and commands

Run from the repository root unless shown otherwise:

```powershell
$taskPython = '.\.tools\python\python.exe'
& $taskPython -m scripts.manage migrate
& $taskPython -m scripts.manage seed
& $taskPython -m scripts.serve
# In a second terminal:
& $taskPython -m backend.app.worker
# Optional Flutter development server in another terminal:
cd frontend
flutter run -d web-server --web-hostname 127.0.0.1 --web-port 7357 --dart-define=API_BASE=http://127.0.0.1:8000/api
```

On Linux/macOS, create a Python 3.13 virtual environment, install `backend/requirements.lock.txt`, and use its `python` for the same module commands. Flutter Web remains the required client. Linux/macOS setup has not been executed in the submitted Windows environment.

## Verification and evidence

```powershell
.\scripts\setup.ps1 -BrowserTests
$taskPython = '.\.tools\python\python.exe'
& $taskPython -m pytest -q
& $taskPython -m ruff check backend scripts
& $taskPython -m scripts.manage openapi
& $taskPython -m scripts.exercises
& $taskPython -m scripts.tls
cd frontend
dart format --output=none --set-exit-if-changed lib test
flutter analyze
flutter test
flutter build web --no-web-resources-cdn
cd ..
& $taskPython -m scripts.evaluate
& $taskPython -m scripts.manage backup
```

The protected evaluator uses Node and Playwright Firefox on Windows with a temporary profile and a project CA. Follow the [controlled deployment commands](deployment/README.md#controlled-deployment) to install Firefox and choose a new output directory. The evaluator starts and stops its own loopback servers on ports 18080 and 18443 and uses a fresh fictional database. The standalone HTTP browser harness can use Chrome or Edge via `ATTENDANCE_BROWSER`.

`scripts.exercises` records controlled-clock retry/failure cases and a real isolated SQLite restoration. `scripts.evaluate` performs real browser journeys, predefined ordinary/peak read workloads, explicit-CA TLS checks and an actual worker-process restart. In-process security tests and real HTTPS transport checks are reported separately.

## Weeks 13-18 progress

The [weekly progress record](submission/WEEKLY_PROGRESS.md) links actual Git upgrades, test evidence and one PDF per assessment week. The first attendance implementation was committed as a combined increment. Later upgrades and the submission package have their own commits and dates.

| Week | Assessment report |
|---|---|
| 13 | [SA7 automation](submission/Week-13-SA7/SA7-Automation.pdf) |
| 14 | [SA8 and IA5 security](submission/Week-14-SA8-IA5/SA8-IA5-Security.pdf) |
| 15 | [IA6 testing and hardening](submission/Week-15-IA6/IA6-Testing.pdf) |
| 16 | [Deployment evaluation](submission/Week-16-Deployment/Deployment-Evaluation.pdf) |
| 17 | [SA9 and AS3 evaluation and UAT](submission/Week-17-SA9-AS3/SA9-AS3-Evaluation.pdf) |
| 18 | [E3 demonstration and defense](submission/Week-18-E3/E3-Defense.pdf) |

[Submission index PDF](submission/00-START-HERE/Submission-Index.pdf) · [Submission package](submission/README.md) · [Evidence index](EVIDENCE_INDEX.md) · [Requirements traceability](REQUIREMENTS_TRACEABILITY.md) · [Completion report](PROJECT_COMPLETION_REPORT.md) · [OpenAPI](docs/api/openapi.json)

## Security and operations

Authentication uses Argon2id passwords, hashed opaque server sessions, HttpOnly cookies, CSRF checks and backend role/object authorization. Nondevelopment settings require Secure cookies. The local HTTP profile is explicitly development-only. Sensitive report exchange uses AES-256-GCM with backend-owned keys, authenticated metadata, expiry and replay rejection. Keys never enter Flutter.

The worker scans every five seconds. Notifications use durable events, deduplication, leases, a two-second delivery timeout and at most three total attempts. Permanent/exhausted failures require human attention and generate supervisor escalation. Delivery is to a **local inbox adapter**, not real email/SMS. Attendance commits do not depend on delivery.

Reports paginate, and totals apply to the displayed page; dashboard scope is the latest 100 accessible sessions. Dates display in Manila time while report date-filter boundaries are UTC days. Rosters are snapshotted when a session is created. See [limitations](docs/known-limitations-and-risks.md) for residual risks and production gaps.

HTTPS evaluation uses a local CA without changing system trust; see [deployment](deployment/README.md). No certificate-validation bypass is used. Preserve `.env`, database backups and TLS files in restricted local storage; never commit them. Protect the host and its backups: the database itself is not encrypted at rest.

## Academic completion boundary

Actual UAT participation/sign-off, peer-team review, student viva, examination and personal reflection require real people. Templates and preparation are included; the repository does not claim those events occurred. The module is the academic source; technical sources and AI assistance are acknowledged in `docs/acknowledgments.md`.
