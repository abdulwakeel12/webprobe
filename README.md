# WebProbe

WebProbe is an automated website health checker that identifies website issues through HTTP requests, browser automation and structured test reporting.

## Project Objectives

- Automate website health checks.
- Implement 25 checks across 8 testing categories.
- Execute website tests asynchronously.
- Generate and store structured test results.
- Provide a dashboard for monitoring website health.

## Technology Stack

| Layer | Technology |
| --- | --- |
| Backend | Python, FastAPI |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| Database Migrations | Alembic |
| Browser Automation | Playwright |
| Message Broker | Valkey |
| Background Processing | Celery |
| Frontend | React, Vite |
| Testing | Pytest |
| Containerization | Docker |
| Version Control | Git, GitHub |
| Planned CI/CD | GitHub Actions |

## Implemented Features

- User registration and JWT authentication.
- Password hashing and protected API endpoints.
- User-owned project management with CRUD operations.
- Test run creation and execution history.
- Automated website testing engine.
- Asynchronous background processing with Celery.
- Valkey message broker.
- PostgreSQL result persistence.
- React authentication and project dashboard.
- Automatic test status polling.
- Categorized test reports with expandable technical details.

## Testing Categories

| Category | Checks |
| --- | ---: |
| HTTP Availability | 3 |
| Performance | 3 |
| JavaScript Errors | 2 |
| Network Requests | 3 |
| Responsiveness | 3 |
| Missing Resources | 4 |
| Broken Links | 2 |
| SSL and HTTPS | 5 |
| Total | 25 |

Redirect detection is retained inside HTTP status details.

## System Architecture

```text
React Dashboard
      |
      | REST API / JWT
      v
FastAPI Backend
      |
      +---- PostgreSQL
      |
      v
Valkey Message Broker
      |
      v
Celery Worker
      |
      +---- HTTP Website Checks
      +---- Playwright Browser Checks
      +---- TLS/HTTPS Checks
      |
      v
PostgreSQL Test Results
```

The frontend communicates with FastAPI through REST APIs.
FastAPI queues background tasks through Valkey.
Celery executes website checks and stores results in PostgreSQL.
React polls the API for updated execution status.

## Local Development

### Prerequisites

- Python 3.11
- Docker with Docker Compose
- Git

### Backend Setup

Create and activate a virtual environment on Windows:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Create the local environment configuration:

```powershell
Copy-Item .env.example .env
```

Review the environment variables before starting the application.

### Start Infrastructure

```powershell
docker compose up -d --build postgres valkey worker
```

Apply database migrations:

```powershell
python -m alembic upgrade head
```

### Start Backend

```powershell
python -m uvicorn backend.app.main:app --reload
```

### Start Frontend

In another terminal:

```powershell
docker compose run --rm --no-deps frontend npm ci
docker compose up -d --no-deps frontend
```

Node.js and frontend dependencies run inside Docker.
No global Node.js installation is required.

### Application URLs

| Service | URL |
| --- | --- |
| React Dashboard | http://localhost:5173 |
| FastAPI Backend | http://127.0.0.1:8000 |
| Swagger Documentation | http://127.0.0.1:8000/docs |
| Health Endpoint | http://127.0.0.1:8000/health |

## Test Execution Lifecycle

```text
Pending -> Queued -> Running -> Completed / Failed
```

Create a test run:

POST /projects/{project_id}/test-runs

Execute a test run:

POST /test-runs/{run_id}/execute

The execution endpoint returns HTTP 202 Accepted.

Retrieve test history:

GET /projects/{project_id}/test-runs

Retrieve test status and results:

GET /test-runs/{run_id}

The frontend polls test history approximately every two seconds while a run is active.

## Test Result Statuses

- Passed
- Failed
- Warning
- Skipped
- Error

A completed test run does not mean every website check passed.

## Automated Testing

Install Chromium inside the project environment when needed:

```powershell
$env:PLAYWRIGHT_BROWSERS_PATH = "0"
python -m playwright install chromium
```

Configure the isolated test database before running backend tests.

```powershell
python -m pytest -q
```

Latest verified backend result: 122 passing tests.

Frontend verification:

```powershell
docker compose exec frontend npm run lint
docker compose exec frontend npm run build
```

The frontend has also been manually verified for test execution and result rendering.

## Security and Limitations

- This application is a controlled local prototype.
- Only https://example.com is accepted for test execution.
- External link checks are skipped under the controlled-target policy.
- Internal link probes are capped at 10.
- Browser requests are capped at 50.
- Browser redirects are blocked.
- Layout checks measure horizontal overflow, not visual correctness.
- Performance thresholds are project heuristics.
- Browser and TLS failures may produce error or skipped results.
- Atomic status updates prevent duplicate execution of the same run.
- Broker connection failures return HTTP 503.
- Database commits and broker publication are not atomic together.
- Crashes or ambiguous delivery may require manual recovery.
- Automatic crash recovery and transactional outbox are not implemented.
- Frontend authentication tokens are held in memory.
- This is not production-grade SSRF isolation.
- Do not expose the application to untrusted users.

## Development Status

Phase 11: React Frontend and Dashboard implemented.

The application supports local end-to-end website testing, asynchronous execution and structured result reporting.

## Deployment

Local development using Docker and a Python virtual environment.

No paid APIs or cloud hosting are required.
