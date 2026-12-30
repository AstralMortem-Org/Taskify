from boards.application import access
from boards.application.ports.uow import IBoardUnitOfWork
from boards.application.queries import (
    AutomationResultDTO,
    GetIntegrationsQuery,
    GitHubConnectionResultDTO,
    IntegrationsResultDTO,
    WebhookResultDTO,
)
from boards.domain.enums import BoardRight
from shared.application.handlers import QueryHandler


class GetIntegrationsQueryHandler(
    QueryHandler[GetIntegrationsQuery, IntegrationsResultDTO]
):
    def __init__(self, uow: IBoardUnitOfWork):
        self._uow = uow

    async def handle(self, query: GetIntegrationsQuery) -> IntegrationsResultDTO:
        async with self._uow:
            board = await access.get_board(
                self._uow, query.board_id, query.user_id, BoardRight.MANAGE
            )
            automations = await self._uow.automations.list_by_board(board.id)
            webhooks = await self._uow.webhooks.list_by_board(board.id)
            github = await self._uow.github.get_by_board(board.id)
        return IntegrationsResultDTO(
            automations=[AutomationResultDTO.from_entity(item) for item in automations],
            webhooks=[WebhookResultDTO.from_entity(item) for item in webhooks],
            github=GitHubConnectionResultDTO(github.id) if github else None,
        )
