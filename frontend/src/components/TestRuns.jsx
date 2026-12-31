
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

function TestRuns({ project, token, mode = 'all' }) {
  const [runs, setRuns] = useState([])
  const [loading, setLoading] = useState(true)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')
  const [refreshKey, setRefreshKey] = useState(0)

  const browserTestingSupported = [
    'https://example.com',
    'https://example.com/',
    'https://www.python.org',
    'https://www.python.org/',
  ].includes(project.website_url)

  const hasActiveRun = runs.some(isActive)

  const latestRun = runs
    .filter((run) => run.status === 'completed')
    .sort((a, b) => b.id - a.id)[0]

  const latestPendingRun = runs
    .filter((run) => run.status === 'pending')
    .sort((a, b) => b.id - a.id)[0]

  const showExecution =
    mode === 'all' || mode === 'execution'

  const showHistory =
    mode === 'all' || mode === 'history'

  useEffect(() => {
    let cancelled = false
    let timer

    async function loadRuns() {
      try {
        const data = await listTestRuns(
          token,
          project.id
        )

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

  async function handleRun() {
    setSubmitting(true)
    setError('')

    try {
      let runId = latestPendingRun?.id ?? null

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
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}

      {showExecution && (
        <>
          <p>
            {browserTestingSupported
              ? 'Full testing mode — 25 checks eligible.'
              : 'Standard testing mode — 9 checks eligible, 16 browser checks skipped.'}
          </p>

          <div className="project-actions">
            <button
              onClick={handleRun}
              disabled={
                loading ||
                submitting ||
                hasActiveRun ||
                Boolean(error)
              }
            >
              {submitting
                ? 'Submitting...'
                : hasActiveRun
                  ? 'Test in progress...'
                  : 'Run Test'}
            </button>

            {error && (
              <button
                className="secondary-button"
                onClick={() =>
                  setRefreshKey(
                    (previous) => previous + 1
                  )
                }
                disabled={submitting}
              >
                Retry
              </button>
            )}
          </div>
        </>
      )}

      {showHistory && (
        <section className="latest-report">
          {loading ? (
            <p>Loading test results...</p>
          ) : (
            <>
              {hasActiveRun && (
                <p>New test in progress...</p>
              )}

              {latestRun ? (
                <TestResults
                  key={latestRun.id}
                  runId={latestRun.id}
                  token={token}
                />
              ) : (
                !error && (
                  <p>No test results available.</p>
                )
              )}
            </>
          )}
        </section>
      )}
    </section>
  )
}

export default TestRuns
