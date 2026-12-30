from shared.application.ports.email import IEmailSender
from shared.infrastructure.observability import get_logger

logger = get_logger("email")


class ConsoleEmailSender(IEmailSender):
    """Logs emails instead of delivering them — the zero-dependency default.

    Swap this for a real backend (SMTP via aiosmtplib, or SES via the existing
    aioboto3 session) by implementing IEmailSender and binding it in wiring.py.
    """

    async def send(self, *, to: str, subject: str, body: str) -> None:
        logger.info("email.send", to=to, subject=subject, body=body)
