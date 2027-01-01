# LAN, Auth, Conflict and Audit Design (planned)

This document records the agreed product rules for Stages 6–7. Detailed contracts and tests will be written before implementation in those stages.

## Modes

- **Standalone**: one desktop app opens the project file; the same local core handles all reads/writes.
- **Host mode**: the host app serves the project over the school intranet (HTTP + WebSocket).
- **Client mode**: desktop or browser clients connect to the host. Browser clients behave like normal clients — anything a client can do, the browser can do.

## Roles and password

- Knowing only the server address gives **view-only** access (view entries/results/standings).
- Any editing requires the **single shared edit password** created/configured by the host.
- The edit password can only be changed by the host.
- Host/admin controls rollback, sessions, web-entry controls and password management.

## Conflict handling

- Every edit request carries the revision/base state the client loaded.
- The host validates the entire request in one transaction.
- If any conflict exists, the **whole request is rejected and rolled back**; no partial changes are applied. The result identifies the conflicting items so the client can refresh and retry.

## Audit log and rollback

- Every write request is recorded in an audit log with:
  - request ID, timestamp, actor/client source, session
  - per-table change sets: inserts, updates, deletes
  - before/after row images
- Admin has a global change log UI.
- Rollback works **per table** for a recorded request: reverting one table's changes must not affect changes to other tables in that request or elsewhere.
- Rollback itself is recorded as a new audit entry.
- Safe default: before applying an inverse change, verify the current row still matches the recorded “after” state. If later edits changed it, report a conflict instead of silently overwriting.
- Optional explicit force rollback is allowed for admins and must be logged.
