from boards.application import access
from boards.application.commands import WatchCardCommand
from boards.application.ports.uow import IBoardUnitOfWork
from boards.domain.enums import BoardRight
from shared.application.handlers import CommandHandler


class WatchCardCommandHandler(CommandHandler[WatchCardCommand, None]):
    def __init__(self, uow: IBoardUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: WatchCardCommand) -> None:
        async with self._uow:
            card, _ = await access.get_card(
                self._uow, cmd.card_id, cmd.user_id, BoardRight.VIEW
            )
            if cmd.watch:
                await self._uow.watchers.add(card.id, [cmd.user_id])
            else:
                await self._uow.watchers.remove(card.id, cmd.user_id)
            await self._uow.commit()
