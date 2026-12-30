import smtplib
from unittest.mock import MagicMock

import pytest
from kombu.exceptions import OperationalError

from shared.application.exceptions import ServiceUnavailable
from shared.infrastructure.config import EmailConfig, SMTPSecurity
from shared.infrastructure.email import QueuedEmailSender, SMTPEmailSender


@pytest.fixture
def smtp(monkeypatch):
    client = MagicMock()
    client.__enter__.return_value = client
    monkeypatch.setattr(smtplib, "SMTP", MagicMock(return_value=client))
    return client


async def test_delivers_over_starttls_with_a_safe_subject(smtp):
    config = EmailConfig(
        SMTP_HOST="mail.test", SMTP_USERNAME="u", SMTP_PASSWORD="p", SENDER="a@b.test"
    )

    await SMTPEmailSender(config).send(
        to="x@example.com", subject="Join Evil\r\nBcc: y@example.com", body="Hi"
    )

    smtp.starttls.assert_called_once()
    smtp.login.assert_called_once_with("u", "p")
    message = smtp.send_message.call_args.args[0]
    assert message["Subject"] == "Join Evil Bcc: y@example.com"
    assert message["Bcc"] is None


async def test_plain_server_gets_neither_tls_nor_login(smtp):
    config = EmailConfig(SMTP_HOST="mail.test", SMTP_SECURITY=SMTPSecurity.NONE)

    await SMTPEmailSender(config).send(to="x@example.com", subject="S", body="B")

    smtp.starttls.assert_not_called()
    smtp.login.assert_not_called()


async def test_broker_outage_is_reported_as_unavailable():
    producer = MagicMock()
    producer.send_task.side_effect = OperationalError

    with pytest.raises(ServiceUnavailable):
        await QueuedEmailSender(producer).send(to="x", subject="S", body="B")
