import pytest

from tests import factories as f
from users.application.exceptions import UserNotFound
from users.application.handlers.get_current_user import GetCurrentUserQueryHandler
from users.application.queries import UserResultDTO


@pytest.fixture
def handler(uow) -> GetCurrentUserQueryHandler:
    return GetCurrentUserQueryHandler(uow)


class TestHandle:
    async def test_returns_result_dto_for_existing_user(self, handler, uow):
        user = f.make_user(id=f.USER_ID)
        uow.users.seed(user)
        query = f.make_current_user_query(user_id=f.USER_ID)

        result = await handler.handle(query)

        assert isinstance(result, UserResultDTO)
        assert result.id == user.id
        assert result.email == user.email.value
        assert result.role is user.role
        assert result.is_active == user.is_active
        assert uow.entered == 1

    async def test_missing_user_raises_user_not_found(self, handler, uow):
        query = f.make_current_user_query(user_id=f.USER_ID)

        with pytest.raises(UserNotFound):
            await handler.handle(query)

        assert uow.commits == 0
        assert uow.rollbacks == 1


class TestGetUser:
    async def test_returns_user_by_id(self, handler, uow):
        user = f.make_user(id=f.USER_ID)
        uow.users.seed(user)

        assert await handler._get_user(f.USER_ID) == user

    async def test_missing_user_raises_with_user_id_in_extra(self, handler):
        with pytest.raises(UserNotFound) as exc:
            await handler._get_user(f.USER_ID)

        assert exc.value.extra["user_id"] == str(f.USER_ID.value)
