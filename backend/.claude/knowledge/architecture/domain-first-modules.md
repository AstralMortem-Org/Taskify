---
name: domain-first-modules
type: architecture
status: current
description: Package by module first, then by clean-architecture layer — a shared kernel that imports no module, per-module UoW ports extending a base IUnitOfWork, per-module error-code maps merged at boot with a completeness guard, one composition root that knows every module, and import-linter contracts that enforce it all.
related: ["architecture/unit-of-work-transactions", "architecture/exception-http-mapping", "architecture/di-composition-root"]
---

# Domain-First Modules over a Shared Kernel

## What it is
The source tree is split by **business module** first (`<module>/{domain,application,infrastructure,presentation}`) and only then by layer, with one **shared kernel** holding the bases every module builds on (entity/VO bases, error roots, handler bases, base UoW, config, process-wide client container, app factory). Each module owns its own Unit-of-Work port (extends the kernel's `IUnitOfWork` with its repositories), its own error-code enum and its own error→status map. A single **composition root** is the only file that imports every module: it hands routers and error maps to the kernel's app factory. Import rules are machine-checked, not conventions. The trade-off: more packages and some duplicated scaffolding per module, in exchange for modules that can be read, tested, and eventually extracted on their own.

## When to use
- A service expected to grow past one aggregate, where a layer-first tree (`domain/` holding every entity) turns into a junk drawer.
- You want module boundaries enforced by CI, not by review.

## When NOT to use
- A single-aggregate service that will stay that way — a flat layer-first tree is simpler.
- Modules share one transactional model so tightly that every use case spans several of them — split the boundaries differently first, or merge the modules.

## Structure
```
src/
  main.py                 # composition root: the ONLY file importing every module
  shared/                 # kernel — imports no module
    domain/ application/ infrastructure/ presentation/http/
  <module>/
    domain/               # entities, VOs, ids, repository I-port
    application/          # commands, queries, handlers/, ports/ (IModuleUnitOfWork), exceptions (ModuleErrorCode)
    infrastructure/       # orm, repository, uow (SAModuleUnitOfWork), adapters
    presentation/         # endpoints, schemas, providers, errors (ERROR_STATUS)
```
```python
# <module>/application/ports/uow.py — module UoW port extends the kernel's
class IModuleUnitOfWork(IUnitOfWork, Protocol):
    @property
    def things(self) -> IThingRepository: ...

# <module>/infrastructure/uow.py — reuse the kernel's session handling
class SAModuleUnitOfWork(SAUnitOfWork, IModuleUnitOfWork):
    async def __aenter__(self) -> Self:
        self._things = None                     # fresh repos per unit of work
        return await super().__aenter__()
    @property
    def things(self) -> IThingRepository:
        if self._things is None: self._things = SAThingRepository(self.session)
        return self._things

# main.py
app = create_app(api_routers=[module_router], root_routers=[health_router],
                 error_statuses=[MODULE_ERROR_STATUS])
```
```toml
# pyproject.toml — import-linter
[[tool.importlinter.contracts]]   # layers inside every container
type = "layers"; containers = ["shared", "<module>", ...]
layers = ["presentation", "infrastructure", "application", "(domain)"]
[[tool.importlinter.contracts]]   # kernel is a leaf
type = "forbidden"; source_modules = ["shared"]; forbidden_modules = ["<module>", ...]
[[tool.importlinter.contracts]]   # no reaching into a sibling's adapters
type = "forbidden"; source_modules = ["<module_a>"]; forbidden_modules = ["<module_b>.infrastructure"]
```
Cross-module rule: a module may import `shared.*` plus another module's `domain` and `application` ports (and the auth dependency in its presentation), never its infrastructure. Error codes are rendered by value, so keep them unique across modules. The boot guard only sees error classes that are **imported** when the app is built — importing a module's router does that; a module wired without its router must import its exceptions explicitly.

**Why:** module boundaries erode one convenient import at a time; a failing CI contract is the only reliable brake. **How to apply:** adding a module = new package with the four layers, its UoW port + impl, its `ERROR_STATUS`, one line in `main.py`, and its name in every import-linter contract (`root_packages`, `containers`, the forbidden lists).

## Trade-offs
- **Pro:** A module is a unit you can read, test and delete; boundaries are CI-enforced.
- **Pro:** Adding a module touches the kernel zero times and the composition root once.
- **Con:** Per-module scaffolding (UoW port + impl, error map, providers) is repeated.
- **Con:** A use case spanning two modules needs a deliberate design (ports, or one UoW exposing both repos) instead of a casual import.

## Where this lives in the project
- Composition root: `src/main.py` (web), `src/worker.py` (Celery); app factory `src/shared/presentation/http/app.py` (`create_app`).
- Kernel: `src/shared/` (bases in `domain/`, `application/`; `IUnitOfWork` in `src/shared/application/ports/uow.py`; `SAUnitOfWork` in `src/shared/infrastructure/db/uow.py`).
- Worked module: `src/users/` — `application/ports/uow.py` (`IUserUnitOfWork`), `infrastructure/uow.py` (`SAUserUnitOfWork`), `application/exceptions.py` (`UserErrorCode`), `presentation/errors.py` (`ERROR_STATUS`).
- Minimal module without a DB: `src/health/` (application + infrastructure + presentation, no domain).
- Error-map merge + boot guard: `src/shared/presentation/http/exceptions.py` (`register_exception_handlers`, `_check_complete`); test `tests/shared/presentation/test_exceptions.py`.
- Contracts: `[tool.importlinter]` in `pyproject.toml`; run `uv run lint-imports`.

## Cross-references
- [[architecture/unit-of-work-transactions]] — the base UoW each module port extends.
- [[architecture/exception-http-mapping]] — the per-module maps and the boot guard.
- [[architecture/di-composition-root]] — per-module `providers.py` over the shared container.

## History
- 2026-12-21: Captured from the template's code (domain-first restructure).
