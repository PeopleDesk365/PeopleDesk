# PeopleDesk

HR portal serving multiple organisations (orgs) from one deployment. Python backend, Postgres, fully Dockerised.

> **Status:** skeleton running. Models and the first migration (tables, grants, RLS) are in; the API serves `/health` and `/docs`; the frontend is a scaffold that shows API health. No auth or business endpoints yet.

## Run locally

```bash
cp .env.example .env        # then set real passwords
docker compose up --build
```

| URL | What |
|---|---|
| http://localhost:8000/health | API + database health (`503` if the database is unreachable) |
| http://localhost:8000/docs | API docs (Swagger UI) |
| http://localhost:3000 | Frontend |
| http://localhost:5050 | pgAdmin (no login; enter the DB password on first connect) |

`docker compose up` starts Postgres, runs migrations once (`migrate` service), then the API and the frontend. Backend code in `backend/app` and frontend code in `frontend/` reload on save. `docker compose down -v` wipes the database.

## Decisions

### Multi-org: one shared schema + Row-Level Security

- Every org-owned table has an `org_id` column.
- Postgres Row-Level Security (RLS) enforces isolation, so a query that forgets `WHERE org_id = …` still cannot see another org's rows.
- Two database roles:
  - `peopledesk_owner`: owns the tables and runs Alembic migrations.
  - `peopledesk_app`: used by the API at runtime. It does not own the tables and cannot bypass RLS. Every org table has `FORCE ROW LEVEL SECURITY`.
- Each request sets its org inside the transaction: `set_config('app.org_id', :org_id, true)`. The setting ends with the transaction, so it cannot leak between pooled connections.
- Policy on every org table: `USING (org_id = current_setting('app.org_id')::uuid)`.
- Tests run against real Postgres and prove that org A can never read or write org B's rows.

We chose this over a schema per org because with separate schemas every migration runs once per org, and cross-org admin and reporting get hard.

### Auth: email + password

- v1 supports email + password only, with JWTs issued by our own API. No SSO yet.
- Each user belongs to exactly one org (`users.org_id`). Users who work across orgs (e.g. consultants) are not supported for now.
- The org comes from the token: login finds the user by email, and the token carries `user_id` and `org_id`. There is no subdomain per org.
- Because login looks users up by email alone, email is unique across all orgs.
- `users` holds login identity only (no HR data or PII) and sits outside RLS, so login can find a user before the org is known. All HR data lives in RLS-protected tables.

### Deferred

Add these only when a feature needs them:

- Background jobs (emails, leave accrual)
- File storage (offer letters, ID documents)
- SSO (Google Workspace, Microsoft Entra)
- Users in more than one org
- Metrics and traces (Prometheus, Tempo)

## Stack

| Concern | Choice |
|---|---|
| Project & dependencies | `uv`, `pyproject.toml`, `uv.lock`, Python 3.14 |
| API | FastAPI, Pydantic v2, pydantic-settings |
| Database | Postgres 18 (built-in `uuidv7()` for IDs), SQLAlchemy 2.1 async + asyncpg |
| Migrations | Alembic, run as `peopledesk_owner` |
| Logging | structlog, JSON to stdout, PII redaction processor |
| Quality | ruff (lint + format), pytest + pytest-asyncio against real Postgres |
| Frontend (planned) | React 19 + Vite + TypeScript + Astryx (Meta's design system, currently beta) |

## Docker services

| Service | Compose profile | Notes |
|---|---|---|
| `db` | default | `postgres:18`. Mount the volume at `/var/lib/postgresql`, not `.../data`; the 18 image moved its data directory |
| `migrate` | default | One-shot `alembic upgrade head` as the owner role; `api` starts only after it succeeds |
| `api` | default | Multi-stage uv build, non-root user |
| `frontend` | dev (`compose.override.yaml`) | Vite dev server on `node:22-slim`; proxies `/api` to `api` |
| `pgadmin` | dev (`compose.override.yaml`) | `127.0.0.1:5050`, desktop mode. Two servers preconfigured via `infra/pgadmin/servers.json`: owner, and app role (RLS applies). Never run it in prod |
| `loki` | `obs` | Single-binary mode, filesystem storage |
| `alloy` | `obs` | Reads container logs through the Docker socket and pushes them to Loki |
| `grafana` | `obs` | Loki data source provisioned from a file |

### Logging

```
app → JSON on stdout → Alloy → Loki → Grafana
```

- Loki labels are `service` and `env` only. `org_id`, `user_id` and `request_id` stay in the JSON body; query them with `| json`. Making them labels would create a separate Loki stream for every org or user.
- Never log PII (salaries, ID numbers, bank details). The structlog redaction processor is a safety net, not permission.
- Grafana Alloy replaces Promtail, which is end-of-life.

## Repo layout

```
PeopleDesk/
├── backend/
│   ├── app/
│   │   ├── main.py         # FastAPI app, /health
│   │   ├── config.py       # settings from env / .env
│   │   ├── db.py           # engine (app role, subject to RLS)
│   │   ├── security.py     # JWT, password hashing (later)
│   │   ├── logging_config.py  # structlog setup (later)
│   │   ├── models/         # SQLAlchemy models; base.py holds the declarative Base
│   │   ├── routers/        # FastAPI routers
│   │   ├── schemas/        # Pydantic request/response models
│   │   ├── services/       # business logic
│   │   └── repositories/   # database access
│   ├── migrations/         # Alembic; grants + RLS policies are hand-written in each migration
│   ├── tests/
│   └── Dockerfile
├── frontend/               # React 19 + Vite + TypeScript + Astryx (see frontend/README.md)
├── infra/
│   ├── postgres/           # init-roles.sh: creates peopledesk_app on first start
│   ├── loki/
│   ├── alloy/
│   ├── grafana/provisioning/datasources/
│   └── pgadmin/
├── compose.yaml            # db, migrate, api
├── compose.override.yaml   # dev: ports, hot reload, frontend
└── .env.example
```

## Build order

1. ~~**Skeleton:** models, first migration (tables, grants, RLS), Dockerfile, compose (`db`, `migrate`, `api`), `/health`, frontend scaffold.~~ Done.
2. ~~**pgAdmin**~~ Done.
3. **Logging:** structlog, plus Loki, Alloy and Grafana (`obs` profile).
4. **Tenancy and auth:** self-serve signup (org + owner), email/password login, JWT, per-request org context, cross-org leak tests.
5. **Frontend:** login and the first HR screens.
