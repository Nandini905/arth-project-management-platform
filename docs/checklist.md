# Assessment checklist

| Requirement | Implementation target |
|---|---|
| Account lifecycle | Register, login, authenticated identity, expiring JWT, logout |
| Projects | Create, list, detail, update, delete, membership changes |
| Tasks | CRUD, assignee, priority, status, due date, timestamps |
| Discovery | Scoped search, combined filters, stable pagination |
| Authorization | Seven central resource policies with allow and deny tests |
| Client | Login, registration, dashboard, project list, project detail, task detail |
| Dashboard | Total and active projects, total, completed and pending tasks |
| Engineering | Validation, exceptions, logging, SQL constraints, migrations |
| Delivery | Compose, sample environment, Swagger, tests, README, GitHub |

## Verification record

| Feature or deliverable | Status | Evidence |
|---|---|---|
| Registration, login, identity, expiration, logout | Passed | API suite and browser registration for two users |
| Project CRUD, membership changes and owner membership | Passed | API tests, including denied actions and conflicts |
| Task CRUD, assignment, completion and timestamps | Passed | API and browser scenarios |
| Search, combined filters, paging and private project isolation | Passed | API suite; mobile no-results view |
| All seven policies | Passed | Tests cover successful actions, forbidden actions and incomplete completion data |
| Responsive client and dashboard metrics | Passed | Production build; desktop and 390px Chromium workflows |
| Relational migration | Passed on SQLite | Actual Alembic revision, enabled foreign keys and project deletion cascade |
| PostgreSQL schema | Compiles | SQLAlchemy PostgreSQL dialect compiled the table definitions |
| OpenAPI, Swagger and ReDoc | Passed | 20 API operations exported; documentation endpoints returned HTTP 200 |
| Docker and Compose | Implemented; runtime check pending | Two Dockerfiles, three services, health checks, persistent volumes, CI smoke test |
| Git history | Created | Separate commits for schema, auth, API, client, tests, packaging and docs |
| GitHub and remote CI | Pending | Requires authenticated write access to the destination account |
| Restart persistence | Pending runtime verification | Data and signing key use named volumes; a restart was not exercised |

The browser test served the production frontend assets and forwarded API requests to FastAPI's test client. It exercised neither the Nginx proxy nor a PostgreSQL container. The assignment specifies a two-day target; the handbook's four-day schedule is advisory.
