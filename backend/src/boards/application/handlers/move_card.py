from boards.application import access
from boards.application.commands import MoveCardCommand
from boards.application.exceptions import ListNotFound
from boards.application.ports.uow import IBoardUnitOfWork
from boards.domain.ordering import place
from shared.application.handlers import CommandHandler


class MoveCardCommandHandler(CommandHandler[MoveCardCommand, None]):
    def __init__(self, uow: IBoardUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: MoveCardCommand) -> None:
        async with self._uow:
            card, board = await access.get_card(self._uow, cmd.card_id, cmd.user_id)
            target = await self._uow.lists.get(cmd.list_id)
            if target is None or target.board_id != board.id:
                raise ListNotFound({"list_id": str(cmd.list_id)})
            siblings = await self._uow.cards.list_by_list(target.id)
            card.move_to(target.id)
            await self._uow.cards.save_positions(place(siblings, card, cmd.position))
            await self._uow.commit()
