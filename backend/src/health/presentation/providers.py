from typing import Annotated

from fastapi import Depends

from health.application.handlers import CheckReadinessQueryHandler
from health.application.ports import IHealthProbe
from health.infrastructure.probe import HealthProbe
from shared.presentation.http.wiring import ContainerDep


async def get_health_probe(container: ContainerDep):
    return HealthProbe(container.engine, container.redis_client)


HealthProbeDep = Annotated[IHealthProbe, Depends(get_health_probe)]


async def check_readiness_query_handler(probe: HealthProbeDep):
    return CheckReadinessQueryHandler(probe)


CheckReadinessQueryHandlerDep = Annotated[
    CheckReadinessQueryHandler, Depends(check_readiness_query_handler)
]
