import { afterEach, describe, expect, it, vi } from 'vitest'
import { existsSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { createProjectAction, openProjectAction } from '../src/main/project-actions'
import { createProjectDatabase, openProjectDatabase } from '../src/main/project-db'

const tempDirs: string[] = []

function tempDir(): string {
  const dir = mkdtempSync(join(tmpdir(), 'sportday-action-test-'))
  tempDirs.push(dir)
  return dir
}

afterEach(() => {
  for (const dir of tempDirs.splice(0)) {
    rmSync(dir, { recursive: true, force: true })
  }
})

function createDeps(overrides: {
  savePath?: string | null
  openPath?: string | null
  confirmOverwrite?: boolean
  throwOnDialog?: boolean
} = {}) {
  const confirmOverwrite = vi.fn(async () => overrides.confirmOverwrite ?? false)
  const deps = {
    showSaveDialog: vi.fn(async () => {
      if (overrides.throwOnDialog) throw new Error('dialog failed')
      if (overrides.savePath === null) return { canceled: true, filePath: '' }
      return { canceled: false, filePath: overrides.savePath ?? '' }
    }),
    showOpenDialog: vi.fn(async () => {
      if (overrides.throwOnDialog) throw new Error('dialog failed')
      if (overrides.openPath === null) return { canceled: true, filePaths: [] }
      return { canceled: false, filePaths: [overrides.openPath ?? ''] }
    }),
    confirmOverwrite,
  }
  return { deps, confirmOverwrite }
}

describe('project action helpers', () => {
  it('rejects a blank project name instead of replacing it with a default', async () => {
    const dir = tempDir()
    const file = join(dir, 'blank.sportday')
    const { deps } = createDeps({ savePath: file })
    const result = await createProjectAction('   ', deps)
    expect(result.status).toBe('error')
    if (result.status === 'error') {
      expect(result.error).toMatch(/empty/i)
    }
    expect(existsSync(file)).toBe(false)
  })

  it('returns canceled when the save dialog is canceled', async () => {
    const { deps, confirmOverwrite } = createDeps({ savePath: null })
    const result = await createProjectAction('Canceled', deps)
    expect(result).toEqual({ status: 'canceled' })
    expect(confirmOverwrite).not.toHaveBeenCalled()
  })

  it('returns an error when the save dialog throws', async () => {
    const { deps } = createDeps({ throwOnDialog: true })
    const result = await createProjectAction('Dialog fails', deps)
    expect(result.status).toBe('error')
    if (result.status === 'error') {
      expect(result.error).toContain('dialog failed')
    }
  })

  it('does not overwrite an existing file when confirmation is declined', async () => {
    const dir = tempDir()
    const file = join(dir, 'existing.sportday')
    createProjectDatabase(file, 'Original')
    const { deps, confirmOverwrite } = createDeps({
      savePath: file,
      confirmOverwrite: false,
    })
    const result = await createProjectAction('Replacement', deps)
    expect(result).toEqual({ status: 'canceled' })
    expect(confirmOverwrite).toHaveBeenCalledWith(file)
    expect(openProjectDatabase(file).projectName).toBe('Original')
  })

  it('overwrites an existing file after explicit confirmation', async () => {
    const dir = tempDir()
    const file = join(dir, 'existing.sportday')
    createProjectDatabase(file, 'Original')
    const { deps, confirmOverwrite } = createDeps({
      savePath: file,
      confirmOverwrite: true,
    })
    const result = await createProjectAction('Replacement', deps)
    expect(confirmOverwrite).toHaveBeenCalledWith(file)
    expect(result.status).toBe('ok')
    if (result.status === 'ok') {
      expect(result.project.projectName).toBe('Replacement')
    }
    expect(openProjectDatabase(file).projectName).toBe('Replacement')
  })

  it('creates a new project successfully', async () => {
    const dir = tempDir()
    const file = join(dir, 'new.sportday')
    const { deps, confirmOverwrite } = createDeps({ savePath: file })
    const result = await createProjectAction('New Project', deps)
    expect(confirmOverwrite).not.toHaveBeenCalled()
    expect(result.status).toBe('ok')
    expect(openProjectDatabase(file).projectName).toBe('New Project')
  })

  it('opens a valid project file', async () => {
    const dir = tempDir()
    const file = join(dir, 'open.sportday')
    createProjectDatabase(file, 'Open Me')
    const { deps } = createDeps({ openPath: file })
    const result = await openProjectAction(deps)
    expect(result.status).toBe('ok')
    if (result.status === 'ok') {
      expect(result.project.projectName).toBe('Open Me')
    }
  })

  it('reports invalid files as errors when opening', async () => {
    const dir = tempDir()
    const file = join(dir, 'invalid.sportday')
    writeFileSync(file, 'not a database')
    const { deps } = createDeps({ openPath: file })
    const result = await openProjectAction(deps)
    expect(result.status).toBe('error')
  })

  it('returns canceled when the open dialog is canceled', async () => {
    const { deps } = createDeps({ openPath: null })
    const result = await openProjectAction(deps)
    expect(result).toEqual({ status: 'canceled' })
  })
})
