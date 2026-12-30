from boards.application import access
from boards.application.ports.uow import IBoardUnitOfWork
from boards.application.queries import (
    BoardDetailResultDTO,
    BoardPersonResultDTO,
    BoardResultDTO,
    CardBriefResultDTO,
    GetBoardQuery,
    LabelResultDTO,
    ListResultDTO,
    SprintResultDTO,
    ViewResultDTO,
)
from boards.domain.enums import BoardRight, SprintStatus
from shared.application.handlers import QueryHandler
from users.application.ports.uow import IUserUnitOfWork
from users.application.queries import UserSummaryResultDTO


class GetBoardQueryHandler(QueryHandler[GetBoardQuery, BoardDetailResultDTO]):
    def __init__(self, uow: IBoardUnitOfWork, users_uow: IUserUnitOfWork):
        self._uow = uow
        self._users_uow = users_uow

    async def handle(self, query: GetBoardQuery) -> BoardDetailResultDTO:
        async with self._uow:
            board = await access.get_board(
                self._uow, query.board_id, query.user_id, BoardRight.VIEW
            )
            rights = await access.list_people(self._uow, board)
            lists = await self._uow.lists.list_by_board(board.id)
            cards = await self._uow.cards.list_on_board(board.id)
            counts = await self._uow.cards.count_details(board.id)
            labels = await self._uow.labels.list_by_board(board.id)
            sprints = await self._uow.sprints.list_by_board(board.id)
            epics = await self._uow.cards.list_epics(board.id)
            views = await self._uow.views.list_by_board(board.id)
        async with self._users_uow:
            users = await self._users_uow.users.list_by_ids(rights)
        return BoardDetailResultDTO(
            board=BoardResultDTO.from_entity(board),
            lists=[ListResultDTO.from_entity(item, cards, counts) for item in lists],
            labels=[LabelResultDTO.from_entity(label) for label in labels],
            views=[ViewResultDTO.from_entity(view) for view in views],
            sprints=[
                SprintResultDTO.from_entity(sprint)
                for sprint in sprints
                if sprint.status is not SprintStatus.COMPLETED
            ],
            epics=[CardBriefResultDTO.from_entity(card) for card in epics],
            right=rights[query.user_id],
            people=[
                BoardPersonResultDTO(
                    person=UserSummaryResultDTO.from_entity(user),
                    right=rights[user.id],
                    role=board.members.get(user.id),
                )
                for user in sorted(users, key=lambda user: user.username)
            ],
        )
