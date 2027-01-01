# Master Implementation Plan (Stages 1–7)

This folder contains the detailed implementation plan for each stage after the Stage 0 bootstrap. Each stage document is the source of truth for that stage's documentation-first → locked-tests-first → implementation loop (see [AGENTS.md](../../../AGENTS.md)).

Detailed stage docs:

| Stage | Document |
|---|---|
| 1 — Setup & persistence | [stage-01-setup.md](stage-01-setup.md) |
| 2 — Participants & import | [stage-02-participants.md](stage-02-participants.md) |
| 3 — Events, records & entries | [stage-03-events-entries.md](stage-03-events-entries.md) |
| 4 — Programme, heats/finals, results & scoring | [stage-04-programme-results.md](stage-04-programme-results.md) |
| 5 — Reports, exports, i18n & polish | [stage-05-reports-i18n.md](stage-05-reports-i18n.md) |
| 6 — LAN host/client, auth & web portal | [stage-06-lan-auth-web.md](stage-06-lan-auth-web.md) |
| 7 — Admin rollback, hardening & packaging | [stage-07-rollback-packaging.md](stage-07-rollback-packaging.md) |

## Cross-cutting decisions

### Application shape
- Cross-platform desktop app: **Electron + React + TypeScript + `node:sqlite`**.
- **Standalone-first**: a project is one `.sportday` SQLite file; all features work offline on one machine.
- **LAN mode (Stage 6)**: the host runs an embedded server; desktop and browser clients connect over the school intranet.
- **Default dark theme** matching the old Tkinter palette (`#1e1e1e`, `#d4d4d4`, `#0c639c` accent family), with a complete light theme. Every component must support both.
- **Languages**: English and Traditional Chinese (繁體中文). All user-facing strings come from locale files; no hard-coded labels in components.

### Folder structure (target)

```text
src/
  main/
    index.ts
    project-db.ts          database open/create + migrations
    repositories/          table-level data access
    services/              setup, participants, events, programme, scoring, audit, import/export, reports
    server/                Stage 6 embedded LAN host + web portal assets
    ipc/                   IPC handlers grouped by domain
  preload/                 narrow typed contextBridge API
  renderer/src/
    app/                   shell, routing, theme, i18n
    features/              one folder per domain (setup, participants, events, ...)
    components/            shared accessible UI primitives
  shared/                  types, constants, validation schemas, scoring types
test/                      Vitest unit/integration tests
test/fixtures/             sample files (import fixtures, small projects)
docs/user/                 user documentation
docs/developer/            developer documentation + plans
scripts/                   check/launch/helpers
archive/                   archived old implementation
```

### Project database and migrations

- Every project has `app_metadata` (`app_id = sportday-management-system`) and `schema_migrations`.
- Schema version starts at `1` (Stage 0). Each stage that changes schema adds a numbered migration.
- Migrations:
  - are ordered SQL/TypeScript migrations stored in `src/main/migrations/`
  - run inside one transaction with `PRAGMA foreign_keys = ON`
  - update `schema_migrations` and `PRAGMA user_version`
  - are tested against a fresh database and against a copy of the previous schema version
  - opening a project must enable `PRAGMA foreign_keys = ON` on that connection and verify `PRAGMA user_version` equals the latest applied `schema_migrations` version and is not newer than the app supports.
- Before running a migration on an existing project, create a safety backup next to the project (`*.pre-vN.bak`) by default (host/local only).
- New project creation creates the latest schema directly.
- Project creation is atomic: build the database in a temporary file in the same directory inside a transaction, checkpoint/close, remove any stale sidecars, then rename into place; on failure delete the temp database and any `-wal`/`-shm`/`-journal` sidecars.

### Fixed migration numbering

| Stage | Migration version | Schema change |
|---|---:|---|
| 0 | 1 | `app_metadata`, `schema_migrations` |
| 1 | 2 | setup/scoring/houses/lanes/teams/auth/audit/revision/row_versions |
| 2 | 3 | students, team members, legacy import maps/runs |
| 3 | 4 | events, event records, entries, entry rules |
| 4 | 5 | programme items, heats, lane assignments, results |
| 5 | 6 | `report_settings` persisted in project DB |
| 6 | 7 | audit actor IP/user-agent metadata |
| 7 | 8 | rollback columns and audit indexes |

Stage-specific tests must reference these exact transitions (`v1→v2`, …, `v7→v8`).

### Database conventions

- Tables use `STRICT` where supported.
- Primary keys: `INTEGER PRIMARY KEY` internally; user-facing codes are `UNIQUE` columns.
- Timestamps stored as ISO-8601 UTC strings (`TEXT`).
- Booleans stored as `INTEGER` 0/1 with `CHECK (x IN (0,1))`.
- Enumerations validated in application code + `CHECK` constraints where stable.
- All writes happen through services that wrap a transaction and record an audit entry (`withWriteRequest`).

### Revision, conflict and audit contract (foundation in Stage 1)

Every write request carries:

```ts
interface WriteEnvelope<T> {
  requestId: string          // UUID generated by client
  baseRevision: number       // project revision observed by client
  actor: ActorInfo           // host | client | web | system
  payload: T
}
```

- `project_revision` is a single-row table with an integer `revision`, incremented on every committed write request.
- `row_versions(table_name TEXT, row_key TEXT, version INTEGER, updated_at TEXT, PRIMARY KEY (table_name, row_key))` is maintained by the audit write wrapper for every inserted/updated/deleted row. This gives every mutable table row-level optimistic-concurrency versions without requiring `updated_at` columns on every table.
- Conflicting writes (Stage 6): the host validates the whole request against current row state using row versions. Every change op carries `expectedVersion` (insert expects row absence). An update/delete conflicts if the row is missing or its current `row_versions.version` differs from `expectedVersion`; an insert conflicts if the key already exists. Domain constraints are validated in the same transaction.
- `baseRevision` is informational for client freshness/refresh only — it is **not** a global write lock. Concurrent edits to different rows succeed; any conflict on any touched row rejects the whole request. The response is `{ ok: false, code: 'conflict', conflicts: [...] }` and the entire transaction is rolled back. No partial changes are applied.
- Every committed write request writes one row in `audit_requests` and one or more rows in `audit_table_changes`:
  - `table_name`, `row_key` (JSON of primary key), `operation` (`insert` | `update` | `delete`), `before_json`, `after_json`.
- Audit rows are written in the same transaction as the data change. A failed transaction writes no audit row.
- Stage 7 uses the audit rows for single-table rollback. Rollbacks themselves create a new audit request with `kind = 'rollback'`.

### Validation and error model

Services return/throw typed errors with stable codes; renderer shows field-level errors and a top-level message.

```ts
type AppError = {
  code: string          // e.g. 'validation_failed', 'file_already_exists', 'conflict'
  message: string       // human-readable, localised by renderer when possible
  fields?: Record<string, string>
  conflicts?: ConflictDetail[]
}
```

- Validation happens in the service layer (main process) and is mirrored in the UI for immediate feedback.
- Transactions are all-or-nothing: any validation/DB error rolls back the whole request.

### UI conventions

- Sidebar navigation: Dashboard, Setup, Participants, Events & Entries, Programme, Results, Reports & Export, Admin.
- Tables/grids: keyboard-friendly, inline editing where useful, clear validation underlines/messages, search/filter, empty states.
- All destructive actions ask for confirmation; important deletes use soft-delete where the domain needs history.
- Errors shown visually and with accessible text (not colour only).
- Print previews open in a dedicated window; PDF/print uses Electron's print APIs.
- Loading/busy states disable conflicting actions.

### Testing conventions

- Unit tests for pure logic (validation, scoring, diff/rollback, import mapping).
- Integration tests against temporary SQLite project files for repositories/services/audit/conflicts.
- Fixture projects created programmatically in tests; never depend on user files.
- Optional E2E tests (Playwright Electron) for critical flows once UI stabilises.
- Every stage ends with `npm run check` (typecheck + lint + tests + build) passing and a local commit.

### Legacy CAPS compatibility

- Legacy sample: `SPORT_20241211@1437.ZIP` (Sportsday; Swimming Gala uses the same structure with swim events).
- Import accepts a ZIP or folder containing `CAPS/SPORTSDAY/` or `CAPS/SWIMGALA/` (case-insensitive) or loose DBF files.
- Import is transactional, previewed before commit, and reports warnings/errors per source table.
- Legacy IDs are preserved in `legacy_*` columns/mapping tables so repeated imports and traceability are possible.
- Import is split by stage:
  - **Stage 2**: houses, lanes, teams/team members, students, parseable school settings; legacy map/runs tables.
  - **Stage 3**: `SYSCODES` events, records/standards, `ENTRY` entries.
  - **Stage 4**: `PRGMHEAT`/`PRGMFNL`/`PRGMSEMI`, `SCORETBL`/`STUD_EVENT_RESULTS`, record history (`SAVEREC`/`newrec`/`OLDRECORD`).

### Planned dependencies (introduced when the stage needs them)

- Stage 2: `exceljs` (XLSX read/write), `iconv-lite` (Big5/CP950 legacy DBF decoding), zip reader (`yauzl` or Node built-ins) for CAPS ZIP import.
- Stage 5: zip writer/reader for backup/restore (`archiver`/`yauzl` or `jszip`).
- Stage 6: `ws` for WebSocket (or built-in HTTP + `ws`); password hashing with built-in `node:crypto` scrypt (no native dependency).
- Stage 7: `electron-builder` for installers.

### Resolved decisions (contract; verified against legacy fixtures where noted)

- **Lane seeding**: default seed order follows entry/student number; auto-assignment assigns seeds to lanes in ascending `lanes.priority` order. Manual edits override.
- **Starter events**: new projects start with no events. Users may explicitly load a Sportday or Swimming starter template with a preview/confirmation step; templates are fixtures tested in Stage 3.
- **Restricted entries**: restricted slots are the up-to-3 restricted slots (max 2 field + 1 track or 1 field + 2 track); unrestricted slots are extra slots. `slot_kind` is assigned by slot placement; legacy `ENTRY_1..3` map to restricted and `ENTRY_4..8` map to unrestricted (verified against sample before locking tests).
- **Entry restrictions**: `entry_rules.restriction_mode` is `block` or `warn`; default `block`. Warnings are always shown.
- **Ties**: competition ranking allows tied places (e.g. `1,1,3`); duplicates are warned, not errors; verify legacy sample behavior before locking Stage 4 tests.
- **Record bonuses**: mark better than current record → `record_bonus` only; mark equal to current record → `record_even_bonus` only; standard bonus triggers when mark meets/beats the current record row's `standard`. Verify against `SCORETBL.DBF` sample before locking Stage 4 tests.
- **Bonus multiplier**: `bonus_multiplier` multiplies the sum of bonus components (participation + standard + record + record-even), not the position base; formula precedence documented in Stage 4.
- **Single-day mode**: `phase` (`heats`/`semifinal`/`finals`) is independent of calendar date; both phases may share one date. Finals bonus rules depend on the programme item's phase/`is_final`, never on date comparison.
- **Language storage**: app-level user setting (userData/localStorage), not project DB. Reports use the current UI language.
- **Password change / sessions**: changing the edit password immediately revokes all remote editor tokens; host local session unaffected; remote tokens expire after 12h idle; unlock attempts rate-limited.
- **Date validation**: finals date before heats date is blocked with a field error.
- **Student identifier**: `student_no` is trimmed and case-insensitively unique; import update mode matches case-insensitively.
- **Viewer privacy**: viewer snapshot uses a safe projection excluding `dob`, `hkid`, `student_no`, `web_allow`, and legacy IDs; only name/display class/grade/sex/house/entries/results are visible. Full student records require editor/host access.
- **LAN transport**: HTTPS/WSS with a host-generated self-signed certificate; host displays fingerprint; desktop clients pin after confirmation; browser users accept certificate once. Passwords only over HTTPS; tokens sent in `Authorization` headers; WebSocket authenticates via initial auth message/subprotocol (never query string `?token=`).
- **Legacy `SYSTEM.MEM`**: imported best-effort for known scalar variables with warnings; DBF-backed settings are authoritative; unparsed values remain manually editable.
- **Report layouts**: Stage 5 persists report content customisation in `report_settings` and keeps layouts configurable.

---

## Phase workflow reminder

For Stages 1–7, before editing code: update the relevant user/developer docs (including the stage doc), write and lock tests, implement, run `npm run check`, and commit locally (no push unless asked). See [AGENTS.md](../../../AGENTS.md).
