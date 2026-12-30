from boards.application import access, planning
from boards.application.commands import DeleteSprintCommand
from boards.application.exceptions import WrongSprintStatus
from boards.application.ports.uow import IBoardUnitOfWork
from boards.domain.enums import SprintStatus
from shared.application.handlers import CommandHandler


class DeleteSprintCommandHandler(CommandHandler[DeleteSprintCommand, None]):
    def __init__(self, uow: IBoardUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: DeleteSprintCommand) -> None:
        async with self._uow:
            sprint, board, _ = await access.get_sprint(
                self._uow, cmd.sprint_id, cmd.user_id, lock=True
            )
            if sprint.status is not SprintStatus.PLANNED:
                raise WrongSprintStatus({"sprint_id": str(sprint.id)})
            await planning.move(
                self._uow,
                await self._uow.cards.list_planned(board.id, sprint.id),
                board,
                cmd.user_id,
                source=sprint,
                target=None,
                in_backlog=True,
            )
            await self._uow.sprints.delete(sprint)
            await self._uow.commit()
