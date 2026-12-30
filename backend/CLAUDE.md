# CLAUDE.md

Compact reference for Claude Code when working in this repository. The `.claude/`
**skills** hold the deep, authoritative detail — this file points at them and
states the rules that always apply. Where this file and the live code disagree,
**the live code wins** — read the nearest sibling before you write.

## Project

The **Taskify** API: a clean-architecture + CQRS FastAPI service for kanban
boards. The `users` module (accounts, sessions, GitHub sign-in, profile) is the
reference for every pattern; `boards` (boards, members, lists, cards) is the
core of the product. Who may do what on a board lives in
`boards/application/access.py`. Composition root: `src/main.py` (exposes `app`) and `src/worker.py` (Celery).

Human docs: [README.md](README.md) (setup, commands, config),
[ARCHITECTURE.md](ARCHITECTURE.md) (modules, flows, where code goes),
[docs/OPERATIONS.md](docs/OPERATIONS.md) (deploy, sizing, observability, runbook).

## Tooling

- **uv** for dependency management (`uv add`, `uv sync`; lockfile `uv.lock`).
- Python **3.14**, pinned once in `.python-version` (venvs, images, pre-commit).
- **ruff** (lint + format), **mypy**, **import-linter** (module boundaries);
  **pre-commit** runs them plus the `env.example` check.
- **pytest** with `pytest-asyncio` (`asyncio_mode = "auto"`, `pythonpath = ["src"]`).
- **PostgreSQL** via **SQLAlchemy (async)** + **asyncpg**; migrations via **Alembic**.
- **gunicorn** + **uvicorn workers** (uvloop/httptools) in prod — `gunicorn.conf.py`.
- **Redis** — cache / sessions. **Celery** — background tasks (scaffolding only;
  task modules are `<module>/presentation/tasks.py`).
- **S3** (`aioboto3`) object storage; **PyJWT** + **pwdlib** (argon2) for auth; **httpx-oauth** for GitHub.
- **Pydantic v2** + **pydantic-settings** for schemas/DTOs/config.
- **structlog** + **OpenTelemetry** (OTLP → Alloy/Tempo) + **Prometheus** + **Sentry**
  for observability (see the `configure-observability-logging` skill).

## Common commands

```bash
make env              # cp env.example .env (if missing)
make run              # PYTHONPATH=src uv run uvicorn main:app --reload --port 8000 --no-access-log
make serve            # uv run gunicorn  (prod server: gunicorn.conf.py, WEB_CONCURRENCY workers)
make worker           # PYTHONPATH=src uv run celery -A worker:worker worker -l info
make docker-up        # docker compose up -d        (compose files live in .build/)
make migrate-up       # uv run alembic upgrade head
make migrate-new m="description"   # uv run alembic revision --autogenerate -m "description"

make install-requirements   # uv sync
make dev / make prod        # recreate .venv and sync (with / without dev deps)
make ruff                   # ruff check --fix
make lint                   # ruff + format check + mypy + import-linter + env check
make test                   # coverage run -m pytest -v -s
make coverage               # pytest + coverage report + htmlcov

uv run pytest                            # everything (pythonpath=src configured)
uv run pytest path/to/test.py::test_name
uv run mypy src
PYTHONPATH=src uv run lint-imports                          # module boundary contracts
PYTHONPATH=src uv run python scripts/check_env_example.py   # env.example == Config
```

Config is env-driven through `pydantic-settings`, one sub-config per concern with
the nested delimiter `__` (`DATABASE__URL`, `CACHE__REDIS_URL`, `JWT__SECRET_KEY`,
`STORAGE__BUCKET`, `OBSERVABILITY__*`). Copy `env.example` → `.env` (both in `backend/`);
`scripts/check_env_example.py` keeps the example in sync with `Config`.

## Architecture — domain-first modules, clean layers + CQRS

The package root is `src/` (`pythonpath = ["src"]`), so imports are `from users…`,
`from shared…` — **no `src.`/`app.` prefix**. Code is grouped **by module first**,
then by layer. Inside every module dependencies point inward only:
**`domain` ← `application` ← `infrastructure` ← `presentation`** (enforced by
`uv run lint-imports`, contracts in `pyproject.toml`).

```
src/
  main.py               # composition root: routers + per-module error maps -> create_app()
  worker.py             # Celery app (composition root for tasks)
  migrations/           # Alembic; env.py imports every module's orm.py
  shared/               # kernel — imports NO module
    domain/             # Entity, ValueObject/IntVO/UuidVO, DomainError, clock, pagination, storage VOs
    application/        # Command/Query bases, handler bases, ApplicationError, ports/ (uow, cache, storage, email)
    infrastructure/     # config, container, db/{conn,uow,orm,repository}, cache, storage, email,
                        #   serializers, observability/, celery/{runtime,di}
    presentation/http/  # app.py (create_app), lifespan, exceptions (status map + boot guard),
                        #   wiring (shared deps), middleware, schemas
  users/                # the reference module (auth + profile)
    domain/             # entities, value_objects, ids, enums, tokens, repository (I-port), cache_keys
    application/        # commands, queries, exceptions (UserErrorCode), ports/ (IUserUnitOfWork, IHasher…),
                        #   handlers/<one file per use case>
    infrastructure/     # orm, repository, uow (SAUserUnitOfWork), hasher, jwt_tokens, token_denylist
    presentation/       # endpoints, schemas, providers (adapters + handler deps), security, errors
  boards/               # boards, members, lists, cards; same shape, plus application/access.py
  files/                # admin uploads: application/ + presentation/ over the shared storage port
  health/               # readiness: application/ + infrastructure/ + presentation/
```

Module rules: a module may import `shared.*`, and another module's `domain`,
`application` ports and DTOs, and `users.presentation.{security,providers,schemas}`
(auth deps, users UoW, the user summary) — never another module's infrastructure. Each module owns its UoW port (extends `IUnitOfWork`) and
its error codes; register its error map in `main.py`.

## Non-negotiable rules

1. **Respect the layers.** New code goes in the innermost layer that can hold it.
   If you import `sqlalchemy`/`fastapi`/`jwt`/`pwdlib`/`redis`/`celery` under
   any `domain/` or `application/` package, you are in the wrong layer.
2. **CQRS.** Every use case is a Command or Query with a handler exposing
   `async def handle(...)`. No mediator/bus — call the handler directly.
3. **Business logic lives in the domain.** Handlers orchestrate; presentation and
   infrastructure hold no business rules.
4. **Depend on Protocols, never impls.** Every service/repository has an
   `I`-prefixed `Protocol` port; inject it via the constructor.
5. **Repositories return domain entities**, not ORM rows or raw ids.
6. **One commit per write use-case**, in the handler entrypoint only
   (`async with self._uow: …; await self._uow.commit()`). Read/verify-only
   handlers open the UoW but **never commit**.
7. **Two exception hierarchies only** — `DomainError` and `ApplicationError`.
   Each new code is mapped to an HTTP status in the module's `presentation/errors.py`
   (an unmapped code trips the guard in `create_app()` and stops the app booting).
8. **Thin endpoints.** Build the command/query, call the handler, convert the
   result — conversions live on the schemas (`to_dto`/`from_dto`/`from_entity`).
9. **Full type annotations.** No untyped `def`, no `# type: ignore` to dodge a
   typing problem. Imports at the top of the file.
10. **A handler isn't done until every method is tested** — happy path plus every
    failure branch, asserting the write-side contract (`uow.commits`). See the
    `cqrs-fastapi-pytest` skill.

## Skills (`.claude/skills/`)

Invoke these; they carry the authoritative detail.

- **`clean-backend`** — write/refactor production code: handlers, entities, VOs,
  ports, repositories, services, endpoints, a whole new aggregate slice.
- **`cqrs-fastapi-pytest`** — write tests: domain units + command/query handlers,
  using the `tests/fakes/` fakes and `tests/factories/` as the single data source.
- **`configure-observability-logging`** — extend/enable structlog, metrics,
  tracing, Sentry; connect to the shared Grafana/Alloy/Tempo stack.
- **`plan-feature`** — plan any non-trivial new work before coding.
- **`review-branch`** — review a branch against `master` and produce a review doc.
- **`handover-frontend`** — hand a backend change to the frontend team.
- **`recall`** / **`learn`** — read / write the project knowledge base.

## Knowledge workflow

This repo keeps a committed knowledge base and a plan → implement → review loop.
For any non-trivial change:

1. **Start with `plan-feature`** for new work — features, behavior changes, new
   domain rules. Skip only for typos, one-line fixes, or mechanical refactors.
   When in doubt, ask once: "quick fix or new behavior?"
2. **Before settling on an approach, call `recall`** to surface relevant prior
   business and architecture knowledge, and resolve any flagged conflict with the
   user first.
3. **TDD from the plan's Given/When/Then scenarios** — they are the test
   contract. Write the failing tests first, inside-out (domain → application →
   infrastructure → presentation).
4. **When the work ships, run `learn`** to persist business + architecture
   knowledge into `.claude/knowledge/` (two cross-linked files; architecture
   notes written to stand alone so they stay portable).
5. **When backend work needs UI, run `handover-frontend`** to produce a contract
   under `docs/handovers/` the FE team can pick up without context.

Knowledge base layout:

```
.claude/knowledge/
  INDEX.md               # the retrieval entry point; keep under ~200 lines
  business/<slug>.md     # what the system does: invariants, scenarios, why
  architecture/<slug>.md # reusable patterns — written without business context

.claude/plans/<slug>.md                 # feature plans (plan-feature)
docs/reviews/<date>-<slug>-review.md     # branch reviews (review-branch)
docs/handovers/<date>-<slug>.md          # backend → frontend contracts
```

## Performance rules

- **Nothing CPU-bound or blocking on the event loop.** password hashing, parsing, sync
  SDKs go through `asyncio.to_thread` (bounded default executor from the
  container, `APP__THREADPOOL_SIZE`).
- **Clients are process-wide singletons** in the `Container` (DB engine, Redis
  pool, httpx client, S3 client) — never construct one per call.
- **Pools are per process.** Keep `WEB_CONCURRENCY * (DATABASE__POOL_SIZE +
  DATABASE__MAX_OVERFLOW)` + Celery children under Postgres `max_connections`
  (formula in `env.example`). `pool_connections` / `event_loop_lag_seconds`
  show pressure in Grafana.
- **Multi-worker metrics**: every new Prometheus `Gauge` needs a `multiprocess_mode`.

## Notes

- `.env` is gitignored; `env.example` is checked in — `cp env.example .env` (or `make env`).
- Compose files (`docker-compose.dev|test.yml`; production uses the repo root's `.build/docker-compose.yml`), the `Dockerfile` (targets `dev`, `prod`)
  and the Alloy agent config live in `.build/`. The prod image runs `gunicorn` as a non-root user.
