import pytest

from tests import factories as f
from users.application.commands import (
    CreateApiTokenCommand,
    DeleteApiTokenCommand,
    UseApiTokenCommand,
)
from users.application.exceptions import ApiTokenNotFound, InvalidToken
from users.application.handlers.create_api_token import CreateApiTokenCommandHandler
from users.application.handlers.delete_api_token import DeleteApiTokenCommandHandler
from users.application.handlers.list_api_tokens import ListApiTokensQueryHandler
from users.application.handlers.use_api_token import UseApiTokenCommandHandler
from users.application.queries import ListApiTokensQuery
from users.domain.ids import UserID


async def test_a_token_works_until_revoked_and_is_shown_once(uow):
    made = await CreateApiTokenCommandHandler(uow).handle(
        CreateApiTokenCommand(f.USER_ID, "CI")
    )
    use = UseApiTokenCommandHandler(uow)
    assert await use.handle(UseApiTokenCommand(made.token)) == f.USER_ID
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
