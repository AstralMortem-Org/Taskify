from boards.application import access
from boards.application.commands import CreateLabelCommand
from boards.application.ports.uow import IBoardUnitOfWork
from boards.application.queries import LabelResultDTO
from boards.domain.entities import Label
from shared.application.handlers import CommandHandler


class CreateLabelCommandHandler(CommandHandler[CreateLabelCommand, LabelResultDTO]):
    def __init__(self, uow: IBoardUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: CreateLabelCommand) -> LabelResultDTO:
        async with self._uow:
            board = await access.get_board(self._uow, cmd.board_id, cmd.user_id)
            label = Label.create(board_id=board.id, name=cmd.name, color=cmd.color)
            await self._uow.labels.add(label)
            await self._uow.commit()
        return LabelResultDTO.from_entity(label)
