import pytest

from tests import factories as f
from users.application.commands import (
    ConfirmEmailCommand,
    RequestEmailVerificationCommand,
)
from users.application.exceptions import InvalidToken
from users.application.handlers.confirm_email import ConfirmEmailCommandHandler
from users.application.handlers.request_email_verification import (
    RequestEmailVerificationCommandHandler,
)
from users.domain.value_objects import Email


async def _token_from_email(uow, tokens, email_sender) -> str:
    await RequestEmailVerificationCommandHandler(
        uow, tokens, email_sender, "https://app.test"
    ).handle(RequestEmailVerificationCommand(f.USER_ID))
    body = email_sender.sent[0].body
    assert "https://app.test/auth/verify-email?token=" in body
    return body.split("token=")[1].split()[0]


async def test_link_from_the_email_verifies_the_address(uow, tokens, email_sender):
    user = f.make_user(email_verified=False)
    uow.users.seed(user)
    token = await _token_from_email(uow, tokens, email_sender)

    await ConfirmEmailCommandHandler(uow, tokens).handle(ConfirmEmailCommand(token))

    assert user.email_verified


async def test_link_is_useless_after_the_address_changed(uow, tokens, email_sender):
    user = f.make_user(email_verified=False)
    uow.users.seed(user)
    token = await _token_from_email(uow, tokens, email_sender)
    user.update_profile(email=Email("victim@example.com"))

    with pytest.raises(InvalidToken):
        await ConfirmEmailCommandHandler(uow, tokens).handle(ConfirmEmailCommand(token))

    assert not user.email_verified


async def test_a_verified_user_gets_no_email(uow, tokens, email_sender):
    uow.users.seed(f.make_user())

    await RequestEmailVerificationCommandHandler(uow, tokens, email_sender, "x").handle(
        RequestEmailVerificationCommand(f.USER_ID)
    )

    assert email_sender.sent == []


def test_a_new_address_has_to_be_verified_again():
    user = f.make_user()
    user.update_profile(email=user.email)
    assert user.email_verified

    user.update_profile(email=Email("new@example.com"))
    assert not user.email_verified
