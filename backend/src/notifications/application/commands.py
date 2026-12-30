from collections.abc import Sequence
from dataclasses import dataclass

from notifications.domain.ids import NotificationID
from shared.application.commands import Command
from users.domain.ids import UserID


@dataclass(slots=True, frozen=True)
class MarkReadCommand(Command):
    user_id: UserID
    ids: Sequence[NotificationID] | None  # None: all of them


@dataclass(slots=True, frozen=True)
class SendNotificationEmailsCommand(Command):
    pass
