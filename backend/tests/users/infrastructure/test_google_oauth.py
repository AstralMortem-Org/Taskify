import httpx
import pytest

from shared.infrastructure.config import OAuthConfig
from users.application.exceptions import OAuthFailed
from users.domain.enums import OAuthProvider
from users.infrastructure.google_oauth import GoogleOAuthClient

PROFILE = {"sub": "42", "email": "main@example.com", "email_verified": True}


@pytest.fixture
def google(monkeypatch):
    client = GoogleOAuthClient(OAuthConfig())

    def answer(profile, *, token_status=200, profile_status=200):
        def respond(request: httpx.Request) -> httpx.Response:
            if request.url.path == "/token":
                return httpx.Response(token_status, json={"access_token": "token"})
            assert request.headers["Authorization"] == "Bearer token"
            return httpx.Response(profile_status, json=profile)

        monkeypatch.setattr(
            client._client,
            "get_httpx_client",
            lambda: httpx.AsyncClient(transport=httpx.MockTransport(respond)),
        )
        return client

    return answer


async def test_the_verified_email_is_used(google):
    identity = await google(PROFILE).fetch_identity("code")

    assert identity.provider is OAuthProvider.GOOGLE
    assert (identity.account_id, identity.email.value) == ("42", "main@example.com")


@pytest.mark.parametrize(
    ("profile", "statuses"),
    [
        pytest.param({**PROFILE, "email_verified": False}, {}, id="unverified"),
        pytest.param({"sub": "42"}, {}, id="no-email"),
        pytest.param(PROFILE, {"token_status": 400}, id="code-refused"),
        pytest.param(PROFILE, {"profile_status": 503}, id="google-down"),
    ],
)
async def test_anything_else_fails(google, profile, statuses):
    with pytest.raises(OAuthFailed):
        await google(profile, **statuses).fetch_identity("code")
