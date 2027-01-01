import { app, BrowserWindow, dialog, ipcMain } from 'electron'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { createProjectDatabase, openProjectDatabase } from './project-db'
import type { ProjectActionResult } from '../shared/project'

const moduleDir = dirname(fileURLToPath(import.meta.url))

function createWindow(): void {
  const mainWindow = new BrowserWindow({
    width: 1280,
    height: 820,
    minWidth: 960,
    minHeight: 640,
    show: false,
    title: 'Sportday Management System',
    backgroundColor: '#1e1e1e',
    webPreferences: {
      preload: join(moduleDir, '../preload/index.mjs'),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: false,
    },
  })

  mainWindow.once('ready-to-show', () => {
    mainWindow.show()
  })

  const rendererUrl = process.env['ELECTRON_RENDERER_URL']
  if (rendererUrl) {
    void mainWindow.loadURL(rendererUrl)
  } else {
    void mainWindow.loadFile(join(moduleDir, '../renderer/index.html'))
  }
}

function errorMessage(error: unknown): string {
  return error instanceof Error ? error.message : String(error)
}

ipcMain.handle('project:create', async (_event, projectName: string): Promise<ProjectActionResult> => {
  const result = await dialog.showSaveDialog({
    title: 'Create Sportday Project',
    defaultPath: 'sportday.sportday',
    filters: [
      { name: 'Sportday Project', extensions: ['sportday'] },
      { name: 'SQLite Database', extensions: ['db', 'sqlite', 'sqlite3'] },
      { name: 'All Files', extensions: ['*'] },
    ],
  })
  if (result.canceled || !result.filePath) {
    return { status: 'canceled' }
  }
  try {
    const project = createProjectDatabase(
      result.filePath,
      typeof projectName === 'string' && projectName.trim() ? projectName : 'Untitled Project',
    )
    return { status: 'ok', project }
  } catch (error) {
    return { status: 'error', error: errorMessage(error) }
  }
})

ipcMain.handle('project:open', async (): Promise<ProjectActionResult> => {
  const result = await dialog.showOpenDialog({
    title: 'Open Sportday Project',
    properties: ['openFile'],
    filters: [
      { name: 'Sportday Project', extensions: ['sportday', 'db', 'sqlite', 'sqlite3'] },
      { name: 'All Files', extensions: ['*'] },
    ],
  })
  if (result.canceled || result.filePaths.length === 0) {
    return { status: 'canceled' }
  }
  try {
    const project = openProjectDatabase(result.filePaths[0])
    return { status: 'ok', project }
  } catch (error) {
    return { status: 'error', error: errorMessage(error) }
  }
})

app.whenReady().then(() => {
  createWindow()
  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) {
      createWindow()
    }
  })
})

app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') {
    app.quit()
  }
})
