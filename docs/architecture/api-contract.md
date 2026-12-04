# API contract summary

The implemented API is version `1.0.0`; generated OpenAPI at `/api/openapi.json` and interactive docs at `/api/docs` are authoritative for exact schemas. Source anchors: `backend/app/main.py`, `schemas.py`, `domain.py`, `security.py`, `database.py`; migrations in `backend/migrations/`.

Authentication uses the HttpOnly `attendance_session` cookie. Authenticated writes require the current `X-CSRF-Token`. Attendance save/finalize/correction also require `Idempotency-Key` of 8–100 safe alphanumeric/underscore/hyphen characters. A repeated key with the same actor/scope/payload returns the stored result; a different payload conflicts. Obtain `csrf` from authorized login/current-session responses; keep it in memory, not published evidence.

| Method / path | Purpose and authority |
|---|---|
| `GET /api/health/live` | Minimal process signal |
| `GET /api/health/ready` | Database and worker freshness; 503 until a heartbeat is less than 45 seconds old |
| `POST /api/auth/login` | Establish session; generic invalid-credential response and bounded throttling |
| `GET /api/auth/me` / `POST /api/auth/logout` | Current identity / invalidate current session |
| `GET, POST /api/users`; `PUT /api/users/{id}`; `POST /api/users/{id}/password` | Admin user management/reset |
| `GET, POST /api/students`; `PUT /api/students/{id}` | Authorized read; Admin management |
| `GET, POST /api/classes`; `PUT /api/classes/{id}` | Scoped class read; Admin creation/assignment |
| `GET, PUT /api/classes/{id}/roster` | Scoped read; Admin roster management |
| `GET, POST /api/sessions`; `GET /api/sessions/{id}` | Scoped read; Admin scheduling and snapshot roster |
| `PUT /api/sessions/{id}/attendance` | Admin/assigned Teacher; version + unique student/status items |
| `POST /api/sessions/{id}/finalize` | Authorized writer; version; all explicitly marked |
| `POST /api/sessions/{id}/corrections` | Authorized writer; version, student, status, 8–240-character reason |
| `GET /api/reports` / `GET /api/dashboard` | Role/class-scoped summaries |
| `GET /api/interventions` | Admin and Supervisor see review cases. Teachers see assigned classes with follow-up notes withheld. |
| `POST /api/interventions/{id}/acknowledge`, `/follow-up` | Admin or Supervisor acknowledges and records one follow-up with an 8–240-character note. Repeating the same accepted action leaves one audit event. |
| `GET /api/alerts`; `POST /api/alerts/{id}/retry` | Scoped alerts; authorized writer requeues only action-required work |
| `GET /api/audit` / `GET /api/metrics` | Permitted audit; oversight-only operational metrics |
| `POST /api/reports/exchange/send`, `/receive` | Admin-only authenticated-encryption exercise |

JSON attendance-save example (fictional IDs; no authentication material):

```json
{"version": 0, "items": [{"student_id": 1, "status": "present"}, {"student_id": 2, "status": "late"}]}
```

Successful save returns a confirmation and incremented version. Use that version for the next action. Preserve the exact original request and idempotency key for a safe retry after an uncertain outcome. A conflict requires reconciliation rather than generating a new key and overwriting blindly.

Common responses: `200` successful operation/read, `201` resource creation, `401` missing/invalid/expired session, `403` role/class/CSRF/Origin rejection, `404` missing resource, `409` duplicate/stale/idempotency/replay conflict, `413` oversized body, `422` invalid fields/business rule or unverifiable report, `429` login throttle, `503` required dependency/configuration unavailable, safe `500` unexpected failure. Generated OpenAPI and actual tests establish endpoint-specific behavior.

Paged lists allow 1–100 items and nonnegative offsets within SQLite's signed integer range. Rosters and attendance batches are bounded at 100 entries. Attendance input forbids duplicate students. Session times require explicit timezones and a duration greater than zero and at most 24 hours. Paired report dates must be ordered and at most 366 days apart. Report filters use **UTC calendar days**. The interface displays Asia/Manila times. Report totals cover the **displayed page**, and the dashboard covers the **latest 100 sessions**.

Manual alert recovery creates a separate stable recovery event with its own finite attempt budget; it does not reset history or rerun attendance writes. Repeated recovery of the same original event deduplicates. Operational notes should explain why recovery was requested; the current retry endpoint has no free-text reason payload.
