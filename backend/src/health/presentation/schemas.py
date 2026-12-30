from pydantic import BaseModel

from health.application.queries import ReadinessResultDTO


class LivenessResponse(BaseModel):
    status: str = "ok"


class ReadinessResponse(BaseModel):
    ready: bool
    database: bool
    cache: bool

    @classmethod
    def from_dto(cls, dto: ReadinessResultDTO) -> ReadinessResponse:
        return cls(ready=dto.ready, database=dto.database, cache=dto.cache)
