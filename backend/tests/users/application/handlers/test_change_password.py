import pytest

from tests import factories as f
from tests.fakes.hasher import fake_digest
from users.application.exceptions import IncorrectPassword, UserNotFound
from users.application.handlers.change_password import (
    ChangePasswordCommandHandler,
)


@pytest.fixture
def handler(uow, hasher) -> ChangePasswordCommandHandler:
    return ChangePasswordCommandHandler(uow, hasher)


class TestHandle:
    async def test_correct_current_password_rotates_digest_and_commits(
        self, handler, uow
    ):
        uow.users.seed(f.make_user(password=f.PASSWORD))
        cmd = f.make_change_password_command(
            current_password=f.PASSWORD, new_password="brand-new"
        )

        await handler.handle(cmd)

        stored = await uow.users.get(f.USER_ID)
        assert stored.password == fake_digest("brand-new")
        assert uow.entered == 1
        assert uow.commits == 1

    async def test_wrong_current_password_raises_and_does_not_commit(
        self, handler, uow
    ):
        uow.users.seed(f.make_user(password=f.PASSWORD))
        cmd = f.make_change_password_command(current_password="wrong")

        with pytest.raises(IncorrectPassword):
            await handler.handle(cmd)

        stored = await uow.users.get(f.USER_ID)
        assert stored.password == fake_digest(f.PASSWORD)
        assert uow.commits == 0
        assert uow.rollbacks == 1

    async def test_unknown_user_raises_and_does_not_commit(self, handler, uow):
        cmd = f.make_change_password_command(user_id=f.OTHER_USER_ID)

        with pytest.raises(UserNotFound):
            await handler.handle(cmd)

        assert uow.commits == 0
        assert uow.rollbacks == 1


class TestVerifyCurrentPassword:
    async def test_correct_password_passes(self, handler):
        user = f.make_user(password=f.PASSWORD)

        # no raise == pass
        await handler._verify_current_password(user, f.PASSWORD)

    async def test_wrong_password_raises(self, handler):
        user = f.make_user(password=f.PASSWORD)

        with pytest.raises(IncorrectPassword):
            await handler._verify_current_password(user, "nope")
