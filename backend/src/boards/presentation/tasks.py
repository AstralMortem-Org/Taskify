from celery import shared_task

from boards.application.commands import DeliverWebhooksCommand, RemindDueCardsCommand
from boards.presentation import providers
from shared.infrastructure.celery.di import inject_fastapi
from shared.infrastructure.celery.runtime import get_runtime


@shared_task(name="boards.remind_due_cards", ignore_result=True)
def remind_due_cards() -> None:
    get_runtime().run(_remind_due_cards())


@inject_fastapi
async def _remind_due_cards(
    handler: providers.RemindDueCardsCommandHandlerDep,
) -> None:
    await handler.handle(RemindDueCardsCommand())


@shared_task(name="boards.deliver_webhooks", ignore_result=True)
def deliver_webhooks() -> None:
    get_runtime().run(_deliver_webhooks())


@inject_fastapi
async def _deliver_webhooks(
    handler: providers.DeliverWebhooksCommandHandlerDep,
) -> None:
    await handler.handle(DeliverWebhooksCommand())
