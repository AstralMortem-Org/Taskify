from dataclasses import dataclass

from shared.application.queries import Query, QueryResultDTO


@dataclass(slots=True, frozen=True)
class CheckReadinessQuery(Query):
    pass


@dataclass(slots=True, frozen=True)
class ReadinessResultDTO(QueryResultDTO):
    database: bool
    cache: bool

    @property
    def ready(self) -> bool:
        return self.database and self.cache
