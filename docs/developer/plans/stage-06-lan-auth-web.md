# Stage 6 — LAN Host/Client, Auth & Web Portal

## Goal

Share a project over the school intranet: host runs an embedded server; desktop and browser clients view data, editors unlock with the single host-managed edit password; all writes use whole-request conflict rejection and transaction rollback.

## Scope

### In scope
- Embedded HTTP + WebSocket server in Electron main process, host-enable/disable, port config, local IP display, session list
- Desktop client connection flow (address/port, optional password unlock)
- Browser portal served by host; browser acts as a normal client (view + edit with password)
- Auth: viewer read-only with only server address; single shared edit password set/changed by host; unlock returns session token; rate limiting
- Real-time updates via WebSocket (revision/change notifications; clients refresh queries)
- Conflict detection + whole-request rollback on any conflict
- Web-entry flags enforced server-side (student `web_allow`, event `allow_web_entry`, team `allow_web_login`)
- Migration v7 (sessions/audit actor metadata if needed; project revision already exists)

### Out of scope
- Admin rollback UI and packaging (Stage 7)

## Network / process model

- Host desktop window shows **Host & Clients** panel:
  - Start/stop sharing; port (default `8765`); bind address selection (`0.0.0.0` for LAN or specific interface); URL(s) e.g. `http://192.168.x.x:8765`; copy link/QR optional.
  - Edit password set/change (host only); "Lock/Unlock editing" maybe host can disable edits globally? Out of scope unless simple.
  - Connected sessions list (device/label, role viewer/editor, last seen, disconnect/revoke).
  - Project remains standalone local; server is just an access path to the same DB.
- Client desktop mode:
  - Home screen option "Connect to host" with address/port (e.g. `192.168.1.20:8765`); validate reachable + app identity handshake.
  - Starts read-only viewer; **Unlock editing** prompts for edit password; stores token only in memory (or secure storage; plan memory per session).
  - Same UI features as host except host-only admin (password change, server controls, Stage 7 rollback/audit admin? Rollback is host/admin-only).
- Browser portal:
  - Served static React web app (built renderer or dedicated web bundle) using same HTTP API/WebSocket.
  - No password → view-only pages (entries, results, standings, programme, reports preview as allowed).
  - Password → same edit capabilities as desktop client; web entry respects allow flags.
  - Responsive layout; default dark/light applies.

## Auth contract

- Edit password hash stored in `auth_settings` (scrypt + salt from Stage 1). Host UI sets/changes; never sent over network.
- Viewer access requires no password (knowing host address grants read-only).
- `POST /api/auth/unlock` with `{ password }` → on success returns `{ token, expiresAt }` (random 32-byte token stored in memory session store with role `editor`); failures rate-limited (e.g. 5 attempts / minute per IP, configurable constant).
- Write requests require `Authorization: Bearer <token>` and role `editor` (host local writes have implicit editor role).
- Token expiry/idle timeout (e.g. 12 hours or configurable) and server restart invalidates tokens.
- Host-only operations (`auth:setEditPassword`, server control, rollback) are refused for remote clients with 403.
- Viewer can only call read endpoints; all write endpoints check role server-side (never trust UI).
- Edit password change invalidates existing editor tokens? Plan: yes, revoke editor sessions on password change (host currently connected session unaffected? host local implicit; remote tokens revoked) — document and test.

## API / IPC contracts

### HTTP API (versioned `/api/v1`)

Read endpoints:
- `GET /api/v1/health` → `{ appId, appVersion, protocolVersion, projectName, revision }` (no sensitive data)
- `GET /api/v1/snapshot` → project data needed by current screen/role (settings, events, entries, programme, results, standings; viewer-safe data)
- `GET /api/v1/...` resource endpoints (students, events, entries, programme, results, standings, reports data)
- Write endpoints: single generic envelope preferred:
  - `POST /api/v1/write` with `{ requestId, baseRevision, changes: [...] }` or resource-specific write endpoints using same envelope; define typed operations list per domain.
  - Result: `{ ok: true, revision, result? }` or `{ ok: false, code, message, fields?, conflicts? }` with HTTP 400/401/403/409.
- `POST /api/v1/auth/unlock` → token.
- WebSocket `/api/v1/ws?token=` (or auth message) broadcasts `{ type: 'revision', revision, requestId, tables: [...] }` and maybe targeted invalidations; clients refetch affected queries; host also broadcasts to itself if useful.

### Conflict detection
- Each write operation includes entity identifiers + `expectedUpdatedAt`/version from the client (row-level optimistic concurrency) plus envelope `baseRevision` (sanity).
- Inside transaction, service validates:
  - updates/deletes: target row exists and matches expected version/timestamp; if changed by someone else → conflict with details
  - inserts: unique keys not already created by someone else → conflict
  - domain cross-row constraints (e.g., entry limit) validated against current DB
- Any conflict → `ROLLBACK`, return HTTP 409 `{ code:'conflict', conflicts:[{ table, rowKey, expected, actual }] }`; zero changes applied; no audit request committed.
- If no conflict → apply all changes, increment revision, write audit, commit, broadcast revision.
- Client behavior: show conflict dialog listing conflicting rows; reload affected data; user re-applies; no automatic merge.

## Desktop integration architecture
- Refactor services so both local IPC and HTTP use same service layer (no duplicate logic).
- Host server runs in Electron main; start/stop lifecycle managed; port conflicts error clearly.
- Print/report generation remain local to each desktop client (data fetched via API); browser can download PDF/Excel from host endpoints or export via server (plan: report data + PDF generation host-side for browser; desktop can print locally from fetched data).
- Project open on host while clients connected: host can close with warning; clients disconnect gracefully.

## Migration v7
- Add `audit_requests.actor_ip`, `actor_user_agent` optional columns (or already actor_label/session_id enough; keep schema minimal).
- Add `server_sessions`? Sessions are in memory; no DB required. Audit includes actor type/web/client and session id.
- Ensure `project_revision` exists (Stage 1).

## Test plan (locked before implementation)
1. Service/host API integration tests on ephemeral localhost port with temporary project:
   - health/version handshake; read endpoints as viewer without token
   - write endpoint without token → 401/403; with editor token → success
   - unlock with correct/incorrect password; rate limiting; password change revokes remote tokens
   - role enforcement: viewer cannot write; remote cannot change password/server controls
2. Conflict tests:
   - two clients edit same student/result based on same version → second rejected 409, DB unchanged, no audit row for second
   - whole-request multi-entity change where one conflicts → all rolled back
   - non-conflicting concurrent edits to different rows succeed
   - create/delete conflicts handled
3. Web-entry flags: `allow_web_entry`, `web_allow`, team allow flags enforced server-side.
4. WebSocket: revision broadcast on commit; reconnect/resync; no broadcast on failed request.
5. Server lifecycle: start/stop, port in use error, bind settings, client disconnect.
6. Migration v6 → v7.
7. Browser/desktop session smoke/E2E (Playwright or Playwright Electron): connect, view, unlock, edit, conflict message.
8. Audit actor/session metadata correct for host/client/web writes.

## Acceptance criteria
- Host can share project over LAN; clients/browsers view without password and edit after unlock.
- Single edit password host-managed; viewers cannot write; web behaves as normal client.
- Any conflict rolls back the whole request and reports details.
- `npm run check` passes; docs updated (user guide: hosting/connecting/password).
