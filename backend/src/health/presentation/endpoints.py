from fastapi import APIRouter, Response, status

from health.application.queries import CheckReadinessQuery
from health.presentation import providers, schemas

router = APIRouter(tags=["System"])


@router.get("/health", response_model=schemas.LivenessResponse)
async def health() -> schemas.LivenessResponse:
    return schemas.LivenessResponse()


@router.get("/ready", response_model=schemas.ReadinessResponse)
async def ready(
    response: Response, handler: providers.CheckReadinessQueryHandlerDep
) -> schemas.ReadinessResponse:
    result = await handler.handle(CheckReadinessQuery())
    if not result.ready:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return schemas.ReadinessResponse.from_dto(result)
