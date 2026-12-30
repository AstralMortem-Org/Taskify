from health.application.ports import IHealthProbe


class FakeHealthProbe(IHealthProbe):
    def __init__(self, *, database: bool = True, cache: bool = True) -> None:
        self.database = database
        self.cache = cache

    async def check_database(self) -> bool:
        return self.database

    async def check_cache(self) -> bool:
        return self.cache
