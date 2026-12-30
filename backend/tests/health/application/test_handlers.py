from health.application.handlers import CheckReadinessQueryHandler
from health.application.queries import CheckReadinessQuery
from tests.fakes import FakeHealthProbe


class TestHandle:
    async def test_all_dependencies_up_reports_ready(self) -> None:
        handler = CheckReadinessQueryHandler(FakeHealthProbe())

        result = await handler.handle(CheckReadinessQuery())

        assert result.database is True
        assert result.cache is True
        assert result.ready is True

    async def test_database_down_reports_not_ready(self) -> None:
        handler = CheckReadinessQueryHandler(FakeHealthProbe(database=False))

        result = await handler.handle(CheckReadinessQuery())

        assert result.database is False
        assert result.cache is True
        assert result.ready is False

    async def test_cache_down_reports_not_ready(self) -> None:
        handler = CheckReadinessQueryHandler(FakeHealthProbe(cache=False))

        result = await handler.handle(CheckReadinessQuery())

        assert result.database is True
        assert result.cache is False
        assert result.ready is False
