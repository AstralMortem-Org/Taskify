import asyncio
import smtplib
import ssl
from email.message import EmailMessage

from celery import Celery
from kombu.exceptions import OperationalError  # type: ignore[import-untyped]

from shared.application.exceptions import ServiceUnavailable
from shared.application.ports.email import IEmailSender
from shared.infrastructure.config import EmailConfig, SMTPSecurity
from shared.infrastructure.observability import get_logger

logger = get_logger("email")

SEND_EMAIL_TASK = "email.send"


class ConsoleEmailSender(IEmailSender):
    """Logs emails instead of delivering them, for as long as no SMTP server is set."""

    async def send(self, *, to: str, subject: str, body: str) -> None:
        logger.info("email.send", to=to, subject=subject, body=body)


class QueuedEmailSender(IEmailSender):
    """Leaves the delivery to the Celery worker: a slow mail server must not hold up
    a request, nor reveal by its timing whether an address is registered."""

    def __init__(self, producer: Celery):
        self._producer = producer

    async def send(self, *, to: str, subject: str, body: str) -> None:
        kwargs = {"to": to, "subject": subject, "body": body}
        try:
            await asyncio.to_thread(
                self._producer.send_task, SEND_EMAIL_TASK, kwargs=kwargs, retry=False
            )
        except OperationalError as exc:
            raise ServiceUnavailable(msg="Email could not be queued") from exc


class SMTPEmailSender(IEmailSender):
    def __init__(self, config: EmailConfig):
        self._config = config

    async def send(self, *, to: str, subject: str, body: str) -> None:
        await asyncio.to_thread(self._send, to, subject, body)

    def _send(self, to: str, subject: str, body: str) -> None:
        message = EmailMessage()
        message["From"] = self._config.sender
        message["To"] = to
        # Names chosen by users end up here; a header cannot hold a line break.
        message["Subject"] = " ".join(subject.split())
        message.set_content(body)

        config = self._config
        tls = ssl.create_default_context()
        with (
            smtplib.SMTP_SSL(
                config.smtp_host, config.smtp_port, timeout=20, context=tls
            )
            if config.smtp_security is SMTPSecurity.TLS
            else smtplib.SMTP(config.smtp_host, config.smtp_port, timeout=20)
        ) as smtp:
            if config.smtp_security is SMTPSecurity.STARTTLS:
                smtp.starttls(context=tls)
            if config.smtp_username:
                smtp.login(
                    config.smtp_username, config.smtp_password.get_secret_value()
                )
            smtp.send_message(message)
