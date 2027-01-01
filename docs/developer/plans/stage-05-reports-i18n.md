# Stage 5 — Reports, Exports, Backup, i18n & Polish

## Goal

Provide printable/exportable outputs, backup/restore, English + Traditional Chinese UI, and usability polish across the app.

## Scope

### In scope
- Report content settings (header/footer/logo stored in `report_settings`)
- Report/print system:
  - Entry forms by individual class, by level, by house, all classes, all houses
  - Lane distribution / event record sheets
  - Master programme (heats/finals)
  - Result sheets and championship/standings reports
  - New records, absentee/penalty list, per-student results
  - Competitor ID labels / call-number lists
- Report preview window + print + PDF export
- Excel (XLSX) export of students, entries, programme, results and standings
- ZIP backup and restore of `.sportday` project (with validation and safety backup)
- English + Traditional Chinese localisation across UI and reports
- General UX polish: search, keyboard navigation, undo/redo limits, empty/loading states, responsive layout, theme consistency
- Migration v6: persist report content customisation in a project-level `report_settings` table

### Out of scope
- LAN server (Stage 6), rollback UI/admin log (Stage 7), installers (Stage 7)

## UI / User flows

### Reports & Export screen
- Categories:
  - **Entry Forms**: filters (class/level/house/all), preview, print, PDF
  - **Programme & Lane Sheets**: day/event filters, heat/event record sheets, master programme
  - **Results & Championships**: event results, house/class/grade/sex/overall championship, new records, absentee list, per-student results
  - **Labels**: competitor ID labels/call numbers
- Report preview: HTML layout in new browser window or modal print view with print CSS A4 portrait/landscape; toolbar Print / Save PDF / Close.
- Excel export dialog: choose dataset(s), columns/options, save path; writes XLSX.
- Backup & Restore:
  - Backup: creates ZIP containing project `.sportday` (consistent SQLite backup via `VACUUM INTO` or copy after checkpoint), manifest JSON (app id, schema version, created_at, project name), optional file checksums. Save dialog.
  - Restore: choose ZIP → validate manifest/app id/schema → confirm replace current project (safety backup current first) → restore atomically (restore to temp, validate open, move into place). If schema older, run migrations after restore.
  - Local automatic backups: on migration and before restore, keep `.pre-*` backups.

### Settings / language
- Language selector in app shell: English / 繁體中文; persisted as an app-level user setting (userData/localStorage), not in the project DB. Reports use the current UI language.
- Number/date formatting localized.

### Migration v6 schema

```sql
CREATE TABLE report_settings (
  id INTEGER PRIMARY KEY CHECK (id = 1),
  header_text TEXT NOT NULL DEFAULT '',
  footer_text TEXT NOT NULL DEFAULT '',
  show_logo INTEGER NOT NULL DEFAULT 0 CHECK (show_logo IN (0,1)),
  logo_path TEXT,
  updated_at TEXT NOT NULL
) STRICT;
```

## Report data builders (pure functions)

Each report is built by a pure data function (testable) then rendered as HTML template:
- `buildEntryForms({ scope, id })`
- `buildLaneSheets({ day, eventId })`
- `buildMasterProgramme({ day })`
- `buildEventResults({ day, eventId })`
- `buildChampionshipReport({ scope })`
- `buildRecordReport({ scope })`
- `buildAbsenteeReport({ day })`
- `buildStudentResults({ studentId })`
- `buildIdLabels({ day })`
Outputs structured rows/sections; templates use them; XLSX/print share builders where possible.

## Backup/restore format

```text
sportday-backup-YYYYMMDD-HHMMSS.zip
  manifest.json      { formatVersion: 1, appId, projectName, schemaVersion, createdAt, appVersion }
  project.sportday   SQLite database (consistent snapshot)
```

- Restore validates ZIP path traversal, manifest, appId, opens project in temp and validates schema; runs migration if needed; only then replaces active project.
- If restore fails, current project untouched.
- Backup/restore actions audit-logged with kind `system` where applicable.

## i18n design

- `src/renderer/src/i18n/en.json` and `zh-Hant.json`; typed key helper; no missing keys in CI test (compare key sets).
- Main-process error codes mapped to localised messages in renderer; services return codes + fallback English.
- Report templates accept localised labels/date formatting.
- PDF/print fonts support Traditional Chinese (system fonts; embed/specify fallback stack).

## Dependencies
- `exceljs` (if not already added in Stage 2) for XLSX export/import.
- Zip read/write library (`yauzl` + `yazl` or `jszip`); choose pure-JS cross-platform.
- Electron `webContents.print()` / `printToPDF()` for printing/PDF.

## Test plan (locked before implementation)
1. Report builders produce expected rows for fixture project (entry forms, lane sheets, programme, results, championship, records, absentees, student results, labels).
2. HTML templates render without missing values; escaping tests for user input (XSS-safe).
3. XLSX export files open/validate via exceljs; sheets/headers/rows correct; Chinese text preserved.
4. Backup ZIP structure/manifest; restore round-trip into new location; invalid/tampered ZIP rejected; failed restore leaves current intact; safety backup created.
5. Localisation key parity test (en vs zh-Hant); all report labels translated; locale switch updates UI strings.
6. Migration v5 → v6 creates `report_settings`; report customisation persists.
7. Audit records for backup/restore/system actions.

## Acceptance criteria
- Required reports preview/print/PDF and export XLSX correctly in both languages.
- Backup/restore works safely; invalid backups rejected without data loss.
- UI fully localised in English + Traditional Chinese; theme consistent.
- `npm run check` passes; docs updated.
