---
description: Mandatory confirm-first, doc-first, locked-test-first, full-check-pass, local-commit workflow for all tasks in Sportday Management System.
---

# Mandatory Task Workflow

For every task that changes behaviour, code, schemas, or documentation, follow this sequence strictly in order. Do not skip or reorder steps.

## Stage 0 exception

Stage 0 (initial bootstrap) was implemented before the loop existed. From Stage 1 onward, every stage follows the workflow below. Stage 0 is still covered by the check command and smoke tests.

## 1. Confirm Before Making Any Changes

- Whenever a task requires implementation or file changes (code, schema, tests, or documentation), stop and prompt the user for confirmation before making any edits.
- Briefly summarize the intended task, scope of changes, and clarifying questions, then wait for explicit approval.
- Do not modify files, create tests, or start implementation until the user confirms.

## 2. Update Documentation First

- Before writing tests or implementation code, update the relevant documentation:
  - user-facing changes → `docs/user/`
  - developer/architecture/schema/workflow changes → `docs/developer/`
- Documentation is the source of truth for tests and implementation that follow.

## 3. Create/Update and Lock Test Cases

- Create or update tests and fixtures (`test/**/*.test.ts`) to cover the documented behaviour before implementing the change.
- Lock tests once written:
  - Do not modify, weaken, loosen, skip, or delete a test during implementation to make failing code pass.
  - If a locked test is wrong while the implementation matches the docs, keep the test locked, finish implementation, and raise the issue before committing.
  - Unlock and update tests only after explicit user approval, then re-run `npm run check`.

## 4. Finish the Implementation

- Implement changes to satisfy the documentation and locked tests.
- Do not prompt the user during implementation; finish the stage completely and defer questions until implementation ends, before committing.
- Follow architecture and style rules in `CONTRIBUTING.md` and `docs/developer/`.

## 5. Verify All Checks Pass

Run the full check command from the repository root:

```bash
npm run check
```

This must pass typecheck, lint, all tests, and the production build with zero failures. Never commit while checks are failing.

## 6. Commit Locally

- Commit to the current feature branch using the repository's local git setup.
- Use imperative subject lines (<= 72 characters), one logical change per commit.
- **Do not push** unless the user explicitly asks for a push.
- Review `git status` and `git diff`, ensure no secrets/local paths/artifacts are staged, and run the privacy check from `docs/github.md`.
- Never commit `node_modules/`, `out/`, `dist/`, `release/`, local project databases, or editor/OS files.

## Scope Boundaries

- Read-only requests (questions, explanations, reviews, planning) do not trigger edits, commits, or pushes.
- Documentation-only tasks still require Step 1 confirmation, documentation updates, `npm run check`, and a local commit.
