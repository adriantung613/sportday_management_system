import { afterEach, describe, expect, it } from 'vitest'
import { existsSync, mkdtempSync, readdirSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { DatabaseSync } from 'node:sqlite'
import { APP_ID, SCHEMA_VERSION } from '../src/shared/project'
import {
  createProjectDatabase,
  openProjectDatabase,
  openProjectDatabaseConnection,
  ProjectDatabaseError,
} from '../src/main/project-db'

const tempDirs: string[] = []

function tempDir(): string {
  const dir = mkdtempSync(join(tmpdir(), 'sportday-test-'))
  tempDirs.push(dir)
  return dir
}

function tempFile(name: string): string {
  return join(tempDir(), name)
}

afterEach(() => {
  for (const dir of tempDirs.splice(0)) {
    rmSync(dir, { recursive: true, force: true })
  }
})

describe('project database', () => {
  it('creates a project file with metadata and schema version', () => {
    const file = tempFile('sportsday.sportday')
    const project = createProjectDatabase(file, 'My Sports Day')

    expect(existsSync(file)).toBe(true)
    expect(project.filePath).toBe(file)
    expect(project.projectName).toBe('My Sports Day')
    expect(project.appId).toBe(APP_ID)
    expect(project.schemaVersion).toBe(SCHEMA_VERSION)
    expect(Number.isNaN(Date.parse(project.createdAt))).toBe(false)

    const db = new DatabaseSync(file)
    try {
      const rows = db.prepare('SELECT key, value FROM app_metadata ORDER BY key').all() as Array<{
        key: string
        value: string
      }>
      const metadata = Object.fromEntries(rows.map((row) => [row.key, row.value]))
      expect(metadata.app_id).toBe(APP_ID)
      expect(metadata.project_name).toBe('My Sports Day')
      expect(db.prepare('PRAGMA user_version').get()).toEqual({ user_version: SCHEMA_VERSION })
    } finally {
      db.close()
    }
  })

  it('leaves only the project file after creation (no stale sidecars)', () => {
    const dir = tempDir()
    const file = join(dir, 'clean.sportday')
    createProjectDatabase(file, 'Clean')
    expect(readdirSync(dir)).toEqual(['clean.sportday'])
  })

  it('rejects blank project names and creates no file', () => {
    const file = tempFile('blank.sportday')
    expect(() => createProjectDatabase(file, '   ')).toThrowError(ProjectDatabaseError)
    try {
      createProjectDatabase(file, '   ')
    } catch (error) {
      expect((error as ProjectDatabaseError).code).toBe('invalid_project_name')
    }
    expect(existsSync(file)).toBe(false)
  })

  it('refuses to overwrite an existing project file by default', () => {
    const file = tempFile('existing.sportday')
    createProjectDatabase(file, 'First')
    try {
      createProjectDatabase(file, 'Second')
      throw new Error('expected failure')
    } catch (error) {
      expect(error).toBeInstanceOf(ProjectDatabaseError)
      expect((error as ProjectDatabaseError).code).toBe('file_already_exists')
    }
  })

  it('atomically replaces an existing project when overwrite is explicitly true', () => {
    const dir = tempDir()
    const file = join(dir, 'replace.sportday')
    createProjectDatabase(file, 'First')
    // Simulate stale sidecars from an older WAL connection.
    writeFileSync(`${file}-wal`, 'stale')
    writeFileSync(`${file}-shm`, 'stale')
    const replaced = createProjectDatabase(file, 'Second', { overwrite: true })
    expect(replaced.projectName).toBe('Second')
    expect(openProjectDatabase(file).projectName).toBe('Second')
    expect(readdirSync(dir)).toEqual(['replace.sportday'])
  })

  it('opens an existing project and returns its metadata', () => {
    const file = tempFile('reopen.sportday')
    const created = createProjectDatabase(file, 'Reopen Me')
    const opened = openProjectDatabase(file)
    expect(opened).toEqual(created)
  })

  it('enables foreign keys on opened connections', () => {
    const file = tempFile('fk.sportday')
    createProjectDatabase(file, 'FK test')
    const db = openProjectDatabaseConnection(file)
    try {
      expect(db.prepare('PRAGMA foreign_keys').get()).toEqual({ foreign_keys: 1 })
      db.exec('CREATE TABLE parent (id INTEGER PRIMARY KEY) STRICT;')
      db.exec(
        'CREATE TABLE child (id INTEGER PRIMARY KEY, parent_id INTEGER REFERENCES parent(id)) STRICT;',
      )
      expect(() => {
        db.prepare('INSERT INTO child (id, parent_id) VALUES (?, ?)').run(1, 999)
      }).toThrow()
    } finally {
      db.close()
    }
  })

  it('rejects missing files', () => {
    const file = tempFile('missing.sportday')
    try {
      openProjectDatabase(file)
      throw new Error('expected failure')
    } catch (error) {
      expect(error).toBeInstanceOf(ProjectDatabaseError)
      expect((error as ProjectDatabaseError).code).toBe('file_not_found')
    }
  })

  it('rejects files that are not SQLite databases', () => {
    const file = tempFile('not-a-database.sportday')
    writeFileSync(file, 'this is plain text, not sqlite')
    try {
      openProjectDatabase(file)
      throw new Error('expected failure')
    } catch (error) {
      expect(error).toBeInstanceOf(ProjectDatabaseError)
      expect((error as ProjectDatabaseError).code).toBe('invalid_file')
    }
  })

  it('rejects SQLite databases that do not belong to this app', () => {
    const file = tempFile('other.sportday')
    const db = new DatabaseSync(file)
    db.exec('CREATE TABLE something_else (id INTEGER PRIMARY KEY);')
    db.close()
    try {
      openProjectDatabase(file)
      throw new Error('expected failure')
    } catch (error) {
      expect(error).toBeInstanceOf(ProjectDatabaseError)
      expect((error as ProjectDatabaseError).code).toBe('invalid_file')
    }
  })

  it('rejects a project whose user_version disagrees with schema_migrations', () => {
    const file = tempFile('mismatch.sportday')
    createProjectDatabase(file, 'Mismatch')
    const db = new DatabaseSync(file)
    db.exec('PRAGMA user_version = 0;')
    db.close()
    try {
      openProjectDatabase(file)
      throw new Error('expected failure')
    } catch (error) {
      expect(error).toBeInstanceOf(ProjectDatabaseError)
      expect((error as ProjectDatabaseError).code).toBe('invalid_file')
    }
  })

  it('rejects projects with a newer unsupported schema version', () => {
    const file = tempFile('future.sportday')
    createProjectDatabase(file, 'Future')
    const db = new DatabaseSync(file)
    db.prepare('INSERT INTO schema_migrations (version, applied_at) VALUES (?, ?)').run(
      SCHEMA_VERSION + 1,
      new Date().toISOString(),
    )
    db.exec(`PRAGMA user_version = ${SCHEMA_VERSION + 1};`)
    db.close()
    try {
      openProjectDatabase(file)
      throw new Error('expected failure')
    } catch (error) {
      expect(error).toBeInstanceOf(ProjectDatabaseError)
      expect((error as ProjectDatabaseError).code).toBe('invalid_file')
    }
  })
})
