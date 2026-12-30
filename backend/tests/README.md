# tests

Mirrors `src/` module by module, layer by layer — but only where behaviour
lives. The bulk is **domain logic** (every method on entities / value objects /
DTOs) and **application handlers** (command + query use cases). Outer layers get
**thin wiring tests** only: endpoints through `create_app` with dependency
overrides, the error map + boot guard, middleware, repository mapping against a
fake session, and adapters that are cheap to run for real (the password hasher).
Nothing here touches a real Postgres or Redis.

## Layout

```
tests/
  conftest.py               # fixtures that hand out fresh fakes per test
  fakes/                    # in-memory Protocol impls (owned boundaries)
    uow.py                  #   FakeUnitOfWork (IUserUnitOfWork) + FakeUserRepository
    hasher.py               #   FakeHasher (+ fake_digest, the shared scheme)
    tokens.py               #   FakeTokens (deterministic, round-trips decode)
    token_denylist.py       #   FakeRefreshTokenDenylist
    email.py                #   FakeEmailSender (+ SentEmail)
    health.py               #   FakeHealthProbe
    cache.py  storage.py    #   FakeCacheClient / FakeStorage
  factories/                # SINGLE SOURCE OF TRUTH for test data
    users.py                #   make_user + canonical ids/email/password
    commands.py             #   make_*_command / make_*_query
    tokens.py               #   make_token_payload
  shared/
    domain/                 # pagination, storage VOs — plain `def`
    infrastructure/         # config, engine pool, base repository (fake session), observability
    presentation/           # error map + boot guard, request-id middleware
  users/
    domain/                 # entities, value objects, ids — plain `def`
    application/handlers/   # one file per handler — async
    infrastructure/         # PwdlibHasher for real, JWT, GitHub and Google clients
  health/
    application/            # readiness query handler — async
```

Every directory is a package (`__init__.py`) — keep it that way when you add one.
Test files mirror the source path: `src/users/domain/entities.py`
→ `tests/users/domain/test_entities.py`;
`src/users/application/handlers/login.py`
→ `tests/users/application/handlers/test_login.py`.
A new module `src/<module>/` gets `tests/<module>/` with the same layer dirs.

## The two rules that keep this maintainable

1. **All test data comes from `factories/`.** Never inline a `User(...)` field
   list or copy a builder between files. Import the namespace and override only
   the field under test:

   ```python
   from tests import factories as f

   user = f.make_user(is_active=False)
   cmd = f.make_login_command(email=f.EMAIL, password=f.PASSWORD)
   ```

   When a field changes shape, you edit the builder once.

2. **Handlers get fakes, not mocks.** Fakes are hand-written implementations of
   the real port `Protocol`s (`IUserUnitOfWork`, `IHasher`, `ITokens`,
   `IRefreshTokenDenylist`, `IEmailSender`, …), so tests exercise the actual
   contract. They arrive as fixtures (`uow`, `hasher`, `tokens`, `denylist`,
   `email_sender`, `cache`, `storage`, `health_probe`) — construct the handler
   with them directly (no mediator/bus in this codebase; call
   `await handler.handle(...)`).

   Seed data through the fake's public API (`uow.users.seed(...)`,
   `tokens.register(...)`, `await denylist.revoke(...)`) — never poke internal
   `_rows`/`_issued`.

## Conventions

- **AAA** with a blank line between Arrange / Act / Assert.
- **Behavioural names**: `test_<condition>_<expected>`.
- **Imports are rooted at `src`**: `from users.application.handlers.login import
  LoginCommandHandler`, `from shared.domain.pagination import PageParams`.
- **Async**: `asyncio_mode = "auto"` (in `pyproject.toml`) — write `async def
  test_…`, never `@pytest.mark.asyncio`. Domain, DTO and `TestClient` tests are
  plain `def`. `IHasher` is async — await `hash`/`verify`.
- **Transaction contract** replaces event assertions. On success assert the
  state change **and** `uow.commits == 1` / `uow.entered == 1`; on failure assert
  nothing persisted **and** `uow.commits == 0` (and `uow.rollbacks == 1` when the
  handler failed inside the context). Read/verify-only handlers (`login`,
  `refresh`, `request_password_reset`,
  `GetCurrentUser`) never commit — assert `commits == 0` on their happy paths
  too. `logout` has no UoW.
- **Endpoint tests** use `TestClient(app)` (no `with`, so the lifespan and real
  container never start) and override the module's adapter providers
  (`users.presentation.providers.get_uow`, `get_tokens`, `get_hasher`,
  `get_refresh_token_denylist`) with the fakes; always
  `app.dependency_overrides.clear()` in teardown.
- **Determinism**: fixed ids from the factories (`f.USER_ID`), tokens minted via
  the fake, time controlled by monkeypatching `shared.domain.clock.now`.
  `FakeCacheClient` ignores TTLs on purpose.

## Running

```
uv run pytest                                   # everything (pythonpath=src is configured)
uv run pytest tests/users/application/handlers  # just the users handlers
uv run coverage run -m pytest && uv run coverage report
```

The full guide (templates, fakes, factories, API tests) is the
`cqrs-fastapi-pytest` skill in `.claude/skills/`.
