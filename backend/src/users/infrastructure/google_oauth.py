import httpx
from httpx_oauth.clients.google import GoogleOAuth2
from httpx_oauth.exceptions import HTTPXOAuthError

from shared.infrastructure.config import OAuthConfig
from users.application.exceptions import OAuthFailed
from users.application.ports.oauth import IOAuthClient
from users.domain.enums import OAuthProvider
from users.domain.value_objects import Email, OAuthIdentity

# Not the library's get_profile(): that needs the People API enabled in the Google
# project, and does not tell whether the address is verified.
USERINFO_URL = "https://openidconnect.googleapis.com/v1/userinfo"


class GoogleOAuthClient(IOAuthClient):
    def __init__(self, config: OAuthConfig):
        self._redirect_url = config.google_redirect_url
        self._client = GoogleOAuth2(
            config.google_client_id,
            config.google_client_secret.get_secret_value(),
            scopes=["openid", "email"],
        )

    async def get_authorization_url(self, state: str) -> str:
        return await self._client.get_authorization_url(self._redirect_url, state=state)

    async def fetch_identity(self, code: str) -> OAuthIdentity:
        try:
            token = await self._client.get_access_token(code, self._redirect_url)
            async with self._client.get_httpx_client() as http:
                response = await http.get(
                    USERINFO_URL,
                    headers={"Authorization": f"Bearer {token['access_token']}"},
                )
            profile = response.raise_for_status().json()
        except (HTTPXOAuthError, httpx.HTTPError) as exc:
            raise OAuthFailed(msg="Google sign-in failed") from exc

        # Accounts are matched by email, so an unverified one would let anybody
        # claim somebody else's Taskify account.
        if not profile.get("email") or profile.get("email_verified") is not True:
            raise OAuthFailed(msg="Your Google account has no verified email")

        return OAuthIdentity(
            provider=OAuthProvider.GOOGLE,
            account_id=profile["sub"],
            email=Email(profile["email"]),
            access_token=token["access_token"],
            refresh_token=token.get("refresh_token"),
            expires_at=token.get("expires_at"),
        )
