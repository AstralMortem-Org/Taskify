from boards.application import access
from boards.application.commands import DeleteCardCommand
from boards.application.ports.uow import IBoardUnitOfWork
from boards.application.stored_files import delete_files
from boards.domain.entities import Activity
from boards.domain.enums import ActivityKind
from shared.application.handlers import CommandHandler
from shared.application.ports.storage import IStorage


class DeleteCardCommandHandler(CommandHandler[DeleteCardCommand, None]):
    def __init__(self, uow: IBoardUnitOfWork, storage: IStorage | None):
        self._uow = uow
        self._storage = storage

    async def handle(self, cmd: DeleteCardCommand) -> None:
        async with self._uow:
            card, board = await access.get_card(self._uow, cmd.card_id, cmd.user_id)
            await access.require_manager(self._uow, board, cmd.user_id)
            files = await self._uow.attachments.list_by_card(card.id)
            await self._uow.activities.add(
                Activity.record(card, cmd.user_id, ActivityKind.DELETED)
            )
            await self._uow.cards.delete(card)
            await self._uow.commit()
        await delete_files(self._storage, files)
