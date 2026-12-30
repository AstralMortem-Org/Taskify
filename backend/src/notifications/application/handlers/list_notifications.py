from notifications.application.ports.uow import INotificationUnitOfWork
from notifications.application.queries import (
    ListNotificationsQuery,
    NotificationResultDTO,
    NotificationsResultDTO,
)
from shared.application.handlers import QueryHandler
from users.application.ports.uow import IUserUnitOfWork
from users.application.queries import UserSummaryResultDTO

# shortcut: only the latest are shown, page them once somebody needs older ones
LIMIT = 50


class ListNotificationsQueryHandler(
    QueryHandler[ListNotificationsQuery, NotificationsResultDTO]
):
    def __init__(self, uow: INotificationUnitOfWork, users_uow: IUserUnitOfWork):
        self._uow = uow
        self._users_uow = users_uow

    async def handle(self, query: ListNotificationsQuery) -> NotificationsResultDTO:
        async with self._uow:
            items = await self._uow.notifications.list_latest(query.user_id, LIMIT)
            unread = await self._uow.notifications.count_unread(query.user_id)
        async with self._users_uow:
            users = await self._users_uow.users.list_by_ids(
                {item.actor_id for item in items if item.actor_id}
            )
        actors = {user.id: UserSummaryResultDTO.from_entity(user) for user in users}
        return NotificationsResultDTO(
            items=[
                NotificationResultDTO(
                    notification=item,
                    actor=actors.get(item.actor_id) if item.actor_id else None,
                )
                for item in items
            ],
            unread=unread,
        )
