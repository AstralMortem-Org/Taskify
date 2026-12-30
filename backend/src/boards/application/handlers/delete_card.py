from boards.application import access
from boards.application.commands import DeleteCardCommand
from boards.application.ports.uow import IBoardUnitOfWork
from shared.application.handlers import CommandHandler


class DeleteCardCommandHandler(CommandHandler[DeleteCardCommand, None]):
    def __init__(self, uow: IBoardUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: DeleteCardCommand) -> None:
        async with self._uow:
            card, board = await access.get_card(self._uow, cmd.card_id, cmd.user_id)
            access.require_owner(board, cmd.user_id)
            await self._uow.cards.delete(card)
            await self._uow.commit()
