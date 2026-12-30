from boards.application import access
from boards.application.commands import CreateListCommand
from boards.application.ports.uow import IBoardUnitOfWork
from boards.application.queries import ListResultDTO
from boards.domain.entities import BoardList
from boards.domain.ordering import next_position
from shared.application.handlers import CommandHandler


class CreateListCommandHandler(CommandHandler[CreateListCommand, ListResultDTO]):
    def __init__(self, uow: IBoardUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: CreateListCommand) -> ListResultDTO:
        async with self._uow:
            board = await access.get_board(self._uow, cmd.board_id, cmd.user_id)
            siblings = await self._uow.lists.list_by_board(board.id)
            board_list = BoardList.create(
                board_id=board.id, title=cmd.title, position=next_position(siblings)
            )
            await self._uow.lists.add(board_list)
            await self._uow.commit()
        return ListResultDTO.from_entity(board_list)
