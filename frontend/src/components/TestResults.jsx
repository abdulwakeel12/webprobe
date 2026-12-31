
import { useEffect, useState } from 'react'
import { getTestRun } from '../services/api'

function formatName(value) {
  return value
    .replaceAll('_', ' ')
    .replace(/\b\w/g, (letter) => letter.toUpperCase())
}

function TestResults({ runId, token, onClose }) {
  const [report, setReport] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true

    async function loadResults() {
      try {
        const data = await getTestRun(token, runId)

        if (active) {
          setReport(data)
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

    loadResults()

    return () => {
      active = false
    }
  }, [token, runId])

  const results = report?.results ?? []

  const counts = {
    passed: 0,
    failed: 0,
    warning: 0,
    skipped: 0,
    error: 0,
  }

  const groupedResults = {}

  for (const result of results) {
    if (Object.hasOwn(counts, result.status)) {
      counts[result.status] += 1
    }

    if (!groupedResults[result.category]) {
      groupedResults[result.category] = []
    }

    groupedResults[result.category].push(result)
  }

  const duration =
    report?.started_at && report?.completed_at
      ? (
          (
            new Date(report.completed_at) -
            new Date(report.started_at)
          ) / 1000
        ).toFixed(2)
      : null

  return (
    <section className="results-panel">
      <div className="test-panel-header">
        <div>
          <h2>Latest Test Report</h2>

          {report && (
            <span
              className={`run-status status-${report.status}`}
            >
              {report.status}
            </span>
          )}
        </div>

        {onClose && (
          <button
            className="secondary-button"
            onClick={onClose}
          >
            Close Results
          </button>
        )}
      </div>

      {loading && (
        <p>Loading test results...</p>
      )}

      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}

      {report && (
        <>
          <div className="report-overview">
            <p>
              Tested:{' '}
              <strong>
                {report.completed_at
                  ? new Date(
                      report.completed_at
                    ).toLocaleString()
                  : 'Unavailable'}
              </strong>
            </p>

            <p>
              Total Checks:{' '}
              <strong>{results.length}</strong>
            </p>

            <p>
              Categories:{' '}
              <strong>
                {Object.keys(groupedResults).length}
              </strong>
            </p>

            <p>
              Duration:{' '}
              <strong>
                {duration !== null
                  ? `${duration} seconds`
                  : 'Unavailable'}
              </strong>
            </p>
          </div>

          <div className="result-summary">
            {Object.entries(counts).map(
              ([status, count]) => (
                <article
                  className={`result-summary-card status-${status}`}
                  key={status}
                >
                  <p>{formatName(status)}</p>
                  <h2>{count}</h2>
                </article>
              )
            )}
          </div>

          {results.length === 0 && (
            <p>No check results available.</p>
          )}

          {Object.entries(groupedResults).map(
            ([category, checks]) => (
              <section
                className="result-category"
                key={category}
              >
                <h3>
                  {formatName(category)} ({checks.length})
                </h3>

                {checks.map((check) => (
                  <article
                    className="check-result"
                    key={check.id}
                  >
                    <div className="check-result-header">
                      <strong>
                        {formatName(check.check_name)}
                      </strong>

                      <span
                        className={`run-status status-${check.status}`}
                      >
                        {check.status}
                      </span>
                    </div>

                    <details>
                      <summary>Technical Details</summary>

                      <pre>
                        {JSON.stringify(
                          check.details ?? {},
                          null,
                          2
                        )}
                      </pre>
                    </details>
                  </article>
                ))}
              </section>
            )
          )}
        </>
      )}
    </section>
  )
}

export default TestResults
