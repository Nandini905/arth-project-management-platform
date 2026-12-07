# Orbit | ARTH Project Management Platform

Orbit is a lightweight project and task management application for teams. It supports project ownership, shared project membership, task assignment, searchable task lists, drag-and-drop Kanban, attachments, activity history, live updates and user-specific dashboard statistics.

## Run with Docker

Install Docker Engine/Desktop with Compose v2. From the repository root:

```bash
cp .env.example .env
docker compose up --build
```

The environment file is optional for the default Compose setup.

- Application: http://localhost:8080
- Swagger: http://localhost:8080/docs
- ReDoc: http://localhost:8080/redoc
- OpenAPI: http://localhost:8080/openapi.json
- Postman: [docs/postman_collection.json](docs/postman_collection.json)
- Local email inbox: http://localhost:8025

The credential initialization service generates random database and JWT secrets on its first run. PostgreSQL waits for those credentials, the backend waits for healthy PostgreSQL and Redis and applies Alembic migrations, and Nginx and the email worker wait for the backend. Named volumes preserve the database and generated credentials between restarts. The web and Mailpit ports are bound to localhost. Register two accounts to try project sharing.

## Architecture

```mermaid
flowchart TD
  A[React and Tailwind] --> B[Nginx or Vite proxy]
  B --> C[FastAPI routers]
  C --> D[JWT dependency]
  C --> E[PBAC policy engine]
  C --> F[Domain services]
  E --> G[SQLAlchemy sessions]
  F --> G
  G --> H[(PostgreSQL)]
  I[Alembic] --> H
  H --> W[Email worker]
  W --> M[SMTP / Mailpit]
  C --> R[(Redis)]
  B --> L[WebSocket updates]
  L --> G
```

| Layer | Technology and purpose |
|---|---|
| Backend | Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2 declarative models |
| Database | PostgreSQL 16, versioned Alembic migrations and transactions |
| Authentication | Argon2id password hashes, expiring PyJWT access tokens and rotating refresh sessions |
| Client | React 18, React Router, Vite, Axios, Tailwind CSS and Lucide icons |
| Testing | Pytest and FastAPI TestClient, plus a Compose smoke workflow |
| Deployment | Docker Compose and Nginx with same-origin API forwarding |
| Notifications and caching | PostgreSQL outbox worker, SMTP/Mailpit, Redis |

The backend separates configuration, database access, ORM models, input schemas, routes, domain services and the authorization registry. Routers authenticate and load resources, then call the authorization engine before invoking mutations. Database sessions are request-scoped and close even when an operation raises an error. Services commit related writes together. PostgreSQL row locks serialize writes inside one project, including membership changes and task assignment.

### Database relationships

```mermaid
erDiagram
    USER ||--o{ PROJECT : owns
    USER ||--o{ PROJECT_MEMBER : joins
    PROJECT ||--o{ PROJECT_MEMBER : contains
    PROJECT ||--o{ TASK : contains
    USER ||--o{ TASK : creates
    USER o|--o{ TASK : assigned
```

| Table | Important columns and constraints |
|---|---|
| users | Integer primary key, unique indexed normalized email, Argon2id hash, timestamps |
| projects | Integer primary key, indexed owner FK, name, description, timestamps |
| project_members | Integer primary key, indexed project/user FKs, unique project/user pair, joined_at |
| tasks | Integer primary key, indexed project and assignee FKs, creator FK, title, description, native priority and status enums, indexed status/priority, nullable due date, timestamps |
| login_sessions | UUID session ID, user FK, hashed refresh token, expiry and revocation timestamp |
| audit_events | Append-only actor/project/task identifiers, action, safe details and timestamp |
| attachments | Task FK with cascade, uploader, filename, size and binary content |
| email_jobs | Recipient, subject, body, delivery state, attempts and retry timestamp |

Project deletion cascades to its membership and task records. The nullable assignee FK uses ON DELETE SET NULL. SQLite tests use enum check constraints and enable foreign keys. The initial migration explicitly creates tables, indexes and enums, and runs independently of application startup.

## Authentication and authorization

Register with a name, valid email and a password of at least eight characters containing uppercase, lowercase and a number. Login issues a signed JWT with sub, iat and exp claims plus the safe user profile. The reusable bearer dependency validates token signature and expiry and loads the user. Password hashes remain private.

The PBAC entry point is `app/authorization/policy_engine.py:authorize(user, action, resource, context=None)`. The JSON file `app/authorization/policies.json` defines actions, reasons and alternative groups of named predicates. All predicates in one group must hold, and any successful group grants the action. Only registered predicates are evaluated, and malformed conditions fail startup. The error handler returns HTTP 403. Unknown actions deny access. Project visibility is enforced in SQL queries before retrieving list, search and dashboard results.

| Action | Policy |
|---|---|
| project:view | Current member |
| project:update | Project owner |
| project:delete | Project owner |
| task:create | Current member |
| task:update | Current member who created the task or is assigned to it |
| task:delete | Project owner and task status is Todo |
| task:complete | Assignee, nonblank title, nonblank description and due date present |
| project:manage_members | Project owner |
| project:remove_member | Owner may remove another member, excluding the owner |
| task:view | Current member of the parent project |
| attachment:view | Current member of the parent project |
| attachment:manage | Current member who created the task or is assigned to it |

The frontend uses returned permission flags to display permitted controls. The backend authorizes every resource operation independently. Task edits check permissions against the existing task before applying proposed changes. Every creation or update that leaves a task Completed checks completeness; assignments are validated against the project's membership.

### Design assumptions and trade-offs

- The project creator is inserted as a member in the same transaction.
- Removing a member clears their task assignments in the same transaction. Previously completed assigned tasks return to Todo to preserve the completion requirements. The historical status remains in the activity events. A removed creator cannot edit tasks in projects they can no longer view.
- Any non-null assignee must belong to the relevant project. Invalid assignments return 422.
- Completion violations return 403, with the missing requirements described in the API response. An incomplete Todo or In Progress task is valid.
- An active project contains at least one task whose status is not Completed. Pending tasks include Todo and In Progress.
- Logout revokes the server-side session and invalidates its access and refresh tokens immediately. Each refresh rotates a cryptographically random opaque refresh token whose digest is stored in PostgreSQL. The session has a fixed maximum lifetime (14 days by default). Session storage is isolated by tab; a public production deployment should use HTTPS and consider HttpOnly cookies with CSRF protections.
- Project-level write locking trades concurrency within a single project for straightforward consistency between membership and assignment.
- The task board supports drag-and-drop status changes and dropdown controls for keyboard and touch users. The server enforces the same PBAC and completion rules for both.

### Bonus features

- **Activity and audit:** Project and task timelines read paginated audit events produced in the same transactions as mutations. Events contain actor, action and safe metadata. Project deletion preserves audit history while current membership is required to read a project timeline.
- **Attachments:** Task editors can upload and delete up to 10 files per task (5 MiB each). Project members can download authorized files as attachments. Binary content is stored in PostgreSQL and is removed when its task is deleted.
- **Notifications:** Adding members, assigning tasks and changing assigned task status queues email delivery transactionally. The worker claims pending jobs with row locks, retries with exponential backoff and marks exhausted jobs failed. SMTP delivery is at least once because a crash after a successful SMTP send can cause a retry. Default Compose uses a private Mailpit inbox; real delivery requires SMTP configuration.
- **Redis:** Dashboard results are cached for 30 seconds using a key derived from the user, current membership and scoped audit version. Membership changes and project mutations select a new cache key. Redis failures fall back to PostgreSQL.
- **WebSockets:** The browser authenticates by sending its access token after connecting to /api/live. The server rechecks the session and scoped project changes every two seconds and sends a small update signal; the client reloads affected views. This works across API replicas through PostgreSQL. Polling trades some database load for simpler durable event delivery.

## API reference

All routes below are relative to /api. Protected routes use an Authorization header with a Bearer token.

| Endpoint | Methods |
|---|---|
| /auth/register, /auth/login, /auth/logout | POST |
| /auth/me | GET |
| /auth/refresh | POST |
| /projects | GET, POST |
| /projects/{id} | GET, PUT, DELETE |
| /projects/{id}/members | GET, POST (email or user_id) |
| /projects/{id}/members/{user_id} | DELETE |
| /projects/{id}/tasks | GET, POST |
| /tasks | GET |
| /tasks/{id} | GET, PUT, PATCH, DELETE |
| /tasks/{id}/attachments | GET, POST (multipart file) |
| /tasks/{id}/attachments/{id}/download | GET |
| /tasks/{id}/attachments/{id} | DELETE |
| /projects/{id}/activity | GET (before, limit, optional task_id) |
| /audit/me | GET (own audit history, including deleted projects) |
| /live | WebSocket |
| /dashboard/stats | GET |
| /health | GET |

Task list parameters are search, status, priority, project_id, page and limit. Filters combine and limit is capped at 100. Search matches titles and descriptions case-insensitively, treating wildcard characters literally. Results include items, page, limit, total and total_pages.

Successful JSON responses use `{"success":true,"message":"Success","data":{...}}`. Errors use `{"success":false,"message":"...","errors":[...]}` where field details are relevant. Successful deletes return 204 without a body. Authentication failures return 401, policy denials 403, missing resources 404, duplicate or conflicting records 409, and invalid inputs 422. Unexpected errors use a generic message with technical information logged internally.

## Native development

Install PostgreSQL, Python 3.12 and Node 22. Create a dedicated database and database user, then supply the backend environment values (see backend/.env.example). From backend:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

In frontend:

```bash
npm ci
npm run dev
```

Vite forwards /api to the local backend on port 8000. The frontend runs at http://localhost:5173 and the native Swagger URL is http://localhost:8000/docs. Set VITE_API_BASE explicitly for another API origin and allow that frontend origin in CORS_ALLOWED_ORIGINS.

### Environment variables

| Name | Use |
|---|---|
| DATABASE_URL | SQLAlchemy URL. Compose constructs one using its generated password when empty. |
| SECRET_KEY | JWT signing key, minimum 32 bytes. Compose generates one if empty. |
| ACCESS_TOKEN_EXPIRE_MINUTES | Expiry in minutes, default 60. |
| CORS_ALLOWED_ORIGINS | JSON list of allowed frontend origins, default empty for same-origin Compose. |
| LOG_LEVEL | Application log level, default INFO. |
| VITE_API_BASE | Frontend build-time API URL, default /api. |
| APP_PORT | Published local web port, default 8080. |
| REFRESH_TOKEN_EXPIRE_DAYS | Absolute session expiry, default 14 days. |
| REDIS_URL | Optional cache service URL for native runs. Compose uses Redis automatically. |
| SMTP_HOST / SMTP_PORT | SMTP server, default Compose Mailpit and port 1025. |
| SMTP_SENDER / SMTP_USERNAME / SMTP_PASSWORD / SMTP_STARTTLS | SMTP identity, optional authentication and TLS settings. |
| MAIL_PORT | Local Mailpit inbox, default 8025. |

Real environment files are ignored by Git. For native development generate a unique secret and use a dedicated database credential. The sample files contain placeholders only.

## Verification

From backend, after installing dependencies:

```bash
python -m pytest -q app/tests
```

The tests apply actual Alembic migrations to a separate in-memory SQLite database. They verify JWT validation, rotating refresh sessions, logout invalidation, the seven mandatory policies, cross-user project and task workflows, completion, membership removal, search, filters, pagination, scoped dashboard counts, attachments, audit activity, worker processing and WebSocket updates. From frontend, run `npm ci && npm run build` to verify the production client.

For an optional browser acceptance check, build the frontend first, install Playwright using `pip install playwright` and `python -m playwright install chromium`, then run `python -m pytest -q app/tests/browser_smoke.py` from backend. The test serves the production assets and forwards API requests to the real FastAPI test client. It verifies registration, project creation, task completion and responsive navigation.

GitHub Actions installs dependencies, executes Pytest, builds the frontend and all Compose images, and runs a PostgreSQL smoke sequence through the published Nginx port. The smoke script creates disposable demonstration records.

Automated linting runs Ruff (`pip install ruff==0.14.7`, then `ruff check app alembic` from backend) and ESLint (`npm ci && npm run lint` from frontend). The CI persistence test creates disposable records, restarts only its test database and backend containers, then verifies session, project, task, attachment and audit history persistence.

See [Review Prep](docs/review-prep.md) for the five principal engineering decisions.

## Verified technical evidence

[![Verify project](https://github.com/Nandini905/arth-project-management-platform/actions/workflows/437304837/badge.svg)](https://github.com/Nandini905/arth-project-management-platform/actions/runs/47104355427)

December 3, 2026 CI: 17 backend tests passed in 3.67 s (one warning); Ruff and ESLint passed; Vite build 1.79 s, 1,697 modules, JavaScript 249.37 kB (80.20 kB gzip). Docker Compose health, PostgreSQL/Nginx smoke, Redis cache key and database restart persistence checks passed. [CI logs](https://github.com/Nandini905/arth-project-management-platform/actions/runs/47104355427). Browser E2E, production SMTP and load testing were not verified in this run.
