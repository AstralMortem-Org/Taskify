from boards.application import access, history
from boards.application.commands import LogWorkCommand
from boards.application.ports.uow import IBoardUnitOfWork
from boards.application.queries import WorklogResultDTO
from boards.domain.entities import Worklog
from boards.domain.enums import ActivityKind
from shared.application.handlers import CommandHandler


class LogWorkCommandHandler(CommandHandler[LogWorkCommand, WorklogResultDTO]):
    def __init__(self, uow: IBoardUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: LogWorkCommand) -> WorklogResultDTO:
        async with self._uow:
            card, board = await access.get_card(self._uow, cmd.card_id, cmd.user_id)
            worklog = Worklog.create(
                card_id=card.id,
                author_id=cmd.user_id,
                day=cmd.day,
                minutes=cmd.minutes,
                note=cmd.note,
            )
            await self._uow.worklogs.add(worklog)
            if cmd.clear_timer:
                await self._uow.timers.delete(card.id, cmd.user_id)
                self._uow.announce(history.user_topic(cmd.user_id))
            await history.record(
                self._uow,
                card,
                board,
                cmd.user_id,
                ActivityKind.LOGGED,
                minutes=cmd.minutes,
            )
            await self._uow.commit()
        return WorklogResultDTO.from_entity(worklog)
