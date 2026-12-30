import pytest

from tests import factories as f
from users.application.exceptions import UserAlreadyExists, UserNotFound
from users.application.handlers.update_profile import (
    UpdateProfileCommandHandler,
)
from users.application.queries import UserResultDTO


@pytest.fixture
def handler(uow) -> UpdateProfileCommandHandler:
    return UpdateProfileCommandHandler(uow)


class TestHandle:
    async def test_updates_profile_and_commits(self, handler, uow):
        uow.users.seed(f.make_user())
        cmd = f.make_update_profile_command(
            email="grace@example.com", username="grace", full_name="Grace Hopper"
        )

        result = await handler.handle(cmd)

        assert isinstance(result, UserResultDTO)
        assert result.email == "grace@example.com"
        assert (result.username, result.full_name) == ("grace", "Grace Hopper")
        assert uow.commits == 1

    async def test_own_email_and_username_are_not_a_conflict(self, handler, uow):
        uow.users.seed(f.make_user())

        await handler.handle(
            f.make_update_profile_command(email=f.EMAIL, username=f.USERNAME)
        )

        assert uow.commits == 1

    @pytest.mark.parametrize(
        "taken", [{"email": "other@example.com"}, {"username": "other"}]
    )
    async def test_taken_email_or_username_raises(self, handler, uow, taken):
        uow.users.seed(
            f.make_user(),
            f.make_user(
                id=f.OTHER_USER_ID, email="other@example.com", username="other"
            ),
        )

        with pytest.raises(UserAlreadyExists):
            await handler.handle(f.make_update_profile_command(**taken))

        assert uow.commits == 0

    async def test_unknown_user_raises_and_does_not_commit(self, handler, uow):
        cmd = f.make_update_profile_command(user_id=f.OTHER_USER_ID)

        with pytest.raises(UserNotFound):
            await handler.handle(cmd)

        assert uow.commits == 0
        assert uow.rollbacks == 1


class TestGetUser:
    async def test_missing_user_raises_user_not_found(self, handler):
        with pytest.raises(UserNotFound):
            await handler._get_user(f.OTHER_USER_ID)
