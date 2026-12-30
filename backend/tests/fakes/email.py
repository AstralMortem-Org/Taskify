"""In-memory :class:`IEmailSender` that records what it was asked to send."""

from dataclasses import dataclass

from shared.application.ports.email import IEmailSender


@dataclass(slots=True)
class SentEmail:
    to: str
    subject: str
    body: str


class FakeEmailSender(IEmailSender):
    def __init__(self) -> None:
        self.sent: list[SentEmail] = []

    async def send(self, *, to: str, subject: str, body: str) -> None:
        self.sent.append(SentEmail(to=to, subject=subject, body=body))
