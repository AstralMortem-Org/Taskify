from boards.application.handlers.set_background_image import BACKGROUNDS
from boards.application.queries import GetBackgroundUrlQuery
from shared.application.handlers import QueryHandler
from shared.application.ports.storage import IStorage


class GetBackgroundUrlQueryHandler(QueryHandler[GetBackgroundUrlQuery, str]):
    def __init__(self, storage: IStorage):
        self._storage = storage

    async def handle(self, query: GetBackgroundUrlQuery) -> str:
        return await self._storage.create_download_url(BACKGROUNDS.join(query.name))
