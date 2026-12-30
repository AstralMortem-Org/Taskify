from health.application.ports import IHealthProbe
from health.application.queries import CheckReadinessQuery, ReadinessResultDTO
from shared.application.handlers import QueryHandler


class CheckReadinessQueryHandler(QueryHandler[CheckReadinessQuery, ReadinessResultDTO]):
    def __init__(self, probe: IHealthProbe):
        self._probe = probe

    async def handle(self, query: CheckReadinessQuery) -> ReadinessResultDTO:
        return ReadinessResultDTO(
            database=await self._probe.check_database(),
            cache=await self._probe.check_cache(),
        )
