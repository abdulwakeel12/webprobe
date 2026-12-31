
# WebProbe — Automated Website Testing Platform

[![WebProbe CI](https://github.com/abdulwakeel12/webprobe/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/abdulwakeel12/webprobe/actions/workflows/ci.yml)

## Project Demo

[![Watch WebProbe Demo](https://img.youtube.com/vi/AiXXLKR7_Is/hqdefault.jpg)](https://www.youtube.com/watch?v=AiXXLKR7_Is)

[Watch Full Demo on YouTube](https://www.youtube.com/watch?v=AiXXLKR7_Is)

## Overview

WebProbe is an automated website health testing platform developed as a backend engineering internship project. It performs real website checks using HTTP requests, browser automation and asynchronous background processing.

The application runs locally using Docker, without paid APIs or cloud hosting.

## Key Features

- 25 automated website checks across 8 categories.
- Secure user registration and JWT authentication.
- Website project creation, editing and deletion.
- Asynchronous website testing using Celery and Valkey.
- Categorized test reports with technical details.
- Latest test report management.
- User account deletion.
- Docker-based deployment.
- Automated testing and GitHub Actions CI.

## Technology Stack

| Layer | Technology |
|---|---|
| Backend | Python, FastAPI, Uvicorn |
| Frontend | React, Vite, Nginx |
| Database | PostgreSQL, SQLAlchemy, Alembic |
| Authentication | JWT, Argon2 |
| Website Testing | HTTPX, Playwright, Chromium |
| Background Processing | Celery, Valkey |
| Automated Testing | Pytest, ESLint |
| Containerization | Docker, Docker Compose |
| CI | GitHub Actions |

## System Architecture

```mermaid
flowchart TD
    U[User] --> F[React / Nginx]
    F --> A[FastAPI]
    A --> P[(PostgreSQL)]
    A --> V[(Valkey)]
    V --> C[Celery Worker]
    C --> W[Target Website]
    C --> P
    M[Alembic Migrations] --> P
```

## Website Testing Categories

| Category | Checks |
|---|---:|
| HTTP Availability | 3 |
| Performance | 3 |
| JavaScript Errors | 2 |
| Network Requests | 3 |
| Responsiveness | 3 |
| Missing Resources | 4 |
| Broken Links | 2 |
| SSL and HTTPS | 5 |
| **Total** | **25** |

## Getting Started

### 1. Prerequisites

- Git
- Docker with Docker Compose

Ensure Docker is running. Python and Node.js are not required on the host machine.

### 2. Clone the Repository

```bash
git clone https://github.com/abdulwakeel12/webprobe.git
cd webprobe
```

### 3. Configure Environment Variables

Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

Linux or macOS:

```bash
cp .env.example .env
```

Open `.env` and configure a strong `POSTGRES_PASSWORD` and a securely generated `JWT_SECRET_KEY`.

Keep the remaining configuration from `.env.example`.

Never commit `.env` to GitHub.

### 4. Build and Start

```bash
docker compose build backend worker frontend
docker compose up -d --wait
```

The first build may take several minutes. Database migrations are applied automatically.

### 5. Verify Containers

```bash
docker compose ps
```

### 6. Access WebProbe

| Service | URL |
|---|---|
| Web Application | http://localhost:5173 |
| Backend API | http://localhost:8000 |
| Swagger API Documentation | http://localhost:8000/docs |
| Backend Health | http://localhost:8000/health |
| Database Health | http://localhost:8000/health/db |

## How to Use

1. Open http://localhost:5173.
2. Register an account and sign in.
3. Open **Create Project**.
4. Enter a project name and public website URL.
5. Open **My Project** and click **Run Test**.
6. Wait for the background testing process to complete.
7. Open **Test Results** and click **Show Results**.

Users can edit or delete projects, repeat website tests and delete their accounts.

The latest completed report is retained for each project.

## Testing Modes

| Mode | Eligible Checks |
|---|---:|
| Standard Testing | 9 |
| Full Testing | 25 |

Standard mode supports eligible public HTTP/HTTPS websites.

Full browser testing is restricted to:

- https://example.com
- https://www.python.org

Every completed report includes 25 check results, including skipped checks.

## Testing and Verification

| Verification | Result |
|---|---|
| Backend automated tests | 191 passed |
| Frontend linting | Passed |
| Frontend production build | Passed |
| GitHub Actions CI | Passed |
| Docker integration | Passed |
| End-to-end functionality | Verified |

## Docker Management

View application logs:

```bash
docker compose logs -f worker
```

Stop the application:

```bash
docker compose stop
```

Restart the application:

```bash
docker compose up -d --wait
```

Remove containers while retaining stored data:

```bash
docker compose down
```

Warning: `docker compose down -v` deletes stored volume data.

## Security and Limitations

- Private, loopback and non-public website targets are blocked.
- SSRF safeguards are implemented for public website testing.
- Browser automation is restricted to trusted demo websites.
- External link checks are skipped under the current security policy.
- Website checks may produce warnings, failures, errors or skipped results.
- Test only websites you are authorized to assess.
- WebProbe is an academic prototype, not a production-grade security scanner.
- Do not expose the application directly to the public internet.

## Project Status

Completed and verified as a backend engineering internship project.

No paid APIs, subscriptions or cloud hosting are required.
