# PeopleDesk

HR portal serving multiple organisations (orgs) from one deployment. Python backend, Postgres, fully Dockerised.

> **Status:** planning. The folder structure exists; there is no application code yet.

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
| `api` | default | Multi-stage uv build, non-root user |
| `db` | default | `postgres:18`. Mount the volume at `/var/lib/postgresql`, not `.../data`; the 18 image moved its data directory |
| `pgadmin` | `dev` | Server preconfigured via `infra/pgadmin/servers.json`. Never run it in prod |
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
│   │   ├── config.py       # settings (later)
│   │   ├── db.py           # engine + session (later)
│   │   ├── security.py     # JWT, password hashing (later)
│   │   ├── logging_config.py  # structlog setup (later)
│   │   ├── models/         # SQLAlchemy models; base.py holds the declarative Base
│   │   ├── routers/        # FastAPI routers
│   │   ├── schemas/        # Pydantic request/response models
│   │   ├── services/       # business logic
│   │   └── repositories/   # database access
│   ├── migrations/         # created by `alembic init` in step 1
│   └── tests/
├── frontend/               # later
├── infra/
│   ├── loki/
│   ├── alloy/
│   ├── grafana/provisioning/datasources/
│   └── pgadmin/
├── compose.yaml            # api + db
├── compose.override.yaml   # dev: hot reload, ports
└── .env.example
```

## Build order

1. **Skeleton:** `pyproject.toml`, Dockerfile, `compose.yaml` with `api` + `db`, health endpoint, `alembic init`.
2. **pgAdmin** (`dev` profile).
3. **Logging:** structlog, plus Loki, Alloy and Grafana (`obs` profile).
4. **Tenancy and auth:** orgs, users, email/password login, JWT, RLS policies, cross-org leak tests.
5. **Frontend.**

## Open questions

- **Login vs RLS:** login has to find a user by email before the org is known, but RLS hides every row until `app.org_id` is set. Decide in step 4 between:
  - keeping `users` (login identity only) outside RLS, with all HR data in RLS-protected tables, or
  - doing the email lookup through a `SECURITY DEFINER` function.
