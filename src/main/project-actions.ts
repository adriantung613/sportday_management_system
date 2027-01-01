import { existsSync } from 'node:fs'
import type {
  OpenDialogOptions,
  OpenDialogReturnValue,
  SaveDialogOptions,
  SaveDialogReturnValue,
} from 'electron'
import type { ProjectActionResult } from '../shared/project'
import { createProjectDatabase, openProjectDatabase } from './project-db'

export interface ProjectActionDeps {
  showSaveDialog: (options: SaveDialogOptions) => Promise<SaveDialogReturnValue>
  showOpenDialog: (options: OpenDialogOptions) => Promise<OpenDialogReturnValue>
  confirmOverwrite: (filePath: string) => Promise<boolean>
  pathExists?: (filePath: string) => boolean
}

function errorMessage(error: unknown): string {
  return error instanceof Error ? error.message : String(error)
}

export async function createProjectAction(
  projectName: unknown,
  deps: ProjectActionDeps,
): Promise<ProjectActionResult> {
  let result: SaveDialogReturnValue
  try {
    result = await deps.showSaveDialog({
      title: 'Create Sportday Project',
      defaultPath: 'sportday.sportday',
      filters: [
        { name: 'Sportday Project', extensions: ['sportday'] },
        { name: 'SQLite Database', extensions: ['db', 'sqlite', 'sqlite3'] },
        { name: 'All Files', extensions: ['*'] },
      ],
    })
  } catch (error) {
    return { status: 'error', error: errorMessage(error) }
  }

  if (result.canceled || !result.filePath) {
    return { status: 'canceled' }
  }

  const pathExists = deps.pathExists ?? existsSync
  let overwrite = false
  try {
    if (pathExists(result.filePath)) {
      const confirmed = await deps.confirmOverwrite(result.filePath)
      if (!confirmed) {
        return { status: 'canceled' }
      }
      overwrite = true
    }
  } catch (error) {
    return { status: 'error', error: errorMessage(error) }
  }

  try {
    const project = createProjectDatabase(
      result.filePath,
      typeof projectName === 'string' ? projectName : '',
      { overwrite },
    )
    return { status: 'ok', project }
  } catch (error) {
    return { status: 'error', error: errorMessage(error) }
  }
}

export async function openProjectAction(deps: ProjectActionDeps): Promise<ProjectActionResult> {
  let result: OpenDialogReturnValue
  try {
    result = await deps.showOpenDialog({
      title: 'Open Sportday Project',
      properties: ['openFile'],
      filters: [
        { name: 'Sportday Project', extensions: ['sportday', 'db', 'sqlite', 'sqlite3'] },
        { name: 'All Files', extensions: ['*'] },
      ],
    })
  } catch (error) {
    return { status: 'error', error: errorMessage(error) }
  }

  if (result.canceled || result.filePaths.length === 0) {
    return { status: 'canceled' }
  }

  try {
    const project = openProjectDatabase(result.filePaths[0])
    return { status: 'ok', project }
  } catch (error) {
    return { status: 'error', error: errorMessage(error) }
  }
}
