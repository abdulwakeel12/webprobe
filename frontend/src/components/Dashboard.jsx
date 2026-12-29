
import { useEffect, useState } from 'react'
import {
  listProjects,
  createProject,
  updateProject,
  deleteProject,
} from '../services/api'
import TestRuns from './TestRuns'

function Dashboard({ user, token, onLogout }) {
  const [projects, setProjects] = useState([])
  const [name, setName] = useState('')
  const [websiteUrl, setWebsiteUrl] = useState('')
  const [editingId, setEditingId] = useState(null)
  const [selectedProjectId, setSelectedProjectId] = useState(null)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  const selectedProject = projects.find(
    (project) => project.id === selectedProjectId
  )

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

      if (editingId === project.id) {
        resetForm()
      }

      if (selectedProjectId === project.id) {
        setSelectedProjectId(null)
      }

      setMessage('Project deleted successfully')
    } catch (err) {
      setError(err.message)
    } finally {
      setSaving(false)
    }
  }

  return (
    <main className="dashboard">
      <header className="dashboard-header">
        <h1>WebProbe</h1>
        <button onClick={onLogout}>Logout</button>
      </header>

      <section className="dashboard-content">
        <h2>Dashboard</h2>
        <p>Welcome, {user.email}</p>

        <section className="stats-grid">
          <article className="stat-card">
            <p>Total Projects</p>
            <h2>{loading ? '...' : projects.length}</h2>
          </article>

          <article className="stat-card">
            <p>Available Website Checks</p>
            <h2>25</h2>
          </article>

          <article className="stat-card">
            <p>Testing Categories</p>
            <h2>8</h2>
          </article>
        </section>

        {error && (
          <p className="error" role="alert">{error}</p>
        )}

        {message && (
          <p className="success" role="status">{message}</p>
        )}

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
              disabled={saving}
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
              disabled={saving}
              required
            />

            <div className="project-actions">
              <button
                type="submit"
                disabled={saving || loading}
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
                  onClick={resetForm}
                  disabled={saving}
                >
                  Cancel
                </button>
              )}
            </div>
          </form>
        </section>

        <section className="project-panel">
          <h2>My Projects</h2>

          {loading ? (
            <p>Loading projects...</p>
          ) : projects.length === 0 ? (
            <p>No projects to display.</p>
          ) : (
            <div className="project-list">
              {projects.map((project) => (
                <article
                  className="project-card"
                  key={project.id}
                >
                  <div>
                    <h3>{project.name}</h3>
                    <p>{project.website_url}</p>
                  </div>

                  <div className="project-actions">
                    <button
                      onClick={() =>
                        setSelectedProjectId(project.id)
                      }
                      disabled={saving}
                    >
                      Open Tests
                    </button>

                    <button
                      className="secondary-button"
                      onClick={() => handleEdit(project)}
                      disabled={saving}
                    >
                      Edit
                    </button>

                    <button
                      className="danger-button"
                      onClick={() => handleDelete(project)}
                      disabled={saving}
                    >
                      Delete
                    </button>
                  </div>
                </article>
              ))}
            </div>
          )}
        </section>

        {selectedProject && (
          <section className="project-panel">
            <div className="test-panel-header">
              <div>
                <h2>{selectedProject.name}</h2>
                <p>{selectedProject.website_url}</p>
              </div>

              <button
                className="secondary-button"
                onClick={() => setSelectedProjectId(null)}
              >
                Close
              </button>
            </div>

            <TestRuns
              key={selectedProject.id}
              project={selectedProject}
              token={token}
            />
          </section>
        )}
      </section>
    </main>
  )
}

export default Dashboard
