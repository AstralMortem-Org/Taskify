from celery import shared_task

from notifications.application.commands import SendNotificationEmailsCommand
from notifications.presentation import providers
from shared.infrastructure.celery.di import inject_fastapi
from shared.infrastructure.celery.runtime import get_runtime


@shared_task(name="notifications.send_emails", ignore_result=True)
def send_notification_emails() -> None:
    get_runtime().run(_send_notification_emails())


@inject_fastapi
async def _send_notification_emails(
    handler: providers.SendNotificationEmailsCommandHandlerDep,
) -> None:
    await handler.handle(SendNotificationEmailsCommand())
