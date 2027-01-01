import { useEffect, useState } from 'react'
import type { ProjectInfo } from '../../shared/project'
import { nextTheme, resolveInitialTheme, THEME_STORAGE_KEY, type Theme } from '../../shared/theme'

interface NavItem {
  id: string
  label: string
  hint: string
  available: boolean
}

const NAV_ITEMS: NavItem[] = [
  { id: 'dashboard', label: 'Dashboard', hint: 'Overview and project status', available: true },
  { id: 'setup', label: 'Setup', hint: 'School, houses, lanes, scoring', available: false },
  { id: 'participants', label: 'Participants', hint: 'Students, teams and officials', available: false },
  { id: 'events', label: 'Events & Entries', hint: 'Event catalogue and entries', available: false },
  { id: 'programme', label: 'Programme', hint: 'Heats, finals and lane assignment', available: false },
  { id: 'results', label: 'Results', hint: 'Results, records and standings', available: false },
  { id: 'reports', label: 'Reports & Export', hint: 'Print, PDF, Excel and backups', available: false },
  { id: 'admin', label: 'Admin', hint: 'Change log, rollback and sessions', available: false },
]

function App(): React.JSX.Element {
  const [theme, setTheme] = useState<Theme>(() =>
    resolveInitialTheme(window.localStorage.getItem(THEME_STORAGE_KEY)),
  )
  const [project, setProject] = useState<ProjectInfo | null>(null)
  const [projectName, setProjectName] = useState('Untitled Project')
  const [activeNav, setActiveNav] = useState('dashboard')
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState<{ kind: 'error' | 'info'; text: string } | null>(null)

  useEffect(() => {
    document.documentElement.dataset.theme = theme
    window.localStorage.setItem(THEME_STORAGE_KEY, theme)
  }, [theme])

  async function handleCreate(): Promise<void> {
    setBusy(true)
    setMessage(null)
    try {
      const result = await window.sportday.createProject(projectName)
      if (result.status === 'ok') {
        setProject(result.project)
      } else if (result.status === 'error') {
        setMessage({ kind: 'error', text: result.error })
      }
    } catch (error) {
      setMessage({
        kind: 'error',
        text: error instanceof Error ? error.message : String(error),
      })
    } finally {
      setBusy(false)
    }
  }

  async function handleOpen(): Promise<void> {
    setBusy(true)
    setMessage(null)
    try {
      const result = await window.sportday.openProject()
      if (result.status === 'ok') {
        setProject(result.project)
      } else if (result.status === 'error') {
        setMessage({ kind: 'error', text: result.error })
      }
    } catch (error) {
      setMessage({
        kind: 'error',
        text: error instanceof Error ? error.message : String(error),
      })
    } finally {
      setBusy(false)
    }
  }

  function handleClose(): void {
    setProject(null)
    setMessage(null)
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark" aria-hidden="true">
            SD
          </div>
          <div>
            <div className="brand-title">Sportday</div>
            <div className="brand-subtitle">Management System</div>
          </div>
        </div>

        <nav className="nav" aria-label="Main navigation">
          {NAV_ITEMS.map((item) => (
            <button
              key={item.id}
              type="button"
              className={`nav-item${activeNav === item.id ? ' active' : ''}`}
              disabled={!item.available}
              title={item.available ? item.hint : `${item.hint} (coming in a later stage)`}
              onClick={() => setActiveNav(item.id)}
            >
              <span className="nav-label">{item.label}</span>
              {!item.available && <span className="nav-badge">soon</span>}
            </button>
          ))}
        </nav>

        <div className="sidebar-footer">
          <span>Stage 0 preview</span>
        </div>
      </aside>

      <main className="main">
        <header className="topbar">
          <div>
            <h1>{project ? project.projectName : 'Welcome'}</h1>
            <p className="subtitle">
              {project ? 'Project is open' : 'Sports Day & Swimming Gala management'}
            </p>
          </div>
          <button
            type="button"
            className="theme-toggle"
            onClick={() => setTheme(nextTheme(theme))}
            aria-label="Toggle colour theme"
          >
            {theme === 'dark' ? 'Light mode' : 'Dark mode'}
          </button>
        </header>

        <section className="content">
          {!project ? (
            <div className="card start-card">
              <h2>Start a project</h2>
              <p className="card-text">
                Create a new standalone project file, or open an existing Sportday project.
              </p>

              <label className="field">
                <span>New project name</span>
                <input
                  type="text"
                  value={projectName}
                  onChange={(event) => setProjectName(event.target.value)}
                  placeholder="Untitled Project"
                />
              </label>

              <div className="button-row">
                <button type="button" className="button primary" onClick={handleCreate} disabled={busy}>
                  Create Project
                </button>
                <button type="button" className="button secondary" onClick={handleOpen} disabled={busy}>
                  Open Project
                </button>
              </div>

              {message && <div className={`message ${message.kind}`}>{message.text}</div>}
            </div>
          ) : (
            <div className="card project-card">
              <div className="card-heading-row">
                <div>
                  <h2>{project.projectName}</h2>
                  <p className="card-text">Standalone project database</p>
                </div>
                <button type="button" className="button secondary" onClick={handleClose}>
                  Close Project
                </button>
              </div>

              <dl className="project-details">
                <div>
                  <dt>File</dt>
                  <dd>{project.filePath}</dd>
                </div>
                <div>
                  <dt>Schema version</dt>
                  <dd>{project.schemaVersion}</dd>
                </div>
                <div>
                  <dt>Created</dt>
                  <dd>{new Date(project.createdAt).toLocaleString()}</dd>
                </div>
              </dl>

              <div className="message info">
                Setup, student roster, events, entries, results, reports and LAN sharing are coming in the
                next stages.
              </div>
            </div>
          )}
        </section>
      </main>
    </div>
  )
}

export default App
