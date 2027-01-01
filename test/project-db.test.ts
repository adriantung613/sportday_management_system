import { afterEach, describe, expect, it } from 'vitest'
import { existsSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { DatabaseSync } from 'node:sqlite'
import { APP_ID, SCHEMA_VERSION } from '../src/shared/project'
import {
  createProjectDatabase,
  openProjectDatabase,
  ProjectDatabaseError,
} from '../src/main/project-db'

const tempDirs: string[] = []

function tempFile(name: string): string {
  const dir = mkdtempSync(join(tmpdir(), 'sportday-test-'))
  tempDirs.push(dir)
  return join(dir, name)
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

  it('rejects blank project names', () => {
    const file = tempFile('blank.sportday')
    expect(() => createProjectDatabase(file, '   ')).toThrowError(ProjectDatabaseError)
    try {
      createProjectDatabase(file, '   ')
    } catch (error) {
      expect((error as ProjectDatabaseError).code).toBe('invalid_project_name')
    }
    expect(existsSync(file)).toBe(false)
  })

  it('refuses to overwrite an existing project file', () => {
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

  it('opens an existing project and returns its metadata', () => {
    const file = tempFile('reopen.sportday')
    const created = createProjectDatabase(file, 'Reopen Me')
    const opened = openProjectDatabase(file)
    expect(opened).toEqual(created)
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
})
