# Orbit | ARTH Project Management Platform

Orbit is a lightweight project and task management application for teams. It supports project ownership, shared project membership, task assignment, status transitions, searchable task lists and user-specific dashboard statistics.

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

The credential initialization service generates random database and JWT secrets on its first run. PostgreSQL waits for those credentials, the backend waits for a healthy database and applies the Alembic migration, and Nginx waits for the backend. Named volumes preserve the database and generated credentials between restarts. The web port is bound to localhost. Register two accounts to try project sharing.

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
```

| Layer | Technology and purpose |
|---|---|
| Backend | Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2 declarative models |
| Database | PostgreSQL 16, versioned Alembic migrations and transactions |
| Authentication | Argon2id password hashes and expiring PyJWT access tokens |
| Client | React 18, React Router, Vite, Axios, Tailwind CSS and Lucide icons |
| Testing | Pytest and FastAPI TestClient, plus a Compose smoke workflow |
| Deployment | Docker Compose and Nginx with same-origin API forwarding |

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

Project deletion cascades to its membership and task records. The nullable assignee FK uses ON DELETE SET NULL. SQLite tests use enum check constraints and enable foreign keys. The initial migration explicitly creates tables, indexes and enums, and runs independently of application startup.

## Authentication and authorization

Register with a name, valid email and a password of at least eight characters containing uppercase, lowercase and a number. Login issues a signed JWT with sub, iat and exp claims plus the safe user profile. The reusable bearer dependency validates token signature and expiry and loads the user. Password hashes remain private.

The PBAC entry point is `app/authorization/policy_engine.py:authorize(user, action, resource, context=None)`. It looks up the requested action, evaluates the corresponding resource predicate and raises a dedicated authorization error with a safe reason when access is denied. The error handler returns HTTP 403. Unknown actions deny access. Project visibility is enforced in SQL queries before retrieving list, search and dashboard results.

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

The frontend uses returned permission flags to display permitted controls. The backend authorizes every resource operation independently. Task edits check permissions against the existing task before applying the proposed changes. Creation or an explicit status update to Completed checks completeness; the assignment is also validated against the project's membership.

### Design assumptions and trade-offs

- The project creator is inserted as a member in the same transaction.
- Removing a member clears their task assignments in the same transaction. Completed tasks retain their status as historical records. A removed creator cannot edit tasks in projects they can no longer view.
- Any non-null assignee must belong to the relevant project. Invalid assignments return 422.
- Completion violations return 403, with the missing requirements described in the API response. An incomplete Todo or In Progress task is valid.
- An active project contains at least one task whose status is not Completed. Pending tasks include Todo and In Progress.
- Logout is stateless. The frontend clears its session-storage token after calling the logout endpoint. The issued token can remain valid until its configured expiry (60 minutes by default). Session storage is isolated by tab; a public production deployment should use HTTPS and consider HttpOnly cookies with CSRF protections.
- Project-level write locking trades concurrency within a single project for straightforward consistency between membership and assignment.
- Status changes use a dropdown. GitHub Actions is the selected bonus. The project does not introduce policy configuration, refresh tokens or drag-and-drop.

## API reference

All routes below are relative to /api. Protected routes use an Authorization header with a Bearer token.

| Endpoint | Methods |
|---|---|
| /auth/register, /auth/login, /auth/logout | POST |
| /auth/me | GET |
| /projects | GET, POST |
| /projects/{id} | GET, PUT, DELETE |
| /projects/{id}/members | GET, POST (email or user_id) |
| /projects/{id}/members/{user_id} | DELETE |
| /projects/{id}/tasks | GET, POST |
| /tasks | GET |
| /tasks/{id} | GET, PUT, PATCH, DELETE |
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

Real environment files are ignored by Git. For native development generate a unique secret and use a dedicated database credential. The sample files contain placeholders only.

## Verification

From backend, after installing dependencies:

```bash
python -m pytest -q app/tests
```

The tests apply the actual Alembic migration to a separate in-memory SQLite database. They verify JWT validation, the seven mandatory policies, cross-user project and task workflows, completion, membership removal, search, filters, pagination and scoped dashboard counts. From frontend, run `npm ci && npm run build` to verify the production client.

For an optional browser acceptance check, build the frontend first, install Playwright using `pip install playwright` and `python -m playwright install chromium`, then run `python -m pytest -q app/tests/browser_smoke.py` from backend. The test serves the production assets and forwards API requests to the real FastAPI test client. It verifies registration, project creation, task completion and responsive navigation.

GitHub Actions installs dependencies, executes Pytest, builds the frontend and all Compose images, and runs a PostgreSQL smoke sequence through the published Nginx port. The smoke script creates disposable demonstration records.

See [Review Prep](docs/review-prep.md) for the five principal engineering decisions.
