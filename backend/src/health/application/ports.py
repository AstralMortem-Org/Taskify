from typing import Protocol


class IHealthProbe(Protocol):
    """Liveness checks for the backing infrastructure a readiness probe reports on."""

    async def check_database(self) -> bool: ...
    async def check_cache(self) -> bool: ...
