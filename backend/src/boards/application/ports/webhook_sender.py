from collections.abc import Mapping
from dataclasses import dataclass
from typing import Protocol


@dataclass(slots=True, frozen=True)
class SendResult:
    status: int | None
    error: str | None


class IWebhookSender(Protocol):
    """Never connects to an address inside our own network."""

    async def is_allowed(self, url: str) -> bool: ...
    async def send(
        self, url: str, body: bytes, headers: Mapping[str, str]
    ) -> SendResult: ...
