from boards.application import access
from boards.application.commands import DeleteWorklogCommand
from boards.application.ports.uow import IBoardUnitOfWork
from shared.application.handlers import CommandHandler


class DeleteWorklogCommandHandler(CommandHandler[DeleteWorklogCommand, None]):
    def __init__(self, uow: IBoardUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: DeleteWorklogCommand) -> None:
        async with self._uow:
            worklog, board = await access.get_worklog(
                self._uow, cmd.worklog_id, cmd.user_id
            )
            if worklog.author_id != cmd.user_id:
                await access.require_manager(self._uow, board, cmd.user_id)
            await self._uow.worklogs.delete(worklog)
            await self._uow.commit()
