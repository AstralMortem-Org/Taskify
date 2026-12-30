import pytest

from tests import factories as f
from tests.fakes.hasher import fake_digest
from users.application.commands import AuthTokensResultDTO
from users.application.exceptions import UserAlreadyExists
from users.application.handlers.register import RegisterCommandHandler
from users.domain.entities import User
from users.domain.enums import UserRole
from users.domain.value_objects import Email


@pytest.fixture
def handler(uow, hasher, tokens) -> RegisterCommandHandler:
    return RegisterCommandHandler(uow, hasher, tokens)


class TestHandle:
    async def test_creates_user_commits_and_returns_tokens(self, handler, uow):
        cmd = f.make_register_command(email="new@example.com")

        result = await handler.handle(cmd)

        assert isinstance(result, AuthTokensResultDTO)
        assert result.access_token
        assert result.refresh_token
        assert result.token_type == "bearer"
        assert uow.entered == 1
        assert uow.commits == 1

    async def test_persists_user_with_hashed_password(self, handler, uow, hasher):
        cmd = f.make_register_command(email="new@example.com")

        await handler.handle(cmd)

        stored = await uow.users.get_by_email(Email("new@example.com"))
        assert stored is not None
        assert stored.full_name == cmd.full_name
        assert stored.password == fake_digest(cmd.password)
        assert hasher.hash_calls == [cmd.password]

    async def test_duplicate_email_raises_and_does_not_commit(self, handler, uow):
        uow.users.seed(f.make_user(email="taken@example.com"))
        cmd = f.make_register_command(email="taken@example.com")

        with pytest.raises(UserAlreadyExists):
            await handler.handle(cmd)

        assert uow.commits == 0
        assert uow.rollbacks == 1

    async def test_duplicate_username_raises_and_does_not_commit(self, handler, uow):
        uow.users.seed(f.make_user(username="taken"))

        with pytest.raises(UserAlreadyExists):
            await handler.handle(f.make_register_command(username="taken"))

        assert uow.commits == 0


class TestCheckUserNotExist:
    async def test_passes_when_email_is_free(self, handler):
        # no raise == pass
        await handler._check_user_not_exist(Email("free@example.com"), "free")

    async def test_raises_with_email_when_taken(self, handler, uow):
        uow.users.seed(f.make_user(email="taken@example.com"))

        with pytest.raises(UserAlreadyExists) as exc:
            await handler._check_user_not_exist(Email("taken@example.com"), None)

        assert exc.value.extra["email"] == "taken@example.com"


class TestCreateUser:
    async def test_builds_user_from_command_fields(self, handler):
        cmd = f.make_register_command(
            email="new@example.com", username="grace", full_name="Grace Hopper"
        )

        user = await handler._create_user(cmd)

        assert isinstance(user, User)
        assert user.email == Email("new@example.com")
        assert user.username == "grace"
        assert user.full_name == "Grace Hopper"

    async def test_hashes_the_plaintext_password(self, handler, hasher):
        cmd = f.make_register_command(password="s3cret")

        user = await handler._create_user(cmd)

        assert user.password == fake_digest("s3cret")
        assert hasher.hash_calls == ["s3cret"]

    async def test_new_user_defaults_to_active_regular_user(self, handler):
        user = await handler._create_user(f.make_register_command())

        assert user.role is UserRole.USER
        assert user.is_active is True

    async def test_adds_user_to_the_repository(self, handler, uow):
        user = await handler._create_user(f.make_register_command(email="a@b.com"))

        assert await uow.users.get(user.id) == user


class TestIssueTokens:
    def test_returns_bearer_dto_with_both_tokens(self, handler):
        result = handler._issue_tokens(f.make_user())

        assert isinstance(result, AuthTokensResultDTO)
        assert result.access_token
        assert result.refresh_token
        assert result.access_token != result.refresh_token
        assert result.token_type == "bearer"
