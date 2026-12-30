from boards.application import history
from boards.application.commands import ClearTimerCommand
from boards.application.ports.uow import IBoardUnitOfWork
from shared.application.handlers import CommandHandler


class ClearTimerCommandHandler(CommandHandler[ClearTimerCommand, None]):
    def __init__(self, uow: IBoardUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: ClearTimerCommand) -> None:
        async with self._uow:
            await self._uow.timers.delete(cmd.card_id, cmd.user_id)
            self._uow.announce(history.user_topic(cmd.user_id))
            await self._uow.commit()
