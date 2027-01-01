# Stage 7 — Admin Rollback, Hardening & Packaging

## Goal

Deliver the global audit/change-log UI with single-table rollback, harden the app for school use, and package installers for Windows, macOS, and Linux.

## Scope

### In scope
- Admin **Change Log** screen:
  - list all audit requests (filters: date, actor/source, action, table, status)
  - request detail with per-table change sets (inserts/updates/deletes, before/after diff)
  - **Roll back this table** action per table section (single-table rollback)
  - rollback preview, conflict detection, optional force rollback (logged)
  - rollback creates new audit request; original changes marked `rolled_back_at`/`rollback_request_id`
- Rollback engine + tests for edge cases
- Security/hardening pass
- Packaging: electron-builder or equivalent for Windows, macOS, Linux; app icons/metadata; scripts; smoke tests
- Full regression test suite, final documentation, release notes

### Out of scope
- Push/publish via CI (unless requested); auto-update service (optional future)

## Rollback semantics (detailed)

### Target selection
- Admin selects an audit request and one `table_name` section from that request.
- Rollback applies inverse operations for **only that table**'s changes in that request; other tables' changes remain untouched.
- If the same request changed multiple rows in the same table, all changes for that table are rolled back together (atomic).

### Inverse operation rules
For target table changes in reverse application order:
- `insert` → delete row by primary key; conflict if row no longer exists? If already deleted by later change, conflict unless force; if exists and current row matches recorded `after_json` on tracked columns → delete. If row changed since → conflict.
- `update` → restore `before_json` row values (all changed columns / full row snapshot); conflict if current row does not match recorded `after_json` on changed columns or row missing.
- `delete` → re-insert `before_json` row; conflict if primary key now exists with different data (PK reused) or FK constraints fail.
- Conflict detection compares current DB row against recorded `after_json` (for update/delete) or expected existence (insert/delete); report exact differing fields/rows.
- Safe default: **abort entire table rollback** on any conflict, apply nothing for that table; show conflicts to admin.
- Optional **force** mode (host/admin only): apply inverse changes despite conflicts, best-effort within transaction respecting FK; any DB error rolls back whole table rollback; force flag and conflicts recorded in new audit request. Force semantics for rows re-created/changed documented and tested (e.g., delete current row then restore old row; unique collisions may fail and roll back).

### Logging
- Rollback inserts new `audit_requests` row (`kind = 'rollback'`, action e.g. `rollback:<originalRequestId>:<table>`, actor host/admin, summary includes original request + table + forced flag + conflicts count).
- New `audit_table_changes` rows record the inverse operations with before/after and `rollback_of_change_id` pointing to the original change they invert.
- Original `audit_table_changes` for that table get `rolled_back_at` and `rollback_request_id`.
- Other tables' audit change rows from original request are unchanged.
- `audit_requests.status` is kept consistent from its change rows: `applied`, `partially_rolled_back`, or `rolled_back` (computed/updated in the same transaction).
- Rollback of a rollback is supported: the rollback request's own `audit_table_changes` rows are normal inverse changes; rolling them back applies their inverse (re-applying the original change), updates the original changes' `rolled_back_at`/status consistently, and creates another rollback audit request. Tests cover this explicitly.

### Schema changes (migration v8)
- Add `audit_table_changes.rollback_of_change_id INTEGER REFERENCES audit_table_changes(id)` (required, not optional).
- Add indexes for audit list filtering: `audit_requests(created_at)`, `audit_requests(actor_type)`, `audit_table_changes(table_name)`.
- No data reset; audit history preserved.

### UI
- Admin nav enabled only for host mode/local host; remote clients see no Admin rollback controls (403 server-side too).
- Change Log table with pagination/virtualized list (could grow large).
- Request detail: metadata + table sections with counts and expandable row diffs; per-table "Roll back this table" button; confirmation modal showing inverse summary; conflict modal with option to force (explicit checkbox + warning) if admin.
- Audit log search/filter; export audit log JSON/CSV optional.
- "Recent changes" widget on dashboard (host only).

## Security & hardening checklist
- Electron: keep `contextIsolation`, `nodeIntegration:false`, `sandbox` where feasible; CSP strict; no remote content loaded except localhost host URL in client mode with allowlist validation.
- IPC: validate all renderer inputs in main (schemas/server-side validation); never expose raw SQL/FS.
- Web server: bind configurable address; HTTPS/WSS with self-signed certificate + fingerprint pinning (Stage 6); CORS/CSRF strategy for local host (same-origin browser app + token header; WebSocket origin check); tokens never in URLs; request size limits; rate limiting auth; safe JSON parsing; helmet-like headers manually or small deps; viewer-safe redaction enforced on every read endpoint.
- Import/restore: zip path traversal checks, file size limits, decompression bomb limits, encoding fallback; transaction boundaries; temp files cleaned.
- Passwords: scrypt params documented, constant-time compare, no password/hash logging; token randomness and expiry; revoke sessions on password change.
- Redact secrets in audit; sanitize report HTML (escape user data).
- File handling: project path validation, backup safety copies, atomic replace.
- Dependency audit (`npm audit` check in review), no unnecessary native deps.

## Packaging & release
- Add `electron-builder` dev dependency and config (`electron-builder.yml`): appId `com.adriantung613.sportday`, productName `Sportday Management System`, artifact naming.
- Targets:
  - Windows: NSIS (and/or MSI), x64
  - macOS: dmg (x64 + arm64 or universal), category education; signing/notarization instructions documented (certs external)
  - Linux: AppImage + deb (x64); handle chrome-sandbox correctly in packages (electron-builder sets permissions); document AppArmor/user-namespace note if needed
- Icons: generate/add app icon set (`build/icon.png`, `icon.ico`, `icon.icns` placeholders or simple generated icon).
- Scripts: `npm run package` (host platform), `npm run package:win/mac/linux` (document cross-build limitations; best built on each OS or CI).
- Smoke test: launch packaged app (or `electron-vite preview`) and verify project create/open, migrations, reports, LAN start; document manual checklist.
- Release docs: install instructions per OS, uninstall/data location, code-signing caveats.

## Test plan (locked before implementation)
### Migration v7 → v8
1. Migration adds required `rollback_of_change_id` column and indexes; existing audit rows preserved.

### Rollback engine unit/integration
1. Insert rollback: delete inserted row; audit rollback entry created; original marked rolled back for that table.
2. Update rollback: restore before values; audit correct; other tables in same request untouched.
3. Delete rollback: re-insert row; FK constraints respected.
4. Single-table isolation: request changes A and B; rollback A leaves B changed; original status partially_rolled_back; rollback B later updates status.
5. Conflict detection: later change modifies row → rollback aborts with conflict, no changes; force rollback overrides and logs forced + conflicts.
6. Multi-row same table rollback atomic; any DB error (e.g., unique/FK) rolls back whole table rollback.
7. Rollback of rollback works and logs correctly.
8. Audit list/detail queries and filtering; pagination.
9. Secrets redacted; sensitive tables protected.
10. Permission: remote/viewer cannot invoke rollback endpoints/IPC; host only.
### Packaging/hardening
11. Restore/import security tests (path traversal, large/invalid zip, invalid manifest).
12. Server origin/headers/auth rate-limit tests (extend Stage 6 suite).
13. Production build + packaged smoke checks documented/automated where possible.
14. Full regression: all prior suites pass via `npm run check`.

## Acceptance criteria
- Admin can inspect global change log and roll back any recorded request's changes for one table without affecting other tables.
- Rollback conflicts are safe by default, force option logged; all rollback actions audited.
- Windows/macOS/Linux packages (or documented build outputs) produced and smoke-tested.
- Security checklist complete; `npm run check` passes; user + developer docs finalised; release notes written.
