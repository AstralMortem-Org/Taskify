import httpx
from httpx_oauth.clients.github import GitHubOAuth2
from httpx_oauth.exceptions import HTTPXOAuthError

from shared.infrastructure.config import OAuthConfig
from users.application.exceptions import OAuthFailed
from users.application.ports.oauth import IOAuthClient
from users.domain.enums import OAuthProvider
from users.domain.value_objects import Email, OAuthIdentity


class GitHubOAuthClient(IOAuthClient):
    def __init__(self, config: OAuthConfig):
        self._redirect_url = config.github_redirect_url
        self._client = GitHubOAuth2(
            config.github_client_id, config.github_client_secret.get_secret_value()
        )

    async def get_authorization_url(self, state: str) -> str:
        return await self._client.get_authorization_url(self._redirect_url, state=state)

    async def fetch_identity(self, code: str) -> OAuthIdentity:
        try:
            token = await self._client.get_access_token(code, self._redirect_url)
            profile = await self._client.get_profile(token["access_token"])
            emails = await self._client.get_emails(token["access_token"])
        except (HTTPXOAuthError, httpx.HTTPError) as exc:
            raise OAuthFailed(msg="GitHub sign-in failed") from exc

        # Accounts are matched by email, so an unverified one would let anybody
        # claim somebody else's Taskify account.
        email = next(
            (e["email"] for e in emails if e.get("primary") and e.get("verified")), None
        )
        if email is None:
            raise OAuthFailed(msg="Your GitHub account has no verified primary email")

        return OAuthIdentity(
            provider=OAuthProvider.GITHUB,
            account_id=str(profile["id"]),
            email=Email(email),
            access_token=token["access_token"],
            refresh_token=token.get("refresh_token"),
            expires_at=token.get("expires_at"),
        )
