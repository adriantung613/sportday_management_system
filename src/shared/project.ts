export const APP_ID = 'sportday-management-system'
export const SCHEMA_VERSION = 1

export interface ProjectInfo {
  filePath: string
  projectName: string
  appId: string
  schemaVersion: number
  createdAt: string
}

export type ProjectActionResult =
  | { status: 'ok'; project: ProjectInfo }
  | { status: 'canceled' }
  | { status: 'error'; error: string }

export interface ProjectApi {
  createProject: (projectName: string) => Promise<ProjectActionResult>
  openProject: () => Promise<ProjectActionResult>
}
