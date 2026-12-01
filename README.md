# Fieldwork | ARTH Project Management Platform

Fieldwork gives small teams a shared project workspace. Members can track tasks, assign work, filter by priority and status, and see project-level progress. Each operation is authorized against the current user, project membership and task state.

![Project dashboard](docs/screenshots/dashboard.png)

## Start the application

With Docker Engine and Compose v2 installed, run this from the repository root:

```sh
docker compose up --build
```

Open **http://localhost:8080**. Register two accounts, sign in as the first, create a project and add the second account by email. The UI supports project settings, member management, task creation, edits and status transitions. The Swagger UI is at **http://localhost:8080/docs**, ReDoc at **/redoc** and the JSON schema at **/openapi.json**. The same schema is included at [docs/openapi.json](docs/openapi.json) for offline review or Postman import.

Compose starts PostgreSQL, waits for readiness, applies the Alembic migration, waits for the API, then starts Nginx. Database records and the generated JWT key use separate named volumes. Only the web service publishes a port, bound to loopback. Keep the volumes when stopping the stack to retain data. The default database password is for local review. For a shared deployment supply your own secrets, HTTPS and backups.

## Architecture and choices

| Layer | Responsibility and rationale |
|---|---|
| React, React Router, Vite | Protected routes, shared forms, dashboard, project and task views. A static SPA suits the authenticated workspace. Native fetch handles JSON, bearer tokens, cancellation and expired sessions. |
| Nginx | Serves the frontend and proxies same-origin API and documentation requests. Deep links work after a refresh. |
| FastAPI and Pydantic | Validate request bodies and query parameters, inject sessions and authenticated users, publish typed OpenAPI operations. |
| SQLAlchemy Core, PostgreSQL and Alembic | Parameterized queries, explicit constraints, transactions and versioned schema changes. PostgreSQL locks serialize writes within one project. |
| Argon2id and signed JWTs | Password hashing and verification, expiring access tokens and per-login revocation. |
| Standard-library unittest and Playwright | API and policy regressions plus a real-browser two-user acceptance scenario. |

A request reaches the router, which resolves the current session. Project-scoped helpers load the resource, call the policy engine and perform validation. Writes commit together. An error rolls back the pending transaction when the session closes. List and dashboard queries share the membership restriction. Error handlers return safe messages, and Uvicorn provides request logs.

### Relational schema

| Table | Relationships and constraints |
|---|---|
| users | Unique normalized email, password hash and timestamps. |
| projects | One owner in users. Creation inserts the project and owner membership atomically. |
| project_members | Composite primary key on project and user prevents duplicate membership. Reverse index serves user-scoped listings. |
| tasks | References project, creator and optional assignee. Checks constrain status, priority and completed-task fields. Project/status/priority and assignee indexes support task views. |
| login_sessions | A unique token ID references its user and expiration. Logout deletes that session. Subsequent logins prune expired rows. |

Projects have many tasks and memberships. Deleting a project cascades to both. The service enforces same-project assignment while holding a project row lock. A member with assigned tasks must have them reassigned first, including completed tasks. Creator attribution survives removal. Former members lose project access immediately. The owner cannot be removed.

### Central authorization

The resource policies live in **backend/app/policies.json** and the evaluator in **backend/app/policy.py**. Each action lists alternative groups of facts. All facts within one group must hold. An unknown action is denied. Task editing is checked against the original record before new values are applied. Completion is checked against the proposed final state, including creation directly as Completed.

| Operation | Allow when |
|---|---|
| View project and tasks | Requester is a current project member. |
| Update project | Requester is its owner and member. |
| Delete project | Requester is its owner and member. |
| Create task | Requester is a current member. |
| Update task | Requester is a member and is the existing creator or assignee. |
| Delete task | Requester is the project owner and the task is Todo. |
| Complete task | Authorized creator or editor supplies a member assignee, nonblank title and nonblank description. |

Membership management follows the project ownership rule. The API reports edit/delete capabilities to the client and independently enforces them on writes.

### REST API

All paths below are relative to **/api**. Protected operations accept an HTTP bearer access token. In Swagger, register, log in and paste the returned access token into **Authorize**.

| Path | Methods and purpose |
|---|---|
| /auth/register, /auth/login, /auth/logout | POST to create an account, start a token session or revoke it. |
| /auth/me | GET the authenticated user. |
| /projects | GET accessible project cards or POST a new project. |
| /projects/{pid} | GET, PUT or DELETE a project. |
| /projects/{pid}/members | GET the roster or POST a registered email. |
| /projects/{pid}/members/{uid} | DELETE a membership. |
| /projects/{pid}/tasks | POST a new task. |
| /tasks | GET tasks. Combine project_id, search, status, priority, mine, page and limit. |
| /tasks/{tid} | GET details, PUT replacement fields, PATCH selected fields or DELETE a Todo task. |
| /dashboard/stats | GET five metrics across the user's visible projects. |
| /health | GET database and migrated-schema readiness. |

Lists use descending IDs for deterministic ordering. Search treats wildcard characters as literal text and checks titles and descriptions. Task pages include items, total, page, limit and pages. The maximum page size is 100. Success responses contain typed JSON or an empty 204. Errors contain an error message and optional field details. Missing authentication gives 401, a denied action 403, a missing item 404, a conflict 409 and invalid fields or completion state 422.

### Definitions and trade-offs

* Active projects contain at least one pending task. Pending covers Todo and In Progress. My tasks displays tasks currently assigned to the signed-in user.
* Every task needs a title. Draft descriptions, assignees and deadlines may be empty. Completion additionally requires a description and an assignee. Reopening uses the same edit policy.
* Tokens use per-tab session storage. Refreshing the page preserves login and each authenticated request verifies both the JWT and its live session. This costs one database lookup and exposes tokens to JavaScript running on the same origin. A hardened public deployment could adopt HttpOnly cookies with CSRF protection. Sessions expire after 30 minutes by default.
* Project-level write locks make membership removal and task mutation consistent. This trades write parallelism within a single busy project for simpler correctness. The SQLite test runtime does not reproduce PostgreSQL locking semantics.
* Status changes use a dropdown. Configurable policies and a CI workflow are the selected bonuses. Email, attachments, background jobs and live updates are outside the submitted feature set.

## Environment

The repository includes **.env.example**. Compose works without a local environment file.

| Setting | Default or usage |
|---|---|
| POSTGRES_PASSWORD | Local review default in Compose. Use a random URL-safe value for a shared stack. |
| SECRET_KEY | Compose generates a persistent random key if blank. Native backend requires a string of at least 32 bytes. |
| ACCESS_TOKEN_EXPIRE_MINUTES | 30. |
| APP_PORT | 8080, bound to localhost. |
| LOG_LEVEL | INFO. |
| DATABASE_URL | Compose constructs the PostgreSQL URL. Native development supplies a SQLAlchemy postgresql+psycopg URL. |
| VITE_API_BASE | /api. Vite proxies local development requests to port 8000. Nginx handles this in Compose. |

### Native development

Use PostgreSQL with a dedicated empty database and user, Python 3.12 and Node 22. In **backend/** create and activate a virtual environment, then run:

```sh
python -m pip install -r requirements.txt
export DATABASE_URL='postgresql+psycopg://USER:PASSWORD@localhost:5432/DATABASE'
export SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(48))')"
alembic upgrade head
uvicorn app.main:app --port 8000
```

In a second terminal inside **frontend/** run **npm ci** followed by **npm run dev**. Visit the address Vite prints. **npm run build** creates the production assets in dist.

## Verification

* In **backend/** run **python -m unittest discover -s tests**. The suite creates a fresh in-memory SQLite database per case, applies the actual Alembic migration and uses the FastAPI test client. It exercises successful and rejected authentication, explicit session revocation, project CRUD, membership protection, task lifecycle, search, pagination and resource isolation.
* For the browser workflow, first build the frontend. Install Python Playwright and its Chromium browser with **python -m pip install playwright** and **python -m playwright install chromium**. From **backend/** run **PYTHONPATH=. python tests/browser_flow.py**. Optionally supply CHROMIUM_PATH for an existing binary. Requests from the real React client are forwarded to the real test API with a temporary database. The scenario checks two registrations, sharing a project, cross-user assignment and completion, owner restrictions, search, logout and mobile width.
* GitHub Actions runs the API suite, builds and starts the three-service Compose stack and exercises registration, login, project creation, task creation, dashboard and logout through Nginx against PostgreSQL. The smoke script writes temporary records and is intended for the isolated CI stack.
* See [the verification checklist](docs/checklist.md) for delivered features and which checks actually ran.

## Source material

The [ARTH assessment](https://drive.google.com/file/d/1nqRh_9V08riLuIvef2tFjAISo95lE9hy/view) defines mandatory scope and optional bonuses. The [implementation handbook](https://docs.google.com/document/d/1ok4llpUgzsWRvrlFX_ioSZp_TJzNSvAq/edit) provides the recommended workflow and review checklist.

## ZIP handoff

The delivery ZIP includes a source directory and **fieldwork.bundle** alongside it. The bundle carries the complete main branch history. To open the project with its commit history, extract the ZIP and run **git clone fieldwork.bundle fieldwork** from the extracted directory. Review the history with **git -C fieldwork log --oneline**. The ZIP contains no user database or live credentials.
