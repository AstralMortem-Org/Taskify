from datetime import timedelta

import pytest

from shared.domain import clock
from tests import factories as f
from users.application.commands import AuthTokensResultDTO
from users.application.exceptions import InvalidToken
from users.application.handlers.refresh import RefreshTokensCommandHandler
from users.domain.enums import TokenType


@pytest.fixture
def handler(uow, tokens, denylist) -> RefreshTokensCommandHandler:
    return RefreshTokensCommandHandler(uow, tokens, denylist)


class TestHandle:
    async def test_valid_refresh_token_issues_new_tokens(self, handler, uow, tokens):
        user = f.make_user()
        uow.users.seed(user)
        refresh = tokens.create_refresh_token(user.id, user.role)
        cmd = f.make_refresh_command(refresh_token=refresh)

        result = await handler.handle(cmd)

        assert result.access_token
        assert result.refresh_token
        assert uow.entered == 1

    async def test_access_token_is_rejected_before_touching_the_uow(
        self, handler, uow, tokens
    ):
        access = tokens.create_access_token(f.USER_ID, f.make_user().role)
        cmd = f.make_refresh_command(refresh_token=access)

        with pytest.raises(InvalidToken):
            await handler.handle(cmd)

        assert uow.entered == 0

    async def test_unknown_token_is_rejected_before_touching_the_uow(
        self, handler, uow
    ):
        cmd = f.make_refresh_command(refresh_token="garbage")

        with pytest.raises(InvalidToken):
            await handler.handle(cmd)

        assert uow.entered == 0

    async def test_missing_user_raises_invalid_token(self, handler, uow, tokens):
        refresh = tokens.create_refresh_token(f.USER_ID, f.make_user().role)
        cmd = f.make_refresh_command(refresh_token=refresh)

        with pytest.raises(InvalidToken):
            await handler.handle(cmd)

        assert uow.entered == 1
        assert uow.commits == 0

    async def test_inactive_user_raises_invalid_token(self, handler, uow, tokens):
        user = f.make_user(is_active=False)
        uow.users.seed(user)
        refresh = tokens.create_refresh_token(user.id, user.role)
        cmd = f.make_refresh_command(refresh_token=refresh)

        with pytest.raises(InvalidToken):
            await handler.handle(cmd)

        assert uow.commits == 0

    async def test_revoked_token_is_rejected_before_touching_the_uow(
        self, handler, uow, tokens, denylist
    ):
        user = f.make_user()
        uow.users.seed(user)
        refresh = tokens.create_refresh_token(user.id, user.role)
        await denylist.revoke(refresh, ttl_seconds=60)
        cmd = f.make_refresh_command(refresh_token=refresh)

        with pytest.raises(InvalidToken):
            await handler.handle(cmd)

        assert uow.entered == 0

    async def test_token_issued_before_user_logout_is_rejected(
        self, handler, uow, tokens, denylist
    ):
        user = f.make_user()
        uow.users.seed(user)
        refresh = tokens.create_refresh_token(user.id, user.role)
        # User logged out after this token was issued -> it is stale.
        await denylist.revoke_user_tokens_before(
            user.id, cutoff=clock.now() + timedelta(seconds=1), ttl_seconds=60
        )
        cmd = f.make_refresh_command(refresh_token=refresh)

        with pytest.raises(InvalidToken):
            await handler.handle(cmd)

        assert uow.entered == 0


class TestVerifyToken:
    async def test_returns_payload_for_a_refresh_token(self, handler, tokens):
        refresh = tokens.create_refresh_token(f.USER_ID, f.make_user().role)

        payload = await handler._verify_token(refresh)

        assert payload.user_id == f.USER_ID
        assert payload.token_type is TokenType.REFRESH

    async def test_access_token_raises_with_token_type_in_extra(self, handler, tokens):
        access = tokens.create_access_token(f.USER_ID, f.make_user().role)

        with pytest.raises(InvalidToken) as exc:
            await handler._verify_token(access)

        assert exc.value.extra["token_type"] == TokenType.ACCESS.value

    async def test_undecodable_token_raises(self, handler):
        with pytest.raises(InvalidToken):
            await handler._verify_token("not-a-real-token")


class TestGetUser:
    async def test_returns_active_user(self, handler, uow):
        user = f.make_user(is_active=True)
        uow.users.seed(user)

        assert await handler._get_user(user.id) == user

    async def test_missing_user_raises_invalid_token(self, handler):
        with pytest.raises(InvalidToken):
            await handler._get_user(f.USER_ID)

    async def test_inactive_user_raises_invalid_token(self, handler, uow):
        user = f.make_user(is_active=False)
        uow.users.seed(user)

        with pytest.raises(InvalidToken):
            await handler._get_user(user.id)


class TestIssueTokens:
    def test_returns_bearer_dto_with_both_tokens(self, handler):
        result = handler._issue_tokens(f.make_user())

        assert isinstance(result, AuthTokensResultDTO)
        assert result.access_token
        assert result.refresh_token
        assert result.token_type == "bearer"
