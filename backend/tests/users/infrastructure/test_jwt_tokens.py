import pytest
from pydantic import SecretStr

from shared.domain import clock
from shared.infrastructure.config import JWTConfig
from users.application.exceptions import InvalidToken
from users.domain.enums import UserRole
from users.domain.ids import UserID
from users.infrastructure.jwt_tokens import JWTTokens

tokens = JWTTokens(JWTConfig(SECRET_KEY=SecretStr("k" * 40)))


def test_login_right_after_logout_is_issued_after_the_cutoff():
    cutoff = clock.now()  # what LogoutCommandHandler stores

    payload = tokens.decode(tokens.create_access_token(UserID(), UserRole.USER))

    # Whole-second iat would land before a sub-second cutoff and be rejected.
    assert payload.issued_at.timestamp() >= cutoff.timestamp()


def test_oauth_state_and_user_tokens_are_not_interchangeable():
    state = tokens.create_oauth_state()
    tokens.verify_oauth_state(state)  # no raise == pass

    with pytest.raises(InvalidToken):
        tokens.decode(state)
    with pytest.raises(InvalidToken):
        tokens.verify_oauth_state(tokens.create_access_token(UserID(), UserRole.USER))
