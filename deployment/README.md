# Controlled deployment

The application is a single-instance academic prototype. Build Flutter and serve its assets through the API for one origin. Start the separate worker against the same SQLite database. Keep all listeners on loopback unless an authorized maintainer provisions a trusted reverse proxy and controls ingress.

```powershell
.\scripts\setup.ps1 -BrowserTests
.\scripts\run.ps1
# Stop before switching profiles:
.\scripts\stop.ps1
.\scripts\run.ps1 -Https -SkipBuild
```

The HTTPS startup checks the local CA, certificate lifetime and key pairing. It renews the seven-day server certificate and its local CA when they are missing, invalid or within an hour of expiry. Python clients for that profile explicitly trust `.local/tls/ca.pem`. If the CA changes, use the renewed CA for the local test client. Nondevelopment settings require Secure cookies.

For a copy of the controlled release evaluation, build Flutter Web into `frontend/build/web`, then run from the repository root:

```powershell
npm.cmd ci
$env:PLAYWRIGHT_BROWSERS_PATH = Join-Path (Get-Location).Path '.tools/playwright'
node node_modules/playwright/cli.js install firefox
.\.tools\python\python.exe -m scripts.evaluate --output-dir evidence/my-new-evaluation
```

Use an unused output directory. The evaluator creates a fictional database and fresh credentials, uses loopback ports 18080 and 18443, measures ordinary and peak workloads on both profiles, and checks readiness, persisted work after a worker restart, and a separate SQLite restoration. Use `--http-port` and `--https-port` to select other unused test ports. `--skip-browser` runs the API and worker checks and records browser verification as pending. Its output identifies the source files and served Flutter bundle.

On Windows, the evaluator starts a dedicated Playwright Firefox installation with a clean profile and observes rejection of the per-run CA. It imports only that CA into a fresh profile's NSS database under the ignored `.local/evaluation` directory, then runs the actual Flutter workflow over HTTPS. Certificate validation stays enabled. The Windows certificate store and the user's browser profiles remain untouched. [Mozilla NSS website trust flags](https://firefox-source-docs.mozilla.org/security/nss/runbooks/rootstore.html)

Recovery procedure: stop owned writers, use SQLite's consistent backup API (`python -m scripts.manage backup`), restore to a separate checked path, run migrations, verify integrity, restore the last compatible application artifact, then verify health and a full attendance workflow. Do not downgrade schema without a separately tested compatibility plan. See `evidence/week16/recovery.json` for the actual isolated restore rehearsal.

No cloud hosting, independent-server availability, real message provider or production authorization is claimed. See `docs/deployment/` for thresholds, tabletop review, release checklist and rollback decisions.
