# Developer Guide

Developer documentation for the Sportday Management System rebuild.

User-facing documentation lives in [`../user/`](../user/README.md).

## Documents

| Document | Purpose |
|---|---|
| [architecture.md](architecture.md) | Electron process model, IPC contract, SQLite engine, planned LAN/audit architecture |
| [workflow.md](workflow.md) | Stage loop: confirm-first, docs-first, locked tests, checks, local commits |
| [roadmap.md](roadmap.md) | Stage 0–7 status summary |
| [plans/README.md](plans/README.md) | Detailed cross-cutting plan and per-stage Stage 1–7 specifications |
| [data-model.md](data-model.md) | Current database schema and planned tables |
| [testing.md](testing.md) | Test structure, commands and locked-test rules |
| [lan-auth-audit.md](lan-auth-audit.md) | Planned roles, edit password, conflict rollback, audit and single-table rollback |
| [caps-legacy.md](caps-legacy.md) | Legacy CAPS feature inventory and data import notes |
| [reference/caps-screens/](reference/caps-screens/) | Screenshots captured from the legacy CAPS v24A application |
| [../github.md](../github.md) | Git/branch/commit and privacy check reference |

## Tech stack

- Electron 45
- React 19 + TypeScript 6
- Vite 8 via electron-vite 6
- SQLite via Node's built-in `node:sqlite` (available in Electron's bundled Node 24)
- Vitest 5
- ESLint 10

## Quick commands

```bash
npm install
npm run dev
npm run check
```
