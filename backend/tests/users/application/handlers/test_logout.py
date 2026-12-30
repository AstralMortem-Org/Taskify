from datetime import timedelta

import pytest

from shared.domain import clock
from tests import factories as f
from users.application.handlers.logout import LogoutCommandHandler
from users.domain.enums import TokenType
from users.domain.tokens import TokenPayload

REFRESH_LIFETIME = 1_209_600


@pytest.fixture
def handler(tokens, denylist) -> LogoutCommandHandler:
    return LogoutCommandHandler(tokens, denylist, REFRESH_LIFETIME)


class TestHandle:
    async def test_revokes_the_presented_refresh_token(self, handler, tokens, denylist):
        user = f.make_user()
        refresh = tokens.create_refresh_token(user.id, user.role)

        await handler.handle(f.make_logout_command(refresh_token=refresh))

        assert await denylist.is_revoked(refresh)
        assert denylist.revoked[refresh] > 0

    async def test_revokes_all_user_tokens_issued_before_logout(
        self, handler, tokens, denylist
    ):
        user = f.make_user()
        refresh = tokens.create_refresh_token(user.id, user.role)

        await handler.handle(f.make_logout_command(refresh_token=refresh))

        older = clock.now() - timedelta(hours=1)
        newer = clock.now() + timedelta(hours=1)
        assert await denylist.is_user_revoked(user.id, older)
        assert not await denylist.is_user_revoked(user.id, newer)

    async def test_access_token_is_a_noop(self, handler, tokens, denylist):
        access = tokens.create_access_token(f.USER_ID, f.make_user().role)

        await handler.handle(f.make_logout_command(refresh_token=access))

        assert denylist.revoked == {}
        assert denylist.user_cutoffs == {}

    async def test_unknown_token_is_a_noop(self, handler, denylist):
        await handler.handle(f.make_logout_command(refresh_token="garbage"))

        assert denylist.revoked == {}
        assert denylist.user_cutoffs == {}

    async def test_spent_token_skips_the_per_token_denylist_but_still_logs_out_user(
        self, handler, tokens, denylist
    ):
        # A refresh token with no remaining life isn't worth a per-token entry, but
        # it still triggers the user-level cutoff.
        user = f.make_user()
        tokens.register(
            "spent-refresh",
            TokenPayload(
                user_id=user.id,
                role=user.role,
                token_type=TokenType.REFRESH,
                issued_at=clock.now() - timedelta(hours=2),
                expires_at=clock.now() - timedelta(seconds=1),
            ),
        )

        await handler.handle(f.make_logout_command(refresh_token="spent-refresh"))

        assert denylist.revoked == {}
        assert user.id in denylist.user_cutoffs
