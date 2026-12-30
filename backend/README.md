# Taskify backend

A **FastAPI** service: domain-first modules, clean
architecture + CQRS, async SQLAlchemy/PostgreSQL, Redis, Celery, and full
observability (structlog JSON logs, Prometheus, OpenTelemetry → Tempo,
GlitchTip, Pyroscope) wired to the shared Grafana stack. Production runs under
**gunicorn with uvicorn workers**.

Modules: `users` (accounts, sessions, GitHub and Google sign-in, profile, avatars),
`workspaces` (teams, roles, invitations), `boards` (boards, members, columns, cards),
`notifications` (what people are told, in the app and by email), `files` (admin uploads) and `health`
(liveness/readiness). Copy the shape of `users` for every new module.

| Doc | What it covers |
|---|---|
| [ARCHITECTURE.md](ARCHITECTURE.md) | Modules, layers, request/task flow, where new code goes |
| [docs/OPERATIONS.md](docs/OPERATIONS.md) | Deploying, scaling workers and pools, migrations, observability, CI |
| [CLAUDE.md](CLAUDE.md) | Rules for AI-assisted work + the `.claude/skills` index |
| [tests/README.md](tests/README.md) | Test layout, fakes and factories |

## Requirements

- [uv](https://docs.astral.sh/uv/) (installs Python **3.14**, pinned in `.python-version`)
- Docker + Docker Compose (Postgres, Redis, the full stack)
- Optional: the shared observability stack's `observability` Docker network
  (`docker network create observability` if it doesn't exist — compose joins it)

## Quick start

```bash
make env                 # cp env.example .env — then edit it
make dev                 # fresh .venv with dev dependencies
make pre-commit          # install git hooks (ruff, mypy, import-linter, env check)
```

**Everything in Docker** (API with reload + Celery worker + Postgres + Redis):

```bash
make docker-up           # .build/docker-compose.dev.yml
make migrate-up          # or: docker compose -f .build/docker-compose.dev.yml exec api alembic upgrade head
open http://localhost:8000/docs
```

**API on the host** (only Postgres/Redis in Docker): set `DATABASE__URL` /
`CACHE__REDIS_URL` in `.env` to `localhost`, then:

```bash
docker compose -f .build/docker-compose.dev.yml up -d postgres redis
make migrate-up
make run                 # uvicorn --reload on :8000
make worker              # Celery worker (another terminal)
make serve               # or: the prod server (gunicorn, WEB_CONCURRENCY workers)
```

Smoke test:

```bash
curl localhost:8000/health        # {"status":"ok"}
curl localhost:8000/ready         # database + cache reachability
curl -X POST localhost:8000/api/v1/auth/register -H 'content-type: application/json' \
  -d '{"email":"a@example.com","password":"Secret123!","username":"a"}'
```

## Commands

| Command | Does |
|---|---|
| `make env` | Create `.env` from `env.example` if missing |
| `make dev` / `make prod` | Recreate `.venv` with / without dev dependencies |
| `make run` | Dev server: `uvicorn main:app --reload` |
| `make serve` | Prod server locally: `gunicorn` (reads `gunicorn.conf.py`) |
| `make worker` | Celery worker (`worker:worker`) with the scheduler (`-B`) |
| `make test` / `make coverage` | Tests / tests + coverage report (`htmlcov/`) |
| `make lint` | ruff, format check, mypy, import-linter, env.example check |
| `make ruff` | `ruff check --fix` |
| `make migrate-new m="msg"` | Autogenerate a migration |
| `make migrate-up` / `make migrate-down` | `alembic upgrade head` / `downgrade -1` |
| `make docker-up` / `make docker-down` | Dev compose stack |
| `make check-env` | Fail if `env.example` and `Config` drift apart |

Single test: `uv run pytest tests/users/application/handlers/test_login.py::TestHandle`.

## Configuration

All settings are environment variables read by `pydantic-settings` into
`src/shared/infrastructure/config.py`, grouped by prefix with `__` as the
nested delimiter:

| Prefix | Covers |
|---|---|
| `ENV` | `dev` / `test` / `prod` (prod hides `/docs` and requires a 32+ byte `JWT__SECRET_KEY`) |
| `APP__` | Thread pool for blocking work, address of the frontend for links in emails |
| `DATABASE__` | URL, pool size/overflow/timeout/recycle, asyncpg timeouts, Celery pool |
| `CACHE__` | Redis URL and connection pool |
| `CELERY__` | Broker / result backend |
| `EMAIL__` | SMTP server and sender. Emails are only logged while `SMTP_HOST` is empty; otherwise the Celery worker sends them |
| `HTTP__` | Shared outbound httpx client |
| `JWT__` | Token secret/lifetimes |
| `OAUTH__` | GitHub and Google sign-in (each disabled while its `…_CLIENT_ID` is empty) |
| `CORS__` | Browser origins |
| `STORAGE__` | S3 / MinIO (disabled while `BUCKET` is empty) |
| `OBSERVABILITY__` | Service name, log level/format, OTLP, sampling, metrics, Sentry, Pyroscope |

Server-level variables (`PORT`, `WEB_CONCURRENCY`, `FORWARDED_ALLOW_IPS`,
`GUNICORN_MAX_REQUESTS`, `PROMETHEUS_MULTIPROC_DIR`) are read by
`gunicorn.conf.py` and compose. **`env.example` documents every variable** with
its default and is kept complete by `scripts/check_env_example.py` (pre-commit +
CI).

## Project layout

```
backend/
  src/
    main.py  worker.py   # composition roots: FastAPI app, Celery app
    migrations/          # Alembic
    shared/              # kernel: bases, ports, config, container, db, observability, app factory
    users/  workspaces/  notifications/  boards/  files/  health/  # modules: domain / application / infrastructure / presentation
  tests/                 # mirrors src/ + fakes/ and factories/
  scripts/               # check_env_example.py
  .build/                # Dockerfile (dev/prod targets), compose dev|test, alloy agent config
  gunicorn.conf.py  alembic.ini  env.example  pyproject.toml
```

Details in [ARCHITECTURE.md](ARCHITECTURE.md).

## Endpoints

| Method | Path | Auth |
|---|---|---|
| GET | `/health` | — liveness |
| GET | `/ready` | — 503 unless Postgres and Redis answer |
| GET | `/metrics` | — Prometheus (excluded from docs) |
| POST | `/api/v1/auth/register` · `/login` · `/refresh` · `/logout` | — |
| GET / PATCH | `/api/v1/auth/me` | Bearer |
| POST | `/api/v1/auth/change-password` | Bearer |
| PUT | `/api/v1/auth/me/avatar` (multipart) | Bearer |
| POST | `/api/v1/auth/password-reset/request` · `/password-reset/confirm` | — |
| POST | `/api/v1/auth/email-verification/request` · `/confirm` | Bearer / — |
| GET / POST | `/api/v1/auth/oauth/{github,google}/authorize` · `…/callback` | — |
| DELETE | `/api/v1/auth/oauth/accounts/{id}` | Bearer |
| GET | `/api/v1/users?search=` | Bearer |
| GET | `/api/v1/users/{id}/avatar` | — redirects to storage |
| GET / POST | `/api/v1/workspaces` | Bearer |
| GET / PUT / DELETE | `/api/v1/workspaces/{id}` | anybody in it / admin / admin, once it has no boards |
| PUT / DELETE | `/api/v1/workspaces/{id}/members/{user_id}` | admin / admin or the member |
| POST | `/api/v1/workspaces/{id}/invitations` | admin |
| POST | `/api/v1/invitations/accept` | Bearer, with the invited email |
| DELETE | `/api/v1/invitations/{id}` | admin |
| GET / POST | `/api/v1/boards` | Bearer / workspace member |
| GET / PUT / DELETE | `/api/v1/boards/{id}` | view / edit / manage |
| PUT | `/api/v1/boards/{id}/visibility` · `/workspace` | manage |
| PUT / DELETE | `/api/v1/boards/{id}/members/{user_id}` | manage |
| GET | `/api/v1/boards/public/{hash}` | — read-only, no people in it |
| POST | `/api/v1/boards/{id}/lists` · `/lists/{id}/move` · `/lists/{id}/cards` | edit |
| PUT / DELETE | `/api/v1/lists/{id}` · `/api/v1/cards/{id}` | edit / manage |
| POST | `/api/v1/cards/{id}/move` | edit |
| GET | `/api/v1/boards/{id}/plan` · `/boards/{id}/cards/{number}` | view |
| PUT | `/api/v1/cards/{id}/plan` | edit; into a sprint, the backlog or onto the board |
| POST | `/api/v1/boards/{id}/sprints` · `/sprints/{id}/start` · `/sprints/{id}/complete` | edit |
| PUT / DELETE | `/api/v1/sprints/{id}` | edit |
| GET | `/api/v1/sprints/{id}/burndown?timezone=` · `/boards/{id}/velocity` · `/boards/{id}/cycle-time?days=` | view |
| POST / DELETE | `/api/v1/cards/{id}/links` · `/api/v1/links/{id}` | edit |
| POST | `/api/v1/boards/{id}/labels` | edit |
| PUT / DELETE | `/api/v1/labels/{id}` | edit / manage |
| GET | `/api/v1/cards/{id}` (checklist, comments, files, history) | view |
| POST | `/api/v1/cards/{id}/checklist` · `/comments` · `/attachments` (multipart, 10 MB) | edit |
| PUT / DELETE | `/api/v1/checklist-items/{id}` | edit |
| PUT / DELETE | `/api/v1/comments/{id}` | author / author or manage |
| GET / DELETE | `/api/v1/attachments/{id}/url` · `/api/v1/attachments/{id}` | view / uploader or manage |
| GET | `/api/v1/cards?search=&my_open=` | Bearer; cards of every board one may view |
| POST | `/api/v1/cards/{id}/archive` · `/restore` | edit |
| GET | `/api/v1/boards/{id}/archive` | view |
| POST / DELETE | `/api/v1/boards/{id}/views` · `/api/v1/views/{id}` | edit |
| PUT / DELETE | `/api/v1/cards/{id}/watch` | view |
| GET | `/api/v1/events?board_id=` (server-sent events) | Bearer; view |
| GET | `/api/v1/notifications` | Bearer |
| POST | `/api/v1/notifications/read` | Bearer |
| PUT | `/api/v1/files/{key}` (multipart) | admin |

Rights on a board, each including the one before it (`Board.right_of`):

| Right | Who has it |
|---|---|
| view | viewers added to the board; viewers of the workspace if the board is open to it |
| edit | editors added to the board; members of the workspace if the board is open to it |
| manage | the owner while a member of the workspace; every admin of the workspace, on private boards too |

Boards somebody may not see answer 404; those they may see but not change answer 403.
`PUT /cards/{id}` takes the `version` the caller was looking at and answers 409
`card_changed` if the card has been saved since.

Interactive docs at `/docs` outside prod. Errors share one shape:
`{"error": {"code": "<snake_case_code>", "extra": {...}}}`.
