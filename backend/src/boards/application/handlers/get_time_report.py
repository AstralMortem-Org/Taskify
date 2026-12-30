from datetime import timedelta

from boards.application.ports.uow import IBoardUnitOfWork
from boards.application.queries import GetTimeReportQuery, TimeReportResultDTO
from shared.application.handlers import QueryHandler
from users.application.ports.uow import IUserUnitOfWork
from users.application.queries import UserSummaryResultDTO
from workspaces.application.exceptions import WorkspaceAdminRequired, WorkspaceNotFound
from workspaces.application.ports.uow import IWorkspaceUnitOfWork
from workspaces.domain.enums import WorkspaceRole

# The page adds the rest up as "other cards".
CARDS_SHOWN = 100


class GetTimeReportQueryHandler(QueryHandler[GetTimeReportQuery, TimeReportResultDTO]):
    def __init__(
        self,
        uow: IBoardUnitOfWork,
        users_uow: IUserUnitOfWork,
        workspaces_uow: IWorkspaceUnitOfWork,
    ):
        self._uow = uow
        self._users_uow = users_uow
        self._workspaces_uow = workspaces_uow

    async def handle(self, query: GetTimeReportQuery) -> TimeReportResultDTO:
        user_id = query.user_id
        async with self._workspaces_uow:
            workspace = await self._workspaces_uow.workspaces.get(query.workspace_id)
        extra = {"workspace_id": str(query.workspace_id)}
        if workspace is None or user_id not in workspace.roles:
            raise WorkspaceNotFound(extra)
        shows_others = workspace.shows_time_of_others(user_id)
        member_id = query.member_id or user_id
        if member_id != user_id and not shows_others:
            raise WorkspaceAdminRequired(extra)
        end = query.start + timedelta(days=query.days)
        async with self._uow:
            days = await self._uow.worklogs.sum_by_day(
                workspace.id, query.start, end, None if shows_others else user_id
            )
            cards = await self._uow.worklogs.sum_by_card(
                workspace.id,
                query.start,
                end,
                member_id,
                seen_by=user_id,
                roles=await self._uow.workspace_roles.list_for_user(user_id),
                limit=CARDS_SHOWN,
            )
        # Guests of a board and people who have left may have logged time as well.
        shown = {user_id} | {item.author_id for item in days}
        if shows_others:
            shown |= {
                id
                for id, role in workspace.roles.items()
                if role is not WorkspaceRole.VIEWER
            }
        async with self._users_uow:
            people = await self._users_uow.users.list_by_ids(shown)
        return TimeReportResultDTO(
            shows_others=shows_others,
            people=[
                UserSummaryResultDTO.from_entity(user)
                for user in sorted(people, key=lambda user: user.username)
            ],
            days=days,
            cards=cards,
        )
