# Testing

## Commands

```bash
npm run test       # Vitest
npm run typecheck  # TypeScript node + web configs
npm run lint       # ESLint
npm run build      # Production build
npm run check      # all of the above in order
```

`npm run check` is the required gate before any commit and runs, in order: `typecheck` → `lint` → `test` → `build`.

## Layout

```text
test/
  project-db.test.ts   project database create/open/validation
  theme.test.ts        theme selection/toggle helpers
```

- Tests are TypeScript (`test/**/*.test.ts`) and run with Vitest in a Node environment.
- Database tests create temporary directories and must clean up after themselves.
- Tests for pure UI logic live in `test/` and import modules directly from `src/`.

## Rules

- Write tests before implementation in every stage (Stage 1+), then lock them.
- Do not change locked tests to make implementation pass; raise discrepancies before commit.
- Keep tests contract-focused, not tied to private implementation details.
- Add tests for new database paths, validation, scoring rules, conflict handling, audit/rollback, and migrations.
- Later stages will add Electron or browser-level end-to-end tests for critical UI flows.
