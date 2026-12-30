import asyncio
import hashlib
import hmac
import json

from boards.application.commands import DeliverWebhooksCommand
from boards.application.ports.secrets import ISecrets
from boards.application.ports.uow import IBoardUnitOfWork
from boards.application.ports.webhook_sender import IWebhookSender, SendResult
from boards.domain.repository import Delivery
from shared.application.handlers import CommandHandler

BATCH = 50


class DeliverWebhooksCommandHandler(CommandHandler[DeliverWebhooksCommand, None]):
    """At least once, not always in order: receivers have the id and the time."""

    def __init__(
        self, uow: IBoardUnitOfWork, secrets: ISecrets, sender: IWebhookSender
    ):
        self._uow = uow
        self._secrets = secrets
        self._sender = sender

    async def handle(self, cmd: DeliverWebhooksCommand) -> None:
        async with self._uow:
            deliveries = await self._uow.webhooks.claim(BATCH)
            await self._uow.commit()
        if not deliveries:
            return
        # No transaction stays open while strangers take their time.
        results = await asyncio.gather(*(self._send(item) for item in deliveries))
        async with self._uow:
            for delivery, result in zip(deliveries, results):
                await self._uow.webhooks.settle(
                    delivery, status=result.status, error=result.error
                )
            await self._uow.commit()

    async def _send(self, delivery: Delivery) -> SendResult:
        body = json.dumps(delivery.payload).encode()
        secret = self._secrets.derive("webhook", delivery.webhook_id.value)
        signature = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
        return await self._sender.send(
            delivery.url,
            body,
            {
                "Content-Type": "application/json",
                "User-Agent": "Taskify-Webhook",
                "X-Taskify-Event": delivery.payload["event"],
                "X-Taskify-Delivery": str(delivery.id),
                "X-Taskify-Signature-256": f"sha256={signature}",
            },
        )
