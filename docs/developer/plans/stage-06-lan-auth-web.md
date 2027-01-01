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
- Viewer-safe data projection (sensitive student fields redacted for view-only clients)
- HTTPS/WSS transport with host-generated self-signed certificate + fingerprint display/pinning
- Migration v7: add `audit_requests.actor_ip` and `actor_user_agent` columns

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

## Transport security (TLS)

- Host serves HTTPS and WSS using a host-generated self-signed certificate (generated/stored in app data on first host start). Host UI displays the certificate fingerprint.
- Desktop clients connect with `https://`/`wss://`; first connection shows fingerprint confirmation and pins it per host/project (stored locally). Browser clients accept the certificate once via the browser's normal warning/exception flow.
- Password unlock and all API traffic occur only over HTTPS. Tokens are sent in `Authorization` headers; WebSocket authentication uses an initial auth message or `Sec-WebSocket-Protocol` negotiation — never a token in the query string.
- No plaintext HTTP fallback by default.

## Auth contract

- Edit password hash stored in `auth_settings` (scrypt + salt from Stage 1). Host UI sets/changes; never sent over network.
- Viewer access requires no password (knowing host address grants read-only, viewer-safe data only — see redaction below).
- `POST /api/v1/auth/unlock` with `{ password }` over HTTPS → on success returns `{ token, expiresAt }` (random 32-byte token stored in memory session store with role `editor`); failures rate-limited (5 attempts / minute per IP, configurable constant).
- Write requests require `Authorization: Bearer <token>` and role `editor` (host local writes have implicit editor role).
- Token expiry: 12 hours idle or server restart invalidates tokens.
- Host-only operations (`auth:setEditPassword`, server control, rollback) are refused for remote clients with 403.
- Viewer can only call read endpoints; all write endpoints check role server-side (never trust UI).
- Changing the edit password immediately revokes all remote editor tokens; the host's local session remains valid. This behavior is documented and tested.
- Viewer-safe projection: viewer responses exclude student `dob`, `hkid`, `student_no`, `web_allow`, and legacy IDs; only display name, class, grade, sex, house, entries, programme/results/standings are exposed. Full student records require editor/host role. The server enforces this projection on every read endpoint, not just the UI.

## API / IPC contracts

### HTTP API (versioned `/api/v1`)

Read endpoints:
- `GET /api/v1/health` → `{ appId, appVersion, protocolVersion, projectName, revision }` (no sensitive data)
- `GET /api/v1/snapshot` → project data needed by current screen/role (settings, events, entries, programme, results, standings; viewer-safe projection for viewers)
- `GET /api/v1/...` resource endpoints (students, events, entries, programme, results, standings, reports data; viewer-safe projection enforced server-side)
- Write endpoints: single generic envelope preferred:
  - `POST /api/v1/write` with `{ requestId, baseRevision, changes: [...] }` or resource-specific write endpoints using same envelope; define typed operations list per domain.
  - Result: `{ ok: true, revision, result? }` or `{ ok: false, code, message, fields?, conflicts? }` with HTTP 400/401/403/409.
- `POST /api/v1/auth/unlock` → token.
- WebSocket `/api/v1/ws` authenticates via initial auth message or `Sec-WebSocket-Protocol` (never a token in the URL), then broadcasts `{ type: 'revision', revision, requestId, tables: [...] }`; clients refetch affected queries.

### Conflict detection (row_versions contract)
- Stage 1 maintains `row_versions(table_name, row_key, version, updated_at)`. Every audit write wrapper updates versions for every inserted/updated/deleted row.
- Each write change op includes `{ table, key, op, expectedVersion }`:
  - update/delete: current row must exist and `row_versions.version === expectedVersion`; missing row or different version → conflict
  - insert: row key must not already exist (and no conflicting unique/domain key); existence → conflict
  - domain cross-row constraints (e.g., entry limit) validated against current DB state inside the transaction
- `baseRevision` in the envelope is informational for client freshness/refresh only; it is **not** a global write lock, so concurrent edits to different rows succeed.
- Any conflict on any change → `ROLLBACK`, return HTTP 409 `{ code:'conflict', conflicts:[{ table, rowKey, expected, actual }] }`; zero changes applied; no audit request committed; revision unchanged.
- If no conflict → apply all changes, increment revision, update row_versions, write audit, commit, broadcast revision.
- Client behavior: show conflict dialog listing conflicting rows; reload affected data; user re-applies; no automatic merge.

## Desktop integration architecture
- Refactor services so both local IPC and HTTP use same service layer (no duplicate logic).
- Host server runs in Electron main; start/stop lifecycle managed; port conflicts error clearly.
- Print/report generation remain local to each desktop client (data fetched via API); browser can download PDF/Excel from host endpoints or export via server (plan: report data + PDF generation host-side for browser; desktop can print locally from fetched data).
- Project open on host while clients connected: host can close with warning; clients disconnect gracefully.

## Migration v7 schema

```sql
ALTER TABLE audit_requests ADD COLUMN actor_ip TEXT;
ALTER TABLE audit_requests ADD COLUMN actor_user_agent TEXT;
```

Sessions remain in memory; audit includes actor type/web/client, session id, IP and user agent. `project_revision` and `row_versions` already exist from Stage 1.

## Test plan (locked before implementation)
1. Service/host API integration tests on ephemeral localhost port with HTTPS/WSS self-signed cert:
   - health/version handshake; read endpoints as viewer without token; viewer-sensitive fields redacted (`dob`, `hkid`, `student_no`, `web_allow`, legacy IDs)
   - write endpoint without token → 401/403; with editor token → success
   - unlock with correct/incorrect password; rate limiting; password change revokes remote tokens; host session survives
   - role enforcement: viewer cannot write; remote cannot change password/server controls
   - token never appears in URL; WebSocket authenticates via auth message/subprotocol; fingerprint pinning stored/checked
2. Conflict tests (using `row_versions`):
   - two clients edit same row based on same version → second rejected 409, DB unchanged, revision unchanged, no audit row for second
   - whole-request multi-entity change where one conflicts → all rolled back
   - non-conflicting concurrent edits to different rows succeed (baseRevision not a global lock)
   - create/delete conflicts handled
3. Web-entry flags: `allow_web_entry`, `web_allow`, team allow flags enforced server-side.
4. WebSocket: revision broadcast on commit; reconnect/resync; no broadcast on failed request.
5. Server lifecycle: start/stop, port in use error, bind settings, client disconnect.
6. Migration v6 → v7 adds actor IP/user-agent columns.
7. Browser/desktop session smoke/E2E (Playwright or Playwright Electron): connect, view, unlock, edit, conflict message.
8. Audit actor/session metadata correct for host/client/web writes.

## Acceptance criteria
- Host can share project over LAN; clients/browsers view without password and edit after unlock.
- Single edit password host-managed; viewers cannot write; web behaves as normal client.
- Any conflict rolls back the whole request and reports details.
- `npm run check` passes; docs updated (user guide: hosting/connecting/password).
