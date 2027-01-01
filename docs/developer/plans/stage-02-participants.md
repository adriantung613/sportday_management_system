# Stage 2 — Participants, Teams Members & Import

## Goal

Manage students and team members with an Excel-like roster, support CSV/XLSX import/export, and import previous-year CAPS Stage 2 data (houses, lanes, teams, students, parseable school settings).

## Scope

### In scope
- Student roster CRUD, filtering/search, validation, inline grid, undo/redo within session
- Team member assignment (link students to teams; preserve legacy flags)
- CSV/XLSX import/export for students (and teams)
- Previous-year CAPS import wizard:
  - Stage 2 import scope: houses, lanes, teams/team members, students, and parseable school settings (from `SYSTEM.MEM` best-effort)
  - Dry-run preview, validation report, transactional commit
  - Events/records/entries import belongs to Stage 3; programmes/results/record-history import belongs to Stage 4 (same import framework, extended per stage)
- Migration v3 (students + team members + legacy mapping)

### Out of scope
- Events/records/entries import (Stage 3) and programmes/results/record-history import (Stage 4)
- Events/entries UI editing (Stage 3)

## UI / User flows

### Participants screen
- Tabs: **Students** | **Team Members** | **Import / Export**
- Students grid columns: Student ID/No, Name (English), Name (Chinese), Class level, Class, Class no., Grade, Sex, House, DOB, HKID, Web allow, Active
- Toolbar: Add student, Delete selected (confirm), Import, Export, Undo, Redo, Search, filters (class level, class, house, grade, sex)
- Inline editing with live validation:
  - Class + class no. + name required; sex `M`/`F`; house must exist; grade optional; DOB date; web allow boolean
  - `student_no` is trimmed and unique case-insensitively (duplicate identifiers rejected with a field error; import update mode matches case-insensitively)
- Grid supports keyboard navigation and keeps unsaved state; Save commits one request (upsert/delete diff), with whole-request validation.
- Team Members tab: pick team, assign/unassign students, search/filter, flags (member active), export.

### Import / Export tab
- **Import students (CSV/XLSX)**: choose file → map columns → preview first rows + validation errors → import all-or-nothing.
- **Export students/teams**: choose CSV or XLSX; download/save path dialog.
- **Import previous year (CAPS)**: choose ZIP/folder → detect sportday/swimgala → preview available Stage 2 tables (houses, lanes, teams, students, settings) → choose empty-project import or merge with explicit conflict choices → summary report. Later stages add event/entry/programme/result previews to the same wizard.

## Data model (migration v3)

```sql
CREATE TABLE students (
  id INTEGER PRIMARY KEY,
  student_no TEXT NOT NULL COLLATE NOCASE, -- trimmed legacy IDNO / student identifier; unique per project
  name_en TEXT NOT NULL,
  name_zh TEXT,
  class_level TEXT NOT NULL,               -- e.g. S1
  class_name TEXT NOT NULL,                -- e.g. 1A
  class_no INTEGER NOT NULL CHECK (class_no >= 1),
  grade TEXT,                              -- A/B/C/D/... or null
  sex TEXT NOT NULL CHECK (sex IN ('M','F')),
  house_id INTEGER REFERENCES houses(id) ON DELETE RESTRICT,
  dob TEXT,
  hkid TEXT,
  web_allow INTEGER NOT NULL DEFAULT 1 CHECK (web_allow IN (0,1)),
  active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0,1)),
  legacy_id TEXT,                          -- e.g. CLASS+NO or legacy key
  legacy_source TEXT,                      -- 'caps-sportsday' | 'caps-swim'
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
) STRICT;

CREATE UNIQUE INDEX idx_students_student_no ON students(student_no);
CREATE INDEX idx_students_class ON students(class_level, class_name, class_no);
CREATE INDEX idx_students_house ON students(house_id);

CREATE TABLE team_members (
  team_id INTEGER NOT NULL REFERENCES teams(id) ON DELETE CASCADE,
  student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
  role TEXT,
  created_at TEXT NOT NULL,
  PRIMARY KEY (team_id, student_id)
) STRICT;

CREATE TABLE legacy_import_map (
  id INTEGER PRIMARY KEY,
  source_kind TEXT NOT NULL,      -- sportsday | swimgala
  source_table TEXT NOT NULL,
  legacy_key TEXT NOT NULL,
  target_table TEXT NOT NULL,
  target_id TEXT NOT NULL,
  imported_at TEXT NOT NULL,
  UNIQUE (source_kind, source_table, legacy_key, target_table)
) STRICT;

CREATE TABLE legacy_import_runs (
  id INTEGER PRIMARY KEY,
  source_name TEXT NOT NULL,
  mode TEXT NOT NULL,             -- settings | full
  summary_json TEXT NOT NULL,
  created_at TEXT NOT NULL
) STRICT;
```

Legacy tables to import automatically in Stage 2:
- `SYSHOUSE.DBF` → houses
- `SYSLANE.DBF` → lanes
- `TEAMS.DBF`, `TEAMLIST.DBF`, `teamstudlist.DBF` → teams + members
- `STUDENT.DBF` → students
- `SYSTEM.MEM` known scalar variables (school name/title, dates, scores) parsed best-effort with preview; values not parsed are reported as warnings and remain manually editable.

Later import stages:
- Stage 3: `SYSCODES.DBF` → events + records/standards; `ENTRY.DBF` → entries; `OLDRECORD.DBF`/`newrec.DBF` record history
- Stage 4: `PRGMHEAT.DBF`/`PRGMFNL.DBF`/`PRGMSEMI.DBF` → programme; `SCORETBL.DBF`/`STUD_EVENT_RESULTS.DBF` → results; `SAVEREC.DBF`/record candidates → record history

## Import formats

### Student CSV/XLSX columns
Accepted aliases (case/spacing-insensitive):
`student_no`/`id`/`idno`, `name_en`/`english_name`, `name_zh`/`chinese_name`, `class_level`/`form`, `class_name`/`class`, `class_no`/`no`, `grade`, `sex`/`gender` (`M`/`F`/`Male`/`Female`), `house`/`house_code`, `dob`, `hkid`, `web_allow` (`1/0/true/false/yes/no`).

- Import requires houses to exist (or map unknown codes explicitly).
- Column mapping UI lets user match headers; preview shows row-level errors; any invalid row blocks commit (all-or-nothing) or user can download error report.
- Duplicate student_no: error unless user chooses update-existing mode in import dialog.

### Legacy CAPS DBF parsing
- Pure TypeScript DBF reader (header/fields/records) with encoding detection (CP950/Big5 for Chinese + CP1252/UTF-8 fallback) using `iconv-lite`.
- Known table/column validation; tables supported by later stages are reported as skipped/available-later; missing required Stage 2 tables produce errors.
- ZIP: detect root folder; reject path traversal; size limits.
- Import runs in a transaction; inserts audit request `kind = 'import'`, records summary and legacy map entries.
- Importing into a non-empty project: explicit mode `merge` (skip/update existing by code/student_no, report conflicts) or blocked until user chooses; default requires empty setup for settings to avoid surprises.

## Validation rules
- `student_no`: required, max 40 chars, trimmed, case-insensitively unique (`COLLATE NOCASE`).
- `name_en`: required; `name_zh` optional.
- `class_level`, `class_name`: required; `class_no` positive integer.
- `sex`: `M` or `F`; `house_id` must reference active house.
- `dob`: ISO date optional; date parsing in import supports common formats (report errors clearly).
- Team code/name from legacy mapped to Stage 1 teams table; duplicate codes skipped/updated per chosen mode.

## Audit / rollback implications
- Student/team member writes and imports use `withWriteRequest`; audit includes before/after rows.
- Import audit request includes summary of counts and source mode but not raw file contents.
- Legacy map writes included in same request.

## Test plan (locked before implementation)
1. Migration v2 → v3 on sample project preserves existing data.
2. Student CRUD (service/repository): create/update/delete, validation errors, house FK restrictions.
3. Student uniqueness + case handling; duplicate import behavior.
4. Grid diff save semantics: insert/update/delete in one transaction; failure rolls back all.
5. Team member assignment/unassignment; cascade rules.
6. CSV/XLSX import: aliases, validation errors, update-existing mode, all-or-nothing transaction.
7. Export CSV/XLSX round-trips expected columns and Unicode (English + Traditional Chinese).
8. Legacy DBF reader: parse sample `SYSHOUSE`, `SYSLANE`, `TEAMS`, `STUDENT` fixtures (small committed fixtures, not user zip) with Big5 names.
9. CAPS Stage 2 import (houses/lanes/teams/students) into a fresh project; counts and mappings correct; audit recorded; event/entry/result tables not touched until Stage 3/4 importers exist.
10. Import merge mode skips/updates by key and reports conflicts; invalid ZIP/path traversal rejected.
11. Failed import leaves project unchanged (transaction rollback).

## Acceptance criteria
- Roster usable with real school-size data (700+ students) without freezes; filtered views.
- CSV/XLSX import/export works with English + Chinese names.
- Previous-year CAPS import preview and commit works on the provided sample archive for Stage 2 tables.
- `npm run check` passes; docs updated for user and developer.
