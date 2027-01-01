# Getting Started (Stage 0 preview)

## Launching the app

The app is not packaged into an installer yet. For the current preview, developers run it with:

```bash
npm install
npm run dev
```

Packaged Windows, macOS, and Linux installers will be added in a later stage.

## Creating a project

1. On the welcome screen, enter a **project name**.
2. Click **Create Project**.
3. Choose where to save the `.sportday` file.

A project is a single standalone SQLite database file. In this Stage 0 preview it currently stores only the project name, creation time, app marker, and schema version. Project settings, students, events, entries, results, and change history will be added in later stages.

## Opening a project

1. Click **Open Project**.
2. Select an existing `.sportday` project file.
3. The dashboard shows the project name, file path, schema version, and creation time.

Opening a file that is not a valid Sportday project shows an error and leaves the current screen unchanged.

## Colour themes

- The app starts in **dark mode** by default (matching the earlier Tkinter look).
- Click **Light mode** / **Dark mode** in the top-right corner to switch.
- The chosen theme is remembered on this computer.

## Current limitations

This preview only supports project creation/opening and the application shell. The following are planned for later stages:

- School setup, houses, lanes, scoring defaults, teams
- Student roster, CSV/XLSX import, previous-year CAPS import
- Events, records/standards, entries and entry restrictions
- Heats/finals programme, lane assignment, results and scoring
- Reports, printing, Excel export, backup/restore
- LAN host/client mode, web viewing/editing, passwords and conflicts
- Admin change log with single-table rollback
- English and Traditional Chinese language support
