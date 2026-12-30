from boards.application import access, history
from boards.application.commands import RunTimerCommand
from boards.application.ports.uow import IBoardUnitOfWork
from boards.domain.entities import Timer
from shared.application.handlers import CommandHandler


class RunTimerCommandHandler(CommandHandler[RunTimerCommand, None]):
    def __init__(self, uow: IBoardUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: RunTimerCommand) -> None:
        async with self._uow:
            timer = await self._uow.timers.get(cmd.card_id, cmd.user_id)
            if cmd.run:
                await access.get_card(self._uow, cmd.card_id, cmd.user_id)
                timer = timer or Timer(card_id=cmd.card_id, user_id=cmd.user_id)
                timer.start()
            elif timer is not None:
                timer.stop()
            else:
                return
            await self._uow.timers.save(timer)
            self._uow.announce(history.user_topic(cmd.user_id))
            await self._uow.commit()
