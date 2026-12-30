from boards.application import access
from boards.application.history import user_topic
from boards.application.ports.uow import IBoardUnitOfWork
from boards.application.queries import GetEventTopicsQuery
from boards.domain.enums import BoardRight
from shared.application.handlers import QueryHandler


class GetEventTopicsQueryHandler(QueryHandler[GetEventTopicsQuery, list[str]]):
    """What a browser may listen to: the user's notifications and one open board."""

    def __init__(self, uow: IBoardUnitOfWork):
        self._uow = uow

    async def handle(self, query: GetEventTopicsQuery) -> list[str]:
        topics = [user_topic(query.user_id)]
        if query.board_id is not None:
            async with self._uow:
                board = await access.get_board(
                    self._uow, query.board_id, query.user_id, BoardRight.VIEW
                )
            topics.append(access.board_topic(board.id))
        return topics
