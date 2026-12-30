"""Tasks every module may queue. ``worker.py`` registers them."""

from celery import shared_task

from shared.infrastructure.celery.runtime import get_runtime
from shared.infrastructure.config import get_config
from shared.infrastructure.email import SEND_EMAIL_TASK, SMTPEmailSender


@shared_task(
    name=SEND_EMAIL_TASK,
    autoretry_for=(OSError,),  # smtplib's errors included
    retry_backoff=30,
    max_retries=6,
)
def send_email(*, to: str, subject: str, body: str) -> None:
    sender = SMTPEmailSender(get_config().email)
    get_runtime().run(sender.send(to=to, subject=subject, body=body))
