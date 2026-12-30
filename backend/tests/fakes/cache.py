"""In-memory :class:`ICacheClient`. TTLs are accepted but ignored on purpose."""

from typing import Any

from shared.application.ports.cache import ICacheClient


class FakeCacheClient(ICacheClient):
    def __init__(self) -> None:
        self._store: dict[str, Any] = {}

    async def get(self, key: str) -> Any:
        return self._store.get(key)

    async def set(self, key: str, value: Any, ttl: int | None) -> None:
        self._store[key] = value

    async def delete(self, key: str) -> None:
        self._store.pop(key, None)

    async def exists(self, key: str) -> bool:
        return key in self._store

    async def upsert(self, key: str, value: Any, ttl: int | None) -> bool:
        created = key not in self._store
        self._store[key] = value
        return created
