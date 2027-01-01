# Architecture

## Stage 0 architecture (implemented)

```text
┌─────────────────────────────────────────────┐
│ Renderer (React + TypeScript)               │
│ src/renderer/                               │
│  App shell, project create/open UI, themes  │
└──────────────────┬──────────────────────────┘
                   │ window.sportday (preload API)
┌──────────────────▼──────────────────────────┐
│ Preload bridge (contextBridge)              │
│ src/preload/index.ts                        │
└──────────────────┬──────────────────────────┘
                   │ IPC (ipcRenderer.invoke)
┌──────────────────▼──────────────────────────┐
│ Main process (Electron + Node)              │
│ src/main/index.ts   window + dialogs        │
│ src/main/project-db.ts  SQLite engine       │
└──────────────────┬──────────────────────────┘
                   │ node:sqlite
             .sportday SQLite file
```

### Process boundaries

- **Renderer**: UI only. No Node integration; all privileged actions go through the preload API.
- **Preload**: exposes a narrow typed API (`ProjectApi`) with `contextBridge`.
- **Main**: owns file dialogs, SQLite access, validation, and future LAN server/audit logic.

Security defaults:

- `contextIsolation: true`
- `nodeIntegration: false`
- Content Security Policy in `src/renderer/index.html`

### Linux development sandbox

On Linux, Chromium refuses to start if `node_modules/electron/dist/chrome-sandbox` is not root-owned with mode 4755 (the default after `npm install`). `scripts/run-electron-vite.mjs` detects this and adds `--noSandbox` only for Linux development/preview runs. Packaged Linux builds will be configured properly in Stage 7.

### Shared contracts

`src/shared/project.ts` defines:

- `APP_ID` — marker stored in every project database
- `SCHEMA_VERSION` — current schema version (1 in Stage 0)
- `ProjectInfo` — metadata returned after create/open
- `ProjectActionResult` — `ok | canceled | error`
- `ProjectApi` — preload API shape

### SQLite engine

`src/main/project-db.ts` uses Node's built-in `node:sqlite` (`DatabaseSync`), which is present in Electron 45's bundled Node 24 and in the Node 22 test runtime.

- `createProjectDatabase(filePath, projectName)`
  - rejects blank names and existing paths
  - creates `schema_migrations` and `app_metadata` tables (STRICT)
  - writes `app_id`, `project_name`, `created_at`, schema version
  - enables WAL mode and foreign keys
- `openProjectDatabase(filePath)`
  - rejects missing files and non-Sportday databases
  - checks `app_id` and schema version

Error codes are exposed via `ProjectDatabaseError.code`:
`file_already_exists`, `file_not_found`, `invalid_file`, `invalid_project_name`, `database_error`.

### IPC endpoints (Stage 0)

| Channel | Direction | Purpose |
|---|---|---|
| `project:create` | renderer → main | Show save dialog, create database, return metadata |
| `project:open` | renderer → main | Show open dialog, validate and return metadata |

## Planned architecture (Stages 1–7)

- **Project session layer** in main process: open database connection, migrations, transactions, repositories.
- **Audit engine**: every write request records request metadata and per-table before/after change sets in the same transaction.
- **Scoring engine**: pure TypeScript module with deterministic rules and tests.
- **LAN host**: embedded HTTP + WebSocket server in the Electron main process; host-authoritative SQLite.
- **LAN client**: desktop and browser clients talk to the host; editors unlock with the single host-managed edit password; conflict rejects the whole request transactionally.
- **Rollback**: admin UI lists requests; rollback applies inverse changes for one table only, leaving other tables untouched, and logs the rollback itself.
- **Reports/export**: HTML print/PDF templates and XLSX export modules.
- **Packaging**: Windows, macOS, Linux installers in Stage 7.

Detailed contracts for later stages are updated before implementation as required by `AGENTS.md`.
