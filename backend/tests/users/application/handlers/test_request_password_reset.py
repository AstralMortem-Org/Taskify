import pytest

from tests import factories as f
from users.application.handlers.request_password_reset import (
    RequestPasswordResetCommandHandler,
)
from users.domain.enums import TokenType


@pytest.fixture
def handler(uow, tokens, email_sender) -> RequestPasswordResetCommandHandler:
    return RequestPasswordResetCommandHandler(
        uow, tokens, email_sender, "https://app.test"
    )


class TestHandle:
    async def test_active_user_is_emailed_a_reset_token(
        self, handler, uow, tokens, email_sender
    ):
        user = f.make_user(email=f.EMAIL)
        uow.users.seed(user)

        await handler.handle(f.make_request_password_reset_command(email=f.EMAIL))

        assert len(email_sender.sent) == 1
        sent = email_sender.sent[0]
        assert sent.to == f.EMAIL
        token = sent.body.split("token=")[1].split()[0]
        assert tokens.decode(token).token_type is TokenType.PASSWORD_RESET
        assert uow.entered == 1
        assert uow.commits == 0

    async def test_unknown_email_sends_nothing(self, handler, uow, email_sender):
        await handler.handle(
            f.make_request_password_reset_command(email="nobody@example.com")
        )

        assert email_sender.sent == []
        assert uow.entered == 1
        assert uow.commits == 0

    async def test_inactive_user_sends_nothing(self, handler, uow, email_sender):
        uow.users.seed(f.make_user(email=f.EMAIL, is_active=False))

        await handler.handle(f.make_request_password_reset_command(email=f.EMAIL))

        assert email_sender.sent == []
        assert uow.commits == 0
