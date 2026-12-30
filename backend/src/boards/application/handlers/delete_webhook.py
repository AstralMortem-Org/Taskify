from boards.application import access
from boards.application.commands import DeleteWebhookCommand
from boards.application.exceptions import WebhookNotFound
from boards.application.ports.uow import IBoardUnitOfWork
from boards.domain.enums import BoardRight
from shared.application.handlers import CommandHandler


class DeleteWebhookCommandHandler(CommandHandler[DeleteWebhookCommand, None]):
    def __init__(self, uow: IBoardUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: DeleteWebhookCommand) -> None:
        async with self._uow:
            webhook = await self._uow.webhooks.get(cmd.webhook_id)
            if webhook is None:
                raise WebhookNotFound({"webhook_id": str(cmd.webhook_id)})
            await access.get_board(
                self._uow, webhook.board_id, cmd.user_id, BoardRight.MANAGE
            )
            await self._uow.webhooks.delete(webhook)
            await self._uow.commit()
