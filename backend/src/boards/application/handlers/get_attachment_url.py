from boards.application import access
from boards.application.ports.uow import IBoardUnitOfWork
from boards.application.queries import GetAttachmentUrlQuery
from boards.domain.enums import BoardRight
from shared.application.handlers import QueryHandler
from shared.application.ports.storage import IStorage
from shared.domain.storage import MediaKey


class GetAttachmentUrlQueryHandler(QueryHandler[GetAttachmentUrlQuery, str]):
    def __init__(self, uow: IBoardUnitOfWork, storage: IStorage):
        self._uow = uow
        self._storage = storage

    async def handle(self, query: GetAttachmentUrlQuery) -> str:
        async with self._uow:
            attachment, _, _ = await access.get_attachment(
                self._uow, query.attachment_id, query.user_id, BoardRight.VIEW
            )
        return await self._storage.create_download_url(
            MediaKey(attachment.storage_key), filename=attachment.filename
        )
