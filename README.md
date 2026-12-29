# WebProbe

WebProbe is an automated website health checker designed to identify website issues through automated testing.

## Project Objectives

- Automate website health checks.
- Implement 8 testing categories and 25 planned checks.
- Generate structured test results.
- Provide a dashboard for monitoring website health.

## Technology Stack

- Backend: Python, FastAPI
- Database: PostgreSQL
- ORM: SQLAlchemy
- Database Migrations: Alembic
- Browser Automation: Playwright
- Message Broker: Redis/Valkey
- Background Processing: Celery
- Frontend: React
- Testing: Pytest
- Containerization: Docker
- CI/CD: GitHub Actions

## Development Status

Under active development.

## Deployment

Local deployment using Docker.

## Phase 8 testing engine

25 planned result records per run: HTTP availability (3), links (2), performance (3), JavaScript (2), network (3), responsiveness (3), missing resources (4), TLS/HTTPS (5). Redirect detection is retained inside HTTP status details.

Install Chromium inside the project environment using `python -m playwright install chromium` (set PLAYWRIGHT_BROWSERS_PATH=0 for a package-local browser). Run `python -m pytest -x -q`.

Controlled prototype: only https://example.com is accepted; external links are reported as skipped, internal probes capped at 10, browser requests capped at 50, redirects blocked in browser. Layout checks measure horizontal overflow, not visual correctness. Timing thresholds are project heuristics. Browser and TLS failures may produce error/skipped results. This is not production SSRF isolation; do not expose to untrusted users.

## Phase 10 — Background task processing

Start infrastructure: `docker compose up -d --build`.
Apply migrations: `python -m alembic upgrade head`.
Start API: `python -m uvicorn backend.app.main:app --reload`.

POST `/test-runs/{run_id}/execute` returns HTTP 202; poll GET `/test-runs/{run_id}` for results. Lifecycle: pending → queued → running → completed / failed. Valkey brokers tasks; PostgreSQL stores results. Atomic status updates prevent duplicate execution. Broker connection failures return HTTP 503. Run `python -m pytest -q` for isolated database tests with mocked publishing.

Limitations: only example.com is allowed. Database commits and broker publication are not atomic together; crashes or ambiguous delivery can leave queued/running runs requiring manual recovery. No automatic crash recovery or transactional outbox is implemented.
