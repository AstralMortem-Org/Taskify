import pytest

from tests import factories as f
from users.application.commands import AuthTokensResultDTO
from users.application.exceptions import InvalidCredentials
from users.application.handlers.login import LoginCommandHandler


@pytest.fixture
def handler(uow, hasher, tokens) -> LoginCommandHandler:
    return LoginCommandHandler(uow, hasher, tokens)


class TestHandle:
    async def test_valid_credentials_returns_tokens_without_committing(
        self, handler, uow
    ):
        uow.users.seed(f.make_user(email=f.EMAIL, password=f.PASSWORD))
        cmd = f.make_login_command(login=f.EMAIL, password=f.PASSWORD)

        result = await handler.handle(cmd)

        assert result.access_token
        assert result.refresh_token
        assert uow.entered == 1
        assert uow.commits == 0

    async def test_username_works_as_login(self, handler, uow):
        uow.users.seed(f.make_user(username="ada"))

        assert (await handler.handle(f.make_login_command(login="ada"))).access_token

    async def test_unknown_email_raises_invalid_credentials(self, handler, uow):
        cmd = f.make_login_command(login="ghost@example.com")

        with pytest.raises(InvalidCredentials):
            await handler.handle(cmd)

        assert uow.commits == 0

    async def test_unknown_email_still_pays_for_a_hash_check(self, handler, hasher):
        cmd = f.make_login_command(login="ghost@example.com", password="guess")

        with pytest.raises(InvalidCredentials):
            await handler.handle(cmd)

        assert hasher.verify_calls == [("guess", None)]

    async def test_inactive_user_still_pays_for_a_hash_check(
        self, handler, uow, hasher
    ):
        uow.users.seed(f.make_user(email=f.EMAIL, password=f.PASSWORD, is_active=False))

        with pytest.raises(InvalidCredentials):
            await handler.handle(
                f.make_login_command(login=f.EMAIL, password=f.PASSWORD)
            )

        assert len(hasher.verify_calls) == 1

    async def test_wrong_password_raises_invalid_credentials(self, handler, uow):
        uow.users.seed(f.make_user(email=f.EMAIL, password=f.PASSWORD))
        cmd = f.make_login_command(login=f.EMAIL, password="wrong")

        with pytest.raises(InvalidCredentials):
            await handler.handle(cmd)

        assert uow.commits == 0

    async def test_inactive_user_cannot_log_in(self, handler, uow):
        uow.users.seed(f.make_user(email=f.EMAIL, password=f.PASSWORD, is_active=False))
        cmd = f.make_login_command(login=f.EMAIL, password=f.PASSWORD)

        with pytest.raises(InvalidCredentials):
            await handler.handle(cmd)

        assert uow.commits == 0


class TestGetUser:
    async def test_returns_user_matching_email(self, handler, uow):
        user = f.make_user(email=f.EMAIL)
        uow.users.seed(user)

        assert await handler._get_user(f.EMAIL, f.PASSWORD) == user

    async def test_missing_user_raises_invalid_credentials(self, handler):
        with pytest.raises(InvalidCredentials):
            await handler._get_user("ghost@example.com", f.PASSWORD)


class TestVerifyUser:
    async def test_active_user_with_correct_password_passes(self, handler):
        user = f.make_user(password=f.PASSWORD, is_active=True)

        # no raise == pass
        await handler._verify_user(user, f.PASSWORD)

    async def test_wrong_password_raises(self, handler):
        user = f.make_user(password=f.PASSWORD, is_active=True)

        with pytest.raises(InvalidCredentials):
            await handler._verify_user(user, "wrong")

    async def test_inactive_user_raises_even_with_correct_password(self, handler):
        user = f.make_user(password=f.PASSWORD, is_active=False)

        with pytest.raises(InvalidCredentials):
            await handler._verify_user(user, f.PASSWORD)


class TestIssueTokens:
    def test_returns_bearer_dto_with_both_tokens(self, handler):
        result = handler._issue_tokens(f.make_user())

        assert isinstance(result, AuthTokensResultDTO)
        assert result.access_token
        assert result.refresh_token
        assert result.token_type == "bearer"
