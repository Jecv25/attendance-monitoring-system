# Flutter Web screen flow

Design baseline. Test and browser artifacts must establish actual behavior at desktop, tablet, and narrow widths.

```mermaid
flowchart TD
  L[Login] --> D[Dashboard]
  D --> C[Classes and assigned rosters]
  D --> S[Sessions / schedules]
  C --> S
  S --> A[Attendance editor\nPending / Present / Late / Absent / Excused]
  A --> V[Saved review]
  V --> F[Confirm finalization]
  F --> R[Reports]
  F --> T{Absence threshold reached?}
  T -->|Yes| I[Interventions]
  D --> I
  I --> K[Admin or Supervisor acknowledges]
  K --> P[Record follow-up]
  P --> H
  T -->|Case remains unacknowledged| N
  D --> N[Alerts and recovery status]
  D --> H[Audit history]
  D --> M[Admin management\nusers / students / classes / assignments]
  A -->|recoverable failure| A
  V -->|authorized correction + reason| H
  D -->|logout or expired session| L
```

Admin manages setup and interventions. Teachers enter attendance for their assigned classes and can review the corresponding interventions. Supervisors review reports and perform intervention actions. The API checks every operation against the actor and class.

| State | Required user feedback | Recovery |
|---|---|---|
| Loading | Busy indicator with meaningful label | Prevent repeated consequential action |
| Empty | Explain no assigned classes/sessions/records | Offer role-appropriate next action |
| Validation | Field label and concrete correction | Retain entered values |
| Saved | Explicit confirmed backend save | Review before finalizing |
| Unsaved | Visible unsaved-change indication | Retain pending entries on recoverable errors |
| Unauthenticated | Session unavailable/expired | Return to login; no hidden privileged content |
| Forbidden | Safe access-denied feedback | Return to an authorized screen |
| Conflict | Data changed since load | Refresh/reconcile; do not silently overwrite |
| Network/server | Safe service-unavailable feedback | Retry with idempotency and retained entries |

Use labels in addition to color. Keep meaningful keyboard focus after dialogs, expose progress/status semantics, and avoid clipped tables by scrolling or switching to narrow layouts. Verify the principal journey and adverse recovery at common browser widths.
