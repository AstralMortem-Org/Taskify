import pytest

from shared.domain import clock
from tests import factories as f
from users.application.commands import ConfirmPasswordResetCommand
from users.application.exceptions import InvalidToken
from users.application.handlers.confirm_password_reset import (
    ConfirmPasswordResetCommandHandler,
)
from users.domain.enums import TokenType


@pytest.fixture
def handler(uow, tokens, hasher, denylist) -> ConfirmPasswordResetCommandHandler:
    return ConfirmPasswordResetCommandHandler(uow, tokens, hasher, denylist, 3600)


class TestHandle:
    async def test_valid_token_sets_new_password_and_commits(
        self, handler, uow, tokens, hasher
    ):
        user = f.make_user(password=f.PASSWORD)
        uow.users.seed(user)
        token = tokens.create_password_reset_token(user.id, user.role)
        cmd = f.make_confirm_password_reset_command(
            token=token, new_password="brand-new-pass"
        )

        await handler.handle(cmd)

        updated = await uow.users.get(user.id)
        assert await hasher.verify("brand-new-pass", updated.password)
        assert not await hasher.verify(f.PASSWORD, updated.password)
        assert uow.commits == 1

    async def test_wrong_token_type_raises_before_touching_the_uow(
        self, handler, uow, tokens
    ):
        access = tokens.create_access_token(f.USER_ID, f.make_user().role)
        cmd = f.make_confirm_password_reset_command(token=access)

        with pytest.raises(InvalidToken):
            await handler.handle(cmd)

        assert uow.entered == 0

    async def test_unknown_token_raises_before_touching_the_uow(self, handler, uow):
        cmd = f.make_confirm_password_reset_command(token="garbage")

        with pytest.raises(InvalidToken):
            await handler.handle(cmd)

        assert uow.entered == 0

    async def test_missing_user_raises_without_committing(self, handler, uow, tokens):
        user = f.make_user()
        token = tokens.create_password_reset_token(user.id, user.role)
        cmd = f.make_confirm_password_reset_command(token=token)

        with pytest.raises(InvalidToken):
            await handler.handle(cmd)

        assert uow.entered == 1
        assert uow.commits == 0

    async def test_inactive_user_raises_without_committing(self, handler, uow, tokens):
        user = f.make_user(is_active=False)
        uow.users.seed(user)
        token = tokens.create_password_reset_token(user.id, user.role)
        cmd = f.make_confirm_password_reset_command(token=token)

        with pytest.raises(InvalidToken):
            await handler.handle(cmd)

        assert uow.commits == 0


class TestVerifyToken:
    def test_password_reset_token_returns_payload(self, handler, tokens):
        token = tokens.create_password_reset_token(f.USER_ID, f.make_user().role)

        payload = handler._verify_token(token)

        assert payload.user_id == f.USER_ID
        assert payload.token_type is TokenType.PASSWORD_RESET

    def test_other_token_type_raises_with_type_in_extra(self, handler, tokens):
        refresh = tokens.create_refresh_token(f.USER_ID, f.make_user().role)

        with pytest.raises(InvalidToken) as exc:
            handler._verify_token(refresh)

        assert exc.value.extra["token_type"] == TokenType.REFRESH.value


async def test_reset_signs_everybody_else_out(handler, uow, tokens, denylist):
    user = f.make_user()
    uow.users.seed(user)
    before = clock.now()
    token = tokens.create_password_reset_token(user.id, user.role)

    await handler.handle(ConfirmPasswordResetCommand(token, "a new password"))

    assert await denylist.is_user_revoked(user.id, before)
