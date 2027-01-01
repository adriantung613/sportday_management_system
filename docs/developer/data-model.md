# Data Model

## Current schema (Stage 0, version 1)

Each project is one SQLite file (`.sportday`). WAL mode and foreign keys are enabled.

```sql
CREATE TABLE schema_migrations (
  version INTEGER PRIMARY KEY,
  applied_at TEXT NOT NULL
) STRICT;

CREATE TABLE app_metadata (
  key TEXT PRIMARY KEY,
  value TEXT NOT NULL
) STRICT;
```

`app_metadata` keys:

| Key | Value |
|---|---|
| `app_id` | `sportday-management-system` — identifies valid project files |
| `project_name` | Display name of the project |
| `created_at` | ISO-8601 creation timestamp |

`PRAGMA user_version` also stores the schema version (currently `1`). Opening a file verifies `app_id`, that `user_version` matches the latest `schema_migrations` version, and that it is not newer than supported; anything else is rejected as `invalid_file`. Every opened connection enables `PRAGMA foreign_keys = ON`. Project creation uses a temporary file + atomic rename and cleans up sidecars on failure; existing files are only replaced when the user explicitly confirms overwrite.

Fixed migration numbering for later stages is defined in [plans/README.md](plans/README.md#fixed-migration-numbering).

## Planned schema areas (Stages 1+)

Detailed schema contracts are written before implementation in each stage. Core areas:

- **Setup**: school/competition info, dates, scoring defaults, houses, classes/grades, lanes, teams/officials, users/settings
- **Participants**: students (English/Chinese names, class, grade, sex, house, DOB, IDs, web allow), team membership
- **Events**: event codes, names, grades, sex, track/field, scoring flags, relay multiplier, records/standards history
- **Entries**: student entries, restricted/unrestricted groups, entry status
- **Programme**: day (heats/semi/finals), time, event order, scoring overrides, heat count
- **Competition**: heats, lane assignments, results (position, mark, DQ, absent, remarks, record flag)
- **Scoring**: computed score ledger per participant/event; championships/standings
- **Audit**: request log, per-table change sets with before/after row images, rollback log
- **LAN/auth**: host-managed edit password hash, sessions, conflict metadata

## Legacy import reference

Legacy CAPS DBF tables and screenshots are documented in [caps-legacy.md](caps-legacy.md).
