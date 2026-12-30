from boards.application import access, history
from boards.application.commands import DeleteListCommand
from boards.application.ports.uow import IBoardUnitOfWork
from boards.application.stored_files import delete_files
from boards.domain.enums import ActivityKind
from shared.application.handlers import CommandHandler
from shared.application.ports.storage import IStorage


class DeleteListCommandHandler(CommandHandler[DeleteListCommand, None]):
    def __init__(self, uow: IBoardUnitOfWork, storage: IStorage | None):
        self._uow = uow
        self._storage = storage

    async def handle(self, cmd: DeleteListCommand) -> None:
        async with self._uow:
            board_list, board = await access.get_list(
                self._uow, cmd.list_id, cmd.user_id
            )
            await access.require_manager(self._uow, board, cmd.user_id)
            files = await self._uow.attachments.list_by_list(board_list.id)
            for card in [
                *await self._uow.cards.list_by_list(board_list.id),
                *await self._uow.cards.list_archived(list_id=board_list.id),
            ]:
                await history.record(
                    self._uow, card, board, cmd.user_id, ActivityKind.DELETED
                )
            await self._uow.lists.delete(board_list)
            await self._uow.commit()
        await delete_files(self._storage, files)
