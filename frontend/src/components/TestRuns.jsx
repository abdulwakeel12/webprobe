
import { useEffect, useState } from 'react'
import {
  createTestRun,
  executeTestRun,
  listTestRuns,
} from '../services/api'
import TestResults from './TestResults'

function isActive(run) {
  return ['queued', 'running'].includes(run.status)
}

function TestRuns({ project, token }) {
  const [runs, setRuns] = useState([])
  const [loading, setLoading] = useState(true)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')
  const [refreshKey, setRefreshKey] = useState(0)
  const [selectedRunId, setSelectedRunId] = useState(null)

  const browserTestingSupported = [
    'https://example.com',
    'https://example.com/',
    'https://www.python.org',
    'https://www.python.org/',
  ].includes(project.website_url)

  const hasActiveRun = runs.some(isActive)

  useEffect(() => {
    let cancelled = false
    let timer

    async function loadRuns() {
      try {
        const data = await listTestRuns(token, project.id)

        if (cancelled) return

        setRuns(data)
        setError('')

        if (data.some(isActive)) {
          timer = setTimeout(loadRuns, 2000)
        }
      } catch (err) {
        if (!cancelled) {
          setError(err.message)
        }
      } finally {
        if (!cancelled) {
          setLoading(false)
        }
      }
    }

    loadRuns()

    return () => {
      cancelled = true
      clearTimeout(timer)
    }
  }, [token, project.id, refreshKey])

  async function handleRun(existingRunId = null) {
    setSubmitting(true)
    setError('')

    try {
      let runId = existingRunId

      if (runId === null) {
        const created = await createTestRun(
          token,
          project.id
        )

        runId = created.id

        setRuns((previous) => [
          created,
          ...previous,
        ])
      }

      const queued = await executeTestRun(
        token,
        runId
      )

      setRuns((previous) =>
        previous.map((run) =>
          run.id === runId ? queued : run
        )
      )

      setRefreshKey((previous) => previous + 1)
    } catch (err) {
      setError(err.message)
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <section className="test-runs-panel">
      <h3>Website Testing</h3>

      {browserTestingSupported ? (
        <p>
          Full testing mode: 25 checks are eligible
          for execution.
        </p>
      ) : (
        <p>
          Standard testing mode: 9 HTTP and TLS checks
          are eligible for execution. The 16 browser
          checks will be skipped.
        </p>
      )}

      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}

      <div className="project-actions">
        <button
          onClick={() => handleRun()}
          disabled={
            loading ||
            submitting ||
            hasActiveRun
          }
        >
          {submitting
            ? 'Submitting...'
            : hasActiveRun
              ? 'Test in progress...'
              : 'Run Test'}
        </button>

        <button
          className="secondary-button"
          onClick={() =>
            setRefreshKey((previous) => previous + 1)
          }
          disabled={loading || submitting}
        >
          Refresh History
        </button>
      </div>

      <h3>Test Run History</h3>

      {loading ? (
        <p>Loading test runs...</p>
      ) : runs.length === 0 ? (
        <p>No test runs available.</p>
      ) : (
        <div className="test-run-list">
          {runs.map((run) => (
            <article
              className="test-run-card"
              key={run.id}
            >
              <div>
                <strong>Test Run #{run.id}</strong>

                <p>
                  Started: {run.started_at
                    ? new Date(
                        run.started_at
                      ).toLocaleString()
                    : 'Not started'}
                </p>

                <p>
                  Completed: {run.completed_at
                    ? new Date(
                        run.completed_at
                      ).toLocaleString()
                    : 'Not completed'}
                </p>
              </div>

              <span
                className={`run-status status-${run.status}`}
              >
                {run.status}
              </span>

              {run.status === 'pending' && (
                <button
                  onClick={() => handleRun(run.id)}
                  disabled={
                    submitting ||
                    hasActiveRun
                  }
                >
                  Execute
                </button>
              )}

              {['completed', 'failed'].includes(run.status) && (
                <button
                  className="secondary-button"
                  onClick={() => setSelectedRunId(run.id)}
                >
                  View Results
                </button>
              )}
            </article>
          ))}
        </div>
      )}

      {selectedRunId !== null && (
        <TestResults
          key={selectedRunId}
          runId={selectedRunId}
          token={token}
          onClose={() => setSelectedRunId(null)}
        />
      )}
    </section>
  )
}

export default TestRuns
