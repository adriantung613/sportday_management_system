# Rebuild Plan — Sportday + Swimming Gala Manager

## 1. What was inspected

### Existing repo (`sportday_management_system`)
Current Demo-1 is Python + Tkinter + FastAPI + SQLite:

- Host/client LAN architecture; SQLite is the single source of truth (`data/database.db`)
- Screens: Home, Create Server, Join Server, Main Menu, Project Info, Student Info
- Project info: project name, participation/absent/DQ scores, ranking places
- Student roster: `Student ID`, `Name`, `Form`, `Class`, `Gender`, `House`; grid editing, filtering, validation, undo/redo
- Not built yet: events, participants/entries, heats/finals, results, houses table, standings, reports, export, tests

### Old CAPS app (Canvas page → downloaded English v24A, 2018-10-02)
Downloaded:

- `sport_setup.exe` (~16.6 MB) → `SPORTSDAY.EXE`
- `swim_setup.exe` (~16.6 MB) → `SWIMGALA.EXE`

Both installers are MS CAB self-extractors containing 473 files and a Visual FoxPro 6 (32-bit) application. I extracted them with `cabextract`, mapped filenames from `setup.inf`/`setup.lst`, and ran both directly under a **self-contained Wine 12.0-rc2 (wow64) prefix inside the workspace**, displayed on an isolated `Xvfb :99` virtual display. No Windows VM is needed.

Artifacts are in `caps_inspect/`:

- `downloads/` — originals
- `extracted/sport/` and `extracted/swim/` — mapped files + DBFs
- `wine/`, `wineprefix/`, `aptroot/` (Xvfb), `venv/` — self-contained runtimes
- `screens/` — captured screenshots of the old app
- `launch_caps.py`, `xui.py` — launcher/login automation and X11 helper

> Note: `caps_inspect/` is about 1.7 GB. It is safe to delete after the investigation, or add it to `.gitignore`.

### Old CAPS features observed

Both Sportsday and Swimming Gala share the same shell and differ mainly in event defaults (track/field vs 25m/50m/100m/200m swim events, record standards, pool lane setup).

Main menu:

1. **Setup**
   - School info: school name, competition title, school year, heats/finals dates
   - Scoring defaults: standard time, record-breaking bonus, "record even" bonus, participation bonus, absence penalty, relay multiplier; separate heats/finals values
   - Lane settings (position, lane priority, position scores)
   - Houses (code/name)
   - Student list preparation/import
   - Official working teams & member list (scores, class/house scoring flags, web-login flag)
   - Event codes + score table: event code/name, grade, track/field, sex, lane assignment, class/house/self scoring flags, double-points, per-event CSV import/export, allow/disallow web entries
   - Record holders & standards per event (holder, house, year, record, standard)
   - Print default settings / modify reports / reset admin & general-user passwords
2. **Entries**
   - Print entry forms by class, level, house, or all
   - Handle entries per student: restricted entries (2 track / 1 field, 2 tracks), unrestricted entries, restriction check, add/delete/edit, entry statistics
3. **Heats & Finals processing**
   - Prepare heats/finals programme: event number, time, event code, final flag, per-event score-calculation toggles, extra bonus multiplier, auto heat count; add/delete/reorder events
   - Computer lane distribution, manual lane edit, print lane distribution/record sheets/master programme, participant call-no stats, competitor ID labels
   - Input heats results, semi-finals, championships report
   - Finals: import finalists from heats + auto assign lanes, manual lanes, print sheets/programme, input finals results, overall championship details, new records, absentee/penalty list, per-student results
4. **Records**
   - Manually edit/verify new records (`newrec.dbf`)
   - Update all new records to replace old records
   - Print previous year's records
5. **Export**
   - Export data to Excel files
6. **Data safety**
   - Backup and zip all data (server/standalone confirmation)
   - Restore all data from backup/zip
   - Exit
7. **Roles / web entry**
   - Admin vs general user login
   - Web-login/entry flags per student/team/event (legacy "online entry" feature)

Legacy data model is FoxPro DBFs: `STUDENT`, `SYSCODES`, `SYSHOUSE`, `SYSLANE`, `ENTRY`, `ENTRYBREAKDOWN`, `SCORETBL`, `MASTERPROGRAM*`, `LANE*`, `NEWREC`, `STUD_EVENT_RESULTS`, `RESULT_HOUSE_CHAM`, `CLASS_*`, `TEAMS`, `TEAMSTUDLIST`, etc. New app should make this relational, with clean foreign keys and migrations.

---

## 2. Recommended new stack

**Recommendation: Tauri 2 + React + TypeScript + Rust + SQLite**

- **Desktop shell:** Tauri 2 (Windows, macOS, Linux; small binaries, native file dialogs/print, secure IPC)
- **UI:** React 19 + TypeScript + Vite + Tailwind CSS + shadcn/ui (or Radix primitives); Zustand/TanStack Query for state
- **Local data:** SQLite via Rust (`sqlx` or `rusqlite`) with versioned migrations
- **Host/server mode:** embedded Rust `axum` HTTP + WebSocket server (localhost for single-user; LAN for multi-user host/client)
- **Reports/export:** Excel via `exceljs`/`rust_xlsxwriter` (import via `calamine`/`SheetJS`), PDF/print via HTML print templates (and/or a PDF crate), zip backup via Rust `zip`
- **Auth:** local password hashing (`argon2`), LAN session token/pairing code, roles: admin / operator / teacher / viewer
- **i18n:** English + Traditional Chinese (`i18next`), with date/number formatting
- **Testing:** Vitest + Playwright for UI; Rust unit/integration tests for DB and server
- **Packaging:** Tauri bundler/GitHub Actions → Windows MSI/NSIS, macOS `.dmg`, Linux AppImage/deb/rpm

Why not Electron? Electron is faster to prototype and has a huge ecosystem, but is heavier and uses Node for the backend. Tauri gives a smaller, faster native app and a clean Rust host/server boundary. If speed of initial delivery matters more than binary size, Electron + React + better-sqlite3 is a valid fallback.

### Architecture

```
Desktop UI (React) ──Tauri IPC──> Rust app core
                                   ├─ SQLite (single source of truth)
                                   ├─ migrations / backup / import-export
                                   ├─ scoring & competition engine
                                   ├─ reports (HTML→print/PDF, XLSX)
                                   └─ embedded Axum host (optional LAN mode)
                                           ▲
                       other desktop clients ──┘  HTTP/WebSocket + token
                       optional browser entry page (phase 5)
```

- **Offline-first:** single user opens a project file/folder and everything works locally. The desktop app always talks to the same embedded core, whether local or remote, so there is one write path.
- **Host/client LAN:** host starts a server; clients connect with IP/port or discovery + pairing code. Host owns SQLite; clients are thin UIs. WebSocket pushes live updates (results, leaderboard, entries). Optimistic UI with conflict-safe host validation.
- **Projects:** support multiple project files/libraries side-by-side, unlike the old single `data/database.db`. Each project is a directory or `.sportday` SQLite database plus attachments.
- **Safety:** WAL mode, transactions, automatic rotating backups, audit log, soft-delete/undo for important records.

### Proposed data model (core tables)

- `projects`, `schools`, `settings`, `users`, `roles`, `audit_log`
- `houses`, `classes`, `grades`, `lanes`
- `students` (id, name_en, name_zh, class, grade, sex, house, student_no, dob, hkid, id_no, web_allow, active)
- `teams`, `team_members`, `officials`
- `events` (code, name, grade, sex, track_field, scoring flags, relay_multiplier, allow_web_entry, lane_mode)
- `event_records` (event, holder, house, year, record, standard) + history table
- `entries` (event, student, status, seed/restricted group)
- `programme_items` (day, event, time, order, is_final, scoring overrides, heat count)
- `heats`, `lane_assignments`, `results` (position, time/distance/height, dq, absent, remarks, record flag)
- `scores` / `score_ledger` (per participant/event; recomputable, auditable)
- `championships` / standings views (house, class, grade, sex, overall)
- `reports` templates/settings

The scoring engine must mirror old rules: participation, absence penalty, DQ, position scores, standard-time bonus, record-breaking bonus, "record even" bonus, relay multiplier, class/house/self scoring flags, double-points option. Store inputs and computed points separately so edits/recalculation are deterministic.

---

## 3. Phased implementation plan

### Phase 0 — Product spec & design (1–2 days)
- Finalize feature checklist from old CAPS screens + screenshots
- Screen map and user flows (setup, entries, heats/finals, results, reports)
- Decide language/i18n defaults and visual design system
- Define DB schema + migration strategy
- Spike Tauri packaging on all 3 OSes and printing approach

### Phase 1 — Foundation + setup parity (3–5 days)
- Tauri + React + TypeScript scaffold, design system, routing, i18n
- SQLite schema/migrations, project open/create/save
- School info, dates, scoring defaults, houses, lanes, grades/classes
- Student roster: grid, validation, filtering, import CSV/XLSX, old CAPS migration (DBF/CSV)
- Teams/officials, users/passwords/roles
- Basic backup/restore zip and autosave

### Phase 2 — Events, records & entries (3–5 days)
- Event setup (track/field vs swimming defaults), scoring flags, records/standards, event CSV import/export
- Entry forms/print templates
- Entry management: per-student restricted/unrestricted entries, restriction checks, entry stats
- Import/export + validation

### Phase 3 — Competition engine: heats, finals, results (5–8 days)
- Programme builder: event order/time, heats count, scoring overrides
- Lane assignment (auto + manual), seed rules, finalist import from heats
- Result entry screens (heat/semi/final), keyboard-friendly, validation, timings
- Scoring engine + championship/standings views (house/class/grade/sex/overall)
- New-record verification and record history updates
- Absentee/penalty handling, DQ/remarks

### Phase 4 — Reports, exports, polish (3–5 days)
- Report templates: entry forms, lane sheets, master programme, record sheets, result sheets, championship reports, ID labels/call numbers
- Print/PDF preview and Excel export
- Dashboard, live leaderboard, search, undo/redo, dark mode
- Error handling, empty states, onboarding, docs

### Phase 5 — LAN multi-user & optional web entry (4–7 days)
- Embedded Axum server, host/client connect flow, pairing code/token
- Real-time sync (WebSocket), host-authoritative writes, reconnect handling
- Roles/permissions, audit log
- Optional browser-based entry portal respecting `allow_web_entry` flags
- Conflict/offline handling

### Phase 6 — QA, packaging & release (3–5 days)
- Automated tests: scoring engine, DB migrations, server API, critical UI flows
- Cross-platform packaging: Windows MSI/NSIS, macOS dmg, Linux AppImage/deb
- Code signing/notarization guidance (certificates external)
- Performance check with large rosters/events
- Migration test from old CAPS exports and current Demo-1 SQLite

**MVP scope suggestion:** Phases 0–4 first (single-machine + local project, full sportsday + swim gala functionality, import/export/print). Add Phase 5 LAN/web entry once the core is stable. Aim for parity with old CAPS workflows, not a pixel-for-pixel clone.

---

## 4. Token & cost estimate

### Already used for this investigation
From the local OpenCode session record at the time of writing:

- **Input: 94,922 tokens**
- **Output: 24,416 tokens**
- **Total: ~119,338 tokens**
- **Reported cost: ~$0.084**

(Will grow slightly as this final message/plan is written.)

### Estimated tokens to build the new app

Ranges assume an agentic coding workflow (reading/writing files, running builds/tests, iterating). Actual usage varies with scope and debugging.

| Phase | Estimated tokens |
|---|---:|
| 0 — Spec, UX, schema, spikes | 30k–60k |
| 1 — Foundation + setup parity + import/migration | 120k–240k |
| 2 — Events, records, entries | 120k–220k |
| 3 — Heats/finals, results, scoring, standings | 180k–340k |
| 4 — Reports, print/PDF, Excel, polish | 120k–240k |
| 5 — LAN multi-user, roles, web entry | 150k–300k |
| 6 — Tests, packaging, QA | 120k–260k |
| **Full estimated total** | **~840k–1.66M tokens** |
| **MVP (Phases 0–4)** | **~570k–1.10M tokens** |

Practical planning number: budget **~1.2M tokens** for full parity + modern features, or **~800k tokens** for a solid MVP covering Sportsday + Swimming Gala on one machine with print/export/backup and old-data import.

Optional additional cost if you later want signed installers/auto-update or a cloud sync service: budget extra 150k–300k tokens plus external certificate/hosting costs.

---

## 5. Open questions / decisions needed before coding

1. Confirm **Tauri + React + Rust** or prefer Electron/another stack?
2. Web entry portal: required in first release, or later phase?
3. Should new app import old CAPS `.dbf` directly, or is CSV/XLSX export from old app acceptable? (Direct DBF import is feasible and low effort.)
4. Exact print/report formats required by your school (existing paper forms may need sample templates).
5. Traditional Chinese + English both required? Any other languages?
6. Target minimum OS versions / installer signing certificates.
