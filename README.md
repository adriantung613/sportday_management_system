# Sportday Management System

A modern cross-platform desktop application for running school **Sports Day** and **Swimming Gala** events. It replaces the legacy Python/Tkinter demo with an Electron + React + TypeScript + SQLite stack.

> **Stage 0 preview:** this repository currently contains the application shell, a standalone project database (create/open), dark + light themes, documentation structure, and the `npm run check` pipeline. Feature work continues in staged milestones.

## Documentation

Two documentation tracks are maintained:

- **[User Guide](docs/user/README.md)** — for teachers, sports staff, and event operators.
- **[Developer Guide](docs/developer/README.md)** — architecture, workflows, data model, testing, and legacy reference.
- **[Documentation index](docs/README.md)**

## Quick start

Requirements:

- Node.js 22 or newer
- npm 10 or newer

```bash
npm install
npm run dev
```

Run all checks (typecheck, lint, tests, production build):

```bash
npm run check
```

## Current Stage 0 features

- Electron desktop shell with React + TypeScript
- Standalone project file (`.sportday`, SQLite)
- Create and open project files with validation
- Dark theme by default, light theme toggle
- Documentation split into user and developer guides
- Automated checks: TypeScript, ESLint, Vitest, production build

## Repository layout

```text
src/
  main/        Electron main process and project database engine
  preload/     Secure IPC bridge exposed to the renderer
  renderer/    React user interface
  shared/      Shared TypeScript contracts
test/          Automated tests
docs/
  user/        User-facing documentation
  developer/   Architecture, workflow, data model, legacy reference
archive/
  demo-1/      Previous Python/Tkinter demo (reference only)
```

## Legacy archive

The original Python/Tkinter implementation and investigation notes are kept in [`archive/demo-1/`](archive/demo-1/) for reference and migration work. Legacy CAPS reference screenshots are under [`docs/developer/reference/caps-screens/`](docs/developer/reference/caps-screens/).
