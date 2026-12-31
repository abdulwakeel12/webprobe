import { useEffect, useState } from 'react'
import {
  listProjects,
  createProject,
  updateProject,
  deleteProject,
  deleteAccount,
} from '../services/api'
import TestRuns from './TestRuns'
import LandingPage from './LandingPage'

function Dashboard({ token, onLogout }) {
  const [activeTab, setActiveTab] = useState('home')
  const [projects, setProjects] = useState([])
  const [name, setName] = useState('')
  const [websiteUrl, setWebsiteUrl] = useState('')
  const [editingId, setEditingId] = useState(null)
  const [expandedProjects, setExpandedProjects] = useState([])
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [showDeleteAccount, setShowDeleteAccount] = useState(false)
  const [accountPassword, setAccountPassword] = useState('')
  const [deletingAccount, setDeletingAccount] = useState(false)

  useEffect(() => {
    let active = true

    async function loadProjects() {
      try {
        const data = await listProjects(token)

        if (active) {
          setProjects(data)
        }
      } catch (err) {
        if (active) {
          setError(err.message)
        }
      } finally {
        if (active) {
          setLoading(false)
        }
      }
    }

    loadProjects()

    return () => {
      active = false
    }
  }, [token])

  function resetForm() {
    setName('')
    setWebsiteUrl('')
    setEditingId(null)
  }

  function switchTab(tab) {
    setActiveTab(tab)
    setError('')
    setMessage('')
  }

  function toggleResults(projectId) {
    setExpandedProjects((previous) =>
      previous.includes(projectId)
        ? previous.filter((id) => id !== projectId)
        : [...previous, projectId]
    )
  }

  async function handleSubmit(event) {
    event.preventDefault()

    setSaving(true)
    setError('')
    setMessage('')

    const projectData = {
      name: name.trim(),
      website_url: websiteUrl.trim(),
    }

    try {
      if (editingId !== null) {
        const updated = await updateProject(
          token,
          editingId,
          projectData
        )

        setProjects((previous) =>
          previous.map((project) =>
            project.id === editingId ? updated : project
          )
        )

        setMessage('Project updated successfully')
      } else {
        const created = await createProject(
          token,
          projectData
        )

        setProjects((previous) => [
          created,
          ...previous,
        ])

        setMessage('Project created successfully')
      }

      resetForm()
      setActiveTab('projects')
    } catch (err) {
      setError(err.message)
    } finally {
      setSaving(false)
    }
  }

  function handleEdit(project) {
    setEditingId(project.id)
    setName(project.name)
    setWebsiteUrl(project.website_url)
    setError('')
    setMessage('')
    setActiveTab('create')
  }

  async function handleDelete(project) {
    const confirmed = window.confirm(
      `Delete "${project.name}"?`
    )

    if (!confirmed) return

    setSaving(true)
    setError('')
    setMessage('')

    try {
      await deleteProject(token, project.id)

      setProjects((previous) =>
        previous.filter(
          (item) => item.id !== project.id
        )
      )

      setExpandedProjects((previous) =>
        previous.filter((id) => id !== project.id)
      )

      if (editingId === project.id) {
        resetForm()
      }

      setMessage('Project deleted successfully')
    } catch (err) {
      setError(err.message)
    } finally {
      setSaving(false)
    }
  }

  async function handleDeleteAccount(event) {
    event.preventDefault()
    if (!window.confirm('Permanently delete your account, all projects and test results? This cannot be undone.')) return

    setDeletingAccount(true)
    setError('')
    setMessage('')

    try {
      await deleteAccount(token, accountPassword)
      setAccountPassword('')
      onLogout()
    } catch (err) {
      setError(err.message)
    } finally {
      setDeletingAccount(false)
    }
  }

  return (
    <main className="dashboard">
      <header className="dashboard-header">
        <h1>WebProbe</h1>
        <div className="project-actions">
          <button onClick={onLogout} disabled={deletingAccount}>Logout</button>
          <button
            className="danger-button"
            disabled={saving || deletingAccount}
            onClick={() => {
              setShowDeleteAccount(true)
              setError('')
              setMessage('')
            }}
          >
            Delete Account
          </button>
        </div>
      </header>

      <section className="dashboard-content">
        {showDeleteAccount && (
          <section className="project-panel">
            <h2>Delete Account</h2>
            <p>This permanently deletes your account, projects and test results.</p>
            <form className="project-form" onSubmit={handleDeleteAccount}>
              <label htmlFor="account-password">Current password</label>
              <input
                id="account-password"
                type="password"
                autoComplete="current-password"
                value={accountPassword}
                onChange={(event) => setAccountPassword(event.target.value)}
                minLength={8}
                maxLength={128}
                required
                disabled={deletingAccount}
              />
              <div className="project-actions">
                <button type="submit" className="danger-button" disabled={deletingAccount || saving}>
                  {deletingAccount ? 'Deleting...' : 'Permanently Delete Account'}
                </button>
                <button type="button" className="secondary-button" disabled={deletingAccount}
                  onClick={() => {
                    setShowDeleteAccount(false)
                    setAccountPassword('')
                    setError('')
                  }}>
                  Cancel
                </button>
              </div>
            </form>
          </section>
        )}
        <nav className="dashboard-tabs" aria-label="Workspace">
          <button
            className={`dashboard-tab ${activeTab === 'home' ? 'active' : ''}`}
            onClick={() => switchTab('home')}
            aria-pressed={activeTab === 'home'}
            disabled={saving || deletingAccount}
          >
            Home
          </button>
          <button
            className={`dashboard-tab ${activeTab === 'create' ? 'active' : ''}`}
            onClick={() => switchTab('create')}
            aria-pressed={activeTab === 'create'}
            disabled={saving || deletingAccount}
          >
            Create Project
          </button>

          <button
            className={`dashboard-tab ${activeTab === 'projects' ? 'active' : ''}`}
            onClick={() => switchTab('projects')}
            aria-pressed={activeTab === 'projects'}
            disabled={saving || deletingAccount}
          >
            My Project
          </button>

          <button
            className={`dashboard-tab ${activeTab === 'results' ? 'active' : ''}`}
            onClick={() => switchTab('results')}
            aria-pressed={activeTab === 'results'}
            disabled={saving || deletingAccount}
          >
            Test Results
          </button>
        </nav>

        {error && (
          <p className="error" role="alert">{error}</p>
        )}

        {message && (
          <p className="success" role="status">{message}</p>
        )}

        {activeTab === 'home' && (
          <LandingPage authenticated={true} />
        )}

        {activeTab === 'create' && (
          <section className="project-panel">
            <h2>
              {editingId !== null
                ? 'Edit Project'
                : 'Create Project'}
            </h2>

            <form
              className="project-form"
              onSubmit={handleSubmit}
            >
              <label htmlFor="project-name">
                Project Name
              </label>

              <input
                id="project-name"
                value={name}
                onChange={(event) =>
                  setName(event.target.value)
                }
                placeholder="Example Website"
                maxLength={100}
                disabled={saving || deletingAccount}
                required
              />

              <label htmlFor="website-url">
                Website URL
              </label>

              <input
                id="website-url"
                type="url"
                value={websiteUrl}
                onChange={(event) =>
                  setWebsiteUrl(event.target.value)
                }
                placeholder="https://example.com"
                maxLength={2048}
                disabled={saving || deletingAccount}
                required
              />

              <div className="project-actions">
                <button
                  type="submit"
                  disabled={saving || loading || deletingAccount}
                >
                  {saving
                    ? 'Please wait...'
                    : editingId !== null
                      ? 'Save Changes'
                      : 'Create Project'}
                </button>

                {editingId !== null && (
                  <button
                    type="button"
                    className="secondary-button"
                    onClick={() => {
                      resetForm()
                      switchTab('projects')
                    }}
                    disabled={saving || deletingAccount}
                  >
                    Cancel
                  </button>
                )}
              </div>
            </form>
          </section>
        )}

        {activeTab === 'projects' && (
          <section className="project-panel">
            <h2>My Project</h2>

            {loading ? (
              <p>Loading projects...</p>
            ) : projects.length === 0 ? (
              <p>No projects to display.</p>
            ) : (
              <div className="project-list">
                {projects.map((project) => (
                  <article
                    className="workspace-project-card"
                    key={project.id}
                  >
                    <div className="test-panel-header">
                      <div>
                        <h3>{project.name}</h3>
                        <p>{project.website_url}</p>
                      </div>

                      <div className="project-actions">
                        <button
                          className="secondary-button"
                          onClick={() => handleEdit(project)}
                          disabled={saving || deletingAccount}
                        >
                          Edit
                        </button>

                        <button
                          className="danger-button"
                          onClick={() => handleDelete(project)}
                          disabled={saving || deletingAccount}
                        >
                          Delete
                        </button>
                      </div>
                    </div>

                    <TestRuns
                      project={project}
                      token={token}
                      mode="execution"
                    />
                  </article>
                ))}
              </div>
            )}
          </section>
        )}

        {activeTab === 'results' && (
          <section className="project-panel">
            <h2>Test Results</h2>

            {loading ? (
              <p>Loading projects...</p>
            ) : projects.length === 0 ? (
              <p>No projects to display.</p>
            ) : (
              <div className="project-list">
                {projects.map((project) => {
                  const expanded =
                    expandedProjects.includes(project.id)

                  return (
                    <article
                      className="workspace-project-card"
                      key={project.id}
                    >
                      <div className="test-panel-header">
                        <div>
                          <h3>{project.name}</h3>
                          <p>{project.website_url}</p>
                        </div>

                        <button
                          className="secondary-button"
                          onClick={() => toggleResults(project.id)}
                          aria-expanded={expanded}
                        >
                          {expanded
                            ? 'Hide Results'
                            : 'Show Results'}
                        </button>
                      </div>

                      {expanded && (
                        <div className="project-results-scroll">
                          <TestRuns
                            project={project}
                            token={token}
                            mode="history"
                          />
                        </div>
                      )}
                    </article>
                  )
                })}
              </div>
            )}
          </section>
        )}
      </section>
    </main>
  )
}

export default Dashboard
