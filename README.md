# WebProbe — Automated Website Health Checker
[![WebProbe CI](https://github.com/abdulwakeel12/webprobe/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/abdulwakeel12/webprobe/actions/workflows/ci.yml)

WebProbe is a full-stack automated website health checker that identifies website issues through HTTP requests, browser automation, asynchronous background processing and structured test reporting.

The project was developed as a backend engineering internship project to demonstrate REST API development, database management, authentication, distributed task processing, automated testing and containerized application deployment.

## Project Highlights

| Metric | Value |
| --- | --- |
| Automated website checks | 25 |
| Testing categories | 8 |
| Passing backend tests | 175 |
| Application database tables | 4 |
| Docker Compose services | 6 |
| Paid APIs required | None |
| Deployment environment | Local |

## Features

- User registration and JWT-based authentication.
- Secure password hashing and protected API endpoints.
- User-owned website project management.
- Create, retrieve, update and delete projects.
- Automated website health checks.
- HTTP and Playwright browser-based testing.
- Asynchronous execution using Celery and Valkey.
- Persistent test execution history.
- Categorized test reports with expandable technical details.
- Automatic test status polling.
- Authentication session restoration after page refresh.
- PostgreSQL database persistence.
- Automatic database migrations.
- Docker-based local deployment.
- Interactive API documentation through Swagger UI.

## Technology Stack

| Layer | Technology |
| --- | --- |
| Programming Language | Python 3.11 |
| Backend Framework | FastAPI |
| ASGI Server | Uvicorn |
| Database | PostgreSQL 17 |
| ORM | SQLAlchemy |
| Database Migrations | Alembic |
| Authentication | JWT, Argon2 |
| HTTP Client | HTTPX |
| Browser Automation | Playwright, Chromium |
| Message Broker | Valkey 8 |
| Background Processing | Celery |
| Frontend | React, Vite |
| Web Server | Nginx |
| Backend Testing | Pytest |
| Frontend Linting | ESLint |
| Containerization | Docker, Docker Compose |
| Version Control | Git, GitHub |
| Continuous Integration | GitHub Actions |

## Testing Categories

| Category | Number of Checks |
| --- | ---: |
| HTTP Availability | 3 |
| Performance | 3 |
| JavaScript Errors | 2 |
| Network Requests | 3 |
| Responsiveness | 3 |
| Missing Resources | 4 |
| Broken Links | 2 |
| SSL and HTTPS | 5 |
| **Total** | **25** |

Redirect detection is retained inside HTTP status details.

## System Architecture

```mermaid
flowchart TD
    U[User Browser] --> N[Nginx / React Dashboard]
    N -->|REST API / JWT| A[FastAPI Backend]
    A -->|Read and Write| P[(PostgreSQL)]
    A -->|Publish Task| V[(Valkey Message Broker)]
    V -->|Deliver Task| C[Celery Worker]
    C --> H[HTTP Website Checks]
    C --> B[Playwright Browser Checks]
    C --> T[TLS and HTTPS Checks]
    H --> W[Target Website]
    B --> W
    T --> W
    C -->|Store Results| P
    M[Alembic Migration Service] -->|Initialize Schema| P
    M -.->|Startup Dependency| A
    M -.->|Startup Dependency| C
```

### Architecture Workflow

1. The user interacts with the React dashboard served by Nginx.
2. Nginx forwards API requests to the FastAPI backend.
3. FastAPI authenticates users and manages application records.
4. FastAPI validates the public target URL before publishing execution requests to Valkey.
5. Celery workers consume queued tasks, revalidate target URLs and execute eligible website checks.
6. Test results are stored in PostgreSQL.
7. The frontend polls the API to retrieve updated execution status and results.

## Docker Services

| Service | Responsibility |
| --- | --- |
| postgres | Persistent relational database |
| valkey | Background task message broker |
| migrate | Automatic database schema migrations |
| backend | FastAPI REST API |
| worker | Asynchronous website testing |
| frontend | Nginx and compiled React application |

The migration service runs during startup and exits after successfully applying database migrations.

## Getting Started

### 1. Prerequisites

Install the following tools:

- Git
- Docker with Docker Compose

Docker Desktop can be used on Windows.

Python and Node.js do not need to be installed globally to run the containerized application.

Ensure Docker is running before continuing.

### 2. Clone the Repository

```powershell
git clone https://github.com/abdulwakeel12/webprobe.git
cd webprobe
```

### 3. Configure Environment Variables

Create a local environment configuration file.

Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

Linux or macOS:

```bash
cp .env.example .env
```

Open `.env` and configure the following variables:

```env
POSTGRES_PASSWORD=your_secure_database_password
JWT_SECRET_KEY=replace_with_secure_random_key
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
CELERY_BROKER_URL=redis://127.0.0.1:6379/0
POSTGRES_HOST=127.0.0.1
```

Replace the example database password and JWT secret with strong, unique values.

The Docker Compose configuration overrides database and broker host settings for container-to-container communication.

Never commit the actual `.env` file to GitHub.

### 4. Build Docker Images

```bash
docker compose build backend worker frontend
```

The initial build may take several minutes because it installs Python dependencies, Chromium, frontend dependencies and other required packages.

The backend image is also reused by the database migration service.

### 5. Start WebProbe

```bash
docker compose up -d --wait
```

Docker Compose starts the database, message broker, migration service, backend, worker and frontend.

### 6. Verify Application Status

```bash
docker compose ps
```

Check all containers, including the completed migration service:

```bash
docker compose ps -a
```

The migration container should exit successfully with exit code 0.

### 7. Access the Application

| Service | URL |
| --- | --- |
| WebProbe Dashboard | http://localhost:5173 |
| FastAPI Backend | http://127.0.0.1:8000 |
| Swagger API Documentation | http://127.0.0.1:8000/docs |
| Backend Health | http://127.0.0.1:8000/health |
| Database Health | http://127.0.0.1:8000/health/db |
| Frontend API Health | http://localhost:5173/api/health |

## How to Use WebProbe

### Step 1 — Register an Account

1. Open http://localhost:5173.
2. Select the registration option.
3. Enter the required account details.
4. Create your account.

### Step 2 — Sign In

Enter your registered email and password to access the dashboard.

Authentication is managed using JWT access tokens.

The session is restored after a page refresh while the token remains valid and available in the browser session.

### Step 3 — Create a Website Project

1. Open the project dashboard.
2. Create a new project.
3. Enter a project name.
4. Enter a public HTTP or HTTPS website URL, for example:

```text
https://example.com
```

5. Save the project.

Public targets are validated before execution. Standard mode provides 9 HTTP and TLS checks; full mode enables 16 additional browser checks only for `https://example.com` and `https://www.python.org` (with or without a trailing slash). Every completed run reports 25 checks, including skipped checks. Test only websites you are authorized to assess.

### Step 4 — Execute Website Tests

1. Open the created project.
2. Create and execute a test run using the dashboard.
3. Wait for the background worker to complete the checks.

The application updates the test execution status automatically.

### Step 5 — View Test Reports

Open a completed test run to review:

- Overall execution status.
- Individual website check results.
- Testing categories.
- Passed, failed and warning results.
- Skipped checks and execution errors.
- Expandable technical details.

### Step 6 — Review Test History

Previous test runs remain stored in PostgreSQL and can be accessed through the project dashboard.

Users can also update or delete their own projects.

### Step 7 — Sign Out

Use the logout option to clear the current browser authentication session.

## API Documentation

Interactive API documentation is available at:

http://127.0.0.1:8000/docs

### Authentication

| Method | Endpoint | Description |
| --- | --- | --- |
| POST | /auth/register | Register a user |
| POST | /auth/login | Authenticate a user |
| GET | /auth/me | Retrieve authenticated user |

### Project Management

| Method | Endpoint | Description |
| --- | --- | --- |
| POST | /projects | Create project |
| GET | /projects | List user projects |
| GET | /projects/{project_id} | Retrieve project |
| PATCH | /projects/{project_id} | Update project |
| DELETE | /projects/{project_id} | Delete project |

### Test Run Management

| Method | Endpoint | Description |
| --- | --- | --- |
| POST | /projects/{project_id}/test-runs | Create test run |
| GET | /projects/{project_id}/test-runs | Retrieve test history |
| POST | /test-runs/{run_id}/execute | Queue test execution |
| GET | /test-runs/{run_id} | Retrieve status and results |

### Health Monitoring

| Method | Endpoint | Description |
| --- | --- | --- |
| GET | /health | Application health |
| GET | /health/db | Database connectivity |

Protected endpoints require authentication.

## Database Design

```mermaid
erDiagram
    USERS ||--o{ PROJECTS : owns
    PROJECTS ||--o{ TEST_RUNS : contains
    TEST_RUNS ||--o{ TEST_RESULTS : produces
```

| Table | Responsibility |
| --- | --- |
| users | User accounts and authentication information |
| projects | User-owned website projects |
| test_runs | Website test execution records |
| test_results | Individual website check results |
| alembic_version | Database migration revision tracking |

Alembic manages database schema changes through version-controlled migrations.

## Test Execution Lifecycle

```mermaid
stateDiagram-v2
    [*] --> Pending
    Pending --> Queued
    Queued --> Running
    Running --> Completed
    Running --> Failed
```

The execution endpoint returns HTTP 202 Accepted when a test execution request is successfully accepted for background processing.

The frontend polls test history approximately every two seconds while a run is active.

### Individual Check Statuses

| Status | Meaning |
| --- | --- |
| Passed | Check met its expected condition |
| Failed | Check did not meet its expected condition |
| Warning | Potential website issue detected |
| Skipped | Check was not performed |
| Error | Check encountered an execution error |

A completed test run does not mean that every individual website check passed.

## Local Backend Development

For developers who want to run Python directly instead of using the backend container, Python 3.11 is required.

Create and activate an isolated virtual environment on Windows:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Stop the containerized backend and frontend before running a host-based backend to avoid port conflicts.

```bash
docker compose stop frontend backend
docker compose up -d postgres valkey
```

Apply database migrations:

```bash
python -m alembic upgrade head
```

Start the development server:

```bash
python -m uvicorn backend.app.main:app --reload
```

Background test execution also requires a running Celery worker.

To return to the fully containerized deployment, stop the host-based development server and run:

```bash
docker compose up -d --wait
```

## Automated Testing

### Backend Tests

Activate the project virtual environment and install the project dependencies.

Install Chromium inside the project environment when required:

```powershell
$env:PLAYWRIGHT_BROWSERS_PATH = "0"
python -m playwright install chromium
```

Configure a separate PostgreSQL test database named `webprobe_test` before running the backend test suite.

Never use the main application database for destructive automated tests.

Run:

```bash
python -m pytest -q
```

Latest verified result:

```text
175 passed in 31.48s
```

### Frontend Linting

Run the frontend linting tools inside an isolated Node.js container.

Windows PowerShell:

```powershell
docker run --rm --mount "type=bind,source=$($PWD.Path)\frontend,target=/app" --mount "type=volume,target=/app/node_modules" -w /app node:22-bookworm-slim sh -c "npm ci && npm run lint"
```

Phase 13 verified result: ESLint completed without reported errors. Phase 14 lint verification is pending CI.

### Frontend Production Build

```bash
docker compose build frontend
```

The Docker build compiles the React application and packages the generated static files into an Nginx image.

### Verification Summary

| Verification | Result |
| --- | --- |
| Backend automated tests | 175 passed |
| Frontend linting | Passed in Phase 13; Phase 14 CI pending |
| Frontend production build | Passed |
| Backend connectivity | Passed |
| Database connectivity | Passed |
| Celery and Valkey communication | Passed |
| Authentication session restoration | Passed |
| End-to-end website testing | Passed |
| Docker container recreation | Passed |
| Database persistence | Passed |
| Fresh database migrations | Passed in earlier integration testing |
| Phase 14 public target integration | Example, Python and Google completed; localhost rejected |

## Docker Management

### View Running Containers

```bash
docker compose ps
```

### View Application Logs

```bash
docker compose logs backend
docker compose logs worker
docker compose logs frontend
docker compose logs migrate
```

### Follow Worker Logs

```bash
docker compose logs -f worker
```

### Stop Application Services

```bash
docker compose stop
```

### Start Application Services

```bash
docker compose up -d --wait
```

### Rebuild After Source Code Changes

```bash
docker compose build backend worker frontend
docker compose up -d --wait
```

### Rebuild Only the Frontend

```bash
docker compose build frontend
docker compose up -d --no-deps --wait frontend
```

### Remove Containers Without Deleting Stored Data

```bash
docker compose down
```

PostgreSQL and Valkey data are stored in Docker named volumes.

**Warning:** Running `docker compose down -v` removes the project's named volumes and may permanently delete stored application data.

## Troubleshooting

| Issue | Suggested Solution |
| --- | --- |
| Docker is not running | Start Docker Desktop |
| Missing environment variables | Create and configure `.env` |
| Migration service cannot find image | Build backend image first |
| Port already in use | Stop the conflicting local process |
| Database connection failure | Check PostgreSQL status and logs |
| Test remains queued | Check Celery worker and Valkey logs |
| Frontend changes are not visible | Rebuild and recreate frontend |
| API unavailable after backend recreation | Restart frontend if necessary |
| Authentication token expired | Sign in again |

## Security and Limitations

- WebProbe is a controlled local prototype.
- Public HTTP/HTTPS targets are supported on standard web ports (80 and 443). URL credentials and non-public resolved IP addresses are rejected.
- URL validation runs at API submission and again in the worker. HTTP requests use validated IP addresses with the original Host header and TLS server name; automatic redirects and environment proxies are disabled.
- Browser checks are limited to the two exact trusted HTTPS demo targets described above. Other targets receive 16 skipped browser results.
- Browser request interception is not a network sandbox; the worker shares the local Docker network.
- DNS resolution is synchronous; production-grade timeout and rate controls are not implemented.
- Browser requests are limited to GET, with a 5 MiB decoded response body cap; WebSockets and service workers are blocked.
- Browser interception can affect measured performance and page behavior. HTTP-to-HTTPS redirect validation requires a same-host HTTPS destination.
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
- Crashes or ambiguous task delivery may require manual recovery.
- Automatic crash recovery and transactional outbox are not implemented.
- Authentication tokens are stored in browser sessionStorage and are accessible to JavaScript.
- Logging out clears the browser token but does not revoke an already issued JWT.
- SQLAlchemy connection pre-ping helps recover stale database connections but does not recover interrupted transactions.
- This is not production-grade SSRF isolation.
- A complete clean installation on another computer has not been independently verified.
- Do not expose the application to untrusted users or the public internet.

## Project Documentation

A detailed PDF project report is planned for the final project documentation.

It will cover:

- Project objectives and requirements.
- System architecture.
- Database design.
- REST API implementation.
- Website testing engine.
- Asynchronous background processing.
- Frontend dashboard.
- Docker deployment.
- Automated testing and verification.
- Application screenshots.
- Limitations and learning outcomes.

## Future Improvements

- Stronger website target validation and network isolation.
- Improved background task recovery.
- Production-grade authentication and session management.
- Expanded automated frontend testing.
- Additional website testing capabilities.

## Development Status

Phase 14 — Public Website Testing and URL Security. Local implementation and integration verified; Phase 14 CI verification pending.

The application supports local end-to-end website testing, asynchronous execution, structured result reporting and containerized deployment.

## Project Purpose

WebProbe demonstrates practical backend engineering concepts through a complete, locally deployed website testing application.

No paid APIs or cloud hosting are required.


## Continuous Integration

WebProbe uses GitHub Actions to automatically verify backend and frontend changes.

### Workflow Triggers

- Pushes to the main branch.
- Pull requests targeting the main branch.
- Manual workflow execution.

### Backend Verification

- Ubuntu 24.04 runner.
- Python 3.11.9.
- PostgreSQL 17 service container.
- Isolated webprobe_test database.
- Pytest automated backend suite (175 tests passed locally; Phase 14 CI verification pending).

### Frontend Verification

- Node.js 22.
- Reproducible dependency installation using npm ci.
- ESLint static code analysis.
- Vite production build.

### CI Architecture

Both jobs execute independently in isolated environments.

CI failure detection was verified using an intentional failing test on a temporary branch. The experimental branch was subsequently removed without merging it into main.

Workflow configuration: `.github/workflows/ci.yml`


### Current CI Scope

- Automated backend testing.
- Frontend linting and build verification.
- Pull request verification.
- Automated CI status reporting.

Branch protection, live infrastructure integration testing and automated deployment are outside the current CI scope.
