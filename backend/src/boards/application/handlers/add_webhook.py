from boards.application import access
from boards.application.commands import AddWebhookCommand
from boards.application.exceptions import TooManyIntegrations, WebhookAddressRefused
from boards.application.ports.secrets import ISecrets
from boards.application.ports.uow import IBoardUnitOfWork
from boards.application.ports.webhook_sender import IWebhookSender
from boards.application.queries import WebhookResultDTO
from boards.domain.entities import Webhook
from boards.domain.enums import BoardRight
from boards.domain.ids import WebhookID
from shared.application.handlers import CommandHandler

MOST = 10


class AddWebhookCommandHandler(CommandHandler[AddWebhookCommand, WebhookResultDTO]):
    def __init__(
        self, uow: IBoardUnitOfWork, secrets: ISecrets, sender: IWebhookSender
    ):
        self._uow = uow
        self._secrets = secrets
        self._sender = sender

    async def handle(self, cmd: AddWebhookCommand) -> WebhookResultDTO:
        async with self._uow:
            board = await access.get_board(
                self._uow, cmd.board_id, cmd.user_id, BoardRight.MANAGE
            )
            if len(await self._uow.webhooks.list_by_board(board.id)) >= MOST:
                raise TooManyIntegrations({"most": MOST})
            if not await self._sender.is_allowed(cmd.url):
                raise WebhookAddressRefused({"url": cmd.url})
            webhook = Webhook(id=WebhookID(), board_id=board.id, url=cmd.url)
            await self._uow.webhooks.add(webhook)
            await self._uow.commit()
        return WebhookResultDTO.from_entity(
            webhook, self._secrets.derive("webhook", webhook.id.value)
        )
