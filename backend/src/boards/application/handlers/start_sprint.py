from boards.application import access
from boards.application.commands import StartSprintCommand
from boards.application.exceptions import AnotherSprintActive, WrongSprintStatus
from boards.application.ports.uow import IBoardUnitOfWork
from boards.domain.enums import SprintStatus
from shared.application.handlers import CommandHandler


class StartSprintCommandHandler(CommandHandler[StartSprintCommand, None]):
    def __init__(self, uow: IBoardUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: StartSprintCommand) -> None:
        async with self._uow:
            sprint, _, sprints = await access.get_sprint(
                self._uow, cmd.sprint_id, cmd.user_id, lock=True
            )
            if sprint.status is not SprintStatus.PLANNED:
                raise WrongSprintStatus({"sprint_id": str(sprint.id)})
            if any(other.status is SprintStatus.ACTIVE for other in sprints):
                raise AnotherSprintActive()
            sprint.start()
            await self._uow.sprints.update(sprint)
            await self._uow.commit()
