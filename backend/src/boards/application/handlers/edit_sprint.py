from boards.application import access
from boards.application.commands import EditSprintCommand
from boards.application.ports.uow import IBoardUnitOfWork
from boards.application.queries import SprintResultDTO
from shared.application.handlers import CommandHandler


class EditSprintCommandHandler(CommandHandler[EditSprintCommand, SprintResultDTO]):
    def __init__(self, uow: IBoardUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: EditSprintCommand) -> SprintResultDTO:
        async with self._uow:
            sprint, _, _ = await access.get_sprint(
                self._uow, cmd.sprint_id, cmd.user_id, lock=True
            )
            sprint.edit(
                name=cmd.name,
                goal=cmd.goal,
                start_date=cmd.start_date,
                end_date=cmd.end_date,
            )
            await self._uow.sprints.update(sprint)
            await self._uow.commit()
        return SprintResultDTO.from_entity(sprint)
