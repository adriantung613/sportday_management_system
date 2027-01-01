# Development Workflow

## Mandatory stage loop

Stage 0 was a bootstrap exception (implement first to establish the app and check harness). From Stage 1 onward every stage follows:

1. **Confirm** the stage scope and any ambiguities with the user before editing.
2. **Docs first** — update `docs/user/` and `docs/developer/` to define the contract.
3. **Tests first and lock** — write/update tests and fixtures; lock them once written.
4. **Implement** until the documented behaviour and locked tests pass. Do not weaken tests.
5. **Full check** — run `npm run check` (typecheck, lint, all tests, production build). Must be green.
6. **Commit locally** with an imperative subject (<= 72 characters). **Do not push** unless asked.

See `AGENTS.md` for the authoritative rules.

## Stage status

- Stage 0 — complete (bootstrap)
- Stages 1–7 — planned; see [roadmap.md](roadmap.md) and detailed plans in [plans/](plans/README.md)

## Test locking

Once stage tests are written they are locked for the rest of the stage. If a locked test appears wrong during implementation, keep it locked, finish the implementation, and raise the proposed change before committing. Only change it after explicit approval, then re-run `npm run check`.
