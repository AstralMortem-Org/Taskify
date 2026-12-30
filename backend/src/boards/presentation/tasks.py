from celery import shared_task

from boards.application.commands import RemindDueCardsCommand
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
