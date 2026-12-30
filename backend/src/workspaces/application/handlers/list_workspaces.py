from shared.application.handlers import QueryHandler
from workspaces.application.ports.uow import IWorkspaceUnitOfWork
from workspaces.application.queries import ListWorkspacesQuery, WorkspaceResultDTO


class ListWorkspacesQueryHandler(
    QueryHandler[ListWorkspacesQuery, list[WorkspaceResultDTO]]
):
    def __init__(self, uow: IWorkspaceUnitOfWork):
        self._uow = uow

    async def handle(self, query: ListWorkspacesQuery) -> list[WorkspaceResultDTO]:
        async with self._uow:
            workspaces = await self._uow.workspaces.list_for_user(query.user_id)
        return [
            WorkspaceResultDTO.from_entity(item, query.user_id) for item in workspaces
        ]
