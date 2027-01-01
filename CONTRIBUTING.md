# Contributing to Sportday Management System

A cross-platform desktop application for managing school Sports Day and Swimming Gala events. Built with **Electron + React + TypeScript + SQLite**.

Repository: <https://github.com/adriantung613/sportday_management_system>  
Default branch: `main`

---

## Contents

- [Development setup](#development-setup)
- [Project layout](#project-layout)
- [Coding guidelines](#coding-guidelines)
- [Tests and checks](#tests-and-checks)
- [Documentation](#documentation)
- [Commit workflow](#commit-workflow)

---

## Development setup

Requirements:

- Node.js 22 or newer
- npm 10 or newer

Install dependencies and start the desktop app:

```bash
npm install
npm run dev
```

Scripts:

```bash
npm run dev        # Electron app in development mode
npm run build      # Production build (main, preload, renderer)
npm run typecheck  # TypeScript checks for node and web configs
npm run lint       # ESLint
npm run test       # Vitest
npm run check      # typecheck + lint + test + build
```

## Project layout

```text
src/
  main/        Electron main process, IPC handlers, project database engine
  preload/     contextBridge API exposed to the renderer
  renderer/    React UI (src/renderer/src)
  shared/      Types and constants shared across processes
test/          Vitest test suites
docs/
  user/        User-facing documentation
  developer/   Architecture, workflow, data model, testing, legacy reference
archive/       Archived previous implementation (reference only)
```

- Main-process and database logic belongs in `src/main/`.
- Renderer UI belongs in `src/renderer/src/`.
- Shared contracts belong in `src/shared/`.
- Tests belong in `test/`.

## Coding guidelines

- Use TypeScript strict mode; avoid `any`.
- Use `import type` for type-only imports (`verbatimModuleSyntax` is enabled).
- Keep Electron security defaults: `contextIsolation: true`, `nodeIntegration: false`; expose only explicit APIs through the preload bridge.
- Use the built-in `node:sqlite` API for persistence; keep SQL in dedicated modules and use transactions for multi-step writes.
- Keep the UI accessible: semantic buttons/labels, keyboard focus styles, readable contrast in both dark and light themes.
- Default theme is dark; preserve light-theme support for every new component.
- Keep comments focused on contracts and non-obvious behaviour.
- Do not commit `node_modules/`, `out/`, `dist/`, `release/`, local `.sportday`/SQLite files, logs, or personal/editor config.

## Tests and checks

Run the full check suite before committing:

```bash
npm run check
```

Rules:

- Add or extend tests for new behaviour and bug fixes.
- Tests are written and locked before implementation within a stage (see `AGENTS.md`).
- Do not weaken existing tests to fit an implementation.
- Keep tests against public contracts and documented behaviour.
- Use temporary directories for database tests; never rely on local user data.

## Documentation

Documentation has two tracks:

- `docs/user/` — user guides, setup, workflows, troubleshooting.
- `docs/developer/` — architecture, data model, testing, workflows, legacy reference.

Update the relevant document whenever behaviour, schema, or workflow changes. `docs/README.md` is the index.

## Commit workflow

1. Work on the current feature branch (`feat/modern-rebuild` during the rebuild).
2. Make one logical change per commit.
3. Run `npm run check` and review `git status` / `git diff`.
4. Commit locally with an imperative subject line (<= 72 characters). **Do not push** unless explicitly requested.
5. Run the pre-commit privacy check in `docs/github.md`.

Do not commit generated output, absolute local paths, credentials, or personal data.
