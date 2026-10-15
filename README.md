# Sportday Management System

A desktop application for running a school sports day, written in Python with a Tkinter interface
and a FastAPI server over a local network.

**This is the first demo version (Demo-1).** It covers the setup side of the system: creating and
sharing a project database, configuring the project, and managing the student roster. Recording the
results of the actual events is not built yet — see [Known limitations](#known-limitations).

> Demo-1 • Designed by Adrian

---

## Table of contents

1. [What the app does today](#what-the-app-does-today)
2. [Architecture](#architecture)
3. [Project structure](#project-structure)
4. [The six modules](#the-six-modules)
5. [Database](#database)
6. [The score model](#the-score-model)
7. [HTTP API](#http-api)
8. [Error codes](#error-codes)
9. [Running the demo](#running-the-demo)
10. [Known limitations](#known-limitations)
11. [Next steps](#next-steps)

---

## What the app does today

### Creating and sharing a project

- **Configure New Server** — pick a SQLite file to work on, or let the app create a new one at
  `data/database.db`. A chosen file is copied into `data/database.db`, so the app always works from
  one known location.
- **Join Active Connections** — enter the IP address and port of somebody who is already hosting, and
  share their database.
- Both paths validate what the user types: the port has to be a whole number between
  1024 and 49151, and the IP has to parse as a real address. Anything wrong is underlined in red as
  it is typed, and hovering explains why.
- A connection is only accepted if the other side confirms it runs the same app, so a stray service
  on the same port is rejected instead of silently answering.

### Project information

- **Project name** — shown as the window title, with undo (`Ctrl+Z`) and redo (`Ctrl+Y`).
- **Default event scores** — the three scores every project has: `Participation Score` (starts at 1),
  `Absent Score` (starts at -1) and `DQ Score` (starts at 0). Each is editable and validated live.
- **Ranking scores** — points awarded per finishing place, one row per place. A place is added with
  **Add Place** and removed with **Delete Last Place**; only the last one can be removed, so the
  places always run from the 1st to the last without a gap. A new place starts blank, a fresh
  database starts with no places at all, and every score is validated live.
- **Save Changes** writes the project name, the default scores and the ranking in one action. Nothing
  is written if any score is not a whole number, so a bad entry never leaves a half-saved state.
  Leaving the screen with unsaved changes asks whether to save first.

### Student roster

- An Excel-like grid of `Student ID`, `Name`, `Form`, `Class`, `Gender` and `House`.
- Filter by form and class; filtering only hides rows, so no unsaved edit is ever lost.
- Insert new rows, or enter delete mode and tick the rows to remove.
- Undo and redo inside the grid.
- Live validation while typing:

  | Field | Rule | Colour |
  |---|---|---|
  | Student ID | cannot be empty, cannot be a duplicate | red |
  | Name, Form, Class | cannot be empty | yellow |
  | Form | has to be a positive whole number | red |
  | Form, Class, House | warns when it is not one already in the roster | yellow |
  | Gender | has to be `M` or `F` | red |

- Saving sends the whole table. The server compares it with the database and applies the inserts,
  updates and deletes it finds, inside one transaction, so a failure changes nothing.

### Everything else

- A dark theme shared by every screen, and two reusable widgets (see
  [custom_widget.py](#custom_widgetpy--reusable-widgets)).
- Every database call reports success or a specific error code, which the screens turn into a
  readable message box instead of a crash.

---

## Architecture

```
   ┌──────────────────────────────────────────────────────────────┐
   │  The GUI (app.py)                                            │
   │                                                              │
   │    Tkinter screens  ──calls──>  ClientManager (client.py)    │
   └──────────────────────────────────┬───────────────────────────┘
                                      │  HTTP + JSON
                                      │  (1 second timeout)
   ┌──────────────────────────────────v───────────────────────────┐
   │  The host (host.py)                                          │
   │                                                              │
   │    FastAPI server  ──>  db_lock  ──>  database.py            │
   └──────────────────────────────────┬───────────────────────────┘
                                      │  sqlite3
                                      v
                            data/database.db
```

Three ideas make up the whole design:

1. **One database file is the single source of truth.** The project, the students and the scores all
   live in one SQLite file. Sharing that file is what sharing the project means.

2. **Nobody touches the database directly except the host.** Every change goes
   `screen → ClientManager → HTTP → FastAPI → database.py`. The host is not an exception: after it
   starts the server it connects to *itself* through the same `ClientManager`, so there is only one
   code path that writes data, and it is the same for everybody.

3. **The host owns the database, the clients own the UI.** The host process holds the open SQLite
   connection in `host.connection` and serves requests from a background thread. Requests are
   serialised with one `db_lock`, because the server answers them from a thread pool and SQLite
   connections are not safe to share across threads without it.

Consequences worth knowing:

- A client that is not the host cannot work offline: with no server reachable, every screen shows a
  connection error and returns to the main menu.
- `host.connection` is a module-level global, so one process serves exactly one project at a time.
- The GUI waits for each request to finish, so the interface freezes while one is in flight. The
  timeouts are deliberately short (1 second, 10 seconds for a student save), which bounds that freeze
  to about a second on a broken network instead of letting the app hang.

---

## Project structure

```
sportday_management_system/
├── app.py               the Tkinter application: root window, screens, validation
├── client.py            ClientManager: one method per HTTP endpoint
├── host.py              FastAPI app, endpoints, ServerManager, get_local_ip
├── database.py          SQLite helpers: connect, execute, fetch, commit, create, read
├── helper.py            shared colours, error codes, the EventScore model
├── custom_widget.py     reusable widgets: CustomEntryFrame, SheetFrame
├── requirements.txt     the libraries the demo needs
├── .gitignore           keeps the virtual environment and the local database out of git
└── data/
    └── database.db      created on first run; not committed
```

| File | Lines | Role |
|---|---|---|
| `app.py` | ~1875 | Presentation and input validation |
| `host.py` | ~618 | Server and data writing |
| `custom_widget.py` | ~789 | Reusable widgets |
| `database.py` | ~248 | SQLite access |
| `client.py` | ~246 | HTTP requests |
| `helper.py` | ~154 | Shared constants and models |

---

## The six modules

### `app.py` — the application and its screens

`MainApplication` is the root window. It creates every screen once, keeps them in a dictionary, and
`show_screen()` raises the one asked for and calls its `on_enter()`, which is where a screen loads
its data. `BaseScreen` is the shared parent of all screens.

| Screen | Purpose |
|---|---|
| `HomeScreen` | Choose to configure a new server or join an active connection |
| `CreateServerScreen` | Choose the database file, set the port, start hosting |
| `JoinServerScreen` | Enter a host's IP and port, connect as a client |
| `MainMenuScreen` | Project info, student info, or disconnect |
| `ProjectInfoScreen` | Project name, default event scores, ranking scores |
| `StudentInfoScreen` | The student grid with filtering and validation |

The screens are created once and reused, so state that must be fresh (loaded scores, undo history) is
reset in `on_enter()`. Each screen also sets the window size it needs, because the window is not
resizable.

Validation is spread through the thin `on_*_change` methods. They are wired to the entry variables
with `trace_add("write", ...)`, which is what makes validation happen on every keystroke rather than
when a field loses focus.

### `client.py` — the client

`ClientManager` holds the host's IP and port and has one method per endpoint. Every method follows
the same shape:

```python
json = {"project_name": project_name}
try:
    response = requests.put(f"http://{self.ip_address}:{self.port}/project_info_changes", json=json, timeout=1)
    if response.status_code != 200:
        return ErrorCode.serverConnectionError, f"Response Status Code:  {response.status_code}"
    json_dict: dict = response.json()
    if json_dict["error_code"] != 0:
        return json_dict["error_code"], json_dict["error_message"]
except Exception as e:
    return ErrorCode.serverConnectionError, repr(e)
return ErrorCode.success, ""
```

so a caller only ever deals with `(error_code, error_message, payload)`. A network failure and a
database failure are reported the same way, which is why the screens can show one error dialog for
both.

### `host.py` — the server

- `app` is the FastAPI application, and each endpoint is a plain function with a Pydantic request and
  response model. The response models always carry `error_code` and `error_message`, so the client
  never has to interpret an HTTP error itself.
- Every endpoint guards `connection is None` first (the host is not ready) and wraps its work in
  `with db_lock:`, then commits. On a failure it rolls back before returning, so a request either
  fully applies or changes nothing.
- Row-level helpers (`event_default_score_upsert`, `ranking_score_delete_all`,
  `student_info_sheet_insert/change/delete`) hold the SQL for a single row.
- `get_local_ip()` finds the machine's LAN address by opening a UDP socket towards `8.8.8.8` and
  reading back which local address the OS chose. No packet is sent, but a route has to exist.
- `ServerManager` runs uvicorn in a daemon thread, `start_server()` waits until it reports started
  (and surfaces a startup crash instead of hanging), and `stop_server()` asks it to exit and joins the
  thread.

### `database.py` — SQLite access

The lowest layer, and the only module that knows SQLite's API:

- `sql_execute`, `sql_fetching`, `sql_commit` — thin wrappers that turn exceptions into error codes.
  Values are always passed through `params` as bound `?` placeholders, never formatted into the SQL.
- `_connect_to_database` — opens the file and enables `PRAGMA foreign_keys = ON`.
- `create_database_file` — refuses to overwrite an existing file (`fileAlreadyExist`) and deletes the
  half-made file if any step fails, so a failed creation never leaves a broken database behind.
- `read_database_file` — opens an existing file and checks it really is this app's database by
  reading `app_metadata`, returning `invalidFile` if it is not.

### `helper.py` — shared pieces

- The `APP_*` colour constants used by every screen, including `APP_ERROR` for anything invalid.
- `ErrorCode` and `error_code_decode()`.
- **`EventScore`** — everything the scoring system knows: the `DEFAULT` scores every project starts
  with, `is_valid()` for what may be stored, `place_label()` for showing a place, and
  `ranking_field()` / `ranking_place()` for the field naming described
  [below](#the-score-model). Keeping this in one class means the client, the server and the database
  cannot disagree about how a score is named or what counts as a valid one.
- `question_mark_placeholders()` — builds `?,?,?` for a SQL `IN` clause of a given size, so a
  variable-length filter can still use bound parameters.

### `custom_widget.py` — reusable widgets

- **`CustomEntryFrame`** wraps a normal `tk.Entry` and adds two things: a drawn underline
  (straight or squiggly) in any colour, and a hover tooltip. This is the app's one way of saying
  "this field is wrong, and here is why", used by the server settings, the score fields and the
  student grid.
- **`SheetFrame`** is an Excel-like grid built on a canvas. It holds the data separately from the
  widgets that draw it, which is what allows rows to be hidden by a filter or marked as deleted
  without losing anything, and it provides undo/redo, insert, checkbox delete mode, per-cell
  underline and hover information, and a callback that the screen uses to validate each cell.

Both widgets report a row that is hidden or deleted by ignoring calls for it, so callers do not have
to check whether a cell is currently drawn.

---

## Database

Three tables, all `STRICT`, created by `create_database_file()`.

```sql
CREATE TABLE app_metadata (
    field TEXT PRIMARY KEY,     -- 'project_name', 'app'
    data  TEXT NOT NULL
) STRICT;

CREATE TABLE student (
    student_id TEXT PRIMARY KEY,
    name       TEXT,
    form       INTEGER,
    class      TEXT,
    gender     TEXT CHECK(gender IN ('M', 'F')),
    house      TEXT
) STRICT;

CREATE TABLE event_default_score (
    field TEXT PRIMARY KEY,     -- the name of the score
    score INTEGER NOT NULL      -- the value of that score
) STRICT;
```

- `app_metadata` holds the project name that is shown as the window title, and the `app` row whose
  value is `Sportday Management System`. That single row is how a database is recognised as belonging
  to this app, both when a host opens a file and when a client verifies who it connected to.
- `student.student_id` is the primary key, so it is also what the server compares rows by when saving
  the grid: an id that is new is inserted, an id that matches is updated, and a row that is no longer
  in the table is deleted.
- `form` is stored as an integer but typed as text, so the server turns anything that is not a number
  into `0`, and uppercases `class`, `gender` and `house` before writing them.
- `event_default_score` has a generic two-column shape on purpose: it holds both the fixed scores
  every project has and one row per ranking place, distinguished by the field name.

---

## The score model

`event_default_score` holds two kinds of row.

**The scores every project has** — a fixed set, seeded when the database is created:

| field | starting score |
|---|---|
| `Participation Score` | 1 |
| `Absent Score` | -1 |
| `DQ Score` | 0 |

If a database is missing one of them, the screen falls back to the starting value above, and saving
writes the row back.

**The ranking** — one row per place, where the place is part of the field name:

| field | score |
|---|---|
| `Ranking Score 1` | points for 1st place |
| `Ranking Score 2` | points for 2nd place |
| `Ranking Score 3` | points for 3rd place |
| … | … |

The field name is built and read back by `EventScore.ranking_field()` and
`EventScore.ranking_place()`, so the place of a row is never stored twice and the ranking can be
sorted by place rather than by text. Because the place lives in the name, saving the ranking always
rewrites the whole ranking: the places in the list are written, and any place the user removed is
simply not written, which is what deletes it.

---

## HTTP API

Nine endpoints, all JSON, all answered with an `error_code` (0 on success).

| Method | Path | Purpose |
|---|---|---|
| GET | `/verify_app_name` | Confirm the other side runs this app |
| GET | `/get_project_name` | Read the project name |
| PUT | `/project_info_changes` | Change the project name |
| GET | `/get_student_unique_form_class` | The distinct forms, classes and houses, used by the filters |
| GET | `/get_student_info` | The student table, optionally filtered by form and class |
| PUT | `/student_info_changes` | Save the grid: inserts, updates and deletes the differences |
| GET | `/get_event_default_score` | Every row of `event_default_score` |
| PUT | `/event_default_score_changes` | Store the given scores, inserting or updating each field |
| PUT | `/ranking_score_changes` | Store the ranking as a whole, removing the places left out |

Note that `/student_info_changes` sends the whole grid rather than a list of changes. The server owns
the comparison, so two clients cannot disagree about what changed.

---

## Error codes

Defined once in `ErrorCode` (`helper.py`) and shared by every layer, so a code means the same thing
whether it came from SQLite, from the server, or from the network.

| Code | Name | Meaning |
|---|---|---|
| 0 | `success` | |
| 1 | `fileAlreadyExist` | A database already exists at that path |
| 2 | `fileNotExist` | No database at that path |
| 3 | `databaseConnectError` | Could not open the database, or the host is not ready |
| 4 | `sqlExecuteError` | A statement failed |
| 5 | `sqlFetchingError` | Reading results failed |
| 6 | `sqlCommitError` | Committing failed |
| 7 | `invalidFile` | The file is not a Sportday Management System database |
| 8 | `ipAddressError` | The local IP address could not be found |
| 9 | `createHostError` | The server failed to start |
| 10 | `invalidClient` | The server runs a different app |
| 11 | `serverConnectionError` | The host could not be reached |
| 12 | `unknownError` | |

---

## Running the demo

**Requirements**

- Python 3.10 or newer (developed on 3.12.7). The code uses `str | None` and `dict[str, str]`
  annotations, which need 3.10.
- Tkinter, which ships with Python on Windows. On Linux install it separately (`sudo apt install
  python3-tk`).
- The libraries in `requirements.txt`:

  ```
  pip install -r requirements.txt
  ```

**Start the app**

```
python app.py
```

**Host a session**

1. **Configure New Server**.
2. Optionally choose an existing database file with *Choose a file from computer*. Otherwise a new,
   empty database is created at `data/database.db`.
3. Keep the port (8000) or enter another one between 1024 and 49151.
4. **Submit**. The server starts, the app connects to itself, and the main menu appears. Others on the
   same network can now join using the IP address shown on that screen.

**Join a session**

1. **Join Active Connections**.
2. Enter the host's IP address and port, then **Connect**.

**Then**

- *Configure Project Info* to set the project name, the default event scores and the ranking scores.
- *Configure Student Info* to build the roster.
- *Disconnect / Exit* on the main menu to close the connection and the server and return home.

When the same computer has to host and be tested alone, `127.0.0.1` can be used as the IP address on
the join screen.

---

## Known limitations

These are the deliberate edges of the first demo.

**Security**

- There are no user accounts. Anybody who can reach the port can read and change everything; the
  only check is that the other side is running this app.
- Traffic is plain HTTP with no encryption, so it should only be used on a trusted local network.

**Not built yet**

- **No events or results.** The database stores the *scores* an event awards, but there is no event
  list, no participant list and no results table, so nothing awards points yet. This is the largest
  remaining piece.
- No houses table: `house` is free text on the student row.
- No export or report of any kind.
- No user interface for looking at the raw database.

**Behaviour**

- One project per host process, and the database is always `data/database.db`. Switching projects
  means choosing another file on the create-server screen, which replaces that file.
- The whole student table is loaded into the grid at once; there is no paging, so a very large roster
  will be slow.
- A client that loses its connection cannot keep working and has to reconnect.
- Deleting a student row really deletes it. There is no recycle bin.
- Requests time out after 1 second (10 seconds when saving the student grid), so a slow network
  reports a connection error rather than waiting.

**Troubleshooting**

- Hosting needs a network route: the local IP is discovered by asking the operating system which
  address it would use to reach the internet. On a machine with no network at all, hosting reports a
  failure to find the local IP.
- If a client cannot connect, check that the host is on the same network, that the port matches, and
  that the firewall allows Python to accept connections.

**Quality**

- There is no automated test suite. The behaviour in this README was verified by hand against real
  databases and real server/client sessions.
- The project-name fields have undo/redo, but the score fields do not.

---

## Next steps

In the order they seem to matter for the next version:

1. **Events, participants and results** — an events table, entry lists per event, and a way to record
   a result that uses the scores configured here (participation, absent, DQ and the ranking places).
2. **Houses as real data** — a houses table with colours and totals, so a house leaderboard can be
   computed instead of typed.
3. **A results and standings screen** — per event, per house and per student.
4. **Accounts or a session key**, if the app is ever used on a network that is not trusted.
5. **Tests** for `database.py`, the endpoints and the score model, which are the parts where a
   regression would be silent.
6. **Configurable paths** — let the host keep several projects side by side instead of one
   `data/database.db`.
