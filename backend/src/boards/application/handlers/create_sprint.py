from boards.application import access
from boards.application.commands import CreateSprintCommand
from boards.application.ports.uow import IBoardUnitOfWork
from boards.application.queries import SprintResultDTO
from boards.domain.entities import Sprint
from shared.application.handlers import CommandHandler


class CreateSprintCommandHandler(CommandHandler[CreateSprintCommand, SprintResultDTO]):
    def __init__(self, uow: IBoardUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: CreateSprintCommand) -> SprintResultDTO:
        async with self._uow:
            board = await access.get_board(self._uow, cmd.board_id, cmd.user_id)
            sprint = Sprint.create(board_id=board.id, name=cmd.name)
            await self._uow.sprints.add(sprint)
            await self._uow.commit()
        return SprintResultDTO.from_entity(sprint)
