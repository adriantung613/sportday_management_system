# GitHub Workflow

Repository: <https://github.com/adriantung613/sportday_management_system>  
Default branch: `main`  
Current rebuild branch: `feat/modern-rebuild`

## Rules during this rebuild

- Work on `feat/modern-rebuild`.
- **Commit locally after each stage, but do not push** unless explicitly requested.
- One logical change per commit.
- Imperative commit subject line, 72 characters or less.
- Do not commit generated output (`node_modules/`, `out/`, `dist/`, `release/`), local `.sportday`/SQLite databases, credentials, absolute local paths, or personal/editor files.

## Commit identity

Set the local repository identity to the GitHub noreply address so personal email addresses are not committed:

```bash
git config user.email "127850151+adriantung613@users.noreply.github.com"
```

Never commit personal email addresses or credentials.

## Before committing

Run the full check suite:

```bash
npm run check
```

Review staged files and run the privacy check:

```bash
git status
git diff --cached
git grep -n -i -I -E 'c:\\+Users\\+[A-Za-z]|/mnt/c/Users/[A-Za-z]|/home/[A-Za-z]|@gmail\.com|ghp_|github_pat_' \
  -- . ':!archive' ':!docs/github.md'
```

No output from the grep means tracked source/docs files are clean.

## Later (when pushing is requested)

```bash
git status
git diff
git add -A
git commit -m "Imperative subject"
git push -u origin feat/modern-rebuild
```

Open a pull request against `main` when the rebuild is ready for review.
