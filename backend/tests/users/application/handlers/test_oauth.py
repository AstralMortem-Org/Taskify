import pytest

from tests import factories as f
from users.application.commands import CompleteOAuthCommand, UnlinkOAuthCommand
from users.application.exceptions import (
    EmailNotVerified,
    InvalidCredentials,
    InvalidToken,
    OAuthAccountNotFound,
    OAuthFailed,
)
from users.application.handlers.complete_oauth import CompleteOAuthCommandHandler
from users.application.handlers.unlink_oauth import UnlinkOAuthCommandHandler
from users.domain.enums import OAuthProvider
from users.domain.ids import OAuthAccountID
from users.domain.value_objects import Email


def _command(state: str = "valid-state") -> CompleteOAuthCommand:
    return CompleteOAuthCommand(OAuthProvider.GITHUB, code="code", state=state)


@pytest.fixture
def handler(uow, hasher, tokens, oauth_client) -> CompleteOAuthCommandHandler:
    return CompleteOAuthCommandHandler(uow, hasher, tokens, oauth_client)


class TestCompleteOAuth:
    async def test_new_identity_creates_a_linked_user(self, handler, uow, oauth_client):
        oauth_client.identity = f.make_oauth_identity(email="new@example.com")

        result = await handler.handle(_command())

        user = await uow.users.get_by_email(Email("new@example.com"))
        assert user is not None
        assert user.email_verified
        assert user.oauth_accounts[0].identity == oauth_client.identity
        assert result.access_token
        assert uow.commits == 1

    async def test_known_email_links_the_existing_user(
        self, handler, uow, tokens, oauth_client
    ):
        user = f.make_user()
        uow.users.seed(user)
        oauth_client.identity = f.make_oauth_identity()

        result = await handler.handle(_command())

        assert tokens.decode(result.access_token).user_id == user.id
        assert len(user.oauth_accounts) == 1

    async def test_an_unverified_account_is_not_linked(
        self, handler, uow, oauth_client
    ):
        """Whoever registered the address may be somebody else who knows the password."""
        user = f.make_user(email_verified=False)
        uow.users.seed(user)
        oauth_client.identity = f.make_oauth_identity()

        with pytest.raises(EmailNotVerified):
            await handler.handle(_command())

        assert user.oauth_accounts == []
        assert uow.commits == 0

    async def test_linked_account_wins_over_a_changed_email(
        self, handler, uow, tokens, oauth_client
    ):
        user = f.make_user()
        user.link_oauth(f.make_oauth_identity())
        uow.users.seed(user)
        oauth_client.identity = f.make_oauth_identity(email="moved@example.com")

        result = await handler.handle(_command())

        assert tokens.decode(result.access_token).user_id == user.id

    async def test_inactive_user_cannot_sign_in(self, handler, uow, oauth_client):
        uow.users.seed(f.make_user(is_active=False))
        oauth_client.identity = f.make_oauth_identity()

        with pytest.raises(InvalidCredentials):
            await handler.handle(_command())

        assert uow.commits == 0

    async def test_forged_state_is_rejected(self, handler, uow, oauth_client):
        oauth_client.identity = f.make_oauth_identity()

        with pytest.raises(InvalidToken):
            await handler.handle(_command(state="forged"))

        assert uow.entered == 0

    async def test_provider_failure_never_opens_a_transaction(self, handler, uow):
        with pytest.raises(OAuthFailed):
            await handler.handle(_command())

        assert uow.entered == 0


class TestUnlinkOAuth:
    async def test_removes_the_account(self, uow):
        user = f.make_user()
        user.link_oauth(f.make_oauth_identity())
        uow.users.seed(user)

        await UnlinkOAuthCommandHandler(uow).handle(
            UnlinkOAuthCommand(user.id, user.oauth_accounts[0].id)
        )

        assert user.oauth_accounts == []
        assert uow.commits == 1

    async def test_unknown_account_raises(self, uow):
        uow.users.seed(f.make_user())

        with pytest.raises(OAuthAccountNotFound):
            await UnlinkOAuthCommandHandler(uow).handle(
                UnlinkOAuthCommand(f.USER_ID, OAuthAccountID())
            )
