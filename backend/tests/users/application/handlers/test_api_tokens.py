from datetime import timedelta

import pytest

from shared.domain import clock
from tests import factories as f
from users.application.commands import (
    CreateApiTokenCommand,
    DeleteApiTokenCommand,
    SwitchApiTokenCommand,
    UseApiTokenCommand,
)
from users.application.exceptions import ApiTokenNotFound, InvalidToken
from users.application.handlers.create_api_token import CreateApiTokenCommandHandler
from users.application.handlers.delete_api_token import DeleteApiTokenCommandHandler
from users.application.handlers.list_api_tokens import ListApiTokensQueryHandler
from users.application.handlers.switch_api_token import SwitchApiTokenCommandHandler
from users.application.handlers.use_api_token import UseApiTokenCommandHandler
from users.application.queries import ListApiTokensQuery
from users.domain.enums import ApiTokenAccess
from users.domain.ids import UserID


async def test_a_token_works_until_revoked_and_is_shown_once(uow):
    made = await CreateApiTokenCommandHandler(uow).handle(
        CreateApiTokenCommand(f.USER_ID, "CI")
    )
    use = UseApiTokenCommandHandler(uow)
    uow.users.seed(f.make_user())
    used = await use.handle(UseApiTokenCommand(made.token))
    assert (used.user_id, used.access) == (f.USER_ID, ApiTokenAccess.FULL)
    assert not used.mcp_enabled
    [listed] = await ListApiTokensQueryHandler(uow).handle(
        ListApiTokensQuery(f.USER_ID)
    )
    assert listed.token is None
    stored = await uow.api_tokens.get(made.id)
    assert made.token not in stored.token_hash

    delete = DeleteApiTokenCommandHandler(uow)
    with pytest.raises(ApiTokenNotFound):
        await delete.handle(DeleteApiTokenCommand(UserID(), made.id))
    await delete.handle(DeleteApiTokenCommand(f.USER_ID, made.id))
    with pytest.raises(InvalidToken):
        await use.handle(UseApiTokenCommand(made.token))


async def test_a_disabled_or_expired_token_is_refused(uow, monkeypatch):
    uow.users.seed(f.make_user())
    made = await CreateApiTokenCommandHandler(uow).handle(
        CreateApiTokenCommand(f.USER_ID, "CI", lifetime=timedelta(days=1))
    )
    use, switch = UseApiTokenCommandHandler(uow), SwitchApiTokenCommandHandler(uow)
    with pytest.raises(ApiTokenNotFound):
        await switch.handle(SwitchApiTokenCommand(UserID(), made.id, False))
    await switch.handle(SwitchApiTokenCommand(f.USER_ID, made.id, False))
    with pytest.raises(InvalidToken):
        await use.handle(UseApiTokenCommand(made.token))
    await switch.handle(SwitchApiTokenCommand(f.USER_ID, made.id, True))
    await use.handle(UseApiTokenCommand(made.token))
    later = clock.now() + timedelta(days=1)
    monkeypatch.setattr(clock, "now", lambda: later)
    with pytest.raises(InvalidToken):
        await use.handle(UseApiTokenCommand(made.token))


async def test_a_token_of_an_inactive_user_is_refused(uow):
    user = f.make_user()
    user.is_active = False
    uow.users.seed(user)
    made = await CreateApiTokenCommandHandler(uow).handle(
        CreateApiTokenCommand(f.USER_ID, "CI")
    )
    with pytest.raises(InvalidToken):
        await UseApiTokenCommandHandler(uow).handle(UseApiTokenCommand(made.token))
