from collections.abc import Callable
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from notifications.application.handlers.list_notifications import (
    ListNotificationsQueryHandler,
)
from notifications.application.handlers.mark_read import MarkReadCommandHandler
from notifications.application.handlers.send_notification_emails import (
    SendNotificationEmailsCommandHandler,
)
from notifications.application.ports.notifier import INotifier
from notifications.application.ports.uow import INotificationUnitOfWork
from notifications.infrastructure.repository import SANotifier
from notifications.infrastructure.uow import SANotificationUnitOfWork
from shared.presentation.http.wiring import ConfigDep, ContainerDep, EmailSenderDep
from users.presentation.providers import UOWDep as UsersUOWDep

# ============ ADAPTERS ======================================

# For units of work of other modules: writes inside their transaction.
notifier: Callable[[AsyncSession], INotifier] = SANotifier


async def get_uow(container: ContainerDep):
    return SANotificationUnitOfWork(container.session_maker)


UOWDep = Annotated[INotificationUnitOfWork, Depends(get_uow)]

# ============ HANDLERS ======================================


async def list_notifications_query_handler(uow: UOWDep, users_uow: UsersUOWDep):
    return ListNotificationsQueryHandler(uow, users_uow)


ListNotificationsQueryHandlerDep = Annotated[
    ListNotificationsQueryHandler, Depends(list_notifications_query_handler)
]


async def mark_read_command_handler(uow: UOWDep):
    return MarkReadCommandHandler(uow)


MarkReadCommandHandlerDep = Annotated[
    MarkReadCommandHandler, Depends(mark_read_command_handler)
]


async def send_notification_emails_command_handler(
    uow: UOWDep, users_uow: UsersUOWDep, email_sender: EmailSenderDep, config: ConfigDep
):
    return SendNotificationEmailsCommandHandler(
        uow, users_uow, email_sender, config.app.frontend_url
    )


SendNotificationEmailsCommandHandlerDep = Annotated[
    SendNotificationEmailsCommandHandler,
    Depends(send_notification_emails_command_handler),
]
