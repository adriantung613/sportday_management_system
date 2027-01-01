import { existsSync, renameSync, rmSync } from 'node:fs'
import { basename, dirname, join } from 'node:path'
import { randomUUID } from 'node:crypto'
import { DatabaseSync } from 'node:sqlite'
import { APP_ID, SCHEMA_VERSION, type ProjectInfo } from '../shared/project'

export type ProjectDatabaseErrorCode =
  | 'file_already_exists'
  | 'file_not_found'
  | 'invalid_file'
  | 'invalid_project_name'
  | 'database_error'

export class ProjectDatabaseError extends Error {
  readonly code: ProjectDatabaseErrorCode

  constructor(code: ProjectDatabaseErrorCode, message: string) {
    super(message)
    this.name = 'ProjectDatabaseError'
    this.code = code
  }
}

export interface CreateProjectOptions {
  overwrite?: boolean
}

const SIDECAR_SUFFIXES = ['-wal', '-shm', '-journal'] as const

function removeSidecars(filePath: string): void {
  for (const suffix of SIDECAR_SUFFIXES) {
    rmSync(`${filePath}${suffix}`, { force: true })
  }
}

function readMetadata(db: DatabaseSync): ProjectInfo {
  const rows = db.prepare('SELECT key, value FROM app_metadata').all() as Array<{
    key: string
    value: string
  }>
  const metadata = new Map(rows.map((row) => [row.key, row.value]))
  const appId = metadata.get('app_id')
  const projectName = metadata.get('project_name')
  const createdAt = metadata.get('created_at')
  if (appId !== APP_ID || !projectName || !createdAt) {
    throw new ProjectDatabaseError('invalid_file', 'This file is not a Sportday Management System project.')
  }

  const versionRow = db
    .prepare('SELECT COALESCE(MAX(version), 0) AS version FROM schema_migrations')
    .get() as { version: number } | undefined
  const schemaVersion = Number(versionRow?.version ?? 0)
  if (!Number.isInteger(schemaVersion) || schemaVersion < 1 || schemaVersion > SCHEMA_VERSION) {
    throw new ProjectDatabaseError(
      'invalid_file',
      `Unsupported project schema version: ${schemaVersion}.`,
    )
  }

  const userVersionRow = db.prepare('PRAGMA user_version').get() as { user_version: number } | undefined
  if (userVersionRow?.user_version !== schemaVersion) {
    throw new ProjectDatabaseError(
      'invalid_file',
      'The project schema version metadata is inconsistent.',
    )
  }

  const fileRow = db.prepare('PRAGMA database_list').all() as Array<{ name: string; file: string }>
  const filePath = fileRow.find((row) => row.name === 'main')?.file ?? ''
  return {
    filePath,
    projectName,
    appId,
    schemaVersion,
    createdAt,
  }
}

export function createProjectDatabase(
  filePath: string,
  projectName: string,
  options: CreateProjectOptions = {},
): ProjectInfo {
  const normalizedName = projectName.trim()
  if (!normalizedName) {
    throw new ProjectDatabaseError('invalid_project_name', 'Project name cannot be empty.')
  }

  const fileExists = existsSync(filePath)
  if (fileExists && !options.overwrite) {
    throw new ProjectDatabaseError('file_already_exists', 'A file already exists at that path.')
  }

  const tempPath = join(dirname(filePath), `.${basename(filePath)}.${randomUUID()}.tmp`)
  let db: DatabaseSync | null = null

  try {
    db = new DatabaseSync(tempPath)
    db.exec('PRAGMA journal_mode = WAL;')
    db.exec('PRAGMA foreign_keys = ON;')
    db.exec('BEGIN IMMEDIATE;')
    db.exec(`
      CREATE TABLE schema_migrations (
        version INTEGER PRIMARY KEY,
        applied_at TEXT NOT NULL
      ) STRICT;

      CREATE TABLE app_metadata (
        key TEXT PRIMARY KEY,
        value TEXT NOT NULL
      ) STRICT;
    `)
    const now = new Date().toISOString()
    const insertMetadata = db.prepare('INSERT INTO app_metadata (key, value) VALUES (?, ?)')
    insertMetadata.run('app_id', APP_ID)
    insertMetadata.run('project_name', normalizedName)
    insertMetadata.run('created_at', now)
    db.prepare('INSERT INTO schema_migrations (version, applied_at) VALUES (?, ?)').run(
      SCHEMA_VERSION,
      now,
    )
    db.exec(`PRAGMA user_version = ${SCHEMA_VERSION};`)
    db.exec('COMMIT;')
    db.exec('PRAGMA wal_checkpoint(TRUNCATE);')
    db.close()
    db = null

    removeSidecars(tempPath)
    if (fileExists) {
      removeSidecars(filePath)
    }
    try {
      renameSync(tempPath, filePath)
    } catch (error) {
      if (fileExists && existsSync(filePath)) {
        rmSync(filePath, { force: true })
        renameSync(tempPath, filePath)
      } else {
        throw error
      }
    }
  } catch (error) {
    if (db) {
      try {
        db.close()
      } catch {
        // Ignore close errors while cleaning up a failed creation.
      }
    }
    rmSync(tempPath, { force: true })
    removeSidecars(tempPath)
    throw error instanceof ProjectDatabaseError
      ? error
      : new ProjectDatabaseError(
          'database_error',
          error instanceof Error ? error.message : 'Could not create the project database.',
        )
  }

  return openProjectDatabase(filePath)
}

export function openProjectDatabaseConnection(filePath: string): DatabaseSync {
  if (!existsSync(filePath)) {
    throw new ProjectDatabaseError('file_not_found', 'No project file exists at that path.')
  }

  let db: DatabaseSync | null = null
  try {
    db = new DatabaseSync(filePath)
    db.exec('PRAGMA foreign_keys = ON;')
    return db
  } catch (error) {
    if (db) {
      try {
        db.close()
      } catch {
        // Ignore close errors while handling an open failure.
      }
    }
    throw error instanceof ProjectDatabaseError
      ? error
      : new ProjectDatabaseError(
          'invalid_file',
          'The selected file could not be opened as a Sportday project.',
        )
  }
}

export function openProjectDatabase(filePath: string): ProjectInfo {
  let db: DatabaseSync | null = null
  try {
    db = openProjectDatabaseConnection(filePath)
    return readMetadata(db)
  } catch (error) {
    if (error instanceof ProjectDatabaseError) {
      throw error
    }
    throw new ProjectDatabaseError(
      'invalid_file',
      'The selected file could not be opened as a Sportday project.',
    )
  } finally {
    if (db) {
      db.close()
    }
  }
}
