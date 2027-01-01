# Stage 1 — Setup & Persistence

## Goal

Turn the Stage 0 project file into a working project session with persistent school setup, scoring defaults, houses, lanes/points, teams/officials, edit password, and the audit foundation that every later write uses.

## Scope

### In scope
- Project session service (open/close, schema migrations, write envelope, audit logging)
- Migration framework and migration v2
- School & competition setup form
- Scoring defaults and ranking/position scores
- Houses CRUD
- Lane settings CRUD
- Teams & working-team setup (team definitions; member assignment arrives in Stage 2)
- Host-managed single edit password (hash storage, change by host)
- Dashboard summary populated from setup data
- Audit log foundation on every service write (UI viewer deferred to Stage 7, minimal recent activity on dashboard optional)

### Out of scope
- Students, events, entries, results, reports, LAN server, web portal, rollback UI

## UI / User flows

### Sidebar
- **Dashboard**: project name/file, school name, competition title, dates, counts (houses, lanes, teams), recent changes summary (count only in Stage 1).
- **Setup** (new screen) with tabs/sections:
  1. **School & Competition**
     - School name (required)
     - Competition title (required, default "Annual Sports Day")
     - School year (text, e.g. `2026-2027`)
     - Heats date (date input; optional for one-day meets)
     - Finals date (date input; required; blocked with a field error if before heats date)
     - Save button; validation inline; unsaved-changes indicator
  2. **Scoring & Ranking**
     - Default scores:
       - Participation score (default `1`)
       - Absent penalty (default `-1`)
       - DQ score (default `0`)
       - Participation bonus (default `1`)
       - Standard-time score — heats / finals
       - Extra score for breaking record — heats / finals
       - Extra score for record EVEN — heats / finals
       - Relay multiplier (default `2`)
     - Numeric inputs allow decimals (stored REAL); inline validation.
     - Ranking / position score table: one row per place (1..N), editable points; Add place / Delete last place (places always contiguous 1..N).
     - Save all atomically.
  3. **Houses**
     - Table: code (unique, short), name (required), display colour (optional hex), sort order
     - Add / edit inline / delete (confirm; blocked if referenced by students in Stage 2+ with clear message)
     - Validation: code non-empty, case-insensitive unique; name non-empty.
  4. **Lanes & Points**
     - Table: position (1..N), lane priority (integer, unique), position score (number)
     - Add lane / delete lane; at least one lane required
     - Validation: position contiguous positive integers; priority positive unique; scores numeric.
  5. **Teams & Officials**
     - Table: team code (unique), full name (required), participation score (number), add to class score (bool), add to house score (bool), allow web login (bool)
     - Add/delete team; active flag; Stage 2 adds member assignment.
  6. **Security**
     - Shows whether edit password is set (never displays hash/plaintext)
     - Host-only: set or change the single shared edit password (min 6 chars; confirm field)
     - Password stored as salted `scrypt` hash; never logged; audit records only "password changed" without hash.
     - (LAN unlock UI arrives in Stage 6; the password is prepared here.)

### Dashboard
- Displays persisted setup summary and "Project ready for participants" state when required setup fields are complete.

## Data model (migration v2)

New tables (all `STRICT` unless noted):

```sql
CREATE TABLE project_revision (
  id INTEGER PRIMARY KEY CHECK (id = 1),
  revision INTEGER NOT NULL DEFAULT 0
) STRICT;

CREATE TABLE row_versions (
  table_name TEXT NOT NULL,
  row_key TEXT NOT NULL,
  version INTEGER NOT NULL DEFAULT 1 CHECK (version >= 1),
  updated_at TEXT NOT NULL,
  PRIMARY KEY (table_name, row_key)
) STRICT;

CREATE TABLE project_settings (
  id INTEGER PRIMARY KEY CHECK (id = 1),
  school_name TEXT NOT NULL DEFAULT '',
  competition_title TEXT NOT NULL DEFAULT 'Annual Sports Day',
  school_year TEXT NOT NULL DEFAULT '',
  heats_date TEXT,
  finals_date TEXT,
  updated_at TEXT NOT NULL
) STRICT;

CREATE TABLE scoring_defaults (
  id INTEGER PRIMARY KEY CHECK (id = 1),
  participation_score REAL NOT NULL DEFAULT 1,
  absent_penalty REAL NOT NULL DEFAULT -1,
  dq_score REAL NOT NULL DEFAULT 0,
  participation_bonus REAL NOT NULL DEFAULT 1,
  standard_score_heats REAL NOT NULL DEFAULT 0,
  record_bonus_heats REAL NOT NULL DEFAULT 0,
  record_even_heats REAL NOT NULL DEFAULT 0,
  standard_score_finals REAL NOT NULL DEFAULT 0,
  record_bonus_finals REAL NOT NULL DEFAULT 0,
  record_even_finals REAL NOT NULL DEFAULT 0,
  relay_multiplier REAL NOT NULL DEFAULT 2,
  updated_at TEXT NOT NULL
) STRICT;

CREATE TABLE ranking_scores (
  place INTEGER PRIMARY KEY CHECK (place >= 1),
  points REAL NOT NULL
) STRICT;

CREATE TABLE houses (
  id INTEGER PRIMARY KEY,
  code TEXT NOT NULL COLLATE NOCASE UNIQUE,
  name TEXT NOT NULL,
  colour TEXT,
  sort_order INTEGER NOT NULL DEFAULT 0,
  active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0,1)),
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
) STRICT;

CREATE TABLE lanes (
  position INTEGER PRIMARY KEY CHECK (position >= 1),
  priority INTEGER NOT NULL UNIQUE CHECK (priority >= 1),
  position_score REAL NOT NULL
) STRICT;

CREATE TABLE teams (
  id INTEGER PRIMARY KEY,
  code TEXT NOT NULL COLLATE NOCASE UNIQUE,
  name TEXT NOT NULL,
  participation_score REAL NOT NULL DEFAULT 0,
  class_score INTEGER NOT NULL DEFAULT 0 CHECK (class_score IN (0,1)),
  house_score INTEGER NOT NULL DEFAULT 0 CHECK (house_score IN (0,1)),
  allow_web_login INTEGER NOT NULL DEFAULT 0 CHECK (allow_web_login IN (0,1)),
  active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0,1)),
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
) STRICT;

CREATE TABLE auth_settings (
  id INTEGER PRIMARY KEY CHECK (id = 1),
  edit_password_hash TEXT,
  edit_password_salt TEXT,
  updated_at TEXT NOT NULL
) STRICT;

CREATE TABLE audit_requests (
  id INTEGER PRIMARY KEY,
  request_id TEXT NOT NULL UNIQUE,
  kind TEXT NOT NULL DEFAULT 'write',          -- write | rollback | import | system
  actor_type TEXT NOT NULL,                    -- host | client | web | system
  actor_label TEXT,
  session_id TEXT,
  action TEXT NOT NULL,
  base_revision INTEGER,
  result_revision INTEGER,
  summary TEXT,
  status TEXT NOT NULL DEFAULT 'applied',      -- applied | partially_rolled_back | rolled_back
  created_at TEXT NOT NULL
) STRICT;

CREATE TABLE audit_table_changes (
  id INTEGER PRIMARY KEY,
  request_id TEXT NOT NULL REFERENCES audit_requests(request_id),
  table_name TEXT NOT NULL,
  row_key TEXT NOT NULL,
  operation TEXT NOT NULL CHECK (operation IN ('insert','update','delete')),
  before_json TEXT,
  after_json TEXT,
  rolled_back_at TEXT,
  rollback_request_id TEXT,
  created_at TEXT NOT NULL
) STRICT;

CREATE INDEX idx_audit_changes_request ON audit_table_changes(request_id);
CREATE INDEX idx_audit_changes_table ON audit_table_changes(table_name);
```

Seed values on migration/create:
- `project_settings` row with defaults
- `scoring_defaults` row with defaults
- `ranking_scores` places 1–8 with points `9,7,6,5,4,3,2,1`
- `lanes` positions 1–8 with priority 1..8 and scores `9,7,6,5,4,3,2,1` (editable; auto-assignment uses ascending priority order)
- `project_revision` row with revision 0
- `row_versions` empty until first write
- `auth_settings` row with null password

## Service / IPC contracts

Main-process services:
- `ProjectSession`: holds open project DB path/connection; `getSession()`, `close()`, `getRevision()`
- `withWriteRequest(actor, action, payload, fn)`:
  1. begin transaction
  2. run domain service function with the transaction
  3. collect before/after row changes (using repository helpers that snapshot rows)
  4. update `row_versions` for every inserted/updated/deleted row (increment or set 1; delete removes/sets tombstone as defined in Stage 6)
  5. increment `project_revision`
  6. insert `audit_requests` + `audit_table_changes`
  7. commit
  8. on any error rollback and rethrow
- Repositories for settings, scoring, houses, lanes, teams, auth, audit.

IPC (preload API `window.sportday`):
- `setup:get()` → `{ settings, scoring, ranking, houses, lanes, teams, passwordConfigured, revision }`
- `setup:updateSchool(input)` → `WriteResult`
- `setup:updateScoring(input)` → `WriteResult`
- `houses:create(input)`, `houses:update(id, input)`, `houses:delete(id)`
- `lanes:saveAll(input)` (atomic table save) or add/update/delete endpoints
- `teams:create/update/delete`
- `auth:setEditPassword(password)` (host/local only)
- `project:getDashboard()`

All write results include `{ ok, revision, project?, error?, conflicts? }`.

## Validation rules

- School name/competition title: trimmed non-empty strings; max lengths (200/200).
- Dates: ISO `YYYY-MM-DD`; heats optional; finals required; if both present and finals < heats → blocked with a field error.
- Numeric scores: finite numbers; limits e.g. -1000..10000; empty invalid.
- Ranking places: contiguous starting at 1; at least 1 place; no gaps.
- Lanes: at least 1; positions contiguous; priority unique; score numeric.
- House code: 1–8 chars, trimmed uppercase? Preserve display but unique case-insensitive; name 1–60 chars.
- Team code unique case-insensitive; name required.
- Duplicate code conflicts return field-level errors, not raw SQLite errors.
- Password: min 6 chars, max 128; stored with random 16-byte salt + scrypt; timing-safe compare. Changing the password revokes remote editor tokens (Stage 6); host local session remains valid.

## Audit / rollback implications

- Every write creates audit request + table changes with before/after JSON; updates record full before and after row; inserts record after; deletes record before.
- Password hash is redacted in audit JSON (only `{ changed: true }`).
- Audit table contains no secrets.

## Test plan (write and lock before implementation)

### Unit / integration
1. Migration v1 (Stage 0 project) → v2 preserves metadata and seeds tables.
2. Fresh project creation creates latest schema, settings, defaults, ranking, lanes, revision 0.
3. Update school info persists and validates required fields/dates; invalid input rolls back all changes.
4. Update scoring persists all defaults and ranking atomically; ranking contiguity validation.
5. Houses CRUD: create/update/delete; duplicate code case-insensitive rejected; delete referenced later.
6. Lanes save atomic: contiguous positions, unique priority; invalid set rejected with no partial writes.
7. Teams CRUD and validation.
8. Edit password: stored hashed/salted (not plaintext), verify function works, change replaces hash; audit redacts secret.
9. Audit: every successful write adds one audit request and expected change rows; failed write adds none; revision increments only on success; `row_versions` entries created/incremented correctly.
10. Transaction rollback: failure mid-write leaves DB, revision and row_versions unchanged.
11. IPC/service contract smoke tests (service-level; Electron E2E later).

### Acceptance criteria
- `npm run check` passes all tests.
- Setup screens load/save persisted data; reopen project shows saved values.
- No write path bypasses audit logging.
- Both dark and light themes render setup screens cleanly (manual/visual check; automated later).
- Docs updated (`docs/user/`, `docs/developer/`).

## Risks / notes
- Legacy compatibility: scoring fields map to old CAPS defaults; exact formulas are defined/tested in Stage 4.
- `node:sqlite` transactions: use explicit `BEGIN`/`COMMIT`/`ROLLBACK` and avoid nested transactions (use savepoints only if needed).
