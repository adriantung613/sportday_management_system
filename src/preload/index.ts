import { contextBridge, ipcRenderer } from 'electron'
import type { ProjectApi, ProjectActionResult } from '../shared/project'

const api: ProjectApi = {
  createProject: (projectName: string): Promise<ProjectActionResult> =>
    ipcRenderer.invoke('project:create', projectName) as Promise<ProjectActionResult>,
  openProject: (): Promise<ProjectActionResult> =>
    ipcRenderer.invoke('project:open') as Promise<ProjectActionResult>,
}

contextBridge.exposeInMainWorld('sportday', api)
