# Stage 3 — Events, Records & Entries

## Goal

Define the event catalogue with scoring flags and record/standard history, and let staff manage student entries with restriction checks and entry statistics. Complete CAPS settings import for events/records and entries.

## Scope

### In scope
- Event catalogue CRUD (track/field + swimming defaults), flags per event
- Event record holders & standards (current + history)
- CSV import/export of event list (legacy CAPS-compatible format)
- Entry management per student: restricted/unrestricted slots, restriction rules, validation, entry statistics
- Previous-year CAPS import for SYSCODES, OLDRECORD/SAVEREC/newrec, ENTRY
- Migration v4 (events, records, entries, entry rule settings)

### Out of scope
- Programme/heats/result entry (Stage 4); basic entry form print template shell can be stubbed for Stage 5

## UI / User flows

### Events & Entries screen
Tabs or split layout:
1. **Event catalogue**
   - Toolbar: Add event, Delete event, Import events CSV, Export events CSV, switch Sportday/Swimming defaults, search/filter (grade, sex, track/field, active)
   - Grid columns: event code, name (EN/ZH), grade, sex, track/field, set lanes, class score, house score, self score, final double points, relay multiplier, allow web entry, active
   - Detail editor for selected event; validation inline.
   - Records panel for selected event: current record (holder, house, year, mark, standard) and history table; add/edit record history; mark current.
2. **Entries**
   - Filters: class level, class, student search
   - Student picker list showing name, class, house, sex, grade
   - Selected student panel: restricted entry slots (up to configured max; legacy 3 slots: max 2 field + max 1 track or 1 field + 2 track), unrestricted entries (legacy 6 slots)
   - Event selector per slot filtered by eligibility (sex/grade/type); duplicate event blocked
   - "Entry restriction check" toggle/action showing violations/warnings
   - Buttons: Add entry, Remove entry, Clear student's entries, Copy previous year's entries (from archive if imported)
   - Entry statistics panel: counts per event (participants, heats estimate), per class, per house; export entry list CSV
3. **Records** (could be within event detail; optionally separate admin section)
   - Verify new record candidates (records broken by results appear in Stage 4; Stage 3 supports manual candidate add)
   - Update current record from candidate
   - Print/export previous records (basic data view; print templates in Stage 5)

### Entry rules (configurable per project, default legacy)
- `maxRestrictedTotal = 3`
- `maxRestrictedTrack = 2`
- `maxRestrictedField = 2`
- `maxUnrestricted = 6`
- Events flagged active + allow entry can be selected; sex/grade eligibility enforced (Open grade `O` allowed for all grades; sex `X`/mixed allowed for all if used).
- `slot_kind`: the first 3 restricted slots save as `restricted` (governed by the caps above); the extra 6 unrestricted slots save as `unrestricted` (governed by `maxUnrestricted`). Import maps `ENTRY_1..3` to restricted and `ENTRY_4..8` to unrestricted (verified against sample before locking tests).
- Restriction check flags:
  - exceeding total/track/field caps (error in `block` mode, warning in `warn` mode)
  - duplicate event (error)
  - sex/grade mismatch (error)
  - event inactive/disallowed (error)
  - `entry_rules.restriction_mode` (`block` | `warn`, default `block`) controls whether hard caps block saving or only warn; warnings are always shown.

## Data model (migration v4)

```sql
CREATE TABLE events (
  id INTEGER PRIMARY KEY,
  code TEXT NOT NULL COLLATE NOCASE UNIQUE,
  name_en TEXT NOT NULL,
  name_zh TEXT,
  grade TEXT NOT NULL,                         -- A..F or O (open)
  sex TEXT NOT NULL CHECK (sex IN ('M','F','X')),
  track_field TEXT NOT NULL CHECK (track_field IN ('T','F')),
  set_lanes INTEGER NOT NULL DEFAULT 0 CHECK (set_lanes IN (0,1)),
  class_score INTEGER NOT NULL DEFAULT 1 CHECK (class_score IN (0,1)),
  house_score INTEGER NOT NULL DEFAULT 1 CHECK (house_score IN (0,1)),
  self_score INTEGER NOT NULL DEFAULT 1 CHECK (self_score IN (0,1)),
  final_double_points INTEGER NOT NULL DEFAULT 0 CHECK (final_double_points IN (0,1)),
  relay_multiplier REAL NOT NULL DEFAULT 0,
  allow_web_entry INTEGER NOT NULL DEFAULT 1 CHECK (allow_web_entry IN (0,1)),
  active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0,1)),
  sort_order INTEGER NOT NULL DEFAULT 0,
  legacy_code TEXT,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
) STRICT;

CREATE TABLE event_records (
  id INTEGER PRIMARY KEY,
  event_id INTEGER NOT NULL REFERENCES events(id) ON DELETE CASCADE,
  year_label TEXT,
  holder TEXT NOT NULL,
  house_code TEXT,
  mark TEXT NOT NULL,                           -- time/distance text as displayed
  standard TEXT,
  is_current INTEGER NOT NULL DEFAULT 0 CHECK (is_current IN (0,1)),
  source TEXT,                                  -- manual | import
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
) STRICT;
CREATE INDEX idx_event_records_event ON event_records(event_id);

CREATE TABLE entries (
  id INTEGER PRIMARY KEY,
  event_id INTEGER NOT NULL REFERENCES events(id) ON DELETE CASCADE,
  student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
  slot_kind TEXT NOT NULL CHECK (slot_kind IN ('restricted','unrestricted')),
  status TEXT NOT NULL DEFAULT 'entered' CHECK (status IN ('entered','withdrawn')),
  note TEXT,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  UNIQUE (event_id, student_id)
) STRICT;
CREATE INDEX idx_entries_student ON entries(student_id);
CREATE INDEX idx_entries_event ON entries(event_id);

CREATE TABLE entry_rules (
  id INTEGER PRIMARY KEY CHECK (id = 1),
  max_restricted_total INTEGER NOT NULL DEFAULT 3,
  max_restricted_track INTEGER NOT NULL DEFAULT 2,
  max_restricted_field INTEGER NOT NULL DEFAULT 2,
  max_unrestricted INTEGER NOT NULL DEFAULT 6,
  restriction_mode TEXT NOT NULL DEFAULT 'block' CHECK (restriction_mode IN ('block','warn')),
  updated_at TEXT NOT NULL
) STRICT;
```

Default event seed sets:
- New projects start with **no events**. The Events screen offers explicit "Load Sportday starter events" and "Load Swimming starter events" template actions with a preview/confirmation dialog; inserted events use the standard legacy codes/names with editable flags. Templates are stored as test fixtures.
- Import from CAPS `SYSCODES.DBF` maps all fields; `OLDRECORD.DBF`/`newrec.DBF` add record history.

## Service / IPC contracts
- `events:list`, `events:get(id)`, `events:create`, `events:update`, `events:delete`, `events:importCsv`, `events:exportCsv`, `events:applyTemplate(kind)`
- `records:list(eventId)`, `records:create`, `records:update`, `records:delete`, `records:setCurrent(id)`
- `entries:list(filters)`, `entries:getForStudent(studentId)`, `entries:saveForStudent(studentId, slots, options)`, `entries:deleteForStudent`, `entries:stats(filters)`, `entries:copyFromImport` etc.
- `entries:checkRestrictions(studentId, proposedEntries)` pure function exposed for UI preview.
- All writes use `withWriteRequest` with audit change rows.

## Import details (events/entries/records)
- `SYSCODES.DBF` columns: EVENT_CODE, EVENT_NAME, GRADE, TRACKFIELD, EVENT_SEX, SETLANE, CLASSSCORE, HOUSESCORE, SELFSCORE, FNLDBLPTS, HOLDER, HOUSE, R_YEAR, RECORD, STANDARD, RELAY_X, WEBALLOW.
  - Map TRACKFIELD T/F; EVENT_SEX M/F/X; booleans null→false; record holder/standard into `event_records` current row.
  - EVENT_NAME legacy may be English only; name_zh blank unless available.
- `OLDRECORD.DBF`: historical record rows; append as not-current history.
- `SAVEREC.DBF`/`newrec.DBF`: archived record achievements; import as history candidates warning if unmapped.
- `ENTRY.DBF`: CLASS/NO + ENTRY_1..8 → map to students by class+no or legacy_id; assign slot_kind by event track_field + restricted counting; validate rules and report over-limit warnings rather than blocking settings import (user resolves after).
- Entry restrictions on import: report summary; committed entries can exceed caps only if import user explicitly confirms; default keeps imported data with warnings. `slot_kind` mapping follows the resolved rule (`ENTRY_1..3` restricted, `ENTRY_4..8` unrestricted; verify against sample before locking).

## Validation rules
- Event code unique case-insensitive; required code/name/grade/sex/track_field.
- Relay multiplier >= 0; default 0 unless relay event.
- `is_current`: at most one current record per event (service sets others false atomically).
- Entry student/event eligibility; duplicate event blocked (DB unique).
- Restriction checks as above; saving entries validates whole student entry set atomically.

## Audit / rollback implications
- All event/record/entry writes and imports audit logged with before/after.
- Entry restriction failure writes no changes.

## Test plan (locked before implementation)
1. Migration v3 → v4.
2. Event CRUD + validation; unique code; booleans; template insert.
3. Record history: add/update/delete; setCurrent keeps exactly one current; legacy import mapping.
4. Event CSV import/export round-trip including flags.
5. Entry save per student atomic; duplicate/eligibility/restriction matrix (track/field/total, sex/grade, open grade, withdrawn, `block` vs `warn` mode, restricted vs unrestricted slot mapping).
6. Entry statistics counts per event/class/house.
7. CAPS import SYSCODES/OLDRECORD/ENTRY against small committed fixtures; counts/warnings; student mapping; audit.
8. Failed entry save / import rolls back all changes.
9. `entries:checkRestrictions` pure unit tests (table-driven).

## Acceptance criteria
- Events & entries fully manageable in UI; restriction checks work as documented.
- Legacy sample event/record/entry data can be imported with a clear preview/report.
- `npm run check` passes; docs updated.
