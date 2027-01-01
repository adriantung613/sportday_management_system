# Legacy CAPS Reference

The original CAPS v24A (Windows, Visual FoxPro) application was inspected and run in an isolated environment during investigation. Screenshots are preserved under [`reference/caps-screens/`](reference/caps-screens/).

## Feature inventory

- **Setup**: school info/dates, scoring defaults, lane settings/points, houses, student list, official working teams/members, event codes and score table flags, record holders and standards, report settings, admin/general passwords
- **Entries**: print entry forms by class/level/house/all; per-student restricted/unrestricted entries, restriction checks, entry statistics
- **Heats/Finals**: programme builder, auto/manual lane assignment, finalist import, record sheets, master programme, result input, championships reports, new records, absentee/penalty lists
- **Records**: verify new records, update records, print previous records
- **Export/backup**: Excel export, zip backup/restore
- **LAN/web**: shared data on server/standalone, allow web login/entry flags

## Legacy data files (sample archive `SPORT_20241211@1437.ZIP`)

The sample contains 75 DBFs under `CAPS/SPORTSDAY/`. Key tables for import:

| Legacy file | Contents | New app target |
|---|---|---|
| `SYSTEM.MEM` | School name/title/dates/settings | school/settings |
| `SYSCODES.DBF` | Events, grade/sex, track/field, scoring flags, holders/records/standards | events + records |
| `SYSHOUSE.DBF` | House code/name | houses |
| `SYSLANE.DBF` | Lane position/priority/position scores | lanes |
| `TEAMS.DBF`, `TEAMLIST.DBF`, `teamstudlist.DBF` | Working teams and members | teams/officials |
| `STUDENT.DBF` | Student roster (class, names, DOB, house, grade, sex, IDs, web allow) | students |
| `ENTRY.DBF` | Per-student event entries | entries |
| `PRGMHEAT.DBF`, `PRGMFNL.DBF`, `PRGMSEMI.DBF` | Programmes | programme items |
| `SCORETBL.DBF`, `STUD_EVENT_RESULTS.DBF` | Results/scores | results/scores |
| `OLDRECORD.DBF`, `SAVEREC.DBF`, `newrec.DBF` | Records | record history |

Import should validate known structures rather than relying on raw binary `.MEM` where avoidable. Import is split by stage:
- **Stage 2**: houses, lanes, teams/team members, students, parseable school settings (`SYSTEM.MEM` best-effort)
- **Stage 3**: events, records/standards, entries (`SYSCODES`, `ENTRY`, `OLDRECORD`/`newrec`)
- **Stage 4**: programmes, results, record history (`PRGM*`, `SCORETBL`/`STUD_EVENT_RESULTS`, `SAVEREC`)

The shared wizard accepts the CAPS folder/ZIP and previews only the tables supported by the current stage.

## Reference screenshots

- Sportsday: main menu, school info, event codes, default settings, reset password, official teams, print entry form, handle entries, heats menu, prepare heats programme, edit records, finals menu
- Swimming Gala: main menu, school info, event codes, finals menu
