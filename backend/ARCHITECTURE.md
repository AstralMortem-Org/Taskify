# ARCHITECTURE.md

A map of how the backend is put together: the modules and layers, how a request
and a background task flow through them, the process model, and where new code
goes. It describes the code; the rules live in [`CLAUDE.md`](CLAUDE.md). If this
file and the code disagree, the code is right and this file needs updating.

## 1. The system in one paragraph

A FastAPI **JSON API**. Code is grouped **by module first** (`users`,
`workspaces`, `notifications`, `boards`, `files`, `health`), then by clean-architecture layer inside each module. Every use case is a
**Command or Query** with a handler (`async def handle`) that orchestrates the
domain through **Protocol ports**; infrastructure implements the ports.
**PostgreSQL** (async SQLAlchemy + asyncpg) stores what the service owns,
**Redis** holds short-lived state (token denylist, cache), **Celery** runs
background work, **S3** stores files. Production runs **gunicorn** managing
**uvicorn workers**; every process ships logs, metrics, traces, errors and
profiles to the shared Grafana stack.

```
 client ──HTTP──▶ gunicorn ─▶ uvicorn worker ─▶ RequestIDMiddleware ─▶ FastAPI router
                                                                          │
                         <module>/presentation  endpoints → providers (DI) │
                                                                          ▼
                         <module>/application   handler.handle(command|query)
                              │            │               │
                              ▼            ▼               ▼
                       I<Module>UnitOfWork  ICacheClient    ITokens / IHasher / IStorage …
                         (Postgres)          (Redis)         (JWT, argon2 off-loop, S3)
```

## 2. Modules and layers

```
src/
  main.py          composition root: routers + error maps → create_app()
  worker.py        Celery app (composition root for tasks)
  migrations/      Alembic; env.py imports every module's orm.py
  shared/          kernel — imports no module
  users/           accounts, sessions, GitHub and Google sign-in, profile (the reference module)
  workspaces/      teams: roles, invitations
  notifications/   what people are told, in the app and by email
  boards/          boards, members, lists, cards
  files/           admin uploads to object storage
  health/          readiness probe module
```

Inside every module (and `shared`) the same four layers, dependencies pointing
inward only:

```
presentation ──▶ infrastructure ──▶ application ──▶ domain
```

| Layer | May import | Holds |
|---|---|---|
| `domain/` | stdlib, `shared.domain` | entities, value objects, enums, repository **Protocols**, domain exceptions — the business rules |
| `application/` | domain, `shared.application` | commands / queries + result DTOs, handlers, **ports** (Protocols incl. the module's UoW), application exceptions + error codes |
| `infrastructure/` | application, domain, libraries | ORM models, SQLAlchemy repositories, the module's UoW, adapters (JWT, argon2, GitHub, Redis, S3) |
| `presentation/` | all of the above | FastAPI endpoints, request/response schemas, providers (DI), auth dependencies, the module's error→HTTP map |

**Between modules:** a module may import `shared.*`, another module's `domain`
and `application` ports and DTOs, and `users.presentation.{security,providers,schemas}`
(auth dependencies, the users UoW, the user summary) and the same of `workspaces` and `notifications` — never another module's infrastructure. `shared` imports no module. These are
enforced by `import-linter` (`[tool.importlinter]` in `pyproject.toml`, run by
pre-commit and CI).

### The shared kernel (`src/shared/`)

| Path | Contents |
|---|---|
| `domain/` | `Entity`/`IDEntity` (equality by id), `ValueObject`/`DefaultVO`/`IntVO`/`UuidVO`, `DomainError` + `DomainErrorCode`, `clock`, pagination, storage VOs |
| `application/` | `Command`/`Query` + result DTO bases, `CommandHandler`/`QueryHandler`, `ApplicationError` + `ApplicationErrorCode`, ports: `IUnitOfWork` (no repositories), `ICacheClient`, `IStorage`, `IEmailSender` |
| `infrastructure/` | `config.py` (all settings), `container.py` (process-wide clients), `db/` (engine, session maker, base UoW, base ORM + repository), Redis cache, S3 storage, email, orjson serializer, `observability/`, `celery/` runtime + DI bridge |
| `presentation/http/` | `app.py` (`create_app`), `lifespan.py`, `exceptions.py` (shared error map + boot guard), `wiring.py` (shared deps), `middleware.py`, base schemas |

### The `users` module

| Layer | Files |
|---|---|
| domain | `entities.py` (`User`, `OAuthAccount`), `value_objects.py` (`Email`, `HashedPassword`, `OAuthIdentity`), `ids.py`, `enums.py` (`UserRole`, `OAuthProvider`, `TokenType`), `tokens.py` (`TokenPayload`), `repository.py` (`IUserRepository`), `cache_keys.py` |
| application | `commands.py`, `queries.py`, `exceptions.py` (`UserErrorCode`), `ports/` (`IUserUnitOfWork`, `IHasher`, `ITokens`, `IOAuthClient`, `IRefreshTokenDenylist`), `handlers/` — one file per use case |
| infrastructure | `orm.py`, `repository.py`, `uow.py` (`SAUserUnitOfWork`), `hasher.py`, `jwt_tokens.py`, `github_oauth.py`, `google_oauth.py`, `token_denylist.py` |
| presentation | `endpoints.py`, `schemas.py`, `providers.py`, `security.py` (bearer auth, role guards), `errors.py` |

### The `boards` module

`Board` (with its members and their roles), `BoardList` and `Card` are separate aggregates in one
UoW, so moving a card does not load the board. Labels, checklist items, comments,
attachments and activity share that UoW: whatever changes a card also records an
`Activity` in the same transaction, which history, notifications and reports read. `domain/ordering.py` renumbers siblings
after a move. `application/access.py` loads an aggregate on behalf of a user:

`Board.right_of(user, workspace role)` answers with none, view, edit or manage, and
every loader takes the right it needs (edit unless told otherwise). None is reported as
404, as if the board did not exist; too little as 403. `list_accessible` repeats the same
rules in SQL, so change both together. The README has the table of who gets what.

The role comes from `uow.workspace_roles`, a port of the `workspaces` module bound to the
session of the boards UoW, so a check and the change it allows see the same data.

### The `workspaces` module

`Workspace` holds its members and refuses to lose its last admin. `Invitation` keeps only a
hash of the token in the email, works once, for one address, for 7 days. The module knows
nothing about boards; a foreign key stops the deletion of a workspace that still has some.

Archived cards keep their column but are left out of every list of cards unless a method
says otherwise; they are searchable, and must be restored before they change. Filters run in
the browser, which has all cards of the board; a saved view is only a stored filter.

### Planning

A card is on the board when its sprint is active, or when it has no sprint and is not in the
backlog; the repository says so in one place (`_is_on_board`). Moving cards between those
places goes through `boards/application/planning.py`. Parents follow the levels of card types
(epic, task, subtask), so they cannot form a cycle. Rules about several rows of a board (one
active sprint, links without cycles) take `uow.boards.lock()` first.

### Reports

`boards/domain/reports.py` works reports out from the activity: it takes the cards as they are
now and undoes what happened since. So whatever changes a card's sprint, estimate or
completion must record the old value in its activity, or past reports become wrong.

### Telling people

`boards/application/history.py` is the only place that writes an `Activity`. In the same
transaction it stores a notification for everybody who watches the card and can still open
its board, except the person who acted. Mentioned people and new assignees start watching.

What is still unread after 10 minutes goes out as one email per person, only to confirmed
addresses. Reminders for cards due within a day go out once per due date.

### Live updates

`access` announces the board of every loader that asks for more than the right to view, and
the UoW publishes the announced topics to Redis after the commit. Each API process keeps one
Redis subscription (`EventHub`) and passes topics on over `GET /events`. An event only names
what changed; the browser then loads it as usual, which checks access again. Hidden tabs
disconnect. Streams end on SIGTERM, or the server would wait for them on every deploy.

## 3. Request flow (HTTP)

1. **gunicorn** accepts the connection and hands it to one of `WEB_CONCURRENCY`
   uvicorn workers (uvloop + httptools).
2. **`RequestIDMiddleware`** (pure ASGI, outermost) reads or mints
   `X-Request-ID`, binds it into structlog context, echoes it back, and writes one
   `http.access` log line when the response finishes. Then CORS.
3. **Router → endpoint.** The endpoint is thin: it receives the request schema,
   asks for a handler through `providers.<Name>HandlerDep`, calls
   `handler.handle(schema.to_dto())`, and converts the result with
   `ResponseSchema.from_dto(...)`.
4. **Providers** build the handler per request from process-wide clients held by
   the `Container`: `SAUserUnitOfWork(container.session_maker)`, `JWTTokens`,
   the cached `PwdlibHasher`, `RedisRefreshTokenDenylist(container.redis_client)`.
   Auth endpoints add `UIDDep` (`security.py`): decode bearer → check token type →
   check the "logged out everywhere" cutoff in Redis.
5. **Handler** opens the UoW (`async with self._uow:`), loads entities through
   the repository, lets the **entity** enforce the rules, persists, and for write
   use cases calls `await self._uow.commit()` exactly once. CPU-bound work (password hashing)
   runs through `asyncio.to_thread`.
6. **Repository** maps ORM rows ↔ domain entities; it never returns ORM objects.
7. **Errors.** Handlers and entities raise `ApplicationError` / `DomainError`
   subclasses carrying a `StrEnum` code. One handler per hierarchy renders
   `{"error": {"code", "extra"}}` with the status from the merged map (shared
   `ERROR_STATUS` + each module's `presentation/errors.py`). `create_app()` refuses
   to boot if any imported error class has an unmapped code. A database
   constraint violation on commit becomes `Conflict` (409).

## 4. Background flow (Celery)

`src/worker.py` builds the Celery app and wires the signals:

- **Main process:** structlog, Sentry, tracing, Celery task metrics, and the
  metrics HTTP server (`OBSERVABILITY__METRICS_PORT`) serving the multiprocess
  aggregate. `setup_logging` is connected so Celery keeps our logging.
- **Each prefork child** (`worker_process_init`): Pyroscope, then a
  `CeleryRuntime` — one event loop per child plus a `Container` created with
  `create_container(for_worker=True)` (small DB pool, no overflow).
  `worker_process_shutdown` closes it and marks the child's metrics dead.
- **Tasks** are sync functions that run a coroutine on the child's loop
  (`get_runtime().run(...)`). `shared/infrastructure/celery/di.py`
  (`inject_fastapi`) lets a task reuse the same FastAPI `Depends` providers as
  HTTP, so handlers are built identically in both places.
- **`request_id`** travels in task headers (`before_task_publish` →
  `task_prerun`), so worker log lines join the originating request's logs.

Task modules (`<module>/presentation/tasks.py`) are listed in `include=[...]` of `worker.py`,
and `beat_schedule` there says how often they run. The worker runs the scheduler itself (`-B`);
scheduled tasks claim their rows, so a second scheduler does no harm.

## 5. Process model and resources

| Resource | Scope | Where |
|---|---|---|
| DB engine + pool | per process (`DATABASE__POOL_SIZE` + `MAX_OVERFLOW`; Celery child: `WORKER_POOL_SIZE`) | `shared/infrastructure/db/conn.py` |
| Redis pool | per process, blocking (`CACHE__MAX_CONNECTIONS`) | `container.create_redis` |
| httpx client | per process (`HTTP__*` limits) | `container.create_httpx_client` |
| S3 client | per process, long-lived (only if `STORAGE__BUCKET`) | `container.create_s3_client` |
| Thread pool | per process (`APP__THREADPOOL_SIZE`) = `asyncio.to_thread` executor | `container.create_container` |
| Pool / loop gauges | sampled every 1 s per API worker | `observability/pools.py` |

The `Container` is built in the FastAPI lifespan (per uvicorn worker — gunicorn
does not preload) and torn down in reverse order. Because every pool is per
process, total Postgres connections scale with the number of workers; the budget
formula is in `env.example` and [docs/OPERATIONS.md](docs/OPERATIONS.md).

## 6. Observability touch points

| Signal | Produced by | Goes to |
|---|---|---|
| Logs | structlog JSON on stdout (`timestamp, level, logger, message, trace_id, span_id, request_id`) | Alloy → Loki |
| Metrics | `/metrics` (API, multiprocess aggregate) and `:9100/metrics` (Celery) | scraped by Alloy → Prometheus |
| Traces | OTel SDK in code: FastAPI, SQLAlchemy, Redis, HTTPX, Celery | OTLP → Alloy → Tempo |
| Errors | sentry-sdk | GlitchTip |
| Profiles | pyroscope-io per worker | Alloy → Pyroscope |

Code: `src/shared/infrastructure/observability/`. How to extend: the
`configure-observability-logging` skill.

## 7. Where does X go?

| You are adding… | Put it in |
|---|---|
| A business rule / invariant | the entity or value object in `<module>/domain/` |
| A new use case | `<module>/application/commands.py` or `queries.py` + `handlers/<use_case>.py` |
| A new error | subclass in `<module>/application/exceptions.py` (or `domain/exceptions.py`), code in the module's enum, status in `<module>/presentation/errors.py` |
| A dependency on an external system | Protocol in `<module>/application/ports/` (or `shared/application/ports/` if ≥2 modules need it) + adapter in `infrastructure/` |
| A table | `<module>/infrastructure/orm.py` + `make migrate-new m="..."` |
| A query over a table | method on the module's repository Protocol + SQLAlchemy impl |
| An endpoint | `<module>/presentation/endpoints.py` + schemas with `to_dto`/`from_dto` + a provider |
| A setting | a field in `shared/infrastructure/config.py` + `env.example` |
| A process-wide client | `shared/infrastructure/container.py` (created once, closed in the exit stack) |
| A metric | module-level metric next to the existing ones in `observability/` (gauges need `multiprocess_mode`) |
| A background job | a task module listed in `worker.py`, calling a handler |

### Adding a module

1. `src/<module>/{domain,application,infrastructure,presentation}/`.
2. A UoW port `I<Module>UnitOfWork(IUnitOfWork)` with its repositories, and
   `SA<Module>UnitOfWork(SAUnitOfWork, I<Module>UnitOfWork)`.
3. An error-code `StrEnum` + exceptions, and `presentation/errors.py` with `ERROR_STATUS`.
4. Register the router and the error map in `src/main.py`.
5. Import the module's `orm.py` in `src/migrations/env.py`; generate the migration.
6. Add the package to `[tool.importlinter]` (`root_packages`, layer `containers`).
7. Mirror tests under `tests/<module>/`; add fakes to `tests/fakes/`.

## 8. Tests

`tests/` mirrors `src/`. Domain and handlers are tested with hand-written fakes
(`tests/fakes/`) and factories (`tests/factories/`), no database. Infrastructure
adapters get thin tests (fake session, the real password hasher, engine config).
CI also proves migrations upgrade, match the models (`alembic check`) and
downgrade. See [`tests/README.md`](tests/README.md) and the `cqrs-fastapi-pytest`
skill.

## 9. Further reading

- [`CLAUDE.md`](CLAUDE.md) — the rules, commands and skills index.
- [`docs/OPERATIONS.md`](docs/OPERATIONS.md) — deploy, scale, observe, CI.
- `.claude/knowledge/architecture/` — portable notes on the patterns used here
  (domain-first modules, unit of work, exception mapping, connection-pool budget,
  gunicorn multi-worker metrics, token revocation, …).
