from boards.application import access
from boards.application.ports.uow import IBoardUnitOfWork
from boards.application.queries import (
    BoardDetailResultDTO,
    BoardResultDTO,
    GetBoardQuery,
    LabelResultDTO,
    ListResultDTO,
)
from boards.domain.entities import Board
from shared.application.handlers import QueryHandler
from users.application.ports.uow import IUserUnitOfWork
from users.application.queries import UserSummaryResultDTO
from users.domain.ids import UserID


class GetBoardQueryHandler(QueryHandler[GetBoardQuery, BoardDetailResultDTO]):
    def __init__(self, uow: IBoardUnitOfWork, users_uow: IUserUnitOfWork):
        self._uow = uow
        self._users_uow = users_uow

    async def handle(self, query: GetBoardQuery) -> BoardDetailResultDTO:
        async with self._uow:
            board = await access.get_board(self._uow, query.board_id, query.user_id)
            lists = await self._uow.lists.list_by_board(board.id)
            cards = await self._uow.cards.list_by_board(board.id)
            counts = await self._uow.cards.count_details(board.id)
            labels = await self._uow.labels.list_by_board(board.id)
        people = await self._get_people(board)
        return BoardDetailResultDTO(
            board=BoardResultDTO.from_entity(board),
            lists=[ListResultDTO.from_entity(item, cards, counts) for item in lists],
            labels=[LabelResultDTO.from_entity(label) for label in labels],
            owner=people.pop(board.owner_id),
            members=sorted(people.values(), key=lambda user: user.username),
        )

    async def _get_people(self, board: Board) -> dict[UserID, UserSummaryResultDTO]:
        async with self._users_uow:
            users = await self._users_uow.users.list_by_ids(
                {board.owner_id, *board.member_ids}
            )
        return {user.id: UserSummaryResultDTO.from_entity(user) for user in users}
