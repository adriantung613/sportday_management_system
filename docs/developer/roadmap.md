# Roadmap and Stages

## Stage status

| Stage | Name | Status |
|---|---|---|
| 0 | Bootstrap | Complete |
| 1 | Setup & persistence | Planned |
| 2 | Participants & import | Planned |
| 3 | Events, records & entries | Planned |
| 4 | Programme, heats/finals, results & scoring | Planned |
| 5 | Reports, exports, backup & polish | Planned |
| 6 | LAN host/client, auth & web portal | Planned |
| 7 | Admin rollback, hardening & packaging | Planned |

Detailed per-stage specifications (scope, UI flows, schemas, contracts, validation, audit/rollback impact, test plans, acceptance criteria) are in [`plans/`](plans/README.md).

## Stage details

### Stage 0 — Bootstrap (complete)
- Electron + React + TypeScript + `node:sqlite` scaffold
- Dark default + light theme toggle
- Project create/open with validation
- `npm run check` pipeline (typecheck, lint, tests, build)
- User/developer docs split; legacy archive and CAPS reference screenshots
- Local feature branch `feat/modern-rebuild`

### Stage 1 — Setup & persistence
- Project session layer, SQLite migrations, repositories
- School info, dates, scoring defaults, houses, lanes/points, teams/officials
- Edit password setting (host-managed, single shared password)
- Audit-log foundation for every write request

### Stage 2 — Participants & import
- Student roster grid with validation, search/filter
- Team/official member management
- CSV/XLSX import/export
- Previous-year CAPS import (houses/lanes/teams/students/settings; later stages add events, entries, programmes and results)

### Stage 3 — Events, records & entries
- Event catalogue with scoring flags and records/standards
- Entry forms and per-student entry management with restrictions
- Entry statistics

### Stage 4 — Programme, heats/finals, results & scoring
- Heats/finals programme builder
- Auto/manual lane assignment; finalist import from heats
- Result entry (position, time/distance, DQ, absent, remarks, record)
- Scoring engine and championships/standings

### Stage 5 — Reports, exports, backup & polish
- Print/PDF templates and report views
- Excel export
- Zip backup/restore
- English + Traditional Chinese
- UI polish, search, undo/redo

### Stage 6 — LAN host/client, auth & web portal
- Embedded host server, client connect flow
- Viewers read-only by default; edit password required for changes
- Browser clients behave as normal clients
- Transaction-wide conflict detection and rollback
- Real-time updates

### Stage 7 — Admin rollback, hardening & packaging
- Global change log UI
- Single-table rollback with conflict checks and logged force option
- Security hardening, full regression suite
- Windows, macOS, Linux packaging/installers
