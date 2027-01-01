# Stage 4 — Programme, Heats/Finals, Results & Scoring

## Goal

Run the competition: build heats/finals programmes, assign lanes, enter results, compute scores deterministically, manage records and display championships/standings.

## Scope

### In scope
- Programme builder for heats / semi-finals / finals days (times, event order, scoring toggles per programme item, heat counts)
- Auto lane assignment + manual edits; finalist import from heats/semi-finals
- Result entry (heat/semi/final), DQ/absent/remarks/mark/record flag
- Scoring engine matching legacy rules and total/championship standings
- Records: detect new record candidates, verify/update current records, history
- Standings: house, class, grade, sex, overall; per-event and per-student result views
- Migration v5 (programme, heats, lanes, results, scores)

### Out of scope
- Print templates/PDF/Excel export (Stage 5) — data views only
- LAN multi-user (Stage 6)

## UI / User flows

### Programme
- Tabs: **Heats Day** | **Semi-finals** (optional) | **Finals Day**
- Table columns: event num, time, event code/name, is final, total heats (auto/manual), per-item toggles (participation bonus, standard bonus, record bonus), bonus multiplier, participant count; add/remove/reorder items; edit time/event.
- "Auto calculate heats" helper based on lane count / max per heat; editable.
- Single-day mode: `phase` (`heats`/`semifinal`/`finals`) is independent of calendar date, so both phases may share the same date. An event can have a heats programme item and a finals programme item on the same day; both are handled normally. Finals bonus rules depend on the item's phase/`is_final`, never on date comparison.

### Lane assignment
- Per event/heat view: auto assign lanes using lane priority and seeding rules (seed order by entry order/student no; option random/ranked); manual move/swap lanes; clear; validate duplicate lanes/lane range.
- Finalist import: from heat results choose top N per heat and/or top N overall (configurable count); assign to final lanes automatically or manually.
- Record sheets/master programme are data previews (printing in Stage 5).

### Results entry
- Choose day/event/heat; grid of participants with lane, student, class, house, seed.
- Inputs: mark/time, position/place, DQ checkbox, absent checkbox, remarks, record candidate flag (auto-suggest if mark beats current record using mark parser).
- Keyboard-friendly navigation; validation: place positive integer, mark required for non-absent/DQ; no duplicate places unless tie policy (configurable; default allow ties with same place) — define tie handling.
- New record candidates list: verify → update current record (with history snapshot) in same/separate request; or reject.
- Result entry saves whole heat/event in one audit write request; recomputes event scores atomically.

### Standings / results
- Tabs: House standings, Class standings, Grade/Sex standings, Overall championship, Event results, Per-student results.
- Columns: rank, house/class/student, totals, breakdown by grade/event; sort rules; export/print in Stage 5.

## Scoring engine specification

Parameters from Stage 1 `scoring_defaults`, `ranking_scores`, per-event flags, and per-programme-item overrides.

For each result row:

Parameters:
- `currentRecord = event_records WHERE event_id = ? AND is_current = 1` (its `mark` and `standard`; if no current record row exists, standard/record bonuses cannot trigger).
- Finals bonus set chosen by the programme item's phase/`is_final` (`phase === 'finals' || is_final === 1`), never by calendar date.
- `bonusMultiplier = programme.bonus_multiplier` (default 1).

1. **Absent** → `score = absent_penalty` (default -1); no participation/position bonuses.
2. **DQ** → `score = dq_score` (default 0); no position bonus; record/standard bonuses not awarded.
3. **Participated and ranked**:
   - `base = ranking_scores[place]` if place within table; otherwise `base = participation_score` (verified against sample before locking tests).
   - `participation_bonus = programme.participation_bonus_enabled ? scoring_defaults.participation_bonus : 0`
   - `standard_bonus = programme.standard_bonus_enabled && currentRecord?.standard && meetsStandard(mark, currentRecord.standard) ? (finalsSet ? standard_score_finals : standard_score_heats) : 0`
   - `record_bonus = programme.record_bonus_enabled && currentRecord && breaksRecord(mark, currentRecord.mark) ? (finalsSet ? record_bonus_finals : record_bonus_heats) : 0`
   - `record_even_bonus = programme.record_bonus_enabled && currentRecord && equalsRecord(mark, currentRecord.mark) ? (finalsSet ? record_even_finals : record_even_heats) : 0`
     - Rules: a mark strictly better than the current record receives `record_bonus` only (not record-even); a mark exactly equal to the current record receives `record_even_bonus` only. Verify against `SCORETBL.DBF` sample before locking tests.
   - `bonusTotal = (participation_bonus + standard_bonus + record_bonus + record_even_bonus) * bonusMultiplier`
   - `relay_multiplier = event.relay_multiplier > 0 ? event.relay_multiplier : 1`
   - `final_multiplier = (programme.is_final === 1 && event.final_double_points) ? 2 : 1`
   - `total = (base + bonusTotal) * relay_multiplier * final_multiplier`
   - Store each component in `results` (`base_score`, `participation_bonus`, `standard_bonus`, `record_bonus`, `record_even_bonus`, `bonus_multiplier`, `total_score`) for audit/explanation.
4. **Allocation**:
   - if `event.class_score`: add total to student's class standings
   - if `event.house_score`: add total to student's house standings
   - if `event.self_score`: add total to individual standings
   - Flags stored per result; recomputation deterministic from inputs.

Mark parsing/comparison:
- Support time formats `mm:ss.ss`, `ss.ss`, `h:mm:ss.ss`, distance `m`/`cm`, height; parse to canonical numeric with direction (lower is better for track/time, higher is better for field/distance/height). Store `mark_value REAL` + `mark_text TEXT`; parser tested.
- Legacy record strings like `0'18.11''` normalized for comparison; display original text.

Tie/place handling: competition ranking allows tied places (e.g. `1,1,3`); duplicate places produce a warning, not a validation error. Verify legacy behavior against sample before locking Stage 4 tests; if sample differs, update this doc before locking.

## Data model (migration v5)

```sql
CREATE TABLE programme_items (
  id INTEGER PRIMARY KEY,
  phase TEXT NOT NULL CHECK (phase IN ('heats','semifinal','finals')),
  event_id INTEGER NOT NULL REFERENCES events(id) ON DELETE CASCADE,
  event_num INTEGER NOT NULL,
  start_time TEXT,
  sort_order INTEGER NOT NULL,
  is_final INTEGER NOT NULL DEFAULT 0 CHECK (is_final IN (0,1)),
  participation_bonus_enabled INTEGER NOT NULL DEFAULT 1 CHECK (participation_bonus_enabled IN (0,1)),
  standard_bonus_enabled INTEGER NOT NULL DEFAULT 0 CHECK (standard_bonus_enabled IN (0,1)),
  record_bonus_enabled INTEGER NOT NULL DEFAULT 0 CHECK (record_bonus_enabled IN (0,1)),
  bonus_multiplier REAL NOT NULL DEFAULT 1,
  heat_count INTEGER NOT NULL DEFAULT 1 CHECK (heat_count >= 1),
  UNIQUE (phase, event_id)
) STRICT;

CREATE TABLE heats (
  id INTEGER PRIMARY KEY,
  programme_item_id INTEGER NOT NULL REFERENCES programme_items(id) ON DELETE CASCADE,
  heat_number INTEGER NOT NULL CHECK (heat_number >= 1),
  UNIQUE (programme_item_id, heat_number)
) STRICT;

CREATE TABLE lane_assignments (
  id INTEGER PRIMARY KEY,
  heat_id INTEGER NOT NULL REFERENCES heats(id) ON DELETE CASCADE,
  student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
  lane_number INTEGER,
  seed INTEGER,
  UNIQUE (heat_id, student_id)
) STRICT;

CREATE TABLE results (
  id INTEGER PRIMARY KEY,
  programme_item_id INTEGER NOT NULL REFERENCES programme_items(id) ON DELETE CASCADE,
  heat_id INTEGER REFERENCES heats(id) ON DELETE SET NULL,
  student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
  status TEXT NOT NULL DEFAULT 'participated' CHECK (status IN ('participated','absent','dq')),
  mark_text TEXT,
  mark_value REAL,
  place INTEGER,
  remarks TEXT,
  is_record INTEGER NOT NULL DEFAULT 0 CHECK (is_record IN (0,1)),
  base_score REAL NOT NULL DEFAULT 0,
  participation_bonus REAL NOT NULL DEFAULT 0,
  standard_bonus REAL NOT NULL DEFAULT 0,
  record_bonus REAL NOT NULL DEFAULT 0,
  record_even_bonus REAL NOT NULL DEFAULT 0,
  bonus_multiplier REAL NOT NULL DEFAULT 1,
  total_score REAL NOT NULL DEFAULT 0,
  class_score INTEGER NOT NULL DEFAULT 0 CHECK (class_score IN (0,1)),
  house_score INTEGER NOT NULL DEFAULT 0 CHECK (house_score IN (0,1)),
  self_score INTEGER NOT NULL DEFAULT 0 CHECK (self_score IN (0,1)),
  updated_at TEXT NOT NULL,
  UNIQUE (programme_item_id, student_id)
) STRICT;
```

Standings are computed on demand from results/rules (SQL/JS aggregation); no `standings_cache` table is created. If caching is added later, it will be a separate documented optimisation with non-null keys/partial indexes and tests.

## Service / IPC contracts
- `programme:get(phase)`, `programme:save(phase, items)` (atomic replace/update), `programme:autoHeats(eventId, rules)`
- `lanes:get(heatId)`, `lanes:autoAssign(heatId, options)`, `lanes:save(heatId, assignments)`, `lanes:importFinalists(heatsEventId, options)`
- `results:get(programmeItemId, heatId?)`, `results:save(programmeItemId, heatId, rows)` (bulk atomic, recompute scores using phase/is_final bonus sets and bonus multiplier)
- `records:detectCandidates(eventId)`, `records:promote(candidateResultId)`
- `standings:get(scope, filters)`
- All writes use `withWriteRequest`; scoring recompute emitted as part of same request changes.

## Validation rules
- Programme event unique per `(phase, event_id)`; event_num/sort_order consistent; time `HH:MM` optional. Same event may have separate heats and finals items on the same calendar date.
- Lane number within lane table range; no duplicate lane in same heat; student participates once per event/day heat.
- Results place positive; absent/DQ semantics: absent/DQ optional mark cleared/excluded; place forbidden with absent/DQ.
- Record candidate: mark better than current record; promotion updates `event_records` current flag and history atomically.
- Scores recomputed deterministically; manual score override not allowed in v1 (must adjust rules/results).

## Audit / rollback implications
- Programme/lane/result/record writes audit with before/after including computed score components.
- Rollback of results in Stage 7 recomputes/restores stored score rows as recorded; standings computed from results stay consistent.

## Test plan (locked before implementation)
1. Migration v4 → v5.
2. Scoring engine table-driven unit tests: absent, DQ, participation, places, standard bonus (using current `event_records.standard`), record bonus, record-even bonus, bonus multiplier, relay multiplier, final double points, class/house/self flags, decimal rounding.
3. Legacy parity fixtures: compare scoring calculations against selected rows from `SCORETBL.DBF` sample (verified expectations documented).
4. Mark parser/comparison tests (time/distance/height + legacy quote format).
5. Programme CRUD/order/time/toggles; unique event per phase; auto heat count; single-day heats + finals on same date use correct bonus sets; ties allowed/warned.
6. Lane auto-assignment respects priorities; manual save validates uniqueness/range; finalist import rules.
7. Result bulk save atomic; validation errors roll back; recomputation matches engine.
8. Standings aggregation tests by house/class/grade/sex/overall; tie/order.
9. Record promotion updates current + history + audit.
10. Failed result save leaves prior scores/results intact.

## Acceptance criteria
- A full meet can be configured, heated/finalised, results entered, scores/standings computed and records updated.
- Legacy score sample parity verified.
- `npm run check` passes; docs updated.
