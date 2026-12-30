import httpx
import pytest

from shared.infrastructure.config import OAuthConfig
from users.application.exceptions import OAuthFailed
from users.infrastructure.github_oauth import GitHubOAuthClient


@pytest.fixture
def github(monkeypatch):
    client = GitHubOAuthClient(OAuthConfig())

    def answer(emails):
        async def get_access_token(code, redirect_uri):
            return {"access_token": "token"}

        async def get_profile(token):
            return {"id": 42}

        async def get_emails(token):
            if isinstance(emails, Exception):
                raise emails
            return emails

        monkeypatch.setattr(client._client, "get_access_token", get_access_token)
        monkeypatch.setattr(client._client, "get_profile", get_profile)
        monkeypatch.setattr(client._client, "get_emails", get_emails)
        return client

    return answer


async def test_the_verified_primary_email_is_used(github):
    client = github(
        [
            {"email": "other@example.com", "primary": False, "verified": True},
            {"email": "main@example.com", "primary": True, "verified": True},
        ]
    )

    identity = await client.fetch_identity("code")

    assert (identity.account_id, identity.email.value) == ("42", "main@example.com")


@pytest.mark.parametrize(
    "emails",
    [
        pytest.param([], id="none"),
        pytest.param(
            [{"email": "victim@example.com", "primary": True, "verified": False}],
            id="unverified",
        ),
        pytest.param(httpx.ConnectError("down"), id="github-down"),
    ],
)
async def test_anything_else_fails(github, emails):
    with pytest.raises(OAuthFailed):
        await github(emails).fetch_identity("code")
