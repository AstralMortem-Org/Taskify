"""In-memory :class:`IOAuthClient`: set ``identity`` to what GitHub would vouch for."""

from users.application.exceptions import OAuthFailed
from users.application.ports.oauth import IOAuthClient
from users.domain.value_objects import OAuthIdentity


class FakeOAuthClient(IOAuthClient):
    def __init__(self) -> None:
        self.identity: OAuthIdentity | None = None

    async def get_authorization_url(self, state: str) -> str:
        return f"https://provider.local/authorize?state={state}"

    async def fetch_identity(self, code: str) -> OAuthIdentity:
        if self.identity is None:
            raise OAuthFailed()
        return self.identity
