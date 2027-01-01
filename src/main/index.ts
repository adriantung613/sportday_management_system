import { app, BrowserWindow, dialog, ipcMain } from 'electron'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { createProjectAction, openProjectAction } from './project-actions'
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
      preload: join(moduleDir, '../preload/index.cjs'),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true,
    },
  })

  mainWindow.once('ready-to-show', () => {
    mainWindow.show()
  })

  mainWindow.webContents.setWindowOpenHandler(() => ({ action: 'deny' }))
  mainWindow.webContents.on('will-navigate', (event, url) => {
    if (url !== mainWindow.webContents.getURL()) {
      event.preventDefault()
    }
  })

  const rendererUrl = process.env['ELECTRON_RENDERER_URL']
  if (rendererUrl) {
    void mainWindow.loadURL(rendererUrl)
  } else {
    void mainWindow.loadFile(join(moduleDir, '../renderer/index.html'))
  }
}

function actionDeps() {
  return {
    showSaveDialog: (options: Parameters<typeof dialog.showSaveDialog>[0]) =>
      dialog.showSaveDialog(options),
    showOpenDialog: (options: Parameters<typeof dialog.showOpenDialog>[0]) =>
      dialog.showOpenDialog(options),
    confirmOverwrite: async (filePath: string): Promise<boolean> => {
      const result = await dialog.showMessageBox({
        type: 'warning',
        buttons: ['Cancel', 'Replace'],
        defaultId: 0,
        cancelId: 0,
        title: 'Replace project file?',
        message: 'A file already exists at this path.',
        detail: `Replace "${filePath}"? Existing project data in this file will be lost.`,
      })
      return result.response === 1
    },
  }
}

ipcMain.handle(
  'project:create',
  async (_event, projectName: unknown): Promise<ProjectActionResult> =>
    createProjectAction(projectName, actionDeps()),
)

ipcMain.handle(
  'project:open',
  async (): Promise<ProjectActionResult> => openProjectAction(actionDeps()),
)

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
