from collections import defaultdict
from datetime import timedelta

from notifications.application.commands import SendNotificationEmailsCommand
from notifications.application.ports.uow import INotificationUnitOfWork
from notifications.domain.entities import Notification
from shared.application.handlers import CommandHandler
from shared.application.ports.email import IEmailSender
from shared.domain import clock
from users.application.ports.uow import IUserUnitOfWork
from users.domain.entities import User
from users.domain.ids import UserID

# Whoever is in the app sees and reads a notification before it becomes an email.
DELAY = timedelta(minutes=10)
BATCH = 500


class SendNotificationEmailsCommandHandler(
    CommandHandler[SendNotificationEmailsCommand, None]
):
    """Sends everybody one email about all they have not read yet."""

    def __init__(
        self,
        uow: INotificationUnitOfWork,
        users_uow: IUserUnitOfWork,
        email_sender: IEmailSender,
        frontend_url: str,
    ):
        self._uow = uow
        self._users_uow = users_uow
        self._email = email_sender
        self._frontend_url = frontend_url

    async def handle(self, cmd: SendNotificationEmailsCommand) -> None:
        async with self._uow:
            claimed = await self._uow.notifications.claim_for_email(
                created_before=clock.now() - DELAY, limit=BATCH
            )
            # Before sending: a crash may lose an email, but never repeats one.
            await self._uow.commit()
        if not claimed:
            return
        by_user: dict[UserID, list[Notification]] = defaultdict(list)
        for item in claimed:
            by_user[item.user_id].append(item)
        async with self._users_uow:
            users = {
                user.id: user
                for user in await self._users_uow.users.list_by_ids(
                    {*by_user, *(item.actor_id for item in claimed if item.actor_id)}
                )
            }
        for user_id, items in by_user.items():
            user = users.get(user_id)
            if user and user.email_verified and user.email_notifications:
                await self._send(user, items, users)

    async def _send(
        self, user: User, items: list[Notification], users: dict[UserID, User]
    ) -> None:
        lines = [self._line(item, users) for item in items]
        await self._email.send(
            to=user.email.value,
            subject=lines[0] if len(items) == 1 else f"{len(items)} new notifications",
            body="\n\n".join(
                [
                    *(
                        f"{line}\n{self._frontend_url}{item.link}"
                        for line, item in zip(lines, items, strict=True)
                    ),
                    f"Turn these emails off: {self._frontend_url}/auth/profile",
                ]
            ),
        )

    def _line(self, item: Notification, users: dict[UserID, User]) -> str:
        actor = users.get(item.actor_id) if item.actor_id else None
        return (
            f"{actor.full_name or actor.username} {item.text}" if actor else item.text
        )
